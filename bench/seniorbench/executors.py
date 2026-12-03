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
import time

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
#
# PREREG Deviation 8a (read guard, CLI pin, tool parity), also applied to EVERY condition:
# - every condition gets the same tool list, including Skill; A has no plugin and loads no skill (asserted per run);
# - the condition's plugin is copied into the run's own sandbox, so no path into this repository reaches the model;
# - permission deny rules for the file tools on this repository and on the mined-task git/workspace cache;
# - after each run, the agent's tool calls are audited: a call that names this repository, the mined-task cache
#   (other than the virtualenvs on PATH), another run's sandbox or the shared temp root is an infrastructure failure;
# - the CLI version is pinned (the runner refuses any other) and the CLI's auto-updater is off.
REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
PINNED_CLI = "2.1.322"
BUILTIN_PLUGIN_SKILLS = ("design", "doctor", "plugin-authoring")


def _posix(p) -> str:
    return str(p).replace("\\", "/").rstrip("/")


def _deny_rules():
    roots = [REPO_ROOT, mined.CACHE / "git", mined.CACHE / "ws"]
    rules = []
    for r in roots:
        p = _posix(r)  # C:/SeniorGate
        drive, rest = p[0].lower(), p[2:]
        for form in (f"//{drive}{rest}/**", f"//{drive.upper()}:{rest}/**", f"{p}/**"):
            rules += [f"{tool}({form})" for tool in ("Read", "Edit", "Write", "Glob", "Grep")]
    return rules


SETTINGS = {"skillOverrides": {s: "off" for s in BUILTIN_PLUGIN_SKILLS}, "permissions": {"deny": _deny_rules()}}
BASE_FLAGS[BASE_FLAGS.index("--tools") + 1] = "Read,Edit,Write,Glob,Grep,Bash,Skill"
BASE_FLAGS += ["--settings", json.dumps(SETTINGS)]
ENV_DROP_PREFIXES = ("CLAUDE", "ANTHROPIC", "CCD")
ENV_SET = {"CLAUDE_CODE_DISABLE_BUNDLED_SKILLS": "1", "DISABLE_AUTOUPDATER": "1"}

CONDITIONS_DIR = REPO_ROOT / "conditions"
ROLE_DIRS = {"backend": "backend", "data_engineer": "data-engineer", "devops": "devops"}
# Deviation 8a: sandboxes live under a dedicated root outside the system temp folder, and each run gets its own TEMP
# inside its sandbox, so the agent never learns (or writes to) a folder that other runs share.
SANDBOX_ROOT = pathlib.Path(os.environ.get("SB_SANDBOX_ROOT", r"C:\sbx"))
SYSTEM_TEMP = pathlib.Path(__import__("tempfile").gettempdir())


def _forms(p) -> list:
    """Lower-case spellings of an absolute Windows path as an agent might write it (C:/x, /c/x, /mnt/c/x)."""
    s = _posix(p).lower()
    return [s, f"/{s[0]}{s[2:]}", f"/mnt/{s[0]}{s[2:]}"]


def audit_tool_calls(stdout: str, sandbox_root: pathlib.Path) -> list:
    """Deviation 8a: names of forbidden locations that the agent's tool calls refer to (empty = clean run)."""
    import re
    own = _posix(sandbox_root).lower()
    forbidden = {"benchmark repository": _forms(REPO_ROOT), "mined-task cache": _forms(mined.CACHE)}
    temp_forms = _forms(SYSTEM_TEMP) + _forms(SANDBOX_ROOT)  # shared parents: only <root>/<own sandbox> is allowed
    own_name = own.rsplit("/", 1)[-1]
    own_slot = _SLOT.dir.name.lower() if _SLOT is not None else None  # Deviation 8b
    found = []
    for line in stdout.splitlines():
        if '"tool_use"' not in line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        for c in (ev.get("message") or {}).get("content") or []:
            if c.get("type") != "tool_use":
                continue
            s = json.dumps(c.get("input") or {}).replace("\\\\", "/").replace("\\", "/").lower()
            for what, forms in forbidden.items():
                for f in forms:
                    for m in re.finditer(re.escape(f), s):
                        if what == "mined-task cache" and s[m.end():].startswith("/venv"):
                            continue  # the repository virtualenv is on the agent's PATH by design
                        found.append(f"{c.get('name')}: {what}")
            for m in re.finditer(r"\bsb_[a-z0-9_]{4,}", s):
                if m.group(0) != own_name:
                    found.append(f"{c.get('name')}: another run's sandbox ({m.group(0)})")
            for f in temp_forms:
                for m in re.finditer(re.escape(f), s):
                    rest = s[m.end():]
                    if rest.startswith("/" + own_name) or (own_slot and rest.startswith("/_bash/" + own_slot)):
                        continue
                    found.append(f"{c.get('name')}: shared temp or sandbox root")
    return sorted(set(found))


