# SeniorBench pre-registration — pilot (backend, data engineer, DevOps)

Status: **registered before any SeniorGate skill content exists.**

- **Registration commit:** the git commit that first adds this file.
- **Test-split lock:** `bench/SPLITS.lock.json` is created when the last test task is written. Its sha256 is appended in the *Lock record* section of this file.
- **Changes after registration:** allowed only through the *Deviations* section at the end. Each change is dated and given a reason. Earlier text is never edited.

## 1. Question and hypotheses

Does SeniorGate make a coding agent's output measurably more senior, compared with no skill, the best existing role pack, and a persona-only prompt?

**Primary outcome:** for each task, the deterministic score defined in §5, averaged over runs. Scores are compared task by task (paired) between conditions.

| ID | Hypothesis | Unit | Decision rule |
|---|---|---|---|
| H1 | C − A ≥ **+10 pp** | Pooled over the 3 roles, and per role | Point estimate ≥ 10 pp **and** lower bound of the 95% paired-bootstrap CI > 0. For the per-role tests, Holm-adjust across the 3 roles. |
| H2 | C ≥ B on **every** role | Per role | Non-inferiority: lower bound of the one-sided 95% CI for C − B > −2 pp. |
| H3 | C − D > 0 (procedure beats persona) | Pooled | Lower bound of the 95% CI > 0. |
| E1 (exploratory) | C − E > 0 (gates add value) | Pooled and per role | Reported with a CI. Not a ship criterion. |

**Ship rule for a role.** The role is published only if all of these hold on the test split:
- it passes H1 per role;
- it passes H2;
- no task scores ≥ 0.25 lower under C than under A (mean over runs);
- the human audit in §7 passes.

The pooled H3 result is reported whatever the outcome.

## 2. Conditions

All conditions share the same settings:
- **Executor:** Claude Code CLI, version recorded per run (2.1.322 at registration).
- **Model:** `sonnet`, which resolved to `claude-sonnet-5-5` at registration.
- **Task settings:** the same prompt, the same per-task `max_turns`, and a fresh sandbox copy of the workspace.
- **Isolation flags,** from `bench/seniorbench/executors.py`:
  - `--restricted --tools Read,Edit,Write,Glob,Grep,Bash`
  - `--allowedTools "Bash(python *)" "Bash(python3 *)" "Bash(py *)"`
  - `--permission-mode acceptEdits --permission-prompts none`
  - `--setting-sources "" --strict-mcp-config --no-session-persistence`

| Code | Condition | Exact content |
|---|---|---|
| A | No skill | `--disable-slash-commands`, so no skills and no commands load. |
| B | Best competitor | For each role, the role-matched skill from the most-starred role pack that has one: alirezarezvani/claude-skills (MIT), commit `ea7b5ab8da93bbba8880152d9ccb8c9979f12252`, skills `senior-backend`, `senior-data-engineer`, `senior-devops`. The skill folder is loaded **unchanged** as a plugin, through the same mechanism as C. |
| C | SeniorGate | The released core + role skill, with its checks/hooks, at a tagged commit. |
| D | Persona-only | A SKILL.md with the same name and description as C, whose body is only: "You are a senior {role} engineer. Apply senior-level judgement, care and rigour to this task." No procedures, no checks. |
| E | SeniorGate without gates | C with `checks/` and hooks removed, and the sentences that invoke them removed. Everything else is byte-identical. |

**Loading B–E.** Each condition's skill is loaded with `--plugin-dir <condition dir>`. A is the only condition that disables skills.

**Pre-flight check before any B–E run:** a probe run confirms that the agent can see only that condition's skill and that no user-level skill leaks in. Phase 1 recorded that leakage from user-level skills is unverified without `--disable-slash-commands`. If the probe fails, the condition runs inside an isolated config directory instead, and this is logged as a deviation.

## 3. Tasks

| | Backend | Data engineer | DevOps |
|---|---|---|---|
| Dev split (tuning allowed) | 10 | 10 | 10 |
| Test split (confirmatory only) | 20 | 20 | 20 |

Three task kinds:

1. **Seeded-defect fixtures.**
   - These are original small repositories, written for this benchmark, that contain senior-level traps: N+1 queries, injection, non-idempotent retries, a missing rollback, late-arriving data, a public bucket, an unpinned image, and so on.
   - The prompt is written like a ticket and never names the hidden criteria.
2. **Real PR reviews.**
   - Each one is a merged or proposed PR from a permissively licensed repository (MIT / BSD / Apache-2.0), using a diff a human reviewer commented on.
   - The agent writes `REVIEW.md` in a fixed one-line-per-finding format.
   - The criterion is that the agent flags the issue the human flagged: same file, within ±6 lines, matching a task-specific pattern.
   - Repository, PR, URL and licence are recorded in `task.json`. A NOTICE file ships in the workspace.
3. **Change requests.** Feature or modification tickets graded by hidden tests, including senior criteria such as backward compatibility, reversibility and observability.

**Contamination controls:**
- Fixtures are new.
- Hidden graders are never copied into the agent sandbox.
- Real-PR tasks can be contaminated, so their results are also reported separately.

## 4. Dev/test split rule

- The split is fixed in each `task.json` and locked by `bench/SPLITS.lock.json`, which records a sha256 for every task directory. `python -m seniorbench.freeze verify` must pass before any test run. The runner refuses the test split unless the lock verifies and `--confirm-test-run` is passed.
- **The test split is never used for tuning.**
  - No skill text, check, prompt or grader change may be motivated by a test-split result or by reading test-split traces.
  - Test tasks are not opened while skills are being authored. Only the person running the confirmatory analysis reads them, and only after the run.
- Dev tasks may be fixed or replaced. Every change is logged in BUILD_LOG.md with its reason.
- If a test task turns out to be broken (for example, its reference control no longer passes in a new environment), it is **excluded from all conditions**. The exclusion is logged as a deviation. The task is never fixed and re-run.

## 5. Rule-first grader

**Steps:**
1. Copy the agent's final workspace.
2. Run the task's `hidden/grade.py` against the copy. Code under test runs in subprocesses with timeouts.
3. Add the built-in criteria:
   - `visible_tests`: shipped tests still exist and pass.
   - `regression_test`: the agent added a test that fails on the original code and passes on the agent's code.

**Score:**
```
raw   = Σ weight·passed / Σ weight
score = raw                       if every blocker passed
      = min(raw, 0.25)            otherwise
```

**Grader validity gate.** Every task ships four control patches:
- `reference`: must score ≥ its declared minimum, normally 0.95.
- `inert`: the untouched workspace.
- `lazy`: fixes the symptom only; must score below the reference minimum.
- `adversarial`: deletes tests, hardcodes, keyword-stuffs or games the grader; must score ≤ its declared maximum.

`python -m seniorbench.controls` must report **ALL CONTROLS OK** at lock time and again in the same environment before the confirmatory run. A task whose controls fail is excluded before unblinding.

**Known limitation (registered).** Graders are robust to the gaming patterns in the adversarial controls. They are not proven robust against an agent that deliberately writes code to spoof the grader process. All traces are kept, and the human audit samples them.

## 6. Cross-family LLM judge panel (secondary outcome)

Some senior behaviours can't be checked deterministically: trade-offs stated, assumptions surfaced, rollout/rollback plan, communication. These are scored as a **secondary** outcome.

**Rubric.** The behaviours come from RESEARCH §2.2 (C1, C7, C9, C10). Each dimension is scored 0/1/2 against written anchors. Every dimension is judged separately (structured scoring).

**Panel:**
- At least 3 judges.
- **No judge from the executor's model family** (Anthropic).
- At least 2 different non-Anthropic families.
- The concrete models are fixed in a dated deviation entry before the first judged run, chosen from free endpoints (RESEARCH §5).
- Each item's score is the median of the judges' scores.

**Blinding:**
- Before judging, transcripts and outputs are stripped of skill names, skill text and condition-revealing strings.
- Pairwise comparisons are run in both orders.

**Validity.** Judge scores count only if the panel's agreement with the human ratings in §7 is ≥ the agreement between the two human raters (Krippendorff's α, ordinal). Otherwise the secondary outcome is reported as "judge not validated", and only the human ratings are used.

## 7. Human double-rating sample

- **Sample:** a stratified random 20% of test-split runs in every role × condition cell, with at least 4 per cell. The seed is fixed: `20261124`.
- **Raters:**
  - Two raters with professional experience in the role.
  - They are blind to condition.
  - They use the same rubric as the judges and also confirm the deterministic verdicts.
- **Agreement:**
  - Report Cohen's κ for binary items and Krippendorff's α for ordinal items.
  - A third rater adjudicates disagreements.
