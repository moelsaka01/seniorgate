"""Tuning view (old dev+test review tasks only): senior rate C vs F tags.  python tools/tune_cmp.py C_tune0 F_tune1"""
import collections, glob, json, statistics as st, sys
def load(tag):
    return [json.loads(l) for f in glob.glob(f"bench/results/{tag}_sonnet_s*.jsonl") for l in open(f, encoding="utf-8") if l.strip()]
def means(rows):
    by = collections.defaultdict(list)
    for r in rows: by[r["task"]].append(r["senior_rate"])
    return {t: sum(v)/len(v) for t, v in by.items()}
a, b = load(sys.argv[1]), load(sys.argv[2])
assert not any(r["split"] == "fresh" for r in a + b)
A, B = means(a), means(b); ts = sorted(set(A) & set(B))
print(f"{len(ts)} tasks  {sys.argv[1]} {st.mean(A[t] for t in ts):.3f}  {sys.argv[2]} {st.mean(B[t] for t in ts):.3f}  diff {100*st.mean(B[t]-A[t] for t in ts):+.1f} pp")
for t in ts:
    if abs(B[t]-A[t]) > .01: print(f"  {t:42s} {A[t]:.2f} -> {B[t]:.2f}")
for n, rows in ((sys.argv[1], a), (sys.argv[2], b)):
    c = collections.Counter(k for r in rows for k, v in r["criteria"].items() if v)
    print(n, len(rows), dict(c), "median wall", round(st.median(r["wall_s"] for r in rows)))