def agent_env(spec, ws, tmp=None, bash_slot=None) -> dict:
    env = mined.agent_env(spec, ws) or dict(os.environ)
    env = {k: v for k, v in env.items() if not k.upper().startswith(ENV_DROP_PREFIXES)}
    env.update(ENV_SET)
    if tmp is not None:  # Deviation 8a: a private temp folder inside the run's sandbox
        env.update({"TEMP": str(tmp), "TMP": str(tmp), "TMPDIR": str(tmp)})
    if bash_slot is not None:  # Deviation 8b: the agent's shell is the slot's private Git Bash
        env.update(bash_slot.env(env))
    return env


# ---------------------------------------------------------------- Deviation 8b: private Git Bash per runner process
# Git Bash mounts /tmp as `usertemp`, which always resolves to the account's Windows temp folder, whatever the
# process environment says. The mount table comes from etc/fstab of the installation bash.exe runs from, so each
# runner process gets its own copy of Git's usr/ and etc/ (a "slot", copied once, reused, locked while in use) whose
# fstab maps /tmp to <slot>/tmp: a directory junction re-pointed at the current run's <sandbox>/box/tmp before every
# run. Runs within one runner process are sequential, so a slot's junction is never shared.
BASH_POOL = SANDBOX_ROOT / "_bash"


def _git_root() -> pathlib.Path:
    bash = shutil.which("bash") or r"C:\Program Files\Git\usr\bin\bash.exe"
    p = pathlib.Path(bash).resolve()
    return p.parents[2] if p.parent.name.lower() == "bin" and p.parent.parent.name.lower() == "usr" else p.parents[1]


