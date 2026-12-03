# Launch posts

Drafts for SeniorGate 0.3.1. Every number comes from [RESULTS.md](RESULTS.md); nothing here goes beyond it. Replace `REPO` with the public URL (currently `https://github.com/moelsaka01/seniorgate`).

Facts all posts may use (test split, 63 tasks held out from tuning, 3 runs per task per condition, pre-registered):
- Sonnet 5.5: +7.9 pp over no skill [+4.8, +11.2]. Regression test written in 50% of runs without the skill, 97% with it.
- Sonnet 5.5: +8.4 pp over the best-known competing skill pack (+3.3 on Haiku).
- Sonnet 5.5: a one-sentence senior persona gets about three quarters of the gain (+5.8 pp). SeniorGate adds +2.1 pp [+0.7, +3.7] over it, mostly on the 12 real-PR reviews (+6.5 pp).
- Gates: no measurable gain on Sonnet (C − E +0.3 pp [−0.3, +1.1]).
- Haiku 5.5 (the primary model): +3.1 pp [+0.2, +6.4], marginal and not robust to the Deviation 10 check; against the persona not significant (p = 0.48); no functional gain.
- Cost: about 1.7–1.9× a no-skill run. Claude Code and Claude models only; the Codex and Gemini adapters are not benchmarked.

---

## r/ClaudeAI

**Title:** I benchmarked a "senior engineer" skill pack for Claude Code. Most of the gain was one thing: writing the regression test.

I built SeniorGate (skills for backend, data and DevOps work, plus hook-run checks) and tested it on 63 held-out tasks with a pre-registered plan, 3 runs per task, 5 conditions.

What I found:
- **Sonnet 5.5:** +7.9 pp on my senior-engineering rubric (CI +4.8 to +11.2). Without the skill, Sonnet wrote the regression test the ticket implies in 50% of the runs that called for one. With it, 97%.
- It beat the best-known competing role-skill pack by +8.4 pp. That pack was barely invoked (5 of 189 runs), so it scored like no skill.
- **The honest bit:** a one-sentence "you are a senior engineer" persona gets about three quarters of the gain and writes the test just as often. SeniorGate's edge over it is +2.1 pp, mostly on code review, where the persona did worse than no skill.
- The mechanical gates added nothing measurable on Sonnet.
- **Haiku 5.5:** small (+3.1 pp, marginal, not robust to one of my own sensitivity checks).
- It costs about 1.7–1.9× more per run.

Limits: I had seen the criterion names before writing the skills, there's little headroom, and only 15 of 63 tasks are real repositories. Everything, including 11 deviations from my own plan, is in the repo: REPO

---

## r/LocalLLaMA

**Title:** A pre-registered benchmark of "senior engineer" skills for coding agents (Claude-only so far, harness and adapters are open)

Not a local-model result, so I'll say that first: everything was run with Claude 5.5 models in Claude Code. I'm posting because the method might be useful to you, and because the skills are plain Agent Skills files plus AGENTS.md / GEMINI.md adapters.

- 63 held-out tasks, 3 runs each, pre-registered analysis, every deviation logged.
- Result on Sonnet 5.5: +7.9 pp over no skill, mostly because it makes the agent write the regression test (50% → 97%). A one-sentence persona gets about three quarters of that.
- Result on Haiku 5.5: small and marginal.
- The Codex and Gemini adapters are generated but **not benchmarked**. If you run the harness against another agent or an open model, I'd like to see the numbers.

REPO

---

## X

I tested a "senior engineer" skill pack for coding agents on 63 held-out tasks.

Sonnet 5.5: +7.9 pp over no skill. The main driver: regression tests written in 97% of runs vs 50%.

The honest part: a one-sentence persona gets ~3/4 of that. SeniorGate's edge is code review.

Gates: no measurable gain. Haiku: small.

Pre-registered, 11 deviations disclosed: REPO

---

## LinkedIn

I spent the last few weeks testing whether "act like a senior engineer" can be made into something measurable for AI coding agents.

SeniorGate is an open-source skill pack for backend, data and DevOps changes. I tested it with SeniorBench, a pre-registered benchmark: 63 held-out tasks, 3 runs each, five conditions.

What the data says:
- On Claude Sonnet 5.5 it scores +7.9 percentage points over no skill. The biggest driver is that the agent writes the regression test: 50% of the time without the skill, 97% with it.
- It beats the best-known competing skill pack by 8.4 points.
- A one-sentence "senior engineer" persona gets about three quarters of the gain. SeniorGate's extra edge is in code review.
- The automated gates showed no measurable benefit on Sonnet, and the gain on Haiku is small.
- It costs roughly 1.7–1.9× more per run.

I've published the limitations and every deviation from my own plan alongside the results: REPO

---

## Hacker News (Show HN)

**Title:** Show HN: SeniorGate – a pre-registered benchmark of "senior engineer" skills for coding agents

**Text:**

SeniorGate is a skill pack (backend, data engineering, DevOps) that asks a coding agent to scope every call site, write a regression test that fails on the old code, fix the root cause, and report risks and rollback. SeniorBench is the benchmark I built to see whether that helps. Tasks are held out from tuning, the analysis was pre-registered, and I logged 11 deviations from my own plan.

Results on 63 test tasks, 3 runs each:

- Claude Sonnet 5.5: +7.9 pp over no skill (95% CI +4.8 to +11.2). The regression-test rate went from 50% to 97%.
- It beats the best-known competing skill pack by +8.4 pp, but that pack was almost never invoked.
- A one-sentence senior persona gets about three quarters of the gain. SeniorGate adds +2.1 pp over it, mostly on real-PR code review.
- The mechanical gates showed no measurable gain on Sonnet.
- Claude Haiku 5.5 (the primary model): small, marginal, and not robust to one of my own sensitivity checks.

Caveats: runs cost about 1.7–1.9× more; I had seen the test criterion names before writing the skills; only 15 of 63 tasks come from real repositories; Claude Code and Claude models only. The Codex and Gemini adapters exist but are not benchmarked.

REPO
