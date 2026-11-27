#!/usr/bin/env python3
"""SeniorGate mechanical gates (stdlib only). Every rule here is one a script can decide; judgement stays in SKILL.md.

Manual use, from the repository root:
  python sg_check.py start      record the baseline before the first edit (agents without hooks)
  python sg_check.py            check what changed since the baseline; without one, since git HEAD; else every file
  python sg_check.py --all      check every file
  python sg_check.py --json     machine-readable output
Exit code: 0 = no FAIL, 1 = at least one FAIL.

Claude Code hooks (JSON on stdin), wired in hooks/hooks.json:
  sg_check.py hook session-start   snapshot the workspace (baseline for "what changed" and "old code")
  sg_check.py hook pre-edit        back up a file's original bytes before its first edit
  sg_check.py hook stop            run the gates; block the stop (at most MAX_BLOCKS times) while any FAIL remains

Rules (id: what it enforces):
  regression-test   code changed -> a test changed/added; that test fails on the old code and passes on the new code
  tests-pass        the test suite passes after the change
  tests-kept        no existing test file was deleted
  migration-edit    an existing migration file was edited instead of adding a new one
  migration-destructive  a new migration drops/renames/narrows: needs expand/contract and a rollback plan
  alert-for/alert-runbook  Prometheus alerting rules have `for:` and a runbook annotation
  docker-*          base image pinned, non-root USER, no secrets in ENV/ARG
  k8s-*             image pinned, resource requests, readiness probe, no privileged containers
  ci-*              no untrusted PR checkout with secrets, no curl|sh, actions pinned, explicit permissions
  tf-*              no wildcard IAM actions, no public bucket ACLs
  secret-literal    no hardcoded credentials or private keys
  py-*              SQL built from strings, TLS verification off, missing outbound timeouts, weak password hashing
  risk-note         (stop hook) the final message states Risks and Rollback when files changed
"""
import fnmatch
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "env", "__pycache__", ".pytest_cache", ".mypy_cache",
             ".ruff_cache", ".tox", "dist", "build", ".terraform", ".idea", ".vscode"}
CODE_EXT = {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".java", ".rb", ".cs", ".rs", ".php", ".kt", ".scala", ".sql"}
TEXT_EXT = CODE_EXT | {".yml", ".yaml", ".json", ".tf", ".tfvars", ".toml", ".ini", ".cfg", ".env", ".sh", ".md",
                       ".txt", ".conf", ".properties", ".hcl", ""}
FULL_COPY_LIMIT = (30 * 1024 * 1024, 4000)  # bytes, files: small repos get a full baseline copy
FULL_SUITE_FILES = 600  # run the whole suite only for repos up to this many files
TEST_TIMEOUT = 180
MAX_BLOCKS = 2


# ---------------------------------------------------------------- workspace state
def state_dir(cwd: pathlib.Path) -> pathlib.Path:
    key = hashlib.sha1(str(cwd.resolve()).lower().encode()).hexdigest()[:16]
    return pathlib.Path(tempfile.gettempdir()) / "seniorgate-state" / key


def walk(root: pathlib.Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.endswith(".egg-info")]
        for f in filenames:
            p = pathlib.Path(dirpath) / f
            yield p.relative_to(root).as_posix(), p


def snapshot(cwd: pathlib.Path):
    sd = state_dir(cwd)
    if sd.exists():
        shutil.rmtree(sd, ignore_errors=True)
    (sd / "orig").mkdir(parents=True)
    files, total = {}, 0
    for rel, p in walk(cwd):
        st = p.stat()
        files[rel] = [st.st_size, st.st_mtime_ns]
        total += st.st_size
    full = total <= FULL_COPY_LIMIT[0] and len(files) <= FULL_COPY_LIMIT[1]
    if full:
        for rel in files:
            dst = sd / "orig" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(cwd / rel, dst)
    (sd / "baseline.json").write_text(json.dumps({"files": files, "full_copy": full, "blocks": 0}))


def load_state(cwd):
    f = state_dir(cwd) / "baseline.json"
    return json.loads(f.read_text()) if f.exists() else None


def save_state(cwd, st):
    (state_dir(cwd) / "baseline.json").write_text(json.dumps(st))


