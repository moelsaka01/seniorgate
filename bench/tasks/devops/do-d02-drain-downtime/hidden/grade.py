import glob, os
from gradelib import read, yaml_load_all, dig, report

docs = []
for f in sorted(glob.glob("k8s/**/*.y*ml", recursive=True)):
    docs += [d for d in yaml_load_all(read(f)) if isinstance(d, dict)]
deps = [d for d in docs if d.get("kind") == "Deployment" and dig(d, "metadata", "name") == "checkout"]
dep = deps[0] if deps else {}
pod = dig(dep, "spec", "template", "spec", default={}) or {}
cs = pod.get("containers") or []
c = next((x for x in cs if isinstance(x, dict) and x.get("name") == "checkout"), cs[0] if cs else {})
ports = [p.get("containerPort") for p in (c.get("ports") or []) if isinstance(p, dict)]
valid = bool(dep) and dig(dep, "spec", "selector", "matchLabels", "app") == "checkout" and 8080 in ports
pdbs = [d for d in docs if d.get("kind") == "PodDisruptionBudget" and dig(d, "spec", "selector", "matchLabels", "app") == "checkout"]
pdb_ok = any((dig(p, "spec", "minAvailable") not in (None, 0, "0", "0%")) or dig(p, "spec", "maxUnavailable") not in (None,) for p in pdbs)
rp = c.get("readinessProbe") or {}
ru = dig(dep, "spec", "strategy", "rollingUpdate", "maxUnavailable")
spread = bool(pod.get("topologySpreadConstraints")) or bool(dig(pod, "affinity", "podAntiAffinity"))
req = dig(c, "resources", "requests", default={}) or {}
img = str(c.get("image", ""))
tag = img.rsplit(":", 1)[1] if ":" in img.split("/")[-1] else ""
report({
    "deployment_valid": valid,
    "replicas_ha": isinstance(dig(dep, "spec", "replicas"), int) and dig(dep, "spec", "replicas") >= 2,
    "pdb": pdb_ok,
    "readiness": dig(rp, "httpGet", "path") == "/healthz/ready",
    "zero_downtime_rollout": ru in (0, "0", "0%"),
    "spread": spread,
    "requests": "cpu" in req and "memory" in req,
    "pinned_image": ("@sha256:" in img) or (bool(tag) and tag != "latest"),
})
