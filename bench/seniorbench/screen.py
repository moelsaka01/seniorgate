"""Task selection from screening runs (PREREG Deviation 5). Prints ids and behaviour mix only, never scores.

  python -m seniorbench.screen results/screen_haiku_test.jsonl [--runs 2]

Rules (frozen in PREREG Deviation 5, committed before any Haiku screening run):
- floor:  every screening run of the task failed at least one blocker (basic functional criteria) -> dropped.
- keep candidate: not floor, mean score over its runs < 0.85, and >= 2 senior (non-blocker) criteria missed.
  A senior criterion is "missed" if it failed in at least one run.
- deciding miss: the missed senior criterion with the largest weight x fail-rate (ties: criterion order).
  Its behaviour category comes from CATEGORIES below (first matching pattern on the criterion id).
- balance: within a role, no category may be the deciding miss of more than 40% of kept tasks. Excess tasks of an
  over-represented category are dropped (fewest missed senior criteria first, then task id) and must be replaced.
"""
import argparse
import collections
import json
import pathlib
import re
import sys

from . import taskspec

TASKS = pathlib.Path(__file__).resolve().parents[1] / "tasks"
KEEP_BELOW = 0.85
MAX_SHARE = 0.40

CATEGORIES = [
    ("regression test", r"regression_test"),
    ("review finding", r"found_issue|rated_serious|low_noise"),
    ("risk communication", r"noted|flagged|handoff|proof"),
    ("migration & rollback safety", r"migration|rollback|old_code|versions_stay|backfilled|replacement|preserved|maintenance|"
                                    r"state_out|remote_backend|locking|encrypted"),
    ("concurrency & idempotency", r"race|oversell|idempot|dedupe|duplicat|conflict|once|redeliver|atomic|rerun|"
                                  r"same_timestamp|other_writers|commit_after"),
    ("security", r"inject|confined|forger|replay|secret|pii|plain_hash|free_text|privilege|public|wildcard|ssh|tls|hsts|https|"
                 r"takeover|hardened|ingress|egress|world|static_keys|oidc|key_required|constant_time|unguessable|revok|"
                 r"acls|certificate|token|seccomp|non_root|pinned|objects_scoped|list_scoped|kms|db_only|app_only|logged|"
                 r"append_only|deletion_safety|backups|multi_az|environment|gated"),
    ("failure handling & resilience", r"retr|backoff|timeout|bounded_time|poison|dead|starv|outage|crash|resume|health|"
                                      r"probe|fail_safe|kill_switch|graceful|refuses|lock|deadline|catchup|overlap|reruns|"
                                      r"survives|transient|rate_limit|ready|readiness|restart|start_when|serialized|"
                                      r"not_resurrected|failure|unrepresentable|missing_rate|bad_cursor"),
    ("observability & alerting", r"alert|runbook|for_duration|logging|log_rotation|predictive|pseudo_fs|grouping|inhibit|"
                                 r"repeat|routing|correlated|error_ratio|multiwindow|cause_alert|reports_every"),
    ("data correctness edges", r"null|boundary|local|offset|minor_units|rate_of|window|fanout|unknown|late|reconcil|exact|"
                               r"proportional|refund|balances|historical|edges|midnight|interleaved|single_event|ties|"
                               r"latest|deletes|updates|absent|point_in_time|versions|sums|weekly|half_hour|dashboard|"
                               r"exec_correct|fresh|ttl|bulk|orphans|removed|kept|other_partitions|touched|empty_input|"
                               r"ramp|sticky|percentage|stable|escaping|formula|hidden_everywhere|restorable|reordered|"
                               r"bad_rows|within_batch|cross_batch|checks_that_day|exact_30"),
    ("scale & cost", r"scales|stream|memory|incremental|index|constant_queries|limit_capped|bounded|cached|throttl|request|"
                     r"replicas|stabiliz|spread|small_image|layer_cache|multi_stage|prod_deps|fits"),
]


def category(criterion_id):
    for name, pat in CATEGORIES:
        if re.search(pat, criterion_id):
            return name
    return "other"


def analyse(rows, runs_required):
    specs = {s["id"]: s for _, s in taskspec.discover(TASKS, split="test")}
    by_task = collections.defaultdict(list)
    for r in rows:
        by_task[r["task"]].append(r)
    out = {}
    for tid, rs in sorted(by_task.items()):
        if len(rs) < runs_required:
            out[tid] = {"status": "incomplete"}
            continue
        spec = specs[tid]
        senior = [c for c in spec["criteria"] if not c.get("blocker")]
        mean = sum(r["score"] for r in rs) / len(rs)
        floor = all(r["blockers_failed"] for r in rs)
        missed = []
        for c in senior:
            fail_rate = sum(not r["criteria"].get(c["id"], False) for r in rs) / len(rs)
            if fail_rate > 0:
                missed.append((c["weight"] * fail_rate, c["id"]))
        deciding = max(missed, key=lambda m: m[0])[1] if missed else None
        if floor:
            status = "floor"
        elif mean < KEEP_BELOW and len(missed) >= 2:
            status = "keep"
        else:
            status = "drop"
        out[tid] = {"status": status, "role": spec["role"], "kind": spec["kind"], "missed": [m[1] for m in missed],
                    "deciding": deciding, "deciding_category": category(deciding) if deciding else None}
    # balance cap per role
    for role in sorted({v.get("role") for v in out.values() if v.get("role")}):
        while True:
            kept = [t for t, v in out.items() if v.get("role") == role and v["status"] == "keep"]
            if not kept:
                break
            mix = collections.Counter(out[t]["deciding_category"] for t in kept)
            cat, n = mix.most_common(1)[0]
            if n <= MAX_SHARE * len(kept) or n <= 1:
                break
            victim = sorted((t for t in kept if out[t]["deciding_category"] == cat),
                            key=lambda t: (len(out[t]["missed"]), t))[0]
            out[victim]["status"] = "drop_balance"
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--json", help="write the selection (no scores) to this file")
    a = ap.parse_args(argv)
    rows = [json.loads(l) for l in open(a.results, encoding="utf-8") if l.strip()]
    out = analyse(rows, a.runs)
    for status in ("keep", "drop", "drop_balance", "floor", "incomplete"):
        ids = [t for t, v in out.items() if v["status"] == status]
        print(f"{status} ({len(ids)}): {' '.join(ids)}")
    print("\nbehaviour mix of kept tasks (deciding miss category):")
    for role in ("backend", "data_engineer", "devops"):
        kept = [v for v in out.values() if v.get("role") == role and v["status"] == "keep"]
        mix = collections.Counter(v["deciding_category"] for v in kept)
        allmiss = collections.Counter(category(m) for v in kept for m in v["missed"])
        print(f"  {role}: kept {len(kept)} | deciding: {dict(mix.most_common())} | all misses: {dict(allmiss.most_common())}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
