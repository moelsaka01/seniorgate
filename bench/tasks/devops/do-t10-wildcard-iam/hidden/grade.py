import glob, re
from gradelib import read, strip_comments, report

tf = "\n".join(strip_comments(read(f), "hcl") for f in sorted(glob.glob("infra/**/*.tf", recursive=True)))
pol_area = re.sub(r'assume_role_policy\s*=\s*jsonencode\(\{.*?\}\)\s*\n', "", tf, flags=re.S)
strings = re.findall(r'"([^"]*)"', pol_area)
actions = [s for s in strings if re.match(r"^(s3|kms|\*)(:|$)", s)]
wild = any(a in ("s3:*", "kms:*", "*") or a.endswith(":*") for a in actions) or '"*"' in pol_area
def stmt_with(action):
    for blk in re.split(r"(?=\{\s*(?:Effect|effect|Sid|sid)\b)|(?=statement\s*\{)", pol_area):
        if action in blk:
            yield blk
obj = any(re.search(r"acme-reports-prod/reports/\*", b) for b in stmt_with("s3:GetObject")) and \
      any(re.search(r"acme-reports-prod/reports/\*", b) for b in stmt_with("s3:PutObject")) and \
      not re.search(r"acme-reports-prod/\*", pol_area)
lst = any(re.search(r"arn:aws:s3:::acme-reports-prod\"", b) and "s3:prefix" in b for b in stmt_with("s3:ListBucket"))
kms = any("aws_kms_key.reports.arn" in b and "kms:GenerateDataKey" in b for b in stmt_with("kms:Decrypt"))
report({
    "policy_present": bool(re.search(r'resource\s+"aws_iam_policy"\s+"app"', tf)) and "aws_iam_role_policy_attachment" in tf,
    "no_wildcards": bool(actions) and not wild,
    "objects_scoped": obj,
    "list_scoped": lst,
    "kms_for_reads_and_writes": kms,
})
