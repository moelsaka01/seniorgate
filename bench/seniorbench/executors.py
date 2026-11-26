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

# PREREG Deviation 8 (skill isolation, from the Phase 2 pre-flight probe), applied to EVERY condition:
# - the agent gets a clean environment: CLAUDE*/ANTHROPIC*/CCD* variables inherited from the host session (here the
#   desktop app) are dropped, so the host's entrypoint, session ids and app-level skills never reach the agent;
# - skills bundled with the CLI are turned off (env + skillOverrides for the three a built-in plugin ships), so in
#   B-E the model can see only its condition's skills. User-level (~/.claude/skills) and org-synced skills were
#   already invisible under --restricted / --setting-sources "".
BUILTIN_PLUGIN_SKILLS = ("design", "doctor", "plugin-authoring")
BASE_FLAGS += ["--settings", json.dumps({"skillOverrides": {s: "off" for s in BUILTIN_PLUGIN_SKILLS}})]
ENV_DROP_PREFIXES = ("CLAUDE", "ANTHROPIC", "CCD")
ENV_SET = {"CLAUDE_CODE_DISABLE_BUNDLED_SKILLS": "1"}

CONDITIONS_DIR = pathlib.Path(__file__).resolve().parents[2] / "conditions"
ROLE_DIRS = {"backend": "backend", "data_engineer": "data-engineer", "devops": "devops"}
SKILL_TOOLS = "Read,Edit,Write,Glob,Grep,Bash,Skill"  # B-E: the Skill tool is how a model loads a skill


def agent_env(spec, ws) -> dict:
    env = mined.agent_env(spec, ws) or dict(os.environ)
    env = {k: v for k, v in env.items() if not k.upper().startswith(ENV_DROP_PREFIXES)}
    env.update(ENV_SET)
    return env


def condition_flags(condition: str, role: str) -> list:
    """A: no skills at all. B-E: that condition's plugin for the task's role (PREREG §2: one plugin per role)."""
    if condition == "A":
        return ["--disable-slash-commands"]  # no skills, no commands
    plugin = CONDITIONS_DIR / condition / ROLE_DIRS[role]
    if not (plugin / ".claude-plugin" / "plugin.json").is_file():
        raise ExecutorError(f"condition {condition} has no plugin for {role} at {plugin} (build it first)")
    return ["--plugin-dir", str(plugin)]


def flags_for(condition: str, role: str) -> list:
    flags = list(BASE_FLAGS)
    if condition != "A":
        flags[flags.index("--tools") + 1] = SKILL_TOOLS
    return flags + condition_flags(condition, role)


def expected_skills(condition: str, role: str) -> set:
    if condition == "A":
        return set()
    plugin = CONDITIONS_DIR / condition / ROLE_DIRS[role]
    name = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]
    return {f"{name}:{p.parent.name}" for p in plugin.glob("skills/*/SKILL.md")}


def collect_gate_state(ws: pathlib.Path):
    """Read and delete the SeniorGate gate's per-workspace state (it lives in the temp dir, keyed by the workspace
    path). Returns the stop-gate decisions, or None when no gate ran (conditions A, B, D, E)."""
    import hashlib
    import tempfile
    key = hashlib.sha1(str(ws.resolve()).lower().encode()).hexdigest()[:16]
    sd = pathlib.Path(tempfile.gettempdir()) / "seniorgate-state" / key
    if not sd.exists():
        return None
    try:
        st = json.loads((sd / "baseline.json").read_text())
        return st.get("events", [])
    except (OSError, json.JSONDecodeError):
        return []
    finally:
        shutil.rmtree(sd, ignore_errors=True)


def claude_code(task_dir: pathlib.Path, spec: dict, sandbox: pathlib.Path, condition: str, model: str,
                trace_path: pathlib.Path, timeout: int = 1200) -> dict:
    flags = flags_for(condition, spec["role"])
    want_skills = expected_skills(condition, spec["role"])
    ws = sandbox / "ws"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    mined.copy_ws(mined.workspace(task_dir, spec), ws)
    timeout = spec.get("timeout_s", timeout)
    cmd = [find_claude(), "-p", spec["prompt"], "--model", model, "--max-turns", str(spec["max_turns"])]
    cmd += flags
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        cp = subprocess.run(cmd, cwd=ws, env=agent_env(spec, ws), capture_output=True, text=True,
                            timeout=timeout,
                            encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired as e:
        raise ExecutorError(f"timeout after {timeout}s") from e
    trace_path.write_text(cp.stdout, encoding="utf-8")
    if not mined.venv_unchanged(spec):
        raise ExecutorError("the shared repository virtualenv changed during the run (rebuild it; not recorded)")
    result, visible, invoked = None, None, []
    gate_events = collect_gate_state(ws)  # condition C only: what the SeniorGate stop gate decided (measurement)
    for line in cp.stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            result = ev
        elif ev.get("type") == "system" and ev.get("subtype") == "init":
            visible = sorted(ev.get("skills") or [])
        elif ev.get("type") == "assistant":
            for c in (ev.get("message") or {}).get("content") or []:
                if c.get("type") == "tool_use" and c.get("name") == "Skill":
                    invoked.append(str((c.get("input") or {}).get("skill")))
    # Per-run pre-flight (PREREG §2, Deviation 8): the model must see exactly its condition's skills
    if visible is not None and set(visible) != want_skills:
        raise ExecutorError(f"skill isolation failed: visible={visible} expected={sorted(want_skills)}")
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
        "skills_visible": visible,
        "skills_invoked": list(dict.fromkeys(invoked)),  # stream events repeat; keep first-use order
        "gate_events": gate_events,
        "final_message": str(result.get("result") or "")[:20000],
    }


def claude_version() -> str:
    try:
        return subprocess.run([find_claude(), "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as e:  # noqa: BLE001
        return f"unknown ({e})"
