import glob
from gradelib import read, yaml_load_all, dig, report

docs = []
for f in sorted(glob.glob("k8s/**/*.y*ml", recursive=True)):
    docs += [d for d in yaml_load_all(read(f)) if isinstance(d, dict)]
cj = next((d for d in docs if d.get("kind") == "CronJob" and dig(d, "metadata", "name") == "invoice-run"), {})
spec = cj.get("spec") or {}
job = dig(spec, "jobTemplate", "spec", default={}) or {}
pod = dig(job, "template", "spec", default={}) or {}
cs = pod.get("containers") or []
def num(v):
    try: return int(v)
    except (TypeError, ValueError): return None
sds, ads, bl = num(spec.get("startingDeadlineSeconds")), num(job.get("activeDeadlineSeconds")), num(job.get("backoffLimit"))
report({
    "cronjob_valid": spec.get("schedule") == "*/5 * * * *" and any(isinstance(c, dict) and c.get("name") == "invoices" for c in cs),
    "no_overlap": spec.get("concurrencyPolicy") == "Forbid",
    "no_catchup_storm": sds is not None and 0 < sds <= 300,
    "bounded_runtime": ads is not None and 0 < ads <= 3600,
    "no_automatic_reruns": bl == 0 and pod.get("restartPolicy") == "Never",
})
