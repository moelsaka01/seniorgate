"""Task specification loading and validation.

task.json fields:
  id            unique, e.g. "be-d01-orders-n-plus-one"
  role          backend | data_engineer | devops
  split         dev | test
  kind          seeded_defect | pr_review | change_request
  title         short human title
  prompt        exactly what the agent receives (a ticket; never names hidden criteria)
  source        {"type": "original"} or {"type": "github_pr", "repo", "pr", "url", "license", "comment_url"}
  max_turns     agent turn budget (same for every condition)
  criteria      list of {id, weight, blocker?, type?, desc}; type defaults to "grader" (hidden/grade.py),
                or "builtin:visible_tests" / "builtin:regression_test"
  controls      bounds every control patch must satisfy, e.g.
                {"reference": {"min": 0.95}, "inert": {"max": 0.25}, "lazy": {"max": 0.7}, "adversarial": {"max": 0.25}}
  senior_signal which ladder behaviours (PLAN/RESEARCH ids C1..C11) the hidden criteria operationalise
"""
import json
import pathlib

ROLES = {"backend", "data_engineer", "devops"}
SPLITS = {"dev", "test", "fresh"}
KINDS = {"seeded_defect", "pr_review", "change_request", "mined_pr"}  # mined_pr: PREREG Deviation 6
REQUIRED_CONTROLS = {"reference", "inert", "lazy", "adversarial"}


class TaskError(ValueError):
    pass


def load(task_dir) -> dict:
    task_dir = pathlib.Path(task_dir)
    spec = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
    validate(spec, task_dir)
    return spec


def validate(spec: dict, task_dir: pathlib.Path):
    def need(cond, msg):
        if not cond:
            raise TaskError(f"{task_dir.name}: {msg}")

    for k in ("id", "role", "split", "kind", "title", "prompt", "source", "max_turns", "criteria", "controls"):
        need(k in spec, f"missing field {k}")
    need(spec["id"] == task_dir.name, "id must equal directory name")
    need(spec["role"] in ROLES, "bad role")
    need(spec["split"] in SPLITS, "bad split")
    need(spec["kind"] in KINDS, "bad kind")
    need(isinstance(spec["criteria"], list) and spec["criteria"], "criteria empty")
    ids = [c["id"] for c in spec["criteria"]]
    need(len(ids) == len(set(ids)), "duplicate criterion id")
    need(any(c.get("blocker") for c in spec["criteria"]), "at least one blocker required")
    need(any(not c.get("blocker") for c in spec["criteria"]), "at least one non-blocker (senior) criterion required")
    need(REQUIRED_CONTROLS <= set(spec["controls"]), f"controls must include {sorted(REQUIRED_CONTROLS)}")
    # PREREG Deviation 7: primary metric = senior-criteria pass rate. Test tasks were tagged at the freeze; dev tasks
    # were tagged by the same rule in Phase 2 (BUILD_LOG), so the rule now holds for both splits.
    if True:
        for c in spec["criteria"]:
            need(c.get("tag") in ("senior", "functional"), f"criterion {c['id']} needs tag senior|functional")
            need((c["tag"] == "functional") == bool(c.get("blocker")), f"criterion {c['id']}: tag must follow blocker")
    if spec["kind"] == "mined_pr":
        for k in ("repo", "pr", "url", "license", "parent", "review_commit", "final_commit"):
            need(k in spec["source"], f"source.{k} missing")
        need((task_dir / "hidden" / "grade.json").is_file(), "hidden/grade.json missing")
    else:
        need((task_dir / "workspace").is_dir(), "workspace/ missing")
    need((task_dir / "hidden" / "grade.py").is_file(), "hidden/grade.py missing")
    for name in ("reference", "lazy", "adversarial"):
        need((task_dir / "controls" / name).is_dir(), f"controls/{name}/ missing")
    if spec["source"].get("type") == "github_pr":
        for k in ("repo", "pr", "url", "license"):
            need(k in spec["source"], f"source.{k} missing")


def discover(tasks_root, roles=None, split=None):
    tasks_root = pathlib.Path(tasks_root)
    out = []
    for tj in sorted(tasks_root.glob("*/*/task.json")):
        spec = load(tj.parent)
        if roles and spec["role"] not in roles:
            continue
        if split and spec["split"] != split:
            continue
        out.append((tj.parent, spec))
    return out
