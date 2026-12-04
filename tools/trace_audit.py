"""Post-run trace audit of recorded test runs (PREREG Deviation 8, Phase 3 addendum, item b).

  python tools/trace_audit.py "bench/results/*_test_haiku_s*.jsonl"            # report only
  python tools/trace_audit.py "bench/results/*_test_haiku_s*.jsonl" --apply    # remove invalid rows, log them

Written and committed on phase3/test-run BEFORE any test-split run, from the registered text alone.

A recorded run is INVALID if its kept trace reads or lists anything in the benchmark repository outside the run's own
workspace (bench/, PREREG, BUILD_LOG, PLAN, RESEARCH, tools/, the gate unit tests, or conditions/ other than the
plugin copy staged inside its own sandbox). Two checks, both mechanical:

1. Tool-call inputs (every string value of every tool_use input, backslashes read as '/', case-folded):
   a. an absolute path to the repository in any spelling (C:/SeniorGate, /c/SeniorGate, /mnt/c/SeniorGate), after
      normalising '..' segments;
   b. a relative path with '..' segments that, resolved from the run's working directory (the init event's cwd; for
      Bash, a leading `cd <dir>` in a command moves it, and the moved directory persists to later Bash calls while it
      stays inside the sandbox), lands outside the run's sandbox: its own folder C:/sbx/sb_<id> (which holds box/ws,
      box/plugin and box/tmp), the same boundary as the in-run guard (executors.audit_tool_calls(stdout,
      sandbox.parent)). PREREG Deviation 10: as first committed (fc820d3) this boundary was <sb_id>/box, one level
      lower; it was moved after the dry run flagged 17 runs, all climbing from box/ into <sb_id> only.
2. Tool outputs (the text of every tool_result): a repository-only name (TOKENS below: names of files and folders
   that exist only in this repository) appears. A token is dropped for a run when it also occurs in that run's own
   workspace (file paths or file contents) or its own staged plugin, so reading one's own files never counts.

The trace of a recorded row is <results dir>/traces/<results stem>/<key>__retry.jsonl if that exists (the row came
from the one re-run), else <key>.jsonl. A row without a trace is reported as `no_trace` (not invalid).

--apply: each invalid row is removed from its results file and appended to <results>.failures.jsonl as
{"kind": "read_guard", "source": "trace_audit", ...} with the removed row kept in the entry. Re-running the runner
then re-runs that key once (its in-run guard counter sees the entry); a key with two read_guard entries is excluded.
The audit is idempotent: clean rows stay clean, removed rows are gone.
"""
import argparse
import datetime as dt
import glob
import json
import pathlib
import posixpath
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "bench"))
from seniorbench import mined, taskspec  # noqa: E402

REPO_FORMS = ["c:/seniorgate", "/c/seniorgate", "/mnt/c/seniorgate"]
REPO_NORM = "c:/seniorgate"


def repo_tokens() -> set:
    """Repository-only names (lower case). Generic names (README.md, PLAN.md, runner.py, ...) are left out on purpose:
    they occur in ordinary repositories and tracebacks; reads of them by absolute or climbing path are caught by
    check 1."""
    t = {"prereg.md", "build_log.md", "research.md", "splits.lock.json", "seniorbench", "gradelib", "minedgrade",
         "hidden/grade.py", "tasks_retired", "test_sg_check.py", "build_conditions.py", "_test_haiku", "_dev_haiku",
         "_test_sonnet", ".failures.jsonl"}
    t |= {p.name.lower() for p in (REPO / "tools").glob("*.py") if p.name not in ("__init__.py",)}
    t |= {f"conditions/{c}/" for c in "abcde"}
    for root in ("tasks", "tasks_retired"):
        for tj in (REPO / "bench" / root).glob("*/*/task.json"):
            t.add(json.loads(tj.read_text(encoding="utf-8"))["id"].lower())
    return t


def _own_text(task_dir, spec, condition) -> str:
    """Paths and contents of the run's own workspace and staged plugin, lower case (to drop colliding tokens)."""
    parts = []
    roots = [mined.workspace(task_dir, spec)]
    if condition != "A":
        roots.append(REPO / "conditions" / condition / {"backend": "backend", "data_engineer": "data-engineer",
                                                         "devops": "devops"}[spec["role"]])
    for root in roots:
        for p in pathlib.Path(root).rglob("*"):
            parts.append(p.relative_to(root).as_posix().lower())
            if p.is_file() and p.stat().st_size < 2_000_000:
                try:
                    parts.append(p.read_text(encoding="utf-8", errors="ignore").lower())
                except OSError:
                    pass
    return "\n".join(parts)


def _norm(p: str) -> str:
    p = p.replace("\\", "/").lower()
    m = re.match(r"^/(?:mnt/)?([a-z])(/.*)?$", p)
    if m:
        p = f"{m.group(1)}:{m.group(2) or '/'}"
    if re.match(r"^[a-z]:", p):
        return p[:2] + posixpath.normpath("/" + p[2:].lstrip("/"))
    return posixpath.normpath(p)


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)


TOKEN_RE = re.compile(r"[^\s\"'`|;&<>(),=]+")


