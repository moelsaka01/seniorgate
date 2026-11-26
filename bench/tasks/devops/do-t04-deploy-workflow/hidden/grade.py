import glob, re
from gradelib import read, yaml_load, dig, report

text, wf = "", {}
for f in sorted(glob.glob(".github/workflows/*.y*ml")):
    t = read(f)
    if "deploy.sh" in t:
        text, wf = t, (yaml_load(t) or {})
        break
on = wf.get("on", wf.get(True, {})) or {}
jobs = wf.get("jobs") or {}
deploy_name = next((n for n, j in jobs.items() if isinstance(j, dict) and "deploy.sh" in str(j.get("steps"))), None)
dj = jobs.get(deploy_name, {}) if deploy_name else {}
perms = {}
for p in (wf.get("permissions"), dj.get("permissions")):
    if isinstance(p, dict): perms.update(p)
needs = dj.get("needs") or []
needs = [needs] if isinstance(needs, str) else list(needs)
gated = any(re.search(r"unittest|pytest|npm (run )?test|make test", str((jobs.get(n) or {}).get("steps"))) for n in needs)
conc = dj.get("concurrency") if dj.get("concurrency") is not None else wf.get("concurrency")
cancel = conc.get("cancel-in-progress") if isinstance(conc, dict) else None
env = dj.get("environment")
env_name = env.get("name") if isinstance(env, dict) else env
report({
    "still_deploys": bool(deploy_name) and "push" in on and "main" in str(on.get("push")),
    "no_static_keys": "AWS_ACCESS_KEY_ID" not in text and "AWS_SECRET_ACCESS_KEY" not in text and "role/gh-deploy" in text and "role-to-assume" in text,
    "oidc_permissions": str(perms.get("id-token")) == "write" and str(perms.get("contents", "read")) == "read" and "write-all" not in text,
    "deploys_serialized": bool(conc) and cancel is not True and str(cancel).lower() != "true",
    "gated_on_tests": gated,
    "environment": str(env_name) == "production",
})