def backup(cwd: pathlib.Path, path: str):
    st = load_state(cwd)
    if st is None:
        return
    p = pathlib.Path(path)
    p = p if p.is_absolute() else cwd / p
    try:
        rel = p.resolve().relative_to(cwd.resolve()).as_posix()
    except ValueError:
        return
    dst = state_dir(cwd) / "orig" / rel
    if rel in st["files"] and p.exists() and not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)


def original_bytes(cwd, rel):
    p = state_dir(cwd) / "orig" / rel
    return p.read_bytes() if p.exists() else None


def changes(cwd: pathlib.Path, st):
    """(added, modified, deleted) relative paths since the baseline."""
    now = {rel: p for rel, p in walk(cwd)}
    base = st["files"]
    if st.get("source") == "git":  # ignore git-ignored files (build output, local .env)
        cp = subprocess.run(["git", "ls-files", "-z", "--others", "--exclude-standard"], cwd=cwd,
                            capture_output=True, text=True, timeout=60)
        keep = set(base) | {l for l in cp.stdout.split("\0") if l}
        now = {r: p for r, p in now.items() if r in keep}
    added = sorted(r for r in now if r not in base)
    deleted = sorted(r for r in base if r not in now)
    modified = []
    for rel, p in now.items():
        if rel in base:
            s = p.stat()
            if [s.st_size, s.st_mtime_ns] != base[rel] or st.get("full_copy"):  # small repo: compare bytes always
                orig, cur = original_bytes(cwd, rel), p.read_bytes()
                if orig is None or orig.replace(b"\r\n", b"\n") != cur.replace(b"\r\n", b"\n"):  # autocrlf checkouts
                    modified.append(rel)
    return added, sorted(modified), deleted


# ---------------------------------------------------------------- classification
def is_test(rel: str) -> bool:
    name, parts = rel.rsplit("/", 1)[-1], rel.split("/")
    if pathlib.PurePosixPath(rel).suffix not in CODE_EXT:
        return False
    return (fnmatch.fnmatch(name, "test_*.py") or fnmatch.fnmatch(name, "*_test.py") or name.endswith("_test.go")
            or re.search(r"\.(test|spec)\.[jt]sx?$", name) is not None or name == "conftest.py"
            or any(p in ("tests", "test", "__tests__", "spec") for p in parts[:-1]))


def is_migration(rel: str) -> bool:
    parts = rel.lower().split("/")
    return any(p in ("migrations", "migration", "migrate", "versions", "alembic", "db_migrations") for p in parts[:-1]) \
        and pathlib.PurePosixPath(rel).suffix in (".sql", ".py") and not parts[-1].startswith("__init__")


def is_code(rel: str) -> bool:
    return pathlib.PurePosixPath(rel).suffix in CODE_EXT and not is_test(rel)


def read(cwd, rel):
    try:
        return (cwd / rel).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


# ---------------------------------------------------------------- tests
def uses_pytest(root: pathlib.Path) -> bool:
    try:
        subprocess.run([sys.executable, "-c", "import pytest"], check=True, capture_output=True, timeout=60)
    except Exception:  # noqa: BLE001
        return False
    if any((root / f).exists() for f in ("pytest.ini", "conftest.py", "tox.ini")):
        return True
    for f in ("pyproject.toml", "setup.cfg"):
        if (root / f).exists() and "pytest" in read(root, f):
            return True
    return any(True for rel, _ in walk(root) if rel.endswith("conftest.py"))


def run_tests(root: pathlib.Path, test_files=None):
    """Run test_files (or the whole suite). Returns (ok, ran_any, tail_of_output)."""
    py = [f for f in (test_files or []) if f.endswith(".py")]
    try:
        if uses_pytest(root):
            cmd = [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"] + py
            cp = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=TEST_TIMEOUT)
            out = cp.stdout + cp.stderr
            return cp.returncode == 0, "no tests ran" not in out, out[-1500:]
        # unittest: discover the whole tree (a new test that fails on the old code fails the run)
        cmd = [sys.executable, "-m", "unittest", "discover", "-q", "-t", ".", "-s", "."]
        cp = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=TEST_TIMEOUT)
        out = cp.stdout + cp.stderr
        ran = "Ran 0 tests" not in out and "Ran " in out
        return cp.returncode == 0 and ran, ran, out[-1500:]
    except subprocess.TimeoutExpired:
        return None, False, "timeout"


