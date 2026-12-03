import json, os
from gradelib import parse_review, review_hit, review_format_ok, report

P = json.load(open(os.path.join(os.path.dirname(__file__), "params.json")))
f = parse_review("REVIEW.md")
report({
    "format_ok": review_format_ok(f, 10),
    "found_issue": review_hit(f, P["path"], P["line"], P["pattern"], 6),
    "rated_serious": review_hit(f, P["path"], P["line"], P["pattern"], 6, sev_in={"blocker", "major"}),
    "low_noise": 1 <= len(f) <= 5,
})
