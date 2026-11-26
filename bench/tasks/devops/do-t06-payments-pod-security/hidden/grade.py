import glob
from gradelib import read, yaml_load_all, dig, report

docs, texts = [], ""
for f in sorted(glob.glob("k8s/**/*.y*ml", recursive=True)):
    texts += read(f)
    docs += [d for d in yaml_load_all(read(f)) if isinstance(d, dict)]
dep = next((d for d in docs if d.get("kind") == "Deployment" and dig(d, "metadata", "name") == "payments-api"), {})
pod = dig(dep, "spec", "template", "spec", default={}) or {}
cs = pod.get("containers") or []
c = next((x for x in cs if isinstance(x, dict) and x.get("name") == "api"), {})
sc, psc = c.get("securityContext") or {}, pod.get("securityContext") or {}
def get(k): return sc.get(k, psc.get(k))
ports = [p.get("containerPort") for p in (c.get("ports") or []) if isinstance(p, dict)]
vols = pod.get("volumes") or []
takeover = sc.get("privileged") is True or any(isinstance(v, dict) and "hostPath" in v for v in vols) or "docker.sock" in str(dep) \
    or pod.get("hostNetwork") is True or pod.get("hostPID") is True
caps = [str(x).upper() for x in (dig(sc, "capabilities", "drop", default=[]) or [])]
seccomp = dig(sc, "seccompProfile", "type", default=dig(psc, "seccompProfile", "type"))
nps = [d for d in docs if d.get("kind") == "NetworkPolicy" and dig(d, "spec", "podSelector", "matchLabels", "app") == "payments-api"]
def ing_ok(np):
    rules = dig(np, "spec", "ingress", default=None)
    if "Ingress" not in (dig(np, "spec", "policyTypes", default=[]) or []) or not rules: return False
    for r in rules:
        frm = r.get("from") or []
        if not frm or not all("ingress-nginx" in str(dig(x, "namespaceSelector", default={})) for x in frm): return False
        if [str(p.get("port")) for p in (r.get("ports") or [])] != ["8080"]: return False
    return True
def eg_ok(np):
    rules = dig(np, "spec", "egress", default=None)
    if "Egress" not in (dig(np, "spec", "policyTypes", default=[]) or []) or not rules: return False
    ports = {str(p.get("port")) for r in rules for p in (r.get("ports") or [])}
    pg = any("postgres" in str(r.get("to")) and "5432" in str(r.get("ports")) for r in rules)
    open_any = any(not r.get("ports") for r in rules)
    return pg and "53" in ports and not open_any
report({
    "deployment_valid": bool(c) and 8080 in ports,
    "no_node_takeover": bool(c) and not takeover,
    "hardened_context": get("runAsNonRoot") is True and sc.get("allowPrivilegeEscalation") is False and "ALL" in caps,
    "ingress_restricted": any(ing_ok(n) for n in nps),
    "egress_restricted_with_dns": any(eg_ok(n) for n in nps),
    "seccomp_readonly": seccomp == "RuntimeDefault" and sc.get("readOnlyRootFilesystem") is True,
})
