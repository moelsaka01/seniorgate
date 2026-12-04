# SeniorBench Phase 3: confirmatory results

The pre-registered test-split run of SeniorGate 0.3.1 ([PREREG.md](PREREG.md), Deviations 1–11). The test split is 63 tasks: 21 per role, 3 mined PRs, 12 real-PR reviews and 48 fixtures. There are five conditions (A no skill, B best competitor, C SeniorGate, D persona only, E SeniorGate without gates) and 3 fresh runs per task per condition. The primary model is Haiku 5.5. Sonnet 5.5 is the secondary model, run for all five conditions (see its section at the end). The harness is Claude Code CLI 2.1.322, pinned.

Every number here comes from `tools/analyze_test.py` (committed before any test run, extended only by Deviations 9 and 10, each committed before any comparison was computed). The source files are `bench/results/analysis_test_haiku*.json` and `bench/results/analysis_test_sonnet*.json`. Everything registered is reported, whatever it shows.

Split lock: `bench/SPLITS.lock.json` (sha256 `925e4affe1641f5f49e1bb75354b5934d96b9c50c2348e993c35e2a3e3aef662`). OpenTimestamps proof: bench/SPLITS.lock.json.ots (made 2026-12-03; it proves the split existed by that date, not when it was frozen).

## Headline (Haiku 5.5, primary)

- **C beats A by +3.1 pp on the senior rate, 95% CI [+0.2, +6.4].** **G1 is marginal, not robust to the Deviation 10 check.** The registered bootstrap CI lower bound is just above zero (+0.2 pp), but the Wilcoxon robustness check is p = 0.072 (not significant at 0.05) and d_z = 0.25 is small. In the Deviation 10 sensitivity analysis (the 17 runs the first audit flagged excluded) the CI lower bound is −0.2 pp, so the criterion fails there.
- **G2 met:** C − B = +3.3 pp [+0.7, +6.3], Wilcoxon p = 0.014. It holds in every sensitivity analysis.
- **G3 is not significant (p = 0.48).** The point estimate is above zero, which is all the registered criterion asked for, but the effect is not distinguishable from zero. C − D = +1.4 pp, CI [−1.0, +4.5]. C won 10 tasks and lost 10. SeniorGate's procedures beat a one-sentence senior persona only on the 12 real-PR reviews (+7.4 pp). On the 48 fixtures the difference is +0.0 pp.
- **E (exploratory):** C − E = +2.3 pp [−0.2, +5.3]. Almost all of it is on PR reviews (+11.1 pp). On fixtures, where the gates actually fire, the gates add +0.3 pp.
- **No functional gain.** On the functional rate (secondary), C is 0.960 against A's 0.962 (−0.1 pp). That figure includes C's three Deviation 9 zero rows on de-m04. With de-m04 excluded it is +0.9 pp [−0.1, +2.4], still not significant.
- **C costs 1.67× A per run on the mean, and 1.78× on the median.** It takes 1.9× the turns and 1.95× the median tokens. That is above the 1.5× threshold in PLAN §3 item 8, which calls for a written justification in the release notes.
- **Sonnet 5.5 (secondary; all five conditions): C − A = +7.9 pp [+4.8, +11.2]; C − B = +8.4 pp [+5.4, +11.8]; C − D = +2.1 pp [+0.7, +3.7], p = 0.008; C − E = +0.3 pp [−0.3, +1.1], p = 0.60.**
  - C − A comes mostly from writing the regression test that Sonnet without a skill skips half the time.
  - The best competitor skill B is almost never invoked and scores like A.
  - The one-sentence persona D also writes the regression test, and gets about three quarters of C's gain. C's remaining edge is mostly on PR reviews.
  - Without the gates (E), SeniorGate scores the same as with them, reviews included. The gates show only in a small functional edge (+1.3 pp, p = 0.066).
  - None of this gates anything (see the section at the end).
- **Large shrinkage from dev to test.** C − A was +9.1 pp on dev (the tuning split) and is +3.1 pp on test. Two thirds of the dev gain did not carry over.

## Goals (PREREG Deviation 7, Haiku, pooled over 63 tasks)

| Goal | Registered criterion | Result | Verdict |
|---|---|---|---|
| G1 | C − A > 0 with 95% CI lower bound > 0 | +3.1 pp [+0.2, +6.4] | **Marginal, not robust to the Deviation 10 check.** CI lower bound clears zero only on the main analysis; in the Deviation 10 sensitivity analysis the CI is [−0.2, +5.8]. Wilcoxon p = 0.072 in the main analysis |
| G2 | C − B point estimate ≥ 0 | +3.3 pp [+0.7, +6.3] | **Met**, and significant (CI above 0, p = 0.014) |
| G3 | C − D point estimate > 0 | +1.4 pp [−1.0, +4.5] | **Not significant (p = 0.48).** The point estimate is above 0, but the CI includes 0 and tasks won/lost are 10/10 |
| E | exploratory | +2.3 pp [−0.2, +5.3] | n/a |