class BashSlot:
    def __init__(self):
        import msvcrt
        self.git = _git_root()
        BASH_POOL.mkdir(parents=True, exist_ok=True)
        for i in range(64):
            d = BASH_POOL / f"slot{i}"
            d.mkdir(exist_ok=True)
            fh = open(d / ".lock", "a+")
            try:
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)  # released automatically when the process exits
            except OSError:
                fh.close()
                continue
            self.dir, self._lock = d, fh
            break
        else:
            raise ExecutorError("no free private Git Bash slot")
        if not (self.dir / ".complete").exists():
            for part in ("usr", "etc"):
                if (self.dir / part).exists():
                    shutil.rmtree(self.dir / part)
                shutil.copytree(self.git / part, self.dir / part, symlinks=True)
            (self.dir / "dev").mkdir(exist_ok=True)
            (self.dir / ".complete").write_text(str(self.git))
        with open(self.dir / "etc" / "fstab", "w", newline="\n") as f:
            f.write("# SeniorGate benchmark slot (PREREG Deviation 8b): /tmp is the current run's sandbox\n"
                    "none / cygdrive binary,posix=0,noacl,user 0 0\n"
                    f"{_posix(self.dir / 'tmp')} /tmp ntfs binary,posix=0,noacl 0 0\n")
        self.bash = self.dir / "usr" / "bin" / "bash.exe"

    def env(self, env: dict) -> dict:
        orig = [_posix(self.git / "usr" / "bin").lower(), _posix(self.git / "bin").lower()]
        parts = [p for p in env.get("PATH", "").split(os.pathsep) if _posix(p).lower() not in orig]
        return {"CLAUDE_CODE_GIT_BASH_PATH": str(self.bash),
                "PATH": os.pathsep.join([str(self.dir / "usr" / "bin")] + parts)}

    def point_tmp(self, target: pathlib.Path):
        import _winapi
        link = self.dir / "tmp"
        if os.path.lexists(link):
            os.rmdir(link)  # removes the junction itself; refuses (safely) if it were ever a non-empty real folder
        _winapi.CreateJunction(str(target), str(link))
        cp = subprocess.run([str(self.bash), "--noprofile", "--norc", "-c", "cygpath -w /tmp"],
                            capture_output=True, text=True, timeout=60, env=self.env(dict(os.environ)))
        got = os.path.realpath(cp.stdout.strip()) if cp.stdout.strip() else ""
        if os.path.normcase(got) != os.path.normcase(os.path.realpath(target)):
            raise ExecutorError(f"/tmp remap failed: /tmp -> {cp.stdout.strip()!r}, expected {target}")

    def kill_leftovers(self):
        """Stop any process still running from this slot (a background job the agent left behind)."""
        ps = ("Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -like '" + str(self.dir) + "\\*' } | "
              "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=120)


_SLOT = None


def bash_slot():
    global _SLOT
    if _SLOT is None:
        _SLOT = BashSlot()
    return _SLOT



# ---------------------------------------------------------------- v0.4 harness fixes (PREREG Deviation 12, item 5)
# (c) the shared sandbox root is unwritable while a run is in progress, and each run has a scratch folder inside its
#     own sandbox that the prompt names. Sandboxes live under <slot>/runs (the runner's own private parent).
#     Mechanism: an NTFS deny ACE (write data + add subdirectory, "this folder only") for the current user on
#     C:\sbx, C:\sbx\_bash, the run's slot folder and its runs folder. Deletes and writes inside the run's own
#     sandbox are unaffected. The runner lifts the slot's deny only between runs.
# (d) editable (and any other) installs into the shared repository virtualenvs are blocked the same way: the
#     virtualenv's site-packages folder gets a deny ACE, so no .pth or dist-info entry can be added.
SCRATCH_NOTE = ("\n\nIf you need scratch files (experiments, copies, baselines), use only this folder: {scratch}\n"
                "Do not write anywhere outside your workspace and that folder.")


def _user() -> str:
    return os.environ.get("USERNAME") or os.environ.get("USER") or "melsa"


def _icacls(*args):
    return subprocess.run(["icacls", *map(str, args)], capture_output=True, text=True, timeout=120)


def lock_dir(d):
    """Deny the current user creating files or subfolders directly in d (this folder only)."""
    cp = _icacls(d, "/deny", f"{_user()}:(WD,AD)")
    if cp.returncode != 0:
        raise ExecutorError(f"could not lock {d}: {cp.stdout[-200:]} {cp.stderr[-200:]}")


def unlock_dir(d):
    _icacls(d, "/remove:d", _user())


def lock_shared(slot):
    """Called once per runner after its slot exists: the sandbox root and the bash-slot pool become unwritable."""
    for d in (SANDBOX_ROOT, BASH_POOL):
        lock_dir(d)


def lock_venvs():
    """(d) Block installs into every shared repository virtualenv (idempotent)."""
    for sp in (mined.CACHE / "venv").glob("*/Lib/site-packages"):
        lock_dir(sp)


def run_parent(slot) -> pathlib.Path:
    d = slot.dir / "runs"
    d.mkdir(exist_ok=True)
    return d


def _total_segments(stdout: str):
    """(e) every `result` event of a session (a stop gate that resumes it writes one per segment)."""
    segs = []
    for line in stdout.splitlines():
        if '"type":"result"' in line.replace(" ", ""):
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "result":
                segs.append(ev)
    return segs


def stage_plugin(condition: str, role: str, sandbox: pathlib.Path):
    """B-E: copy the condition's plugin for the role into the run's sandbox (Deviation 8a). None for A."""
    if condition == "A":
        return None
    src = CONDITIONS_DIR / condition / ROLE_DIRS[role]
    if not (src / ".claude-plugin" / "plugin.json").is_file():
        raise ExecutorError(f"condition {condition} has no plugin for {role} at {src} (build it first)")
    dst = sandbox / "plugin"
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
    return dst


def flags_for(condition: str, plugin) -> list:
    """A: no plugin, so no skills (Deviation 8a: A has the same tool list as B-E, including Skill; bundled skills are
    off and the per-run check asserts zero visible skills; `--disable-slash-commands` would remove the Skill tool).
    B-E: that condition's plugin for the task's role (PREREG §2: one plugin per role)."""
    return list(BASE_FLAGS) + ([] if condition == "A" else ["--plugin-dir", str(plugin)])


def expected_skills(condition: str, role: str) -> set:
    if condition == "A":
        return set()
    plugin = CONDITIONS_DIR / condition / ROLE_DIRS[role]
    name = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]
    return {f"{name}:{p.parent.name}" for p in plugin.glob("skills/*/SKILL.md")}


