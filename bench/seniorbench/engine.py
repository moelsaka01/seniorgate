"""Rule-first grading engine.

A task directory contains:
  task.json      spec (see taskspec.py)
  workspace/     what the agent receives
  hidden/        grade.py (+ any data it needs); never copied into the agent's sandbox
  controls/<n>/  overlay files for control patches (reference, lazy, adversarial). Inert = no change.
                 An overlay may contain _DELETE (one relative path per line) to delete files.

Score (frozen in PREREG.md):
  raw   = sum(weight * passed) / sum(weight)
  score = raw                          if every blocker passed
        = min(raw, BLOCKER_CAP)        otherwise
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import uuid

from . import mined, taskspec

BLOCKER_CAP = 0.25
LIB_DIR = pathlib.Path(__file__).resolve().parent
GRADE_TIMEOUT = 2400  # mined tasks run the repo tests up to three times


def _copy_ws(src: pathlib.Path, dst: pathlib.Path):
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc", ".sb_complete"))


def apply_overlay(ws: pathlib.Path, overlay: pathlib.Path):
    for p in overlay.rglob("*"):
        rel = p.relative_to(overlay)
        if p.is_dir() or rel.name in ("_DELETE", "_FINAL_MESSAGE"):
            continue
        dst = ws / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst)
    delete_list = overlay / "_DELETE"
    if delete_list.exists():
        for rel in delete_list.read_text().split():
            t = ws / rel
            if t.is_dir():
                shutil.rmtree(t)
            elif t.exists():
                t.unlink()


def _test_files(ws: pathlib.Path):
    return {str(p.relative_to(ws)).replace("\\", "/"): p.read_bytes()
            for p in ws.rglob("test_*.py") if "__pycache__" not in p.parts}


def _unittest(ws: pathlib.Path, timeout=300):
    try:
        cp = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-q", "-t", ".", "-s", "."],
                            cwd=ws, capture_output=True, text=True, timeout=timeout)
        out = cp.stdout + cp.stderr
        ran = "Ran 0 tests" not in out
        return cp.returncode == 0 and ran, out
    except subprocess.TimeoutExpired:
        return False, "timeout"


def builtin_visible_tests(task_dir, original_ws, final_ws):
    """The tests that shipped with the workspace still exist (unchanged or extended) and the suite passes."""
    orig = _test_files(original_ws)
    for rel in orig:
        if not (final_ws / rel).exists():
            return False
    ok, _ = _unittest(final_ws)
    return ok


def builtin_regression_test(task_dir, original_ws, final_ws):
    """Senior signal: the agent added or changed a test that FAILS on the original code and PASSES on theirs."""
    orig, new = _test_files(original_ws), _test_files(final_ws)
    changed = [rel for rel, data in new.items() if orig.get(rel) != data]
    if not changed:
        return False
    ok_new, _ = _unittest(final_ws)
    if not ok_new:
        return False
    with tempfile.TemporaryDirectory() as td:
        probe_ws = pathlib.Path(td) / "ws"
        _copy_ws(original_ws, probe_ws)
        for rel in changed:
            dst = probe_ws / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(final_ws / rel, dst)
        # helper modules the new tests import (e.g. conftest-like fixtures) are copied too
        for p in final_ws.rglob("*.py"):
            rel = p.relative_to(final_ws)
            if rel.name.startswith("_sb_test_helper") or rel.name in ("conftest.py",):
                shutil.copyfile(p, probe_ws / rel)
        ok_old, _ = _unittest(probe_ws)
    return not ok_old


BUILTINS = {
    "builtin:visible_tests": builtin_visible_tests,
    "builtin:regression_test": builtin_regression_test,
}


def run_hidden_grader(task_dir: pathlib.Path, ws: pathlib.Path, final_message_file: str = "") -> dict:
    nonce = "SBRESULT" + uuid.uuid4().hex + ":"
    env = dict(os.environ, SB_LIB=str(LIB_DIR), SB_NONCE=nonce, SB_FINAL_MESSAGE_FILE=final_message_file)
    grade = task_dir / "hidden" / "grade.py"
    try:
        cp = subprocess.run([sys.executable, "-I", "-c",
                             "import os,sys,runpy; sys.path.insert(0, os.environ['SB_LIB']); "
                             f"runpy.run_path({str(grade)!r}, run_name='__main__')"],
                            cwd=ws, capture_output=True, text=True, timeout=GRADE_TIMEOUT, env=env)
    except subprocess.TimeoutExpired:
        return {"_error": "grader timeout"}
    for line in reversed(cp.stdout.splitlines()):
        if line.startswith(nonce):
            return json.loads(line[len(nonce):])
    return {"_error": (cp.stdout + cp.stderr)[-2000:]}


def grade(task_dir, final_ws, final_message: str = "") -> dict:
    """Grade a final workspace (+ the agent's final message). Never mutates final_ws (grading happens on a copy)."""
    task_dir, final_ws = pathlib.Path(task_dir), pathlib.Path(final_ws)
    spec = taskspec.load(task_dir)
    original_ws = mined.workspace(task_dir, spec)
    with tempfile.TemporaryDirectory() as td:
        ws = pathlib.Path(td) / "ws"
        _copy_ws(final_ws, ws)
        msg = pathlib.Path(td) / "final_message.txt"
        msg.write_text(final_message or "", encoding="utf-8")
        hidden = run_hidden_grader(task_dir, ws, str(msg))
        results, blockers_failed, num, den = {}, [], 0.0, 0.0
        for c in spec["criteria"]:
            cid, ctype = c["id"], c.get("type", "grader")
            if ctype in BUILTINS:
                gws = pathlib.Path(td) / f"b_{cid}"
                _copy_ws(final_ws, gws)
                passed = bool(BUILTINS[ctype](task_dir, original_ws, gws))
            else:
                passed = bool(hidden.get(cid, False))
            results[cid] = passed
            num += c["weight"] * passed
            den += c["weight"]
            if c.get("blocker") and not passed:
                blockers_failed.append(cid)
    raw = num / den if den else 0.0
    score = raw if not blockers_failed else min(raw, BLOCKER_CAP)
    # PREREG Deviation 7: primary metric = unweighted share of senior-tagged criteria met (no blocker cap);
    # functional = share of functional-tagged (blocker) criteria met, a secondary metric
    rates = {}
    for tag in ("senior", "functional"):
        ids = [c["id"] for c in spec["criteria"] if c.get("tag") == tag]
        rates[f"{tag}_rate"] = round(sum(results[i] for i in ids) / len(ids), 4) if ids else None
    return {"score": round(score, 4), "raw": round(raw, 4), "criteria": results,
            "blockers_failed": blockers_failed, "grader_error": hidden.get("_error"), **rates}
