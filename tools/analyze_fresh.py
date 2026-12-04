"""Registered analysis of the fresh held-out review set (PREREG Deviation 12). Committed before any fresh run.

  python tools/analyze_fresh.py --model sonnet      (primary)
  python tools/analyze_fresh.py --model haiku       (secondary, reported in full)

Inputs: bench/results/<X>_fresh_<model>_s*.jsonl, X in A, D, C (SeniorGate 0.3.1) and F (SeniorGate 0.4).
Refuses to compute unless every planned run is present (tasks in bench/SPLITS.fresh.lock.json x 3 runs per condition,
minus keys excluded by the read-guard re-run-once rule). Statistics are exactly those of tools/analyze_test.py
(paired bootstrap 10,000 resamples seed 20261124, Wilcoxon signed-rank, d_z), imported from it.
Comparisons (b - a): F-A, F-D, F-C, C-A, C-D.  Goals on Sonnet, pooled:
  H-v1: F-D point estimate > 0;  H-v2: F-C point estimate >= 0;  H-v3: median wall-clock per run of F below C's
(wall-clock = `wall_s`, measured around the agent process incl. every result segment; falls back to summed duration_ms).
"""
import argparse
import collections
import glob
import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import analyze_test as at  # noqa: E402

REPO = at.REPO
RES = at.RES
RUNS = 3