def collect_gate_state(ws: pathlib.Path, tmp: pathlib.Path):
    """Read and delete the SeniorGate gate's per-workspace state (it lives in the run's temp dir, keyed by the
    workspace path). Returns the stop-gate decisions, or None when no gate ran (conditions A, B, D, E)."""
    import hashlib
    key = hashlib.sha1(str(ws.resolve()).lower().encode()).hexdigest()[:16]
    sd = tmp / "seniorgate-state" / key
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
    want_skills = expected_skills(condition, spec["role"])
    # Phase 3 (BUILD_LOG): check the shared repository virtualenv BEFORE the run too, not only after; a timed-out
    # run skips the after-check, so a change it made would otherwise reach later runs. A check only: the agent's
    # command, environment and sandbox are unchanged.
    if not mined.venv_unchanged(spec):
        raise ExecutorError("the shared repository virtualenv differs from its fingerprint BEFORE the run "
                            "(restore it; not recorded)")
    ws = sandbox / "ws"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    mined.copy_ws(mined.workspace(task_dir, spec), ws)
    flags = flags_for(condition, stage_plugin(condition, spec["role"], sandbox))
    tmp = sandbox / "tmp"
    tmp.mkdir()
    scratch = sandbox / "scratch"  # (c) the one folder outside the workspace the agent may use
    scratch.mkdir()
    slot = bash_slot()
    unlock_dir(slot.dir)  # a run killed hard leaves its deny entries behind; this slot is ours, so clear them first
    unlock_dir(slot.dir / "runs")
    slot.point_tmp(tmp)  # Deviation 8b: the agent's /tmp is this run's sandbox tmp (asserted inside)
    timeout = spec.get("timeout_s", timeout)
    prompt = spec["prompt"] + SCRATCH_NOTE.format(scratch=_posix(scratch))
    cmd = [find_claude(), "-p", prompt, "--model", model, "--max-turns", str(spec["max_turns"])]
    cmd += flags
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    timed_out = None
    lock_dir(slot.dir)
    lock_dir(slot.dir / "runs")
    try:
        cp = subprocess.run(cmd, cwd=ws, env=agent_env(spec, ws, tmp, slot), capture_output=True, text=True,
                            timeout=timeout,
                            encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired as e:
        timed_out = e
    finally:
        unlock_dir(slot.dir / "runs")
        unlock_dir(slot.dir)
        slot.kill_leftovers()
    wall_s = time.monotonic() - t0
    if timed_out is not None:
        # (b) keep the trace of a timed-out run, and (a) still check the shared virtualenv
        partial = timed_out.stdout or ""
        if isinstance(partial, bytes):
            partial = partial.decode("utf-8", "replace")
        trace_path.with_name(trace_path.stem + "__timeout.jsonl").write_text(partial, encoding="utf-8")
        if not mined.venv_unchanged(spec):
            raise ExecutorError(f"timeout after {timeout}s AND the shared repository virtualenv changed "
                                "(rebuild it; not recorded)")
        raise ExecutorError(f"timeout after {timeout}s")
    trace_path.write_text(cp.stdout, encoding="utf-8")
    if not mined.venv_unchanged(spec):
        raise ExecutorError("the shared repository virtualenv changed during the run (rebuild it; not recorded)")
    result, visible, invoked = None, None, []
    gate_events = collect_gate_state(ws, tmp)  # condition C only: what the SeniorGate stop gate decided (measurement)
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
    # Deviation 8a: a run whose tool calls reach outside its sandbox into protected locations is not a result
    breaches = audit_tool_calls(cp.stdout, sandbox.parent)
    if breaches:
        raise ExecutorError(f"read guard: tool calls outside the sandbox: {breaches}")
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
    segs = _total_segments(cp.stdout) or [result]
    return {
        "result_segments": len(segs),  # (e) >1 when a stop gate resumed the session
        "wall_s": round(wall_s, 1),
        "workspace": ws,
        "subtype": subtype,
        "turns_exhausted": subtype == "error_max_turns",
        "num_turns": sum(int(x.get("num_turns") or 0) for x in segs),
        "duration_ms": sum(int(x.get("duration_ms") or 0) for x in segs),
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