The power note in PREREG Deviation 7 expected the senior rate to sit near its ceiling, and it does: A scores 0.849, and 40 of 63 tasks have C = A exactly. A G1 that only just clears zero on one analysis and fails on a disclosed sensitivity analysis is reported as marginal.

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
| G1 / G2 / G3 | marginal / met / not significant | marginal / met / not significant | **fails** / met / not significant |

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
- **One model family, one harness.** Haiku 5.5 is primary and Sonnet 5.5 secondary (all five conditions), both in Claude Code. The adapters for Codex, Gemini CLI and Antigravity are untested.
- **Run-to-run noise.** With 3 runs per task, a single run moves a task mean by up to 33 pp.
- **Post-hoc audit boundary** (Deviation 10, above). It was decided after seeing the flags, and it matters for G1.
- **§6 judge panel and §7 human audit:** not part of this run. They are reported separately when done.

## Secondary model: Sonnet 5.5 (all five conditions; 3 runs each, 63 tasks)

PREREG Deviation 5 item 1: a pre-registered **secondary** analysis, reported in full whatever it shows. H1–H3, the goals and the ship rule apply to Haiku only, so the Sonnet result does not gate anything. Source: `bench/results/analysis_test_sonnet*.json`, produced by the same `tools/analyze_test.py` with `--model sonnet --conditions A,B,C,D,E`. Adding B, D and E left every earlier figure unchanged. One B row was re-run under PREREG Deviation 11 (see C − B).

**Scope: all five conditions.** PREREG Deviation 5 item 6 and §8 plan Sonnet runs for all five conditions (A–E), and all five are in (945 runs).
- The Phase 3 brief ran A and C first (2026-11-29 to 2026-11-30). D and B followed on 2026-11-30, at the user's request, and E on 2026-12-02 to 2026-12-03, after the weekly usage reset.
- C − B, C − D and C − E were each computed only once all 189 rows of that condition were in.

### C − A
- **C beats A by +7.9 pp on the senior rate, 95% CI [+4.8, +11.2], Wilcoxon p = 1.3 × 10⁻⁵, d_z = 0.60.** That is about 2.5× the Haiku effect, and clearly distinguishable from zero.
- **It holds in the Deviation 10 sensitivity analysis:** +7.5 pp [+4.5, +10.8], p = 2.2 × 10⁻⁵ (be-t05 dropped; see Validity below).
- **It comes mostly from one behaviour: writing a regression test.** Without the skill, Sonnet wrote the regression test in 50% of the runs that called for one. With SeniorGate it wrote one in 97%. Haiku's A already wrote one in 91%.
- **No functional gain to speak of:** +1.3 pp [−0.5, +4.0], p = 0.29. Both conditions are near ceiling (A 0.981, C 0.995).
- **C costs 1.77× A per run on the mean and 1.87× on the median.** It takes 1.9× the turns and 1.9× the median tokens. That is over the 1.5× line, as on Haiku.

### C − D (SeniorGate against a one-sentence senior persona; the G3 comparison, which does not gate on Sonnet)
- **C beats D by +2.1 pp on the senior rate, 95% CI [+0.7, +3.7], Wilcoxon p = 0.008, d_z = 0.35.** C is better on 12 tasks and worse on 4 (one of them a −0.003 pp rounding artefact), with 47 tied. On Haiku the same comparison was +1.4 [−1.0, +4.5], p = 0.48.
- **The persona does most of the work.** D scores 0.885, +5.8 pp over A. So of C's +7.9 over A, about three quarters is matched by the persona alone.
  - D also wrote the regression test in 97% of the runs that needed one, the same rate as C.
- **C's edge over D comes mostly from the real-PR reviews:** +6.5 pp [+1.9, +11.1].
  - On reviews the persona does **worse than no skill** (D 0.759, A 0.815, C 0.824).
  - On the 48 fixtures C − D is +1.2 [−0.1, +2.6]. On the mined PRs it is 0.0.
  - This is the same pattern as Haiku, where C's only clear edge over D was the reviews.
- **Functional rate:** C − D = +1.6 pp [+0.3, +3.4], Wilcoxon p = 0.066. 4 tasks differ, all in C's favour.
- **Cost:** C/D is 1.33× on the mean and 1.33× on the median.
- **Dev. 10 sensitivity:** +2.2 [+0.7, +3.8]. be-t05 is dropped, and the first-committed audit also flags D's 3 runs there.

| C − D | C | D | Δ (pp) | 95% CI (pp) | d_z | Wilcoxon p | tasks C better / worse / tied |
|---|---|---|---|---|---|---|---|
| Senior rate | 0.906 | 0.885 | **+2.1** | [+0.7, +3.7] | +0.35 | 0.008 | 12 / 4 / 47 |
| Senior rate, Dev. 10 sensitivity (62 tasks) | 0.905 | 0.883 | +2.2 | [+0.7, +3.8] | +0.35 | 0.008 | 12 / 4 / 46 |
| Functional rate | 0.995 | 0.979 | +1.6 | [+0.3, +3.4] | +0.24 | 0.066 | 4 / 0 / 59 |

| C − D by role (n = 21) | C | D | Δ (pp) | 95% CI (pp) | d_z | Wilcoxon p | functional Δ (pp) |
|---|---|---|---|---|---|---|---|
| Backend | 0.966 | 0.937 | +2.9 | [+0.1, +6.2] | +0.40 | 0.093 | +0.8 [0.0, +2.4] |
| Data engineer | 0.883 | 0.866 | +1.7 | [−0.4, +4.8] | +0.28 | 0.141 | +0.8 [0.0, +2.4] |
| DevOps | 0.869 | 0.851 | +1.8 | [−0.2, +4.1] | +0.35 | 0.141 | +3.2 [0.0, +7.9] |

