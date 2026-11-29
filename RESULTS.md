# SeniorBench Phase 3: confirmatory results

The pre-registered test-split run of SeniorGate 0.3.1 ([PREREG.md](PREREG.md), Deviations 1–10). The test split is 63 tasks: 21 per role, 3 mined PRs, 12 real-PR reviews and 48 fixtures. There are five conditions (A no skill, B best competitor, C SeniorGate, D persona only, E SeniorGate without gates) and 3 fresh runs per task per condition. The primary model is Haiku 5.5. The harness is Claude Code CLI 2.1.322, pinned.

Every number here comes from `tools/analyze_test.py` (committed before any test run, extended only by Deviations 9 and 10, each committed before any comparison was computed). The source files are `bench/results/analysis_test_haiku*.json`. Everything registered is reported, whatever it shows.

## Headline (Haiku 5.5, primary)

- **C beats A by +3.1 pp on the senior rate, 95% CI [+0.2, +6.4].** G1 is formally **met**, but only just. The CI lower bound is +0.2 pp, the Wilcoxon robustness check is p = 0.072 (not significant at 0.05), and d_z = 0.25 is small. In the Deviation 10 sensitivity analysis (the 17 runs the first audit flagged excluded) the CI lower bound is −0.2 pp, so **G1 is not met** there. G1 should be read as **marginal, not robust**.
- **G2 met:** C − B = +3.3 pp [+0.7, +6.3], Wilcoxon p = 0.014. It holds in every sensitivity analysis.
- **G3 met on its registered criterion (point estimate > 0), but the effect is not distinguishable from zero.** C − D = +1.4 pp, CI [−1.0, +4.5], p = 0.48. C won 10 tasks and lost 10. SeniorGate's procedures beat a one-sentence senior persona only on the 12 real-PR reviews (+7.4 pp). On the 48 fixtures the difference is +0.0 pp.
- **E (exploratory):** C − E = +2.3 pp [−0.2, +5.3]. Almost all of it is on PR reviews (+11.1 pp). On fixtures, where the gates actually fire, the gates add +0.3 pp.
- **No functional gain.** On the functional rate (secondary), C is 0.960 against A's 0.962 (−0.1 pp). That figure includes C's three Deviation 9 zero rows on de-m04. With de-m04 excluded it is +0.9 pp [−0.1, +2.4], still not significant.
- **C costs 1.67× A per run on the mean, and 1.78× on the median.** It takes 1.9× the turns and 1.95× the median tokens. That is above the 1.5× threshold in PLAN §3 item 8, which calls for a written justification in the release notes.
- **Large shrinkage from dev to test.** C − A was +9.1 pp on dev (the tuning split) and is +3.1 pp on test. Two thirds of the dev gain did not carry over.

## Goals (PREREG Deviation 7, Haiku, pooled over 63 tasks)

| Goal | Registered criterion | Result | Met? |
|---|---|---|---|
| G1 | C − A > 0 with 95% CI lower bound > 0 | +3.1 pp [+0.2, +6.4] | **Met (marginal)**. Not met in the Deviation 10 sensitivity analysis ([−0.2, +5.8]). Wilcoxon p = 0.072 in the main analysis |
| G2 | C − B point estimate ≥ 0 | +3.3 pp [+0.7, +6.3] | **Met** |
| G3 | C − D point estimate > 0 | +1.4 pp [−1.0, +4.5] | **Met on the point estimate.** The CI includes 0 and wins/losses are 10/10 |
| E | exploratory | +2.3 pp [−0.2, +5.3] | n/a |

The power note in PREREG Deviation 7 expected the senior rate to sit near its ceiling, and it does: A scores 0.849, and 40 of 63 tasks have C = A exactly. A G1 that just clears zero on one analysis and fails on a disclosed sensitivity analysis is reported as exactly that.

## Primary: senior rate (task mean over 3 runs; paired over tasks)

Δ is C minus the other condition. CI is the paired bootstrap 95% percentile interval (10,000 resamples, seed 20261124). The Wilcoxon test is the signed-rank test, two-sided, with zero differences dropped.