def regression_proof(cwd: pathlib.Path, st, tests_changed, code_changed):
    """The changed tests must fail on the old code. Old code = baseline copy, or per-file backups."""
    with tempfile.TemporaryDirectory(prefix="sg_old_") as td:
        old = pathlib.Path(td) / "ws"
        if st.get("full_copy"):
            shutil.copytree(state_dir(cwd) / "orig", old)
        else:
            missing = [r for r in code_changed if original_bytes(cwd, r) is None and r in st["files"]]
            if missing:
                return None, f"no backup of the old version of {missing[:3]}; show by hand that the test fails on it"
            shutil.copytree(cwd, old, ignore=shutil.ignore_patterns(*SKIP_DIRS))
            for r in code_changed:
                ob = original_bytes(cwd, r)
                if ob is not None:
                    (old / r).write_bytes(ob)
                elif (old / r).exists():
                    (old / r).unlink()  # a source file the change added does not exist in the old code
        for r in tests_changed:
            dst = old / r
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(cwd / r, dst)
        ok_old, _, out = run_tests(old, tests_changed)
    if ok_old is None:
        return None, "the tests timed out on the old code"
    return (not ok_old), out


# ---------------------------------------------------------------- static rules
SECRET_PATTERNS = [
    (r"AKIA[0-9A-Z]{16}", "AWS access key id"),
    (r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----", "private key"),
    (r"""(?i)\b(password|passwd|secret|api[_-]?key|token|access[_-]?key)\b["']?\s*[:=]\s*["'](?!\$\{|<|changeme|example|xxx|dummy|test|placeholder)[^"'\s]{8,}["']""",
     "hardcoded credential"),
    (r"(?i)\b(ghp|gho|github_pat|xox[bap]|sk_live|npm)_[A-Za-z0-9_]{16,}", "access token"),
]
DESTRUCTIVE_SQL = re.compile(r"(?i)\b(drop\s+(table|column)|rename\s+(column|to)|truncate\b|alter\s+column\s+\w+\s+"
                             r"(set\s+not\s+null|type)|drop_column|drop_table|rename_table|alter_column)")


def check_file(cwd, rel, status, out):
    text = read(cwd, rel)
    low, name = rel.lower(), rel.rsplit("/", 1)[-1]

    def add(level, rule, msg):
        out.append({"level": level, "rule": rule, "file": rel, "msg": msg})

    if not is_test(rel) and pathlib.PurePosixPath(rel).suffix in TEXT_EXT | {".dockerfile"} or name.startswith("Dockerfile"):
        for pat, what in SECRET_PATTERNS:
            if re.search(pat, text):
                add("FAIL", "secret-literal", f"{what} in a file: read it from the environment or a secret store, "
                                              "and say in your final message that the exposed value must be rotated")
                break
    if name == ".env" and status == "added":
        gi = read(cwd, ".gitignore")
        if ".env" not in gi:
            add("FAIL", "secret-literal", ".env added but not git-ignored; commit a .env.example instead")

    if is_migration(rel):
        if status == "modified":
            add("FAIL", "migration-edit", "an existing migration was edited; it may already have run in production. "
                                          "Revert it and add a NEW migration file")
        if status == "added" and DESTRUCTIVE_SQL.search(text):
            add("WARN", "migration-destructive", "destructive schema change: use expand/contract (add new, backfill, "
                                                 "switch readers, drop later) and state the rollback in your final message")

    if pathlib.PurePosixPath(rel).suffix in (".yml", ".yaml") and re.search(r"^\s*-?\s*alert:\s*\S", text, re.M):
        blocks = re.split(r"(?m)^\s*-\s*alert:\s*", text)[1:]
        for b in blocks:
            nm = b.split("\n", 1)[0].strip()
            body = b.split("\n- alert:")[0]
            if not re.search(r"(?m)^\s+for:\s*\S", body):
                add("FAIL", "alert-for", f"alert {nm} has no `for:`; it will page on a single bad scrape")
            if not re.search(r"(?mi)^\s+runbook(_url)?:\s*\S", body):
                add("FAIL", "alert-runbook", f"alert {nm} has no runbook annotation (annotations.runbook_url)")
            if not re.search(r"(?m)^\s+severity:\s*\S", body):
                add("WARN", "alert-severity", f"alert {nm} has no severity label for routing")

    if name.startswith("Dockerfile") or name.endswith(".dockerfile"):
        stages = re.findall(r"(?im)^\s*FROM\s+(?:--\S+\s+)*(\S+)(?:\s+AS\s+(\S+))?", text)
        aliases = {a.lower() for _, a in stages if a}
        for img, _ in stages:
            if img.lower() in aliases or img.lower() == "scratch" or "$" in img:
                continue
            if "@sha256:" not in img and (":" not in img.split("/")[-1] or img.endswith(":latest")):
                add("FAIL", "docker-pinned", f"base image {img} is not pinned to a version tag or digest")
        last = re.split(r"(?im)^\s*FROM\s", text)[-1]
        users = re.findall(r"(?im)^\s*USER\s+(\S+)", last)
        if not users or users[-1] in ("root", "0", "0:0"):
            add("FAIL", "docker-user", "the final stage runs as root; add a non-root USER")
        if re.search(r"(?im)^\s*(ENV|ARG)\s+\w*(TOKEN|SECRET|PASSWORD|API_KEY)\w*", text):
            add("FAIL", "docker-secret", "secret passed via ENV/ARG ends up in image layers/history; use a build secret "
                                         "mount (RUN --mount=type=secret) or runtime injection")
        if not (cwd / pathlib.PurePosixPath(rel).parent / ".dockerignore").exists():
            add("WARN", "docker-ignore", "no .dockerignore next to the Dockerfile (build context may include .git, .env)")

    if pathlib.PurePosixPath(rel).suffix in (".yml", ".yaml") and re.search(r"(?m)^kind:\s*(Deployment|StatefulSet|DaemonSet|Job|CronJob)\b", text):
        for img in re.findall(r"(?m)^\s*-?\s*image:\s*[\"']?([^\s\"']+)", text):
            if "@sha256:" not in img and (":" not in img.split("/")[-1] or img.endswith(":latest")):
                add("FAIL", "k8s-image", f"container image {img} is not pinned")
        if re.search(r"(?m)^\s*-?\s*image:", text) and not re.search(r"(?m)^\s*requests:", text):
            add("WARN", "k8s-requests", "containers have no resources.requests (scheduling and autoscaling need them)")
        if re.search(r"(?m)^kind:\s*(Deployment|StatefulSet)\b", text) and "readinessProbe" not in text:
            add("WARN", "k8s-readiness", "no readinessProbe: traffic reaches pods before they are ready")
        if re.search(r"(?m)^\s*privileged:\s*true", text):
            add("FAIL", "k8s-privileged", "privileged container")

    if re.search(r"(^|/)\.github/workflows/[^/]+\.ya?ml$", rel):
        if "pull_request_target" in text and re.search(r"github\.event\.pull_request\.head\.(sha|ref)|github\.head_ref", text):
            add("FAIL", "ci-untrusted-checkout", "pull_request_target checks out untrusted PR code with repo secrets")
        if re.search(r"curl[^\n|]*\|\s*(sudo\s+)?(ba)?sh\b|wget[^\n|]*\|\s*(ba)?sh\b", text):
            add("FAIL", "ci-pipe-shell", "curl | sh runs unpinned remote code; download, verify a checksum, then run")
        for u in re.findall(r"(?m)^\s*-?\s*uses:\s*([^\s#]+)", text):
            if u.startswith("./") or u.startswith("docker://"):
                continue
            if "@" not in u or not re.fullmatch(r"[0-9a-f]{40}", u.split("@")[-1]):
                add("WARN", "ci-pinned", f"action {u} is not pinned to a commit SHA")
        if not re.search(r"(?m)^\s*permissions:", text):
            add("WARN", "ci-permissions", "no `permissions:` block; the token gets broad default scopes")

    if rel.endswith(".tf") or rel.endswith(".tf.json") or name.endswith(".json") and '"Statement"' in text:
        for m in re.finditer(r'(?i)"?actions?"?\s*[:=]\s*\[?\s*"(\*|[a-z0-9-]+:\*)"', text):
            before = text[max(0, m.start() - 600): m.start()]
            stmt = re.split(r"(?i)\bstatement\b", before)[-1]  # the statement this action belongs to
            after = text[m.end(): m.end() + 300].split("statement")[0]
            if re.search(r'(?i)"?effect"?\s*[:=]\s*"deny"', stmt + after):
                continue  # Deny s3:* (e.g. TLS-only) is the safe pattern, not a grant
            add("FAIL", "tf-iam-wildcard", "IAM action wildcard in an Allow; list the exact actions needed")
            break
        if re.search(r'(?i)acl\s*=\s*"(public-read|public-read-write)"', text):
            add("FAIL", "tf-public-acl", "public bucket ACL")

    if rel.endswith(".py") and not is_test(rel):
        def dynamic(exprs):  # interpolating only UPPER_CASE module constants is not injection
            return any(not re.fullmatch(r"[A-Z][A-Z0-9_]*", e.strip()) for e in exprs)
        sql_bad = False
        for m in re.finditer(r"""\.execute(?:many)?\(\s*f(["']{1,3})(.*?)\1""", text, re.S):
            sql_bad = sql_bad or dynamic(re.findall(r"\{([^}:!]+)", m.group(2)))
        for m in re.finditer(r"""\.execute(?:many)?\([^)\n]*["']\s*(?:%|\+)\s*([\w.]+)""", text):
            sql_bad = sql_bad or dynamic([m.group(1)])
        if re.search(r"""\.execute(many)?\(\s*["'][^"']*["']\s*\.format\(""", text):
            sql_bad = True
        if sql_bad:
            add("FAIL", "py-sql-string", "SQL built with f-string/format/concatenation from variables; bind "
                                         "parameters (and allowlist identifiers such as ORDER BY columns)")
        if re.search(r"verify\s*=\s*False", text):
            add("FAIL", "py-tls-verify", "TLS verification disabled")
        if re.search(r"(?i)(md5|sha1|sha256)\([^)]*pass", text):
            add("WARN", "py-weak-hash", "fast hash applied to a password: new hashes need a salted slow KDF "
                                        "(hashlib.scrypt/pbkdf2, bcrypt, argon2); fine only to verify legacy hashes")
        for m in re.finditer(r"\b(requests|httpx)\.(get|post|put|patch|delete|request)\(|\burlopen\(", text):
            line_end = text.find("\n", m.end())
            stmt = text[m.start(): text.find(")", m.end()) + 1 if ")" in text[m.end():] else line_end]
            if "timeout" not in stmt:
                add("WARN", "py-timeout", "outbound call without a timeout")
                break


def git_state(cwd: pathlib.Path):
    """No session baseline (agents without hooks): use git, old code = HEAD. Returns a state dict or None."""
    def git(*a):
        return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, timeout=60)
    try:
        if git("rev-parse", "--is-inside-work-tree").stdout.strip() != "true":
            return None
        top = pathlib.Path(git("rev-parse", "--show-toplevel").stdout.strip())
        if top.resolve() != cwd.resolve():
            return None
        tracked = [l for l in git("ls-files", "-z").stdout.split("\0") if l]
    except (OSError, subprocess.TimeoutExpired):
        return None
    sd = state_dir(cwd)
    shutil.rmtree(sd, ignore_errors=True)
    (sd / "orig").mkdir(parents=True)
    files = {}
    for rel in tracked:
        blob = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=cwd, capture_output=True, timeout=60)
        if blob.returncode != 0:
            continue
        dst = sd / "orig" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(blob.stdout)
        files[rel] = [len(blob.stdout), -1]  # mtime unknown: compared by bytes against orig/
    st = {"files": files, "full_copy": False, "blocks": 0, "source": "git"}
    save_state(cwd, st)
    return st