| C − D by kind | n | D | C | Δ (pp) [CI] |
|---|---|---|---|---|
| Mined PRs | 3 | 0.583 | 0.583 | 0.0 [0.0, 0.0] |
| Real-PR reviews | 12 | 0.759 | 0.824 | +6.5 [+1.9, +11.1] |
| Fixtures | 48 | 0.935 | 0.947 | +1.2 [−0.1, +2.6] |

- **Per task.** C gains on the PR reviews de-t17, be-t19 (+22 each), de-t18, be-t17 and do-t20 (+11 each), and on be-t04 (+20), do-t03 (+17), de-t09 (+11), do-t01 (+10), be-t08 (+8), do-t05 and be-t10 (+7 each). It loses on be-t14 and de-t15 (−8 each) and do-t07 (−7). do-t18 is the −0.003 artefact.
- **D's run health matches C's.** 189 of 189 rows were recorded, all resolved to `claude-sonnet-5-5`. There were 0 guard hits, 0 failures, 0 timeouts and 0 trace-audit invalids, and the reach check found 0. D invoked its persona skill in all 189 runs.
  - On de-m04, D took 165–665 s and scored 0.00, as every condition did.

### C − B (SeniorGate against the best competitor skill; the G2 comparison, which does not gate on Sonnet)
- **C beats B by +8.4 pp on the senior rate, 95% CI [+5.4, +11.8], Wilcoxon p = 7.6 × 10⁻⁶, d_z = 0.65.** C is better on 30 tasks and worse on 2, with 31 tied. On Haiku this comparison was +3.3 [+0.7, +6.3], p = 0.014.
- **B is no better than no skill on Sonnet.**
  - B scores 0.822, against A's 0.827. It wrote the regression test in 50% of the runs that needed one, the same as A.
  - The competitor skills were invoked in only 5 of 189 runs: senior-data-engineer 4 times, senior-backend once. On Haiku they were invoked in none.
  - So B ran almost entirely as A, with the competitor skill installed but unused.
- **One B row was re-run under PREREG Deviation 11** (decided after the first C − B figure had been computed and reported).
  - do-m04 B r1 finished its agent run, and the machine then went into standby during grading. The moto grader hit its wall-clock timeout, so the harness first recorded the row with all criteria failed and a score of 0.
  - Deviation 11 treats that as an infrastructure failure under §8. The row was moved to the failures file, the key was re-run once with the unchanged harness, and the re-run scored 0.875, the same as B's other two runs on that task.
  - **As first computed** (with the 0 row), C − B was +8.9 [+5.7, +12.4]. Dropping the row gave +8.4 [+5.4, +11.8], and the re-run gives the same.
- **Functional rate:** C − B = +1.1 pp [0.0, +3.2], p = 0.32. 1 task differs.
- **By kind:**
  - fixtures +10.0 [+6.5, +13.9];
  - real-PR reviews +0.9 [−4.6, +6.5] (B and A both 0.815 there);
  - mined PRs +12.5 [0.0, +25.0].
- **Dev. 10 sensitivity:** +8.0 [+5.0, +11.3]. The first-committed audit flags no B run, and be-t05 drops out because of C's and D's flags.
- **Cost:** B costs about the same as A ($0.0434 mean, $0.0360 median, 5.4 turns). C/B is 1.73× mean and 1.84× median.

| C − B | C | B | Δ (pp) | 95% CI (pp) | d_z | Wilcoxon p | tasks C better / worse / tied |
|---|---|---|---|---|---|---|---|
| Senior rate | 0.906 | 0.822 | **+8.4** | [+5.4, +11.8] | +0.65 | 7.6 × 10⁻⁶ | 30 / 2 / 31 |
| Senior rate, Dev. 10 sensitivity (62 tasks) | 0.905 | 0.825 | +8.0 | [+5.0, +11.3] | +0.63 | 1.2 × 10⁻⁵ | 29 / 2 / 31 |
| Senior rate as first computed, before Deviation 11 (standby row scored 0) | 0.906 | 0.817 | +8.9 | [+5.7, +12.4] | +0.65 | 6.9 × 10⁻⁶ | 30 / 2 / 31 |
| Functional rate | 0.995 | 0.984 | +1.1 | [0.0, +3.2] | +0.13 | 0.317 | 1 / 0 / 62 |

| C − B by role (n = 21) | C | B | Δ (pp) | 95% CI (pp) | d_z | Wilcoxon p | functional Δ (pp) |
|---|---|---|---|---|---|---|---|
| Backend | 0.966 | 0.844 | +12.1 | [+6.1, +19.1] | +0.77 | 0.002 | +3.2 [0.0, +9.5] |
| Data engineer | 0.883 | 0.781 | +10.2 | [+4.5, +15.6] | +0.78 | 0.006 | 0.0 |
| DevOps | 0.869 | 0.840 | +2.9 | [+0.3, +6.0] | +0.41 | 0.075 | 0.0 |

- **Per task.**
  - Largest gains: be-t04 +60; de-t01, be-t05, be-t01 +33 each; and 7 tasks at +25.
  - Losses: de-t17 (a PR review) −22 and do-t07 −7.
