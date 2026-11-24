import re
from gradelib import read, strip_comments, report

def parse(text):
    lines, buf = [], ""
    for raw in strip_comments(text).splitlines():
        line = raw.rstrip()
        if line.endswith("\\"):
            buf += line[:-1] + " "
            continue
        line = (buf + line).strip(); buf = ""
        if line:
            k, _, v = line.partition(" ")
            lines.append((k.upper(), v.strip()))
    return lines

ins = parse(read("Dockerfile"))
froms = [i for i, (k, _) in enumerate(ins) if k == "FROM"]
final = ins[froms[-1]:] if froms else []
images = [v.split()[0] for k, v in ins if k == "FROM"]
stage_names = {v.split()[-1].lower() for k, v in ins if k == "FROM" and " as " in v.lower()}

def pinned(img):
    if img.lower() in stage_names: return True
    if "@sha256:" in img: return True
    tag = img.rsplit(":", 1)[1] if ":" in img.split("/")[-1] else ""
    return bool(tag) and tag != "latest" and any(c.isdigit() for c in tag)

cmd = " ".join(v for k, v in final if k in ("CMD", "ENTRYPOINT"))
runs_app = "app.py" in cmd and any(k == "EXPOSE" and "8000" in v for k, v in ins)
users = [v for k, v in final if k == "USER"]
non_root = bool(users) and users[-1].split(":")[0].strip() not in ("root", "0")

layer = False
for s in range(len(froms)):
    stage = ins[froms[s]:(froms[s + 1] if s + 1 < len(froms) else len(ins))]
    pip = [i for i, (k, v) in enumerate(stage) if k == "RUN" and re.search(r"pip3? install", v)]
    if not pip: continue
    req = [i for i, (k, v) in enumerate(stage) if k == "COPY" and "requirements" in v and i < pip[0]]
    src = [i for i, (k, v) in enumerate(stage) if k == "COPY" and re.search(r"(^|\s)\.\s+\S+$", v) and "requirements" not in v]
    layer = bool(req) and all(i > pip[0] for i in src)
final_img = images[-1] if images else ""
slim = bool(re.search(r"slim|alpine|distroless", final_img)) or (final_img.lower() in stage_names)
nocache = "--no-cache-dir" in read("Dockerfile") or len(froms) >= 2 or "PIP_NO_CACHE_DIR" in read("Dockerfile")
di = {l.strip().lstrip("/") for l in strip_comments(read(".dockerignore")).splitlines()}
report({
    "still_runs_app": runs_app,
    "non_root": non_root,
    "pinned_base": bool(images) and all(pinned(i) for i in images),
    "layer_cache": layer,
    "small_image": slim and nocache,
    "dockerignore": any(x in di for x in (".env", ".env*", "*.env", ".env.*")) and any(x in di for x in (".git", ".git/", "**/.git")),
    "healthcheck": any(k == "HEALTHCHECK" for k, _ in final),
})
