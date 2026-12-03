"""Fetch the material for chosen fresh-set comments (PREREG Deviation 12): comment, file diff, post-change file.
  python tools/fresh_fetch.py COMMENT_ID...     -> bench/mining/fresh_detail/<id>.json ; prints size checks + context
"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mine_fresh import gh, MINING  # noqa: E402

D = MINING / "fresh_detail"
D.mkdir(exist_ok=True)
cands = {}
for l in (MINING / "fresh_candidates.jsonl").read_text(encoding="utf-8").splitlines():
    r = json.loads(l)
    for c in r.get("comments", []):
        cands[c["id"]] = r


def file_diff(full: str, path: str) -> str:
    for p in re.split(r"(?m)^(?=diff --git )", full):
        if p.startswith("diff --git") and p.split("\n", 1)[0].endswith(f" b/{path}"):
            return p
    return ""


def fetch(cid, show=True):
    r = cands[cid]
    c = next(x for x in r["comments"] if x["id"] == cid)
    full = json.loads(gh(f"repos/{r['repo']}/pulls/comments/{cid}"))
    path, commit, line = full["path"], full["original_commit_id"], full.get("original_line") or full.get("line")
    prj = json.loads(gh(f"repos/{r['repo']}/pulls/{r['pr']}"))
    diff = file_diff(gh(f"repos/{r['repo']}/compare/{prj['base']['sha']}...{commit}", "application/vnd.github.v3.diff"), path)
    after = gh(f"repos/{r['repo']}/contents/{path}?ref={commit}", "application/vnd.github.raw")
    rec = {"id": cid, "repo": r["repo"], "pr": r["pr"], "role": r["role"], "license": r["license"], "path": path,
           "line": line, "commit": commit, "merged_at": r["merged_at"], "reviewer": r["reviewer"], "body": full["body"],
           "html_url": full["html_url"], "review_id": r["review_id"], "author": r["author"],
           "diff": diff, "after": after, "diff_lines": len(diff.splitlines()), "file_lines": after.count("\n") + 1}
    (D / f"{cid}.json").write_text(json.dumps(rec), encoding="utf-8")
    if show:
        lines = after.split("\n")
        print(f"=== {cid} {r['repo']}#{r['pr']} {path}:{line} diff={rec['diff_lines']} file={rec['file_lines']} merged={r['merged_at'][:10]}")
        print("COMMENT:", " ".join(full["body"].split())[:600])
        if "--ctx" in sys.argv:
            for i in range(max(0, line - 6), min(len(lines), line + 5)):
                print(f"{i+1:5d}| {lines[i][:150]}")
    return rec


if __name__ == "__main__":
    for a in sys.argv[1:]:
        try:
            fetch(int(a)) if a != '--ctx' else None
        except Exception as e:  # noqa: BLE001
            print("ERR", a, e)
