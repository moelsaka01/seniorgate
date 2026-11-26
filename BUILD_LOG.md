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
