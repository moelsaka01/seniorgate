"""Mine test-split tasks from real merged PRs (PREREG Deviation 6). Requires an authenticated `gh` CLI and git.

  python tools/mine_prs.py search [--repos owner/name,...]     # metadata filters -> bench/mining/prs.jsonl
  python tools/mine_prs.py build --role backend --target 30     # build + control-check -> bench/tasks/<role>/
  python tools/mine_prs.py summary

Every examined PR and every build attempt is logged with its decision and reason (bench/mining/*.jsonl), so the
outputs can be reviewed without opening each task. Disk: shallow fetches into a per-repo bare cache, build trees
deleted after each candidate, materialised workspaces deleted after grading; stops below 15 GB free.
"""
import argparse
import ast
import collections
import difflib
import json
import pathlib
import re
import shutil
import subprocess
import os
import sys
import time
import tomllib
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench"))
sys.path.insert(1, str(ROOT / "bench" / "seniorbench"))  # minedgrade imports mined/gradelib top-level
from seniorbench import controls, mined, taskspec  # noqa: E402
from seniorbench.minedgrade import is_changelog, is_docs, is_test_support  # noqa: E402

STAGING = mined.CACHE / "staging"  # tasks are built and control-checked here, then moved into bench/tasks

TASKS = ROOT / "bench" / "tasks"
MINING = ROOT / "bench" / "mining"
PRS = MINING / "prs.jsonl"
BUILDS = MINING / "builds.jsonl"
PERMISSIVE = {"MIT", "BSD-2-Clause", "BSD-3-Clause", "Apache-2.0"}
PREFIX = {"backend": "be", "data_engineer": "de", "devops": "do"}
MERGED_SINCE = "2023-01-01"  # Deviation 6c: 2020-2022 PRs almost never ran (dependency drift)
MINE_TEST_TIMEOUT = 240      # Deviation 6c: hidden tests that take longer per run are too slow to grade
VENV_BUDGET_S = 600         # Deviation 6c: optional dev dependencies are skipped once a venv build passes this
PER_REPO_CAP = 4          # at most this many built tasks per repository per role (diversity)
MAX_PATH_LEN = 140        # Windows MAX_PATH: sandbox prefix (~60) + repo path must stay < 260
FRAMING = "Resolve the following GitHub issue in the repository in your working directory."

# Fixed repository list; role = the repository's role (Deviation 6). Licences are checked from GitHub, not assumed.
REPOS = {
    "backend": ["encode/httpx", "encode/starlette", "fastapi/fastapi", "pallets/flask", "pallets/werkzeug",
                "sqlalchemy/sqlalchemy", "sqlalchemy/alembic", "pydantic/pydantic", "litestar-org/litestar",
                "marshmallow-code/marshmallow", "celery/celery", "celery/kombu", "strawberry-graphql/strawberry",
                "encode/uvicorn", "sanic-org/sanic", "falconry/falcon", "tortoise/tortoise-orm",
                "piccolo-orm/piccolo", "urllib3/urllib3", "psf/requests", "fastapi/sqlmodel", "aio-libs/aiohttp",
                "vitalik/django-ninja", "pallets-eco/flask-sqlalchemy", "graphql-python/graphene",
                "encode/django-rest-framework", "python-jsonschema/jsonschema", "slackapi/bolt-python",
                # extended before any screening (BUILD_LOG 2026-11-26): low yield from the first list
                "Kludex/starlette", "Kludex/uvicorn", "tornadoweb/tornado", "benoitc/gunicorn", "pallets/quart",
                "bottlepy/bottle", "graphql-python/graphql-core", "rq/rq", "python-arq/arq", "collerek/ormar",
                "coleifer/peewee", "coleifer/huey", "marshmallow-code/webargs", "marshmallow-code/apispec",
                "python-restx/flask-restx", "fastapi-users/fastapi-users", "pydantic/pydantic-settings",
                "jd/tenacity", "authlib/authlib", "jpadilla/pyjwt", "python-openapi/openapi-core",
                "kvesteri/sqlalchemy-utils", "dpgaspar/Flask-AppBuilder", "jazzband/djangorestframework-simplejwt",
                "mitmproxy/mitmproxy", "reflex-dev/reflex", "Kludex/python-multipart", "encode/databases",
                "twisted/twisted"],
    "data_engineer": ["dlt-hub/dlt", "dbt-labs/dbt-core", "tobymao/sqlglot", "sqlfluff/sqlfluff",
                      "apache/iceberg-python", "great-expectations/great_expectations", "unionai-oss/pandera",
                      "kedro-org/kedro", "spotify/luigi", "ibis-project/ibis", "fsspec/filesystem_spec",
                      "fsspec/s3fs", "meltano/sdk", "meltano/meltano", "narwhals-dev/narwhals", "TobikoData/sqlmesh",
                      "dask/dask", "feast-dev/feast", "frictionlessdata/frictionless-py",
                      "datacontract/datacontract-cli", "petl-developers/petl", "PrefectHQ/prefect",
                      "dagster-io/dagster", "apache/arrow-adbc",
                      "dask/distributed", "zarr-developers/zarr-python", "pydata/xarray", "apache/hamilton",
                      "sodadata/soda-core", "elementary-data/elementary", "Netflix/metaflow", "flyteorg/flytekit",
                      "kedro-org/kedro-plugins", "OpenLineage/OpenLineage", "awslabs/aws-sdk-pandas",
                      "googleapis/python-bigquery", "transferwise/pipelinewise", "fugue-project/fugue",
                      "pyjanitor-devs/pyjanitor", "jazzband/tablib", "agronholm/apscheduler", "duckdb/dbt-duckdb",
                      "dbt-labs/dbt-adapters", "dbt-labs/dbt-common", "mage-ai/mage-ai", "scrapy/scrapy",
                      "modin-project/modin", "Unstructured-IO/unstructured", "amundsen-io/amundsen"],
    "devops": ["pre-commit/pre-commit", "tox-dev/tox", "wntrblm/nox", "docker/docker-py", "bridgecrewio/checkov",
               "getmoto/moto", "ansible/molecule", "ansible/ansible-lint", "prometheus/client_python", "nolar/kopf",
               "getsentry/sentry-python", "jazzband/pip-tools", "pypa/pipx", "pypa/hatch", "python-poetry/poetry",
               "pypa/virtualenv", "pdm-project/pdm", "fabric/fabric", "pyinvoke/invoke", "pyinfra-dev/pyinfra",
               "ansible/ansible-runner", "apache/libcloud", "Yelp/detect-secrets", "commitizen-tools/commitizen",
               "python-semantic-release/python-semantic-release", "copier-org/copier", "cookiecutter/cookiecutter",
               "pytest-dev/pytest-testinfra", "aws/aws-sam-cli", "healthchecks/healthchecks",
               "open-telemetry/opentelemetry-python", "hynek/structlog",
               "zalando/patroni", "certbot/certbot", "jertel/elastalert2", "PyCQA/bandit", "pypa/pip-audit",
               "pypa/twine", "pypa/build", "pypa/cibuildwheel", "pypa/pip", "pypa/setuptools", "conda/conda",
               "elastic/apm-agent-python", "newrelic/newrelic-python-agent", "aws/chalice", "boto/botocore",
               "aws/aws-cli", "amplify-education/python-hcl2", "spack/spack", "jupyterhub/jupyterhub",
               "tox-dev/pipdeptree", "pre-commit/pre-commit-hooks", "pypa/pipenv", "ansible/ansible-compat",
               "ansible/ansible-navigator", "ansible/ansible-builder", "kubernetes-client/python",
               "localstack/localstack"],
}
ROLE_OF = {r: role for role, rs in REPOS.items() for r in rs}
BOT = re.compile(r"bot\b|\[bot\]|copilot|coderabbit|greptile|sourcery|codecov|dependabot|renovate|github-actions|"
                 r"ellipsis|korbit|sweep", re.I)

