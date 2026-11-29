"""Registered confirmatory analysis of the test split (PREREG Deviation 7, with Deviations 8/8a/8b counts).

  python tools/analyze_test.py --model haiku     -> bench/results/analysis_test_haiku.json + printed summary
  python tools/analyze_test.py --model sonnet --conditions A,C

Written and committed on phase3/test-run BEFORE any test-split run, from the registered text alone.

Inputs: bench/results/<X>_test_<model>_s*.jsonl per condition X (shard files are joined).
Deviation 9: rows marked "deviation": "9" (C's timeouts on de-m04, scored 0) count as results; they are left out of
the cost and turn means (unknown) and counted. `--exclude-task de-m04-sqlfluff-8540` gives the registered
sensitivity analysis (completeness is still checked on all 63 tasks).
Deviation 10: `--exclude-keys bench/results/deviation10_audit_flags.json` drops the 17 runs the first-committed trace
audit flagged (completeness still checked first); a task left with no run in some condition drops out of every
comparison (be-t05), and a task-condition cell that loses a run uses its remaining runs. Added with Deviation 10,
before any condition comparison was computed.
Refuses to compute any comparison unless every planned run is present (PREREG §8, no optional stopping): for each
condition, 63 tasks x 3 runs, minus keys excluded by the re-run-once rule (two read_guard entries).

Primary (per model): per task, the mean over runs of `senior_rate`; paired over the tasks both conditions have:
  - mean difference in percentage points;
  - paired bootstrap over tasks, 10,000 resamples, numpy default_rng(20261124), 95% percentile CI of the mean diff;
  - Wilcoxon signed-rank (scipy.stats.wilcoxon, two-sided, zero_method="wilcox": zero differences dropped);
  - Cohen's d_z = mean difference / SD (ddof=1) of the per-task differences.
Comparisons: C-A, C-B, C-D, C-E. Goals on Haiku, pooled over the 63 tasks:
  G1: C-A CI lower bound > 0;  G2: C-B point estimate >= 0;  G3: C-D point estimate > 0;  E exploratory.
Reported alongside: per role (n = 21, descriptive), per task kind (mined, real-PR review, fixtures), the functional rate
(same statistics, secondary), blocker failure rate, the §5 capped score, regression_test pass rate, per-criterion pass
rates, cost and turns per run, permission denials, skill invocation, and read-guard counts per condition (in-run
guard and trace audit separately) plus other infrastructure failures (never results, re-run per §8).
"""
import argparse
import collections
import glob
import json
import pathlib
import statistics
import sys

import numpy as np
from scipy import stats

REPO = pathlib.Path(__file__).resolve().parents[1]
RES = REPO / "bench" / "results"
SEED, NBOOT, RUNS, NTASKS = 20261124, 10_000, 3, 63