def load(cond, model):
    rows, fails = [], []
    for p in sorted(glob.glob(str(RES / f"{cond}_fresh_{model}_s*.jsonl"))):
        if p.endswith(".failures.jsonl"):
            continue
        rows += [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
        fp = pathlib.Path(p).with_suffix(".failures.jsonl")
        if fp.exists():
            fails += [json.loads(l) for l in open(fp, encoding="utf-8") if l.strip()]
    return rows, fails


def wall(r):
    if r.get("wall_s") is not None:
        return r["wall_s"]
    return (r.get("duration_ms") or 0) / 1000.0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--conditions", default="A,D,C,F")
    ap.add_argument("--exclude-keys", default=None, help="JSON file with flags[].key (trace-audit sensitivity)")
    a = ap.parse_args(argv)
    conds = a.conditions.split(",")
    lock = json.loads((REPO / "bench" / "SPLITS.fresh.lock.json").read_text(encoding="utf-8"))["tasks"]
    ntasks = len(lock)
    data, guards, problems = {}, {}, []
    for c in conds:
        rows, fails = load(c, a.model)
        g, excluded = at.guard_counts(rows, fails)
        guards[c] = g
        if any(r["split"] != "fresh" or r["model"] != a.model for r in rows):
            problems.append(f"{c}: non-fresh or other-model rows")
        keys = [r["key"] for r in rows]
        if len(keys) != len(set(keys)):
            problems.append(f"{c}: duplicate keys")
        tasks = {r["task"] for r in rows} | {k.split("|")[0] for k in excluded}
        expected = ntasks * (5 if a.model == "sonnet" else RUNS) - len(excluded)  # PREREG note 10: Sonnet 5 runs, Haiku 3
        if len(tasks) != ntasks or len(rows) != expected:
            problems.append(f"{c}: {len(rows)} runs over {len(tasks)} tasks; planned {expected} over {ntasks}")
        data[c] = rows
    if problems:
        print("REFUSED (incomplete or inconsistent; no optional stopping):", *problems, sep="\n  ")
        return 2
    drop = set()
    if a.exclude_keys:
        drop = {f["key"] for f in json.loads(pathlib.Path(a.exclude_keys).read_text(encoding="utf-8"))["flags"]}
        data = {c: [r for r in rs if r["key"] not in drop] for c, rs in data.items()}
    role = {t: v["role"] for t, v in lock.items()}
    repo = {}
    for rs in data.values():
        for r in rs:
            repo[r["task"]] = r["task"].split("-")[2] if r["task"].count("-") >= 2 else r["task"]
    tasks = sorted(t for t in role if all(any(r["task"] == t for r in data[c]) for c in conds))
    sm = {c: at.task_means(data[c], "senior_rate") for c in conds}
    fm = {c: at.task_means(data[c], "functional_rate") for c in conds}
    out = {"model": a.model, "conditions": conds, "n_tasks": len(tasks), "excluded_keys_n": len(drop),
           "read_guard_and_infra": guards, "comparisons": {}, "per_role": {}, "wallclock": {}, "descriptives": {}}
    pairs = [("A", "F"), ("D", "F"), ("C", "F"), ("A", "C"), ("D", "C")]
    for b, c in pairs:
        if b in conds and c in conds:
            lab = f"{c}-{b}"
            out["comparisons"][lab] = at.paired(sm[b], sm[c], tasks)
            out["per_role"][lab] = {ro: at.paired(sm[b], sm[c], [t for t in tasks if role[t] == ro])
                                    for ro in sorted(set(role.values()))}
    for c in conds:
        rows = data[c]
        w = [wall(r) for r in rows]
        crit = collections.defaultdict(lambda: [0, 0])
        for r in rows:
            for k, v in r["criteria"].items():
                crit[k][0] += bool(v)
                crit[k][1] += 1
        out["wallclock"][c] = {"median_s": statistics.median(w), "mean_s": statistics.mean(w), "runs": len(w)}
        out["descriptives"][c] = {
            "senior_task_mean": statistics.mean(sm[c][t] for t in tasks),
            "functional_task_mean": statistics.mean(fm[c][t] for t in tasks),
            "cost_mean": statistics.mean(r.get("cost_usd_list") or 0 for r in rows),
            "cost_median": statistics.median(r.get("cost_usd_list") or 0 for r in rows),
            "turns_mean": statistics.mean(r.get("num_turns") or 0 for r in rows),
            "runs_with_segments_gt1": sum(1 for r in rows if (r.get("result_segments") or 1) > 1),
            "skill_invoked_runs": sum(1 for r in rows if r.get("skills_invoked")),
            "gate_blocked_runs": sum(1 for r in rows if any(e.get("block") for e in (r.get("gate_events") or []))),
            "permission_denials_runs": sum(1 for r in rows if r.get("permission_denials")),
            "criteria_pass": {k: v[0] / v[1] for k, v in sorted(crit.items())}}
    if {"A", "D", "C", "F"} <= set(conds):
        cm = out["comparisons"]
        out["goals"] = {"H-v1 F-D > 0": cm["F-D"]["diff_pp"] > 0, "H-v2 F-C >= 0": cm["F-C"]["diff_pp"] >= 0,
                        "H-v3 median wall-clock F < C": out["wallclock"]["F"]["median_s"] < out["wallclock"]["C"]["median_s"]}
    out["per_task"] = {t: {"role": role[t], **{c: round(sm[c][t], 4) for c in conds}} for t in tasks}
    dst = RES / f"analysis_fresh_{a.model}{'_excl_audit_keys' if a.exclude_keys else ''}.json"
    dst.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"model {a.model}: {len(tasks)} tasks")
    for c in conds:
        d = out["descriptives"][c]
        print(f"  {c}: senior={d['senior_task_mean']:.3f} functional={d['functional_task_mean']:.3f} "
              f"cost=${d['cost_mean']:.4f} turns={d['turns_mean']:.1f} median wall={out['wallclock'][c]['median_s']:.0f}s")
    for lab, s in out["comparisons"].items():
        print(f"  {lab}: {s['diff_pp']:+.1f} pp CI [{s['ci_pp'][0]:+.1f}, {s['ci_pp'][1]:+.1f}] d_z={s['d_z']} "
              f"Wilcoxon p={s.get('wilcoxon_p')} (+{s['wins']}/-{s['losses']})")
    for k, v in out.get("goals", {}).items():
        print(f"  {k}: {'MET' if v else 'NOT MET'}")
    print(f"wrote {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
