"""Freeze the fresh held-out review set (PREREG Deviation 12). Tasks live in bench/tasks_fresh/<role>/<id>.

  python -m seniorbench.freeze_fresh write    # once, after every task passes its controls
  python -m seniorbench.freeze_fresh verify   # exit 1 if any task changed, was removed or added
The set is never opened or run while tuning (the runner refuses --split fresh unless this lock verifies).
"""
import hashlib
import json
import pathlib
import sys

from .freeze import HARNESS, dir_hash, dir_hash_file

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASKS = ROOT / "tasks_fresh"
LOCK = ROOT / "SPLITS.fresh.lock.json"


def current():
    out = {}
    for tj in sorted(TASKS.glob("*/*/task.json")):
        spec = json.loads(tj.read_text(encoding="utf-8"))
        out[spec["id"]] = {"role": spec["role"], "split": spec["split"], "sha256": dir_hash(tj.parent)}
    return out


def write():
    if LOCK.exists():
        print(f"REFUSED: {LOCK} already exists")
        return 2
    cur = current()
    lib = pathlib.Path(__file__).resolve().parent
    lock = {"tasks": cur, "harness": {n: dir_hash_file(lib / n) for n in HARNESS}}
    LOCK.write_text(json.dumps(lock, indent=1, sort_keys=True), encoding="utf-8", newline="\n")
    print(f"wrote {LOCK} ({len(cur)} tasks) sha256={hashlib.sha256(LOCK.read_bytes()).hexdigest()}")
    return 0


def verify():
    if not LOCK.exists():
        return ["no fresh lock file"]
    full = json.loads(LOCK.read_text(encoding="utf-8"))
    cur, problems = current(), []
    lib = pathlib.Path(__file__).resolve().parent
    for n, h in full["harness"].items():
        if dir_hash_file(lib / n) != h:
            problems.append(f"grading harness changed: {n}")
    for tid, v in full["tasks"].items():
        if tid not in cur:
            problems.append(f"fresh task removed: {tid}")
        elif cur[tid]["sha256"] != v["sha256"]:
            problems.append(f"fresh task changed: {tid}")
    for tid in cur:
        if tid not in full["tasks"]:
            problems.append(f"fresh task added after freeze: {tid}")
    return problems


if __name__ == "__main__":
    if sys.argv[1:] == ["write"]:
        sys.exit(write())
    probs = verify()
    print("\n".join(probs) if probs else "fresh lock OK")
    sys.exit(1 if probs else 0)