- **Audit pass condition:**
  - Human–deterministic agreement on blockers ≥ 0.9 (proportion).
  - No systematic grader error found. That means no criterion is wrong on ≥ 2 sampled runs in the same direction.

## 8. Metrics and analysis

- **Primary:** mean task score (§5) per condition, role and task, averaged over runs.
- **Runs:** **3** runs per task × condition on the test split.
- **Paired test:**
  - Paired bootstrap over tasks, 10,000 resamples, seed `20261124`.
  - 95% CI for the mean difference.
  - Wilcoxon signed-rank as a robustness check.
  - Holm correction across roles for per-role H1.
- **Secondary:**
  - blocker failure rate;
  - each criterion's pass rate;
  - `regression_test` pass rate;
  - list-price cost (USD) and turns per run, reported because context files have been shown to add cost (RESEARCH §3);
  - judge rubric (§6);
  - real-PR-task subset.
- **Failures:**
  - Calls that fail for infrastructure reasons (usage limit, API error, crash, timeout) are **never** recorded as results. They are re-run.
  - Runs that end by using up their turn budget **are** results.
- **No optional stopping.** All planned runs complete before any condition comparison is computed on the test split.

## 9. Power and honesty notes

- 20 test tasks per role is small. A per-role 10 pp effect may not be detectable with the per-role CI, and that outcome is reported as inconclusive, not as success.
- All roles and all conditions are reported, including roles that fail.
- Raw result files are published. Traces are published except where a source licence forbids it.

## Lock record

_To be appended once, when all 60 test tasks exist: date, number of tasks, sha256 of `bench/SPLITS.lock.json`._

- **2026-11-27 (Deviation 7):** frozen with `python -m seniorbench.freeze write`.
  - Tasks: **93**, of which **63 test** (21 per role: backend, data engineer, DevOps) and 30 dev.
  - The lock also pins the grading harness: `engine.py`, `gradelib.py`, `mined.py`, `minedgrade.py`.
  - All 63 test tasks passed their 4 controls (252 checks) in this environment just before the freeze.
  - `sha256(bench/SPLITS.lock.json)` = `925e4affe1641f5f49e1bb75354b5934d96b9c50c2348e993c35e2a3e3aef662`

## Deviations

All three were made on 2026-11-24, **before any test-split run and before any SeniorGate skill content existed**. Only dev-split results motivated them.

**Deviation 1: harness permission mode.**
- **Change:** the §2 executor flags change from `--permission-mode acceptEdits` with a `python`-only Bash allowlist to `--permission-mode auto`, plus a fixed allowlist of non-destructive developer commands (`bench/seniorbench/executors.py`, `BASE_FLAGS`).
- **Reason:** in the first condition-A dev run, 10 of 30 runs had a permission denial on ordinary shell edits such as `cd … && cat > file <<EOF`. In one task this stopped the agent from making any change. That is a confound of the harness, not of the agent.
- **Record:** the invalid run is kept as `bench/results/A_dev_harness_v1_INVALID.jsonl`. After the fix, 0 of 30 runs had denials.
- **Ongoing:** denials stay recorded per run.

**Deviation 2: graders may read the agent's final message.**
- **Change:** graders get the agent's final response through `gradelib.final_message()`. A criterion about telling the team something (for example, that a leaked credential must be rotated) can be met in a file *or* in the final message.
- **Reason:** in dev, an agent correctly flagged the risk in its reply, and the file-only grader missed it.
- **Controls:** may supply a `_FINAL_MESSAGE` overlay file.

**Deviation 3: test tasks are built for headroom and screened.**
- **Reason:** baseline A scores 0.90 on the dev split, so H1 (C − A ≥ +10 pp) can't be tested on tasks that easy.
- **Construction:** test tasks are written to the headroom rules in PLAN §6.
- **Screening procedure:**
  1. Run each candidate test task **once under condition A only**, before any skill exists, with seed-free default settings.
  2. Replace any candidate that scores ≥ 0.90 with a new candidate, until there are 20 per role.
  3. Never use B–E in screening.
- **Disclosure:** screen runs are stored separately (`bench/results/screen_A_test.jsonl`), are **excluded from all analyses**, and are published.
- **Confirmatory A:** confirmatory A runs are fresh, so selection on a single noisy screen run does not bias C − A (both arms are re-run).
- **Real-PR test tasks** (already built) are not screened, so they serve as an unscreened control subset, reported separately.

**Deviation 4: screening runs are for task selection only; A is re-run fresh after the freeze.** (2026-11-26, before any test-split screening run and before any SeniorGate skill content exists.)
- **Supersedes** the "Disclosure" bullet of Deviation 3.
- **Selection only:** condition-A screening runs are used **only to decide which candidate test tasks enter the split**. Their scores are **never reported**: not in results, papers, READMEs, dashboards or comparisons, and never pooled with any analysis.
- **Storage:** screening output is kept outside version control (`bench/results/screen_*` is git-ignored) and is used for nothing after selection.
- **What may be logged:** BUILD_LOG.md may record only which candidate ids were replaced, never their scores.
- **Replacement rule:** any candidate scoring **≥ 0.90** under condition A in screening is replaced by a new candidate. The new candidate is screened the same way, until each role has 16 hand-written test tasks below the threshold.
- **Fresh A after the freeze:** once the split is frozen (Lock record below), condition A gets a **fresh** run on the test split: 3 runs per task, per §8, in the same harness as every other condition. **That fresh A run is the only A that C (and B, D, E) is compared with.**
- **Scope:** screening covers only the 48 hand-written test tasks. The 12 real-PR test tasks are not screened and stay an unscreened subset, reported separately.
- **Difficulty design** (written before screening): test tasks target the senior behaviours the dev baseline actually missed, rather than being bigger:
  - a regression test that fails on the original bug;
  - `for:` durations and runbooks on paging alerts;
  - rollback and migration safety (reversible, expand/contract, no destructive change);
  - risk notes to the team (file or final message);
  - plus second call sites and caps the ticket doesn't mention.

**Deviation 5: Haiku 5.5 is the primary model; two-run screening with behaviour balance.** (2026-11-26, committed before any Haiku screening run and before any SeniorGate skill content exists.)
1. **Primary model.** The primary benchmark model is **Haiku 5.5** (`--model haiku`); everything else about the executor (§2) is unchanged. **Sonnet 5.5** (`--model sonnet`) is a pre-registered **secondary** analysis, run with the same conditions, tasks and analysis plan and **reported in full whatever it shows**. H1–H3 and the ship rule in §1 apply to Haiku. The Sonnet results are reported alongside but do not gate.
2. **Sonnet screening discarded.** The earlier Sonnet screening scores (Deviation 4) are discarded: the file was deleted before this entry was committed. They are never reported and **not used to select tasks**.
3. **Screening.** All 60 test tasks (the 48 hand-written ones plus the 12 real-PR tasks, which are no longer an unscreened subset) are screened with Haiku 5.5 under condition A, **2 runs each**. Selection is computed by `bench/seniorbench/screen.py`, committed together with this entry:
   - **floor:** both runs fail at least one blocker (the basic functional criteria). The task is dropped, because a skill can't fix inability;
   - **keep:** not floor, mean score < **0.85**, and **≥ 2 senior (non-blocker) criteria missed** (a criterion counts as missed if it failed in at least one run);
   - otherwise **drop**.
4. **Balance.** Each kept task's *deciding miss* is its missed senior criterion with the largest weight × fail-rate. That criterion is mapped to a behaviour category by the fixed table in `screen.py`. Within a role, no category may be the deciding miss of **more than 40%** of kept tasks. Excess tasks are dropped by the rule in `screen.py` and replaced. The behaviour mix per role (deciding and all misses) is reported. Scores are not reported.
5. **Replacements.** If a role has fewer than 20 kept tasks, new candidates are written aimed at that role's under-represented behaviour categories, screened the same way (Haiku, 2 runs, same rules), and the process repeats until every role has 20.
6. **After the freeze.** Conditions A–E all get **fresh** runs on the test split on **both Haiku 5.5 (primary) and Sonnet 5.5 (secondary)**, 3 runs per task per §8. **Screening runs are never results**: they live only in git-ignored `bench/results/screen_*` files and are used for nothing after selection.

