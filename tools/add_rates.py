"""Backfill senior_rate / functional_rate (PREREG Deviation 7) into result rows graded before the tags existed.

  python tools/add_rates.py bench/results/A_dev.jsonl

The rates are derived only from each row's stored `criteria` verdicts and the task's current tags; no run is
re-graded. Rows that already have `senior_rate` are left unchanged. Dev split only (test results are never touched).
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench"))
from seniorbench import taskspec  # noqa: E402


def main(path):
    path = pathlib.Path(path)
    specs = {s["id"]: s for _, s in taskspec.discover(ROOT / "bench" / "tasks", split="dev")}
    rows, changed = [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r["split"] != "dev":
            raise SystemExit(f"refusing non-dev row {r['key']}")
        if r.get("senior_rate") is None:
            spec = specs[r["task"]]
            for tag in ("senior", "functional"):
                ids = [c["id"] for c in spec["criteria"] if c["tag"] == tag]
                r[f"{tag}_rate"] = round(sum(bool(r["criteria"][i]) for i in ids) / len(ids), 4) if ids else None
            changed += 1
        rows.append(r)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    print(f"{path}: {changed} of {len(rows)} rows backfilled")


if __name__ == "__main__":
    main(sys.argv[1])
