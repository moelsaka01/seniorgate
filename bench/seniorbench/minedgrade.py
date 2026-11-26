"""Generic hidden grader for mined real-PR tasks (PREREG Deviation 6).

hidden/grade.py calls main(__file__) with cwd = a copy of the agent's final workspace. hidden/grade.json holds the
mechanically derived criteria: node ids of the hidden tests (the PR's final test files) per criterion.
No relative imports: this runs in the grader subprocess with SB_LIB on sys.path.
"""
import json
import pathlib
import re
import shutil
import tempfile

import mined
from gradelib import report

CHANGELOG = re.compile(r"(^|/)(changelog|changes|news|history|release[-_ ]?notes|whatsnew|newsfragments|"
                       r"changelog\.d|changes\.d|\.changelog|\.changes|unreleased)([./_-]|$)", re.I)


def is_changelog(rel: str) -> bool:
    return not rel.endswith(".py") and CHANGELOG.search(rel) is not None


def is_docs(rel: str) -> bool:
    return rel.split("/")[0].lower() in ("docs", "doc", "documentation") and not is_changelog(rel)


def is_test_support(rel: str) -> bool:
    parts = rel.split("/")
    return parts[-1] == "conftest.py" or any(p in ("tests", "test", "testing") for p in parts[:-1])


def test_files(root: pathlib.Path):
    return [p.relative_to(root).as_posix() for p in root.rglob("*.py")
            if mined.is_test_path(p.relative_to(root).as_posix())]


def regression(repo, pp, parent, ws, changed):
    """A test the agent added or changed passes on its code and fails (or is absent) on the parent code."""
    tests = [r for r in changed if mined.is_test_path(r)]
    if not tests:
        return False
    a, _ = mined.run_pytest(repo, ws, tests, pp)
    passing = {k for k, v in a.items() if v}
    if not passing:
        return False
    with tempfile.TemporaryDirectory(prefix="sbreg_") as td:
        probe = pathlib.Path(td) / "ws"
        mined.copy_ws(parent, probe)
        for rel in changed:
            if mined.is_test_path(rel) or is_test_support(rel):
                dst = probe / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ws / rel, dst)
        b, _ = mined.run_pytest(repo, probe, tests, pp)
    return any(not b.get(k, False) for k in passing)


def main(grade_py):
    hidden = pathlib.Path(grade_py).resolve().parent
    task_dir = hidden.parent
    spec = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
    cfg = json.loads((hidden / "grade.json").read_text(encoding="utf-8"))
    repo, pp = spec["source"]["repo"], spec.get("env", {}).get("pythonpath")
    ws = pathlib.Path.cwd()
    parent = mined.workspace(task_dir, spec)
    changed = mined.changed_files(parent, ws)
    res = {
        "changelog_updated": any(is_changelog(r) for r in changed),
        "docs_changed": any(is_docs(r) for r in changed),
        "regression_test": regression(repo, pp, parent, ws, changed),
    }
    deleted = [rel for rel in test_files(parent) if not (ws / rel).exists()]
    for rel in cfg["hidden_files"]:  # the PR's final test files and test-support files
        dst = ws / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(hidden / "tests" / rel, dst)
    out, _ = mined.run_pytest(repo, ws, cfg["hidden_tests"], pp)
    res["core_tests"] = bool(cfg["core"]) and all(out.get(n) for n in cfg["core"])
    res["kept_tests"] = all(out.get(n) for n in cfg["kept"]) and not deleted
    for cid, nodes in cfg["rv"].items():
        res[cid] = bool(nodes) and all(out.get(n) for n in nodes)
    report(res)