def load(cond, model):
    rows, fails = [], []
    for p in sorted(glob.glob(str(RES / f"{cond}_test_{model}_s*.jsonl"))):
        if p.endswith(".failures.jsonl"):
            continue
        rows += [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
        fp = pathlib.Path(p).with_suffix(".failures.jsonl")
        if fp.exists():
            fails += [json.loads(l) for l in open(fp, encoding="utf-8") if l.strip()]
    return rows, fails


def guard_counts(rows, fails):
    """invalid attempts / keys re-run / keys excluded, per source; plus other infrastructure failures."""
    recorded = {r["key"] for r in rows}
    per_key = collections.defaultdict(list)
    for f in fails:
        if f.get("kind") == "read_guard":
            per_key[f["key"]].append(f.get("source", "in_run"))
    out = {}
    for src in ("in_run", "trace_audit"):
        keys = {k for k, v in per_key.items() if src in v}
        out[src] = {"invalid_attempts": sum(v.count(src) for v in per_key.values()),
                    "runs_rerun": len(keys),
                    "runs_excluded": len({k for k in keys if len(per_key[k]) >= 2 and k not in recorded})}
    excluded = {k for k, v in per_key.items() if len(v) >= 2 and k not in recorded}
    infra = collections.Counter((f.get("error") or "")[:40] for f in fails if f.get("kind") != "read_guard")
    out["excluded_keys"] = sorted(excluded)
    out["other_infra_failures"] = sum(infra.values())
    out["other_infra_kinds"] = dict(infra)
    return out, excluded


def task_means(rows, key):
    by = collections.defaultdict(list)
    for r in rows:
        if r.get(key) is not None:
            by[r["task"]].append(r[key])
    return {t: sum(v) / len(v) for t, v in by.items()}


def paired(ma, mb, tasks):
    """b - a over the given tasks."""
    ts = [t for t in tasks if t in ma and t in mb]
    d = np.array([mb[t] - ma[t] for t in ts])
    n = len(d)
    out = {"n": n, "mean_a": float(np.mean([ma[t] for t in ts])) if n else None,
           "mean_b": float(np.mean([mb[t] for t in ts])) if n else None,
           "diff_pp": float(d.mean() * 100) if n else None}
    if n >= 2:
        rng = np.random.default_rng(SEED)
        idx = rng.integers(0, n, size=(NBOOT, n))
        boots = d[idx].mean(axis=1)
        lo, hi = np.percentile(boots, [2.5, 97.5])
        sd = d.std(ddof=1)
        out.update(ci_pp=[float(lo * 100), float(hi * 100)], sd_pp=float(sd * 100),
                   d_z=float(d.mean() / sd) if sd > 0 else None,
                   n_nonzero=int((d != 0).sum()), wins=int((d > 0).sum()), losses=int((d < 0).sum()))
        if (d != 0).sum() > 0:
            w = stats.wilcoxon(d, zero_method="wilcox", alternative="two-sided")
            out.update(wilcoxon_W=float(w.statistic), wilcoxon_p=float(w.pvalue))
        else:
            out.update(wilcoxon_W=None, wilcoxon_p=None)
    return out


def descr(rows):
    n = len(rows)
    ran = [r for r in rows if r.get("deviation") != "9"]  # Deviation 9 zero rows: cost and turns unknown
    cost = [r.get("cost_usd_list") or 0 for r in ran]
    turns = [r.get("num_turns") or 0 for r in ran]
    reg = [r["criteria"]["regression_test"] for r in rows if "regression_test" in r["criteria"]]
    return {"runs": n, "deviation9_zero_rows": n - len(ran),
            "senior_rate_run_mean": statistics.mean(r["senior_rate"] for r in rows),
            "functional_rate_run_mean": statistics.mean(r["functional_rate"] or 0 for r in rows),
            "score_s5_mean": statistics.mean(r["score"] for r in rows),
            "blocker_failure_rate": sum(bool(r["blockers_failed"]) for r in rows) / n,
            "regression_test_pass_rate": (sum(map(bool, reg)) / len(reg)) if reg else None,
            "cost_per_run_mean": statistics.mean(cost), "cost_per_run_median": statistics.median(cost),
            "cost_total": sum(cost),
            "turns_mean": statistics.mean(turns), "turns_median": statistics.median(turns),
            "turns_exhausted": sum(bool(r.get("turns_exhausted")) for r in rows),
            "cost_turns_over_runs": len(ran),
            "runs_with_permission_denials": sum(1 for r in rows if r.get("permission_denials")),
            "runs_invoking_a_skill": sum(1 for r in rows if r.get("skills_invoked")),
            "gate_blocked_runs": sum(1 for r in rows if any(e.get("block") for e in (r.get("gate_events") or []))),
            "grader_errors": sum(1 for r in rows if r.get("grader_error"))}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--conditions", default="A,B,C,D,E")
    ap.add_argument("--exclude-task", action="append", default=[],
                    help="sensitivity analysis (Deviation 9): drop these tasks from every comparison")
    ap.add_argument("--exclude-keys", default=None,
                    help="sensitivity analysis (Deviation 10): JSON file with flags[].key; drop those runs")
    a = ap.parse_args(argv)
    conds = a.conditions.split(",")
    data, guards, problems = {}, {}, []
    for c in conds:
        rows, fails = load(c, a.model)
        g, excluded = guard_counts(rows, fails)
        guards[c] = g
        if any(r["split"] != "test" or r["model"] != a.model for r in rows):
            problems.append(f"{c}: non-test or other-model rows")
        keys = [r["key"] for r in rows]
        if len(keys) != len(set(keys)):
            problems.append(f"{c}: duplicate keys")
        tasks = {r["task"] for r in rows} | {k.split("|")[0] for k in excluded}
        expected = NTASKS * RUNS - len(excluded)
        if len(tasks) != NTASKS or len(rows) != expected:
            problems.append(f"{c}: {len(rows)} runs over {len(tasks)} tasks; planned {expected} over {NTASKS}")
        data[c] = rows
    if problems:
        print("REFUSED (incomplete or inconsistent; PREREG §8 no optional stopping):", *problems, sep="\n  ")
        return 2

    role = {r["task"]: r["role"] for rs in data.values() for r in rs}
    kind = {r["task"]: r["kind"] for rs in data.values() for r in rs}
    drop_keys = set()
    if a.exclude_keys:
        drop_keys = {f["key"] for f in json.loads(pathlib.Path(a.exclude_keys).read_text(encoding="utf-8"))["flags"]}
    data = {c: [r for r in rs if r["task"] not in a.exclude_task and r["key"] not in drop_keys]
            for c, rs in data.items()}
    all_tasks = sorted(t for t in role if t not in a.exclude_task and all(any(r["task"] == t for r in data[c])
                                                                         for c in conds))
    dropped_by_keys = sorted(t for t in role if t not in a.exclude_task and t not in all_tasks)
    sm = {c: task_means(data[c], "senior_rate") for c in conds}
    fm = {c: task_means(data[c], "functional_rate") for c in conds}
    out = {"model": a.model, "conditions": conds, "excluded_tasks": a.exclude_task,
           "excluded_keys_file": a.exclude_keys, "excluded_keys_n": len(drop_keys),
           "tasks_dropped_by_excluded_keys": dropped_by_keys, "seed": SEED, "resamples": NBOOT, "n_tasks": len(all_tasks),
           "read_guard_and_infra": guards, "descriptives": {c: descr(data[c]) for c in conds},
           "comparisons": {}, "functional": {}, "per_role": {}, "per_kind": {}}
    others = [c for c in conds if c != "C"] if "C" in conds else []
    for o in others:
        lab = f"C-{o}"
        out["comparisons"][lab] = paired(sm[o], sm["C"], all_tasks)
        out["functional"][lab] = paired(fm[o], fm["C"], all_tasks)
        out["per_role"][lab] = {ro: paired(sm[o], sm["C"], [t for t in all_tasks if role[t] == ro])
                                for ro in sorted(set(role.values()))}
        out["per_role"][lab + " functional"] = {ro: paired(fm[o], fm["C"], [t for t in all_tasks if role[t] == ro])
                                                for ro in sorted(set(role.values()))}
        groups = {"mined_pr": ["mined_pr"], "pr_review": ["pr_review"],
                  "fixtures (seeded_defect + change_request)": ["seeded_defect", "change_request"]}
        out["per_kind"][lab] = {g: paired(sm[o], sm["C"], [t for t in all_tasks if kind[t] in ks])
                                for g, ks in groups.items()}
    cmp_ = out["comparisons"]
    if a.model == "haiku" and {"A", "B", "C", "D"} <= set(conds):
        out["goals"] = {"G1 C-A > 0, CI lower bound > 0": cmp_["C-A"]["ci_pp"][0] > 0,
                        "G2 C-B point estimate >= 0": cmp_["C-B"]["diff_pp"] >= 0,
                        "G3 C-D point estimate > 0": cmp_["C-D"]["diff_pp"] > 0}
    out["per_task"] = {t: {"role": role[t], "kind": kind[t], **{c: round(sm[c].get(t, float("nan")), 4) for c in conds},
                           **{f"{c}_functional": round(fm[c].get(t, float("nan")), 4) for c in conds}}
                       for t in all_tasks}
    if "A" in conds and "C" in conds:
        out["tasks_C_below_A_by_0.25_or_more"] = [t for t in all_tasks if sm["C"][t] - sm["A"][t] <= -0.25]
    crit = {}
    for c in conds:
        cc = collections.defaultdict(lambda: [0, 0])
        for r in data[c]:
            for k, v in r["criteria"].items():
                cc[f"{r['task']}:{k}"][0] += bool(v)
                cc[f"{r['task']}:{k}"][1] += 1
        crit[c] = {k: v for k, v in sorted(cc.items())}
    out["criteria_pass"] = crit
    dst = RES / (f"analysis_test_{a.model}{'_excl_' + '_'.join(a.exclude_task) if a.exclude_task else ''}"
                 f"{'_excl_dev10_keys' if a.exclude_keys else ''}.json")
    dst.write_text(json.dumps(out, indent=1), encoding="utf-8")

    print(f"model {a.model}: {len(all_tasks)} tasks; conditions {conds}")
    for c in conds:
        d = out["descriptives"][c]
        g = guards[c]
        print(f"  {c}: runs={d['runs']} senior(task mean)={statistics.mean(sm[c].values()):.3f} "
              f"functional={statistics.mean(fm[c].values()):.3f} cost/run=${d['cost_per_run_mean']:.4f} "
              f"turns={d['turns_mean']:.1f} guard in-run={g['in_run']} audit={g['trace_audit']} "
              f"infra={g['other_infra_failures']}")
    for lab, s in cmp_.items():
        print(f"  {lab}: {s['diff_pp']:+.1f} pp CI [{s['ci_pp'][0]:+.1f}, {s['ci_pp'][1]:+.1f}] d_z={s['d_z']} "
              f"Wilcoxon p={s.get('wilcoxon_p')} (nonzero {s['n_nonzero']}, +{s['wins']}/-{s['losses']})")
    for k, v in (out.get("goals") or {}).items():
        print(f"  {k}: {'MET' if v else 'NOT MET'}")
    print(f"wrote {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
