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