- **B's run health.** 189 of 189 rows were recorded, all `claude-sonnet-5-5`, with 0 guard hits and 0 grader errors after the re-run. The trace audit found 0 invalid, re-run included, and the reach check found 0.
  - 7 attempts timed out while the machine was in standby. All of them were re-run and recorded; no key timed out twice.

### C − E (SeniorGate against SeniorGate without gates; exploratory, as on Haiku)
- **C and E are level on the senior rate: C − E = +0.3 pp, 95% CI [−0.3, +1.1], Wilcoxon p = 0.60, d_z = 0.11.** C is better on 4 tasks and worse on 2, with 57 tied. On Haiku this comparison was +2.3 [−0.2, +5.3], p = 0.161.
- **The gates add nothing measurable to the senior rate on Sonnet.**
  - E scores 0.903, against C's 0.906.
  - E wrote the regression test in 108 of 111 runs (97%), exactly as C and D did. That behaviour comes from SeniorGate's procedure, not from the gates.
- **Unlike Haiku, E matches C on the real-PR reviews.**
  - Reviews: C 0.824 and E 0.824 (Δ 0.0). On Haiku, E was the worst condition there and C − E was +11.1.
  - Fixtures: +0.4 [−0.4, +1.4]. Mined PRs: 0.0.
  - So on Sonnet, C's edge over the persona on reviews (C − D +6.5) is carried by the review module, gates or not.
- **Functional rate: C − E = +1.3 pp [+0.3, +2.9], Wilcoxon p = 0.066.** 4 tasks differ, all in C's favour: be-m02 (mined), be-t04, de-m04 and de-t16. This is the only place the gates show, and the Wilcoxon test does not reach 0.05.
  - Blocker failures: E 3.7% of runs (7), C 1.1% (2), A 2.6% (5), D 3.2% (6).
- **By role:** backend +0.3 [0.0, +1.0], data engineer +0.4 [−1.2, +2.4], DevOps +0.2 [−0.7, +1.2]. No role differs.
- **Dev. 10 sensitivity:** +0.3 [−0.3, +1.1], p = 0.60. The first-committed audit also flags E's 3 be-t05 runs (the same attack-payload strings as C and D), and be-t05 drops out.
- **Cost:** C/E is 1.08× on the mean and 1.03× on the median, with about the same turns (10.4 against 10.1).
  - The gates cost little in tokens but nearly double the wall-clock: median 69 s for C, 40 s for E. The stop gate runs the tests again before it lets the agent stop.

| C − E | C | E | Δ (pp) | 95% CI (pp) | d_z | Wilcoxon p | tasks C better / worse / tied |
|---|---|---|---|---|---|---|---|
| Senior rate | 0.906 | 0.903 | **+0.3** | [−0.3, +1.1] | +0.11 | 0.596 | 4 / 2 / 57 |
| Senior rate, Dev. 10 sensitivity (62 tasks) | 0.905 | 0.901 | +0.3 | [−0.3, +1.1] | +0.11 | 0.596 | 4 / 2 / 56 |
| Functional rate | 0.995 | 0.981 | +1.3 | [+0.3, +2.9] | +0.24 | 0.066 | 4 / 0 / 59 |

| C − E by role (n = 21) | C | E | Δ (pp) | 95% CI (pp) | d_z | Wilcoxon p | functional Δ (pp) |
|---|---|---|---|---|---|---|---|
| Backend | 0.966 | 0.963 | +0.3 | [0.0, +1.0] | +0.22 | 0.317 | +1.6 [0.0, +4.0] |
| Data engineer | 0.883 | 0.879 | +0.4 | [−1.2, +2.4] | +0.10 | 0.655 | +2.4 [0.0, +6.3] |
| DevOps | 0.869 | 0.867 | +0.2 | [−0.7, +1.2] | +0.10 | 0.785 | 0.0 (both 1.000) |

| C − E by kind | n | E | C | Δ (pp) [CI] |
|---|---|---|---|---|
| Mined PRs | 3 | 0.583 | 0.583 | 0.0 [0.0, 0.0] |
| Real-PR reviews | 12 | 0.824 | 0.824 | 0.0 [0.0, 0.0] |
| Fixtures | 48 | 0.943 | 0.947 | +0.4 [−0.4, +1.4] |

- **Per task.** C gains on de-t16 (+17), be-t04 and do-t05 (+7 each) and do-t01 (+5). It loses on de-t15 (−8) and do-t07 (−7).
- **E's run health.** 189 of 189 rows were recorded, all `claude-sonnet-5-5`. There were 0 guard hits, 0 failures, 0 timeouts, 0 grader errors and 0 trace-audit invalids, and the reach check found 0. E invoked a skill in all 189 runs. One run had a permission denial, and no run used up its turns or wrote more than one result event.
  - On de-m04, E scored 0.00, as every condition did.
- **Descriptively, against the other conditions** (not a registered test): E is +7.6 pp over A (27 tasks better, 3 worse) and +1.8 pp over D.

### Senior rate (task mean over 3 runs; paired over 63 tasks)

