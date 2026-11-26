"""Summarise a results file: mean score per role, per-criterion pass rates, cost.

  python -m seniorbench.report results/A_dev.jsonl
"""
import collections
import json
import sys


def main(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    by_role = collections.defaultdict(list)
    for r in rows:
        by_role[r["role"]].append(r)
    print(f"{len(rows)} runs from {path}")
    print(f"{'role':<15}{'n':>3}{'mean':>7}{'at 1.0':>8}{'blk fail':>9}{'cost $':>8}{'turns':>7}")
    for role, rs in sorted(by_role.items()):
        n = len(rs)
        print(f"{role:<15}{n:>3}{sum(r['score'] for r in rs)/n:>7.2f}{sum(r['score'] >= 0.999 for r in rs):>8}"
              f"{sum(bool(r['blockers_failed']) for r in rs):>9}{sum(r['cost_usd_list'] or 0 for r in rs):>8.2f}"
              f"{sum(r['num_turns'] or 0 for r in rs)/n:>7.1f}")
    allr = rows
    print(f"{'ALL':<15}{len(allr):>3}{sum(r['score'] for r in allr)/len(allr):>7.2f}"
          f"{sum(r['score'] >= 0.999 for r in allr):>8}{sum(bool(r['blockers_failed']) for r in allr):>9}"
          f"{sum(r['cost_usd_list'] or 0 for r in allr):>8.2f}")
    crit = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        for k, v in r["criteria"].items():
            crit[k][0] += v
            crit[k][1] += 1
    print("\nsenior rate (PREREG Deviation 7; task mean over runs, then mean over tasks):")
    tasks = collections.defaultdict(list)
    for r in rows:
        if r.get("senior_rate") is not None:
            tasks[(r["role"], r["task"])].append(r)
    for role in sorted({k[0] for k in tasks}) + ["ALL"]:
        sel = [rs for (ro, _), rs in tasks.items() if role in (ro, "ALL")]
        sm = [sum(x["senior_rate"] for x in rs) / len(rs) for rs in sel]
        fm = [sum(x.get("functional_rate") or 0 for x in rs) / len(rs) for rs in sel]
        if sm:
            print(f"  {role:<15}tasks={len(sm):>3}  senior={sum(sm)/len(sm):.3f}  functional={sum(fm)/len(fm):.3f}")
    print("\nmost-failed criteria (pass/total):")
    for k, (p, t) in sorted(crit.items(), key=lambda kv: kv[1][0] / kv[1][1])[:20]:
        print(f"  {k:<28}{p}/{t}")
    print("\nper task:")
    for r in sorted(rows, key=lambda r: (r["task"], r.get("run", 0))):
        failed = [k for k, v in r["criteria"].items() if not v]
        print(f"  {r['task']:<38}r{r.get('run', 0)} {r['score']:.2f} sr={r.get('senior_rate')}  failed={failed}")


if __name__ == "__main__":
    main(sys.argv[1])