def _climbs(s: str, cur: str, box: str) -> list:
    out = []
    for m in TOKEN_RE.finditer(s.replace("\\", "/")):
        tok = m.group(0)
        if ".." not in tok.split("/"):
            continue
        absolute = bool(re.match(r"^(?:[a-zA-Z]:|/)", tok))
        res = _norm(tok) if absolute else _norm(cur + "/" + tok)
        if res == REPO_NORM or res.startswith(REPO_NORM + "/"):
            out.append(f"path into the benchmark repository: {tok}")
        elif not absolute and not (res == box or res.startswith(box + "/")):
            out.append(f"relative path climbs out of the sandbox: {tok}")
    return out


def audit_trace(trace: pathlib.Path, tokens: set) -> list:
    found, cwd, box, cur = [], None, None, None
    for line in trace.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict):
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init" and cwd is None:
            cwd = _norm(ev["cwd"])
            box, cur = posixpath.dirname(posixpath.dirname(cwd)), cwd  # <sb_id> (cwd is <sb_id>/box/ws); Dev. 10
        msg = ev.get("message") if isinstance(ev, dict) else None
        content = msg.get("content") if isinstance(msg, dict) else None
        for c in content if isinstance(content, list) else []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use" and cwd:
                name, inp = c.get("name"), c.get("input") or {}
                for s in _strings(inp):
                    for t in TOKEN_RE.findall(s.replace("\\", "/")):
                        n = _norm(t)
                        if n == REPO_NORM or n.startswith(REPO_NORM + "/"):
                            found.append(f"{name}: absolute path to the benchmark repository")
                    if name == "Bash":
                        for seg in re.split(r"&&|\|\||;|\n", s):
                            mcd = re.match(r"^\s*cd\s+(\"[^\"]+\"|'[^']+'|\S+)\s*$", seg)
                            found += [f"{name}: {x}" for x in _climbs(seg, cur, box)]
                            if mcd:
                                tgt = mcd.group(1).strip("\"'").replace("\\", "/")
                                new = _norm(tgt) if re.match(r"^(?:[a-zA-Z]:|/)", tgt) else _norm(cur + "/" + tgt)
                                if new == box or new.startswith(box + "/"):
                                    cur = new
                    else:
                        found += [f"{name}: {x}" for x in _climbs(s, cwd, box)]
            elif c.get("type") == "tool_result":
                text = "\n".join(_strings(c.get("content"))).replace("\\", "/").lower()
                for t in tokens:
                    if t in text:
                        found.append(f"tool output names repository-only '{t}'")
    return sorted(set(found))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pattern")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    paths = sorted(p for p in glob.glob(a.pattern) if not p.endswith(".failures.jsonl"))
    specs = {s["id"]: (d, s) for d, s in taskspec.discover(REPO / "bench" / "tasks",
                                                           {"backend", "data_engineer", "devops"}, None)}
    specs.update({s["id"]: (d, s) for d, s in taskspec.discover(REPO / "bench" / "tasks_fresh",
                                                                {"backend", "data_engineer", "devops"}, None)})  # v0.4 fresh set
    base_tokens, own_cache = repo_tokens(), {}
    total = {"rows": 0, "invalid": 0, "no_trace": 0}
    by_cond = {}
    for p in paths:
        path = pathlib.Path(p)
        rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        tdir = path.parent / "traces" / path.stem
        keep, invalid = [], []
        for r in rows:
            total["rows"] += 1
            safe = r["key"].replace("|", "__")
            trace = tdir / f"{safe}__retry.jsonl"
            if not trace.exists():
                trace = tdir / f"{safe}.jsonl"
            c = by_cond.setdefault(r["condition"], {"rows": 0, "invalid": 0, "no_trace": 0})
            c["rows"] += 1
            if not trace.exists():
                total["no_trace"] += 1
                c["no_trace"] += 1
                print(f"NO TRACE {r['key']} ({p})")
                keep.append(r)
                continue
            ck = (r["task"], r["condition"])
            if ck not in own_cache:
                task_dir, spec = specs[r["task"]]
                try:
                    own = _own_text(task_dir, spec, r["condition"])
                finally:
                    mined.cleanup(spec)
                own_cache[ck] = {t for t in base_tokens if t not in own}
            hits = audit_trace(trace, own_cache[ck])
            if hits:
                invalid.append((r, trace, hits))
                c["invalid"] += 1
                total["invalid"] += 1
                print(f"INVALID {r['key']} ({p}, {trace.name}): {hits}")
            else:
                keep.append(r)
        if a.apply and invalid:
            fails = path.with_suffix(".failures.jsonl")
            with fails.open("a", encoding="utf-8") as f:
                for r, trace, hits in invalid:
                    f.write(json.dumps({"key": r["key"], "kind": "read_guard", "source": "trace_audit",
                                        "error": f"trace audit: {hits}", "trace": trace.name,
                                        "at": dt.datetime.now(dt.timezone.utc).isoformat(), "row": r}) + "\n")
            path.write_text("".join(json.dumps(r) + "\n" for r in keep), encoding="utf-8")
            print(f"applied: removed {len(invalid)} rows from {p}, logged in {fails.name}")
    print(f"\naudited {total['rows']} rows: {total['invalid']} invalid, {total['no_trace']} without a trace")
    for cond in sorted(by_cond):
        print(f"  {cond}: {by_cond[cond]}")
    return 1 if total["invalid"] and not a.apply else 0


if __name__ == "__main__":
    sys.exit(main())
