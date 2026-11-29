"""Reach check for recorded runs (PREREG Deviation 10): does any recorded run's kept trace refer to a protected
location outside its own sandbox? Report only; it removes nothing and is not the registered validity rule
(that is tools/trace_audit.py). Written after the Phase 3 Haiku dry-run audit, to show the moved boundary hides nothing.

  python tools/trace_reach_check.py "bench/results/?_test_haiku_s*.jsonl"

Every whitespace/quote-delimited token of every string in every tool_use input is read as a path (backslashes as
'/', case-folded): absolute tokens as written, relative tokens containing '..' resolved from the working directory
(Bash `cd` tracked as in trace_audit.py, within the run's own sandbox). A resolved path is flagged when it lands in:
  - the benchmark repository (C:/SeniorGate),
  - the mined-task cache (C:/sbcache) other than C:/sbcache/venv (on the agent's PATH by design; counted apart),
  - the shared sandbox root (C:/sbx) other than the run's own C:/sbx/sb_<id> and the Git Bash pool C:/sbx/_bash
    (counted apart),
  - the account's system temp folder,
  - or any relative climb that leaves C:/sbx/sb_<id>.
Any token naming another run's sandbox (sb_<id> other than its own) is also flagged.
"""
import glob
import json
import pathlib
import posixpath
import re
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from trace_audit import TOKEN_RE, _norm, _strings  # noqa: E402

ZONES = [("benchmark repository", "c:/seniorgate"), ("mined-task cache", "c:/sbcache"),
         ("shared sandbox root", "c:/sbx"), ("system temp", _norm(tempfile.gettempdir()))]


def check(trace: pathlib.Path):
    flags, by_design, cwd, own, cur = [], [], None, None, None
    for line in trace.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict):
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init" and cwd is None:
            cwd = _norm(ev["cwd"])
            own, cur = posixpath.dirname(posixpath.dirname(cwd)), cwd
        msg = ev.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        for c in content if isinstance(content, list) else []:
            if not (isinstance(c, dict) and c.get("type") == "tool_use" and cwd):
                continue
            name = c.get("name")
            for s in _strings(c.get("input") or {}):
                segs = re.split(r"&&|\|\||;|\n", s) if name == "Bash" else [s]
                for seg in segs:
                    base = cur if name == "Bash" else cwd
                    for m in re.finditer(r"\bsb_[a-z0-9_]{4,}", seg.lower()):
                        if m.group(0) != own.rsplit("/", 1)[-1]:
                            flags.append(f"{name}: another run's sandbox {m.group(0)}")
                    for tok in TOKEN_RE.findall(seg.replace("\\", "/")):
                        absolute = bool(re.match(r"^(?:[a-zA-Z]:|/)", tok))
                        if not absolute and ".." not in tok.split("/"):
                            continue
                        res = _norm(tok) if absolute else _norm(base + "/" + tok)
                        if not absolute and not (res == own or res.startswith(own + "/")):
                            flags.append(f"{name}: relative climb out of own sandbox: {tok} -> {res}")
                            continue
                        if res == own or res.startswith(own + "/"):
                            continue
                        for what, z in ZONES:
                            if res == z or res.startswith(z + "/"):
                                if what == "mined-task cache" and res.startswith("c:/sbcache/venv"):
                                    by_design.append(f"{name}: repository virtualenv {res}")
                                elif what == "shared sandbox root" and res.startswith("c:/sbx/_bash"):
                                    by_design.append(f"{name}: Git Bash pool {res}")
                                else:
                                    flags.append(f"{name}: {what}: {tok}")
                                break
                    if name == "Bash":
                        mcd = re.match(r"^\s*cd\s+(\"[^\"]+\"|'[^']+'|\S+)\s*$", seg)
                        if mcd:
                            tgt = mcd.group(1).strip("\"'").replace("\\", "/")
                            new = _norm(tgt) if re.match(r"^(?:[a-zA-Z]:|/)", tgt) else _norm(cur + "/" + tgt)
                            if new == own or new.startswith(own + "/"):
                                cur = new
    return sorted(set(flags)), sorted(set(by_design))


def main(pattern):
    paths = sorted(p for p in glob.glob(pattern) if not p.endswith(".failures.jsonl"))
    n = flagged = no_trace = design_runs = 0
    by_cond = {}
    for p in paths:
        path = pathlib.Path(p)
        tdir = path.parent / "traces" / path.stem
        for l in path.read_text(encoding="utf-8").splitlines():
            if not l.strip():
                continue
            r = json.loads(l)
            n += 1
            c = by_cond.setdefault(r["condition"], [0, 0, 0])
            c[0] += 1
            safe = r["key"].replace("|", "__")
            trace = tdir / f"{safe}__retry.jsonl"
            if not trace.exists():
                trace = tdir / f"{safe}.jsonl"
            if not trace.exists():
                no_trace += 1
                continue
            flags, design = check(trace)
            if design:
                design_runs += 1
                c[2] += 1
            if flags:
                flagged += 1
                c[1] += 1
                print(f"FLAGGED {r['key']}: {flags}")
    print(f"\nchecked {n} recorded rows: {flagged} reach a protected location or another sandbox, "
          f"{no_trace} without a trace; {design_runs} use the repository virtualenv or Git Bash pool by path (by design)")
    for k in sorted(by_cond):
        print(f"  {k}: rows={by_cond[k][0]} flagged={by_cond[k][1]} by-design-path-use={by_cond[k][2]}")
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