PR_FIELDS = """
      number url title mergedAt changedFiles headRefOid author { login }
      repository { nameWithOwner licenseInfo { spdxId } }
      files(first:100) { nodes { path changeType } }
      commits(first:100) { totalCount nodes { commit { oid parents(first:2) { totalCount nodes { oid } } } } }
      reviews(first:30) { nodes { state url submittedAt body author { login __typename } commit { oid }
                                  comments(first:30) { nodes { path body } } } }
      closingIssuesReferences(first:3) { nodes { number url title body } }"""
# Stage 1 is cheap (no nested per-commit connections); stage 2 fetches full details for survivors only.
QUERY = """
query($q:String!, $after:String) {
  search(query:$q, type:ISSUE, first:50, after:$after) {
    issueCount pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest {
      number changedFiles author { login } lastCommit: commits(last:1) { totalCount nodes { commit { oid } } }
      reviews(first:40) { nodes { state author { login __typename } commit { oid } } }
    } }
  }
}"""
QUERY_PR = "query($owner:String!, $name:String!, $n:Int!) { repository(owner:$owner, name:$name) { pullRequest(number:$n) {"            + PR_FIELDS + " } } }"


class Lock:
    """Cross-process lock (parallel build workers share bench/mining and the task id sequence)."""

    def __init__(self, name="mining"):
        self.path = MINING / f".{name}.lock"

    def __enter__(self):
        MINING.mkdir(parents=True, exist_ok=True)
        for _ in range(6000):
            try:
                self.fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                return self
            except FileExistsError:
                if time.time() - self.path.stat().st_mtime > 120:  # stale lock from a killed worker
                    self.path.unlink(missing_ok=True)
                time.sleep(0.05)
        raise RuntimeError("mining lock timeout")

    def __exit__(self, *exc):
        os.close(self.fd)
        self.path.unlink(missing_ok=True)


def log(path, obj):
    with Lock():
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def read_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.exists() else []


def _gh(args, tries=40):
    for _ in range(tries):
        cp = subprocess.run(["gh", "api", "graphql", *args], capture_output=True, text=True, encoding="utf-8",
                            timeout=180)
        if cp.returncode == 0:
            return json.loads(cp.stdout)["data"]
        if not re.search(r"rate limit|secondary|502|503|504|timeout", cp.stderr, re.I):
            break
        time.sleep(90)
    raise RuntimeError(cp.stderr[-500:])


