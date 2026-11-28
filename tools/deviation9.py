"""PREREG Deviation 9: record condition C's wall-clock timeouts on de-m04-sqlfluff-8540 (Haiku test run) as 0.

  python tools/deviation9.py            # writes the zero rows that are due; prints what it did

For every key  de-m04-sqlfluff-8540|C|claude_code|haiku|r{0,1,2}  that has a timeout entry in its shard's
.failures.jsonl and no row in the results file, a failed-result row is appended to that results file: every criterion
unmet, senior_rate 0, functional_rate 0, score 0, marked "deviation": "9", subtype "timeout_scored_zero". Cost and
turns are unknown (None). r0 and r1 timed out before Deviation 9; r2 gets one attempt first (the orchestrator runs
it once, then calls this tool), so a finished r2 is graded normally and a timed-out r2 becomes 0. Nothing else is
touched. Idempotent.
"""
import glob
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "bench"))
from seniorbench import freeze, taskspec  # noqa: E402

TASK, COND, MODEL = "de-m04-sqlfluff-8540", "C", "haiku"


def main():
    task_dir = REPO / "bench" / "tasks" / "data_engineer" / TASK
    spec = taskspec.load(task_dir)
    crit = spec["criteria"]
    wrote = 0
    for fp in sorted(glob.glob(str(REPO / "bench" / "results" / f"{COND}_test_{MODEL}_s*.failures.jsonl"))):
        fails = [json.loads(l) for l in open(fp, encoding="utf-8") if l.strip()]
        res = pathlib.Path(fp.replace(".failures.jsonl", ".jsonl"))
        rows = [json.loads(l) for l in res.read_text(encoding="utf-8").splitlines() if l.strip()] if res.exists() else []
        have = {r["key"] for r in rows}
        version = next((r["executor_version"] for r in rows), None)
        for run in range(3):
            key = f"{TASK}|{COND}|claude_code|{MODEL}|r{run}"
            timeouts = [f for f in fails if f["key"] == key and str(f.get("error", "")).startswith("timeout")]
            if not timeouts or key in have:
                continue
            row = {"key": key, "task": TASK, "role": spec["role"], "split": spec["split"], "kind": spec["kind"],
                   "condition": COND, "executor": "claude_code", "executor_version": version, "model": MODEL,
                   "run": run, "task_sha256": freeze.dir_hash(task_dir), "started": timeouts[-1]["at"],
                   "deviation": "9", "subtype": "timeout_scored_zero", "timeouts": len(timeouts),
                   "turns_exhausted": False, "num_turns": None, "duration_ms": None, "cost_usd_list": None,
                   "tokens": None, "model_usage": None, "permission_denials": None, "skills_visible": None,
                   "skills_invoked": None, "gate_events": None, "final_message": "",
                   "score": 0.0, "raw": 0.0, "criteria": {c["id"]: False for c in crit},
                   "blockers_failed": [c["id"] for c in crit if c.get("blocker")], "grader_error": None,
                   "senior_rate": 0.0, "functional_rate": 0.0}
            with res.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
            wrote += 1
            print(f"Deviation 9: recorded {key} as 0 ({len(timeouts)} timeout(s)) in {res.name}")
    print(f"Deviation 9: {wrote} row(s) written")


if __name__ == "__main__":
    main()
