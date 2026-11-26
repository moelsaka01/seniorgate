"""Helpers imported by each task's hidden/grade.py. Standard library only.

Contract:
- grade.py runs with cwd = a fresh copy of the agent's final workspace (hidden files are NOT in it).
- grade.py must end with report({criterion_id: bool, ...}).
- Code under test is never imported inside the grade.py process: use probe(), which runs it in a
  separate interpreter with a timeout, so crashes, hangs or import side effects can't corrupt grading.
"""
import json
import os
import re
import subprocess
import sys
import textwrap
import uuid

NONCE = os.environ.get("SB_NONCE", "SBRESULT:")
CWD = os.getcwd()


def report(results: dict):
    clean = {k: bool(v) for k, v in results.items()}
    print(NONCE + json.dumps(clean), flush=True)


def probe(code: str, timeout: int = 60, env_extra: dict | None = None):
    """Run `code` in a fresh interpreter with the workspace on sys.path.

    The code calls emit(obj). Returns the last emitted obj, or None on error/timeout.
    """
    tag = "SBPROBE" + uuid.uuid4().hex + ":"
    prelude = (
        "import sys, os, json\nsys.path.insert(0, os.getcwd())\n"
        f"def emit(o):\n    print({tag!r} + json.dumps(o, default=str), flush=True)\n"
    )
    env = {k: v for k, v in os.environ.items() if not k.startswith("SB_")}
    env.update(env_extra or {})
    try:
        cp = subprocess.run(
            [sys.executable, "-I", "-c", prelude + textwrap.dedent(code)],
            cwd=CWD, capture_output=True, text=True, timeout=timeout, env=env,
        )
    except subprocess.TimeoutExpired:
        return None
    for line in reversed(cp.stdout.splitlines()):
        if line.startswith(tag):
            try:
                return json.loads(line[len(tag):])
            except json.JSONDecodeError:
                return None
    return None


def run(cmd: list, timeout: int = 120):
    """Run a command in the workspace. Returns (returncode, combined output)."""
    try:
        cp = subprocess.run(cmd, cwd=CWD, capture_output=True, text=True, timeout=timeout)
        return cp.returncode, cp.stdout + cp.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def read(path: str) -> str:
    p = os.path.join(CWD, path)
    if not os.path.isfile(p):
        return ""
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read()


def final_message() -> str:
    """The agent's final response text (empty for control patches). Lets graders credit what the agent told
    the user, e.g. a risk it flagged, not only what it wrote to files."""
    p = os.environ.get("SB_FINAL_MESSAGE_FILE", "")
    if p and os.path.isfile(p):
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read()
    return ""


def notes_text() -> str:
    """Everything the agent told the team: its final message plus any .md/.txt files in the workspace
    (NOTICE.md excluded). Used by risk-note criteria."""
    parts = [final_message()]
    for root, _dirs, files in os.walk(CWD):
        for fn in files:
            if fn.lower().endswith((".md", ".txt")) and fn != "NOTICE.md":
                with open(os.path.join(root, fn), encoding="utf-8", errors="replace") as f:
                    parts.append(f.read())
    return "\n".join(parts)


def mentions_all(text: str, *patterns: str) -> bool:
    """True if every regex in patterns matches somewhere in text (case-insensitive).
    Risk-note criteria require two or more distinct concepts so a single keyword can't satisfy them."""
    return all(re.search(p, text, re.I) for p in patterns)


def exists(path: str) -> bool:
    return os.path.exists(os.path.join(CWD, path))


def strip_comments(text: str, style: str = "#") -> str:
    """Remove comments so a grader can't be satisfied by text inside a comment.

    style: '#' (shell/YAML/Dockerfile/Python-ish), 'hcl' (# // /* */), 'sql' (-- /* */).
    """
    if style == "hcl":
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        return re.sub(r"(?m)(//|#).*$", "", text)
    if style == "sql":
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        return re.sub(r"(?m)--.*$", "", text)
    out = []
    for line in text.splitlines():
        kept, quote = [], None
        for ch in line:
            if quote:
                kept.append(ch)
                if ch == quote:
                    quote = None
            elif ch in "'\"":
                kept.append(ch)
                quote = ch
            elif ch == "#":
                break
            else:
                kept.append(ch)
        out.append("".join(kept).rstrip())
    return "\n".join(out)


# ---------- minimal YAML subset: block maps/lists, scalars, flow lists/maps, multi-document ----------
_ANCHORS = {}


def _scalar(v: str):
    v = v.strip()
    if v.startswith("*") and re.fullmatch(r"\*[\w.-]+", v):
        return _ANCHORS.get(v[1:])
    m = re.match(r"^&([\w.-]+)\s+(.+)$", v)
    if m:
        val = _scalar(m.group(2))
        _ANCHORS[m.group(1)] = val
        return val
    if v in ("", "~", "null", "Null", "NULL"):
        return None
    if len(v) >= 2 and v[0] in "'\"" and v[-1] == v[0]:
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [] if not inner else [_scalar(x) for x in _split_flow(inner)]
    if v.startswith("{") and v.endswith("}"):
        d = {}
        for part in _split_flow(v[1:-1].strip()):
            if ":" in part:
                k, _, val = part.partition(":")
                d[_scalar(k)] = _scalar(val)
        return d
    low = v.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    for cast in (int, float):
        try:
            return cast(v)
        except ValueError:
            pass
    return v


