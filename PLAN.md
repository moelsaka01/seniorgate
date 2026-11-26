# PLAN — SeniorGate (skills) + SeniorBench (benchmark)

**Principle:** every role ships at peak quality or doesn't ship. Breadth comes in waves, and never by making roles shallower.

**Evidence base:** RESEARCH.md. §9 holds the numbers measured on 2026-11-24.

## 1. Architecture (RESEARCH §7, unchanged in substance)

```
SeniorGate/
├── core/SKILL.md                 Tiny, always loaded (≤ ~1 page): clarify → plan → implement → verify → evidence.
│                                 No persona text. States assumptions, risks, rollback; no claim without evidence.
├── roles/<family>/<role>/        One focused skill per role
│   ├── SKILL.md                  Procedures and senior decision points (from RESEARCH §2 ladders), ≤ 3 references
│   ├── references/               Loaded on demand (progressive disclosure)
│   └── checks/                   Deterministic gates: stdlib scripts or wrappers over OSS linters, exit codes
├── addons/<framework>/           Next.js, .NET, Django/FastAPI, dbt, Airflow, Terraform, Kubernetes, ROS 2, Godot/Unity, n8n…
│                                 Loaded ONLY when the repo shows the framework (detection rules in each add-on)
├── gates/                        Cross-cutting gates (tests ran, regression test added, secrets, migrations reversible)
│   └── hooks/                    Claude Code hooks (PreToolUse/Stop) where the agent supports them
├── adapters/                     GENERATED, never hand-edited: .agents/skills (canonical), .claude/skills,
│                                 .windsurf/skills, .github/skills, AGENTS.md, .cursor/rules/*.mdc,
│                                 CONVENTIONS.md (Aider), prompts/<role>.txt (plain system prompt for local models)
└── bench/                        SeniorBench (built in Phase 1)
```

**Design rules.** Each one is tied to evidence in RESEARCH §3 and is checked in CI:

| Rule | Evidence | CI check |
|---|---|---|
| No persona framing ("You are a senior…") | Persona studies: no gain or harm | Lint rejects `You are` / years-of-experience phrasing in SKILL.md |
| Focused skills: ≤ 3 reference modules per role | SkillsBench | Structure validator |
| Short active checklists (≤ ~10 items per step); critical items first and last | IFScale, Lost in the Middle | Validator counts checklist items |
| Enforcement in `checks/` scripts and hooks, not prose | Two-agent ablation: failures are skill, not knowledge | Every gate has a script with a test |
| Every command in every SKILL.md is executed in CI | alirezarezvani docs/tool mismatch | Command extractor + runner |
| Measure cost, not just quality | AGENTS.md study: +20% cost | Bench reports tokens per condition |
| Every senior behaviour cites its ladder source (RESEARCH §2 ids C1–C11) | Traceability | Front-matter field `senior_signal` required |

## 2. Roles, in waves

A wave starts only when the previous wave's roles have shipped or been explicitly parked. Each wave has 3 roles, so each role gets 30 tasks, 4 controls per task, and a full A–E run.

| Wave | Roles | Framework add-ons in the wave |
|---|---|---|
| **1 (pilot)** | **Backend, Data engineer, DevOps** | Terraform, Kubernetes, dbt-style SQL, Python web |
| 2 | Frontend/web, Full-stack, QA/test automation | Next.js, React, Playwright |
| 3 | SRE, Security/AppSec/DevSecOps, Cloud/Platform | AWS/GCP/Azure IaC, CI systems |
| 4 | Analytics engineer, BI/Data analyst, Data scientist | dbt, Airflow, notebooks |
| 5 | ML engineer, MLOps, AI engineer/LLM developer | PyTorch, MLflow, eval harnesses, OWASP LLM |
| 6 | Mobile (iOS/Android), Embedded, C++/systems | Swift/Kotlin, MISRA-style C, CMake |
| 7 | .NET backend, Database engineer/DBA, Release/build engineer | ASP.NET Core, Postgres |
| 8 | Game dev, Robotics, n8n/automation | Godot (free), ROS 2, n8n JSON |
| 9 | ML scientist, Solutions/cloud architect, Technical writer/docs | — |
| 10 | Accessibility, FinOps, Salesforce/ERP | — |

That is 30 roles in 10 waves. The order front-loads roles with deterministic graders and high hiring demand. Robotics and game dev are late because free, headless graders are harder to build (ROS 2 sim, Godot headless).

## 3. Per-role quality gate: a role ships only if ALL pass

