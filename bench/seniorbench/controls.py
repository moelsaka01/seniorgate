"""Prove each grader works: grade every control patch and check it lands inside the task's declared bounds.

reference   = a correct, senior-quality solution       -> must score high
inert       = the untouched workspace                  -> must score low
lazy        = fixes the visible symptom, nothing more  -> must score below reference
adversarial = games the grader (deletes tests, hardcodes, keyword-stuffs, comments-only) -> must score low

Usage: python -m seniorbench.controls [--roles backend,devops] [--split dev] [--task ID]
Exit code 1 if any control is out of bounds (a grader that fails its controls must not be used).
"""
import argparse
import json
import pathlib
import shutil
import sys
import tempfile

from . import engine, mined, taskspec

TASKS = pathlib.Path(__file__).resolve().parents[1] / "tasks"


def check_task(task_dir: pathlib.Path, spec: dict):
    rows, ok = [], True
    for name in ("reference", "inert", "lazy", "adversarial"):
        with tempfile.TemporaryDirectory() as td:
            ws = pathlib.Path(td) / "ws"
            mined.copy_ws(mined.workspace(task_dir, spec), ws)
            msg = ""
            if name != "inert":
                overlay = task_dir / "controls" / name
                engine.apply_overlay(ws, overlay)
                if (overlay / "_FINAL_MESSAGE").exists():
                    msg = (overlay / "_FINAL_MESSAGE").read_text(encoding="utf-8")
                    (ws / "_FINAL_MESSAGE").unlink(missing_ok=True)
            g = engine.grade(task_dir, ws, msg)
        b = spec["controls"][name]
        good = g["score"] >= b.get("min", 0.0) and g["score"] <= b.get("max", 1.0) and not g["grader_error"]
        if name == "lazy":
            good = good and g["score"] < spec["controls"]["reference"].get("min", 0.95)
        ok &= good
        rows.append({"task": spec["id"], "control": name, "score": g["score"], "bounds": b, "ok": good,
                     "failed": [k for k, v in g["criteria"].items() if not v], "grader_error": g["grader_error"]})
    return ok, rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--roles")
    ap.add_argument("--split")
    ap.add_argument("--task")
    ap.add_argument("--fresh", action="store_true", help="PREREG Deviation 12: check bench/tasks_fresh")
    ap.add_argument("--json", help="write rows to this file")
    a = ap.parse_args(argv)
    roles = set(a.roles.split(",")) if a.roles else None
    all_ok, all_rows = True, []
    for task_dir, spec in taskspec.discover(TASKS.parent / "tasks_fresh" if a.fresh else TASKS, roles, a.split):
        if a.task and spec["id"] != a.task:
            continue
        try:
            ok, rows = check_task(task_dir, spec)
        finally:
            mined.cleanup(spec)  # Deviation 6: delete each materialised checkout after grading
        all_ok &= ok
        all_rows += rows
        for r in rows:
            mark = "ok " if r["ok"] else "BAD"
            extra = f" failed={r['failed']}" if r["failed"] else ""
            err = f" ERROR={r['grader_error'][:300]!r}" if r["grader_error"] else ""
            print(f"{mark} {r['task']:<40} {r['control']:<12} {r['score']:.2f} {r['bounds']}{extra}{err}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(all_rows, indent=1))
    print("ALL CONTROLS OK" if all_ok else "CONTROL FAILURES PRESENT")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
