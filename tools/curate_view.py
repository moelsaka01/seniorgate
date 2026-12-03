"""Print one pre-filtered comment per candidate PR for curation (PREREG Deviation 12). Mechanical pre-filter only:
comment on a non-test, non-doc file, body >= 90 chars, not marked nit/typo/style. Usage: curate_view.py ROLE [skip n]"""
import json, re, sys, pathlib
M = pathlib.Path(__file__).resolve().parents[1] / "bench" / "mining"
role = sys.argv[1]
seen = {}
for f in ("fresh_candidates.jsonl",):
    for l in (M / f).read_text(encoding="utf-8").splitlines():
        r = json.loads(l); seen[(r["repo"], r["pr"])] = r
rows = [r for r in seen.values() if r["decision"] == "candidate" and r["role"] == role]
bad_path = re.compile(r"(^|/)(tests?|__tests__|spec|docs?|examples?)/|_test\.|test_|\.md$|\.rst$|\.txt$|CHANGELOG|\.lock$", re.I)
bad_body = re.compile(r"\b(nit|typo|nitpick|style|rename|naming|spelling|docstring|comment)\b", re.I)
cue = re.compile(r"(bug|break(s)?|crash|fail(s|ure)?|wrong|incorrect|leak|race|deadlock|null|npe|overflow|always|never|throw|exception|security|inject|unsafe|data loss|duplicate|missing|doesn't|does not|can't|cannot|KeyError|IndexError|TypeError|ValueError|swallow|silently|infinite|hang|timeout|regression|backward|compat|panic|unwrap|leaked|unclosed|retry|idempot|escape|traversal|truncat|off.by.one)", re.I)
n = 0
for r in rows:
    for c in r["comments"]:
        if bad_path.search(c["path"]) or len(c["body"]) < 90 or bad_body.search(c["body"][:120]) or not cue.search(c["body"]):
            continue
        print(f"[{r['repo']}#{r['pr']}] {c['path']}:{c['line']} id={c['id']}\n   {' '.join(c['body'].split())[:300]}")
        n += 1
        break
print(n, "of", len(rows))
