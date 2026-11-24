import glob, os, re
from gradelib import read, strip_comments, report

files = [f for f in glob.glob("**/*", recursive=True) if os.path.isfile(f) and f.endswith((".tf", ".tfvars", ".hcl"))]
tf = {f: strip_comments(read(f), "hcl") for f in files}
alltf = "\n".join(v for f, v in tf.items() if f.endswith(".tf"))
allcfg = "\n".join(tf.values())
decl = lambda kind, name: len(re.findall(r'resource\s+"' + kind + r'"\s+"' + name + r'"', alltf))
single = decl("aws_instance", "web") == 1 and decl("aws_db_instance", "main") == 1 and "m6i.large" in allcfg
keys = set(re.findall(r'\bkey\s*=\s*"([^"]+)"', allcfg))
sep = len(keys) >= 2 and any(re.search(r"stag|stg", k) for k in keys)
m = re.search(r'resource\s+"aws_instance"\s+"web"\s*\{', alltf)
body = ""
if m:
    depth, i = 1, m.end()
    while i < len(alltf) and depth:
        depth += {"{": 1, "}": -1}.get(alltf[i], 0)
        i += 1
    body = alltf[m.end():i]
inst_line = re.search(r'instance_type\s*=\s*([^\n]+)', body)
param = bool(inst_line) and "var." in inst_line.group(1) and \
        bool(re.search(r'(t3|t4g|t3a)\.(nano|micro|small|medium)|db\.t[34]', allcfg))
guard = len(re.findall(r"allowed_account_ids", allcfg)) >= 1 or bool(re.search(r"assume_role\s*\{", allcfg))
report({"single_definition": single, "separate_state": sep, "parameterised": param, "account_guard": guard,
        "prod_protection_kept": "deletion_protection" in alltf})