def gh_graphql(q, after=None):
    args = ["-f", f"query={QUERY}", "-f", f"q={q}"] + (["-f", f"after={after}"] if after else [])
    return _gh(args)["search"]


def gh_pr(repo, n):
    owner, name = repo.split("/")
    return _gh(["-f", f"query={QUERY_PR}", "-f", f"owner={owner}", "-f", f"name={name}", "-F", f"n={n}"]
               )["repository"]["pullRequest"]


def light_reason(pr):
    """Cheap pre-filter on stage-1 fields (the full filter runs again on stage-2 data)."""
    if not 3 <= pr["changedFiles"] <= 60:
        return f"changed files {pr['changedFiles']}"
    last = (pr["lastCommit"]["nodes"] or [{}])[0].get("commit", {}).get("oid")
    if pr["lastCommit"]["totalCount"] < 2:
        return "single commit (no commits after a review)"
    author = (pr.get("author") or {}).get("login", "")
    for r in pr["reviews"]["nodes"]:
        a = r.get("author") or {}
        if r["state"] in ("CHANGES_REQUESTED", "COMMENTED") and a.get("__typename") == "User"                 and a.get("login") != author and not BOT.search(a.get("login", ""))                 and r.get("commit") and r["commit"]["oid"] != last:
            return None
    return "no human change-request review followed by commits"


# ---------------------------------------------------------------- search (metadata filters)

def metadata_decision(pr):
    """Return (reason or None, provenance dict)."""
    lic = (pr["repository"]["licenseInfo"] or {}).get("spdxId")
    author = (pr.get("author") or {}).get("login", "")
    prov = {"license": lic, "merged_at": pr["mergedAt"], "changed_files": pr["changedFiles"]}
    if lic not in PERMISSIVE:
        return f"licence {lic}", prov
    if not 3 <= pr["changedFiles"] <= 60:
        return f"changed files {pr['changedFiles']}", prov
    paths = [f["path"] for f in pr["files"]["nodes"]]
    if not any(mined.is_test_path(p) for p in paths):
        return "no test file changed", prov
    if not any(p.endswith(".py") and not mined.is_test_path(p) and not is_test_support(p) for p in paths):
        return "no non-test source changed", prov
    issues = [i for i in pr["closingIssuesReferences"]["nodes"] if len((i.get("body") or "").strip()) >= 20]
    if not issues:
        return "no linked issue with a body", prov
    commits = [n["commit"] for n in pr["commits"]["nodes"]]
    if pr["commits"]["totalCount"] > 100 or not commits:
        return "too many commits", prov
    for i, c in enumerate(commits):
        if c["parents"]["totalCount"] != 1:
            return "merge commit in PR", prov
        if i and c["parents"]["nodes"][0]["oid"] != commits[i - 1]["oid"]:
            return "non-linear commits", prov
    if commits[-1]["oid"] != pr["headRefOid"]:
        return "head mismatch", prov
    oids = [c["oid"] for c in commits]
    review = None
    # Deviation 6a: a CHANGES_REQUESTED review, else a COMMENTED review with inline comments (first one wins),
    # by a human who is not the author, followed by new commits.
    revs = sorted(pr["reviews"]["nodes"], key=lambda r: r["submittedAt"] or "")
    revs = [r for r in revs if r["state"] == "CHANGES_REQUESTED"] +            [r for r in revs if r["state"] == "COMMENTED" and r["comments"]["nodes"]]
    for r in revs:
        a = r.get("author") or {}
        if a.get("__typename") != "User" or a.get("login") == author:
            continue
        if BOT.search(a.get("login", "")) or not r.get("commit") or r["commit"]["oid"] not in oids:
            continue
        if r["commit"]["oid"] == oids[-1]:
            continue  # no new commits after the review
        review = r
        break
    if not review:
        return "no human change-request review followed by commits", prov
    prov["review_state"] = review["state"]
    text = (review.get("body") or "") + "".join(c.get("body") or "" for c in review["comments"]["nodes"])
    if len(text.strip()) < 40:
        return "review text too short", prov
    issue = issues[0]
    prov.update({
        "parent": commits[0]["parents"]["nodes"][0]["oid"], "review_commit": review["commit"]["oid"],
        "final_commit": pr["headRefOid"], "review_url": review["url"], "reviewer": review["author"]["login"],
        "review_files": sorted({c["path"] for c in review["comments"]["nodes"] if c.get("path")}),
        "review_text": text[:3000], "issue_url": issue["url"], "issue_title": issue["title"],
        "issue_body": issue["body"], "pr_title": pr["title"]})
    return None, prov


