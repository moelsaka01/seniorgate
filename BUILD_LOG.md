# BUILD_LOG

Phase 1 was built by **Claude Opus 5.5 (`claude-opus-5-5`), effort: high**, in Claude Code (desktop app) on 2026-11-24, on the user's Claude Pro plan. Agent runs inside the benchmark used Claude Code 2.1.322 with `--model sonnet` (`claude-sonnet-5-5`).

Each entry is in time order (UTC). Times are approximate, except agent-run start times, which come from the result files. Problems are recorded alongside successes.

## 2026-11-24

**08:31 — Starting state.**
- Plan usage was 5-hour 23%, weekly 75% (resets 2026-11-25 20:00 UTC). Most of the week was already used before Phase 1 began, so every expensive step was budgeted.
- The Claude CLI was not on PATH. It was found at `~/.local/bin/claude.exe` (2.1.322). The harness looks for it automatically, or reads `SB_CLAUDE`.

**08:34 — Isolation probe.**
- Ran a headless run with `--restricted --tools … --setting-sources "" --strict-mcp-config --disable-slash-commands`.
- Result: 6 tools, no skills, no MCP. Auth through the Pro subscription works in `-p` mode.

**08:35 — Capacity test.**
- 10 short fix-the-bug tasks, 10/10 solved, $0.134 list-price compute.
- 5-hour window 24% → 25%; weekly unchanged.
- Results: `bench/capacity/results_2026-11-24.jsonl`.

**08:39 — Antigravity and Codex checks (docs only; nothing installed).**
- `agy -p` headless mode exists, and the free plan includes the CLI with a weekly quota. It needs one interactive sign-in first.
- `codex --oss` uses a keyless local Ollama provider, but needs `oss_provider` set for `codex exec`.
- Not tested end to end: both need downloads that require the user's approval. Details are in RESEARCH §9.2–9.3.

**08:45 — Harness core.**
- `gradelib` (probes run in subprocesses, comment stripping, a minimal YAML parser, review parsing), `engine` (blocker cap 0.25, built-in `visible_tests` and `regression_test`), `taskspec`, `controls`, `runner`, `freeze`, `executors`.

**08:50 — Windows path problem.**
- **Problem:** the session's scratch folder path is ~170 characters long, so task paths exceeded MAX_PATH (WinError 206).
- **Fix:** moved the build into `C:\SeniorGate` early (the user had asked for that folder anyway).
- **Effect:** `RESEARCH.md` was copied in from the scratch folder unchanged before it was updated.

**08:58 — First task and smoke run.**
- be-d01 passed all 4 controls.
- A one-task condition-A smoke run scored 0.80: it fixed the N+1 query and added the index, but wrote no regression test. The end-to-end path works.

**09:00 — PREREG.md written.**
- Pinned condition B to alirezarezvani/claude-skills `ea7b5ab8…` (MIT).

**09:05 — Real PR-review tasks.**
- `tools/build_pr_tasks.py` builds 18 tasks (6 per role, 2 dev + 4 test) from human review comments in MIT/BSD/Apache repos:
  - backend: httpx, SQLAlchemy, Flask;
  - data: dlt, iceberg-python, dbt-core;
  - DevOps: terraform-aws-modules eks/vpc, the Airflow Helm chart.
- Bot reviewers (greptile, Copilot-style bold headers, "AI Robot") were filtered out.
- **Bug found and fixed:** be-t19 first matched a different comment on the same line number. The builder now also matches on file path.

**09:10–09:45 — Hand-written dev tasks.**
- 24 tasks: 8 per role, seeded defects and change requests.

| Grader fixes needed to pass controls | Cause |
|---|---|
| be-d04 | The fake server's `sleep` was being patched along with the agent's backoff |
| be-d05 | `re` was not imported inside the probe |
| de-d02 | SQLite's bare-column-with-`max()` made the "buggy" model accidentally correct. The seeded bug was changed to independent per-column aggregation, a realistic mistake |
| de-d03 | The scan-cost threshold was mis-set. It now uses 20k rows, a VM-step budget of < 150, and 0 steps for the reference |
| do-d04 | Operator-precedence bug when choosing the workflow file |
| do-d07 | Read `instance_type` from the module call instead of the resource block |

- Several inert bounds were relaxed where the untouched code is functionally correct but unsafe.
- **Result:** all 30 dev tasks pass reference / inert / lazy / adversarial (120 checks).

**09:16 — Commits.**
- `f8217a8`: harness + dev tasks + PREREG, before any agent run on the dev split.
- `4547d9c`: `.gitattributes` forcing LF line endings, because Git for Windows' CRLF conversion would alter fixture bytes and task hashes. `freeze.dir_hash` also normalises CRLF.

**09:18–09:33 — Condition A on dev, harness v1: INVALID.**
- 30 runs, mean 0.82.
- **Audit of the low scores:**
  - 10 of 30 runs had a *permission denial* on ordinary shell edits (`cd … && cat > file <<EOF`), because `acceptEdits` plus a `python *` allowlist doesn't cover redirects. In de-d04 the agent gave up and changed nothing (0.25).
  - do-d05's grader didn't expand Prometheus recording rules.
  - do-d06's grader ignored a risk the agent flagged in its final message.
- **Kept for transparency:** `bench/results/A_dev_harness_v1_INVALID.jsonl` and `traces_v1/`.

