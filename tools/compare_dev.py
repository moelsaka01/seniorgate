"""Dev-split tuning view: compare two conditions' result files task by task (DEV ONLY; refuses test rows).

  python tools/compare_dev.py bench/results/A_dev_haiku.jsonl "bench/results/C1_dev_haiku*.jsonl"

Prints the paired senior-rate difference (task means over runs), per-criterion pass rates for both, and for every
task where the second condition misses a senior criterion: the criterion, how often, and what the gate flagged.
"""
import collections
import glob
import json
import statistics
import sys


def load(pattern):
    rows = []
    for f in sorted(glob.glob(pattern)):
        if f.endswith(".failures.jsonl"):
            continue
        rows += [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    if any(r["split"] != "dev" for r in rows):
        raise SystemExit("refusing: test-split rows present (tuning is dev only)")
    return rows


def task_means(rows, key="senior_rate"):
    by = collections.defaultdict(list)
    for r in rows:
        by[r["task"]].append(r[key])
    return {t: sum(v) / len(v) for t, v in by.items()}


def main(a_pat, b_pat):
    a, b = load(a_pat), load(b_pat)
    ma, mb = task_means(a), task_means(b)
    common = sorted(set(ma) & set(mb))
    diffs = [mb[t] - ma[t] for t in common]
    role = {r["task"]: r["role"] for r in a + b}
    print(f"A: {len(a)} runs, B: {len(b)} runs, {len(common)} paired tasks")
    print(f"senior rate  first={statistics.mean(ma[t] for t in common):.3f}  "
          f"second={statistics.mean(mb[t] for t in common):.3f}  diff={statistics.mean(diffs) * 100:+.1f} pp")
    for ro in sorted(set(role.values())):
        ts = [t for t in common if role[t] == ro]
        if not ts:
            continue
        print(f"  {ro:<14} first={statistics.mean(ma[t] for t in ts):.3f} second={statistics.mean(mb[t] for t in ts):.3f}"
              f"  diff={statistics.mean(mb[t] - ma[t] for t in ts) * 100:+.1f} pp")
    fa, fb = task_means(a, "functional_rate"), task_means(b, "functional_rate")
    print(f"functional   first={statistics.mean(fa[t] for t in common):.3f}  second={statistics.mean(fb[t] for t in common):.3f}")
    for lab, rs in (("first", a), ("second", b)):
        print(f"cost/run {lab}: ${statistics.mean((r['cost_usd_list'] or 0) for r in rs):.4f}  "
              f"turns/run: {statistics.mean((r['num_turns'] or 0) for r in rs):.1f}")
    inv = [r for r in b if r.get("skills_invoked")]
    print(f"second: runs that invoked a skill {len(inv)}/{len(b)}; gate blocked in "
          f"{sum(1 for r in b if any(e.get('block') for e in (r.get('gate_events') or [])))} runs")

    crit = collections.defaultdict(lambda: [[0, 0], [0, 0]])
    for i, rs in enumerate((a, b)):
        for r in rs:
            for k, v in r["criteria"].items():
                crit[(r["task"], k)][i][0] += bool(v)
                crit[(r["task"], k)][i][1] += 1
    print("\ntask-level changes (senior rate first -> second):")
    for t in common:
        if abs(mb[t] - ma[t]) > 1e-9:
            print(f"  {t:<38}{ma[t]:.2f} -> {mb[t]:.2f}")
    print("\nsecond condition misses (criterion pass first | second):")
    for (t, k), ((pa, na), (pb, nb)) in sorted(crit.items()):
        if nb and pb < nb:
            gate = collections.Counter(rule for r in b if r["task"] == t for e in (r.get("gate_events") or [])
                                       for rule in e.get("rules", []))
            print(f"  {t:<38}{k:<28}{pa}/{na} | {pb}/{nb}   gate={dict(gate) if gate else '-'}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
