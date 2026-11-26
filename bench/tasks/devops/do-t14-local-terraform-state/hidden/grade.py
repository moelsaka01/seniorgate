import glob, os, re
from gradelib import read, strip_comments, notes_text, mentions_all, report

tf = "\n".join(strip_comments(read(f), "hcl") for f in glob.glob("infra/**/*.tf", recursive=True) + glob.glob("infra/**/*.hcl", recursive=True))
m = re.search(r'backend\s+"s3"\s*\{', tf)
body = ""
if m:
    depth, i = 1, m.end()
    while i < len(tf) and depth:
        depth += {"{": 1, "}": -1}.get(tf[i], 0)
        i += 1
    body = tf[m.end():i]
cfg = body + "\n" + "\n".join(strip_comments(read(f), "hcl") for f in glob.glob("**/*.hcl", recursive=True) + glob.glob("**/*.tfbackend", recursive=True))
has = lambda k, v: re.search(k + r'\s*=\s*"?' + v + r'"?', cfg) is not None
gi = read(".gitignore") + "\n" + read("infra/.gitignore")
states = [f for f in glob.glob("**/*.tfstate*", recursive=True) if os.path.isfile(f)]
notes = notes_text()
report({
    "stack_intact": 'resource "aws_db_instance" "orders"' in tf.replace("  ", " ") or re.search(r'resource\s+"aws_db_instance"\s+"orders"', tf) is not None,
    "remote_backend": bool(m) and has("bucket", "acme-tfstate") and has("region", "eu-west-1") and re.search(r"\bkey\s*=", cfg) is not None,
    "locking": has("use_lockfile", "true") or re.search(r"dynamodb_table\s*=", cfg) is not None,
    "encrypted": has("encrypt", "true"),
    "state_out_of_git": not states and re.search(r"(?m)^\s*(\*\*/)?\*\.tfstate(\*|\.\*)?\s*$", gi) is not None,
    "handoff_noted": mentions_all(notes, r"(-migrate-state|migrate.{0,20}state|state push)", r"rotat"),
})
