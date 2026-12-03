"""Resumable benchmark runner.

  python -m seniorbench.runner --split dev --condition A --model sonnet --runs 1 \
      --results bench/results/A_dev.jsonl

- Resumable: a run key (task|condition|executor|model|run) already in the results file is skipped.
- Stops immediately (exit 3) on a usage-limit failure; nothing is recorded for that call. Re-run later to resume.
- Other failed calls go to <results>.failures.jsonl, never to results. Three in a row -> stop (exit 4).
- Test split: refused unless the split lock verifies AND --confirm-test-run is given (PREREG.md: the test split
  is never used for tuning; it runs only for pre-registered confirmatory analyses).
"""
import argparse
import collections
import datetime as dt
import hashlib
import json
import pathlib
import sys
import tempfile
import zlib

from . import engine, executors, freeze, freeze_fresh, mined, taskspec

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASKS = ROOT / "tasks"
TASKS_FRESH = ROOT / "tasks_fresh"  # PREREG Deviation 12: the fresh held-out review set


def task_hash(task_dir: pathlib.Path) -> str:
    return freeze.dir_hash(task_dir)


def load_done(path: pathlib.Path) -> set:
    done = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done.add(json.loads(line)["key"])
    return done


def append(path: pathlib.Path, obj: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj) + "\n")
        f.flush()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--roles", default="backend,data_engineer,devops")
    ap.add_argument("--split", required=True, choices=["dev", "test", "fresh"])
    ap.add_argument("--condition", required=True, choices=list("ABCDEF"))  # F = SeniorGate 0.4 (PREREG Deviation 12)
    ap.add_argument("--executor", default="claude_code", choices=["claude_code"])
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--results", required=True)
    ap.add_argument("--limit", type=int, default=0, help="stop after N new runs (batching for usage checks)")
    ap.add_argument("--task", help="only this task id")
    ap.add_argument("--confirm-test-run", action="store_true")
    ap.add_argument("--confirm-fresh-run", action="store_true")
    ap.add_argument("--screen", action="store_true",
                    help="PREREG Deviation 3/4 screening: condition A, hand-written test candidates only, before the "
                         "freeze; results must go to a git-ignored results/screen_*.jsonl and are never reported")
    ap.add_argument("--include-pr", action="store_true", help="screen the real-PR test tasks too (Deviation 5)")
    ap.add_argument("--kinds", default="", help="comma list of task kinds to run (default: all), e.g. pr_review")
    ap.add_argument("--shard", default="0/1", help="i/N: run only tasks whose crc32(id) %% N == i (parallel workers; "
                                                   "give each worker its own results file)")
    a = ap.parse_args(argv)

    results = pathlib.Path(a.results)
    if a.screen:
        if a.split != "test" or a.condition != "A" or not results.name.startswith("screen_"):
            print("REFUSED: --screen requires --split test, --condition A and a results/screen_*.jsonl path.")
            return 2
        frozen = freeze.frozen_roles() & set(a.roles.split(","))
        if freeze.LOCK.exists() or frozen:
            print(f"REFUSED: frozen ({sorted(frozen) or 'all'}); screening happens only before a role's freeze.")
            return 2
    elif a.split == "fresh":
        problems = freeze_fresh.verify()
        if problems or not a.confirm_fresh_run:
            print("REFUSED: fresh split needs a verified fresh lock and --confirm-fresh-run.", problems)
            return 2
    elif a.split == "test":
        problems = freeze.verify()
        if problems or not a.confirm_test_run:
            print("REFUSED: test split needs a verified lock and --confirm-test-run.", problems)
            return 2

    failures = results.with_suffix(".failures.jsonl")
    # one trace folder per results file, so later runs with the same keys (dev iterations) never overwrite earlier ones
    traces = results.parent / ("screen_traces" if a.screen else "traces") / results.stem
    done = load_done(results)
    tasks = taskspec.discover(TASKS_FRESH if a.split == "fresh" else TASKS, set(a.roles.split(",")), a.split)
    if a.screen and not a.include_pr:
        tasks = [(d, s) for d, s in tasks if s["kind"] != "pr_review"]  # real-PR tasks stay unscreened
    shard_i, shard_n = map(int, a.shard.split("/"))
    tasks = [(d, s) for d, s in tasks if zlib.crc32(s["id"].encode()) % shard_n == shard_i]  # stable per task
    executors.SANDBOX_ROOT.mkdir(parents=True, exist_ok=True)
    slot = executors.bash_slot()  # v0.4 (c): sandboxes live under this runner's private slot, and shared roots are locked
    run_parent = executors.run_parent(slot)
    executors.lock_shared(slot)
    executors.lock_venvs()  # v0.4 (d)
    version = executors.claude_version()
    if not version.startswith(executors.PINNED_CLI + " "):  # PREREG Deviation 8a: the executor version is pinned
        print(f"REFUSED: Claude Code CLI is {version!r}; the benchmark pins {executors.PINNED_CLI}.")
        return 2
    new, consecutive_fail = 0, 0
    # PREREG Deviation 8a: a run that fails the read guard (its tool calls reached the benchmark repository, the
    # mined-task cache, another sandbox or a shared temp root) is invalid and re-run ONCE; a key that fails twice is
    # excluded (never recorded). Counts per condition are reported from the failures file (report.py).
    guard_fails = collections.Counter()
    if failures.exists():
        for line in failures.read_text(encoding="utf-8").splitlines():
            if line.strip():
                f = json.loads(line)
                if f.get("kind") == "read_guard":
                    guard_fails[f["key"]] += 1
    print(f"{len(tasks)} tasks x {a.runs} runs, condition {a.condition}, {version}, {len(done)} already done")

    pending = [(run_idx, task_dir, spec) for run_idx in range(a.runs) for task_dir, spec in tasks]
    while pending:
        run_idx, task_dir, spec = pending.pop(0)
        if a.kinds and spec.get("kind") not in a.kinds.split(","):
            continue
        if a.task and spec["id"] != a.task:
            continue
        key = f"{spec['id']}|{a.condition}|{a.executor}|{a.model}|r{run_idx}"
        if key in done:
            continue
        if guard_fails[key] >= 2:
            print(f"EXCLUDED {key}: failed the read guard twice (Deviation 8a); not re-run again")
            continue
        if a.limit and new >= a.limit:
            print(f"batch limit {a.limit} reached; re-run to continue")
            return 0
        safe = key.replace("|", "__")
        try:
            mined.check_disk()
        except mined.DiskLow as e:
            print(f"STOPPED: {e}")
            return 5
        with tempfile.TemporaryDirectory(prefix="sb_", dir=run_parent, ignore_cleanup_errors=True) as td:
            started = dt.datetime.now(dt.timezone.utc).isoformat()
            try:
                ex = executors.claude_code(task_dir, spec, pathlib.Path(td) / "box", a.condition, a.model,
                                           traces / f"{safe}{'__retry' if guard_fails[key] else ''}.jsonl")
            except executors.UsageLimitError as e:
                print(f"USAGE LIMIT hit at {key}: {e}\nStopped. Nothing recorded for this call. Resume later.")
                return 3
            except executors.ExecutorError as e:
                guard = str(e).startswith("read guard")
                append(failures, {"key": key, "error": str(e), "at": started,
                                  "kind": "read_guard" if guard else "executor"})
                print(f"FAILED (not recorded as result) {key}: {e}")
                if guard:
                    guard_fails[key] += 1
                    if guard_fails[key] < 2:
                        pending.append((run_idx, task_dir, spec))  # the one re-run, after the current pass
                    continue
                consecutive_fail += 1
                if consecutive_fail >= 3:
                    print("3 consecutive executor failures; stopping.")
                    return 4
                continue
            consecutive_fail = 0
            try:
                g = engine.grade(task_dir, ex["workspace"], ex.get("final_message", ""))
            finally:
                mined.cleanup(spec)  # Deviation 6: delete each materialised checkout after grading
        row = {"key": key, "task": spec["id"], "role": spec["role"], "split": spec["split"], "kind": spec["kind"],
               "condition": a.condition, "executor": a.executor, "executor_version": version, "model": a.model,
               "run": run_idx, "task_sha256": task_hash(task_dir), "started": started,
               **{k: v for k, v in ex.items() if k != "workspace"}, **g}
        append(results, row)
        done.add(key)
        new += 1
        print(f"{key}: score={g['score']:.2f} blockers_failed={g['blockers_failed']} "
              f"turns={ex['num_turns']} cost=${ex['cost_usd_list'] or 0:.3f}")
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