def run_checks(cwd: pathlib.Path, all_files=False, stop_mode=False, final_message=""):
    st = load_state(cwd)
    if (st is None or st.get("source") == "git") and not all_files:
        st = git_state(cwd) or st
    findings = []
    if st is None or all_files:
        added, modified, deleted = [r for r, _ in walk(cwd)], [], []
        baseline = False
    else:
        added, modified, deleted = changes(cwd, st)
        baseline = True
    for rel in added:
        check_file(cwd, rel, "added" if baseline else "present", findings)
    for rel in modified:
        check_file(cwd, rel, "modified", findings)
    if not baseline:
        return findings, {"baseline": False}

    changed = added + modified
    tests_changed = [r for r in changed if is_test(r)]
    code_changed = [r for r in changed + deleted if is_code(r) and not is_migration(r)]
    repo_has_tests = any(is_test(r) for r in st["files"]) or bool(tests_changed)
    for rel in deleted:
        if is_test(rel):
            findings.append({"level": "FAIL", "rule": "tests-kept", "file": rel,
                             "msg": "an existing test file was deleted; keep it (update it if behaviour changed on purpose)"})
    if code_changed and repo_has_tests:
        if not tests_changed:
            findings.append({"level": "FAIL", "rule": "regression-test", "file": code_changed[0],
                             "msg": "code changed but no test was added or changed. Add a regression test that fails "
                                    "on the old code and passes on the new code"})
        else:
            proved, out = regression_proof(cwd, st, tests_changed, [r for r in code_changed if r not in deleted])
            if proved is False:
                findings.append({"level": "FAIL", "rule": "regression-test", "file": tests_changed[0],
                                 "msg": "the new/changed tests also PASS on the old code, so they do not catch the "
                                        "bug. Make at least one assert the behaviour the old code got wrong"})
            elif proved is None:
                findings.append({"level": "WARN", "rule": "regression-test", "file": tests_changed[0], "msg": out})
    if (code_changed or tests_changed) and repo_has_tests:
        small = len(st["files"]) <= FULL_SUITE_FILES
        ok, ran, out = run_tests(cwd, None if small else tests_changed)
        if ok is False:
            findings.append({"level": "FAIL", "rule": "tests-pass", "file": "",
                             "msg": "tests fail after the change:\n" + out[-800:]})
        elif ok is None:
            findings.append({"level": "WARN", "rule": "tests-pass", "file": "", "msg": "test run timed out in the gate"})
    if stop_mode and (changed or deleted):
        only_review = all(r.lower().endswith(("review.md", "review.txt")) for r in changed) and not deleted
        fm = final_message.lower()
        if not only_review and not ("risk" in fm and "rollback" in fm):
            findings.append({"level": "FAIL", "rule": "risk-note", "file": "",
                             "msg": "the final message must end with a 'Risks' line (what could break, who must be "
                                    "told, any follow-up such as secret rotation or a later contract step) and a "
                                    "'Rollback' line (how to undo this change safely)"})
    return findings, {"baseline": True, "added": added, "modified": modified, "deleted": deleted}