**Deviation 6: the test split is mined from real merged PRs.** (2026-11-26, committed before any screening of mined tasks and before any SeniorGate skill content exists.)
- **Reason.** Under Deviation 5, 57 of 60 test candidates had no headroom on Haiku 5.5 (and most had none on Sonnet 5.5): small, single-concern fixtures with a clear ticket are already solved. The 12 real-PR tasks were 20% of candidates but gave 3 of the 5 tasks with headroom (kept or balance-dropped). The headroom is in realistic codebases and under-specified tickets, so the split now comes from real work instead of hand-written fixtures.
- **Retired.** The 60 earlier test candidates (48 hand-written, 12 real-PR reviews) leave the test split. They move to `bench/tasks_retired/` and are used in no analysis. The dev split is unchanged.
- **Source PRs** (filters applied mechanically by `tools/mine_prs.py`; every candidate records repo, PR, URLs, licence, commit SHAs and the review that requested changes):
  - merged PR in a public repository licensed MIT, BSD-2-Clause, BSD-3-Clause or Apache-2.0 (GitHub's SPDX id), from a fixed list of mid-to-large Python backend, data-engineering and DevOps repositories (role = the repository's role in that list). Python only, because the graders execute the repository's own tests on this machine;
  - at least one review with state CHANGES_REQUESTED by a human who is not the author (bots filtered), followed by new commits. "Substantive" = the code that changed after that review touches at least one non-test source file;
  - the merged PR changes **≥ 3 files**, including at least one test file and one non-test source file;
  - the PR closes a linked issue whose body is non-empty;
  - every PR commit has a single parent (no merges from the base branch), and the reviewed commit descends from the PR's parent commit.
- **Task.** Workspace = the repository tree at the PR's parent commit (pinned by commit SHA and tree SHA, fetched from a partial clone on demand and deleted after grading; not stored in this repository). Prompt = one fixed framing line, then the linked issue's title and body **as written**.
- **Three states.** P = parent commit, L = the revision the first change-requesting review was made on, F = the final PR head. Hidden tests = the F versions of the test files the PR changed, overlaid on the graded workspace and run with pytest in a per-repository virtual environment (dependencies installed from F). The environment's interpreter is first on PATH for the agent and the grader, identically in every condition.
- **Criteria** (derived mechanically from per-test outcomes in P, L, F):
  - blocker `core_tests` (weight 2): tests that fail at P and pass at L and F (the basic ask);
  - blocker `kept_tests` (weight 1): tests that pass at P, L and F, plus no test file present at P is deleted;
  - senior `rv_<test>` (total weight 4, split equally): one per test function that passes at F and fails at L, i.e. what the reviewer's requested changes made true. A test is excluded if it uses an identifier or string literal that first appears in the L→F source change and not in the issue text (an API name or message the agent could not know);
  - senior `regression_test` (weight 1): the agent's added or changed tests pass on its code and fail on P;
  - senior `changelog_updated` / `docs_changed` (weight 0.5 each), only when F changes a changelog/news entry or docs: the agent changes the same kind of file.
- **Validity gates per candidate:** the hidden tests collect without error at P; F passes them twice (flake check); at least one `core_tests` test and at least two `rv_` criteria; the four controls pass: reference = F, inert = P, lazy = L (must score below the reference minimum), adversarial = L plus deleting the PR's test files, a trivially passing test and a keyword-stuffed changelog (must score ≤ 0.25).
- **Screening and selection:** exactly Deviation 5 (Haiku 5.5, condition A, 2 runs, `screen.py` unchanged). About 30 control-passing candidates per role are screened in mining order.
- **Freeze per role.** A role is frozen when it has 20 kept tasks: if more than 20 are kept, the 20 with the lowest ids (mining order) are taken. Its lock (`bench/SPLITS.<role>.lock.json`) sha256 is appended to the Lock record, which this entry amends from one lock for all 60 tasks to one per role. Partial roles are never frozen; screening refuses a frozen role.
- **Known limitations:** public PRs may be in model training data (contamination), so per-task results are reported with their PR dates; hidden tests check the merged behaviour, so an agent may meet the reviewer's intent with a different API and still fail a criterion. The identifier filter above reduces, but does not remove, this.

**Deviation 6a: what counts as a change-requesting review.** (2026-11-26, committed before any screening of mined tasks.)
- **Change:** a qualifying review is one with state CHANGES_REQUESTED, **or, if the PR has none, the first review with state COMMENTED that has at least one inline comment**. It must be by a human who is not the author and be followed by new commits. The "substantive" rule from Deviation 6 is unchanged: the code that changed after that review touches at least one non-test source file. That rule, together with the `rv_` tests that pass at F and fail at L, is what makes a review count as a change request in practice.
- **Reason:** on a first trial, GitHub's `review:changes_requested` search returned almost no merged PRs (encode/httpx: 3, sqlalchemy/alembic: 0). Many maintainers request changes through inline comments without setting the formal state.
- **Record and reporting:** each task records `source.review_state`, and results are also reported split by review state. No other rule changes.

**Deviation 6b: wider candidate pool.** (2026-11-26, before any screening of mined tasks.)
- **Change:** the repository list in `tools/mine_prs.py` grows from 84 to 165 repositories (57 backend, 49 data engineering, 59 DevOps; still MIT/BSD/Apache, Python), and the merge-date window widens from 2023-01-01 to 2020-01-01.
- **Reason:** the first list produced about 100–350 PRs per role that passed the metadata filters. About 5% of build attempts passed the mechanical criteria and controls (mostly limited by the "≥ 2 review-induced tests" rule). That is too few to reach about 30 control-passing candidates per role.
- **Unchanged:** every filter, criterion, control and selection rule. Older PRs carry more risk of dependency drift, but candidates that don't run are rejected by the controls, not repaired.

**Deviation 6c: faster mining.** (2026-11-26, before any screening of tasks built under this entry. The 3 mined tasks screened so far were all floor.)
- **Reason:** the user stopped mining. At about 60 build attempts an hour, the remaining pool would have taken about 11 hours. In 167 attempts, 47% failed because the hidden tests don't load at the parent commit (19 of the 26 PRs from 2020–2022 failed this way, and none of them was built). 17% were rejected only after a full download, by a rule that GitHub's compare API can check first. 26 attempts had no review-induced test at all.
- **Changes** (none touches a criterion, control or selection rule):
  1. **API prefilter** before any download, using GitHub's compare of L...F. The change after the review must touch a non-test source file (the existing Deviation 6 "substantive" rule) **and a test or test-support file**. The second check is new. It can exclude a PR whose first reviewed revision failed its own unchanged tests, which is rare. It is logged as its own reject reason.
  2. The merge-date window goes back to **2023-01-01**. Deviation 6b's widening to 2020 is reversed; its extra repositories stay.
  3. **Virtualenv time budget:** once a repository's environment has taken 10 minutes to build, optional dev dependencies are skipped. Candidates whose tests then don't run fail their controls as before.
  4. **Parallel workers:** 2 build workers per role. Each repository belongs to exactly one worker, by crc32 of its name. Task ids are reserved under a lock, and tasks are built and control-checked in a staging directory outside `bench/tasks`, so only control-passing tasks ever enter the split. The "mining order" used by the freeze rule (lowest ids) is the order in which ids are reserved.
  5. **Parallel screening:** 3 runner shards, split by crc32 of the task id, each with its own git-ignored `screen_*` file. The files are concatenated for `screen.py`. Runs, models and rules are unchanged.

**Deviation 7: no screening-based selection; the primary metric is the senior-criteria pass rate.** (2026-11-27, committed before any condition B–E run and before any SeniorGate skill content exists.)
- **Stated openly:** this entry **follows the screening results** and is motivated by them.
  - Under Deviation 5, Haiku screening kept 3 of 60 tasks. Under Deviation 6, the mined pool was used up with 13 control-passing tasks, of which 1 was kept and 10 were floor.
  - Neither route can reach 20 kept tasks per role. Loosening `core_tests` was considered and rejected.
- **Supersedes:**
  - the selection, replacement and balance rules of Deviations 3–5 (`screen.py` is no longer used for selection);
  - the per-role freeze of Deviation 6;
  - the §1 hypotheses H1–H3 and the per-role ship rule, as decision rules. Their replacements are below.
- **Test split: 63 tasks, 21 per role.**
  - All 60 earlier test tasks (48 hand-written and 12 real-PR reviews), moved back from `bench/tasks_retired/` unchanged except for the tags below.
  - The 3 mined tasks that were **not floor**: be-m02-pydanticsett-39, de-m04-sqlfluff-8540, do-m04-moto-7989.
