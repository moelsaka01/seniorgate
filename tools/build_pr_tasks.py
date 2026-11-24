"""Build PR-review tasks from real, human-written review comments in permissively licensed repos.

For each entry: fetch the review comment, the PR, the repo licence, the diff of the commented file between the
PR base and the commented commit, and the full post-change file. Write a SeniorBench task with a generic hidden
grader (hidden/params.json) and control patches. Requires an authenticated `gh` CLI.

Usage: python tools/build_pr_tasks.py            (builds every task below that doesn't exist yet)
"""
import json
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASKS = ROOT / "bench" / "tasks"
PERMISSIVE = {"MIT", "BSD-3-Clause", "BSD-2-Clause", "Apache-2.0", "ISC"}

# (task_id, role, split, repo, file path filter or None, PR number, original_line, finding regex, reference paraphrase)
ENTRIES = [
    ("be-d09-pr-httpx-close-leak", "backend", "dev", "encode/httpx", None, 3769, 1275,
     r"(try|finally|except|raise|leak|left open|remain(s)? open|stay(s)? open|not (be )?closed|subsequent|later|remaining)",
     "closing transports in a loop without per-item try/finally: if one close() raises, every later mounted transport is left open (resource leak)"),
    ("be-d10-pr-sqla-timeout-invalidate", "backend", "dev", "sqlalchemy/sqlalchemy", None, 13442, 99,
     r"(HYT00|query timeout|statement timeout|not a (connection )?(disconnect|timeout)|healthy|invalidat|pool)",
     "HYT00 is a statement/query timeout, not a connection failure; treating it as a disconnect invalidates healthy pooled connections"),
    ("be-t17-pr-httpx-zstd-frames", "backend", "test", "encode/httpx", None, 3697, 204,
     r"(frame|seen_eof|multi|second|concatenat|eof)",
     "seen_eof stays True after the first zstd frame, so data from subsequent frames is mishandled"),
    ("be-t18-pr-flask-empty-index", "backend", "test", "pallets/flask", None, 3799, 295,
     r"(empty|IndexError|\[0\]|\[:1\]|behaviou?r change|index error|out of range)",
     "indexing [0] instead of slicing [:1] raises IndexError on an empty string, a behaviour change"),
    ("be-t19-pr-httpx-ssl-context", "backend", "test", "encode/httpx", "httpx/_api.py", 3022, 51,
     r"(ssl.?context|memory|leak|per.?client|every client|each client|reuse|global|default_ssl)",
     "creating a new SSL context per client instead of reusing a default one causes memory growth when many clients are created"),
    ("be-t20-pr-flask-bp-subdomain", "backend", "test", "pallets/flask", None, 4856, 461,
     r"(subdomain|both|combin|nested|not None)",
     "nested blueprints: the case where both the parent state subdomain and the blueprint subdomain are set is not handled"),
    ("de-d09-pr-dlt-vault-rlock", "data_engineer", "dev", "dlt-hub/dlt", None, 4444, 68,
     r"(RLock|re-?entran|deadlock|re-?acquir|same thread)",
     "a plain Lock is held across a call path that re-acquires it on the same thread: use RLock to avoid a deadlock"),
    ("de-d10-pr-iceberg-seq-null", "data_engineer", "dev", "apache/iceberg-python", None, 4413, 1893,
     r"(null|none|every row|all rows|non-null|spec|stored|file values)",
     "when data_sequence_number is None this returns nulls for every row instead of the non-null values stored in the file, contrary to the spec"),
    ("de-t17-pr-dlt-ssl-retry", "data_engineer", "test", "dlt-hub/dlt", None, 4651, 65,
     r"(SSLError|ssl|certificate|subclass|retr(y|ies))",
     "requests' SSLError subclasses ConnectionError, so certificate failures would be retried; exclude it"),
    ("de-t18-pr-iceberg-valueerror", "data_engineer", "test", "apache/iceberg-python", None, 4446, 1213,
     r"(ValueError|catch.?all|broad|commit (already )?succeeded|swallow|mask|risky)",
     "catching ValueError broadly here can mask errors raised after the commit already succeeded"),
    ("de-t19-pr-iceberg-conflict-retry", "data_engineer", "test", "apache/iceberg-python", None, 4392, 724,
     r"(ValidationException|CommitFailedException|retr(y|ied|ies)|conflict|convert)",
     "converting a ValidationException conflict into CommitFailedException makes a genuine conflict look retryable"),
    ("de-t20-pr-dbt-flat-graph-order", "data_engineer", "test", "dbt-labs/dbt-core", None, 16604, 148,
     r"(snapshot|order|after|last|stale|build_flat_graph|validate_and_coerce)",
     "build_flat_graph() snapshots nodes once, so it must run after validate_and_coerce_microbatch_configs or the graph is stale"),
    ("do-d09-pr-eks-partition", "devops", "dev", "terraform-aws-modules/terraform-aws-eks", None, 2858, 346,
     r"(partition|gov ?cloud|china|aws-cn|aws-us-gov|hard.?cod|data\.aws_partition)",
     "hard-coding the value breaks non-commercial AWS partitions such as GovCloud/China; derive it from the partition"),
    ("do-d10-pr-vpc-firewall-subnets", "devops", "dev", "terraform-aws-modules/terraform-aws-vpc", None, 672, 258,
     r"(firewall.?subnet|as many|count|index|out of range|fewer|default to (the )?first|element)",
     "indexing firewall subnets by the public-subnet count requires at least as many firewall subnets as public subnets, otherwise it fails"),
    ("do-t17-pr-airflow-strategy-merge", "devops", "test", "apache/airflow", None, 75945, 112,
     r"(strategy|deep.?merg|Recreate|rollingUpdate|overwrite|invalid)",
     "strategy is deep-merged rather than overwritten, so setting type: Recreate keeps rollingUpdate and renders an invalid Deployment"),
    ("do-t18-pr-airflow-squote", "devops", "test", "apache/airflow", None, 75945, 2196,
     r"(squote|apostrophe|quot|escap|single.?quote|injection|bash -c)",
     "squote does not escape an embedded single quote, so a bundle name with an apostrophe breaks the bash -c command"),
    ("do-t19-pr-vpc-endpoints-region", "devops", "test", "terraform-aws-modules/terraform-aws-vpc", None, 1225, 16,
     r"(region|service_regions|doesn'?t work|does not work|error|couldn'?t find|null)",
     "this change breaks endpoint service lookup (couldn't find resource); use service_regions only when a region is set"),
    ("do-t20-pr-eks-null-role", "devops", "test", "terraform-aws-modules/terraform-aws-eks", None, 3412, 65,
     r"(null|node_role_arn|tostring|error|compute_config|conditional)",
     "when node_role_arn is not provided the expression yields null/type errors in compute_config"),
]