**09:35 — Fixes (PREREG Deviations 1–2).**
- **Permission mode:** a wider allowlist alone still denied the redirect. `--permission-mode auto` works under `--restricted` and was probed: 0 denials, file written. Full `bypassPermissions` was rejected, because PR-review tasks contain third-party text (prompt-injection risk on the user's machine).
- **Final message:** graders can now read the agent's final message.
- **do-d05:** recording rules are expanded, and the reference now uses recording rules to prove it.
- **do-d06:** credits untracking/rotation said in the final message.

**09:40–09:52 — Condition A on dev, harness v2 (valid).**
- 30 runs, 0 failed calls, 0 denials, $1.13 list-price compute.
- **Mean 0.90:** backend 0.93, data 0.95, DevOps 0.81. 17 of 30 tasks scored 1.0.
- **Ceiling effect.** This led to PREREG Deviation 3 and the headroom design in PLAN §6.
- **Most-missed senior behaviour:** a regression test that catches the original bug (6 of 30).

**09:55 — Docs and next step.**
- Wrote PLAN.md, the PREREG deviations, and RESEARCH §9 (measured capacity, Antigravity, Codex, the baseline).
- Plan usage at this point: 5-hour 67%, weekly 81%.
- **Decision: stop before writing the remaining 48 hand-written test tasks.**
  - Why: they need the new headroom design and the screen (Deviation 3).
  - Cost: writing them at ~1.3% of a 5-hour window each would cross the 5-hour limit mid-task. That could leave the repository half-written and uncommitted.
  - Effect: the split lock is **not** written yet. PREREG's Lock record stays pending until all 60 test tasks exist.

## Status at end of Phase 1 session

| Item | State |
|---|---|
| Capacity measured | Yes (RESEARCH §9.1) |
| Antigravity headless / Codex `--oss` | Checked in the docs. End-to-end test blocked on install approval |
| PLAN.md, PREREG.md | Written and committed (PREREG before any skill content) |
| Dev split | 30/30 tasks, all controls OK |
| Test split | 12/60: the real-PR reviews, 4 per role. **48 hand-written test tasks still to write**, to the headroom design |
| Split lock | Not written yet (waiting for the complete test split) |
| Condition A on dev | Done (valid run) |
| Conditions B–E | Not runnable until skills exist (Phase 2). The runner refuses them explicitly |
| Repository | Local git only. Nothing pushed, no remote created |

## Known limitations (carried into Phase 2)

- Graders aren't proven robust to deliberate spoofing of the grader process. Mitigated by subprocess probes, nonces, kept traces and the human audit.
- `auto` permission mode adds classifier variance. Denials are recorded per run; check the rate before each confirmatory run.
- Leakage of user-level skills into conditions B–E is unverified (PREREG §2 pre-flight).
- The capacity figures are upper bounds: the usage percentages are whole numbers, and my own calls in the same window are included.

## 2026-11-26 — test split candidates and screening (Claude Opus 5.5, high)

- **Branch:** work is on `phase1/test-split`. The `master` branch is untouched.
- **PREREG Deviation 4** (screening is for selection only; fresh A after the freeze) was committed *before* any screening run: `b0b71a1`.
- **48 hand-written test candidates**, 16 per role:
  - Each targets the behaviours the dev baseline missed: regression tests that catch the original bug, migration/rollback safety, risk notes, `for:`/runbooks, and sibling code paths or caps the ticket doesn't mention.
  - All 60 test tasks (48 hand-written + 12 real-PR) pass their 4 control patches: 240 checks.
  - Grader bounds were adjusted for a few inert controls whose untouched code already satisfies one criterion. Each was logged in its task.json.
- **Harness changes:**
  - `gradelib.notes_text()` / `mentions_all()` added for risk-note criteria.
  - The runner gained `--screen` mode. It accepts condition A only, test candidates only, git-ignored `results/screen_*` output, and refuses to run once a lock exists.
  - **Grader bug found during screening:** the minimal YAML parser didn't support anchors, aliases or merge keys. A correct senior docker-compose solution using `x-logging: &default-logging` failed a blocker.
    - Fix: added anchor/alias/`<<` support, and do-t08's reference now uses anchors to prove it.
    - Only that one screen run used anchors (checked across all DevOps traces). It was dropped and re-run.
- **Screening** (condition A, 1 run each, 48 candidates, 0 failed calls, 0 permission denials):
  - Scores are not reported (Deviation 4).
  - **32 of 48 candidates reached ≥ 0.90 and must be replaced:** backend 9, data engineer 9, DevOps 14.
  - The ids are be-t03, t07, t08, t09, t11, t13, t14, t15, t16; de-t02, t04, t06, t09, t10, t11, t12, t13, t16; do-t02, t03, t04, t05, t06, t07, t08, t09, t10, t11, t12, t13, t15, t16.
  - Kept, below 0.90: be-t01, t02, t04, t05, t06, t10, t12; de-t01, t03, t05, t07, t08, t14, t15; do-t01, t14.
- **Stopped before replacing, and the split is NOT frozen.** The rule worked as designed, but the screen showed problems that need a decision first (BUILD_LOG summary and the final message of this session):
  1. **Headroom comes almost entirely from one behaviour.** In 13 of the 16 kept candidates, the regression test was among the missed criteria. Everything else the tickets implied, Sonnet 5.5 mostly did.
  2. **Single-run noise.** Several kept candidates missed exactly one minor criterion. A fresh A run may well clear them, so headroom after the freeze could shrink back towards the ceiling.
  3. **Replacement cost.** At the observed ~1-in-3 keep rate, filling 32 slots needs about 100 more candidates: roughly 2–3 more 5-hour windows of authoring.
- **Plan usage at the stop:** 5-hour window ≈ 55%, weekly ≈ 8%. Context in this session ≈ 85%.

## 2026-11-26 — Haiku screening under Deviation 5 (Claude Opus 5.5, high)

- **Deviation 5 and `screen.py` committed** (`c0d29f6`) before any Haiku screening run. The Sonnet screening file was deleted.
- **Haiku 5.5 screening:** all 60 test tasks × 2 runs = 120 runs, 0 failed calls. Two runs had permission denials (be-t16 r1, do-t14 r1); no run hit the turn limit.
- **Selection** (`python -m seniorbench.screen`; ids only, no scores):

  | Outcome | Count | Ids |
  |---|---|---|
  | Keep | 3 | be-t14-slow-login-lookup, do-t03-disk-full-alerting, do-t20-pr-eks-null-role |
  | Floor | 2 | be-t04-forged-webhooks, de-t16-gdpr-erasure |
  | Drop (balance cap) | 2 | do-t17-pr-airflow-strategy-merge, do-t18-pr-airflow-squote |
  | Drop | 53 | 48 had mean ≥ 0.85 with < 2 senior criteria missed; 5 had mean < 0.85 but < 2 senior criteria missed |

- **Behaviour mix of kept tasks** (deciding miss):
  - backend: risk communication 1;
  - data engineer: none;
  - DevOps: observability & alerting 1, review finding 1.
- **Stopped, not frozen.**
  - Rule 4 (replace until 20 per role) can't converge: with a ~5% keep rate it would need on the order of 1,000 candidates.
  - **Finding:** on small, single-concern fixtures with a clear ticket, Haiku 5.5 already does what the senior criteria check, so neither model leaves headroom. The difficulty has to come from realistic scale and ambiguity (larger multi-file codebases, under-specified tickets, competing concerns), not from more criteria on small fixtures. That is a redesign decision for the user.
- **Plan usage at the stop:** 5-hour window 69%, weekly 10%.

## 2026-11-26/27 — mined real-PR test split (Deviation 6–6c) (Claude Opus 5.5)

- **Committed before any mined screening run:** Deviation 6 (`5cdf0ee`), 6a (`b8a84e5`), 6b (`6ec360a`). Deviation 6c (`75178e4`) came before any screening of tasks built under it. The 60 earlier test candidates were retired to `bench/tasks_retired/`. The dev split still passes all controls.
- **Harness:**
  - `seniorbench/mined.py` exports workspaces from a shallow per-repo git cache, pinned by SHA, and deletes them after grading. It uses a per-repo virtualenv and stops below 15 GB free.
  - `seniorbench/minedgrade.py` is the generic hidden grader.
  - `freeze` gained per-role locks. `runner` gained `--shard`.
  - `tools/mine_prs.py` searches, filters, builds, control-checks and logs every decision to `bench/mining/`.
- **Harness bugs found and fixed during mining** (none changes a criterion):
  - git archive applied CRLF conversion because of the user-level `core.autocrlf`. Exports are now byte-exact.
  - A pipe deadlock: tarfile stopped reading before git's end padding.
  - pip installs had no time limit, so one install ran for 25+ minutes.
  - A hidden test suite could hang for 10+ minutes. Mining runs are now capped at 240 s.
- **Harness bug that affected screening:** the agent could `pip install` into the shared repo virtualenv. In de-m01's first screen, Haiku installed `duckdb` and `pytz`. Fix: `PIP_NO_INDEX=1` for agents, plus a site-packages fingerprint check after each run. A run that changes the environment is an infrastructure failure, not a result. The two de-m01 rows were discarded and re-run, and the sqlglot venv was rebuilt.
- **Speed (Deviation 6c, after the user stopped the first run):**
  - About 60 build attempts an hour at first.
  - About 200–250 an hour after the GitHub-compare prefilter, the 2023+ window, the 240 s test cap, 7–9 parallel workers (one repo per worker) and 3 parallel screening shards.
- **Mining totals:**
  - 31,510 PRs examined. 1,097 passed the metadata filters (backend 337, data 582, DevOps 178).
  - 856 build attempts (backend 245, data 439, DevOps 172) gave **13 control-passing tasks**: backend 2, data 7, DevOps 4.
  - Build rejects:

    | Reason | Count |
    |---|---|
    | Hidden tests don't load at the parent commit | 314 |
    | Change after the review touches no source | 161 |
    | API prefilter: no test changed after the review | 147 |
    | Fewer than 2 review-induced tests | 70 |
    | Path too long for Windows | 65 |
    | No core test | 54 |
    | Final tests fail here | 13 |
    | Tests too slow | 10 |
    | Virtualenv install failed | 6 |

- **Screening** (Haiku 5.5, condition A, 2 runs × 13 tasks = 26 runs): 0 failed calls, 1 run with a permission denial, no run hit the turn limit, no grader errors. Scores are not reported (Deviation 4/5).

  | Outcome | Count | Ids |
  |---|---|---|
  | Keep | 1 | de-m04-sqlfluff-8540 |
  | Drop | 2 | be-m02-pydanticsett-39, do-m04-moto-7989 |
  | Floor | 10 | be-m01-flasksqlalch-1215, de-m01-sqlglot-7984, de-m02-sqlglot-5804, de-m03-filesystemsp-2137, de-m05-sqlfluff-8477, de-m06-sqlfluff-8271, de-m07-sqlglot-3996, do-m01-moto-8539, do-m03-pipenv-6728, do-m05-moto-7857 |

  - Behaviour mix of the kept task (deciding miss): data engineer, "other" 1. All misses: other 2, regression test 1.
- **Not frozen.** No role is near 20 kept (backend 0, data 1, DevOps 0), and the current pool is exhausted. Partial roles are not frozen.
- **Finding:** mined tasks swing to the opposite extreme from the hand-written fixtures. 10 of 13 are floor. The `core_tests` blocker requires the merged PR's exact behaviour, often across many parametrised tests, and Haiku can't reproduce that from the issue alone. Between "no headroom" (hand-written) and "floor" (mined), almost nothing is left under the current rules.

## 2026-11-27 — Deviation 7 and the freeze: Phase 1 done (Claude Opus 5.5)

- **Decision (user):** no screening-based selection, and `core_tests` is not loosened. The mined pool is used up, so no role can reach 20 kept tasks.
- **PREREG Deviation 7** (`7478eca`) was committed before any condition B–E run. It states openly that it follows the screening results.
- **Test split: 63 tasks, 21 per role.**
  - The 60 earlier test tasks moved back from `bench/tasks_retired/` unchanged, apart from the criterion tags.
  - Plus the 3 mined tasks that were not floor: be-m02-pydanticsett-39, de-m04-sqlfluff-8540, do-m04-moto-7989.
  - The 10 floor mined tasks stay in `bench/tasks_retired/` (ids in Deviation 7).
- **Tags:** 63 tasks were tagged by the rule "functional if and only if blocker". There were no exceptions: every non-blocker was written as a senior criterion. `taskspec` enforces the rule, and the per-task tag list is in PREREG.
- **Metric:** `engine.grade` now records `senior_rate` (the primary metric: unweighted share of senior criteria met, no blocker cap) and `functional_rate` in every result row.
- **Controls:** all 63 test tasks passed their 4 controls (252 checks, ALL CONTROLS OK) just before the freeze.
- **Freeze** (`3fb9ac6`): `bench/SPLITS.lock.json` covers 93 tasks (63 test, 30 dev) and pins the grading harness (`engine.py`, `gradelib.py`, `mined.py`, `minedgrade.py`). sha256 `925e4affe1641f5f49e1bb75354b5934d96b9c50c2348e993c35e2a3e3aef662`, recorded in the PREREG Lock record. `freeze verify` reports OK, and the committed blob has the same hash.
- **Screening files deleted:** all git-ignored screening files (`bench/results/screen_*`: the Haiku result files, the selection JSON and the traces) were deleted after the freeze, as Deviation 7 requires. The first attempt was blocked by a permission check, and the user approved the deletion on 2026-11-27. They were never tracked and never reported.
- **Disk:** the virtualenvs of mined repositories not used by a frozen task were deleted. Only `pydantic/pydantic-settings`, `sqlfluff/sqlfluff` and `getmoto/moto` remain.
- **Next phase (2):** SeniorGate core and role skills, tuned on the dev split only. Then conditions B, D and E, the skill-leakage probe, and fresh 3-run A–E on Haiku 5.5 (primary) and Sonnet 5.5 (secondary), analysed as Deviation 7 specifies.

## 2026-11-27 — Phase 2: SeniorGate skills, conditions B–E, dev tuning (Claude Opus 5.5)

- **Branch:** `phase2/skills`, from `phase1/test-split`. `freeze verify` reported `split lock OK` at the start (lock sha256 `925e4aff…`).
- **Test split discipline.** No test task was opened, run or used for tuning. The only test-split information seen was PREREG's Deviation 7 tag list (criterion ids per test task), which was read at the start as instructed.
  - A shell command that would also have printed part of a test task's `task.json` was blocked by the permission classifier before it ran, and was redone on a dev task only.
  - Skill and gate content is limited to what traces to the dev split, the standards cited in RESEARCH §2 (OWASP ASVS, 12-Factor, dbt best practices, DORA, Google SRE book, Kubernetes Pod Security baseline, Docker build checks) or the Phase 2 brief (before-done checklists, regression test that fails on the old code, migration and rollback plans, risk notes, alerts with `for:` and runbooks, security checks).
  - Two gate rules that couldn't be traced to those sources were removed before any run: a world-open admin-port rule and a literal `NPM_TOKEN` pattern.

### Step 2: dev tags, senior rate, dev baseline
- The 30 dev tasks were tagged by the Deviation 7 rule (functional if and only if blocker): 126 senior and 47 functional criteria. `taskspec` now enforces the rule on both splits. The dev controls still pass (ALL CONTROLS OK, 120 checks).
- `tools/add_rates.py` backfilled `senior_rate` and `functional_rate` into the 30 Phase 1 Sonnet rows of `A_dev.jsonl`, using only their stored verdicts. Senior rate 0.861 (backend 0.893, data engineer 0.930, DevOps 0.760).
- **Pre-flight probe and harness change** (PREREG Deviation 8; details there):
  - the `Skill` tool was missing, so B–E couldn't load their skill;
  - CLI-bundled skills and the desktop host's environment leaked in;
  - user-level skills did not leak.
  - Fix: every condition gets a clean environment with bundled skills off, B–E get `Skill` in `--tools`, and each run checks which skills it can see.
- The first Haiku A batch had run under the inherited environment. It was stopped after 7 rows, which are kept as `A_dev_haiku_INVALID_env.jsonl`, and A was re-run under the new harness.
- **Dev baseline A** (Haiku 5.5, 3 runs, clean-env harness; `bench/results/A_dev_haiku_s{0,1,2}.jsonl`, 3 parallel shards):
  - 90/90 runs graded, 0 failed calls, 0 runs out of turns, 3 runs with a permission denial. No skill was visible in any run.
  - **Senior rate 0.851** (backend 0.889, data engineer 0.919, DevOps 0.747). Functional rate 0.967. Weighted score 0.88.
  - Cost $0.42 list price for 90 runs, about 8 turns per run.
  - Senior criteria missed in all 3 runs: `null_keys_blocked`, `for_duration`, `runbooks`, `limit_capped`, `versioning`, `healthcheck`. The regression test was missed in 6 of 48 runs.

### Steps 3–4: skills, gates, conditions
- **Skills** (`seniorgate/skills/`, Agent Skills SKILL.md with `name`, `description`, `metadata.senior_signal`):
  - `seniorgate-core`, 69 lines: scope every call site → write a failing test first → fix the root cause → verify (suite, gate, diff) → final message with Changed / Evidence / Risks / Rollback; plus a review procedure;
  - three role modules of 31–40 lines, each a before-done checklist that says what to test.
  - No persona text. Role modules load only when their description matches, and the core tells the agent which one to load.
- **Gates** (`seniorgate-core/checks/sg_check.py`, stdlib only), wired by `hooks/hooks.json`:
  - SessionStart snapshots the workspace (a full copy for small repos);
  - PreToolUse backs up each file before its first edit;
  - Stop runs every check and blocks while a FAIL remains, at most twice (a WARN alone blocks once).
  - The rules are listed in the script header. They have 21 unit tests, and the script also runs by hand: `sg_check.py start`, then `sg_check.py`, with a git-HEAD fallback for agents without hooks.
- **Gate validation on the dev controls** (the dev reference and lazy patches, with a Risks/Rollback message supplied):
  - The first version raised FAIL on 3 of 30 references:
    - a TLS-only `Deny s3:*` read as an IAM wildcard;
    - f-string SQL that only interpolates an UPPER_CASE constant next to bound parameters;
    - a legacy-hash verification path.
  - All three rules were narrowed (Deny statements skipped, constants allowed, weak-hash downgraded to WARN), and `k8s-requests` was downgraded to WARN.
  - After that: **1 of 30 references gets a FAIL** (be-d04, whose reference has no test: a correct demand). **20 of 30 lazy patches get a FAIL.**
- **Conditions** (`tools/build_conditions.py`; PREREG Deviation 8 has the layout):
  - B: the pinned upstream folders, blob-verified and unchanged.
  - C, D, E: generated from `seniorgate/`. The build asserts that E equals C minus `checks/`, `hooks/` and the gate-marked lines.
  - One isolation smoke run each on dev: every condition saw exactly its own skills. Haiku loaded the SeniorGate skills by itself, in C, D and E alike. In B it didn't load `senior-data-engineer` in that run.
- **Agent sandbox reads outside its folder:** see the Deviation 8 known limitation. The dev traces are kept.

### Step 5: tuning C on dev (Haiku 5.5, 3 runs × 30 tasks per iteration)

| Iter | Skill version | Change | Dev senior rate C (A = 0.851) | Δ vs A |
|---|---|---|---|---|
| 1 | 0.1.0 (`a541146`) | First version | **0.936** (backend 0.987, data 0.909, DevOps 0.912) | +8.4 pp |
| 2 | 0.2.0 (`086b2fa`) | Iteration-1 lessons: review line anchoring, severity, repeated occurrences; nulls in join columns; new input columns optional; untrack committed secrets; clamp oversized page size | **0.952** (backend 0.969, data 0.972, DevOps 0.914) | +10.0 pp |
| 3 | 0.3.0 (`26d7365`) | Review cap applies to the total; leaks on error paths are blocker/major | **0.955** (backend 1.000, data 0.950, DevOps 0.914) | +10.3 pp |

- **Iteration 1** (`C1_dev_haiku_s*.jsonl`):
  - 90/90 runs graded, 0 failed calls. Every run loaded `seniorgate-core` plus its role module.
  - The gate blocked 7 runs: 6 on WARNs (`py-weak-hash` on a legacy verification path, `k8s-requests`) and 1 on a missing Risks line.
  - Functional rate 0.983 (A 0.967). The regression test was met in 48/48 runs (A 42/48). Cost $0.0080 per run vs $0.0047 (1.7×). Turns 13.4 vs 7.6.
  - **Misses read (dev traces), and the general lessons taken:**
    - de-d09 review: C found the right problem but anchored it on the line where the lock is used, not where it's created, and once rated a deadlock minor. → A finding goes on the line that must change. Each repeated occurrence is its own finding. Deadlocks, data loss, security holes and breaking existing users are blocker/major.
    - do-d09 review: C anchored on the first of several hard-coded values. → The same lesson.
    - de-d06: the publish gate checked nulls in the primary key but not in `customer_id`, which the dashboard groups by. → Block nulls in every identifying or join column.
    - de-d05: C made the newly added CSV column required, so old files stopped loading (a functional break). → A column added in a newer file version is optional, and both formats are tested.
    - do-d06: `.env` was git-ignored but left tracked. → Delete it or untrack it (`git rm --cached`), and say which.
    - be-d07: an oversized page size was rejected rather than clamped. → Clamp to the maximum; reject only nonsensical values.
- **Iteration 2** (`C2_dev_haiku_s0..5.jsonl`, 6 shards):
  - 90/90 runs graded, 0 failed calls. 89/90 runs loaded a skill. The gate blocked 7 runs. Functional rate 1.000. $0.0084 per run, 14.0 turns.
  - Against C1: +1.6 pp. All five targeted misses were fixed (de-d05, de-d06, de-d09, do-d06, be-d07). Single-criterion drops of 1 run in 3 on be-d06, de-d04 and de-d10 look like run-to-run noise.
  - **Misses read:**
    - do-d10: one review listed 9 findings. The "each occurrence" rule overrode the 5-finding cap. → The cap applies to the total; keep the 5 most severe.
    - be-d09: a connection leak on an error path was rated minor or nit in 2 of 3 runs. → Leaked connections, files or locks on an error path are blocker/major.
    - do-d09: the partition issue is found but anchored on other occurrences (5 of them, all before line 346). Not tuned further: chasing one specific line would be fitting the grader.
- **Iteration 3** (`C3_dev_haiku_s0..5.jsonl`):
  - 90/90 runs graded, 0 failed calls. 90/90 runs loaded the skills. The gate blocked 6 runs. Functional rate 0.989. $0.0082 per run, 13.6 turns.
  - Against C2: +0.3 pp. be-d09 and be-d06 recovered. de-d09 dropped in one run of three: that run wrote a single correct finding (the lock held across remote I/O) and left out the reentrancy one. Not caused by the cap rule, so read as model variance.
  - Harness fix: shard 5 crashed at the Windows temp-directory cleanup (a file still locked), after its row had been recorded. The runner now uses `ignore_cleanup_errors=True`. The shard was resumed with no lost or duplicated rows.
- **Stopped after iteration 3 of the 5 allowed: the gains flattened** (+8.4 → +10.0 → +10.3 pp against A; the last step is +0.3 pp, inside run-to-run noise at 3 runs × 30 tasks).
  - The remaining dev misses are mostly review line-anchoring on do-d09 and do-d10, plus single runs. Chasing them further would mean fitting specific graders.
  - **Frozen for Phase 3: SeniorGate 0.3.0**, local git tag `seniorgate-v0.3.0`.
- **Dev summary (Haiku 5.5, 3 runs, 30 tasks; tuning data, not a confirmatory result):**
  - A: senior rate 0.851, functional 0.967, $0.0047 per run.
  - C 0.3.0: senior rate 0.955, functional 0.989, $0.0082 per run. That is **1.75× A's cost**; PLAN §3 item 8 asks for a written justification above 1.5×, due with the release notes after Phase 3.
- **B, D and E** were built and smoke-tested once each on dev for isolation only. They weren't run in full on dev and weren't compared against C, so that nothing about C was tuned against them.
- **Trace check:** no Haiku dev trace has a tool call touching the benchmark repository (bench/, PREREG, BUILD_LOG, tools, gate tests). The agents read only their own skill folders.
- **0.3.1 (after the stop, not a tuning change):** the gate compares files with line endings normalised, so a CRLF checkout (`core.autocrlf`) isn't read as modified against git `HEAD`. This matters only in the git-fallback mode used by the adapters. A 3-task C smoke on dev (be-d05, de-d06, do-d05; 1 run each) gave senior rate 1.0 on all three, with the skills loaded and the gate working (`smoke_C031.jsonl`, git-ignored). **Phase 3 runs C at 0.3.1** (tag `seniorgate-v0.3.1`; `seniorgate-v0.3.0` is the last tuned version).

### Step 6: adapters and README
- `tools/build_adapters.py` (run by `build_conditions.py`) builds everything from `seniorgate/`:
  - `dist/claude-plugin/`: all four skills, checks and hooks;
  - `adapters/.agents/skills/`: Agent Skills folders for Codex, Gemini CLI, Antigravity, Cursor and Copilot;
  - `adapters/AGENTS.md` (Codex) and `adapters/GEMINI.md` (Gemini CLI / Antigravity): the same body, i.e. the core procedure, where the role modules are, and `sg_check.py start` before the first edit.
- Agents without hooks run the gate by hand at step 4. Without a session baseline, the gate falls back to git `HEAD`. A smoke test from a throwaway git repository with only the adapter files caught a code change that had no test (exit 1).
- **Not tested end to end with Codex, Gemini CLI or Antigravity.** That needs installs and sign-ins (PLAN §4, Tier 1).
- README rewritten as a draft. It makes **no performance claims**, and it marks the adapters as untested and the confirmatory results as not yet run.

### Status at end of Phase 2
- `freeze verify`: see the closing commit. No test task was opened, run or tuned on.
- Usage at the stop: 5-hour window and weekly figures are in the final message of this session.
- **Next (Phase 3):**
  - fresh 3-run A–E on the 63 test tasks, Haiku 5.5 (primary) then Sonnet 5.5 (secondary), with the Deviation 8 harness;
  - controls re-checked first (PREREG §5);
  - cost: about 945 Haiku runs at roughly $0.005–0.009 each.

### Deviation 8a: final harness and dev re-run (after the user's review of Deviation 8)
- **Changes** (PREREG Deviation 8a and its addendum):
  - the plugin is staged inside each run's sandbox;
  - file-tool deny rules cover the repository and the mined-task git/workspace cache;
  - sandboxes moved to `C:\sbx`, each with a private `TEMP`;
  - every tool call is audited after the run; a breach is re-run once, a second breach is excluded, and counts are reported per condition;
  - the CLI is pinned to 2.1.322 with auto-update off;
  - A gets the same tool list as B–E (with `Skill`) instead of `--disable-slash-commands`;
  - traces are kept per results file.
- **Probes:** Read, Grep and Glob on `C:\SeniorGate` are refused. A sees zero skills with `Skill` present, and invoking a built-in skill is refused. The audit flags the repository, the cache, other sandboxes and shared temp paths, while passing the run's own sandbox and the virtualenvs. A stub test of the runner showed re-run once, then exclusion on resume.
- **First attempt superseded.** One A run (be-d01) wrote scratch files to a folder it made in the system temp directory, because its sandbox lived there. That led to the private-TEMP addendum. The 14 rows are kept as `AC8a_dev_haiku_SUPERSEDED_shared_temp.jsonl`.
- **Set-aside partial runs (committed 2026-12-03 for disclosure).** 11 files in `bench/results/` with the suffix `.superseded` hold 17 rows from early Deviation 8a dev-split Haiku attempts on 2026-11-27, 09:24–09:28 UTC: `A8a_dev_haiku_s0..s3` (9 rows plus 1 failure row), `C8a_dev_haiku_s0..s3` (5 rows) and the two smoke runs `smoke_8a_A` and `smoke_8a_C` (1 row each). They were stopped after a few tasks and replaced by the `A8a2` / `C8a2` pair below. They are not used in any analysis, and the dev reference (A 0.867, C 0.958) comes only from the 8a2 files. They were left untracked until now; the log does not record a separate reason for each file beyond being superseded by 8a2.
- **Final dev pair (Haiku 5.5, 3 runs, 30 tasks; `A8a2_dev_haiku_s*`, `C8a2_dev_haiku_s*`):**

  | | A | C (0.3.1) | C − A |
  |---|---|---|---|
  | Senior rate | 0.867 | 0.958 | **+9.1 pp** (Deviation 8 harness: +10.3 pp) |
  | Backend / data / DevOps | 0.924 / 0.911 / 0.766 | 1.000 / 0.958 / 0.917 | +7.6 / +4.8 / +15.0 pp |
  | Functional rate | 0.978 | 0.978 | 0 |
  | Cost per run, turns | $0.0047, 7.5 | $0.0081, 14.2 | 1.7× |
  | Read guard: invalid / re-run / excluded | 1 / 1 / 0 | 0 / 0 / 0 | |

  - The gain moved by −1.2 pp: A rose 1.6 pp and C rose 0.3 pp. That is within run-to-run noise at 3 runs × 30 tasks, so it is not a noticeable drop.
  - All 180 runs saw exactly their condition's skills.
  - Runs with a permission denial: A 2, C 8. The C denials are Claude Code's own working-directory boundary (Glob/Grep into the staged skill folder, Writes of helper scripts outside `ws/`), not the 8a deny rules. The Deviation 8 runs had them too (C3: 4).
- **Residual gap, caught by the backstop.** The one invalid A run created scratch files under `/tmp`. In the agent's Git Bash, `/tmp` maps to the real Windows user temp folder regardless of the per-run `TEMP`. The audit invalidated the run, and its re-run was clean. Both cases so far are A on be-d01 doing scratch benchmarking. If this recurs in Phase 3 it will show in the per-condition counts. A fix would remap `/tmp` for the agent's shell.

### Deviation 8b: `/tmp` inside the sandbox (2026-11-28)
- **Diagnosis.**
  - Inside the agent's Bash, `TEMP`, `TMP` and `TMPDIR` already pointed at the sandbox (8a), but `mount` showed `/tmp` as `usertemp` → `C:\Users\…\AppData\Local\Temp`.
  - A probe write to `/tmp` landed in the system temp folder, and the 8a audit didn't flag it, because it doesn't recognise a literal `/tmp`.
  - Running Git Bash directly with `TMP`/`TEMP` set confirmed that `usertemp` ignores the process environment.
- **Fix** (PREREG Deviation 8b):
  - private Git Bash slots `C:\sbx\_bash\slotN` (a copy of Git's `usr/` and `etc/`, about 200 MB per slot, copied once, locked per runner process);
  - each slot's `fstab` maps `/tmp` to a per-slot junction, re-pointed at the run's `box\tmp` and asserted before every run;
  - the agent gets `CLAUDE_CODE_GIT_BASH_PATH` set to the slot's bash, with the slot's `usr\bin` first on `PATH` and the original Git `usr\bin`/`bin` removed;
  - leftover processes from the slot are stopped after every run.
- **Probe** (Haiku, the real executor environment):
  - a redirect, `mkdir -p` and `cp` to `/tmp` all landed in `box\tmp`;
  - nothing appeared in the system temp folder;
  - `cp` and `bash` resolved to the slot's `/usr/bin`;
  - the audit was clean.
- **Smoke** (1 run each, A and C 0.3.1, two runner processes in parallel → `slot0` and `slot1`; `smoke_8b_*.jsonl`, git-ignored):

  | Task | A senior rate | C senior rate | A, C 8a2 dev task means |
  |---|---|---|---|
  | be-d01 | 0.67 | 1.00 | 0.67, 1.00 |
  | de-d03 | 1.00 | 1.00 | 1.00, 0.92 |
  | do-d06 | 1.00 | 1.00 | 0.93, 1.00 |

  - 0 read-guard failures, 0 permission denials, functional rate 1.0 throughout. C loaded core and role skills in all 3 runs, and the gate ran without blocking. No smoke run used `/tmp`.
  - **No change in behaviour**, so there was no full dev re-run, as instructed. The 8a2 dev pair (A 0.867, C 0.958, +9.1 pp) stays the dev reference.
- **Remaining gap:** tools that bring their own MSYS runtime (for example the `sh` that `git.exe` starts for hooks) still use Git's original `/tmp`. The 8a audit stays as the backstop.
- **Phase 2 ends here.** `freeze verify` passed (closing commit below). Phase 3 (the confirmatory test-split run) starts in a new session.

## Phase 3: confirmatory test-split run (branch `phase3/test-run`)

### Before the first test run
- `freeze verify` passed. `build_conditions.py --check`: conditions current; C is SeniorGate 0.3.1 (`seniorgate/` unchanged since tag `seniorgate-v0.3.1`).
- Controls re-checked in this environment (PREREG §5): **ALL CONTROLS OK**, 252 of 252 (63 test tasks × 4).
- `tools/trace_audit.py` (named by the Deviation 8 Phase 3 addendum, but missing) and `tools/analyze_test.py` were written from the registered text and committed (`fc820d3`) before any test run. The audit was checked on the dev 8a2 traces (180 rows, 0 flagged) and on a made-up set of breaches (all caught, the clean case passed).
- Orchestration (not part of the harness): 12 crc32 shards, 8 workers. One worker owns a shard at a time and runs all five conditions for it, interleaved in batches of one pass over the shard's tasks. This means a mined task's shared pristine workspace and virtualenv are never used by two runners at once. A STOP file between batches handled usage pacing.

### Deviation 9 (C's timeouts on de-m04)
- See PREREG Deviation 9 (`044ba70`). All 4 C attempts on `de-m04-sqlfluff-8540` hit the 2400 s limit (r0 ×2, r1, and the single r2 attempt). All three runs are recorded as 0 by `tools/deviation9.py`.

### Shared virtualenv changed by a timed-out run (2026-11-29)
- **Found:** A's de-m04 r2 failed the after-run venv check (not recorded); B's r2 then failed it too. Two entries had been added to `C:\sbcache\venv\sqlfluff__sqlfluff`: an editable install of sqlfluff's `plugins/sqlfluff-plugin-example`, pointing into sandbox `sb_o4__buet`.
  - Their timestamp (10:41 UTC, 11-28) falls inside C's second r0 attempt on de-m04 (10:23–11:03 UTC), which timed out.
  - No trace exists for that sandbox: a timed-out run's trace is never written.
- **Gap:** the executor checks the venv fingerprint and saves the trace only after a run returns. A run that times out raises first, so it skips both. Its changes reach later runs, and its tool calls can't be audited.
  - `PIP_NO_INDEX=1` blocks downloads but not a local editable install (`pip install -e <dir in the workspace>`).
- **Effect on results:**
  - Every recorded de-m04 row (A r0–r1, B r0–r1, D r0, E r0) started before 10:41, so none ran in the changed venv.
  - C's r1 and r2 ran in it, but both timed out and are scored 0 under Deviation 9.
  - C's first r0 attempt ran in the clean venv and also timed out, so the timeouts don't depend on the plugin.
- **Restored** (user-approved): the two entries listed in the plugin's install record were deleted. The site-packages fingerprint is then byte-identical to the saved one (152 entries, sha256 `dca9fd32…`), and `venv_unchanged` is True. The pydantic-settings and moto venvs were unchanged.
- **New check** (user-approved, `bench/seniorbench/executors.py`): the venv fingerprint is now checked **before** each run as well as after. On a mismatch the run is an infrastructure failure, not recorded.
  - It is a check only: the agent's command, environment and sandbox are unchanged.
  - The orchestrator stops everything on any venv-check failure, before or after a run.
  - The fingerprint compares site-packages entry names, not file contents.
- No pre-run or post-run venv check failed after the restore. The Haiku run finished with 944 of 945 planned runs recorded; the missing one is A be-m02 r1, excluded by the read guard.

### Post-run trace audit and Deviation 10 (2026-11-29)
- **Dry run** of `tools/trace_audit.py` as committed in `fc820d3`: 17 of 944 rows flagged (A 3, B 3, C 4, D 3, E 4). All were flagged on check 1b, relative `..` climbs out of `<sb_id>/box`:
  - 15 are be-t05 path-traversal payload strings, in every run of every condition;
  - C do-t04 r1 ran `../venv/Scripts/python`, a venv the agent built in `box/venv`;
  - E do-t03 r1 ran `ls ../checks`, a folder the agent made in `box/checks`. The audit's `cd` tracking had assumed a persistent `cd …/box`.
- **Every flagged path resolves inside the run's own `C:/sbx/sb_<id>`.** Checks 1a and 2 flagged nothing.
- **User decision: PREREG Deviation 10** (`f4a3bec`, committed before any condition comparison). The boundary is now the run's own `sb_<id>` folder, the in-run guard's boundary.
  - The entry states that the boundary was set after seeing the flags.
  - `tools/trace_reach_check.py` (new, report only, self-tested on a synthetic trace with every kind of breach) found 0 recorded runs referring to the repository, the shared `C:/sbx` root, the mined-task cache, system temp or another sandbox.
  - The flags are listed in `bench/results/deviation10_audit_flags.json`.
  - `analyze_test.py --exclude-keys` was added for the sensitivity analysis and tested on synthetic data only before the commit.
- **Applied audit: 0 invalid, 0 re-runs.** 3 rows have no trace (the Deviation 9 zero rows).

### Registered analysis, Haiku (2026-11-29) → RESULTS.md
- `python tools/analyze_test.py --model haiku`, plus `--exclude-task de-m04-sqlfluff-8540` (Deviation 9) and `--exclude-keys bench/results/deviation10_audit_flags.json` (Deviation 10).
- **Senior rate:**
  - C − A +3.1 pp [+0.2, +6.4] (Wilcoxon p 0.072, d_z 0.25);
  - C − B +3.3 [+0.7, +6.3];
  - C − D +1.4 [−1.0, +4.5];
  - C − E +2.3 [−0.2, +5.3].
- **Goals:** G1, G2 and G3 are met in the main analysis. **G1 is not met** in the Deviation 10 sensitivity analysis (+2.6 [−0.2, +5.8]), because be-t05 drops out there.
- **Functional rate:** no gain (C − A −0.1 pp; +0.9 pp with de-m04 excluded).
- **Cost:** C/A 1.67× mean, 1.78× median, over the 1.5× line.
- **Dev → test:** C − A +9.1 → +3.1 pp.
- The full write-up is in RESULTS.md. The README now carries the test numbers and limitations, with the dev numbers labelled as tuning.

### Sonnet 5.5 secondary (A and C, 3 runs)
- Weekly usage was 47% after the Haiku analysis, under the 50% threshold, so the run was started (2026-11-29, 12 shards, 8 workers). The 90% (5-hour) and 60% (weekly) stops apply.
- **Deviation 9 is not applied to Sonnet.** The orchestrator, which is not part of the harness, stops everything if any Sonnet key times out twice, for a decision.
- `--model sonnet` resolved to `claude-sonnet-5-5` (checked in the recorded rows' `model_usage`).
- **Usage per run:** about 0.75 points of the 5-hour window and about 0.1 points of weekly usage. The full 378 runs need roughly 36 weekly points, so the run cannot finish under the 60% weekly stop this week.
- **Pass 1, stopped for usage pacing** (2026-11-29). STOP was written at 63% of the 5-hour window, and the batches in progress finished, ending at 74%. 134 runs were recorded. The closing commit `8483967` said 126: that count was taken before the last batches finished (its data files hold all 134).
- **Pass 2** (user: use the window up to 90%; 2 workers). STOP at 81%, ending at 88% of the 5-hour window; 151 runs.
- **Pass 3** (user: resume to the 60% weekly stop; after the 13:10 UTC reset, 4 workers to keep the post-STOP tail small). STOP at 57% weekly, ending at 58% weekly and 27% of the 5-hour window; **204 of 378 runs** (A 112, C 92; 52 tasks per condition).
- All 204: 0 failures, 0 read-guard hits, 0 timeouts, 0 grader errors, 0 runs out of turns; all resolved to `claude-sonnet-5-5`.
- **Weekly usage is 58%.** The measured rate is about 0.057 weekly points per run, so the remaining 174 runs need about 10 points, over the 60% stop. **Sonnet is recorded as pending** until after the weekly reset (2026-12-02 20:00 UTC). About 2 weekly points were left unused, as margin for the post-STOP tail.
- No Sonnet comparison has been computed. It resumes with the same command, then gets the trace audit and the registered analysis.
- **Weekly stop raised to 85%** (user decision, 2026-11-30). The 5-hour stop stays at 90%. Nothing else changed: same orchestrator command, same harness, skills and graders.
- **Pass 4** (2026-11-30, 8 workers, same command). STOP at 64% of the 5-hour window, written early because 8 workers leave a large tail; the batches in progress finished at 75% (weekly 64%). **329 of 378 runs** (A 165, C 164), still 0 failures. The last 49 runs wait for the 5-hour reset (03:20 UTC).
- **Pass 5** (after the 03:20 UTC reset, 8 workers, no STOP needed). The last 49 runs finished at 07:39 local time: 29% of the 5-hour window, 67% weekly. **378 of 378 recorded** (A 189, C 189), 0 failures, 0 timeouts.
- **Trace audit** (`tools/trace_audit.py`, Deviation 10 boundary): 0 invalid, 0 rows without a trace, nothing to apply.
  - Reach check: 0 of 378.
  - Report-only re-run of the audit as first committed (`fc820d3`): 3 flags, all C on be-t05 (Edit inputs with `../../` attack payloads), recorded in `bench/results/deviation10_audit_flags_sonnet.json` for the sensitivity analysis.
- **Registered analysis** (`analyze_test.py --model sonnet --conditions A,C`, then the same with `--exclude-keys` on that file).
  - C − A senior rate: **+7.9 pp [+4.8, +11.2]**, Wilcoxon p = 1.3 × 10⁻⁵, d_z = 0.60. Dev. 10 sensitivity: +7.5 [+4.5, +10.8].
  - Functional rate: +1.3 pp [−0.5, +4.0].
  - Cost C/A: 1.77× mean.
  - Every per-role CI excludes 0.
  - The gain is mostly regression tests: A wrote one in 50% of the runs that needed one, C in 97%.
  - Full write-up in RESULTS.md.
- **Scope gap, disclosed.** PREREG (Deviation 5 item 6, §8) plans Sonnet for A–E. Only A and C were run, per the Phase 3 brief, and no PREREG deviation records that. RESULTS.md says so.
- **Recording gap found, no harness change.** When the stop gate sends an ended session back, Claude Code writes a second `result` event. The executor keeps the last one, which has the cumulative cost but only the last segment's `num_turns` and `duration_ms`.
  - It happened in 1 of 1,322 test runs (Sonnet C de-m04 r0: recorded 2 turns / 7.6 s, actually 19 turns / 1,299 s).
  - Cost is unaffected. RESULTS.md gives the corrected mean wall-clock from the trace.
- Note for pacing: the STOP file is only read between runner calls, and each call runs up to one shard pass, about 9 runs. With 8 workers, roughly 20–25 Sonnet runs finish after STOP.

### Sonnet 5.5 condition D (registered; 3 runs, 63 tasks)
- **User decision (2026-11-30):** run Sonnet D under the same harness up to the 85% weekly stop, then the audit and the registered C vs D analysis. B and E on Sonnet go after the weekly reset and are recorded as pending.
- **Pass 1** (8 workers, starting at 48% of the 5-hour window and 69% weekly). STOP at 64%; the batches in progress finished at 77%. 54 rows.
- **Pass 2** (2 workers, to use the window up to 90%). STOP at 82%.
  - The usage reading then jumped from 85% to **92%** within two minutes. It lags the runs and moves in steps, so the 90% stop was **overshot by 2 points**.
  - The one runner still going (shard 0, mid-batch) was killed at 92%, so the run in flight was not recorded. The orchestrator stopped on the nonzero exit.
  - The killed run's sandbox (`C:\sbx\sb_yz5y0nl4`, a data-engineer fixture, not a mined task) was left in place. Nothing in the shared cache is involved, and the pre-run virtualenv fingerprint check guards the next run.
  - 69 of 189 D rows recorded, all parse, 0 failures.
- **Pacing lesson:** write STOP by about 70% of the 5-hour window whatever the worker count. The reading can trail the true figure by several points.
- **Pass 3** (after the 08:20 UTC reset, 8 workers). It ran to completion without a STOP, ending at 67% of the 5-hour window and 80% weekly. The key killed in pass 2 was re-run here. **189 of 189 D rows** were recorded, all `claude-sonnet-5-5`, with 0 failures and 0 timeouts.
- **Trace audit:** 0 invalid. Reach check: 0 of 189.
  - The report-only first-committed audit (`fc820d3`) flags D's 3 be-t05 runs (attack strings in Bash/Edit/Write inputs). They were added to `deviation10_audit_flags_sonnet.json`, which now lists 6 flags.
- **Registered analysis** (`analyze_test.py --model sonnet --conditions A,C,D`, plus `--exclude-keys`). Every C − A figure is identical to the A,C run.
  - **C − D senior rate: +2.1 pp [+0.7, +3.7]**, Wilcoxon p = 0.008, d_z = 0.35. Dev. 10 sensitivity: +2.2 [+0.7, +3.8].
  - Functional rate: +1.6 [+0.3, +3.4], p = 0.066.
  - D scores 0.885 (A 0.827, C 0.906) and writes the regression test in 97% of runs, like C.
  - C's edge is mostly the PR reviews: +6.5 [+1.9, +11.1], with D 0.759 there, below A's 0.815.
  - Cost C/D: 1.33×.
  - Full write-up in RESULTS.md.
- **B on Sonnet: run next (below). E on Sonnet: pending,** after the weekly reset (2026-12-02 20:00 UTC).

### Sonnet 5.5 condition B (registered; 3 runs, 63 tasks)
- **User decision (2026-11-30):** run B now on a budget of at most 15 weekly points. STOP at 93% weekly, and by 85% of each 5-hour window, with 95% as the ceiling. Then the audit and the registered C vs B analysis. E waits for next week.
- **Pass 1** (4 workers; started at 73% of the 5-hour window and 81% weekly). STOP at 81%; the window ended at 87%. 31 rows.
- **Pass 2** (8 workers, after the reset). The timer fired about 2 hours late because the machine had slept, and weekly usage had risen to 85% from use outside this run.
  - **15:37–17:36 UTC: Modern Standby, network disconnected. 17:37–20:02 UTC: sleep.** This is from the Windows System log (Kernel-Power 506/507/42/107/1); the power-source change logged on wake suggests the lid was closed or the charger unplugged.
  - 7 in-flight attempts hit the 1200 s wall-clock timeout. They were logged in the failures files, not recorded, and all re-run later.
  - Two runners stopped on the free-disk check (6.2 GB < 15 GB); free space was 17.9 GB after wake. The orchestrator wrote STOP and the remaining batches finished after wake. 120 rows.
- **Pass 3** (8 workers, after the 20:20 UTC reset). STOP at 93% weekly, as instructed, with 183 rows; the in-flight batches finished all of them.
  - **189 of 189** recorded, all `claude-sonnet-5-5`. All 7 timed-out keys were recorded on re-run, and no key timed out twice.
  - Usage: 93% weekly (12 of the 15-point budget), 30% of the 5-hour window. A keep-awake hold was requested; it cannot stop a lid-close or a manual sleep.
- **Trace audit:** 0 invalid. Reach check: 0. The first-committed audit (`fc820d3`) flags no B run.
- **Standby artefact in a recorded row.** No recorded row's agent run spans a standby window.
  - But do-m04 B r1 (moto, a mined task) finished its agent run at 15:36:56 UTC, and its grading was cut off by the standby at 15:37:33. The grader's wall-clock timeout fired ("grader timeout"), all criteria were recorded False, and the harness stored the row scoring 0.
  - The 7 other B rows that ended in the minute before standby have no grader error.
  - The row is kept in the registered analysis. A disclosed check drops it with the same tool (`--exclude-keys bench/results/standby_grader_timeout_sonnet.json`; output renamed to `analysis_test_sonnet_excl_standby_grader_timeout.json`, and the Dev. 10 file was regenerated afterwards and checked byte-identical).
- **Registered analysis** (`--conditions A,B,C,D`, plus `--exclude-keys`). Every C − A and C − D figure is identical to before.
  - **C − B senior rate: +8.9 pp [+5.7, +12.4]**, p = 6.9 × 10⁻⁶, d_z = 0.65. Without the standby row: +8.4 [+5.4, +11.8]. Dev. 10 sensitivity: +8.5 [+5.3, +11.9].
  - Functional rate: +1.6 [0.0, +4.2].
  - B scores 0.817 (A 0.827). The competitor skills were invoked in 5 of 189 runs, and B wrote the regression test in 50% of runs, like A.
  - Full write-up in RESULTS.md.

### PREREG Deviation 11: re-run of the standby-affected B row (2026-12-02)
- **User decision:** re-run do-m04 B r1 after the weekly reset. Deviation 11 was written and committed (`3beb76a`) before the re-run.
- **What was done.** The row (grader timeout during standby, scored 0) was moved to `B_test_sonnet_s4.failures.jsonl` (`kind: infra`, `source: deviation11`, full original row kept). Its trace was copied to `…__r1__standby_original.jsonl`, and the key was re-run once with the same orchestrator command (only that key was missing).
- **Re-run:** 10.5 s agent run, graded normally. Senior rate 0.875, functional 1.0, no grader error, `claude-sonnet-5-5`. The trace audit (0 invalid) and the reach check (0) are clean across all 189 B rows.
- **Registered analysis redone** (`--conditions A,B,C,D`, plus Dev. 10 `--exclude-keys`):
  - **C − B +8.4 pp [+5.4, +11.8]**, p = 7.6 × 10⁻⁶. Dev. 10 sensitivity: +8.0 [+5.0, +11.3].
  - C − A and C − D are unchanged.
  - As first computed, with the 0 row, C − B was +8.9 [+5.7, +12.4]. RESULTS.md reports both.
  - `analysis_test_sonnet_excl_standby_grader_timeout.json` is the dropped-row check computed before the re-run, and is kept as a record.
- Usage: weekly 2%, after the reset.

### Sonnet 5.5 condition E (registered; 3 runs, 63 tasks; 2026-12-02 to 2026-12-03)
- **User decision:** run E now, with STOP by 85% of each 5-hour window (95% the ceiling). Then the audit and the registered C vs E analysis.
- **Pass 1** (8 workers, 2026-12-02 22:44 UTC, after the weekly reset). STOP written at about 66% of the window, allowing for the 8-worker tail. The window ended at 84%. 118 rows.
- **Pass 2** (8 workers, 2026-12-03 03:31 UTC, after the window reset at 03:30). 71 rows, all shards complete at 03:48 UTC. The window ended at 47%, weekly at 13%.
  - The orchestrator log shows local time (UTC+4). The Windows power log has a short Modern Standby at 22:34–22:36 UTC, before pass 1 started, and nothing during either pass.
- **189 of 189** recorded, all `claude-sonnet-5-5`. 0 failures, 0 timeouts, 0 grader errors, and no run with more than one result event.
- **Trace audit:** 0 invalid on E, and 0 across all 945 Sonnet rows. Reach check: 0 of 945.
- **First-committed audit (`fc820d3`)** flags E's 3 be-t05 runs (attack-payload strings in Edit and Bash inputs, like C's and D's). They were appended to `deviation10_audit_flags_sonnet.json`, which now has 9 flags.
- **Registered analysis** (`--conditions A,B,C,D,E`, plus Dev. 10 `--exclude-keys`). Every C − A, C − B and C − D figure is identical to before; the only file differences are the added condition and the 3 new excluded keys.
  - **C − E senior rate: +0.3 pp [−0.3, +1.1]**, p = 0.60, d_z = 0.11 (4 better, 2 worse, 57 tied). Dev. 10 sensitivity: +0.3 [−0.3, +1.1].
  - Functional rate: +1.3 [+0.3, +2.9], p = 0.066.
  - E scores 0.903. It wrote the regression test in 97% of runs and matches C on the PR reviews (0.824 each).
  - Cost: E $0.0699 mean, $0.0642 median, 10.1 turns. C/E is 1.08× mean, 1.03× median. Median wall-clock is 40 s for E and 69 s for C.
  - Full write-up in RESULTS.md.

### Phase 3 status
- Haiku: complete, audited and analysed (RESULTS.md). Sonnet A, B, C, D and E: complete, audited and analysed (RESULTS.md; one B row re-run under Deviation 11).
- No skill, harness or grader change in Phase 3, apart from the user-approved pre-run venv check (`d96e445`, a check only) and the audit boundary (Deviation 10, tool code only).
- `freeze verify` passed at the end (closing commit). Commits are pushed only to the private backup repository, on the user's instruction.
- Leftover sandboxes from the timed-out Haiku runs remain in `C:\sbx` (5 folders). They hold partial workspaces only and are not used by any run.
- `C:\sbx` also holds 9 loose files and folders (`base.xml`, `baseline_fail.txt`, `base_fail.txt`, `after_fail.txt`, `rds.tf.orig`, `repro_zz/`, `orig_extract/`, `orig_run/`, `issue_check/`), dated 28–29 Nov. They were written through `/c/sbx/...` paths by Haiku attempts that the in-run read guard invalidated: be-m02 (A r1, B r2), de-t13 (D r2, E r0) and do-t01 (E r0). Each of these attempts was re-run, or excluded in the case of A be-m02 r1. None of the kept traces refer to them (the reach check still reports 0 of 944), and no run reads them. They are left in place as evidence.

## v0.4 (branch `v0.4`; PREREG Deviation 12)

### State as of 2026-12-03 (in progress)
- **Done and committed:** PREREG addendum (`280c606`); harness fixes in `executors.py`/`runner.py` (venv check before/after incl. timeout, trace saved on timeout as `...__timeout.jsonl`, scratch folder named in the prompt, deny-write ACL on `C:\sbx`, `C:\sbx\_bash`, the slot and `slot/runs` during a run, deny-write ACL on shared venvs' site-packages, all result segments summed, `wall_s` recorded, sandboxes now under `<slot>/runs`); fast opt-in gates in `sg_check.py` (hooks do nothing unless `SENIORGATE_GATES=1` or `.seniorgate/gates`; changed files only restored in place with a journal; cache by file hash; added/edited test functions only; 120 s budget -> WARN; blocks at most once) with `seniorgate/tests/test_sg_v04.py` (29 gate tests pass); `tools/mine_fresh.py`, `tools/curate_view.py`, `tools/fresh_fetch.py`, `tools/fresh_entries.py`, `tools/build_fresh_tasks.py`, `tools/analyze_fresh.py`; `bench/seniorbench/freeze_fresh.py`; `--split fresh --confirm-fresh-run`, condition code `F` (= SeniorGate 0.4) in the runner; `controls.py --fresh`.
- **Smoke run** of the new harness (Haiku, A, be-d01): ran, score 0.80, no read-guard hit, locks in place.
- **Fresh set mining:** search by repo (`bench/mining/fresh_prs*.jsonl`), inspection (`fresh_candidates.jsonl`), curation by me from comment text only: comment must name a concrete defect in added code (cue-word pre-filter in `curate_view.py`; style/naming/docs/questions skipped). 24 tasks built so far (8 backend, 11 data, 5 devops), all 96 control checks pass. Entries are in `tools/fresh_entries.py`; more are being added from `fresh_prs_e.jsonl` (search5) before the freeze. No model has seen any fresh task.
- **Next:** finish the fresh set (target about 40; report the real number), `freeze_fresh write`, append the hash to PREREG's Lock record and commit BEFORE any tuning; dev re-run of A and C-0.3.1 (Haiku, 3 runs, new harness) vs the 8a2 figures (A 0.867, C 0.958); build condition F (v0.4 skill, `tools/build_conditions.py` needs an F target); tune <= 5 iterations on old splits only (Sonnet); fresh evaluation A, D, C, F on Sonnet then Haiku, 3 runs; `tools/analyze_fresh.py`; trace audit; RESULTS v0.4 section; README; push `v0.4` branch (public repo, so only after results are written go to master).
- Usage pacing: STOP by 85% of the 5-hour window and 85% weekly (hard max 95%).
- Note for the next session: the shell tool eats backslash escapes inside heredocs (`\n`, `\b`, `\0`); write Python files with the Write/Edit tools.

### v0.4 step: dev re-run of A and C-0.3.1 under the new harness (2026-12-03)
- Haiku 5.5, 3 runs, 30 dev tasks, 4 parallel shards (`tools/orchestrate.py`, files `bench/results/{A,C}_v04dev_haiku_s*.jsonl`). C is built from tag `seniorgate-v0.3.1`, unchanged.
- **Result: nothing shifted.** Senior rate A 0.866 (8a2: 0.867), C 0.960 (8a2: 0.958), C minus A +9.5 pp (8a2: +9.1 pp). Per role C minus A: backend +4.5, data engineer +8.7, devops +15.2 pp (8a2: +7.6, +4.8, +15.0). Cost per run A $0.0059, C $0.0096. Trace audit: 180 rows, 0 invalid, 0 without a trace.
- Interruptions: (1) a run killed hard left a deny entry on a bash slot folder, so the next batch could not create its /tmp junction (exit 1); the harness now clears the slot's deny entries before each run. (2) the disk guard (15 GB free) stopped the last C row; the drive was 98% full for unrelated reasons, the user freed space and the row was run. No rows were discarded.

### v0.4 tuning log (Sonnet 5.5, 18 old review tasks: 6 dev + 12 test, 3 runs; tuning measure = review senior rate)
- **Iteration 0 (baseline, skill 0.4.0 as first written).** C-0.3.1 0.864, F 0.809 (F minus C -5.6 pp; `bench/results/[CF]_tune0_sonnet_s*`). Criteria passes of 54: found_issue C 45, F 41; rated_serious C 43, F 36; low_noise C 52, F 54. Median wall-clock C 37 s, F 34 s. Cause read from the traces: F's rule "report only what you traced to a failing case; drop findings you can't state as when X then Y" made it drop plausible deadlock and compatibility risks (e.g. de-d09: C reported the non-reentrant Lock as major, F reported only a minor and wrote that it left the deadlock out as too speculative).
- **Iteration 1 (made, not yet measured).** Review step A3/B4/B5 reworded: a plausible high-impact risk whose trigger can't be confirmed from the code is still a finding, with the condition stated and severity set by the impact; the most serious defect comes first. The run hit the 5-hour usage limit before any row was recorded (nothing from it is kept). A hard stop (`bench/STOP`) is in place until the window resets (about 3 h). Mid-run usage was not checked between the 108-row baseline and the next launch: the 85% stop line was crossed without a stop; the next launches check usage first.
- **Iteration 1 result (same 18 tasks, 3 runs, Sonnet; `F_tune1_sonnet_s*`).** F 0.870 vs C-0.3.1 0.864 (+0.6 pp), and +6.1 pp over iteration 0 (0.809). Criteria passes of 54: found_issue F 46 (C 45), rated_serious F 41 (C 43), low_noise F 54 (C 52). Median wall-clock F 32 s, C 37 s. Per-task changes F vs C: de-d09 0.89 to 1.00, do-t18 0.33 to 0.56, do-t17 0.22 to 0.33, de-t17 0.89 to 0.67, do-t20 0.89 to 0.78. `tools/tune_cmp.py` prints this view.
- **Regression-test check (24 dev change tasks, 1 run, Sonnet; `{F_regF,C_regC}_sonnet_s*`).** regression_test criterion 16/16 for both C and F (no drop; limit was 3 pp); senior rate C 0.990, F 0.979 (one task, do-d07-staging-environment, 1.00 to 0.75); functional 1.000 for both; median wall-clock C 40 s, F 35 s; turns per run C 9.9, F 10.2.
- **Tuning stopped after iteration 1** (2 of the 5 allowed measured: iteration 0 baseline and iteration 1). The goal on the tuning set (F at least C) is met, and the remaining per-task misses depend on which defect a given PR hides, not on the procedure; more text changes would fit these 18 tasks. Skill text for F is final at commit of this entry.

### v0.4 final state (2026-12-05)
- Fresh evaluation done: Sonnet 540 rows (5 runs), Haiku 324 rows (3 runs), audits 0 invalid, registered analysis run (`analysis_fresh_{sonnet,haiku}.json`); RESULTS.md has the v0.4 section, README the update. Sonnet: F−D +12.8 pp, F−C +4.2 pp (goals H-v1, H-v2 met; H-v3 wall-clock not met). Haiku: nothing shown.
- Driver and limits: `tools/fresh_driver.py` capped each window at an estimated 7.5 USD of list cost (8.5 pp of window per list dollar); one window crossed the user's 95% line by in-flight runs (96%), recorded above. Weekly usage peaked at 61%.
- Not done: the opt-in gate speed was not re-measured on a large repository (e.g. de-m04).
- Freeze verified before and after the runs: `freeze_fresh verify` and `freeze verify` both OK; conditions C, D, E current (built from tag `seniorgate-v0.3.1`).

