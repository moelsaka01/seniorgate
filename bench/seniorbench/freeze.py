"""Freeze the dev/test split. The lock records every task's split and a content hash.

  python -m seniorbench.freeze write    # once, before any skill content exists (PREREG.md)
  python -m seniorbench.freeze write-role ROLE   # PREREG Deviation 6: freeze one role's test split (20 kept tasks)
  python -m seniorbench.freeze verify   # exit 1 if any test task changed, moved split, or disappeared

Rule (PREREG.md): test tasks are never edited, inspected for tuning, or run except for the pre-registered
confirmatory analyses. Dev tasks may be fixed; every dev change is logged in BUILD_LOG.md.
"""
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASKS = ROOT / "tasks"
LOCK = ROOT / "SPLITS.lock.json"


def dir_hash(d: pathlib.Path) -> str:
    h = hashlib.sha256()
    for p in sorted(x for x in d.rglob("*") if x.is_file() and "__pycache__" not in x.parts):
        h.update(str(p.relative_to(d)).replace("\\", "/").encode())
        h.update(b"\0")
        h.update(p.read_bytes().replace(b"\r\n", b"\n"))
        h.update(b"\0")
    return h.hexdigest()


def current():
    out = {}
    for tj in sorted(TASKS.glob("*/*/task.json")):
        spec = json.loads(tj.read_text(encoding="utf-8"))
        out[spec["id"]] = {"role": spec["role"], "split": spec["split"], "sha256": dir_hash(tj.parent)}
    return out


def write():
    cur = current()
    if LOCK.exists():
        print(f"REFUSED: {LOCK} already exists")
        return 2
    lib = pathlib.Path(__file__).resolve().parent
    lock = {"tasks": cur,
            "counts": {f"{r}/{s}": sum(1 for v in cur.values() if v["role"] == r and v["split"] == s)
                       for r in sorted({v["role"] for v in cur.values()}) for s in ("dev", "test")},
            "harness": {n: dir_hash_file(lib / n) for n in HARNESS}}  # Deviation 7: grading code is pinned too
    with open(LOCK, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(lock, indent=1, sort_keys=True))
    import hashlib as _h
    digest = _h.sha256(LOCK.read_bytes()).hexdigest()
    print(f"wrote {LOCK} ({len(cur)} tasks) sha256={digest}")
    return 0


HARNESS = ("engine.py", "gradelib.py", "mined.py", "minedgrade.py")


def dir_hash_file(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def role_lock(role: str) -> pathlib.Path:
    return ROOT / f"SPLITS.{role}.lock.json"


def frozen_roles() -> set:
    return {p.name.split(".")[1] for p in ROOT.glob("SPLITS.*.lock.json")}


def write_role(role: str):
    if role_lock(role).exists():
        print(f"REFUSED: {role} is already frozen")
        return 2
    cur = {k: v for k, v in current().items() if v["role"] == role and v["split"] == "test"}
    lib = pathlib.Path(__file__).resolve().parent
    lock = {"role": role, "tasks": cur, "count": len(cur),
            "harness": {n: dir_hash_file(lib / n) for n in HARNESS}}
    role_lock(role).write_text(json.dumps(lock, indent=1, sort_keys=True), encoding="utf-8")
    digest = hashlib.sha256(role_lock(role).read_bytes()).hexdigest()
    print(f"wrote {role_lock(role)} ({len(cur)} tasks) sha256={digest}")
    return 0


def verify_roles():
    cur, problems = current(), []
    for role in sorted(frozen_roles()):
        lock = json.loads(role_lock(role).read_text(encoding="utf-8"))["tasks"]
        for tid, v in lock.items():
            if tid not in cur:
                problems.append(f"test task removed: {tid}")
            elif cur[tid]["sha256"] != v["sha256"] or cur[tid]["split"] != "test":
                problems.append(f"test task changed or moved: {tid}")
        for tid, v in cur.items():
            if v["role"] == role and v["split"] == "test" and tid not in lock:
                problems.append(f"test task added after {role} freeze: {tid}")
    return problems


def verify():
    if not LOCK.exists():
        return verify_roles() if frozen_roles() else ["no lock file"]
    full = json.loads(LOCK.read_text(encoding="utf-8"))
    lock = full["tasks"]
    cur, problems = current(), []
    lib = pathlib.Path(__file__).resolve().parent
    for n, h in full.get("harness", {}).items():
        if dir_hash_file(lib / n) != h:
            problems.append(f"grading harness changed: {n}")
    for tid, v in lock.items():
        if v["split"] != "test":
            continue
        if tid not in cur:
            problems.append(f"test task removed: {tid}")
        elif cur[tid]["sha256"] != v["sha256"]:
            problems.append(f"test task changed: {tid}")
        elif cur[tid]["split"] != "test":
            problems.append(f"test task moved split: {tid}")
    for tid, v in cur.items():
        if v["split"] == "test" and tid not in lock:
            problems.append(f"test task added after freeze: {tid}")
    return problems


if __name__ == "__main__":
    if sys.argv[1:] == ["write"]:
        sys.exit(write())
    if sys.argv[1:2] == ["write-role"]:
        sys.exit(write_role(sys.argv[2]))
    probs = verify()
    print("\n".join(probs) if probs else "split lock OK")
    sys.exit(1 if probs else 0)