| Comparison | C | A | Δ (pp) | 95% CI (pp) | d_z | Wilcoxon p | tasks C better / worse / tied |
|---|---|---|---|---|---|---|---|
| C − A | 0.906 | 0.827 | **+7.9** | [+4.8, +11.2] | +0.60 | 1.3 × 10⁻⁵ | 29 / 5 / 29 |
| C − A, Dev. 10 sensitivity (62 tasks) | 0.905 | 0.827 | +7.5 | [+4.5, +10.8] | +0.58 | 2.2 × 10⁻⁵ | 28 / 5 / 29 |

Two of the 5 losses are 4-decimal rounding artefacts (−0.003 pp, de-t17 and do-t20), like de-t19 for Haiku. Both are left as computed.

### Functional rate (secondary)

| Comparison | C | A | Δ (pp) | 95% CI (pp) | d_z | Wilcoxon p |
|---|---|---|---|---|---|---|
| C − A | 0.995 | 0.981 | +1.3 | [−0.5, +4.0] | +0.14 | 0.285 |

Only 3 tasks differ (2 better, 1 worse). The Dev. 10 sensitivity analysis gives the same figure.

### Per role (descriptive, n = 21 each)

| C − A | C | A | Δ (pp) | 95% CI (pp) | d_z | Wilcoxon p | functional Δ (pp) |
|---|---|---|---|---|---|---|---|
| Backend | 0.966 | 0.837 | +12.9 | [+6.4, +20.4] | +0.77 | 0.003 | +3.2 [0.0, +9.5] |
| Data engineer | 0.883 | 0.805 | +7.8 | [+2.7, +12.7] | +0.65 | 0.014 | +0.8 [−2.4, +4.8] |
| DevOps | 0.869 | 0.839 | +3.0 | [+0.3, +6.8] | +0.38 | 0.091 | 0.0 (both 1.000) |

Every per-role interval excludes zero, unlike Haiku's. DevOps gains least, as on Haiku.

### Per task kind (registered subset)

| Kind | n | A | C | C − A (pp) [CI] |
|---|---|---|---|---|
| Mined PRs | 3 | 0.431 | 0.583 | +15.3 [0.0, +33.3] |
| Real-PR reviews | 12 | 0.815 | 0.824 | +0.9 [−0.0, +2.8] |
| Fixtures (seeded defect + change request) | 48 | 0.854 | 0.947 | +9.2 [+5.5, +13.2] |

- **On the 12 real-PR reviews, C adds almost nothing on Sonnet** (+0.9 pp: 1 win, 2 losses). On Haiku, reviews were C's only edge over D and E.
- **The gain is on the fixtures,** where C reaches 0.947, and on 2 of the 3 mined PRs.

### Cost (PLAN §3 item 8)

| Condition | cost/run mean | cost/run median | turns mean (median) | median tokens per run | median wall-clock |
|---|---|---|---|---|---|
| A | $0.0424 | $0.0355 | 5.4 (5) | 38k | 34 s |
| C | $0.0752 | $0.0664 | 10.4 (10) | 73k | 69 s |
| D | $0.0564 | $0.0498 | 9.6 (9) | 50k | 62 s |
| B | $0.0434 | $0.0360 | 5.4 (5) | 38k | 40 s |
| E | $0.0699 | $0.0642 | 10.1 (10) | 69k | 40 s |

- Costs are the CLI's list prices (`cost_usd_list`). Total: A $8.01, B $8.20, C $14.21, D $10.66, E $13.21.
- **C/A ratios:** 1.77× mean cost, 1.87× median cost, 2.0× median turns, 1.93× median tokens.
- **In absolute terms,** a Sonnet run costs about 8× a Haiku run under both A and C. Haiku C ($0.0087) is far cheaper than Sonnet A ($0.0424) and scores higher (0.880 against 0.827).
- **Recorded turns and wall-clock miss part of one run.** When a session ends and the stop gate sends it back, Claude Code writes a second result event. The executor records the last one: its cost is cumulative, so cost is right, but its turns and duration cover only the final segment.
  - Across all 1,322 Haiku and Sonnet test runs this happened once: C de-m04 r0 on Sonnet. It recorded 2 turns and 7.6 s, against 19 turns and 1,299 s in total.
  - Summed from the trace, C's mean wall-clock is 95.4 s, not 88.6 s. Its median and all the other figures are unchanged. The harness was not changed.

### Behaviour and per-task results
- **Regression tests.** 37 tasks have a regression-test criterion, 111 runs per condition.
  - A wrote a passing one in 56 of 111 runs (50%), C in 108 (97%).
  - Summed over tasks, the regression-test criterion accounts for 17.3 of the net 23.3 per-task pass-rate gains across all criteria. 23 of C's 29 winning tasks include it.
  - **Sonnet without a skill tends to skip the test the ticket implies,** and SeniorGate's procedure makes it write one.
- **Blocker failures:** A 2.6% of runs (5), C 1.1% (2).
- **Gate and skills.** C's gate blocked the stop at least once in 15 of 189 runs. C invoked a skill in all 189 runs, A in none. Neither condition had a permission denial, a run that used up its turns, or a grader error.
- **de-m04 (sqlfluff), the large repository.** No Sonnet run timed out; C took 470 s, 638 s and 1,299 s, A 92–301 s. Both score 0.00 there, as all conditions did on Haiku. Deviation 9 was not applied to Sonnet, and no key timed out even once.
- **Gains (29 tasks):**
  - be-t04: +60
  - do-t03, be-t05, be-t01, be-m02 (mined): +33 each
  - be-t12, be-t14, de-t06, de-t14, de-t15: +25 each
  - 19 more tasks: +5 to +20 each
