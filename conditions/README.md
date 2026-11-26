# Benchmark conditions (generated; do not edit by hand)

One Claude Code plugin per role per condition, loaded with `--plugin-dir conditions/<X>/<role>` (PREREG §2, Deviation 8).

| Dir | Condition | Built from |
|---|---|---|
| `B/` | Best competitor | alirezarezvani/claude-skills @ `ea7b5ab8da93bbba8880152d9ccb8c9979f12252` (MIT, `B/LICENSE`), `engineering-team/skills/senior-<role>` byte-identical; only `.claude-plugin/plugin.json` is added |
| `C/` | SeniorGate | `seniorgate/` (core + role skill, `checks/`, `hooks/`) |
| `D/` | Persona only | C's skill names and descriptions; the body is the PREREG persona sentence |
| `E/` | SeniorGate without gates | C minus `checks/`, `hooks/` and the gate-marked sentences (everything else byte-identical, asserted) |

Rebuild C–E with `python tools/build_conditions.py`; `--check` verifies they are current.
