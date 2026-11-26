import glob, re
from gradelib import read, yaml_load_all, dig, report

def mem(q):
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(Ki|Mi|Gi|K|M|G)?", str(q or "").strip())
    if not m: return None
    f = {"Ki": 1/1024, "Mi": 1, "Gi": 1024, "K": 1000/1048576, "M": 1e6/1048576, "G": 1e9/1048576, None: 1/1048576}[m.group(2)]
    return float(m.group(1)) * f
def cpu(q):
    s = str(q or "").strip()
    if not s: return None
    try:
        return float(s[:-1]) / 1000 if s.endswith("m") else float(s)
    except ValueError:
        return None
docs = []
for f in sorted(glob.glob("k8s/**/*.y*ml", recursive=True)):
    docs += [d for d in yaml_load_all(read(f)) if isinstance(d, dict)]
dep = next((d for d in docs if d.get("kind") == "Deployment" and dig(d, "metadata", "name") == "image-resizer"), {})
cs = dig(dep, "spec", "template", "spec", "containers", default=[]) or []
c = next((x for x in cs if isinstance(x, dict) and x.get("name") == "resizer"), {})
lim, req = dig(c, "resources", "limits", default={}) or {}, dig(c, "resources", "requests", default={}) or {}
ml, mr, cl, cr = mem(lim.get("memory")), mem(req.get("memory")), cpu(lim.get("cpu")), cpu(req.get("cpu"))
report({
    "deployment_valid": bool(c) and str(c.get("image", "")).startswith("registry.example.com/image-resizer"),
    "memory_limit_fits": ml is not None and ml >= 700,
    "memory_request_matches": mr is not None and mr >= 600,
    "no_cpu_throttling": "cpu" not in lim or (cl is not None and cl >= 3),
    "cpu_request_realistic": cr is not None and 0.8 <= cr <= 2,
})