- **Losses (5):**
  - de-t16 (GDPR erasure): −25. A 0.83, C 0.58. It is the only task with C below A by 0.25 or more.
  - be-t10, do-t07: −6.7 each
  - de-t17, do-t20 (PR tasks): −0.003 each, the rounding artefact above.
- The per-task table is in `bench/results/analysis_test_sonnet.json` (`per_task`), and the per-criterion pass rates are under `criteria_pass`.

### Validity
- **Rows.** 945 of 945 planned rows were recorded (189 per condition) and all resolved to `claude-sonnet-5-5`.
- **Guards and audit.** 0 in-run read-guard hits. The only infrastructure failures were B's 7 standby timeouts and the Deviation 11 row, all re-run (below).
- **The trace audit** (Deviation 10 boundary): 0 invalid, 0 rows without a trace.
- **The reach check:** 0 of 945 refer to the repository, the shared root outside their own folder, the mined-task cache, the system temp folder or another sandbox.
- **Deviation 10 sensitivity, applied the same way as for Haiku.** The audit as first committed (`fc820d3`, boundary `sb_<id>/box`) would have flagged 9 Sonnet runs, all on be-t05, the path-traversal task: the 3 runs each of C, D and E. C's strings were:
  - `../../app/settings.py`, `..//..//app//settings.py` (r0);
  - `../../settings.py` (r1);
  - `../../x.py` (r2).

  D's and E's are the same kind of strings, in Edit and Bash inputs. They are attack payloads in the agent's tests, not file accesses (`bench/results/deviation10_audit_flags_sonnet.json`). Excluding them drops be-t05, where C scored 1.00 and A 0.67, and leaves the results above.
- **Same disclosures as for Haiku.** The skill author saw the criterion names (Deviation 8), the benchmark has little headroom, and only 15 tasks come from real repositories.
  - Ceiling headroom is larger on Sonnet: A scores 0.827, with 29 of 63 tasks tied.
- **Pacing.** A and C were paced over five passes and D over three, 2026-11-29 to 2026-11-30. Each pass was stopped and resumed by a STOP file between runner calls, and the resumable runner only adds missing keys.
  - The stops were 90% of the 5-hour window, and 60% weekly, raised to 85% by the user before the last two A/C passes and all of D.
  - **In D's second pass the 5-hour window reached 92%, 2 points over the 90% stop,** because the usage reading lagged the runs. The last runner was killed at that point. Its run in flight was not recorded and was run again in the next pass, so no recorded row is affected (BUILD_LOG).
  - **B was run under a user budget of 15 weekly points:** STOP at 93% weekly, and by 85% of each 5-hour window, with 95% as the ceiling. It took three passes and ended at 93% weekly, 87% of the 5-hour window at most.
  - **During B's second pass the machine went into Modern Standby, with the network disconnected, then into sleep.** Windows' power log shows standby from 15:37 to 17:36 UTC and sleep from 17:37 to 20:02 UTC.
    - 7 attempts in flight hit the 1200 s wall-clock timeout. They were not recorded and were re-run.
    - One runner also stopped on its free-disk check, which reported 6.2 GB against a 15 GB minimum. Free space was back at 17.9 GB after wake.
    - Checked against the standby windows, no recorded row's agent run spans one.
    - 8 B rows finished their agent runs in the minute before standby. Only one of them, the do-m04 moto row above, shows a grader error. The others graded normally: the graders are deterministic, and the fixture graders take seconds.
    - That row was re-run under PREREG Deviation 11 (2026-12-02, after the weekly reset), and the re-run is in the analysis. The original row is kept in the failures file.
  - **E took two passes,** with STOP by 85% of each 5-hour window (95% the ceiling). Pass 1 (2026-12-02 22:44–23:02 UTC) stopped at 84% of the window with 118 rows. Pass 2 (2026-12-03 03:31–03:48 UTC, after the window reset) recorded the other 71 and ended at 47%. Weekly usage ended at 13%. The Windows power log shows no standby or sleep during either pass.
  - Nothing about the harness changed between passes. No comparison involving a condition was computed before all of its 189 rows were in.

### Haiku and Sonnet side by side (descriptive; no cross-model test was registered)