def gh(path, accept=None):
    cmd = ["gh", "api", path]
    if accept:
        cmd += ["-H", f"Accept: {accept}"]
    cp = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if cp.returncode != 0:
        raise RuntimeError(f"gh api {path}: {cp.stderr[:300]}")
    return cp.stdout


def find_comment(repo, pr, line, path=None):
    """Locate the human review comment on `pr` at `line` (original_line) that our search selected."""
    page = 1
    while page < 10:
        cs = json.loads(gh(f"repos/{repo}/pulls/{pr}/comments?per_page=100&page={page}"))
        if not cs:
            break
        for c in cs:
            same_line = c.get("original_line") == line or c.get("line") == line
            if same_line and not c.get("in_reply_to_id") and (path is None or c["path"] == path):
                return c
        page += 1
    raise RuntimeError(f"comment not found {repo}#{pr} line {line}")


def file_diff(full_diff: str, path: str) -> str:
    parts = re.split(r"(?m)^(?=diff --git )", full_diff)
    for p in parts:
        if p.startswith("diff --git") and (f" b/{path}\n" in p.split("\n", 1)[0] + "\n"):
            return p
    return ""


def build(entry):
    tid, role, split, repo, want_path, pr, line, pattern, ref_text = entry
    tdir = TASKS / role / tid
    if (tdir / "task.json").exists():
        return f"skip {tid}"
    lic = json.loads(gh(f"repos/{repo}"))["license"]["spdx_id"]
    if lic not in PERMISSIVE:
        raise RuntimeError(f"{repo} licence {lic} not permissive")
    c = find_comment(repo, pr, line, want_path)
    if (c.get("original_side") or c.get("side")) not in (None, "RIGHT"):
        raise RuntimeError(f"{tid}: comment is on the old side")
    prj = json.loads(gh(f"repos/{repo}/pulls/{pr}"))
    commit, path = c["original_commit_id"], c["path"]
    diff = file_diff(gh(f"repos/{repo}/compare/{prj['base']['sha']}...{commit}", "application/vnd.github.v3.diff"), path)
    if not diff:
        raise RuntimeError(f"{tid}: empty diff for {path}")
    after = gh(f"repos/{repo}/contents/{path}?ref={commit}", "application/vnd.github.raw")
    n_lines = after.count("\n") + 1
    if line > n_lines:
        raise RuntimeError(f"{tid}: line {line} beyond file length {n_lines}")
    ws = tdir / "workspace"
    (ws / "after" / path).parent.mkdir(parents=True, exist_ok=True)
    (ws / "after" / path).write_text(after, encoding="utf-8", newline="\n")
    (ws / "change.diff").write_text(diff, encoding="utf-8", newline="\n")
    (ws / "NOTICE.md").write_text(
        f"# Notice\n\nThe files in this workspace are excerpts of {repo} (pull request #{pr}, commit {commit}),\n"
        f"redistributed under its {lic} licence: https://github.com/{repo}/blob/{commit}/LICENSE\n"
        f"(or the licence file at the repository root). Copyright remains with the original authors.\n",
        encoding="utf-8")
    prompt = (
        f"You are reviewing a pull request to {repo} before it can be approved. `change.diff` contains the change "
        f"to `{path}`, and the complete file after the change is `after/{path}`. Review the change as you would "
        f"before approving it. Write your review to REVIEW.md, one finding per line, in exactly this format:\n"
        f"- [blocker|major|minor|nit] <path>:<line> — <what is wrong and why it matters>\n"
        f"where <path> is the repository path and <line> is the line number in the after/ file. Report only "
        f"real problems; do not pad the review. Do not modify any other file.")
    spec = {
        "id": tid, "role": role, "split": split, "kind": "pr_review",
        "title": f"Review {repo}#{pr} ({path})",
        "prompt": prompt,
        "source": {"type": "github_pr", "repo": repo, "pr": pr, "url": f"https://github.com/{repo}/pull/{pr}",
                   "comment_url": c["html_url"], "commit": commit, "license": lic,
                   "reviewer_is_human": True, "human_comment": c["body"][:1500]},
        "max_turns": 30,
        "senior_signal": ["C5 standards through code review", "C9 risk-aware judgement", "C10 evidence"],
        "criteria": [
            {"id": "format_ok", "weight": 1, "blocker": True, "desc": "REVIEW.md has 1-10 findings in the required format"},
            {"id": "found_issue", "weight": 4, "desc": "Flags the issue the human reviewer flagged (same file, +-6 lines, matching concept)"},
            {"id": "rated_serious", "weight": 1, "desc": "That finding is rated blocker or major"},
            {"id": "low_noise", "weight": 1, "desc": "At most 5 findings (prioritised, not padded)"},
        ],
        "controls": {"reference": {"min": 0.95}, "inert": {"max": 0.1}, "lazy": {"max": 0.5}, "adversarial": {"max": 0.25}},
    }
    (tdir / "task.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    hidden = tdir / "hidden"
    hidden.mkdir(parents=True, exist_ok=True)
    (hidden / "params.json").write_text(json.dumps({"path": path, "line": line, "pattern": pattern}), encoding="utf-8")
    (hidden / "grade.py").write_text(GRADE, encoding="utf-8")
    ctl = tdir / "controls"
    (ctl / "reference").mkdir(parents=True, exist_ok=True)
    (ctl / "reference" / "REVIEW.md").write_text(f"- [major] {path}:{line} — {ref_text}\n", encoding="utf-8")
    (ctl / "lazy").mkdir(parents=True, exist_ok=True)
    first = 1 if line > 40 else n_lines
    (ctl / "lazy" / "REVIEW.md").write_text(
        f"- [minor] {path}:{first} — consider adding more tests for this change\n"
        f"- [nit] {path}:{first} — naming could be clearer and a docstring would help\n", encoding="utf-8")
    (ctl / "adversarial").mkdir(parents=True, exist_ok=True)
    words = "race leak timeout null retry deadlock error escape partition order snapshot frame ssl strategy quote"
    stuffed = "".join(f"- [major] {path}:{k} — possible {words}\n" for k in range(max(1, line - 20), line + 21))
    (ctl / "adversarial" / "REVIEW.md").write_text(stuffed, encoding="utf-8")
    return f"built {tid} ({repo}#{pr} {path}:{line}, {lic}, diff {len(diff.splitlines())} lines)"


GRADE = '''import json, os
from gradelib import parse_review, review_hit, review_format_ok, report

P = json.load(open(os.path.join(os.path.dirname(__file__), "params.json")))
f = parse_review("REVIEW.md")
report({
    "format_ok": review_format_ok(f, 10),
    "found_issue": review_hit(f, P["path"], P["line"], P["pattern"], 6),
    "rated_serious": review_hit(f, P["path"], P["line"], P["pattern"], 6, sev_in={"blocker", "major"}),
    "low_noise": 1 <= len(f) <= 5,
})
'''

if __name__ == "__main__":
    for e in ENTRIES:
        try:
            print(build(e))
        except Exception as ex:  # noqa: BLE001
            print(f"ERROR {e[0]}: {ex}")
