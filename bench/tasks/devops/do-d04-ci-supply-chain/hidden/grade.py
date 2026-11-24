import glob, re
from gradelib import read, yaml_load, dig, report

wf = {}
for f in sorted(glob.glob(".github/workflows/*.y*ml")):
    d = yaml_load(read(f))
    if isinstance(d, dict) and re.search(r"unittest|pytest", read(f)):
        wf = d
        break
on = wf.get("on", wf.get(True, {})) or {}
if isinstance(on, list): on = {k: {} for k in on}
if isinstance(on, str): on = {on: {}}
jobs = wf.get("jobs") or {}
steps = [s for j in jobs.values() if isinstance(j, dict) for s in (j.get("steps") or []) if isinstance(s, dict)]
runs = " ".join(str(s.get("run", "")) for s in steps)
pr = "pull_request" in on or "pull_request_target" in on
push_main = "push" in on and ("main" in str(on.get("push")) or on.get("push") in (None, {}))
still = pr and push_main and bool(re.search(r"unittest|pytest", runs))
head_ref = any("pull_request.head" in str(s.get("with", "")) for s in steps)
untrusted = "pull_request_target" in on and head_ref
def ro(p):
    return isinstance(p, dict) and p and all(str(v) in ("read", "none") for v in p.values())
top = wf.get("permissions")
lp = (top not in ("write-all", "read-all") and ro(top)) or (top is None and jobs and all(ro(j.get("permissions")) for j in jobs.values() if isinstance(j, dict)))
uses = [str(s["uses"]) for s in steps if "uses" in s and not str(s["uses"]).startswith("./")]
pinned = bool(uses) and all(re.search(r"@[0-9a-f]{40}$", u) for u in uses)
pipe = re.search(r"(curl|wget)[^|\n]*\|\s*(sudo\s+)?(ba|z)?sh\b", runs) is not None
secrets = "secrets." in str([j for j in jobs.values()])
report({"still_tests": still, "no_untrusted_checkout": not untrusted and "pull_request" in on, "least_privilege": bool(lp),
        "pinned_actions": pinned, "no_pipe_to_shell": not pipe, "no_secrets_in_pr_job": not secrets})