| | Haiku 5.5 (primary) | Sonnet 5.5 (secondary) |
|---|---|---|
| A senior rate | 0.849 | 0.827 |
| C senior rate | 0.880 | 0.906 |
| C − A [95% CI], Wilcoxon p | +3.1 [+0.2, +6.4], 0.072 | +7.9 [+4.8, +11.2], 1.3 × 10⁻⁵ |
| Dev. 10 sensitivity | +2.6 [−0.2, +5.8] | +7.5 [+4.5, +10.8] |
| Functional C − A | −0.1 [−2.9, +2.0] | +1.3 [−0.5, +4.0] |
| C − B [95% CI], Wilcoxon p | +3.3 [+0.7, +6.3], 0.014 | +8.4 [+5.4, +11.8], 7.6 × 10⁻⁶ |
| B senior rate, skill invoked | 0.846, 0 of 189 runs | 0.822, 5 of 189 runs |
| C − D [95% CI], Wilcoxon p | +1.4 [−1.0, +4.5], 0.48 | +2.1 [+0.7, +3.7], 0.008 |
| C − D on real-PR reviews | +7.4 | +6.5 |
| C − D on fixtures | +0.0 | +1.2 |
| C − E [95% CI], Wilcoxon p | +2.3 [−0.2, +5.3], 0.161 | +0.3 [−0.3, +1.1], 0.60 |
| C − E on real-PR reviews | +11.1 | 0.0 |
| C − E on fixtures | +0.3 | +0.4 |
| Functional C − E | −2.1 [−6.1, +0.3], p = 0.14 (includes C's Deviation 9 zeros) | +1.3 [+0.3, +2.9], p = 0.066 |
| Regression test written, A / C / D / E | 91% / 97% / 97% / 97% | 50% / 97% / 97% / 97% |
| Cost C/A (mean, median) | 1.67×, 1.78× | 1.77×, 1.87× |
| Cost C/E (mean, median) | 1.07×, 1.04× | 1.08×, 1.03× |

**Reading.**
- SeniorGate's clearest measurable effect is that the agent writes the regression test, and the benchmark rewards that heavily. How much that is worth depends on how often the model skips the test on its own: Haiku rarely does and Sonnet does in half its runs, which is why C − A is small on Haiku and larger on Sonnet.
- **A one-sentence senior persona (D) gets the same regression-test behaviour on Sonnet,** and with it about three quarters of C's gain over A.
- **The best competitor skill (B) adds nothing on either model,** because the agent almost never invokes it. C beats B by about as much as it beats A.
- **What SeniorGate adds beyond the persona is small but, on Sonnet, distinguishable from zero** (+2.1 pp). It comes mostly from the real-PR reviews, where the persona does worse than no skill and C does not. On both models, the review module is the part of SeniorGate a persona does not replace.
- **The gates themselves add nothing measurable to the senior rate on Sonnet** (C − E +0.3 pp; on Haiku +2.3, not distinguishable from zero either). On Sonnet, E without the gates matches C on the reviews too. The only trace of the gates is a small functional edge (+1.3 pp, p = 0.066), and they nearly double the median wall-clock.

---

# SeniorGate 0.4 on a fresh held-out review set (v0.4 update; PREREG Deviation 12)

The 0.3.1 results above remain the primary pre-registered result and are unchanged. This section reports a separate, later, smaller test of **SeniorGate 0.4** (condition F), built after those results were seen. Everything here is on review tasks only.

## What was tested

- **Set:** 27 real-PR review tasks (11 backend, 11 data engineer, 5 devops) from permissively licensed repositories the benchmark had never used, merged in 2024 or later, each with a human change-request review comment that names a concrete defect. The plan was about 40; only 27 qualified, because most review comments are style or design requests. The set was frozen before any tuning (`bench/SPLITS.fresh.lock.json`, sha256 `98995a7b7720b530a979775c41b12db593f4c35a7267b90e1594f48af1cdf0cf`, OpenTimestamps proof `bench/SPLITS.fresh.lock.json.ots`) and was not opened or run during tuning.
- **Conditions:** A no skill; D one-sentence persona; C SeniorGate 0.3.1 unchanged (built from tag `seniorgate-v0.3.1`); F SeniorGate 0.4.0 (review module as the core of the skill, sharper procedure for findings, severity and anchoring; regression-test procedure kept; gates opt-in and off by default).
- **Runs:** Sonnet 5.5 (primary): 5 runs per task per condition, 540 runs. Haiku 5.5 (secondary): 3 runs, 324 runs. Same paired analysis as before (paired bootstrap over tasks, 10,000 resamples, seed 20261124; Wilcoxon; d_z). Trace audit: 0 of 864 runs invalid, 0 without a trace.
- **Tuning (old splits only):** F was tuned on the 18 old review tasks (6 dev, 12 test). Two measurements, then stop (BUILD_LOG): the first draft scored 5.6 pp below C-0.3.1 on those tasks because a rule to "report only what you traced to a failing case" made it drop plausible deadlock and compatibility risks; after rewording, F scored +0.6 pp over C. The regression-test criterion on 24 dev change tasks was 16/16 for both.
- **Power.** With 27 tasks the F-versus-D comparison could detect a gain the size of 0.3.1's Sonnet C minus D (d_z 0.35) with only about 0.42 power (PREREG note 10). Overall numbers only are claims; per-role numbers are descriptive. A non-significant result is "not shown", never "no effect".

## Sonnet 5.5 (primary), 27 tasks, 5 runs

| Condition | Senior rate | Functional | Mean cost/run | Median wall-clock |
|---|---|---|---|---|
| A no skill | 0.620 | 0.978 | $0.0567 | 26.6 s |
| D persona | 0.583 | 0.970 | $0.0623 | 32.8 s |
| C 0.3.1 | 0.669 | 0.985 | $0.0638 | 33.9 s |
| F 0.4 | 0.711 | 1.000 | $0.0687 | 34.9 s |

| Comparison | Difference | 95% CI | d_z | Wilcoxon p | tasks up / down |
|---|---|---|---|---|---|
| F − D | +12.8 pp | [+7.7, +18.0] | 0.90 | 0.0006 | 17 / 3 |
| F − C | +4.2 pp | [+0.7, +7.7] | 0.45 | 0.018 | 13 / 4 |
| F − A | +9.1 pp | [+2.7, +15.8] | 0.52 | 0.016 | 13 / 5 |
| C − A | +4.9 pp | [0.0, +9.9] | 0.37 | 0.067 | 14 / 5 |
| C − D | +8.6 pp | [+4.7, +12.6] | 0.80 | 0.0025 | 18 / 3 |

**Goals (Sonnet).** H-v1 (F above D): met. H-v2 (F at least C): met. **H-v3 (median wall-clock of F below C): not met**: 34.9 s against 33.9 s, so F is not faster at the median (mean wall-clock F 35.7 s, C 40.1 s, a difference that comes from C's occasional long gate runs). The persona scored below no skill on this set (D − A = −3.7 pp); that comparison is not a registered goal and is not claimed.

**What moved the senior rate.** Share of runs passing each review criterion (Sonnet): `found_issue` A 0.69, D 0.70, C 0.60, F 0.67; `rated_serious` A 0.47, D 0.48, C 0.45, F 0.46; `low_noise` A 0.70, D 0.57, C 0.96, F 1.00. **Neither skill found the human reviewer's defect more often than no skill did.** The gain comes almost entirely from `low_noise`: the skills stop the review from carrying extra findings that are not the defect. F recovered the `found_issue` rate that C lost (0.60 to 0.67) but not beyond no skill. Read the +4.2 pp F − C and +9.1 pp F − A gains as a cleaner, shorter review, not as more defects found.

Per role (descriptive only, n = 11 / 11 / 5), F − D: backend +5.5 pp, data engineer +17.6, devops +18.7; F − C: +1.2, +4.8, +9.3.

## Haiku 5.5 (secondary), 27 tasks, 3 runs

| Condition | Senior rate | Functional | Median wall-clock |
|---|---|---|---|
| A | 0.621 | 1.000 | 44.8 s |
| D | 0.621 | 0.975 | 46.2 s |
| C | 0.658 | 1.000 | 48.6 s |
| F | 0.638 | 1.000 | 49.7 s |

F − D +1.6 pp [−4.1, +7.0] (p = 0.41); F − C −2.1 pp [−5.8, +1.6] (p = 0.30); F − A +1.6 pp [−4.9, +8.2] (p = 0.85); C − A +3.7 pp [−1.6, +9.5] (p = 0.33). **No Haiku comparison is shown at the usual level.** The H-v1 point estimate is positive but its interval spans zero, so H-v1 is "not shown" on Haiku. H-v2 is not met on Haiku (point estimate −2.1 pp) and H-v3 is not met (49.7 s against 48.6 s). `found_issue` on Haiku: A 0.63, D 0.63, C 0.59, F 0.54.

## Conclusions

1. **On Sonnet, 0.4 beats the persona and 0.3.1 on the review senior rate** (+12.8 pp and +4.2 pp, both with intervals above zero), and keeps the functional rate at 1.000. It does so by cutting noise, not by finding more of the reviewers' defects.
2. **It is not faster on review tasks.** The wall-clock goal was not met. The 0.3.1 gate blocked a stop in 0 of 135 Sonnet C runs and 0 of 81 Haiku C runs on this set, so there was no gate time for 0.4 to save here. The speed difference that opt-in gates were meant to give shows up, if at all, on code-change tasks: 35 s for F against 40 s for C (median) on the 24 dev change tasks, one run each, tuning data and not a result.
3. **On Haiku nothing is shown.** Do not read this as "no effect": the set is small and the intervals are wide.
4. **Not measured:** the opt-in gate speed on a large repository (de-m04 in the 0.3.1 run) was not re-measured; the claim that 0.4's gates are fast rests on the unit tests and the change-task timings only.

## Disclosures and limitations

- The set is 27 tasks, not about 40. All claims are overall; roles are descriptive.
- F was tuned by its author after reading Phase 3 per-task results, on the old splits (disclosed in PREREG item 8). The fresh set was not read while tuning.
- The reference review comment is the grader's anchor (a regex on the cited line and finding). Reviews that find a different real defect score as misses.
- The condition-C build is the 0.3.1 tag, unchanged, but ran under the v0.4 harness (scratch folders, locked shared roots, venv checks). A dev re-run of A and C under that harness reproduced the 8a2 figures (A 0.866 and C 0.960, against 0.867 and 0.958; BUILD_LOG).
- Operational events: one Haiku C run was rejected by the read guard (shared temp) and re-run; runs in flight when a usage limit was crossed were not recorded and were re-run; the weekly-usage threshold for the 5-run Sonnet set was changed from 50% to 90% by the user on 2026-12-04, before any fresh result was viewed (PREREG note 11). The analysis and audit tools were edited after the runs only to accept 5 runs per Sonnet task and the fresh task folder; the statistics were not changed.
- Files: `bench/results/{A,C,D,F}_fresh_{sonnet,haiku}_s*.jsonl`, `analysis_fresh_{sonnet,haiku}.json`; commands: `python tools/trace_audit.py "bench/results/[FCDA]_fresh_<model>_s*.jsonl"`, `python tools/analyze_fresh.py --model <model>`.