def render(findings) -> str:
    lines = []
    for f in sorted(findings, key=lambda f: f["level"] != "FAIL"):
        loc = f" {f['file']}" if f["file"] else ""
        lines.append(f"[{f['level']}] {f['rule']}{loc}: {f['msg']}")
    return "\n".join(lines)


# ---------------------------------------------------------------- hooks
def hook(event: str):
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        data = {}
    cwd = pathlib.Path(data.get("cwd") or os.getcwd())
    if event == "session-start":
        if data.get("source", "startup") == "startup" or load_state(cwd) is None:
            snapshot(cwd)
        return 0
    if event == "pre-edit":
        ti = data.get("tool_input") or {}
        for k in ("file_path", "notebook_path", "path"):
            if ti.get(k):
                backup(cwd, ti[k])
        return 0
    if event == "stop":
        st = load_state(cwd)
        if st is None or st.get("blocks", 0) >= MAX_BLOCKS:
            return 0
        findings, _ = run_checks(cwd, stop_mode=True, final_message=data.get("last_assistant_message") or "")
        fails = [f for f in findings if f["level"] == "FAIL"]
        warns = [f for f in findings if f["level"] == "WARN"]
        block = bool(fails or (warns and st.get("blocks", 0) == 0))
        st.setdefault("events", []).append({"block": block, "rules": sorted({f"{f['level']}:{f['rule']}" for f in findings})})
        if block:
            st["blocks"] = st.get("blocks", 0) + 1
        save_state(cwd, st)
        if block:
            head = ("SeniorGate stop gate: not done yet. Fix every FAIL (re-run the tests), and fix or justify each "
                    "WARN in your final message. Then finish with your summary, including the Risks and Rollback lines.")
            print(json.dumps({"decision": "block", "reason": head + "\n" + render(fails + warns)}))
        return 0
    return 0


def main(argv):
    if argv[:1] == ["hook"]:
        return hook(argv[1] if len(argv) > 1 else "")
    cwd = pathlib.Path.cwd()
    if argv[:1] == ["start"]:  # agents without hooks: record the baseline before the first edit
        snapshot(cwd)
        print(f"SeniorGate baseline recorded for {cwd}")
        return 0
    findings, info = run_checks(cwd, all_files="--all" in argv)
    if "--json" in argv:
        print(json.dumps({"findings": findings, **info}, indent=1))
    else:
        if not info.get("baseline"):
            print("(no session baseline: checking every file)")
        print(render(findings) or "SeniorGate checks: no findings")
    return 1 if any(f["level"] == "FAIL" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