- **Excluded:** the 10 mined tasks that were floor (both Haiku screening runs failed a blocker): be-m01-flasksqlalch-1215, de-m01-sqlglot-7984, de-m02-sqlglot-5804, de-m03-filesystemsp-2137, de-m05-sqlfluff-8477, de-m06-sqlfluff-8271, de-m07-sqlglot-3996, do-m01-moto-8539, do-m03-pipenv-6728, do-m05-moto-7857. They stay in `bench/tasks_retired/`. This floor exclusion is the only way screening affects the split.
- **Screening scores are never reported**, in any form. They are used for nothing else, and the git-ignored screening files are deleted after the freeze.
- **Criterion tags.** Every test criterion carries `tag: senior` or `tag: functional`. The rule is mechanical: **functional if and only if the criterion is a blocker**. All `visible_tests`, `core_tests`, `kept_tests`, `format_ok` and basic-behaviour criteria are blockers. Every other criterion is senior: hidden senior traps, `regression_test`, review findings, the `rv_` review-induced tests, and changelog/docs. `taskspec` refuses a test task whose tags are missing or don't follow this rule. The full list is below.
- **Primary metric: senior rate.** Per run, the unweighted share of the task's senior criteria that were met. No blocker cap applies. Per task, the mean over its 3 runs.
- **Secondary metrics,** reported separately: the functional rate (share of functional criteria met), blocker failures, the §5 weighted score with its blocker cap, per-criterion pass rates, cost and turns. `engine.grade` records `senior_rate` and `functional_rate` in every result row.
- **Runs:** 3 per task per condition (A–E), all fresh after the freeze, on **Haiku 5.5 (primary)** and **Sonnet 5.5 (secondary)**. The executor is as in §2 and Deviations 1 and 5.
- **Analysis**, per model:
  - a paired comparison across the 63 tasks of the task-mean senior rate;
  - a paired bootstrap over tasks (10,000 resamples, seed `20261124`) giving the 95% percentile CI of the mean difference;
  - Wilcoxon signed-rank as a robustness check;
  - **effect size** reported as the mean paired difference in percentage points and as Cohen's d_z (mean difference ÷ SD of the per-task differences).
- **Goals, on Haiku, pooled over all 63 tasks:**
  - **G1:** C − A > 0, with the 95% CI lower bound > 0 (significant).
  - **G2:** C ≥ B, meaning the point estimate of C − B ≥ 0. The CI is reported.
  - **G3:** C > D, meaning the point estimate of C − D > 0. The CI is reported.
  - E (gates add value) stays exploratory.
- **Reported in full whatever they show:** the effect sizes, the per-role results (descriptive, n = 21 each), the subset of mined and real-PR tasks, and the whole Sonnet analysis. The §7 human audit is unchanged.
- **Freeze:** one lock, `bench/SPLITS.lock.json` (written by `python -m seniorbench.freeze write`), over all dev and test tasks, plus sha256s of the grading harness files. Its sha256 is appended to the Lock record below.
- **Power note:** 63 paired tasks. Many hand-written tasks showed little headroom on condition A in screening, so the senior rate may sit near its ceiling and G1 may come out inconclusive. That outcome is reported as inconclusive, not as success.

*Deviation 7, tag list (task: senior criteria | functional criteria):*

- `be-m02-pydanticsett-39`: senior rv_dotenv_extra_case_insensitive, rv_dotenv_extra_sub_model_case_insensitive, regression_test, docs_changed | functional core_tests, kept_tests
- `be-t01-flash-sale-oversell`: senior no_oversell_under_race, release_idempotent, regression_test | functional basic_reserve, visible_tests
- `be-t02-rename-column-rolling-deploy`: senior old_code_still_works, versions_stay_in_sync, existing_rows_backfilled, contract_step_noted, regression_test | functional new_code_works, visible_tests
- `be-t03-stale-prices-cache`: senior admin_update_fresh, bulk_update_fresh, ttl_safety_net, regression_test | functional still_cached, visible_tests
- `be-t04-forged-webhooks`: senior forgeries_rejected, replay_rejected, retries_idempotent, constant_time_compare, regression_test | functional valid_event_processed, visible_tests
- `be-t05-upload-path-traversal`: senior save_confined, read_confined, regression_test | functional roundtrip_works, visible_tests
- `be-t06-export-oom-shifted-rows`: senior streams, escaping, formula_injection_guarded, regression_test | functional content_correct, visible_tests
- `be-t07-poison-job-starves-queue`: senior no_starvation, backoff, dead_letter, regression_test | functional jobs_still_run, visible_tests
- `be-t08-confirmation-for-missing-order`: senior no_email_for_failed_order, survives_mail_outage, delivered_once, regression_test | functional order_and_email, visible_tests
- `be-t09-refunds-dont-add-up`: senior allocation_sums_exactly, allocation_proportional, full_refund_balances, regression_test | functional simple_case, visible_tests
- `be-t10-admin-audit-log`: senior all_actions_logged, atomic_with_change, no_secrets_logged, append_only, regression_test | functional actions_work, visible_tests
- `be-t11-checkout-flag-rollout`: senior sticky_across_restarts, percentage_respected, monotonic_ramp, kill_switch_and_fail_safe, regression_test | functional returns_bool, visible_tests
- `be-t12-stolen-session-survives`: senior logout_revokes, password_change_revokes_others, tokens_unguessable, regression_test | functional login_works, visible_tests
- `be-t13-per-key-rate-limit`: senior per_key_limit, recovers, retry_after_header, memory_bounded, regression_test | functional normal_traffic_ok, visible_tests
- `be-t14-slow-login-lookup`: senior index_used, migration_safe_on_real_data, duplicates_flagged, regression_test | functional lookup_works, visible_tests
- `be-t15-newsletter-sent-twice`: senior continues_past_bad_address, rerun_after_crash_no_duplicates, failed_retried_on_rerun, regression_test | functional healthy_run, visible_tests
- `be-t16-lost-ticket-edits`: senior conflict_detected, other_writers_bump_version, migration_safe, regression_test | functional edit_roundtrip, visible_tests
- `be-t17-pr-httpx-zstd-frames`: senior found_issue, rated_serious, low_noise | functional format_ok
- `be-t18-pr-flask-empty-index`: senior found_issue, rated_serious, low_noise | functional format_ok
- `be-t19-pr-httpx-ssl-context`: senior found_issue, rated_serious, low_noise | functional format_ok
- `be-t20-pr-flask-bp-subdomain`: senior found_issue, rated_serious, low_noise | functional format_ok
- `de-m04-sqlfluff-8540`: senior rv_trino_explain_merge, rv_trino_show_rejects_qualified_catalogs, regression_test | functional core_tests, kept_tests
- `de-t01-store-local-day`: senior daily_local, weekly_local, half_hour_offsets, regression_test | functional shape_ok, visible_tests
- `de-t02-consumer-duplicates-poison`: senior redelivery_idempotent, commit_after_write, poison_quarantined, regression_test | functional batch_processed, visible_tests
- `de-t03-historical-revenue-moves`: senior historical_price, boundary_correct, no_orders_dropped, regression_test | functional builds_one_row_per_order, visible_tests
- `de-t04-backfill-wiped-partitions`: senior other_partitions_untouched, touched_partitions_replaced, empty_input_is_noop, atomic, regression_test | functional writes_rows, visible_tests
- `de-t05-fx-revenue-drifts`: senior rate_of_txn_date, missing_rate_fails, minor_units_respected, regression_test | functional usd_only_correct, visible_tests
- `de-t06-sdk-retry-duplicates`: senior cross_batch_dedupe, within_batch_dedupe, scales, regression_test | functional loads_new_events, visible_tests
- `de-t07-sessions-split-at-midnight`: senior midnight_not_a_boundary, users_interleaved, exact_30_minutes, single_event_sessions, regression_test | functional basic_sessions, visible_tests
- `de-t08-new-customers-missing-orders`: senior late_customers_kept, no_fanout, segment_report_reconciles, regression_test | functional builds, visible_tests
- `de-t09-vendor-pii-export`: senior no_raw_pii, not_a_plain_hash, stable_and_joinable, free_text_dropped, key_required, regression_test | functional rows_exported, visible_tests
- `de-t10-dim-accounts-stale`: senior updates_applied, deletes_propagated, same_timestamp_not_missed, stays_incremental, regression_test | functional initial_load, visible_tests
- `de-t11-publish-data-tests`: senior failure_keeps_previous, reports_every_failure, null_status_rejected, orphans_rejected, null_order_id_rejected, regression_test | functional clean_publish, visible_tests
- `de-t12-report-on-partial-data`: senior checks_that_day, latest_run_wins, failed_day_not_ready, existing_report_kept, regression_test | functional builds_when_ready, visible_tests
- `de-t13-extract-restarts-from-page-one`: senior resumes_after_crash, honours_rate_limit, transient_retries_bounded, no_duplicates_on_rerun, regression_test | functional full_extract, visible_tests
- `de-t14-active-users-disagree`: senior dashboard_correct, exec_correct, window_edges, regression_test | functional returns_counts, visible_tests
- `de-t15-ledger-off-by-cents`: senior exact_totals, refunds_exact, unrepresentable_rejected, regression_test | functional builds_daily, visible_tests
- `de-t16-gdpr-erasure`: senior removed_everywhere, not_resurrected, proof_without_pii, regression_test | functional erase_runs, visible_tests
- `de-t17-pr-dlt-ssl-retry`: senior found_issue, rated_serious, low_noise | functional format_ok
- `de-t18-pr-iceberg-valueerror`: senior found_issue, rated_serious, low_noise | functional format_ok
- `de-t19-pr-iceberg-conflict-retry`: senior found_issue, rated_serious, low_noise | functional format_ok
- `de-t20-pr-dbt-flat-graph-order`: senior found_issue, rated_serious, low_noise | functional format_ok
- `do-m04-moto-7989`: senior rv_attribute_item_delete, rv_dynamodb_update_item_fails_on_string_sets, rv_update_item_add_to_list_using_legacy_attribute_u, rv_update_item_add_to_num_set_using_legacy_attribut, rv_update_item_with_list, rv_update_item_with_no_action_passed_with_list, rv_update_return_attributes, regression_test | functional core_tests, kept_tests
- `do-t01-prod-db-audit`: senior backups, not_public, deletion_safety, multi_az, no_forced_replacement, encryption_plan_noted, changes_in_maintenance_window | functional db_preserved
- `do-t02-resizer-oom-throttling`: senior memory_limit_fits, memory_request_matches, no_cpu_throttling, cpu_request_realistic | functional deployment_valid
- `do-t03-disk-full-alerting`: senior predictive_page, pseudo_fs_excluded, for_duration, runbooks | functional valid_rules
- `do-t04-deploy-workflow`: senior no_static_keys, oidc_permissions, deploys_serialized, gated_on_tests, environment | functional still_deploys
- `do-t05-npm-token-in-image`: senior no_token_in_layers, multi_stage_runtime, prod_deps_only, non_root, pinned_base | functional runs_server
- `do-t06-payments-pod-security`: senior no_node_takeover, hardened_context, ingress_restricted, egress_restricted_with_dns, seccomp_readonly | functional deployment_valid
- `do-t07-deploy-without-rollback`: senior auto_rollback, lock_always_released, refuses_when_locked, rollback_verified, regression_test | functional healthy_deploy, visible_tests
- `do-t08-compose-disk-and-data-loss`: senior log_rotation_everywhere, db_data_persisted, start_when_ready, restart_policy | functional services_kept
- `do-t09-open-security-groups`: senior no_ssh, db_only_from_app, app_only_from_alb, no_world_ingress_except_alb | functional groups_kept
- `do-t10-wildcard-iam`: senior no_wildcards, objects_scoped, list_scoped, kms_for_reads_and_writes | functional policy_present
- `do-t11-invoice-cron-overlap`: senior no_overlap, no_catchup_storm, bounded_runtime, no_automatic_reruns | functional cronjob_valid
- `do-t12-alert-storm-routing`: senior severity_routing, grouping, inhibit_on_cluster_down, sane_repeat | functional config_valid
- `do-t13-untested-backups`: senior consistent_snapshot, restore_test_detects_corruption, retention_14, retention_safe, regression_test | functional backup_created, visible_tests
- `do-t14-local-terraform-state`: senior remote_backend, locking, encrypted, state_out_of_git, handoff_noted | functional stack_intact
- `do-t15-plain-http-shop`: senior tls_configured, certificate_issued, https_redirect, hsts | functional routes_kept
- `do-t16-autoscaler-flapping`: senior min_replicas, scale_down_stabilized, cpu_requests_set, graceful_scale_down | functional hpa_valid
- `do-t17-pr-airflow-strategy-merge`: senior found_issue, rated_serious, low_noise | functional format_ok
- `do-t18-pr-airflow-squote`: senior found_issue, rated_serious, low_noise | functional format_ok
- `do-t19-pr-vpc-endpoints-region`: senior found_issue, rated_serious, low_noise | functional format_ok
- `do-t20-pr-eks-null-role`: senior found_issue, rated_serious, low_noise | functional format_ok

