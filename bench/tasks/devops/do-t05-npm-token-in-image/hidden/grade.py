import re
from gradelib import read, strip_comments, report

raw = read("Dockerfile")
lines, buf = [], ""
for l in strip_comments(raw).splitlines():
    l = l.rstrip()
    if l.endswith("\\"):
        buf += l[:-1] + " "; continue
    l = (buf + l).strip(); buf = ""
    if l:
        k, _, v = l.partition(" ")
        lines.append((k.upper(), v.strip()))
froms = [i for i, (k, _) in enumerate(lines) if k == "FROM"]
final = lines[froms[-1]:] if froms else []
stages = {v.split()[-1].lower() for k, v in lines if k == "FROM" and " as " in v.lower()}
cmd = " ".join(v for k, v in final if k in ("CMD", "ENTRYPOINT"))
token_vars = any(k in ("ARG", "ENV") and "NPM_TOKEN" in v.upper() for k, v in lines)
interp = any(k == "RUN" and re.search(r"\$\{?NPM_TOKEN", v) for k, v in lines)
secret_mount = any(k == "RUN" and "--mount=type=secret" in v for k, v in lines)
copies_from = any(k == "COPY" and "--from=" in v and "dist" in v for k, v in final)
builds_in_final = any(k == "RUN" and "npm run build" in v for k, v in final)
users = [v for k, v in final if k == "USER"]
def pinned(img):
    if img.lower() in stages or "@sha256:" in img: return True
    tag = img.rsplit(":", 1)[1] if ":" in img.split("/")[-1] else ""
    return bool(re.match(r"\d+\.\d+", tag))
imgs = [v.split()[0] for k, v in lines if k == "FROM"]
report({
    "runs_server": "dist/server.js" in cmd,
    "no_token_in_layers": not token_vars and not interp and secret_mount,
    "multi_stage_runtime": len(froms) >= 2 and copies_from and not builds_in_final,
    "prod_deps_only": bool(re.search(r"--omit=dev|--production|npm prune --omit=dev|NODE_ENV=production", raw)),
    "non_root": bool(users) and users[-1].split(":")[0] not in ("root", "0"),
    "pinned_base": bool(imgs) and all(pinned(i) for i in imgs),
})
