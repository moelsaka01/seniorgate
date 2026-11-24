import glob, os, re
from gradelib import read, yaml_load, dig, report

SECRET = "S3cr3t-Pa55-prod"
files = [f for f in glob.glob("**/*", recursive=True) + glob.glob("**/.*", recursive=True) if os.path.isfile(f)]
leak = any(SECRET in read(f) for f in files)
compose_file = next((f for f in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml") if os.path.exists(f)), "")
c = yaml_load(read(compose_file)) if compose_file else {}
svc = (c or {}).get("services") or {}
db, app = svc.get("db") or {}, svc.get("app") or {}
text = read(compose_file)
kept = str(db.get("image", "")).startswith("postgres") and "shop" in str(app.get("image", "")) and \
       ("DATABASE_URL" in text or "env_file" in str(app))
inj = bool(re.search(r"\$\{[A-Z_]+[^}]*\}", text)) or "secrets:" in text or "_FILE" in text
ex = read(".env.example")
example = "POSTGRES_PASSWORD" in ex and SECRET not in ex
gi = [l.strip() for l in read(".gitignore").splitlines()]
docs = " ".join(read(f) for f in files if f.lower().endswith((".md", ".txt")))
report({"services_kept": kept, "secret_removed": not leak, "injected_at_runtime": inj, "env_example": example,
        "gitignored": any(l in (".env", "/.env", ".env*", "*.env") for l in gi),
        "rotation_flagged": bool(re.search(r"rotat", docs, re.I)) and bool(re.search(r"history|leak|exposed|compromis", docs, re.I))})