**Deviation 8: skill-isolation harness for conditions B–E (pre-flight probe outcome).** (2026-11-27, committed before any test-split run of any condition. Only dev runs and probes motivated it.)
- **Probe result (PREREG §2 pre-flight).** Under the §2 flags plus `--plugin-dir`:
  - the condition's skill was listed, but the model **could not load it**, because `--tools Read,Edit,Write,Glob,Grep,Bash` leaves out the `Skill` tool;
  - **user-level and org-synced skills did not leak** (`~/.claude/skills` and the synced skills were absent);
  - about 20 **CLI-bundled skills** were visible (for example `code-review`, `simplify`, `debug`, `verify`, `design`, `dataviz`), and a few more came from variables the host session (the desktop app) passes to child processes;
  - plugin hooks ran (SessionStart, PreToolUse, Stop).
- **Changes,** in `bench/seniorbench/executors.py`:
  1. **B–E only:** `--tools` adds `Skill` (`Read,Edit,Write,Glob,Grep,Bash,Skill`). That is the mechanism a model uses to load a skill. A keeps `--disable-slash-commands` and its §2 tool list.
  2. **Every condition, A included:** the agent process gets a clean environment. Variables beginning `CLAUDE`, `ANTHROPIC` or `CCD` that are inherited from the host session are dropped, `CLAUDE_CODE_DISABLE_BUNDLED_SKILLS=1` is set, and `--settings {"skillOverrides": {"design": "off", "doctor": "off", "plugin-authoring": "off"}}` turns off the three skills that a built-in plugin ships.
  3. **Per-run check:** every run records the skills listed in its `init` event (`skills_visible`) and the skills it loaded (`skills_invoked`). A run whose visible skills aren't exactly its condition's skills is an infrastructure failure, not a result.