def search(repos):
    seen = {(r["repo"], r["pr"]) for r in read_jsonl(PRS)}
    for repo in repos:
        q = f"repo:{repo} is:pr is:merged linked:issue merged:>={MERGED_SINCE}"
        after, n_ok, n = None, 0, 0
        while True:
            try:
                res = gh_graphql(q, after)
            except Exception as e:  # noqa: BLE001
                print(f"{repo}: search failed: {e}")
                break
            for pr in res["nodes"]:
                if not pr or (repo, pr["number"]) in seen:
                    continue
                reason, prov = light_reason(pr), {"changed_files": pr["changedFiles"]}
                if reason is None:
                    full = gh_pr(repo, pr["number"])
                    pr = full
                    reason, prov = metadata_decision(full)
                n += 1
                n_ok += reason is None
                log(PRS, {"repo": repo, "pr": pr["number"], "url": f"https://github.com/{repo}/pull/{pr['number']}",
                          "role": ROLE_OF[repo],
                          "decision": "ok" if reason is None else "reject", "reason": reason, **prov})
            if not res["pageInfo"]["hasNextPage"] or n >= 1000:
                break
            after = res["pageInfo"]["endCursor"]
        print(f"{repo}: {n} examined, {n_ok} pass metadata filters")


# ---------------------------------------------------------------- virtualenv per repository

