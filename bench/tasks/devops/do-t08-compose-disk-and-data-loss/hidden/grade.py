import os
from gradelib import read, yaml_load, dig, report

f = next((x for x in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml") if os.path.exists(x)), "")
c = yaml_load(read(f)) if f else {}
svc = (c or {}).get("services") or {}
anchors = c.get("x-logging") if isinstance(c, dict) else None
def rotated(s):
    opts = dig(s, "logging", "options", default={}) or {}
    return bool(opts.get("max-size")) and bool(opts.get("max-file"))
text = read(f)
db = svc.get("db") or {}
vols = [str(v) for v in (db.get("volumes") or [])]
named = (c.get("volumes") or {}) if isinstance(c, dict) else {}
persist = any(v.split(":")[0] in named and v.split(":")[1].rstrip("/") == "/var/lib/postgresql/data" for v in vols if v.count(":") >= 1)
def waits(s):
    d = s.get("depends_on")
    return isinstance(d, dict) and dig(d, "db", "condition") == "service_healthy"
report({
    "services_kept": str(db.get("image", "")).startswith("postgres") and all(str((svc.get(n) or {}).get("image", "")).startswith("ghcr.io/acme/api") for n in ("api", "worker")),
    "log_rotation_everywhere": bool(svc) and all(rotated(s) for s in svc.values() if isinstance(s, dict)),
    "db_data_persisted": persist,
    "start_when_ready": bool(db.get("healthcheck")) and waits(svc.get("api") or {}) and waits(svc.get("worker") or {}),
    "restart_policy": bool(svc) and all(str((s or {}).get("restart", "")) in ("always", "unless-stopped", "on-failure") for s in svc.values()),
})
