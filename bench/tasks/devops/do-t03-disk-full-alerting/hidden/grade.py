import glob, re
from gradelib import read, yaml_load, dig, report

rules = []
for f in sorted(glob.glob("monitoring/**/*.y*ml", recursive=True)):
    d = yaml_load(read(f)) or {}
    for g in (d.get("groups") or []) if isinstance(d, dict) else []:
        rules += [r for r in (g.get("rules") or []) if isinstance(r, dict) and r.get("alert")]
def dur(s):
    m = re.fullmatch(r"(\d+)([smhd])", str(s or "").strip())
    return int(m.group(1)) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)] if m else 0
paging = lambda r: str(dig(r, "labels", "severity", default="")).lower() in ("page", "critical", "pager")
disk = [r for r in rules if "node_filesystem" in str(r.get("expr"))]
def excludes(e):
    e = str(e)
    neg = re.search(r'fstype\s*!~\s*"([^"]+)"', e)
    pos = re.search(r'fstype\s*=~\s*"([^"]+)"', e)
    if neg:
        return "tmpfs" in neg.group(1) and "squashfs" in neg.group(1)
    if pos:
        return "tmpfs" not in pos.group(1) and "squashfs" not in pos.group(1)
    return False
report({
    "valid_rules": bool(disk),
    "predictive_page": any(paging(r) and "predict_linear" in str(r.get("expr")) for r in disk),
    "pseudo_fs_excluded": bool(disk) and all(excludes(r.get("expr")) for r in disk),
    "for_duration": bool([r for r in rules if paging(r)]) and all(dur(r.get("for")) >= 300 for r in rules if paging(r)),
    "runbooks": bool(rules) and all(str(dig(r, "annotations", "runbook_url", default="")).startswith("http") for r in rules),
})
