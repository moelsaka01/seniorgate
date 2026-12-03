"""Run benchmark shards in parallel with a STOP file checked between batches (not part of the harness).

  python tools/orchestrate.py --split dev --model haiku --conditions A,C --workers 4 --runs 3 --tag v04dev
Results go to bench/results/<cond>_<tag>_<model>_s<i>.jsonl (the runner is resumable: re-run to continue).
A file named bench/STOP stops new batches (the batches in flight finish). Each batch is --limit runs of one shard.
"""
import argparse
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
BENCH = ROOT / "bench"
STOP = BENCH / "STOP"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--conditions", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--batch", type=int, default=6)
    ap.add_argument("--roles", default="backend,data_engineer,devops")
    ap.add_argument("--task-filter", default=None, help="only this task id (testing)")
    ap.add_argument("--kinds", default="", help="task kinds (default all)")
    a = ap.parse_args()
    confirm = {"test": ["--confirm-test-run"], "fresh": ["--confirm-fresh-run"], "dev": []}[a.split]
    shards = list(range(a.workers))

    def logpath(cond, i):
        return BENCH / "results" / f"{cond}_{a.tag}_{a.model}_s{i}.log"

    def cmd(cond, i):
        c = [sys.executable, "-m", "seniorbench.runner", "--split", a.split, "--condition", cond, "--model", a.model,
             "--runs", str(a.runs), "--roles", a.roles, "--shard", f"{i}/{a.workers}", "--limit", str(a.batch),
             "--results", f"results/{cond}_{a.tag}_{a.model}_s{i}.jsonl"] + confirm
        if a.kinds:
            c += ["--kinds", a.kinds]
        if a.task_filter:
            c += ["--task", a.task_filter]
        return c

    active = {}
    todo = {i: list(a.conditions.split(",")) for i in shards}  # each shard works through all conditions in turn
    finished = {i: False for i in shards}
    while not all(finished.values()) or active:
        for i in shards:
            if finished[i] or i in active:
                continue
            if STOP.exists() or not todo[i]:
                finished[i] = True
                continue
            cond = todo[i][0]
            active[i] = (cond, subprocess.Popen(cmd(cond, i), cwd=BENCH, stdout=open(logpath(cond, i), "a"),
                                                stderr=subprocess.STDOUT))
        time.sleep(5)
        for i, (cond, p) in list(active.items()):
            rc = p.poll()
            if rc is None:
                continue
            del active[i]
            if rc == 0:
                log = logpath(cond, i).read_text(encoding="utf-8", errors="replace")
                if log.rstrip().endswith("done"):
                    todo[i].pop(0)  # this condition is finished for the shard
                continue
            print(f"shard {i} {cond}: exit {rc} (3 usage limit, 4 failures, 5 disk, 2 refused); stopping all", flush=True)
            STOP.write_text(f"exit {rc} in shard {i}")
    print("orchestrator finished" + (" (STOP file present)" if STOP.exists() else ""))


if __name__ == "__main__":
    main()