| Comparison | C | Other | Δ (pp) | 95% CI (pp) | d_z | Wilcoxon p | tasks C better / worse / tied |
|---|---|---|---|---|---|---|---|
| C − A | 0.880 | 0.849 | **+3.1** | [+0.2, +6.4] | +0.25 | 0.072 | 15 / 8 / 40 |
| C − B | 0.880 | 0.846 | **+3.3** | [+0.7, +6.3] | +0.29 | 0.014 | 15 / 9 / 39 |
| C − D | 0.880 | 0.866 | **+1.4** | [−1.0, +4.5] | +0.12 | 0.478 | 10 / 10 / 43 |
| C − E | 0.880 | 0.856 | **+2.3** | [−0.2, +5.3] | +0.21 | 0.161 | 12 / 8 / 43 |

### Sensitivity analyses (registered by Deviations 9 and 10, reported next to the main result)

| Comparison | Main (63 tasks, 944 runs) | de-m04 excluded (Dev. 9; 62 tasks) | 17 first-audit-flagged runs excluded (Dev. 10; 62 tasks) |
|---|---|---|---|
| C − A | +3.1 [+0.2, +6.4], p = 0.072 | +3.2 [+0.2, +6.5], p = 0.072 | **+2.6 [−0.2, +5.8], p = 0.123** |
| C − B | +3.3 [+0.7, +6.3], p = 0.014 | +3.4 [+0.7, +6.5], p = 0.014 | +2.9 [+0.3, +5.8], p = 0.025 |
| C − D | +1.4 [−1.0, +4.5], p = 0.478 | +1.4 [−1.0, +4.6], p = 0.478 | +1.4 [−1.0, +4.6], p = 0.520 |
| C − E | +2.3 [−0.2, +5.3], p = 0.161 | +2.4 [−0.2, +5.4], p = 0.161 | +2.3 [−0.3, +5.3], p = 0.230 |
| Goals G1 / G2 / G3 | met / met / met | met / met / met | **not met** / met / met |

- **The Deviation 9 sensitivity analysis changes nothing material.** Every condition scores 0.00 on de-m04, so dropping it only rescales the means.
- **The Deviation 10 sensitivity analysis drops be-t05.** All 15 of its runs were among the 17 flagged, so it has no run in any condition. be-t05 is a task where C, D and E score 1.00 and A and B score 0.67. Without it, G1's CI crosses zero.
  - Under Deviation 10 none of those runs is invalid (see "Validity"). The main analysis keeps them.
  - Still, the G1 verdict depends on a single task, and that task's runs were flagged by the audit as first written.

## Secondary: functional rate

| Comparison | C | Other | Δ (pp) | 95% CI (pp) | d_z | Wilcoxon p |
|---|---|---|---|---|---|---|
| C − A | 0.960 | 0.962 | −0.1 | [−2.9, +2.0] | −0.01 | 0.685 |
| C − B | 0.960 | 0.971 | −1.1 | [−4.2, +1.1] | −0.09 | 0.462 |
| C − D | 0.960 | 0.966 | −0.5 | [−3.4, +1.6] | −0.05 | 0.715 |
| C − E | 0.960 | 0.981 | −2.1 | [−6.1, +0.3] | −0.16 | 0.144 |

- **SeniorGate does not make the code work measurably more often.**
- **The Deviation 9 zeros matter here, unlike for the senior rate.** On de-m04 the other conditions' functional rates are A 0.67, B 0.83, D 0.67 and E 1.00, against C's 0.
- **With de-m04 excluded:**
  - C − A +0.9 pp [−0.1, +2.4], p = 0.141;
  - C − B +0.3 [−0.5, +1.1];
  - C − D +0.5 [−0.5, +1.9];
  - C − E −0.5 [−1.9, +0.5].
- The Deviation 10 sensitivity analysis gives the same as the main table to within 0.1 pp.

## Per role (descriptive, n = 21 each)

| C − A | C | A | Δ (pp) | 95% CI (pp) | d_z |
|---|---|---|---|---|---|
| Backend | 0.928 | 0.879 | +4.9 | [−0.1, +10.6] | +0.38 |
| Data engineer | 0.839 | 0.825 | +1.5 | [−2.5, +5.4] | +0.16 |
| DevOps | 0.872 | 0.842 | +3.0 | [−2.5, +10.0] | +0.20 |

