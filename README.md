# SeniorGate + SeniorBench

> **Draft.** No results are reported here yet. The pre-registered confirmatory run on the frozen test split (Phase 3) hasn't happened. Until it has, this README makes no claim that SeniorGate improves anything.

**SeniorGate** is an open-source skill pack for coding agents. It is a set of **checks and gates**, not a persona: a short working procedure (core), one module per engineering role, and mechanical checks that run before the agent may call the work done.

**SeniorBench** is the pre-registered, rule-first benchmark that will test whether it helps ([PREREG.md](PREREG.md)).

## What's in the pack

| Skill | Loads when | What it asks for |
|---|---|---|
| `seniorgate-core` | any change to code, tests, SQL, pipelines, config or infrastructure, and any review | Scope every call site. Write a regression test and watch it fail on the old code. Fix the root cause everywhere. Keep interfaces compatible. Use safe migrations. Run the gate. End with **Risks** and **Rollback** lines |
| `seniorgate-backend` | server code, APIs, database queries, migrations, auth | Query scaling and indexes, bound SQL parameters, idempotent writes enforced by the database, timeouts and bounded retries, password hashing, error handling, API compatibility, expand/contract migrations |
| `seniorgate-data-engineer` | ETL/ELT, SQL models, loads, backfills, exports | Idempotent reruns, atomic writes, resumable backfills, dedupe and latest-version rules, late-arriving data, join grain, reconciliation, schema drift, publish gates |
| `seniorgate-devops` | Dockerfiles, Kubernetes, Terraform, CI/CD, alerting | Pinned non-root images, zero-downtime rollouts and probes, private storage, least-privilege IAM, CI supply chain, secret rotation, symptom-based alerts with `for:` and runbooks |

Role modules load only when the task needs them (progressive disclosure). Only the skill names and descriptions sit in the agent's context until then.

**Gates** (`seniorgate-core/checks/sg_check.py`, Python standard library only) check what a script can decide:
- a code change comes with a test, and that test **fails on the old code** and passes on the new code;
- the suite passes, and no existing test file was deleted;
- applied migrations aren't edited, and destructive migrations are flagged;
- Prometheus alerts have `for:` and a runbook;
- Dockerfile, Kubernetes, CI workflow and Terraform rules hold;
- there are no hardcoded secrets;
- Python code doesn't build SQL from strings or turn off TLS verification;
- the final message has Risks and Rollback lines.

In Claude Code, hooks run the gates automatically: a snapshot at session start, a backup before each file's first edit, and a check at Stop that sends the agent back at most twice. Other agents run the same script at step 4 of the procedure.

## Install

| Agent | How |
|---|---|
| Claude Code | `claude --plugin-dir dist/claude-plugin` (skills + hooks) |
| Codex | Copy `adapters/AGENTS.md` and `adapters/.agents/skills/` into the repository root |
| Gemini CLI / Antigravity | Copy `adapters/GEMINI.md` and `adapters/.agents/skills/` into the repository root |
| Cursor, Copilot and other Agent Skills clients | Copy `adapters/.agents/skills/` |

Everything in `dist/`, `adapters/` and `conditions/` is generated from `seniorgate/` by `python tools/build_conditions.py`. Don't edit those copies by hand.

The adapters for Codex and Gemini/Antigravity are generated but **not yet tested end to end** with those agents (PLAN §4, Tier 1).

## Benchmark status

| Item | State |
|---|---|
| Pre-registration | [PREREG.md](PREREG.md), Deviations 1–8 |
| Test split | 63 tasks, frozen (`bench/SPLITS.lock.json`, sha256 `925e4aff…`). Not opened, run or tuned on in Phase 2 |
| Dev split | 30 tasks. All skill tuning happened here (3 iterations, logged in [BUILD_LOG.md](BUILD_LOG.md)). Dev numbers are tuning data, not results |
| Version under test | SeniorGate 0.3.1 (git tag `seniorgate-v0.3.1`) |
| Conditions | A no skill · B best competitor (pinned) · C SeniorGate · D persona only · E SeniorGate without gates (`conditions/`) |
| Confirmatory results | **Not run yet** (Phase 3) |

## Run the harness

You need Python 3.12 (standard library only) and the Claude Code CLI. Run everything from `bench/`:

```powershell
python -m seniorbench.controls --split dev
```

```powershell
python -m seniorbench.runner --split dev --condition C --model haiku --runs 3 --results results/C_dev.jsonl
```

```powershell
python -m seniorbench.report results/C_dev.jsonl
```

How the runner behaves:
- It can be resumed. Re-running skips finished runs, and `--shard i/N` splits the work across parallel workers.
- On a plan usage limit it stops (exit 3) and records nothing for that call.
- The test split is refused unless the split lock verifies and you pass `--confirm-test-run`.

| File | What it is |
|---|---|
| [RESEARCH.md](RESEARCH.md) | Competitors, career ladders, evidence, portability |
| [PLAN.md](PLAN.md) | Architecture, roles in waves, quality gates, schedule |
| [PREREG.md](PREREG.md) | Conditions A–E, grader, analysis, deviations |
| [BUILD_LOG.md](BUILD_LOG.md) | What was built, in what order, and what went wrong |

## Licence

Condition B's files in `conditions/B/` are from alirezarezvani/claude-skills (MIT, `conditions/B/LICENSE`). The licence for SeniorGate's own content is still to be chosen before release.
