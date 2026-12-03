"""Mine the fresh held-out review set (PREREG Deviation 12). No model is run; filters are mechanical.

  python tools/mine_fresh.py search     # per curated repo: merged PRs since 2024-01-01 with a CHANGES_REQUESTED review
  python tools/mine_fresh.py inspect    # per PR: human change-requesting review, inline comments, diff size
Output: bench/mining/fresh_prs.jsonl, bench/mining/fresh_candidates.jsonl (every examined PR with its decision).
"""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MINING = ROOT / "bench" / "mining"
PERMISSIVE = {"MIT", "BSD-3-Clause", "BSD-2-Clause", "Apache-2.0", "ISC"}
SINCE = "2024-01-01"
USED = set(json.loads((MINING / "used_repos_before_v04.json").read_text()))

# role fixed by the curator before looking at any PR (PREREG Deviation 12)
REPOS = {
 "backend": ["tiangolo/fastapi", "encode/starlette", "encode/uvicorn", "pallets/werkzeug", "aio-libs/aiohttp",
             "litestar-org/litestar", "falconry/falcon", "psf/requests", "urllib3/urllib3", "redis/redis-py",
             "celery/celery", "encode/django-rest-framework", "strawberry-graphql/strawberry", "honojs/hono",
             "fastify/fastify", "gin-gonic/gin", "labstack/echo", "go-chi/chi", "nestjs/nest", "expressjs/express",
             "sanic-org/sanic", "tortoise/tortoise-orm", "sqlalchemy/alembic", "pydantic/pydantic", "grpc/grpc-go"],
 "data_engineer": ["pola-rs/polars", "duckdb/duckdb", "pandas-dev/pandas", "dask/dask", "PrefectHQ/prefect",
                   "dagster-io/dagster", "ibis-project/ibis", "apache/arrow", "apache/superset", "apache/beam",
                   "confluentinc/confluent-kafka-python", "dbt-labs/dbt-adapters", "meltano/meltano",
                   "airbytehq/airbyte", "delta-io/delta", "apache/hudi", "trinodb/trino", "apache/kafka",
                   "great-expectations/great_expectations", "pydata/xarray", "apache/datafusion", "lancedb/lancedb",
                   "sqlmesh/sqlmesh", "TobikoData/sqlmesh", "apache/spark", "dbt-labs/dbt-utils", "apache/flink"],
 "devops": ["helm/helm", "argoproj/argo-cd", "fluxcd/flux2", "prometheus/prometheus", "docker/compose",
            "terraform-aws-modules/terraform-aws-lambda", "terraform-aws-modules/terraform-aws-s3-bucket",
            "terraform-aws-modules/terraform-aws-rds", "terraform-aws-modules/terraform-aws-security-group",
            "terraform-aws-modules/terraform-aws-iam", "terraform-aws-modules/terraform-aws-alb",
            "kubernetes-sigs/kustomize", "cert-manager/cert-manager", "traefik/traefik", "aquasecurity/trivy",
            "open-policy-agent/opa", "prometheus-community/helm-charts", "bitnami/charts", "kedacore/keda",
            "istio/istio", "envoyproxy/envoy", "cloudposse/terraform-aws-components", "kubernetes/kubectl",
            "hashicorp/vault", "grafana/loki", "argoproj/argo-workflows", "kubernetes-sigs/cluster-api",
            "terraform-aws-modules/terraform-aws-ecs", "terraform-aws-modules/terraform-aws-autoscaling",
            "terraform-aws-modules/terraform-aws-kms", "terraform-aws-modules/terraform-aws-sns"],
}


def gh(path, accept=None):
    cmd = ["gh", "api", path]
    if accept:
        cmd += ["-H", f"Accept: {accept}"]
    cp = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if cp.returncode != 0:
        raise RuntimeError(cp.stderr[:200])
    return cp.stdout


def search(only_role=None, out_name="fresh_prs.jsonl", extra=None):
    import time
    out = MINING / out_name
    with out.open("w", encoding="utf-8") as f:
        for role, repos in {**REPOS, **(extra or {})}.items():
            if only_role and role != only_role:
                continue
            for repo in repos:
                if repo.lower() in USED:
                    print("skip used", repo)
                    continue
                try:
                    lic = (json.loads(gh(f"repos/{repo}")).get("license") or {}).get("spdx_id")
                except RuntimeError as e:
                    print("ERR repo", repo, e)
                    continue
                if lic not in PERMISSIVE:
                    print("licence", repo, lic)
                    continue
                q = f"repo:{repo}+is:pr+is:merged+review:changes_requested+merged:>={SINCE}"
                try:
                    items = json.loads(gh(f"search/issues?q={q}&per_page=40&sort=updated")).get("items", [])
                except RuntimeError as e:
                    print("ERR search", repo, e)
                    time.sleep(10)
                    continue
                print(repo, lic, len(items))
                for it in items:
                    f.write(json.dumps({"role": role, "repo": repo, "license": lic, "pr": it["number"],
                                        "title": it["title"], "author": it["user"]["login"]}) + "\n")
                time.sleep(2.5)