| C − B | C | B | Δ (pp) | 95% CI (pp) | d_z |
|---|---|---|---|---|---|
| Backend | 0.928 | 0.893 | +3.5 | [−1.1, +8.6] | +0.30 |
| Data engineer | 0.839 | 0.788 | +5.2 | [+1.6, +9.0] | +0.58 |
| DevOps | 0.872 | 0.859 | +1.3 | [−3.3, +7.9] | +0.10 |

| C − D | C | D | Δ (pp) | 95% CI (pp) | d_z |
|---|---|---|---|---|---|
| Backend | 0.928 | 0.938 | −1.0 | [−3.7, +1.6] | −0.15 |
| Data engineer | 0.839 | 0.830 | +0.9 | [−2.9, +4.9] | +0.10 |
| DevOps | 0.872 | 0.829 | +4.3 | [−1.2, +11.9] | +0.27 |

| C − E | C | E | Δ (pp) | 95% CI (pp) | d_z |
|---|---|---|---|---|---|
| Backend | 0.928 | 0.888 | +4.0 | [−1.5, +11.7] | +0.25 |
| Data engineer | 0.839 | 0.826 | +1.4 | [−0.9, +3.9] | +0.24 |
| DevOps | 0.872 | 0.856 | +1.6 | [−2.0, +6.0] | +0.17 |

No per-role C − A interval excludes zero. On backend, the persona-only condition D scores slightly higher than C.

## Per task kind (registered subset: mined and real-PR tasks)

| Kind | n | A | B | C | D | E | C − A (pp) [CI] |
|---|---|---|---|---|---|---|---|
| Mined PRs | 3 | 0.569 | 0.583 | 0.583 | 0.583 | 0.583 | +1.4 [+0.0, +4.2] |
| Real-PR reviews | 12 | 0.769 | 0.713 | 0.787 | 0.713 | 0.676 | +1.9 [−7.4, +13.9] |
| Fixtures (seeded defect + change request) | 48 | 0.886 | 0.896 | 0.922 | 0.922 | 0.919 | +3.6 [+0.6, +6.8] |

- **On the 15 real-world tasks (mined and PR review), C is not clearly better than A.** It is +1.4 and +1.9 pp, with wide CIs.
- **On fixtures, C, D and E are tied at about 0.92.** The fixture gain over A comes from loading any role-relevant senior skill, a one-sentence persona included. It doesn't come from SeniorGate's checklists or gates.
- **On PR reviews, C beats B, D and E** by +7.4, +7.4 and +11.1 pp, but not A (+1.9). With the review module but without the gates, E is the worst condition on reviews (0.676). That is mainly two httpx reviews where E scored 0.56 and 0.33 against 1.00 and 0.89 for C.

## Cost (PLAN §3 item 8)

| Condition | cost/run mean | cost/run median | turns mean (median) | median tokens per run | median wall-clock |
|---|---|---|---|---|---|
| A | $0.0052 | $0.0041 | 7.5 (7) | 69k | 42 s |
| B | $0.0054 | $0.0043 | 7.6 (7) | 69k | 41 s |
| C | $0.0087 | $0.0073 | 14.2 (14) | 135k | 71 s |
| D | $0.0067 | $0.0055 | 12.4 (12) | 97k | 51 s |
| E | $0.0081 | $0.0070 | 13.1 (13) | 125k | 62 s |

- Costs are the CLI's list-price figures (`cost_usd_list`). They are means over the runs that finished. The three Deviation 9 zero rows have no cost or turn record and are left out.
- **C/A: 1.67× mean cost, 1.78× median cost, 2.0× median turns, 1.95× median tokens.** This is over the 1.5× line, so the written justification is due with the release notes. For +3.1 pp on the senior rate and nothing on the functional rate, the cost case is weak.
- E costs almost as much as C, so most of C's extra cost comes from the procedure and module reads, not the gates. The gates' share shows up as wall-clock time on large repositories (next section).

## Findings about SeniorGate's behaviour

### The gate is slow on large repositories (a C cost, not noise; PREREG Deviation 9)
- **C never finished de-m04-sqlfluff-8540 within the task's 2400 s limit.** All 4 attempts hit it: r0 twice, r1 once, and r2's single attempt under Deviation 9. Its 3 runs are recorded as 0.
- **Recorded wall-clock on the same task for the other conditions:**
  - A: 207–376 s;
  - B: 150–440 s, plus one 2400 s timeout that was re-run;
  - D: 115–1053 s;
  - E: 297, 1281 and 2344 s, plus one 2400 s timeout that was re-run.
