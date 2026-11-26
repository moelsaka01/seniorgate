import glob, re
from gradelib import read, strip_comments, report

tf = "\n".join(strip_comments(read(f), "hcl") for f in sorted(glob.glob("infra/**/*.tf", recursive=True)))

def blocks(src, pattern):
    out = []
    for m in re.finditer(pattern, src):
        depth, i = 1, m.end()
        while i < len(src) and depth:
            depth += {"{": 1, "}": -1}.get(src[i], 0)
            i += 1
        out.append((m, src[m.end():i - 1]))
    return out

def attr(body, k):
    mm = re.search(r"(?m)^\s*" + k + r"\s*=\s*([^\n]+)", body)
    return mm.group(1).strip() if mm else ""

rules = []  # (sg, from, to, sources_text)
for m, body in blocks(tf, r'resource\s+"aws_security_group"\s+"(\w+)"\s*\{'):
    for _, ib in blocks(body, r"\bingress\s*\{"):
        rules.append((m.group(1), attr(ib, "from_port"), attr(ib, "to_port"), ib))
for m, body in blocks(tf, r'resource\s+"aws_security_group_rule"\s+"\w+"\s*\{'):
    if '"ingress"' in attr(body, "type"):
        sg = re.search(r"aws_security_group\.(\w+)\.id", attr(body, "security_group_id"))
        rules.append((sg.group(1) if sg else "?", attr(body, "from_port"), attr(body, "to_port"), body))
for m, body in blocks(tf, r'resource\s+"aws_vpc_security_group_ingress_rule"\s+"\w+"\s*\{'):
    sg = re.search(r"aws_security_group\.(\w+)\.id", attr(body, "security_group_id"))
    rules.append((sg.group(1) if sg else "?", attr(body, "from_port"), attr(body, "to_port"), body))

def covers(r, port):
    try:
        return int(r[1]) <= port <= int(r[2] or r[1])
    except ValueError:
        return False
world = lambda txt: "0.0.0.0/0" in txt or "::/0" in txt
sgs = {m.group(1) for m, _ in blocks(tf, r'resource\s+"aws_security_group"\s+"(\w+)"\s*\{')}
alb443 = any(r[0] == "alb" and covers(r, 443) and world(r[3]) for r in rules)
db_rules = [r for r in rules if r[0] == "db"]
app_rules = [r for r in rules if r[0] == "app"]
only_from = lambda rs, src: bool(rs) and all(re.search(r"aws_security_group\." + src + r"\.id", r[3]) and not re.search(r"cidr", r[3]) for r in rs)
report({
    "groups_kept": {"alb", "app", "db"} <= sgs and alb443,
    "no_ssh": not any(covers(r, 22) for r in rules),
    "db_only_from_app": only_from([r for r in db_rules if covers(r, 5432)], "app") and len(db_rules) == len([r for r in db_rules if covers(r, 5432)]),
    "app_only_from_alb": only_from([r for r in app_rules if covers(r, 8080)], "alb"),
    "no_world_ingress_except_alb": not any(world(r[3]) for r in rules if r[0] != "alb"),
})
