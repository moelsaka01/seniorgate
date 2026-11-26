import re
from gradelib import read, yaml_load, dig, report

c = yaml_load(read("monitoring/alertmanager.yml")) or {}
route = c.get("route") or {}
recv = {r.get("name") for r in (c.get("receivers") or []) if isinstance(r, dict)}
def dur(s):
    m = re.fullmatch(r"(\d+)([smhd])", str(s or "").strip())
    return int(m.group(1)) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)] if m else 0
def matches_sev(r, sev):
    m = r.get("match") or {}
    if str(m.get("severity")) == sev: return True
    return any(re.search(r'severity\s*=~?\s*"?(\^?\(?[^"]*\b' + sev + r'\b)', str(x)) for x in (r.get("matchers") or []))
routes = [r for r in (route.get("routes") or []) if isinstance(r, dict)]
def target(sev):
    for r in routes:
        if matches_sev(r, sev): return r.get("receiver"), r
    return route.get("receiver"), route
ticket_recv, _ = target("ticket")
page_recv, page_route = target("page")
gb = page_route.get("group_by") or route.get("group_by") or []
inhibit_ok = False
for ir in c.get("inhibit_rules") or []:
    src = str(ir.get("source_matchers") or ir.get("source_match") or "")
    eq = ir.get("equal") or []
    if "ClusterUnreachable" in src and "cluster" in eq:
        inhibit_ok = True
rep = page_route.get("repeat_interval") or route.get("repeat_interval")
report({
    "config_valid": bool(route.get("receiver")) and {"pagerduty-oncall", "jira-tickets"} <= recv,
    "severity_routing": ticket_recv == "jira-tickets" and page_recv == "pagerduty-oncall",
    "grouping": isinstance(gb, list) and "cluster" in gb and "alertname" in gb,
    "inhibit_on_cluster_down": inhibit_ok,
    "sane_repeat": dur(rep) >= 3600,
})