def inspect():
    prs = [json.loads(l) for l in (MINING / (sys.argv[2] if len(sys.argv) > 2 else "fresh_prs.jsonl")).read_text(encoding="utf-8").splitlines() if l.strip()]
    out = MINING / "fresh_candidates.jsonl"
    done = set()
    if out.exists():
        done = {(json.loads(l)["repo"], json.loads(l)["pr"]) for l in out.read_text(encoding="utf-8").splitlines() if l.strip()}
    with out.open("a", encoding="utf-8") as f:
        for p in prs:
            if (p["repo"], p["pr"]) in done:
                continue
            rec = dict(p)
            try:
                pr = json.loads(gh(f"repos/{p['repo']}/pulls/{p['pr']}"))
                rec["merged_at"] = pr.get("merged_at")
                reviews = json.loads(gh(f"repos/{p['repo']}/pulls/{p['pr']}/reviews?per_page=100"))
                bad = [r for r in reviews if r["state"] == "CHANGES_REQUESTED" and r["user"]["type"] == "User"
                       and r["user"]["login"] != p["author"] and not r["user"]["login"].endswith("[bot]")]
                if not pr.get("merged_at") or pr["merged_at"] < SINCE:
                    rec["decision"] = "reject"; rec["reason"] = "merged before 2024"
                elif not bad:
                    rec["decision"] = "reject"; rec["reason"] = "no human CHANGES_REQUESTED review"
                else:
                    rv = bad[0]
                    cs = json.loads(gh(f"repos/{p['repo']}/pulls/{p['pr']}/comments?per_page=100"))
                    mine = [c for c in cs if c.get("pull_request_review_id") == rv["id"] and not c.get("in_reply_to_id")
                            and (c.get("original_side") or c.get("side")) in (None, "RIGHT")]
                    commits = json.loads(gh(f"repos/{p['repo']}/pulls/{p['pr']}/commits?per_page=100"))
                    later = [c for c in commits if c["commit"]["committer"]["date"] > rv["submitted_at"]]
                    if not mine:
                        rec["decision"] = "reject"; rec["reason"] = "no inline comment in the change-requesting review"
                    elif not later:
                        rec["decision"] = "reject"; rec["reason"] = "no commits after the review"
                    else:
                        rec["decision"] = "candidate"
                        rec["review_id"] = rv["id"]
                        rec["reviewer"] = rv["user"]["login"]
                        rec["comments"] = [{"id": c["id"], "path": c["path"], "line": c.get("original_line") or c.get("line"),
                                            "commit": c["original_commit_id"], "body": c["body"][:700],
                                            "url": c["html_url"]} for c in mine[:6]]
                        rec["base"] = pr["base"]["sha"]
            except Exception as e:  # noqa: BLE001
                rec["decision"] = "error"; rec["reason"] = str(e)[:150]
            f.write(json.dumps(rec) + "\n")
            f.flush()
            print(p["repo"], p["pr"], rec["decision"], rec.get("reason", ""))


# second pass (backend had few hits): more backend repositories, curated before looking at any of their PRs
MORE_BACKEND = {"backend": [
    "django/django", "pallets/flask-login", "pallets/jinja", "encode/httpcore", "aio-libs/yarl", "hynek/structlog",
    "MagicStack/asyncpg", "psycopg/psycopg", "sqlalchemy/sqlalchemy-utils", "jazzband/django-redis",
    "django-extensions/django-extensions", "jazzband/django-debug-toolbar", "jazzband/djangorestframework-simplejwt",
    "axios/axios", "typeorm/typeorm", "prisma/prisma", "knex/knex", "sequelize/sequelize", "mongodb/node-mongodb-native",
    "square/okhttp", "spring-projects/spring-boot", "spring-projects/spring-security", "apache/tomcat", "netty/netty",
    "gorilla/mux", "jackc/pgx", "go-gorm/gorm", "grpc/grpc-java", "tokio-rs/axum", "hyperium/hyper", "actix/actix-web",
    "rails/rails", "sinatra/sinatra", "laravel/framework", "symfony/symfony", "dotnet/aspnetcore", "elastic/elasticsearch-py",
    "nats-io/nats-server", "rabbitmq/rabbitmq-server", "minio/minio-py", "boto/boto3", "aws/aws-sdk-pandas",
    "RedisLabs/redisraft", "valkey-io/valkey", "apache/kafka-clients", "ThreeMammals/Ocelot", "kataras/iris"]}

if __name__ == "__main__":
    if sys.argv[1] == "search2":
        search(out_name="fresh_prs_b.jsonl", extra=MORE_BACKEND, only_role="backend")
    else:
        {"search": search, "inspect": inspect}[sys.argv[1]]()
