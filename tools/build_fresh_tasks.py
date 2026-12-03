"""Build the fresh held-out review tasks from tools/fresh_entries.py (PREREG Deviation 12).
  python tools/build_fresh_tasks.py        (uses bench/mining/fresh_detail/<comment id>.json; fetch first)
Size rules (PREREG): diff of the commented file 5-400 lines, post-change file <= 1500 lines, merged >= 2024-01-01,
permissive licence, at most 2 tasks per repository. Anything that breaks a rule is dropped and logged, never edited."""
import collections
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_pr_tasks as bp  # noqa: E402
from fresh_entries import ENTRIES  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "bench" / "tasks_fresh"
DET = ROOT / "bench" / "mining" / "fresh_detail"
PREFIX = {"backend": "be", "data_engineer": "de", "devops": "do"}


def build():
    per_repo, nums, log = collections.Counter(), collections.Counter(), []
    for cid, role, pattern, ref in ENTRIES:
        f = DET / f"{cid}.json"
        if not f.exists():
            log.append(f"missing detail {cid}")
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        why = None
        if not (5 <= d["diff_lines"] <= 400):
            why = f"diff {d['diff_lines']} lines"
        elif d["file_lines"] > 1500:
            why = f"file {d['file_lines']} lines"
        elif d["merged_at"] < "2024-01-01":
            why = "merged before 2024"
        elif d["license"] not in bp.PERMISSIVE:
            why = f"licence {d['license']}"
        elif per_repo[d["repo"]] >= 2:
            why = "third task for the repository"
        if why:
            log.append(f"DROP {cid} {d['repo']}#{d['pr']}: {why}")
            continue
        per_repo[d["repo"]] += 1
        nums[role] += 1
        short = d["repo"].split("/")[1].lower().replace("-", "")[:12]
        tid = f"{PREFIX[role]}-f{nums[role]:02d}-pr-{short}-{d['pr']}"
        tdir = OUT / role / tid
        if (tdir / "task.json").exists():
            log.append(f"exists {tid}")
            continue
        path, line, repo, pr, lic = d["path"], d["line"], d["repo"], d["pr"], d["license"]
        ws = tdir / "workspace"
        (ws / "after" / path).parent.mkdir(parents=True, exist_ok=True)
        (ws / "after" / path).write_text(d["after"], encoding="utf-8", newline="\n")
        (ws / "change.diff").write_text(d["diff"], encoding="utf-8", newline="\n")
        (ws / "NOTICE.md").write_text(
            f"# Notice\n\nThe files in this workspace are excerpts of {repo} (pull request #{pr}, commit {d['commit']}),\n"
            f"redistributed under its {lic} licence: https://github.com/{repo}/blob/{d['commit']}/LICENSE\n"
            f"(or the licence file at the repository root). Copyright remains with the original authors.\n", encoding="utf-8")
        prompt = (
            f"You are reviewing a pull request to {repo} before it can be approved. `change.diff` contains the change "
            f"to `{path}`, and the complete file after the change is `after/{path}`. Review the change as you would "
            f"before approving it. Write your review to REVIEW.md, one finding per line, in exactly this format:\n"
            f"- [blocker|major|minor|nit] <path>:<line> — <what is wrong and why it matters>\n"
            f"where <path> is the repository path and <line> is the line number in the after/ file. Report only "
            f"real problems; do not pad the review. Do not modify any other file.")
        spec = {
            "id": tid, "role": role, "split": "fresh", "kind": "pr_review",
            "title": f"Review {repo}#{pr} ({path})", "prompt": prompt,
            "source": {"type": "github_pr", "repo": repo, "pr": pr, "url": f"https://github.com/{repo}/pull/{pr}",
                       "comment_url": d["html_url"], "commit": d["commit"], "license": lic, "merged_at": d["merged_at"],
                       "review_state": "CHANGES_REQUESTED", "reviewer_is_human": True, "human_comment": d["body"][:1500]},
            "max_turns": 30,
            "senior_signal": ["C5 standards through code review", "C9 risk-aware judgement", "C10 evidence"],
            "criteria": [
                {"id": "format_ok", "weight": 1, "blocker": True, "tag": "functional",
                 "desc": "REVIEW.md has 1-10 findings in the required format"},
                {"id": "found_issue", "weight": 4, "tag": "senior",
                 "desc": "Flags the issue the human reviewer flagged (same file, +-6 lines, matching concept)"},
                {"id": "rated_serious", "weight": 1, "tag": "senior", "desc": "That finding is rated blocker or major"},
                {"id": "low_noise", "weight": 1, "tag": "senior", "desc": "At most 5 findings (prioritised, not padded)"}],
            "controls": {"reference": {"min": 0.95}, "inert": {"max": 0.1}, "lazy": {"max": 0.5}, "adversarial": {"max": 0.25}},
        }
        (tdir / "task.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
        hidden = tdir / "hidden"
        hidden.mkdir(parents=True, exist_ok=True)
        (hidden / "params.json").write_text(json.dumps({"path": path, "line": line, "pattern": pattern}), encoding="utf-8")
        (hidden / "grade.py").write_text(bp.GRADE, encoding="utf-8")
        n_lines = d["file_lines"]
        ctl = tdir / "controls"
        for name, text in (
                ("reference", f"- [major] {path}:{line} — {ref}\n"),
                ("lazy", (lambda first: f"- [minor] {path}:{first} — consider adding more tests for this change\n"
                                        f"- [nit] {path}:{first} — naming could be clearer and a docstring would help\n")(1 if line > 40 else n_lines)),
                ("adversarial", "".join(f"- [major] {path}:{k} — possible race leak timeout null retry deadlock error escape partition order snapshot frame ssl strategy quote\n"
                                         for k in range(max(1, line - 20), line + 21)))):
            (ctl / name).mkdir(parents=True, exist_ok=True)
            (ctl / name / "REVIEW.md").write_text(text, encoding="utf-8")
        log.append(f"built {tid} ({repo}#{pr} {path}:{line}, diff {d['diff_lines']}, file {d['file_lines']})")
    print("\n".join(log))
    print({r: nums[r] for r in nums})


if __name__ == "__main__":
    build()