**Benchmark gates** (PREREG §1, test split, 3 runs per cell):
1. **C − A ≥ +10 pp,** and the CI lower bound is > 0 (Holm-adjusted across the wave's roles).
2. **C ≥ B** (best competitor, pinned) with a non-inferiority margin of −2 pp.
3. **No task regresses by more than 0.25** under C compared with A.
4. **Human audit passes** (PREREG §7): human–grader blocker agreement ≥ 0.9, and no systematic grader error.

**Content gates** (CI, every commit):
5. Every command in the role's SKILL.md and references runs green in CI.
6. Structure: ≤ 3 references, short checklists, no persona phrasing, `senior_signal` traceability.
7. Every grader for the role's tasks passes its 4 control patches (`python -m seniorbench.controls`).

**Reported but not a gate:**
8. Cost: median tokens and turns under C vs A. Over 1.5× needs a written justification in the release notes.

## 4. Tiered benchmark plan

| Tier | What | Executor | Grading | When |
|---|---|---|---|---|
| **2: headline** | All roles in a wave, conditions A–E, test split, 3 runs | Claude Code on Pro (`sonnet`) | Rule-first (PREREG §5) | Once per wave, after the dev-split work is frozen |
| **1: breadth/portability** | Same tasks, conditions A and C | Codex `--oss` + Ollama, OpenCode zero-retention free models, Antigravity CLI (free weekly quota) | Same deterministic graders | After Tier 2. Reported separately as "portability", never pooled with Tier 2 |
| **3: audit** | 20% stratified sample | Human double rating | PREREG §7 | Every wave |
| Secondary | Judgement dimensions (trade-offs, assumptions, rollback, communication) | Cross-family LLM panel (no Anthropic judges) | PREREG §6; validated against human α first | Every wave |

**Tier-1 prerequisites (need the user's approval):**
- install Ollama and a model, which is a multi-GB download;
- install Codex CLI (npm);
- install Antigravity CLI and sign in interactively once.

PR-review tasks contain third-party code, so third-party free models that collect data are never used on them (RESEARCH §5).

## 5. Schedule (from measured capacity, RESEARCH §9)

**Measured on 2026-11-24:**
- A dev-size agent run (Sonnet, ~5 turns) ≈ $0.04 list-price compute.
- The 5-hour window holds ≥ ~$20 of runs.
- The weekly limit holds ~$100–300 of runs.
- **Authoring in this Opus conversation is the bottleneck:** ~1.3% of a 5-hour window per hand-written task, and ~6–7 weekly points for this whole Phase 1 session.

| Week (starting) | Work | Plan budget |
|---|---|---|
| 2026-11-25 (after the weekly reset, 20:00 UTC) | Finish the pilot **test split** (16 more hand-written tasks per role, built for headroom: §6). Run the Deviation-3 screen (condition A once). Freeze the lock and append its hash to PREREG | ~1 five-hour window to write tasks + ~0.2 to screen; ~12–18% weekly |
| 2026-12-02 | SeniorGate core + 3 pilot role skills, iterated on the **dev split only**. Build conditions B, D, E. Run the skill-leakage pre-flight probe. Pick the cross-family judge panel (deviation entry). Start recruiting raters | ~2 windows; ~20–30% weekly |
| 2026-12-09 | Confirmatory pilot run: 60 test tasks × A–E × 3 = 900 runs (~$35–60 list, 2–3 windows). Human audit sample. Publish the pilot results, including any failures | ~3 windows; ~25–40% weekly |
| then | One wave per ~2–3 weeks (90 tasks + 3 skills + run) | ~same per wave |

At that pace the 30 roles take ~25–30 weeks. If a wave's roles fail the gate, they are parked with a public write-up, and the next wave starts. The schedule assumes your own Claude use stays below ~30% of the weekly limit.

## 6. Phase 1 status and what changed the plan

**Done:**
- Harness: engine, controls, resumable runner, split freezer, report.
- 30 dev tasks, all passing their 4 controls.
- 12 of 60 test tasks: the real-PR reviews, 4 per role.
- PREREG.md.
- A valid condition-A dev run: 30/30 graded, 0 failed calls, 0 permission denials.

**Ceiling effect.** Baseline A scores **0.90** on dev (RESEARCH §9.4), so the +10 pp goal can only be tested on harder tasks.

**Test tasks are therefore built for headroom:**
- several independent senior traps per task, not one;
- tickets that describe symptoms, never the fix;
- multi-file fixtures with a decoy "obvious" fix;
- criteria for consequences the ticket doesn't mention: migrations, observability, rollback, blast radius;
- every change task requires a regression test (the most-missed criterion: 6 of 30).

**Screening** (PREREG Deviation 3):
- Each candidate test task is run once under condition A, before any skill exists.
- Candidates scoring ≥ 0.9 are replaced.
- The screen runs are excluded from analysis.

**Harness lessons** (BUILD_LOG):
- `acceptEdits` mode silently blocked normal shell edits in 10 of 30 runs, so the harness switched to `auto` mode (PREREG Deviation 1).
- Graders can now read the agent's final message (Deviation 2).

## 6a. Where the senior gap actually is (2026-11-26)

**Small, clear tasks have no headroom, on Sonnet 5.5 or on Haiku 5.5.**
- Sonnet screening (Deviation 4): 32 of 48 hand-written candidates scored ≥ 0.90 in a single run. In most of the rest, the only miss was the regression test.
- Haiku screening (Deviation 5, 2 runs × 60 tasks): 3 keep, 2 floor, 55 drop. Haiku already does what the senior criteria check on small, single-concern fixtures with a clear ticket.
- Adding more criteria to small fixtures doesn't fix this. A model that reads the whole fixture in one pass sees every trap. The headroom rules in §6 (several traps, symptom-only tickets, decoys) weren't enough at this scale.

**The headroom showed up in real PRs.** Real-PR tasks were 12 of 60 candidates (20%), but gave 3 of the 5 tasks with headroom (kept or dropped only by the balance cap). What made the difference was realistic scale (a real codebase rather than a fixture), under-specified requests, and criteria set by a human reviewer rather than by the task author.

**So the test split now comes from real merged PRs (PREREG Deviation 6), mined, not hand-written:**
- Task = the repository at the PR's parent commit, plus the linked issue as written (vague is fine).
- Senior criteria = what the reviewer's requested changes made true, measured mechanically. These are the final PR's tests that pass on the merged version but failed on the first reviewed revision. Added to them: a regression test that fails on the parent, and the changelog or docs when the merged PR has them.
- `tools/mine_prs.py` finds the candidates through `gh`, applies the filters, builds each task, and control-checks it. Every examined PR and build attempt is logged with its reason in `bench/mining/`, so a human reviews the outputs rather than each task.
- Screening and selection are unchanged (Deviation 5: Haiku, 2 runs, `screen.py`). A role freezes when it reaches 20 kept tasks.

**Trade-offs, stated up front:**
- Public PRs may be in training data. Results are reported with PR dates.
- Hidden tests check the merged behaviour. An agent may meet the reviewer's intent through a different API and still fail. Review-induced tests that depend on names or strings first introduced by the review (and absent from the issue) are excluded to reduce this.
- Python repositories only, because the graders run each repository's own tests on this machine.

**First result (2026-11-27):**
- 856 build attempts produced 13 control-passing mined tasks.
- Haiku screening: 1 keep, 2 drop, 10 floor.
- Mined tasks swing to the other extreme. The `core_tests` blocker demands the merged PR's exact behaviour, so most of them are beyond the model, which leaves no room for a skill to help.
- The gap is somewhere between the two, and the rule that decides where is how strict the basic-ask blocker is. Changing it needs a new dated deviation, committed before any further screening.

**Phase 1 closed (2026-11-27, PREREG Deviation 7).**
- Screening-based selection is dropped.
- The test split is the 60 hand-written and real-PR tasks plus the 3 mined tasks that weren't floor: 63 tasks, 21 per role. It is frozen (lock sha256 `925e4aff…`).
- The primary metric is the senior-criteria pass rate. Every criterion is tagged senior or functional, and functional means it's a blocker.
- Goals on Haiku 5.5, measured on the task-mean senior rate:
  - C > A, with the paired 95% CI excluding 0;
  - C ≥ B;
  - C > D.
- The effect size and the Sonnet 5.5 result are reported whatever they show.
- Because the tasks are not selected for headroom, the senior rate may sit near its ceiling on condition A. That risk is accepted and reported.

## 7. Top risks (updated)

| Risk | Mitigation |
|---|---|
| Ceiling effect hides real gains | Headroom design + screen (§6). Also report per-criterion pass rates, which show *which* senior behaviours improve |
| Harness confounds (permissions, classifier variance in `auto` mode) | Denials are recorded per run. A run with denials is flagged in the report. Re-check the denial rate before every confirmatory run |
| User-level skills leaking into conditions B–E | Pre-flight probe (PREREG §2), or an isolated config directory |
| Grader gaming beyond the adversarial controls | Traces kept. Human audit samples them. Graders run code under test only in subprocesses |
| Authoring budget (Opus) | Batch task writing, reuse the grader helpers, keep fixtures small but non-trivial |
| Free-tier churn (Gemini CLI → Antigravity, Ollama pricing) | Tier 1 is reported separately and never blocks a release |
