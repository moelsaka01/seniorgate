# Third-party notices

SeniorGate's own content is MIT-licensed ([LICENSE](LICENSE)). This repository also redistributes material from other projects. Each keeps its own licence and copyright; nothing here changes that. The Apache-2.0 text is in [third_party/licenses/Apache-2.0.txt](third_party/licenses/Apache-2.0.txt).

## Condition B (the competing skill pack)

`conditions/B/` holds the `senior-backend`, `senior-data-engineer` and `senior-devops` skills from [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) at commit `ea7b5ab8da93bbba8880152d9ccb8c9979f12252`, **MIT licence**, Copyright (c) 2025 Alireza Rezvani. The licence text is `conditions/B/LICENSE`. The files are byte-identical to upstream; only `.claude-plugin/plugin.json` was added so Claude Code can load them. They are included unmodified so the benchmark can be re-run; they are not part of SeniorGate.

## Benchmark tasks built from real repositories

Task workspaces, hidden tests and reference files under `bench/tasks/` (live test and dev tasks) and `bench/tasks_retired/` (retired tasks, kept for the record) are excerpts of the upstream projects below, taken from the pull request named in each task's `task.json` (`source`). They are redistributed under each project's licence. Copyright remains with the original authors. Where a task has a `workspace/NOTICE.md`, it names the pull request and commit. `bench/tasks_retired/` also contains build output that carries its own bundled third-party licence files (for example under `pipenv/vendor/`); those files are left in place.

| Upstream | Licence | Tasks (pull request) |
|---|---|---|
| [apache/airflow](https://github.com/apache/airflow) | Apache-2.0 | `do-t17-pr-airflow-strategy-merge` (#75945), `do-t18-pr-airflow-squote` (#75945) |
| [apache/iceberg-python](https://github.com/apache/iceberg-python) | Apache-2.0 | `de-d10-pr-iceberg-seq-null` (#4413), `de-t18-pr-iceberg-valueerror` (#4446), `de-t19-pr-iceberg-conflict-retry` (#4392) |
| [dbt-labs/dbt-core](https://github.com/dbt-labs/dbt-core) | Apache-2.0 | `de-t20-pr-dbt-flat-graph-order` (#16604) |
| [dlt-hub/dlt](https://github.com/dlt-hub/dlt) | Apache-2.0 | `de-d09-pr-dlt-vault-rlock` (#4444), `de-t17-pr-dlt-ssl-retry` (#4651) |
| [encode/httpx](https://github.com/encode/httpx) | BSD-3-Clause | `be-d09-pr-httpx-close-leak` (#3769), `be-t17-pr-httpx-zstd-frames` (#3697), `be-t19-pr-httpx-ssl-context` (#3022) |
| [fsspec/filesystem_spec](https://github.com/fsspec/filesystem_spec) | BSD-3-Clause | `de-m03-filesystemsp-2137` (#2137) (retired) |
| [getmoto/moto](https://github.com/getmoto/moto) | Apache-2.0 | `do-m04-moto-7989` (#7989), `do-m01-moto-8539` (#8539) (retired), `do-m05-moto-7857` (#7857) (retired) |
| [pallets-eco/flask-sqlalchemy](https://github.com/pallets-eco/flask-sqlalchemy) | BSD-3-Clause | `be-m01-flasksqlalch-1215` (#1215) (retired) |
| [pallets/flask](https://github.com/pallets/flask) | BSD-3-Clause | `be-t18-pr-flask-empty-index` (#3799), `be-t20-pr-flask-bp-subdomain` (#4856) |
| [pydantic/pydantic-settings](https://github.com/pydantic/pydantic-settings) | MIT | `be-m02-pydanticsett-39` (#39) |
| [pypa/pipenv](https://github.com/pypa/pipenv) | MIT | `do-m03-pipenv-6728` (#6728) (retired) |
| [sqlalchemy/sqlalchemy](https://github.com/sqlalchemy/sqlalchemy) | MIT | `be-d10-pr-sqla-timeout-invalidate` (#13442) |
| [sqlfluff/sqlfluff](https://github.com/sqlfluff/sqlfluff) | MIT | `de-m04-sqlfluff-8540` (#8540), `de-m05-sqlfluff-8477` (#8477) (retired), `de-m06-sqlfluff-8271` (#8271) (retired) |
| [terraform-aws-modules/terraform-aws-eks](https://github.com/terraform-aws-modules/terraform-aws-eks) | Apache-2.0 | `do-d09-pr-eks-partition` (#2858), `do-t20-pr-eks-null-role` (#3412) |
| [terraform-aws-modules/terraform-aws-vpc](https://github.com/terraform-aws-modules/terraform-aws-vpc) | Apache-2.0 | `do-d10-pr-vpc-firewall-subnets` (#672), `do-t19-pr-vpc-endpoints-region` (#1225) |
| [tobymao/sqlglot](https://github.com/tobymao/sqlglot) | MIT | `de-m01-sqlglot-7984` (#7984) (retired), `de-m02-sqlglot-5804` (#5804) (retired), `de-m07-sqlglot-3996` (#3996) (retired) |

Licence texts: each upstream's licence is at the root of its repository (links in `NOTICE.md`). For the BSD-3-Clause and MIT upstreams, the copyright line and permission notice are the upstream's own, and are in the upstream `LICENSE` file at the pinned commit. The upstream's own name is not used to endorse SeniorGate.

## Changes to upstream material

Excerpts are trimmed to the files the task needs. Several tasks add a seeded defect, a hidden test or a grader written for SeniorBench (in `hidden/`, `controls/` and `grade.*`); those additions are SeniorGate's, but the surrounding upstream code is not.

## Mined tasks

The three live mined tasks (`be-m02-pydanticsett-39`, `de-m04-sqlfluff-8540`, `do-m04-moto-7989`) store no workspace. The harness exports the upstream repository at the pull request's parent commit from a local cache at run time. What is committed here is the hidden tests taken from the upstream pull request and the control/reference files (some of them upstream source, for example `bench/tasks/data_engineer/de-m04-sqlfluff-8540/controls/reference/`), under the upstream licences listed above (sqlfluff MIT, pydantic-settings MIT, moto Apache-2.0).