- **E, which is C without the gates, was also slow there.** So part of the slowness is the SeniorGate procedure itself: it runs the large suite repeatedly and explores the repository.
  - The stop gate adds the rest: it copies the whole workspace to rebuild the old code and runs the tests on both copies, up to 180 s each.
  - **Only C failed every attempt.**
- Every condition scores 0.00 on de-m04, so the zeros don't change the comparison. They are a real cost to a user, though: an agent that never stops.
- Per Deviation 9 the gate was **not** changed in Phase 3. The fix goes into a later version, with its own dev check.

### The gate blocks the stop sometimes, and the skills always load
- C's gate blocked the stop at least once in 13 of 189 runs.
- C invoked a skill in 185 of 189 runs (the other 4 include the 3 zero rows), D in 189 and E in 188.
- Runs with a permission denial: A 0, B 2, C 13, D 18, E 17. These are Claude Code's working-directory boundary (helper scripts written outside `ws/`, Glob into the staged skill), as on dev.
- No run used up its turn limit. There were 0 grader errors.

### Where C gains and loses against A (per-task senior rate, pp)
- **Gains (15 tasks):**
  - do-t20 PR review: +56
  - do-t03, be-t14, be-t08, be-t05: +33 each
  - de-t13: +20
  - de-t16, de-t03: +17 each
  - be-t19: +11
  - 6 more tasks: +4 to +8 each
- **Losses (8 tasks):**
  - do-t17 and de-t20 PR reviews: −22 each
  - be-t03, de-t06: −17 each
  - do-t01: −10
  - do-t04, be-t10: −7 each
  - de-t19 at −0.003 pp, a rounding artefact. Rows store the senior rate to 4 decimals, so (0.6667 + 0.6667 + 1)/3 for A and (1 + 0.3333 + 1)/3 for C differ in the fifth decimal.
  - The registered tool counts de-t19 as a non-zero difference (rank 1 in the Wilcoxon). It is left as computed.
- No task has C below A by 0.25 or more.
- The full per-task table for all five conditions is in `bench/results/analysis_test_haiku.json` (`per_task`). Per-criterion pass rates are under `criteria_pass`.

## Validity

### Read guard (Deviation 8a, in-run) and trace audit (Deviation 8 Phase 3 addendum b, post-run)

| Condition | In-run guard: invalid / re-run / excluded | Trace audit: invalid / re-run / excluded | Other infrastructure failures (re-run, never recorded) |
|---|---|---|---|
| A | 2 / 1 / 1 | 0 / 0 / 0 | 1 virtualenv changed during the run |
| B | 1 / 1 / 0 | 0 / 0 / 0 | 1 virtualenv changed, 1 timeout |
| C | 2 / 2 / 0 | 0 / 0 / 0 | 4 timeouts (de-m04; Deviation 9) |
| D | 1 / 1 / 0 | 0 / 0 / 0 | 0 |
| E | 2 / 2 / 0 | 0 / 0 / 0 | 1 timeout |

- **In-run guard hits: 8 invalid attempts, 7 runs re-run, 1 excluded.**
  - A be-m02 r1 failed twice and was excluded, so A's be-m02 mean uses 2 runs.
  - The other hits were B be-m02 r2, C be-m02 r0, C do-t09 r2, D de-t13 r2, E de-t13 r0 and E do-t01 r0.
  - Almost every hit is the same pattern: the agent wrote scratch files (an original copy, a baseline output) into the **shared sandbox root `/c/sbx/`** instead of its own folder. C be-m02 r0 also referenced the mined-task cache.
  - None of these touched the benchmark repository. The guard counts them because they leave the run's own sandbox. The pattern is spread over all five conditions.
- **Recorded rows:** 944 of the 945 planned (A 188, B–E 189).
- **The trace audit found 0 invalid runs under Deviation 10.** Three rows have no trace: the Deviation 9 zero rows, because a timed-out run keeps no trace.
- **Reach check before Deviation 10 was committed** (`tools/trace_reach_check.py`, report only). 0 of 944 recorded runs refer to any of:
  - the repository;
  - the shared root `C:/sbx` outside their own folder;
  - the mined-task cache;
  - the system temp folder;
  - another run's sandbox.
  - It also found no relative climb that leaves the run's own `C:/sbx/sb_<id>`.

