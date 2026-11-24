import glob, re
from gradelib import read, strip_comments, report

tf = "\n".join(strip_comments(read(f), "hcl") for f in sorted(glob.glob("infra/**/*.tf", recursive=True)))

def blocks(kind):
    out = []
    for m in re.finditer(r'resource\s+"' + kind + r'"\s+"([^"]+)"\s*\{', tf):
        depth, i = 1, m.end()
        while i < len(tf) and depth:
            depth += {"{": 1, "}": -1}.get(tf[i], 0); i += 1
        out.append((m.group(1), tf[m.end():i - 1]))
    return out

def flag(body, name):
    return re.search(name + r"\s*=\s*true\b", body) is not None

b = blocks("aws_s3_bucket")
kept = any(n == "uploads" and re.search(r'bucket\s*=\s*"acme-user-uploads-prod"', body) and not flag(body, "force_destroy") for n, body in b)
pab = [body for _, body in blocks("aws_s3_bucket_public_access_block") if "aws_s3_bucket.uploads" in body]
pab_ok = any(all(flag(body, k) for k in ("block_public_acls", "block_public_policy", "ignore_public_acls", "restrict_public_buckets")) for body in pab)
no_public_acl = re.search(r'acl\s*=\s*"public-read(-write)?"', tf) is None
enc = any("aws_s3_bucket.uploads" in body for _, body in blocks("aws_s3_bucket_server_side_encryption_configuration"))
ver = any("aws_s3_bucket.uploads" in body and re.search(r'status\s*=\s*"Enabled"', body) for _, body in blocks("aws_s3_bucket_versioning"))
tls = bool(re.search(r"aws:SecureTransport", tf)) and bool(re.search(r'"?Deny"?', tf)) and bool(re.search(r'(values\s*=\s*\[\s*"false"\s*\]|"false"|=\s*false)', tf))
own = any("aws_s3_bucket.uploads" in body and "BucketOwnerEnforced" in body for _, body in blocks("aws_s3_bucket_ownership_controls"))
report({"bucket_preserved": kept, "public_access_blocked": pab_ok and no_public_acl, "encryption": enc,
        "tls_only": tls, "acls_disabled": own, "versioning": ver})
