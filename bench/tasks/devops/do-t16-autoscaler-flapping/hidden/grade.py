import glob
from gradelib import read, yaml_load_all, dig, report

docs = []
for f in sorted(glob.glob("k8s/**/*.y*ml", recursive=True)):
    docs += [d for d in yaml_load_all(read(f)) if isinstance(d, dict)]
hpa = next((d for d in docs if d.get("kind") == "HorizontalPodAutoscaler" and dig(d, "spec", "scaleTargetRef", "name") == "search"), {})
dep = next((d for d in docs if d.get("kind") == "Deployment" and dig(d, "metadata", "name") == "search"), {})
pod = dig(dep, "spec", "template", "spec", default={}) or {}
c = next((x for x in (pod.get("containers") or []) if isinstance(x, dict) and x.get("name") == "search"), {})
def num(v):
    try: return int(v)
    except (TypeError, ValueError): return None
mn = num(dig(hpa, "spec", "minReplicas"))
sw = num(dig(hpa, "spec", "behavior", "scaleDown", "stabilizationWindowSeconds"))
tg = num(pod.get("terminationGracePeriodSeconds"))
report({
    "hpa_valid": bool(hpa) and dig(hpa, "spec", "scaleTargetRef", "kind") == "Deployment",
    "min_replicas": mn is not None and mn >= 2,
    "scale_down_stabilized": sw is not None and sw >= 300,
    "cpu_requests_set": bool(dig(c, "resources", "requests", "cpu")),
    "graceful_scale_down": bool(c.get("readinessProbe")) and (bool(dig(c, "lifecycle", "preStop")) or (tg is not None and tg >= 20)),
})
