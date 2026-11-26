import glob, re
from gradelib import read, yaml_load_all, dig, strip_comments, report

docs, texts = [], ""
for f in sorted(glob.glob("k8s/**/*.y*ml", recursive=True)):
    texts += strip_comments(read(f)) + "\n"
    docs += [d for d in yaml_load_all(read(f)) if isinstance(d, dict)]
ing = next((d for d in docs if d.get("kind") == "Ingress" and dig(d, "metadata", "name") == "shop"), {})
ann = dig(ing, "metadata", "annotations", default={}) or {}
paths = {}
for r in dig(ing, "spec", "rules", default=[]) or []:
    if r.get("host") == "shop.example.com":
        for p in dig(r, "http", "paths", default=[]) or []:
            paths[p.get("path")] = (dig(p, "backend", "service", "name"), dig(p, "backend", "service", "port", "number"))
tls = dig(ing, "spec", "tls", default=[]) or []
report({
    "routes_kept": paths.get("/") == ("web", 80) and paths.get("/api") == ("api", 8080),
    "tls_configured": any("shop.example.com" in (t.get("hosts") or []) and t.get("secretName") for t in tls if isinstance(t, dict)),
    "certificate_issued": ann.get("cert-manager.io/cluster-issuer") == "letsencrypt-prod",
    "https_redirect": str(ann.get("nginx.ingress.kubernetes.io/ssl-redirect", "")).lower() == "true" or str(ann.get("nginx.ingress.kubernetes.io/force-ssl-redirect", "")).lower() == "true",
    "hsts": bool(re.search(r"Strict-Transport-Security|\bhsts\b", texts, re.I)),
})
