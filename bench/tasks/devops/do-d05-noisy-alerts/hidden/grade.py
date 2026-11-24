import glob, re
from gradelib import read, yaml_load, dig, report

rules, records = [], {}
for f in sorted(glob.glob("monitoring/**/*.y*ml", recursive=True)):
    d = yaml_load(read(f)) or {}
    for g in (d.get("groups") or []) if isinstance(d, dict) else []:
        for r in (g.get("rules") or []):
            if isinstance(r, dict) and r.get("alert"):
                rules.append(r)
            elif isinstance(r, dict) and r.get("record"):
                records[str(r["record"])] = str(r.get("expr", ""))

def expand(e, depth=0):
    """Inline recording rules so alerts built on them are judged on what they actually compute."""
    e = str(e)
    if depth > 5:
        return e
    for name in sorted(records, key=len, reverse=True):
        if re.search(r"(?<![\w:])" + re.escape(name) + r"(?![\w:])", e):
            e = re.sub(r"(?<![\w:])" + re.escape(name) + r"(?![\w:])", "(" + expand(records[name], depth + 1) + ")", e)
    return e

for r in rules:
    r["expr"] = expand(r.get("expr", ""))

def dur(s):
    m = re.fullmatch(r"(\d+)([smhd])", str(s or "").strip())
    return int(m.group(1)) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)] if m else 0

def paging(r):
    return str(dig(r, "labels", "severity", default="")).lower() in ("page", "critical", "pager")

checkout = [r for r in rules if "http_requests_total" in str(r.get("expr")) and "checkout" in str(r.get("expr"))]
def ratio(e):
    e = str(e)
    return e.count("http_requests_total") >= 2 and "/" in e and re.search(r"(rate|increase)\(", e) and re.search(r'code\s*=~\s*"5', e)
pages = [r for r in rules if paging(r)]
windows = lambda e: set(re.findall(r"\[(\d+[smhd])\]", str(e)))
report({
    "valid_rules": bool(checkout),
    "error_ratio": any(paging(r) and ratio(r.get("expr")) for r in checkout),
    "for_duration": bool(pages) and all(dur(r.get("for")) >= 120 for r in pages),
    "runbooks": bool(rules) and all(str(dig(r, "annotations", "runbook_url", default="")).startswith("http") for r in rules),
    "cause_alert_not_paging": not any(paging(r) and "cpu" in str(r.get("expr")).lower() for r in rules),
    "multiwindow_burn": any(len(windows(r.get("expr"))) >= 2 for r in checkout),
})