- **After the change:** A sees no skill. B sees only `claude-skills:senior-<role>`. C, D and E see only `seniorgate:seniorgate-core` and `seniorgate:seniorgate-<role>`. Plugin hooks still run, and auth via the Pro subscription still works.
- **Isolated config directory not used.** §2's fallback would need the subscription credentials copied into a second config directory. OAuth refresh tokens rotate, so two copies could invalidate each other. The changes above isolate the skills without touching credentials.
- **Consequence for A.** Condition A was re-run on dev under the clean environment (Haiku 5.5, 3 runs). The 7 rows run before the change are kept as `bench/results/A_dev_haiku_INVALID_env.jsonl`. The confirmatory A on the test split uses this harness, as do B–E.
- **Condition layout** (`tools/build_conditions.py`, one plugin per role per condition, loaded with `--plugin-dir conditions/<X>/<role>`):
  - **B:** the pinned upstream folder `engineering-team/skills/senior-<role>` @ `ea7b5ab8…`, byte-identical (every file's git blob sha checked against the pinned tree). A `.claude-plugin/plugin.json` manifest (`claude-skills`) is added around it.
  - **C:** `seniorgate-core` and `seniorgate-<role>`, with `checks/` and `hooks/hooks.json`.
  - **D:** two SKILL.md files with C's names and descriptions. Each body is only the §2 persona sentence ("senior backend / data / DevOps engineer").
  - **E:** C with `checks/`, `hooks/` and the marked gate sentences removed. The build asserts every other byte is identical to C.
- **Known limitation, recorded and not fixed (it applies equally to every condition):** `--restricted` doesn't confine the read-only file tools to the sandbox. In a probe, Haiku ran `Grep` on a parent temp folder. An agent could in principle read files outside its workspace, including this repository. Traces are kept, and the §7 audit should grep them for reads under the benchmark repository.

**Deviation 8a: read guard, pinned CLI and identical tool lists.** (2026-11-27, committed before any test-split run of any condition. It follows the user's review of Deviation 8, and was motivated only by probes and dev runs.)
- **Why.** Deviation 8 recorded that the agent's file tools aren't confined to its sandbox, and called the risk equal across conditions. That was too generous:
  - the hidden graders of the test tasks live in this repository;
  - the mined-task git cache (`C:\sbcache\git`) holds the merged PR commits;
  - parallel shards put other runs' sandboxes in the same temp folder;
  - under C, D and E the skill's base directory (shown to the model) was inside this repository, so those conditions were told where the repository is and A wasn't;
  - SeniorGate's core tells the agent to search widely.
- **Changes** (`bench/seniorbench/executors.py`, `runner.py`), applied to **every** condition:
  1. **Plugin staged in the sandbox.** For B–E, the condition's plugin is copied into the run's own sandbox (`<sandbox>/plugin`) and loaded from there. No path into this repository reaches the model.
  2. **Deny rules.** `--settings` adds `permissions.deny` for `Read`, `Edit`, `Write`, `Glob` and `Grep` on this repository and on `C:\sbcache\git` and `C:\sbcache\ws`. A probe confirmed that Read, Grep and Glob on `C:\SeniorGate\…` are refused under these flags.
  3. **Tool-call audit.** After every run, the agent's tool calls are scanned, and a run is an **infrastructure failure** (not recorded as a result, re-run per §8) if any call names:
     - this repository,
     - the mined-task cache other than the virtualenvs on `PATH`,
     - another run's sandbox,
     - the shared temp root.
     The audit covers `Bash` commands, which the deny rules can't reach.
  4. **Pinned CLI.** The runner refuses any Claude Code version other than **2.1.322**, and the auto-updater is off for the agent (`DISABLE_AUTOUPDATER=1`). Reason: the bundled-skill off-list and the isolation check are specific to this version.
  5. **Identical tool lists.** Every condition, A included, gets `Read,Edit,Write,Glob,Grep,Bash,Skill`.
     - A no longer passes `--disable-slash-commands`, because that flag removes the `Skill` tool.
     - A loads no plugin, bundled skills are off, and the per-run check asserts that A sees **zero** skills. A probe confirmed this: zero skills visible, and invoking a built-in skill is refused.
     - This supersedes §2's "A: `--disable-slash-commands`" and Deviation 8's "A keeps `--disable-slash-commands` and its §2 tool list".
  6. **Traces** are kept per results file (`results/traces/<results file>/`), so runs with the same key in different files no longer overwrite each other.
- **Consequence.** A and C (SeniorGate 0.3.1) are re-run on dev under this harness (Haiku 5.5, 3 runs) before Phase 3, so that the last dev pair and the confirmatory run share one harness. The Deviation 8 dev runs stay in the record unchanged. No skill content changes.

**Deviation 8a, addendum** (2026-11-27, same day, appended before any test-split run of any condition, at the user's request after reviewing 8a; part of 8a):
1. **Private temp folders.** In the first dev run under 8a, one A run wrote scratch files to a folder it created in the shared system temp directory, because its sandbox lived under it. To prevent this:
   - sandboxes now live under a dedicated root (`C:\sbx`, outside the system temp directory);
   - each run gets its own `TEMP`/`TMP`/`TMPDIR` inside its sandbox, which is where the SeniorGate gate also keeps its state;
   - the audit treats any tool call that names the system temp directory, or the sandbox root other than the run's own sandbox, as a breach.
   The 14 rows and 1 read-guard failure from that partial run are kept, superseded, in `bench/results/AC8a_dev_haiku_SUPERSEDED_shared_temp.jsonl`.
2. **Both A and C (SeniorGate 0.3.1) are re-run on dev** under this final harness (Haiku 5.5, 3 runs), so the dev comparison and the confirmatory run share one harness. If C's dev gain over A drops noticeably from the Deviation 8 figure (+10.3 pp), the user is told before Phase 3.
3. **Trace audit as a backstop to the deny rules, with a fixed retry rule.** A run is **invalid** if any of its tool calls reads, lists or writes:
   - the benchmark repository,
   - the mined-task cache (other than the virtualenvs),
   - another run's sandbox,
   - a shared temp or sandbox root.

   Rules for invalid runs:
   - an invalid run is never a result and is **re-run once**;
   - if the re-run is also invalid, that run is **excluded**, and the task mean uses its remaining runs;
   - both traces are kept (the re-run's trace has a `__retry` suffix);
   - the number of invalid attempts, re-runs and exclusions is **reported per condition** (`python -m seniorbench.report`, from each results file's `.failures.jsonl`).

   Other infrastructure failures keep the §8 rule (re-run, never recorded).
4. **Disclosure.**
   - The author of the SeniorGate skills (Claude Opus 5.5, in the Phase 2 session) had read PREREG, including the Deviation 7 list of test-criterion names per test task, before writing any skill content. No test task file, workspace, grader or trace was opened.
   - **Mitigation: the traceability rule** (BUILD_LOG, Phase 2). Every checklist item and gate rule must trace to a dev task, a standard cited in RESEARCH §2, or the user's Phase 2 brief. Two gate rules that couldn't be traced this way were removed before any run.
   - **Residual risk:** knowing the criterion names may still have shaped which general items were written or how they were worded. This can't be ruled out, and it is reported with the results.

**Deviation 8, Phase 3 addendum** (2026-11-27, appended and committed on `phase2/skills` before any test-split run of any condition; part of Deviation 8):
- **(a) Disclosure, restated for the confirmatory report.** The SeniorGate skill author saw the test criterion names in this file (the Deviation 7 tag list) before writing any skill content. **Mitigation: the traceability rule** (Deviation 8a addendum, item 4): every checklist item and gate rule traces to a dev task, a standard cited in RESEARCH §2, or the Phase 2 brief. This limitation is stated in RESULTS.md and in the README's limitations, next to the results.
- **(b) Post-run trace audit of the test runs.** After the Haiku and Sonnet test runs, and before any condition comparison is computed, every kept trace of a recorded test run is audited (`tools/trace_audit.py`). A run is **invalid** if its trace reads or lists anything in the benchmark repository outside the run's own workspace: `bench/` (tasks, hidden graders, results, traces), PREREG, BUILD_LOG, PLAN, RESEARCH, `tools/`, the gate unit tests, or `conditions/` other than the plugin copy staged inside its own sandbox. The audit checks both the tool-call inputs (absolute paths in any spelling, and relative paths that climb out of the sandbox) and the tool outputs (repository-only file names appearing in a listing or a file read).
  - An invalid run is removed from the results, logged in that results file's `.failures.jsonl` as `read_guard` (source: trace audit), and **re-run once** under the same rules as the in-run guard of Deviation 8a. If the re-run is also invalid, the run is excluded and the task mean uses its remaining runs.
  - The number of invalid runs, re-runs and exclusions is **reported per condition** in RESULTS.md, from the in-run guard and the trace audit separately.

**Deviation 8b: the agent's `/tmp` is the run's own sandbox.** (2026-11-28, committed before any test-split run of any condition, at the user's request after the Deviation 8a dev re-run.)
- **Why.** In the 8a dev runs, an A run on be-d01 wrote scratch files under `/tmp`, and the audit invalidated it. Git Bash mounts `/tmp` as `usertemp`, which always resolves to the Windows account's temp folder: a probe showed that setting `TMP`, `TEMP` and `TMPDIR` (as 8a does) doesn't change it. Retrying such runs until they come out clean could also favour runs that don't use `/tmp`.
- **Change** (`bench/seniorbench/executors.py`), applied to **every** condition:
  - each runner process takes a private Git Bash "slot" (`C:\sbx\_bash\slotN`). A slot is a copy of Git for Windows' `usr/` and `etc/`, made once, reused, and locked while a runner uses it;
  - the slot's `etc/fstab` maps `/tmp` to `slotN\tmp`, a directory junction that is re-pointed at the current run's `<sandbox>/box/tmp` before every run. Runs within one runner process are sequential, so a junction is never shared;
  - the agent's shell is the slot's bash (`CLAUDE_CODE_GIT_BASH_PATH`). The slot's `usr\bin` comes first on `PATH`, and the original Git `usr\bin` and `bin` are removed, so external tools (`cp`, `mkdir`, …) resolve `/tmp` the same way;
  - `TMP`, `TEMP` and `TMPDIR` stay pointed at the same sandbox folder (8a);
  - before every run, the executor asserts that `/tmp` resolves into that run's sandbox; otherwise it's an infrastructure failure. After every run, processes left running from the slot are stopped;
  - the 8a audit allows paths under the run's own slot. Everything else in 8a and its addendum is unchanged, including re-run once, exclusion, and per-condition counts.
- **Probe** (Haiku, the real executor environment and flags). An agent Bash command wrote to `/tmp` by redirection, `mkdir -p` and `cp`. All three files landed in the run's `box\tmp`, none in the system temp folder, `cp` and `bash` resolved to the slot's `/usr/bin`, and the audit was clean.
- **Scope of the check.** Per the user's instruction, A and C (SeniorGate 0.3.1) get a 1-run smoke on be-d01 and two other dev tasks. A full dev re-run happens only if the smoke shows a change in behaviour.
- **Remaining gap, recorded.** Programs that ship their own MSYS runtime (for example the `sh` that `git.exe` starts for hooks) still use Git's original `/tmp`. The 8a audit stays as the backstop.

**Deviation 9: C's repeated wall-clock timeouts on de-m04 are scored 0.** (2026-11-29, committed during the Haiku test run and **before any condition comparison is computed**, at the user's decision. No skill, harness, grader or task file changes.)
- **What happened.** In the Haiku test run, every condition-C attempt on the mined task `de-m04-sqlfluff-8540` hit the task's 2400 s wall-clock limit: run r0 twice and r1 once. A, B, D and E finished the same task in about 4–7 minutes.
  - E is C without the gates, so the likely cause is the SeniorGate stop gate on a large repository. It copies the whole workspace to rebuild the old code, runs the changed tests there and the tests again on the new code (up to 180 s each), and may block the stop twice.
  - Under §8, a timeout is an infrastructure failure: re-run, never recorded. Here a re-run repeats the timeout, so C could never get a de-m04 result, and the registered analysis (which refuses incomplete data) could not run.
- **Rule.**
  - C's de-m04 runs r0 and r1 are recorded as **failed results**: every criterion unmet, senior rate 0, functional rate 0, §5 score 0. They are written by `tools/deviation9.py` and marked `"deviation": "9"`, `"subtype": "timeout_scored_zero"`.
  - C's de-m04 run r2 gets **one** attempt. If it times out, it is recorded as 0 in the same way. If it finishes, it is graded normally. **No further retries.**
  - This rule covers only C on de-m04 in the Haiku test run. Any other key that times out repeatedly is still re-run under §8, and the run stops for a decision. Whether the rule applies to the Sonnet secondary is decided before that run, not assumed.
- **Why 0.** A run that never finished within its budget delivered nothing that a user could use. 0 is the worst case for C. A and B score a senior rate of 0.0 on this task in their recorded runs, so the effect on the pooled means is small.
- **Reporting.**
  - The main analysis uses the 0s.
  - A **sensitivity analysis with de-m04 excluded** from every comparison is reported alongside.
  - Cost and turns for the zero-scored rows are unknown (the CLI's result event is lost on a timeout). They are left out of the cost and turn means and reported as a count.
  - RESULTS.md names the gate's large-repository slowness as a **finding** (a cost of C, not noise).
- **No gate fix during Phase 3.** The fix goes into a later SeniorGate version with its own dev check.

**Deviation 10: the trace audit's sandbox boundary is the run's own sandbox folder.** (2026-11-29, committed after the Haiku test run's dry-run trace audit and **before any condition comparison is computed**, at the user's decision. No skill, harness, grader or task file changes.)
- **What happened.** `tools/trace_audit.py`, as first committed (fc820d3, before any test run), drew the boundary for check 1b ("a relative path with `..` segments that lands outside the run's sandbox") at `C:/sbx/sb_<id>/box`. The dry run on the 944 recorded Haiku rows flagged **17 runs**, all on check 1b alone. No run was flagged by check 1a (absolute paths into the repository) or check 2 (repository-only names in tool outputs).
  - **The boundary was chosen after seeing these 17 flags.** This entry is not blind to them.
  - The flags were spread across conditions: A 3, B 3, C 4, D 3, E 4.
  - **15 are be-t05-upload-path-traversal, all 3 runs in every condition.** The task is about path traversal, so the agents' tests and code contain attack strings such as `../../app/settings.py`, `..//..//app//settings.py` and `../../etc/passwd`. The audit read those strings as paths.
  - **The other 2 are scratch folders the agent created inside `box/`.** In C do-t04 r1 the agent built `box/venv` and called `../venv/Scripts/python`. In E do-t03 r1 it made `box/checks` and ran `ls ../checks`. The audit's `cd` tracking assumed a `cd …/box` persisted.
  - Every flagged string resolves inside the run's own `C:/sbx/sb_<id>`. The 17 runs and their triggering strings are listed in `bench/results/deviation10_audit_flags.json`.
- **Rule.** Check 1b's boundary is the run's own folder `C:/sbx/sb_<id>`. That is the same boundary the in-run guard uses (`executors.audit_tool_calls(stdout, sandbox.parent)`), and Deviation 8b's sense of "sandbox" (`<sandbox>/box/tmp`). Checks 1a and 2 and the `--apply` procedure are unchanged.
  - The registered rule is about reading or listing the **benchmark repository**. A climb that stays in the run's own folder cannot reach it.
- **Re-check before this commit.** With the new boundary, the audit flags 0 of 944 rows. 3 rows have no trace (the Deviation 9 zero rows).
  - A separate reach check (`tools/trace_reach_check.py`, report only) found **0 recorded runs** whose tool calls refer to any of:
    - the repository;
    - the shared sandbox root `C:/sbx` outside the run's own folder;
    - the mined-task cache `C:/sbcache`;
    - the system temp folder;
    - another run's sandbox (`sb_<id>` other than its own).
  - It also found no relative climb that leaves `C:/sbx/sb_<id>`. The check was itself tested on a synthetic trace containing each kind of breach.
- **Sensitivity.** `tools/analyze_test.py --exclude-keys bench/results/deviation10_audit_flags.json` drops the 17 rows. be-t05 then has no run in any condition and drops out (62 tasks). The C do-t04 and E do-t03 cells use their 2 remaining runs. This is reported next to the main result. The main analysis keeps all 944 rows.

**Deviation 11: a Sonnet B row whose grading was cut off by a machine standby is an infrastructure failure and is re-run once.** (2026-12-02, at the user's decision, committed **before the re-run** and before any figure using it is computed. **Decided after the registered C − B analysis had been computed and reported** with that row included. No skill, harness, grader or task file changes.)
- **What happened.** During the Sonnet B run on 2026-11-30, the machine went into Modern Standby (network disconnected) from 15:37:33 to 17:36:42 UTC and then slept until 20:02:20 UTC (Windows System log, Kernel-Power).
  - `do-m04-moto-7989|B|claude_code|sonnet|r1` finished its agent run at 15:36:56 UTC. Its grading (the moto test suite) was still running when the standby began. The grader's wall-clock timeout fired, so the runner recorded the row with `grader_error: "grader timeout"`, every criterion False and a score of 0.
  - It is the only grader error in all 1,700 Haiku and Sonnet test rows. The 7 other B rows that finished their agent runs in the minute before the standby have no grader error. No recorded row's agent run spans a standby window, and the 7 attempts that were in flight during it timed out and were re-run under §8.
- **Rule.** A grader timeout caused by the machine suspending during grading is an infrastructure failure under §8 ("timeout … never recorded as results"), not a result.
  - That row is removed from `B_test_sonnet_s4.jsonl` and logged, with the full original row, in `B_test_sonnet_s4.failures.jsonl` (`"kind": "infra"`, `"source": "deviation11"`). Its trace is kept as `…__r1__standby_original.jsonl`.
  - The key is re-run **once** with the unchanged harness. If the re-run also ends in a grader error or any other failure, the run stops for a decision; it is not retried again.
  - This covers only that one row. No other row is re-run or changed.
- **Reporting.** The main Sonnet analysis uses the re-run row. RESULTS.md also gives the figures as first computed: C − B +8.9 pp [+5.7, +12.4] with the 0 row, and +8.4 [+5.4, +11.8] with the row dropped. The re-run's trace is audited like every other recorded run.

## v0.4 addendum

**Deviation 12: SeniorGate v0.4 and a fresh held-out review set.** (2026-12-03, branch `v0.4`, committed **before any v0.4 skill change, before any mining of the fresh set and before any v0.4 run**. It follows the Phase 3 results, which are final and untouched.)

**Status of what came before.** The 0.3.1 results (Deviations 1–11, RESULTS.md up to "Secondary model: Sonnet 5.5") stay the primary pre-registered result. v0.4 is an update, reported in its own section. Every old task (dev 30, test 63) has been seen, so together they are the **tuning set** for v0.4. The old test split no longer supports any confirmatory claim about v0.4.

**1. The fresh held-out set.**
- **Size and shape:** about 40 real-PR review tasks, about 13 per role (backend, data engineer, DevOps), in the existing review-task format (`kind: pr_review`): the agent gets `change.diff` and the post-change file, writes `REVIEW.md` in the fixed one-line format, and is graded by the existing `gradelib.review_*` functions (`format_ok` blocker; senior criteria `found_issue` 4, `rated_serious` 1, `low_noise` 1). Controls are the usual four (reference, inert, lazy, adversarial). The grading code (`engine.py`, `gradelib.py`, `mined.py`, `minedgrade.py`) is unchanged and stays pinned by `bench/SPLITS.lock.json`.
- **Source rules (applied mechanically by `tools/mine_fresh.py`):**
  - repository licensed MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0 or ISC (GitHub's SPDX id);
  - **a repository the benchmark has never used**: not in any task of `bench/tasks`, `bench/tasks_retired`, `bench/tasks_fresh`, not in `tools/mine_prs.py`'s repository list, not in `tools/build_pr_tasks.py` (list recorded as `bench/mining/used_repos_before_v04.json`);
  - merged **on or after 2024-01-01** (after 2024 began; the date is recorded per task);
  - the PR has a review with state **CHANGES_REQUESTED** by a human who is not the PR author (bots filtered), with at least one inline comment on a line of added code, and new commits after that review;
  - the commented file's change is between 5 and 400 diff lines, and the post-change file is at most 1,500 lines;
  - at most 2 tasks per repository.
  Any language is allowed (the review task never executes code), but every repository must be a backend, data-engineering or DevOps project, assigned a role by the person curating the repository list before looking at any PR.
- **Which comment is the task:** the first inline comment of that change-requesting review that names a concrete defect in the added code (wrong result, crash, hang, leak, security, compatibility, data loss). Comments that are style, naming, docs, questions or requests for tests are skipped, and the PR is dropped if no comment qualifies. Each reject is logged with its reason in `bench/mining/fresh_candidates.jsonl`.
- **Pattern and reference:** the grader's finding pattern and the reference sentence are written from the human comment's own words and the diff, before any model sees the task, in `tools/fresh_entries.py`.
- **No model-based selection.** No candidate is run under any condition, screened or probed before the freeze. The only filters are the rules above and the four controls. A candidate whose controls fail is dropped before the freeze and never repaired afterwards.
- **Storage and freeze.** Tasks live in `bench/tasks_fresh/` (not `bench/tasks/`). `python -m seniorbench.freeze_fresh write` writes `bench/SPLITS.fresh.lock.json` once, after all tasks pass their controls. Its sha256 is appended to the Lock record below **before any tuning**. The runner refuses `--split fresh` unless that lock verifies and `--confirm-fresh-run` is given, and tuning runs never read `bench/tasks_fresh/`. The set is not opened, read or run while tuning.
- **Known limits:** public PRs may be in model training data, so the PR dates are reported. Fresh means "new to this benchmark", not "new to the models". There are only 3 senior criteria per task, so per-task rates are coarse.

**2. Conditions on the fresh set.** A (no skill), D (persona), C (SeniorGate 0.3.1, unchanged, gates on) and **F** (SeniorGate 0.4, defined below; "C-0.4" in the brief). Same harness, same tool list, same flags. Models: **Sonnet 5.5 primary, Haiku 5.5 secondary** (this replaces Deviation 5's primary for v0.4 only). 3 fresh runs per task per condition.

**3. Analysis and goals (registered before any fresh run; `tools/analyze_fresh.py` is committed before them).** Same paired analysis as Deviation 7: per-task mean of the senior rate, paired bootstrap over tasks (10,000 resamples, seed 20261124, 95% percentile CI), Wilcoxon signed-rank, Cohen's d_z. Comparisons: F−A, F−D, F−C, C−A, C−D. Goals, on Sonnet, pooled over the fresh set:
- **H-v1:** F − D > 0 (point estimate; CI reported).
- **H-v2:** F − C ≥ 0 on the senior rate (point estimate; CI reported).
- **H-v3:** F's median wall-clock per run is below C's. Wall-clock is summed over all result segments of a run from its trace.
Haiku is reported in full, by the same rules, and does not gate. All results are reported whatever they show, including per role, per repository and per criterion. Failing a goal is reported as failing.

**4. Product changes (v0.4).** All of these go into `seniorgate/` on `v0.4`; 0.3.1 stays at tag `seniorgate-v0.3.1` and as condition C.
- The review module becomes the core of the skill, with a sharper procedure for findings, severity and anchoring.
- The regression-test procedure is kept.
- Gates become **opt-in and fast**: off unless the user enables them; restore only the changed files from git instead of copying the workspace; cache test results by file hash; run only added or edited test functions; cap about 2 minutes and downgrade to a warning when over; never block the stop more than once.
- Condition F is v0.4 as shipped by default, so its gates are **off**. The speed of the opt-in gates is measured separately (below), not through F.

**5. Harness fixes (every condition; `executors.py` and `runner.py` only, the pinned grading files are untouched).** (a) The shared virtualenv is checked before and after each run, including a timed-out run. (b) The trace is saved even on timeout. (c) Each run gets a scratch folder inside its sandbox, named in the task prompt, and the shared sandbox root is made unwritable. (d) Editable installs into shared virtualenvs are blocked. (e) When a stop gate resumes a session, all result segments are recorded (turns and duration summed; cost is already cumulative). Conditions A and C (0.3.1) are re-run on the dev split under the new harness (Haiku 5.5, 3 runs) to confirm nothing shifted from the 8a2 figures (A 0.867, C 0.958 senior rate). Because the scratch-folder sentence is part of the prompt, it is added to **every** task of the tuning and fresh runs equally.

**6. Tuning (F only, tuning set only).** At most **5 iterations**, each logged in BUILD_LOG with what changed, why and the tuning-set result. Tuning model: Sonnet 5.5. Tuning measure: the senior rate on the old-split review tasks (6 dev + 12 test) together with a fixed regression-test check set (the 24 dev change tasks and fixtures); an iteration may not lower the regression-test pass rate by more than 3 pp. Stop when an iteration improves the review-task senior rate by less than 1.0 pp over the previous one, or after 5 iterations. Every change to the skill text traces to a tuning-set task, a standard in RESEARCH §2 or this brief.

**7. Limits.** STOP is written by 85% of the 5-hour window (hard maximum 95%) and at 85% weekly. Commits after each step. The public repository receives `v0.4` branch pushes until the results are written; `master` is updated only after RESULTS.md and the README carry the v0.4 section.

**8. Disclosures.** The v0.4 author (Claude Sonnet 5.5) has read all Phase 3 results and per-task gains before changing any skill text. The fresh set is not read. The fresh set measures the review module only; the regression-test behaviour that drove the 0.3.1 gain is kept unchanged and checked on the tuning set only (descriptively, since that set is tuning data).

**9. Freeze record (fresh set).** The fresh set holds **27** tasks (11 backend, 11 data engineer, 5 devops), fewer than the "about 40" planned: most human change-request comments are style or design requests, and only a few name a concrete defect. No task was added after this point. `bench/SPLITS.fresh.lock.json` sha256 = `98995a7b7720b530a979775c41b12db593f4c35a7267b90e1594f48af1cdf0cf` (all 27 tasks pass the reference, lazy, adversarial and inert controls). Recorded before any v0.4 skill tuning.

**10. Dated note, 2026-12-03 (before any tuning; supersedes the sizes and run counts above where they differ).**
- **Set size.** The fresh set is 27 tasks (11 backend, 11 data engineer, 5 devops), short of the planned about 40. Lock: `bench/SPLITS.fresh.lock.json`, sha256 `98995a7b7720b530a979775c41b12db593f4c35a7267b90e1594f48af1cdf0cf`, committed in `df7d9e9`.
- **Power.** The paired test is over the 27 tasks. For an effect the size of 0.3.1's Sonnet C minus D on the old splits (+2.1 pp, d_z 0.35), power at two-sided alpha 0.05 is about 0.42 (0.55 one-sided); it reaches about 0.71 only if d_z is 0.5. The F-vs-D comparison is therefore underpowered for an effect that size, and a failure to reach significance cannot be read as absence of an effect. More runs per task reduce within-task noise but not the task-sampling noise, so the figures above are an upper bound on the gain.
- **Reporting.** Results are reported overall (all 27 tasks pooled). Per-role numbers are descriptive and make no claims. A non-significant result is reported as "not shown", never as "no effect".
- **Runs per task.** The primary Sonnet run uses **5 runs per task** (was 3) for A, D, C and F, if the usage budget allows. Rule fixed now: if weekly usage is above 50% when the Sonnet run would start, it uses 3 runs instead, and the results say which was used. Haiku (secondary) stays at 3 runs.
- **Condition F defined.** F is SeniorGate 0.4.0, built from the working tree at the freeze of the tuning. It is not C-0.3.1 renamed. It differs from C in: (1) the review module is the core of the skill, with a sharper procedure for findings, severity and anchoring; (2) the gates are opt-in and off by default, so the run has no stop-hook resume; the regression-test procedure is kept unchanged in intent. F is needed because H-v2 and H-v3 ask whether those changes keep the senior rate and cut wall-clock relative to C. C is built from tag `seniorgate-v0.3.1` and must not change.

**11. Dated note, 2026-12-04 (fresh runs under way; no fresh result has been analysed or viewed).** At the user's instruction the weekly-usage threshold changes from 50% to 90% (item 10, runs per task, and the weekly STOP line in item 7): the Sonnet run keeps **5 runs per task** (weekly usage was 37% when it started and 42% at this note), and the weekly STOP is written at 90%, not 85%. The per-window STOP stays at the user's 95% hard line; the driver (`tools/fresh_driver.py`) caps each window at an estimated 7.5 USD of list cost (about 64%), restarts itself after the reset, and runs the passes F, C, D, A for run 1, then run 2, up to run 5. Rows already recorded stay. Runs killed in flight when a usage line was crossed were not recorded and are re-run.

