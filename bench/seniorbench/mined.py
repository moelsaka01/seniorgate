"""Mined real-PR tasks (PREREG Deviation 6).

A mined task stores no workspace. Its workspace is the repository tree at the PR's parent commit, exported on
demand from a per-repository shallow git cache (pinned by commit SHA) and deleted after grading. The repository's
tests run in a per-repository virtualenv whose interpreter is first on PATH for the agent and the grader.

No relative imports: the hidden grader process imports this module directly from SB_LIB.
"""
import os
import pathlib
import shutil
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET

CACHE = pathlib.Path(os.environ.get("SB_CACHE", r"C:\sbcache"))
MIN_FREE_GB = 15.0
PYTEST_TIMEOUT = 900


class DiskLow(RuntimeError):
    pass


def free_gb() -> float:
    return shutil.disk_usage(CACHE.anchor or "C:\\").free / 1e9


def check_disk():
    free = free_gb()
    if free < MIN_FREE_GB:
        raise DiskLow(f"free disk {free:.1f} GB < {MIN_FREE_GB} GB")
    return free


def is_mined(spec: dict) -> bool:
    return spec.get("kind") == "mined_pr"


def slug(repo: str) -> str:
    return repo.replace("/", "__")


def git_dir(repo: str) -> pathlib.Path:
    return CACHE / "git" / f"{slug(repo)}.git"


def venv_dir(repo: str) -> pathlib.Path:
    return CACHE / "venv" / slug(repo)


def venv_python(repo: str) -> pathlib.Path:
    v = venv_dir(repo)
    return v / "Scripts" / "python.exe" if os.name == "nt" else v / "bin" / "python"


def _git(repo, *args, timeout=900, **kw):
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "--git-dir", str(git_dir(repo)),
                           *args], check=True, capture_output=True,
                          timeout=timeout, **kw)


def ensure_repo(repo: str):
    d = git_dir(repo)
    if d.exists():
        return
    d.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "--bare", "-q", str(d)], check=True)
    _git(repo, "remote", "add", "origin", f"https://github.com/{repo}.git")
    _git(repo, "config", "core.longpaths", "true")
    # export the whole tree even where the repository marks paths export-ignore (often tests/)
    (d / "info").mkdir(exist_ok=True)
    (d / "info" / "attributes").write_text("* -export-ignore -export-subst\n")


def has_commit(repo: str, sha: str) -> bool:
    return subprocess.run(["git", "--git-dir", str(git_dir(repo)), "cat-file", "-e", f"{sha}^{{commit}}"],
                          capture_output=True).returncode == 0


def fetch(repo: str, *shas: str):
    """Shallow (depth 1) fetch of exact commits into the bare cache."""
    ensure_repo(repo)
    missing = [s for s in shas if not has_commit(repo, s)]
    if missing:
        check_disk()
        _git(repo, "fetch", "-q", "--depth=1", "--no-tags", "origin", *missing)


def tree_sha(repo: str, sha: str) -> str:
    return _git(repo, "rev-parse", f"{sha}^{{tree}}", text=True).stdout.strip()


def export(repo: str, sha: str, dest: pathlib.Path):
    """Write the tree of commit `sha` to dest (regular files only; symlinks are skipped)."""
    fetch(repo, sha)
    dest = pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    # byte-exact tree: no CRLF conversion from a user-level core.autocrlf
    p = subprocess.Popen(["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "--git-dir", str(git_dir(repo)),
                          "archive", "--format=tar", sha],
                         stdout=subprocess.PIPE)
    with tarfile.open(fileobj=p.stdout, mode="r|") as tf:
        for m in tf:
            if m.name.startswith("/") or ".." in m.name.split("/"):
                continue
            out = dest / m.name
            if m.isdir():
                out.mkdir(parents=True, exist_ok=True)
            elif m.isfile():
                out.parent.mkdir(parents=True, exist_ok=True)
                with tf.extractfile(m) as src, open(out, "wb") as f:
                    shutil.copyfileobj(src, f)
        while p.stdout.read(65536):  # drain the end-of-archive padding, or git blocks on a full pipe (Windows)
            pass
    p.stdout.close()
    if p.wait(timeout=600) != 0:
        raise RuntimeError(f"git archive {repo}@{sha} failed")


def workspace(task_dir, spec) -> pathlib.Path:
    """The pristine workspace of a task (materialised for mined tasks)."""
    if not is_mined(spec):
        return pathlib.Path(task_dir) / "workspace"
    ws = CACHE / "ws" / spec["id"]
    if not (ws / ".sb_complete").exists():
        if ws.exists():
            shutil.rmtree(ws, ignore_errors=True)
        check_disk()
        tmp = CACHE / "ws" / (spec["id"] + ".tmp")
        if tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)
        export(spec["source"]["repo"], spec["source"]["parent"], tmp)
        tmp.rename(ws)
        (ws / ".sb_complete").write_text(spec["source"]["parent"])
    return ws