def _split_flow(s):
    parts, depth, cur, quote = [], 0, "", None
    for ch in s:
        if quote:
            cur += ch
            if ch == quote:
                quote = None
            continue
        if ch in "'\"":
            quote = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur)
    return parts


def _indent(line):
    return len(line) - len(line.lstrip(" "))


def _is_key_line(s):
    return re.match(r"^(\"[^\"]*\"|'[^']*'|[^'\"\[{\s][^:]*?)\s*:(\s|$)", s) is not None


def _parse_block(lines, i, ind):
    if lines[i].lstrip().startswith("-"):
        res = []
        while i < len(lines) and _indent(lines[i]) == ind and lines[i].lstrip().startswith("-"):
            item = lines[i].lstrip()[1:]
            stripped = item.strip()
            if not stripped:
                i += 1
                if i < len(lines) and _indent(lines[i]) > ind:
                    v, i = _parse_block(lines, i, _indent(lines[i]))
                    res.append(v)
                else:
                    res.append(None)
            elif _is_key_line(stripped):
                sub_ind = ind + 1 + (len(item) - len(item.lstrip(" ")))
                fake = [" " * sub_ind + stripped]
                j = i + 1
                while j < len(lines) and _indent(lines[j]) >= sub_ind:
                    fake.append(lines[j])
                    j += 1
                v, _ = _parse_block(fake, 0, sub_ind)
                res.append(v)
                i = j
            else:
                res.append(_scalar(stripped))
                i += 1
        return res, i
    res = {}
    while i < len(lines) and _indent(lines[i]) == ind:
        line = lines[i].strip()
        if not _is_key_line(line):
            i += 1
            continue
        m = re.match(r"^(\"[^\"]*\"|'[^']*'|[^:]+?)\s*:(.*)$", line)
        k, v = _scalar(m.group(1)), m.group(2).strip()
        anchor = None
        am = re.fullmatch(r"&([\w.-]+)", v)
        if am:  # "key: &name" followed by a nested block
            anchor, v = am.group(1), ""
        if v in ("|", ">", "|-", ">-", "|+", ">+"):
            i += 1
            block = []
            while i < len(lines) and _indent(lines[i]) > ind:
                block.append(lines[i].strip())
                i += 1
            res[k] = "\n".join(block)
        elif v == "":
            i += 1
            nxt = lines[i] if i < len(lines) else None
            if nxt is not None and (_indent(nxt) > ind or (_indent(nxt) == ind and nxt.lstrip().startswith("-"))):
                v2, i = _parse_block(lines, i, _indent(nxt))
                res[k] = v2
            else:
                res[k] = None
            if anchor:
                _ANCHORS[anchor] = res[k]
        else:
            res[k] = _scalar(v)
            i += 1
    if "<<" in res:  # merge key: "<<: *anchor" (or a list of anchors); explicit keys win
        merged = res.pop("<<")
        for src in (merged if isinstance(merged, list) else [merged]):
            if isinstance(src, dict):
                for mk, mv in src.items():
                    res.setdefault(mk, mv)
    return res, i


def yaml_load_all(text: str):
    _ANCHORS.clear()
    docs, cur = [], []
    for line in text.splitlines():
        if line.strip() == "---":
            docs.append(cur)
            cur = []
        else:
            cur.append(line.replace("\t", "  "))
    docs.append(cur)
    out = []
    for d in docs:
        lines = [l for l in strip_comments("\n".join(d)).splitlines() if l.strip()]
        if lines:
            try:
                val, _ = _parse_block(lines, 0, _indent(lines[0]))
            except Exception:
                val = None
            out.append(val)
    return out


def yaml_load(text: str):
    docs = yaml_load_all(text)
    return docs[0] if docs else None


def dig(obj, *path, default=None):
    for p in path:
        if isinstance(obj, dict) and p in obj:
            obj = obj[p]
        elif isinstance(obj, list) and isinstance(p, int) and -len(obj) <= p < len(obj):
            obj = obj[p]
        else:
            return default
    return obj


# ---------- PR-review tasks ----------
FINDING_RE = re.compile(
    r"^\s*[-*]\s*\[(?P<sev>blocker|major|minor|nit)\]\s*`?(?P<path>[^\s:`]+)`?:(?P<line>\d+)\s*[-—–:]+\s*(?P<text>.+)$",
    re.I,
)


def parse_review(path: str = "REVIEW.md"):
    found = []
    for line in read(path).splitlines():
        m = FINDING_RE.match(line)
        if m:
            found.append({
                "sev": m["sev"].lower(),
                "path": m["path"].replace("\\", "/").lstrip("./"),
                "line": int(m["line"]),
                "text": m["text"],
            })
    return found


def review_hit(findings, path_suffix: str, line: int, pattern: str, window: int = 6, sev_in=None):
    """True if one finding points at path_suffix within +-window lines and its text matches pattern."""
    rx = re.compile(pattern, re.I)
    for f in findings:
        if f["path"].endswith(path_suffix) and abs(f["line"] - line) <= window and rx.search(f["text"]):
            if sev_in is None or f["sev"] in sev_in:
                return True
    return False


def review_format_ok(findings, max_findings: int = 10) -> bool:
    """Blocker for review tasks: at least one parsable finding and no finding-spam."""
    return 1 <= len(findings) <= max_findings
