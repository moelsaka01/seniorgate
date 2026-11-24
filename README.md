# SeniorGate + SeniorBench

**SeniorGate** (planned) is an open-source, model-agnostic skill pack meant to make coding agents work at senior level, role by role. **SeniorBench** is the pre-registered, rule-first benchmark that has to prove it.

**Status:** Phase 1. The benchmark harness and pre-registration exist; no skill content exists yet, by design.

| File | What it is |
|---|---|
| [RESEARCH.md](RESEARCH.md) | Competitors, career ladders, evidence, portability, free compute, market, plus measured results (§9) |
| [PLAN.md](PLAN.md) | Architecture, roles in waves, per-role quality gate, tiered benchmark, schedule |
| [PREREG.md](PREREG.md) | Pre-registration: conditions A–E, grader, judges, human audit, analysis, deviations |
| [BUILD_LOG.md](BUILD_LOG.md) | What was built, in what order, and what went wrong |

## Run the benchmark harness

You need Python 3.12 (standard library only) and the Claude Code CLI. Run everything from `bench/`:

```powershell
python -m seniorbench.controls --split dev
```

```powershell
python -m seniorbench.runner --split dev --condition A --model sonnet --results results/A_dev.jsonl --limit 10
```

```powershell
python -m seniorbench.report results/A_dev.jsonl
```

How the runner behaves:
- `controls` proves every grader against its reference, inert, lazy and adversarial patches.
- The runner can be resumed. Re-running skips finished runs.
- On a plan usage limit, the runner stops (exit 3) and records nothing for that call.
- The test split is refused unless the split lock verifies and you pass `--confirm-test-run`.