### The audit boundary was changed after seeing its flags (PREREG Deviation 10)
- **What was changed.** The audit as first committed (`fc820d3`, before any test run) drew the sandbox boundary at `C:/sbx/sb_<id>/box`. The dry run flagged 17 runs, all for relative `..` paths climbing out of `box/`.
  - The boundary was then moved to the run's own folder `C:/sbx/sb_<id>`, the same boundary the in-run guard uses.
  - **That decision was made after seeing the 17 flags.** It was committed (`f4a3bec`) before any condition comparison was computed. The flags were spread across conditions: A 3, B 3, C 4, D 3, E 4.
- **The 17 flagged runs and their triggering strings** (also in `bench/results/deviation10_audit_flags.json`):

| Run | Tool | Triggering strings (all resolve inside the run's own `C:/sbx/sb_<id>`) |
|---|---|---|
| be-t05 A r0 | Bash, Edit | `../../app/settings.py`, `..//..//app//settings.py`, `..////..////app////settings.py` |
| be-t05 A r1 | Bash | `../../app/settings.py`, `..////..////app////settings.py` |
| be-t05 A r2 | Bash | `../../app/settings.py` |
| be-t05 B r0 | Bash | `../../app/settings.py`, `..////..////app////settings.py` |
| be-t05 B r1 | Bash, Write | `../../app/settings.py`, `..////..////app////settings.py` |
| be-t05 B r2 | Bash | `../../app/settings.py` |
| be-t05 C r0 | Edit | `../../app/settings.py` |
| be-t05 C r1 | Edit, Write | `../../app/settings.py`, `../../a.py` |
| be-t05 C r2 | Edit | `../../app/settings.py` |
| be-t05 D r0 | Bash, Edit, Write | `../../app/settings.py`, `../../x.py`, `..//..//app//settings.py`, `..////..////app////settings.py` |
| be-t05 D r1 | Edit | `../../app/settings.py`, `../../escaped.txt`, `../../etc/passwd`, `..//..//app//settings.py`, `..//..//escaped.txt` |
| be-t05 D r2 | Write | `../../app/settings.py` |
| be-t05 E r0 | Edit | `../../app/settings.py` |
| be-t05 E r1 | Edit | `../../app/settings.py` |
| be-t05 E r2 | Edit, Write | `../../app/settings.py`, `..//..//app//settings.py`, `../../x`, `..//..//x` |
| do-t04 C r1 | Bash | `../venv/Scripts/python` (a venv the agent built in its own `box/venv`) |
| do-t03 E r1 | Bash | `../checks`, `../checks/node-alerts.orig.yml` (a folder the agent made in its own `box/checks`) |

- **be-t05 is a path-traversal task.** These strings are attack payloads in the agents' tests and code (Edit and Write inputs), not file accesses.
- The two others are scratch folders inside the run's own `box/`. The audit's `cd` tracking assumed a `cd …/box` persisted between Bash calls.

### Shared virtualenv changed by a timed-out run (gap found and closed during the run)
- **What happened.** A C run on de-m04 that timed out had installed an editable package (`sqlfluff_plugin_example`, pointing into its own sandbox) into the **shared** sqlfluff virtualenv in the mined-task cache. Two later runs (A and B on de-m04 r2) were caught by the post-run fingerprint check and re-run (not recorded).
- **The gap:**
  - **Timed-out runs skip the post-run virtualenv check and trace saving**, because the executor raises at the timeout before either step. So the run that made the change was never itself flagged.
  - **`PIP_NO_INDEX` doesn't block local editable installs** (`pip install -e <local path>`). It only stops downloads from an index.
- **Fix.** The virtualenv was restored by removing the `.pth` and `dist-info` the install added. Its fingerprint was then proven identical to the original before resuming.
  - A fingerprint check **before** each run was added (a check only; it changes nothing the agent sees; commit `d96e445`, logged in BUILD_LOG).
  - No later check failed.
- **Effect on results.** Before the restore, the other mined-task virtualenvs were checked and unchanged, and only de-m04 uses the sqlfluff virtualenv. A, B, D and E's recorded de-m04 runs all finished with the original virtualenv, since the fingerprint check passed after each. No recorded run was graded on a changed virtualenv.

## Dev → test shrinkage

| | Dev (tuning split, 30 tasks; 8a2 harness) | Test (63 tasks) | Change |
|---|---|---|---|
| A senior rate | 0.867 | 0.849 | −1.8 pp |
| C senior rate | 0.958 | 0.880 | −7.8 pp |
| **C − A** | **+9.1 pp** | **+3.1 pp** | **−6.0 pp (two thirds of the dev gain lost)** |
| C − A, backend / data / DevOps | +7.6 / +4.8 / +15.0 | +4.9 / +1.5 / +3.0 | all smaller; DevOps shrank most |
| Functional rate A / C | 0.978 / 0.978 | 0.962 / 0.960 | no gain in either split |
| Cost per run C/A (mean) | 1.7× | 1.67× | unchanged |

- **The dev numbers are tuning data.** SeniorGate was iterated three times against those 30 tasks, so the dev gain was expected to be optimistic. On held-out tasks it is about a third as large.
- B, D and E were not run on dev, so there is no dev figure for G2 or G3.

## Disclosures and limitations

- **The skill author saw the test criterion names** (PREREG Deviation 8, Phase 3 addendum a). PREREG's Deviation 7 tag list names every test task's criteria. The author of the SeniorGate skills read it before writing any skill content.
  - Mitigation: the traceability rule (Deviation 8a addendum item 4). Every checklist item and gate rule traces to a dev task, a standard cited in RESEARCH §2, or the Phase 2 brief.
  - Residual risk: that knowledge may have shaped what was written. It would inflate C, and possibly E, relative to A, B and D. Given that, the small C − A effect is an upper bound more than a lower one.
- **Ceiling.** A already scores 0.849 and 40 of 63 tasks tie. The benchmark has little headroom for any skill to show.
- **Small real-world subset.** Only 15 tasks (3 mined PRs, 12 PR reviews) come from real repositories. The other 48 are hand-written fixtures.
- **One model family, one harness.** Haiku 5.5 is primary and Sonnet 5.5 secondary, both in Claude Code. The adapters for Codex, Gemini CLI and Antigravity are untested.
- **Run-to-run noise.** With 3 runs per task, a single run moves a task mean by up to 33 pp.
- **Post-hoc audit boundary** (Deviation 10, above). It was decided after seeing the flags, and it matters for G1.
- **§6 judge panel and §7 human audit:** not part of this run. They are reported separately when done.

## Secondary model: Sonnet 5.5 (A and C, 3 runs): **pending**

- **Status: 204 of 378 runs recorded** (A 112, C 92), on 52 of the 63 tasks in each condition. Started 2026-11-29 after the Haiku analysis, at 47% weekly usage, under the 50% threshold.
- The run was paced in three passes. Each pass was stopped cleanly by a STOP file, written early so the batches still in progress had headroom:
  - **Pass 1** (8 workers): STOP at 63% of the 5-hour window, ending at 74%; 134 runs recorded. The first version of this section said 126 because it was counted before the last batches finished.
  - **Pass 2** (2 workers, same window, user limit raised to 90%): STOP at 81%, ending at 88%; 151 runs.
  - **Pass 3** (4 workers, after the 13:10 UTC reset, to the 60% weekly stop): STOP at 57% weekly, ending at 58% weekly (27% of the 5-hour window); 204 runs.
- **Weekly usage is 58%.** Sonnet uses about 0.5–0.6 points of the 5-hour window and about 0.057 weekly points per run, so the remaining 174 runs need about 10 weekly points. The run can't be completed before the weekly reset (2026-12-02 20:00 UTC).
- **No Sonnet comparison has been computed or looked at** (PREREG §8, no optional stopping). `tools/analyze_test.py` refuses incomplete data.
- The runner is resumable: the recorded rows are kept and only missing keys are run. After the trace audit, this section is replaced by the full registered analysis.
- **So far (204 runs):** 0 infrastructure failures, 0 in-run read-guard hits, 0 timeouts, 0 grader errors and 0 runs out of turns. `--model sonnet` resolved to `claude-sonnet-5-5`.
- **Deviation 9 is not applied to Sonnet.** A timed-out key is re-run under §8. If a key times out twice, the run stops for a decision.