def cleanup(spec):
    if is_mined(spec):
        shutil.rmtree(CACHE / "ws" / spec["id"], ignore_errors=True)


def ignore_marker(src, names):
    return [n for n in names if n in (".sb_complete", "__pycache__", ".pytest_cache")]


def copy_ws(src, dst):
    shutil.copytree(src, dst, ignore=ignore_marker)


def _pythonpath(ws, pythonpath):
    return os.pathsep.join(str(pathlib.Path(ws) / p) for p in (pythonpath or ["."]))


def agent_env(spec, ws):
    """Environment for the agent process: the repo virtualenv first on PATH, the workspace on PYTHONPATH."""
    if not is_mined(spec):
        return None
    env = dict(os.environ)
    v = venv_dir(spec["source"]["repo"])
    scripts = v / ("Scripts" if os.name == "nt" else "bin")
    env["PATH"] = str(scripts) + os.pathsep + env.get("PATH", "")
    env["VIRTUAL_ENV"] = str(v)
    env["PYTHONPATH"] = _pythonpath(ws, spec.get("env", {}).get("pythonpath"))
    env["PIP_NO_INDEX"] = "1"  # the shared repo virtualenv must not change between runs (see fingerprint)
    return env


def site_packages(repo):
    v = venv_dir(repo)
    return v / "Lib" / "site-packages" if os.name == "nt" else next((v / "lib").glob("python*/site-packages"))


def fingerprint(repo) -> str:
    return "|".join(sorted(p.name for p in site_packages(repo).iterdir()))


def fingerprint_file(repo) -> pathlib.Path:
    return venv_dir(repo).with_suffix(".fp")


def save_fingerprint(repo):
    fingerprint_file(repo).write_text(fingerprint(repo), encoding="utf-8")


def venv_unchanged(spec) -> bool:
    if not is_mined(spec):
        return True
    f = fingerprint_file(spec["source"]["repo"])
    return f.exists() and f.read_text(encoding="utf-8") == fingerprint(spec["source"]["repo"])


def test_env(repo, ws, pythonpath):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "SB_", "VIRTUAL_ENV"))}
    scripts = venv_dir(repo) / ("Scripts" if os.name == "nt" else "bin")
    env.update(PATH=str(scripts) + os.pathsep + env.get("PATH", ""), VIRTUAL_ENV=str(venv_dir(repo)),
               PYTHONPATH=_pythonpath(ws, pythonpath), PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
               PYTHONUTF8="1")
    return env


def is_test_path(rel: str) -> bool:
    rel = rel.replace("\\", "/")
    name = rel.rsplit("/", 1)[-1]
    return rel.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))


def run_pytest(repo, ws, files, pythonpath=None, timeout=PYTEST_TIMEOUT, collect_only=False):
    """Run pytest on `files` (relative to ws). Returns ({node_key: passed}, info dict). Never raises on test errors."""
    ws = pathlib.Path(ws)
    with tempfile.TemporaryDirectory(prefix="sbpt_") as td:
        xml = pathlib.Path(td) / "r.xml"
        cmd = [str(venv_python(repo)), "-m", "pytest", "-p", "no:cacheprovider", "-p", "no:randomly",
               "-o", "addopts=", "-o", "junit_family=xunit1", "-q", "--tb=no", "--rootdir", str(ws),
               f"--junitxml={xml}"]
        if collect_only:
            cmd.append("--collect-only")
        cmd += list(files)
        try:
            cp = subprocess.run(cmd, cwd=ws, env=test_env(repo, ws, pythonpath), capture_output=True, text=True,
                                timeout=timeout, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            return {}, {"rc": -1, "tail": "timeout"}
        out = {}
        if xml.exists() and not collect_only:
            try:
                for tc in ET.parse(xml).iter("testcase"):
                    key = f'{tc.get("file", "")}::{tc.get("classname", "")}::{tc.get("name", "")}'
                    bad = any(ch.tag in ("failure", "error", "skipped") for ch in tc)
                    out[key] = out.get(key, True) and not bad
            except ET.ParseError:
                pass
        return out, {"rc": cp.returncode, "tail": (cp.stdout + cp.stderr)[-1500:]}


def changed_files(old: pathlib.Path, new: pathlib.Path, pred=lambda rel: True):
    """Relative paths that are new or different in `new` compared with `old` (pred filters on the rel path)."""
    old, new = pathlib.Path(old), pathlib.Path(new)
    out = []
    for p in new.rglob("*"):
        if not p.is_file() or "__pycache__" in p.parts or p.name == ".sb_complete":
            continue
        rel = p.relative_to(new).as_posix()
        if not pred(rel):
            continue
        q = old / rel
        if not q.exists() or q.read_bytes() != p.read_bytes():
            out.append(rel)
    return sorted(out)