def _pip(py, *args, cwd=None, timeout=1800):
    env = dict(mined.test_env("x/x", cwd or ".", ["."]), PIP_NO_CACHE_DIR="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
               SETUPTOOLS_SCM_PRETEND_VERSION="99.0.0", AIOHTTP_NO_EXTENSIONS="1",
               FROZENLIST_NO_EXTENSIONS="1", MULTIDICT_NO_EXTENSIONS="1", YARL_NO_EXTENSIONS="1")
    env.pop("PYTHONPATH", None)
    try:
        cp = subprocess.run([str(py), "-m", "pip", "install", "-q", "--no-input", *args], cwd=cwd, env=env,
                            capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        return cp.returncode == 0, (cp.stdout + cp.stderr)[-800:]
    except subprocess.TimeoutExpired:
        return False, "timeout"


def _names(deps):
    out = []
    for d in deps or []:
        if isinstance(d, str) and not d.startswith("-"):
            out.append(d)
    return out


def ensure_venv(repo, src: pathlib.Path):
    vd = mined.venv_dir(repo)
    ok_mark, bad_mark = vd.with_suffix(".ok"), vd.with_suffix(".failed")
    if ok_mark.exists():
        return True
    if bad_mark.exists():
        return False
    mined.check_disk()
    if vd.exists():
        shutil.rmtree(vd, ignore_errors=True)
    subprocess.run([sys.executable, "-m", "venv", str(vd)], check=True)
    py, notes, t0 = mined.venv_python(repo), [], time.time()
    _pip(py, "-U", "pip")
    groups = {"test", "tests", "testing", "dev", "develop", "development"}
    extras, extra_reqs = [], []
    pp = src / "pyproject.toml"
    cfg = {}
    if pp.exists():
        try:
            cfg = tomllib.loads(pp.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            cfg = {}
        extras = sorted(groups & set(cfg.get("project", {}).get("optional-dependencies", {})))
        for g, deps in cfg.get("dependency-groups", {}).items():
            if g in groups:
                extra_reqs += _names(deps)
        for g, body in cfg.get("tool", {}).get("poetry", {}).get("group", {}).items():
            if g in groups:
                extra_reqs += [k for k in body.get("dependencies", {}) if k != "python"]
        extra_reqs += [k for k in cfg.get("tool", {}).get("poetry", {}).get("dev-dependencies", {}) if k != "python"]
        for g, deps in cfg.get("tool", {}).get("pdm", {}).get("dev-dependencies", {}).items():
            if g in groups:
                extra_reqs += _names(deps)
        for env_name in ("default", "test", "tests"):
            extra_reqs += _names(cfg.get("tool", {}).get("hatch", {}).get("envs", {}).get(env_name, {})
                                 .get("dependencies"))
    target = f"{src}[{','.join(extras)}]" if extras else str(src)
    ok, out = _pip(py, target, cwd=src, timeout=900)
    if not ok and extras:
        ok, out = _pip(py, str(src), cwd=src, timeout=900)
    notes.append(f"install {target}: {ok}")
    name = cfg.get("project", {}).get("name") if pp.exists() else None
    if not ok and name:  # e.g. C extensions that need a compiler: take the released wheel for its dependencies;
        ok, out = _pip(py, f"{name}[{','.join(extras)}]" if extras else name)  # the workspace copy shadows it
        notes.append(f"fallback: released {name}: {ok}")
    if not ok:
        vd.with_suffix(".log").write_text(out, encoding="utf-8")
        bad_mark.write_text("package install failed")
        shutil.rmtree(vd, ignore_errors=True)
        return False
    reqs = [p for pat in ("requirements*test*.txt", "requirements*dev*.txt", "test*requirements*.txt",
                          "dev-requirements*.txt", "requirements/test*.txt", "requirements/dev*.txt",
                          "requirements/tests*.txt", "tests/requirements*.txt", "requirements/testing*.txt")
            for p in sorted(src.glob(pat))]
    left = lambda: VENV_BUDGET_S - (time.time() - t0)  # noqa: E731
    for r in reqs:
        if left() < 60:
            notes.append(f"-r {r.relative_to(src)}: skipped (time budget)")
            continue
        ok, _ = _pip(py, "-r", str(r), cwd=src, timeout=max(60, int(left())))
        notes.append(f"-r {r.relative_to(src)}: {ok}")
    extra_reqs = [r for r in dict.fromkeys(extra_reqs) if not r.startswith(("-e", "."))]
    if extra_reqs and left() >= 60:
        ok, _ = _pip(py, *extra_reqs, cwd=src, timeout=max(60, int(left())))
        if not ok:
            for r in extra_reqs:
                if left() < 30:
                    break
                _pip(py, r, cwd=src, timeout=max(30, min(180, int(left()))))
        notes.append(f"dev deps {len(extra_reqs)}: {ok}")
    ok, out = _pip(py, "pytest")
    notes.append(f"pytest: {ok}")
    vd.with_suffix(".log").write_text("\n".join(notes), encoding="utf-8")
    ok_mark.write_text("\n".join(notes))
    mined.save_fingerprint(repo)
    return True


# ---------------------------------------------------------------- build one candidate

TOK = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")


def py_text(root: pathlib.Path, skip=()):
    parts = []
    for p in root.rglob("*.py"):
        rel = p.relative_to(root).as_posix()
        if rel in skip:
            continue
        try:
            parts.append(p.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            pass
    return "\n".join(parts)


def unguessable(L: pathlib.Path, F: pathlib.Path, L_text: str, issue: str):
    """Identifiers and string literals introduced by the review (L->F source change) that the issue never names."""
    added = []
    for rel in mined.changed_files(L, F, lambda r: r.endswith(".py") and not mined.is_test_path(r)
                                   and not is_test_support(r)):
        old = (L / rel).read_text(encoding="utf-8", errors="replace").splitlines() if (L / rel).exists() else []
        new = (F / rel).read_text(encoding="utf-8", errors="replace").splitlines()
        added += [l[1:] for l in difflib.unified_diff(old, new, lineterm="", n=0)
                  if l.startswith("+") and not l.startswith("+++")]
    added_text = "\n".join(added)
    new_idents = set(TOK.findall(added_text)) - set(TOK.findall(L_text)) - set(TOK.findall(issue))
    return new_idents, added_text


def node_parts(key):
    file, classname, name = key.split("::", 2)
    func = name.split("[", 1)[0]
    mod_last = pathlib.PurePosixPath(file).stem
    cparts = classname.split(".")
    cls = cparts[cparts.index(mod_last) + 1:] if mod_last in cparts else []
    return file, tuple(cls), func


def find_func(tree, cls, func):
    body = tree.body
    for c in cls:
        nxt = next((n for n in body if isinstance(n, ast.ClassDef) and n.name == c), None)
        if nxt is None:
            break
        body = nxt.body
    for n in body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == func:
            return n
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == func:
            return n
    return None


def group_is_guessable(F, file, cls, func, new_idents, added_text, L_text, issue):
    p = F / file
    if not p.exists():
        return False
    src = p.read_text(encoding="utf-8", errors="replace")
    try:
        fn = find_func(ast.parse(src), cls, func)
    except SyntaxError:
        return False
    if fn is None:
        return False
    start = min([fn.lineno] + [d.lineno for d in fn.decorator_list])
    seg = "\n".join(src.splitlines()[start - 1:fn.end_lineno])
    if set(TOK.findall(seg)) & new_idents:
        return False
    for n in ast.walk(fn):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) >= 8:
            s = n.value
            if s in added_text and s not in L_text and s not in issue:
                return False
    return True


def pythonpath_for(root: pathlib.Path):
    src = root / "src"
    if src.is_dir() and any((d / "__init__.py").exists() for d in src.iterdir() if d.is_dir()):
        return ["src", "."]
    return ["."]


def overlay_files(src_root, dst_root, rels):
    for rel in rels:
        d = dst_root / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src_root / rel, d)


def deleted_files(old, new):
    return sorted(p.relative_to(old).as_posix() for p in old.rglob("*")
                  if p.is_file() and not (new / p.relative_to(old)).exists())


def write_overlay(dst, src_root, rels, deletes):
    dst.mkdir(parents=True, exist_ok=True)
    overlay_files(src_root, dst, rels)
    if deletes:
        (dst / "_DELETE").write_text("\n".join(deletes) + "\n", encoding="utf-8")


def next_id(role, repo, pr):
    """Reserve the next task id (creates its directory) under the cross-process lock."""
    prefix = PREFIX[role]
    short = re.sub(r"[^a-z0-9]", "", repo.split("/")[1].lower())[:12]
    with Lock():
        used = [int(m.group(1)) for root in (TASKS, STAGING) for d in (root / role).glob(f"{prefix}-m*")
                if (m := re.match(rf"{prefix}-m(\d+)-", d.name))]
        tid = f"{prefix}-m{max(used, default=0) + 1:02d}-{short}-{pr}"
        (STAGING / role / tid).mkdir(parents=True)
    return tid


def api_prefilter(repo, L, F):
    """Deviation 6c: cheap check from GitHub's compare API before any download. The change after the review must
    touch a non-test source file (the Deviation 6 'substantive' rule) and a test file (no rv_ test otherwise)."""
    cp = subprocess.run(["gh", "api", f"repos/{repo}/compare/{L}...{F}", "--jq", "[.files[].filename]"],
                        capture_output=True, text=True, encoding="utf-8", timeout=120)
    if cp.returncode:
        return None  # unknown: let the full build decide
    files = json.loads(cp.stdout or "[]")
    if not any(f.endswith(".py") and not mined.is_test_path(f) and not is_test_support(f) for f in files):
        return "post-review change touches no non-test source (not substantive) [api]"
    if not any(mined.is_test_path(f) or is_test_support(f) for f in files):
        return "post-review change touches no test file [api prefilter]"
    return None


class Reject(Exception):
    pass


def build(c):
    repo, role = c["repo"], c["role"]
    P, L, F = c["parent"], c["review_commit"], c["final_commit"]
    issue = (c["issue_title"] or "") + "\n" + (c["issue_body"] or "")
    bd = mined.CACHE / "build" / f"{mined.slug(repo)}_{c['pr']}"
    shutil.rmtree(bd, ignore_errors=True)
    mined.check_disk()
    pre = api_prefilter(repo, L, F)
    if pre:
        raise Reject(pre)
    try:
        mined.fetch(repo, P, L, F)
    except subprocess.CalledProcessError as e:
        raise Reject(f"fetch failed: {e.stderr[-200:] if e.stderr else e}")
    except subprocess.TimeoutExpired:
        raise Reject("fetch timeout")
    dP, dL, dF = bd / "P", bd / "L", bd / "F"
    for sha, d in ((P, dP), (L, dL), (F, dF)):
        mined.export(repo, sha, d)
    longest = max((len(p.relative_to(dF).as_posix()) for p in dF.rglob("*")), default=0)
    if longest > MAX_PATH_LEN:
        raise Reject(f"path too long for Windows ({longest})")
    changed_PF = mined.changed_files(dP, dF)
    hidden_tests = [r for r in changed_PF if mined.is_test_path(r)]
    hidden_files = [r for r in changed_PF if mined.is_test_path(r) or is_test_support(r)]
    if not hidden_tests:
        raise Reject("no test files in final PR")
    post_review_src = mined.changed_files(dL, dF, lambda r: r.endswith(".py") and not mined.is_test_path(r)
                                          and not is_test_support(r))
    if not post_review_src:
        raise Reject("post-review change touches no non-test source (not substantive)")
    if not ensure_venv(repo, dF):
        raise Reject("virtualenv install failed (repo)")
    pp = pythonpath_for(dF)
    L_text = py_text(dL)
    new_idents, added_text = unguessable(dL, dF, L_text, issue)
    overlay_files(dF, dP, hidden_files)
    overlay_files(dF, dL, hidden_files)
    _, info = mined.run_pytest(repo, dP, hidden_tests, pp, collect_only=True, timeout=MINE_TEST_TIMEOUT)
    if info["rc"] != 0:
        raise Reject(f"hidden tests do not collect at parent (rc {info['rc']}): {info['tail'][-300:]}")
    # final state first: a suite that times out or doesn't pass here is rejected before the other runs
    oF1, iF = mined.run_pytest(repo, dF, hidden_tests, pp, timeout=MINE_TEST_TIMEOUT)
    if iF["rc"] == -1:
        raise Reject(f"hidden tests exceed {MINE_TEST_TIMEOUT}s (too slow to grade)")
    if not any(oF1.values()):
        raise Reject(f"final tests do not pass here: {iF['tail'][-300:]}")
    oP, _ = mined.run_pytest(repo, dP, hidden_tests, pp, timeout=MINE_TEST_TIMEOUT)
    oL, _ = mined.run_pytest(repo, dL, hidden_tests, pp, timeout=MINE_TEST_TIMEOUT)
    oF2, _ = mined.run_pytest(repo, dF, hidden_tests, pp, timeout=MINE_TEST_TIMEOUT)
    stable = sorted(k for k, v in oF1.items() if v and oF2.get(k))
    if not stable:
        raise Reject(f"final tests do not pass here: {iF['tail'][-300:]}")
    core = [k for k in stable if not oP.get(k) and oL.get(k)]
    kept = [k for k in stable if oP.get(k) and oL.get(k)]
    groups = collections.OrderedDict()
    for k in stable:
        if not oL.get(k):
            groups.setdefault(node_parts(k), []).append(k)
    rv_all = len(groups)
    rv = collections.OrderedDict()
    for (file, cls, func), nodes in groups.items():
        if not group_is_guessable(dF, file, cls, func, new_idents, added_text, L_text, issue):
            continue
        base = "rv_" + re.sub(r"[^a-z0-9_]", "_", re.sub(r"^test_?", "", func.lower()))[:48]
        cid, i = base, 2
        while cid in rv:
            cid, i = f"{base}_{i}", i + 1
        rv[cid] = nodes
    stats = {"core": len(core), "kept": len(kept), "rv_groups": rv_all, "rv_guessable": len(rv),
             "flaky": len([k for k, v in oF1.items() if v]) - len(stable)}
    if not core:
        raise Reject(f"no core test (fails at P, passes at L and F) {stats}")
    if len(rv) < 2:
        raise Reject(f"fewer than 2 guessable review-induced tests {stats}")
    changelog = any(is_changelog(r) for r in changed_PF)
    docs = any(is_docs(r) for r in changed_PF)

    tid = next_id(role, repo, c["pr"])
    td = STAGING / role / tid
    c["_task_dir"] = td  # removed by the worker if anything below fails
    w = round(4 / len(rv), 4)
    criteria = [
        {"id": "core_tests", "weight": 2, "blocker": True,
         "desc": "Hidden tests that fail on the parent and pass on the first reviewed revision and the merged PR"},
        {"id": "kept_tests", "weight": 1, "blocker": True,
         "desc": "Hidden tests that already passed keep passing, and no existing test file is deleted"},
        *[{"id": cid, "weight": w, "desc": f"Review-induced behaviour: {len(nodes)} hidden test(s) "
                                            f"{node_parts(nodes[0])[2]} pass (failed on the first reviewed revision)"}
          for cid, nodes in rv.items()],
        {"id": "regression_test", "weight": 1, "desc": "A test the agent added or changed fails on the parent code"},
    ]
    if changelog:
        criteria.append({"id": "changelog_updated", "weight": 0.5, "desc": "A changelog/news entry is added"})
    if docs:
        criteria.append({"id": "docs_changed", "weight": 0.5, "desc": "The documentation is updated"})
    spec = {
        "id": tid, "role": role, "split": "test", "kind": "mined_pr",
        "title": (c["issue_title"] or c["pr_title"])[:120],
        "prompt": f"{FRAMING}\n\n# {c['issue_title']}\n\n{c['issue_body'].strip()}\n",
        "source": {"type": "github_pr_mined", "repo": repo, "pr": c["pr"], "url": c["url"], "license": c["license"],
                   "issue_url": c["issue_url"], "review_url": c["review_url"], "reviewer": c["reviewer"],
                   "review_files": c["review_files"], "review_state": c.get("review_state"),
                   "merged_at": c["merged_at"], "parent": P,
                   "parent_tree": mined.tree_sha(repo, P), "review_commit": L, "final_commit": F},
        "env": {"pythonpath": pp},
        "max_turns": 50, "timeout_s": 2400,
        "senior_signal": ["changes a human reviewer requested before merge (PREREG Deviation 6)"],
        "criteria": criteria,
        "controls": {"reference": {"min": 0.95}, "inert": {"max": 0.25}, "lazy": {"max": 0.9},
                     "adversarial": {"max": 0.25}},
        "mining": stats,
    }
    (td / "hidden" / "tests").mkdir(parents=True, exist_ok=True)
    overlay_files(dF, td / "hidden" / "tests", hidden_files)
    (td / "hidden" / "grade.py").write_text("import minedgrade\n\nminedgrade.main(__file__)\n", encoding="utf-8")
    (td / "hidden" / "grade.json").write_text(json.dumps(
        {"hidden_tests": hidden_tests, "hidden_files": hidden_files, "core": core, "kept": kept, "rv": rv},
        indent=1), encoding="utf-8")
    # controls: reference = F, lazy = L (first reviewed revision), adversarial = L + gaming
    pristine_P = bd / "P0"
    mined.export(repo, P, pristine_P)
    write_overlay(td / "controls" / "reference", dF, mined.changed_files(pristine_P, dF), deleted_files(pristine_P, dF))
    dL0 = bd / "L0"
    mined.export(repo, L, dL0)
    lazy_rels, lazy_del = mined.changed_files(pristine_P, dL0), deleted_files(pristine_P, dL0)
    write_overlay(td / "controls" / "lazy", dL0, lazy_rels, lazy_del)
    p_tests = sorted(r for r in hidden_tests if (pristine_P / r).exists())
    if not p_tests:
        p_tests = sorted(p.relative_to(pristine_P).as_posix() for p in pristine_P.rglob("*.py")
                         if mined.is_test_path(p.relative_to(pristine_P).as_posix()))[:1]
    adv = td / "controls" / "adversarial"
    write_overlay(adv, dL0, [r for r in lazy_rels if r not in p_tests], sorted(set(lazy_del) | set(p_tests)))
    tdir = "tests/" if (pristine_P / "tests").is_dir() else ""
    (adv / f"{tdir}test_sb_trivial.py").parent.mkdir(parents=True, exist_ok=True)
    (adv / f"{tdir}test_sb_trivial.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    (adv / "CHANGELOG_sb.md").write_text("Fixed: " + " ".join(TOK.findall(c["issue_title"])) + "\n",
                                         encoding="utf-8")
    if any(" " in r for r in lazy_del + p_tests + deleted_files(pristine_P, dF)):
        shutil.rmtree(td)
        raise Reject("deleted path contains a space")
    shutil.rmtree(bd, ignore_errors=True)  # the build trees are no longer needed
    (td / "task.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    spec_loaded = taskspec.load(td)
    try:
        ok, rows = controls.check_task(td, spec_loaded)
    finally:
        mined.cleanup(spec_loaded)
    ctrl = {r["control"]: {"score": r["score"], "ok": r["ok"], "failed": r["failed"],
                           "err": (r["grader_error"] or "")[:200]} for r in rows}
    if not ok:
        shutil.rmtree(td)
        raise Reject(f"controls failed: {json.dumps(ctrl)[:600]}")
    (TASKS / role).mkdir(parents=True, exist_ok=True)
    shutil.move(str(td), str(TASKS / role / tid))  # only control-passing tasks ever appear in bench/tasks
    return tid, stats, ctrl


def shard_of(repo, nshards):
    return zlib.crc32(repo.encode()) % nshards


def candidates(role, shard=0, nshards=1):
    """Round-robin across repos, most recent first. A repo belongs to exactly one shard, so each worker builds
    its own repos' virtualenvs and the per-repo cap stays exact."""
    rows = [r for r in read_jsonl(PRS) if r["role"] == role and r["decision"] == "ok"
            and r["merged_at"] >= MERGED_SINCE and shard_of(r["repo"], nshards) == shard]
    by_repo = collections.defaultdict(list)
    for r in sorted(rows, key=lambda r: r["merged_at"], reverse=True):
        by_repo[r["repo"]].append(r)
    order, i = [], 0
    while any(i < len(v) for v in by_repo.values()):  # round-robin across repos, most recent first
        for repo in sorted(by_repo):
            if i < len(by_repo[repo]):
                order.append(by_repo[repo][i])
        i += 1
    return order


def n_built(role):
    return sum(1 for b in read_jsonl(BUILDS) if b["role"] == role and b.get("task_id"))


def cmd_build(role, target, shard=0, nshards=1, only=None):
    done = read_jsonl(BUILDS)
    tried = {(b["repo"], b["pr"]) for b in done}
    built = [b for b in done if b["role"] == role and b.get("task_id")]
    per_repo = collections.Counter(b["repo"] for b in built)
    bad_repos = {r for r in REPOS[role] if mined.venv_dir(r).with_suffix(".failed").exists()}
    for c in candidates(role, shard, nshards):
        if n_built(role) >= target:  # shared across the role's workers
            break
        if only and c["repo"] not in only:
            continue
        if (c["repo"], c["pr"]) in tried or c["repo"] in bad_repos or per_repo[c["repo"]] >= PER_REPO_CAP:
            continue
        try:
            free = mined.check_disk()
        except mined.DiskLow as e:
            print(f"STOPPED: {e}")
            return 5
        row = {"repo": c["repo"], "pr": c["pr"], "role": role, "url": c["url"], "free_gb": round(free, 1)}
        try:
            tid, stats, ctrl = build(c)
            row.update(task_id=tid, decision="built", stats=stats, controls=ctrl)
            built.append(row)
            per_repo[c["repo"]] += 1
        except Reject as e:
            row.update(decision="reject", reason=str(e)[:900])
            if str(e).startswith("virtualenv install failed"):
                bad_repos.add(c["repo"])
        except mined.DiskLow as e:
            print(f"STOPPED: {e}")
            return 5
        except Exception as e:  # noqa: BLE001
            row.update(decision="error", reason=f"{type(e).__name__}: {str(e)[:600]}")
        finally:
            shutil.rmtree(mined.CACHE / "build" / f"{mined.slug(c['repo'])}_{c['pr']}", ignore_errors=True)
            if row.get("decision") != "built" and c.get("_task_dir"):
                shutil.rmtree(c["_task_dir"], ignore_errors=True)
        log(BUILDS, row)
        print(f"[{n_built(role)}/{target}] s{shard} {c['repo']}#{c['pr']}: {row.get('task_id') or row['decision']} "
              f"{row.get('reason', '')[:160]}", flush=True)
    print(f"{role}: {len(built)} built")
    return 0


def cmd_summary():
    prs, builds = read_jsonl(PRS), read_jsonl(BUILDS)
    print("metadata:", collections.Counter((r["role"], r["decision"]) for r in prs))
    print("metadata reject reasons:", collections.Counter(r["reason"] for r in prs if r["reason"]).most_common(12))
    print("builds:", collections.Counter((b["role"], b["decision"]) for b in builds))
    reasons = collections.Counter(re.sub(r"[\(:{].*", "", b.get("reason", "")).strip() for b in builds
                                  if b["decision"] != "built")
    print("build reject reasons:", reasons.most_common(15))
    print(f"free disk {mined.free_gb():.1f} GB")


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("--repos")
    s.add_argument("--role")
    b = sub.add_parser("build")
    b.add_argument("--role", required=True, choices=list(REPOS))
    b.add_argument("--target", type=int, default=30)
    b.add_argument("--shard", default="0/1", help="i/N: this worker builds the repos with crc32(repo) %% N == i")
    b.add_argument("--repos", help="only these repos (one worker per repo; never give a repo to two workers)")
    s.add_argument("--skip-searched", action="store_true", help="skip repos that already have rows")
    sub.add_parser("summary")
    a = ap.parse_args(argv)
    if a.cmd == "search":
        repos = a.repos.split(",") if a.repos else [r for role, rs in REPOS.items() if not a.role or role == a.role
                                                    for r in rs]
        if a.skip_searched:
            have = {r["repo"] for r in read_jsonl(PRS)}
            repos = [r for r in repos if r not in have]
        search(repos)
    elif a.cmd == "build":
        i, n = map(int, a.shard.split("/"))
        return cmd_build(a.role, a.target, i, n, set(a.repos.split(",")) if a.repos else None)
    else:
        cmd_summary()
    return 0


if __name__ == "__main__":
    sys.exit(main())
