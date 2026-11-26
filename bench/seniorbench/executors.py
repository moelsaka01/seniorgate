"""Agent executors. Each executor runs one task in a fresh sandbox copy of the workspace.

Failure semantics (never record a failed call as a result):
- UsageLimitError: the plan/rate limit was hit -> the runner stops immediately and can resume later.
- ExecutorError:   any other failed call (crash, auth, API error, timeout) -> logged to failures, not results.
A run that ends because it used up its turn budget is a valid result (the agent had its chance) and is graded.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess

from . import mined

USAGE_PATTERNS = re.compile(
    r"usage limit|limit reached|rate[ _-]?limit|too many requests|\b429\b|resets? at|weekly limit|"
    r"5-hour limit|out of (extra )?usage|overloaded",
    re.I,
)


class UsageLimitError(RuntimeError):
    pass


class ExecutorError(RuntimeError):
    pass


def find_claude() -> str:
    if os.environ.get("SB_CLAUDE"):
        return os.environ["SB_CLAUDE"]
    found = shutil.which("claude")
    if found:
        return found
    home = pathlib.Path.home() / ".local" / "bin"
    for name in ("claude.exe", "claude"):
        if (home / name).exists():
            return str(home / name)
    raise ExecutorError("claude CLI not found; set SB_CLAUDE")


# Flags shared by every condition. Isolation: no user/project settings, no MCP servers, no session file,
# file tools confined to the sandbox, a fixed tool set, and prompts that would need a human are denied.
BASE_FLAGS = [
    "--output-format", "stream-json", "--verbose",
    "--no-session-persistence",
    "--strict-mcp-config",
    "--setting-sources", "",
    "--restricted",
    "--tools", "Read,Edit,Write,Glob,Grep,Bash",
    "--allowedTools", *[f"Bash({c} *)" for c in (
        "python", "python3", "py", "cd", "ls", "dir", "cat", "head", "tail", "grep", "find", "wc", "sort", "diff",
        "echo", "printf", "mkdir", "touch", "cp", "mv", "sed", "awk", "sqlite3", "pwd", "type", "which", "git")],
    "--permission-mode", "auto",  # classifier-approved actions; acceptEdits denied normal shell edits (BUILD_LOG)
    "--permission-prompts", "none",
]

# Per-condition additions. Only A exists in Phase 1; B-E need skill content (Phase 2+).
CONDITION_FLAGS = {
    "A": ["--disable-slash-commands"],  # no skills, no commands
}


def claude_code(task_dir: pathlib.Path, spec: dict, sandbox: pathlib.Path, condition: str, model: str,
                trace_path: pathlib.Path, timeout: int = 1200) -> dict:
    if condition not in CONDITION_FLAGS:
        raise ExecutorError(f"condition {condition} is not available until skill content exists (Phase 2+)")
    ws = sandbox / "ws"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    mined.copy_ws(mined.workspace(task_dir, spec), ws)
    timeout = spec.get("timeout_s", timeout)
    cmd = [find_claude(), "-p", spec["prompt"], "--model", model, "--max-turns", str(spec["max_turns"])]
    cmd += BASE_FLAGS + CONDITION_FLAGS[condition]
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        cp = subprocess.run(cmd, cwd=ws, env=mined.agent_env(spec, ws), capture_output=True, text=True,
                            timeout=timeout,
                            encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired as e:
        raise ExecutorError(f"timeout after {timeout}s") from e
    trace_path.write_text(cp.stdout, encoding="utf-8")
    if not mined.venv_unchanged(spec):
        raise ExecutorError("the shared repository virtualenv changed during the run (rebuild it; not recorded)")
    result = None
    for line in cp.stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            result = ev
    blob = (cp.stderr or "") + (json.dumps(result) if result else cp.stdout[-4000:])
    if result is None:
        if USAGE_PATTERNS.search(blob):
            raise UsageLimitError(blob[-500:])
        raise ExecutorError(f"no result event (exit {cp.returncode}): {blob[-500:]}")
    subtype = result.get("subtype", "")
    if result.get("is_error") and subtype != "error_max_turns":
        status = result.get("api_error_status")
        if status == 429 or USAGE_PATTERNS.search(str(result.get("result", "")) + (cp.stderr or "")):
            raise UsageLimitError(str(result.get("result", ""))[:500])
        raise ExecutorError(f"is_error subtype={subtype} status={status}: {str(result.get('result'))[:300]}")
    usage = result.get("usage", {})
    return {
        "workspace": ws,
        "subtype": subtype,
        "turns_exhausted": subtype == "error_max_turns",
        "num_turns": result.get("num_turns"),
        "duration_ms": result.get("duration_ms"),
        "cost_usd_list": result.get("total_cost_usd"),
        "tokens": {k: usage.get(k) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                                             "cache_creation_input_tokens")},
        "model_usage": list((result.get("modelUsage") or {}).keys()),
        "permission_denials": len(result.get("permission_denials") or []),
        "final_message": str(result.get("result") or "")[:20000],
    }


def claude_version() -> str:
    try:
        return subprocess.run([find_claude(), "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as e:  # noqa: BLE001
        return f"unknown ({e})"
