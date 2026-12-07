"""house_rules.core - the core of the house-rules hook engine (#357, step 2a of #340).

Holds the shared helpers (payload reading, emit, trace), the SessionStart handlers (inject,
showrule, profile, standards, versioncheck and the self-updater), scope (UserPromptSubmit),
artifact, runnable and promptran (PostToolUse), and work_saved_elsewhere. Moved verbatim from
hook.py; docs/4-systems/plugin-restructure.md, "Step 2", says what moved and why.

The core never imports hook.py or any part module. Where a core handler needs code that
belongs to another part, that code registers itself on one of the three link lists at the
bottom of this file (SESSION_START_HOOKS, PROMPT_HOOKS, POST_TOOL_HOOKS) and the handler loops
over the list. STDLIB ONLY, like hook.py.
"""

import hashlib
import json
import os
import re
import sys
import tempfile
import time
import urllib.parse

# This file is one folder deeper than hook.py, so every path hook.py computed from its own
# __file__ is computed from this instead: the scripts/ folder that holds hook.py and house_rules/.
SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# stdin can be read once, and the speed switches need it too (see _mode_state). hook.py's main() reads it
# first and keeps it here for the call; tests that call handlers in-process never set it.
_PAYLOAD_CACHE = None


def keep_payload():
    global _PAYLOAD_CACHE
    _PAYLOAD_CACHE = read_payload()


def read_payload():
    if _PAYLOAD_CACHE is not None:
        return _PAYLOAD_CACHE
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", "replace")
    except Exception as exc:
        # Loud, not silent: an unreadable stdin and an empty stdin both return "" to the
        # caller, so without this line the two are indistinguishable downstream.
        sys.stderr.write("house-rules: could not read the hook payload from stdin: %s\n" % exc)
        return ""
    return raw.strip()


def emit(obj):
    sys.stdout.write(json.dumps(obj, separators=(",", ":")))


_TRACE_OFF = {"off", "0", "false", "no"}

# Claude Code's per-hook additionalContext limit is 10,000 chars (docs/6-decisions/Decisions.md, 2026-09-22).
# The machine profile lives in its own SessionStart entry (profile), not appended to inject's
# text, because the limit is per hook and a recorded environment.md can be large on its own.
INJECT_CHAR_LIMIT = 10_000
# The soft budget profile truncates itself against, well under the hard limit above so the
# truncation notice it appends never itself pushes the total back over 10,000.
PROFILE_SOFT_LIMIT = 9_500


def _truncate_with_notice(text, limit, label):
    """Cut text to fit limit, appending a notice that names what was cut and why - truncation
    that happens without saying so is exactly what "nothing fails silently" forbids."""
    if len(text) <= limit:
        return text
    notice = (
        "\n\n[house-rules profile: %s is %d chars and was truncated to stay under the "
        "SessionStart context limit - %d chars shown here. Read %s directly for the rest.]\n"
        % (label, len(text), limit, label)
    )
    room = max(0, limit - len(notice))
    return text[:room] + notice


def trace_enabled():
    """The decision trace ships ON. A diagnostic nobody enables until they are already lost
    is not a diagnostic - see "nothing fails silently" in rules/house-rules.md. stderr is not
    an option here: a hook that exits 0 has its stderr sent to the debug log only, never the
    transcript, so a trace written there would be off by default in everything but name.
    HOUSE_RULES_TRACE=off is the one lever, and it covers every handler. HOUSE_RULES_TRACE=
    verbose additionally restores the "looked, nothing to do" traces (see trace_noop).
    """
    return os.environ.get("HOUSE_RULES_TRACE", "on").strip().lower() not in _TRACE_OFF


def _trace_chat():
    return os.environ.get("HOUSE_RULES_TRACE", "on").strip().lower() == "chat"


HOOK_LOG_NAME = "house-rules-hook-log.txt"
HOOK_LOG_MAX_LINES = 500
HOOK_LOG_TRIM_BYTES = 128 * 1024  # roughly 500 lines of 250 bytes, plus room before the next trim
_LOG_ERROR_SHOWN = False


def _trim_hook_log(path):
    """Keep the newest HOOK_LOG_MAX_LINES lines. Another hook process may append between the read
    and the replace, so the replacement goes through a temp file and os.replace, and a lost line
    is acceptable: the log is a diagnostic trail, not a record."""
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()[-HOOK_LOG_MAX_LINES:]
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, path)


def _log_line(message):
    """Append one line (UTC time, message) to the hook log, keeping the newest 500 lines. A
    failure to write is one systemMessage per process, never silent."""
    global _LOG_ERROR_SHOWN
    path = os.path.join(tempfile.gettempdir(), HOOK_LOG_NAME)
    line = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + " " + " ".join(str(message).split())
    try:
        # Append one line (the cheap common case); the file is trimmed to the newest 500 lines only
        # once it passes HOOK_LOG_TRIM_BYTES, so most calls never read or rewrite it (#630).
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        if os.path.getsize(path) > HOOK_LOG_TRIM_BYTES:
            _trim_hook_log(path)
    except Exception as exc:
        if not _LOG_ERROR_SHOWN:
            _LOG_ERROR_SHOWN = True
            emit({"systemMessage": "house-rules plugin: could not write the hook log (%s)" % exc})


def trace(message):
    """Say what this handler decided, on a path that would otherwise emit nothing.

    Goes to the hook log (/house-rules:hook-log), not the chat; HOUSE_RULES_TRACE=chat also
    emits it as a systemMessage, =off drops it.

    Only for handlers with a genuinely silent success path - guard's allow, artifact,
    runnable, handover and harvest. inject, standards, scope and delegate always emit
    something already, so a trace there would duplicate the proof it exists to provide, at
    the most expensive possible frequency (scope runs on every prompt).
    """
    if trace_enabled():
        _log_line(message)
        if _trace_chat():
            emit({"systemMessage": message})


def trace_verbose():
    return os.environ.get("HOUSE_RULES_TRACE", "on").strip().lower() == "verbose"


def trace_noop(message):
    """The "looked, nothing to do" trace: a handler that decided nothing and acted on nothing.

    Silence is the correct output there - rules/house-rules.md defines silence as "looked,
    nothing to do". Logs only under HOUSE_RULES_TRACE=verbose (or chat, which also emits it).
    "Could not tell" and "acted" traces stay on trace(), which logs by default.
    """
    if trace_verbose() or _trace_chat():
        _log_line(message)
        if _trace_chat():
            emit({"systemMessage": message})


# ---------------------------------------------------------------------------------------
# inject — SessionStart
# ---------------------------------------------------------------------------------------

import platform
import shutil
import sys as _sys
import time as _time


def _read_text(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


# Hardware and plan probes for the machine profile: doc-ref ad50 docs/4-systems/hook-engine.md
PROBE_TIMEOUT_SECONDS = 3.0
PROBE_TOTAL_SECONDS = 6.0
_GIB = 1024 ** 3
_PLAN_KEYS = {"subscriptiontype", "subscription_type", "subscription", "plan", "plantype", "plan_type"}


class _ProbeClock:
    def __init__(self):
        self.deadline = _time.monotonic() + PROBE_TOTAL_SECONDS

    def remaining(self):
        return self.deadline - _time.monotonic()


def _probe(argv, clock):
    """Run argv with a short timeout. Returns (stdout, None) or (None, reason)."""
    import subprocess

    room = min(PROBE_TIMEOUT_SECONDS, clock.remaining())
    if room <= 0:
        return None, "probe time budget of %g s already used up" % PROBE_TOTAL_SECONDS
    try:
        proc = subprocess.run(
            argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=room,
            text=True, encoding="utf-8", errors="replace",
        )
    except subprocess.TimeoutExpired:
        return None, "%s timed out after %g s" % (os.path.basename(argv[0]), room)
    except OSError as exc:
        return None, "%s could not run: %s" % (os.path.basename(argv[0]), exc)
    if proc.returncode != 0:
        first = (proc.stderr or proc.stdout or "").strip().splitlines()
        why = first[0][:120] if first else "no output"
        return None, "%s exited %d: %s" % (os.path.basename(argv[0]), proc.returncode, why)
    return proc.stdout, None


def _fmt_gib(nbytes):
    return "%.1f GB" % (nbytes / _GIB)


def _probe_cpu(clock):
    cores = os.cpu_count()
    cores_txt = "%d logical cores" % cores if cores else "core count not detected (os.cpu_count() returned None)"
    model, why = None, None
    system = platform.system()
    if system == "Linux":
        try:
            for line in _read_text("/proc/cpuinfo").splitlines():
                if line.lower().startswith("model name"):
                    model = line.split(":", 1)[1].strip()
                    break
            if model is None:
                why = "/proc/cpuinfo has no 'model name' line"
        except OSError as exc:
            why = "cannot read /proc/cpuinfo: %s" % exc
    elif system == "Darwin":
        sysctl = shutil.which("sysctl")
        if not sysctl:
            why = "sysctl not on PATH"
        else:
            out, why = _probe([sysctl, "-n", "machdep.cpu.brand_string"], clock)
            model = out.strip() if out and out.strip() else None
    else:
        model = platform.processor() or None
        if model is None:
            why = "platform.processor() is empty"
    if model:
        return "CPU: %s, %s" % (model, cores_txt)
    return "CPU: model not detected (%s), %s" % (why or "unknown", cores_txt)


def _probe_ram(clock):
    system = platform.system()
    try:
        if system == "Linux":
            for line in _read_text("/proc/meminfo").splitlines():
                if line.startswith("MemTotal:"):
                    return "RAM: %s total" % _fmt_gib(int(line.split()[1]) * 1024)
            return "RAM: not detected (/proc/meminfo has no MemTotal line)"
        if system == "Darwin":
            sysctl = shutil.which("sysctl")
            if not sysctl:
                return "RAM: not detected (sysctl not on PATH)"
            out, why = _probe([sysctl, "-n", "hw.memsize"], clock)
            if out is None:
                return "RAM: not detected (%s)" % why
            return "RAM: %s total" % _fmt_gib(int(out.strip()))
        if system == "Windows":
            import ctypes

            class _MemStatus(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = _MemStatus()
            status.dwLength = ctypes.sizeof(_MemStatus)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return "RAM: not detected (GlobalMemoryStatusEx returned failure)"
            return "RAM: %s total" % _fmt_gib(status.ullTotalPhys)
        return "RAM: not detected (no RAM probe for %s)" % system
    except (OSError, ValueError, AttributeError) as exc:
        return "RAM: not detected (%s: %s)" % (type(exc).__name__, exc)


def _probe_gpu(clock):
    system = platform.system()
    smi = shutil.which("nvidia-smi")
    if smi:
        out, why = _probe([smi, "--query-gpu=name,memory.total", "--format=csv,noheader"], clock)
        if out is None:
            return "GPU: not detected (%s)" % why
        rows = [r.strip() for r in out.splitlines() if r.strip()]
        if not rows:
            return "GPU: not detected (nvidia-smi listed no GPU)"
        return "GPU: " + "; ".join(r.replace(", ", " with ", 1) + " VRAM" for r in rows)
    if system == "Darwin":
        profiler = shutil.which("system_profiler")
        if not profiler:
            return "GPU: not detected (nvidia-smi and system_profiler not on PATH)"
        out, why = _probe([profiler, "SPDisplaysDataType"], clock)
        if out is None:
            return "GPU: not detected (%s)" % why
        chips = [l.split(":", 1)[1].strip() for l in out.splitlines() if "Chipset Model:" in l]
        vram = [l.split(":", 1)[1].strip() for l in out.splitlines() if "VRAM" in l and ":" in l]
        if not chips:
            return "GPU: not detected (system_profiler listed no 'Chipset Model')"
        tail = ", VRAM %s" % vram[0] if vram else ", VRAM not reported (likely unified memory shared with RAM)"
        return "GPU: %s%s" % ("; ".join(chips), tail)
    if system == "Windows":
        ps = shutil.which("powershell") or shutil.which("pwsh")
        if not ps:
            return "GPU: not detected (nvidia-smi, powershell and pwsh not on PATH)"
        script = ("Get-CimInstance Win32_VideoController | ForEach-Object "
                  "{ $_.Name + '|' + $_.AdapterRAM }")
        out, why = _probe([ps, "-NoProfile", "-NonInteractive", "-Command", script], clock)
        if out is None:
            return "GPU: not detected (%s)" % why
        found = []
        for row in [r.strip() for r in out.splitlines() if r.strip()]:
            name, _, ram = row.rpartition("|")
            try:
                nbytes = int(ram)
            except ValueError:
                found.append("%s, VRAM not reported" % (name or row))
                continue
            note = ""
            # AdapterRAM is a 32-bit field: a card with more than 4 GB reads as ~4 GB.
            if nbytes >= 4 * _GIB - 1024 * 1024:
                note = " (may be higher - Windows reports at most 4 GB here)"
            found.append("%s with %s VRAM%s" % (name, _fmt_gib(nbytes), note))
        if not found:
            return "GPU: not detected (Win32_VideoController listed no adapter)"
        return "GPU: " + "; ".join(found)
    return "GPU: not detected (nvidia-smi not on PATH; no other GPU probe for %s)" % system


def _probe_disk():
    where = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    try:
        usage = shutil.disk_usage(where)
    except OSError as exc:
        return "Free disk: not detected (shutil.disk_usage(%r) failed: %s)" % (where, exc)
    return "Free disk: %s free of %s on the drive holding %s" % (
        _fmt_gib(usage.free), _fmt_gib(usage.total), where)


def _probe_claude_plan(clock):
    claude = shutil.which("claude")
    if not claude:
        return "Claude plan: not detected (claude not on PATH)"
    out, why = _probe([claude, "auth", "status", "--json"], clock)
    if out is None:
        return "Claude plan: not detected (%s)" % why
    try:
        data = json.loads(out)
    except ValueError as exc:
        return "Claude plan: not detected (claude auth status --json was not JSON: %s)" % exc
    if isinstance(data, dict):
        for key, value in data.items():
            if key.lower() in _PLAN_KEYS and isinstance(value, str) and value.strip():
                return "Claude plan: %s (from claude auth status: %s)" % (value.strip(), key)
    return "Claude plan: not detected (claude auth status reports no plan field)"


def _detect_hardware():
    clock = _ProbeClock()
    remote = bool(os.environ.get("CLAUDE_CODE_REMOTE"))
    if remote:
        head = ("## Hardware of this sandbox (for my own checks only - NOT the user's local "
                "build budget)")
    else:
        head = "## Hardware (the local build budget)"
    lines = [head, _probe_cpu(clock), _probe_ram(clock), _probe_gpu(clock), _probe_disk(),
             _probe_claude_plan(clock)]
    if remote:
        lines.append(
            "The local build budget is the user's own machine, from rules/handover-target.md, "
            "not the figures above."
        )
    return lines


def _detect_environment():
    """Runtime detection used when rules/environment.md is missing or empty.

    Why this exists and what it can't replace: docs/architecture.md, "The machine profile is
    data, not code, and is not committed".
    """
    lines = ["# This machine (runtime-detected - not yet hand-verified)", ""]
    lines.append(f"OS: {platform.system()} {platform.release()} ({platform.platform()})")
    lines.append(f"Python: {_sys.version.split()[0]} at {_sys.executable}")
    for tool in ("git", "sh", "bash", "pwsh", "powershell", "node", "npm"):
        found = shutil.which(tool)
        lines.append(f"{tool}: {found if found else 'NOT on PATH'}")
    lines.append("")
    lines.extend(_detect_hardware())
    lines.append("")
    lines.append(
        "This section was generated by hook.py's profile handler, not hand-verified. Hardware "
        "and Claude plan above were probed at session start; a field marked 'not detected' "
        "is unknown, not zero. Before relying on any other fact - line-ending config, "
        "anything else - discover it and write it into rules/environment.md (gitignored, "
        "machine-local) so it is recorded rather than re-detected every session. Claude plan "
        "not detected: ask the user once, the first time a paid option comes up, and record "
        "the answer there."
    )
    return "\n".join(lines) + "\n"


# A saved memory restating the commit rule this plugin replaced ("never commit without asking")
# silently won over the current rule in a real session (#97). These catch the old rule's
# wording, not every mention of git.
_STALE_COMMIT_MEMORY_RE = re.compile(
    r"never (?:run|do|use|perform) (?:any )?git|no git (?:commands|actions|operations)|"
    r"never commit|do(?:n'?t| not) commit|commit only (?:when|if) asked|"
    r"never (?:commit|push) without (?:asking|permission)|ask before (?:committing|any commit)",
    re.IGNORECASE,
)
MEMORY_SCAN_MAX_FILES = 50


def _project_memory_dir():
    """Where Claude Code keeps this project's auto-memory: <config>/projects/<project dir with
    every non-alphanumeric character turned into '-'>/memory. HOUSE_RULES_MEMORY_DIR overrides
    it, which is how verify.py points it at a fixture."""
    override = os.environ.get("HOUSE_RULES_MEMORY_DIR")
    if override:
        return override
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    project = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    return os.path.join(config, "projects", re.sub(r"[^A-Za-z0-9]", "-", project), "memory")


def _stale_memory_warnings():
    """One preflight line per memory file that restates the old commit rule. An unreadable
    memory folder says so; a missing one is the normal case and adds nothing."""
    mem_dir = _project_memory_dir()
    if not os.path.isdir(mem_dir):
        return []
    try:
        names = sorted(n for n in os.listdir(mem_dir) if n.lower().endswith(".md"))[:MEMORY_SCAN_MAX_FILES]
    except OSError as exc:
        return ["- could not read the memory folder %s (%s), so memories were not checked "
                "against the commit rule." % (mem_dir, type(exc).__name__)]
    found = []
    unread = []
    for name in names:
        try:
            text = _read_text(os.path.join(mem_dir, name))
        except (OSError, UnicodeDecodeError) as exc:
            unread.append("%s (%s)" % (name, type(exc).__name__))
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if _STALE_COMMIT_MEMORY_RE.search(line):
                found.append("%s:%d \"%s\"" % (name, lineno, line.strip()[:120]))
                break
    out = []
    if found:
        out.append(
            "- a saved memory restates the old commit rule, which the current one replaced: "
            + "; ".join(found)
            + " (in %s). A memory that contradicts a house rule is stale: follow the rule, tell "
            "the user about the conflict, and offer to delete or correct the memory." % mem_dir
        )
    if unread:
        out.append(
            "- could not read memory file(s) %s, so they were not checked against the commit "
            "rule." % ", ".join(unread)
        )
    return out


def _preflight_warnings():
    """Gaps that should be visible in-session, not just discoverable via /house-rules:doctor.

    Checked here (SessionStart, once) rather than in guard/scope (every call): none of these
    are the guard's job, and they should not cost anything on the hot path. Only genuine gaps
    produce a line - a clean machine adds nothing to the injection.
    """
    warnings = []
    if _sys.version_info < (3, 8):
        warnings.append(
            f"- running on Python {_sys.version.split()[0]}, older than the 3.8 this plugin "
            "targets. Handlers may behave unexpectedly."
        )
    if shutil.which("git") is None:
        warnings.append("- git is not on PATH. Nothing here can be committed or inspected.")
    if platform.system() == "Windows" and not (
        shutil.which("sh") or os.path.exists(r"C:\Program Files\Git\bin\sh.exe")
    ):
        warnings.append(
            "- no sh.exe found (Git for Windows not installed or not on PATH). run.sh, and "
            "therefore every hook, cannot execute at all on this machine."
        )
    warnings.extend(_stale_memory_warnings())
    if not warnings:
        return ""
    return (
        "\n\n---\n\nPreflight gaps found on this machine:\n"
        + "\n".join(warnings)
        + "\n\nRun /house-rules:doctor for the install command for each gap.\n"
    )


# The voice is a preference, so it gets a lever - but it ships ON, for the same reason the
# decision trace does: a setting nobody enables until they are already unhappy is not a setting.
# Off removes only the "### The voice" subsection; the clear-writing rule above it is not a
# preference and always loads. Since #245 the voice lives in rules/clear-writing.md (showrule).
_VOICE_HEADING = "### The voice"


def _apply_voice_toggle(body):
    if os.environ.get("HOUSE_RULES_VOICE", "on").strip().lower() not in _TRACE_OFF:
        return body
    start = body.find(_VOICE_HEADING)
    if start == -1:
        # The section this is meant to remove is gone, which means the rules text moved and this
        # toggle now silently does nothing. Say so rather than pretending it worked.
        sys.stderr.write(
            "house-rules: HOUSE_RULES_VOICE=off, but the %r section was not found in "
            "the rules - the toggle had no effect.\n" % _VOICE_HEADING
        )
        return body
    nxt = body.find("\n## ", start)
    return body[:start] + (body[nxt + 1 :] if nxt != -1 else "")


def _drop_section(body, heading):
    """body without the `## ` section that starts at heading (and its ### subsections)."""
    start = body.find(heading)
    if start == -1:
        sys.stderr.write("house-rules: the %r section was not found, so it was not removed.\n" % heading)
        return body
    nxt = body.find("\n## ", start + len(heading))
    return body[:start] + (body[nxt + 1:] if nxt != -1 else "")


def _plugin_root():
    return os.path.normpath(os.path.join(SCRIPTS_DIR, ".."))


def _version_tuple(text):
    parts = []
    for piece in str(text).split("."):
        m = re.match(r"\d+", piece)
        parts.append(int(m.group()) if m else 0)
    return tuple(parts)


def _rules_root(needed):
    """(root, note): the plugin folder whose rules SessionStart should load.

    A session starts on the folder the harness resolved at launch. If an update lands during
    that same SessionStart (versioncheck, last in hooks.json), inject and showrule already ran
    from the old folder, so a session carried the old rules beside the new checks (issue #252).
    So: use installed_plugins.json's installPath when it exists, is newer by version, and has
    every file in `needed` (paths under rules/); otherwise this folder. `note` is one line, or
    "" when nothing differs. It is never silent when the answer could not be worked out.
    """
    own = _plugin_root()
    path = _installed_plugins_path()
    if not os.path.isfile(path):
        return own, "could not check for newer rules: %s does not exist, so this folder's rules (%s) were loaded" % (path, own)
    try:
        data = json.loads(_read_text(path))
        plugins = data.get("plugins", {}) if isinstance(data, dict) else {}
        entry = None
        for plugin_id, entries in sorted(plugins.items()):
            if plugin_id.split("@", 1)[0] != _VC_PLUGIN_NAME:
                continue
            if isinstance(entries, dict):
                entries = [entries]
            entry = next((e for e in entries if isinstance(e, dict) and e.get("installPath")), None)
            break
    except Exception as exc:
        return own, "could not check for newer rules: installed_plugins.json is unreadable (%s), so this folder's rules (%s) were loaded" % (type(exc).__name__, own)
    if entry is None:
        return own, "could not check for newer rules: installed_plugins.json has no installPath for %s, so this folder's rules (%s) were loaded" % (_VC_PLUGIN_NAME, own)
    new_root = os.path.normpath(entry["installPath"])
    if os.path.realpath(new_root) == os.path.realpath(own):
        return own, ""
    try:
        new_version = str(entry.get("version", "")) or _plugin_version_of(new_root)
    except Exception as exc:
        return own, "could not check for newer rules: no version for %s (%s), so this folder's rules (%s) were loaded" % (new_root, type(exc).__name__, own)
    own_version = _plugin_version()
    if not new_version or _version_tuple(new_version) <= _version_tuple(own_version):
        return own, ""
    missing = [n for n in needed if not os.path.isfile(os.path.join(new_root, "rules", n))]
    if missing:
        return own, "newer rules %s are installed at %s but lack rules/%s, so this folder's %s rules were loaded" % (
            new_version, new_root, ", rules/".join(missing), own_version or "unknown")
    return new_root, "loaded the rules from house-rules %s (%s), not this session's %s, because an update installed it after this session started" % (
        new_version, new_root, own_version or "unknown")


def _plugin_version_of(root):
    return json.loads(_read_text(os.path.join(root, ".claude-plugin", "plugin.json"))).get("version", "") or ""


def _expand_detail_paths(text, root=None):
    """Write every plugin path as <plugin>/... and state the absolute plugin root once, so the
    injected size does not grow with the install path's length or the number of pointers."""
    root = root or _plugin_root()
    if "${CLAUDE_PLUGIN_ROOT}" not in text:
        return text
    text = text.replace("${CLAUDE_PLUGIN_ROOT}", "<plugin>")
    return "<plugin> in the paths below is the plugin root: %s\n\n%s" % (root, text)


ONCE_MAX_AGE_SECONDS = 86400


def _once_sweep():
    """Delete one-message-off markers untouched for a day (a crashed session's leftover). A fresh one stays,
    so a resumed session keeps its off. Only files named like a marker are looked at."""
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    try:
        names = os.listdir(config)
    except OSError as exc:
        sys.stderr.write("house-rules: could not list %s to clean old one-message-off markers (%s).\n" % (config, exc))
        return
    for name in names:
        if not _ONCE_NAME_RE.fullmatch(name):
            continue
        path = os.path.join(config, name)
        try:
            if time.time() - os.path.getmtime(path) > ONCE_MAX_AGE_SECONDS:
                os.remove(path)
        except OSError as exc:
            sys.stderr.write("house-rules: could not clean the old marker %s (%s).\n" % (path, exc))


def event_inject():
    _once_sweep()
    _session_sweep(_PAYLOAD_CACHE)
    root, note = _rules_root(("house-rules.md",))
    rules_path = os.path.join(root, "rules", "house-rules.md")

    try:
        body = _read_text(rules_path)
    except OSError:
        emit(
            {
                "systemMessage": "house-rules plugin: cannot read rules/house-rules.md. "
                "The rules were NOT loaded into this session."
            }
        )
        return 0

    body = body.replace("\r\n", "\n")
    # The <!-- subagent --> markers are a build-time signal for _subagent_core() (which
    # sections of this same file to re-inject at a subagent's own SubagentStart), not
    # something the main session needs to read - stripping them here keeps this file the
    # single source for both without paying for the markers twice.
    # That strip is delegation's knowledge, so it is a hook registered under "inject" on
    # SESSION_START_HOOKS: each takes the rules text and returns it.
    for fn in _session_start_hooks("inject"):
        body = fn(body)
    if not body.strip():
        emit(
            {
                "systemMessage": "house-rules plugin: rules/house-rules.md is empty. "
                "The rules were NOT loaded into this session."
            }
        )
        return 0

    # The rules text names its detail files as ${CLAUDE_PLUGIN_ROOT}/rules/detail/<file>.md -
    # that variable is expanded by the harness in hooks.json's own command strings, but this
    # text is going into additionalContext, which nothing expands. The root is stated once
    # rather than substituted into every pointer: 26 copies of a long install path pushed this
    # past its size margin on a CI runner whose checkout path was merely 26 chars longer.
    body = _expand_detail_paths(body, root)
    if not _builders_enabled():
        body = _drop_section(body, "## Once the approach is decided, delegate the execution")

    preamble = (
        "The following are the user standing house rules. They apply to every project and "
        "override default behaviour. A PreToolUse hook also refuses destructive commands, "
        "naming the safe way, and refuses commit/push/merge on `main`. "
        "That hook is a backstop, not "
        "permission to skip asking first. Machine profile: injected separately.\n\n"
    )

    out = {
        "suppressOutput": True,
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": preamble + body + ("\n\n" + _mode_note() if _mode_note() else ""),
        },
    }
    if note:
        out["systemMessage"] = "house-rules plugin: " + note + "."
    emit(out)
    return 0


# ---------------------------------------------------------------------------------------
# showrule — the "Show, don't tell" rule, injected by its own SessionStart entry for the same
# reason profile was split out: house-rules.md was 47 chars from inject's size margin when the
# rule was approved (issue #224). Full rationale: rules/detail/show-dont-tell.md.
# ---------------------------------------------------------------------------------------


# The rules loaded in their own slot, in order: show-dont-tell (#225) and clear-writing (#245).
SHOWRULE_FILES = (("show-dont-tell.md", "show-don't-tell"), ("clear-writing.md", "clear-writing"))


def event_showrule():
    root, note = _rules_root(tuple(n for n, _ in SHOWRULE_FILES))
    bodies, missing = [], []
    for name, label in SHOWRULE_FILES:
        if name == "show-dont-tell.md" and not _loop_enabled():
            continue  # speed switches: the design loop is off, so its rule text is not loaded
        try:
            body = _read_text(os.path.join(root, "rules", name)).replace("\r\n", "\n")
        except OSError:
            missing.append("cannot read rules/%s, so the %s rule was NOT loaded" % (name, label))
            continue
        if not body.strip():
            missing.append("rules/%s is empty, so the %s rule was NOT loaded" % (name, label))
            continue
        bodies.append(_apply_voice_toggle(body) if name == "clear-writing.md" else body)
    if not bodies:
        emit({"systemMessage": "house-rules plugin: " + "; ".join(missing + ([note] if note else [])) + "."})
        return 0
    out = {"suppressOutput": True, "hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": "Standing house rules, loaded separately from the rest:\n\n"
        + _expand_detail_paths("\n\n".join(bodies), root)}}
    if missing or note:
        out["systemMessage"] = "house-rules plugin: " + "; ".join(missing + ([note] if note else [])) + "."
    emit(out)
    return 0


# ---------------------------------------------------------------------------------------
# profile — a third SessionStart handler, split out of inject in 2.17.1 (docs/6-decisions/Decisions.md,
# 2026-09-22): the per-hook additionalContext limit is 10,000 chars, and a recorded
# rules/environment.md can by itself be large enough that appending it to inject's own text
# risked pushing inject over the limit. Registered with no matcher gate of its own (SessionStart
# only), right after inject in hooks.json, so a failure here can never take inject down with it.
# ---------------------------------------------------------------------------------------


def event_profile():
    here = SCRIPTS_DIR
    envfile = os.environ.get("HOUSE_RULES_ENV_FILE") or os.path.join(
        here, "..", "rules", "environment.md"
    )

    try:
        envbody = _read_text(envfile).replace("\r\n", "\n")
    except OSError:
        envbody = ""

    if not envbody.strip():
        # rules/environment.md is machine-local and gitignored (F2) - a fresh clone has none,
        # so this is not an edge case to apologize for, it is the normal first run on a new
        # machine. Runtime detection is the source of truth here, not a hardcoded default.
        envbody = (
            "NOT RECORDED YET as a hand-verified file - the section below is what this "
            "session detected at runtime instead.\n\n" + _detect_environment()
        )

    preamble = (
        "The machine profile, as recorded (rules/house-rules.md is injected separately by "
        "the inject hook). The first rule says to build for what is written here rather "
        "than what seems likely:\n\n"
    )

    preflight = _preflight_warnings()

    handover_block = ""
    if os.environ.get("CLAUDE_CODE_REMOTE"):
        # Only a remote session's tool-calls run somewhere other than the user's own machine, so
        # this is the only case where "the machine I execute on" and "the machine a handed-over
        # command targets" can differ. A local session must add zero text and zero cost here -
        # the two questions are the same one there, already answered by envbody above.
        handover_file = os.environ.get("HOUSE_RULES_HANDOVER_TARGET_FILE") or os.path.join(
            here, "..", "rules", "handover-target.md"
        )
        try:
            handover_body = _read_text(handover_file).replace("\r\n", "\n")
        except OSError:
            handover_body = ""

        if handover_body.strip():
            handover_block = (
                "\n\n---\n\nThe human's own machine (for anything I hand over to them), as "
                "recorded. Recorded? Build for exactly that; its hardware, not the sandbox's, is "
                "the local build budget:\n\n" + handover_body
            )
        else:
            handover_block = (
                "\n\n---\n\nThis session is remote: the machine profile above is the sandbox "
                "hook.py runs on, not necessarily the user's own machine. Before the first "
                "command I hand over, find out theirs - check docs/example-environment.md if "
                "present (say it's inferred, and from when, not confirmed), or ask - then "
                "record the confirmed answer into rules/handover-target.md so a later session "
                "does not have to ask again. Ask for their hardware too (CPU, RAM, GPU and "
                "VRAM, free disk) and their Claude plan: that hardware, not the sandbox's, is "
                "the local build budget.\n"
            )

        # Remote-session branch and git-identity notes are the safe git part's; each one
        # registered under "profile" on SESSION_START_HOOKS returns its text ("" for none).
        for fn in _session_start_hooks("profile"):
            handover_block += fn()

    # Truncate only the environment body if it runs the whole thing over budget - preflight
    # warnings and the remote handover-target block are never the part that gets cut, since
    # either one going missing silently would hide something actionable, not just verbose.
    fixed_len = len(preamble) + len(preflight) + len(handover_block)
    env_budget = max(0, PROFILE_SOFT_LIMIT - fixed_len)
    trimmed_envbody = _truncate_with_notice(envbody, env_budget, envfile)
    full = preamble + trimmed_envbody + preflight + handover_block

    emit(
        {
            "suppressOutput": True,
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": full,
            },
        }
    )
    return 0


# ---------------------------------------------------------------------------------------
# standards — a second SessionStart handler. Selects and injects the vendored per-ecosystem
# coding standards docs from rules/standards/. Separate hook entry from inject on purpose:
# rules injection must never be able to fail on account of standards detection.
# ---------------------------------------------------------------------------------------

STANDARDS_SKIP_DIRS = {"node_modules", "Library", "Temp", "obj", "bin", ".git"}

STANDARDS_GOVERNS = {
    "coding-philosophy": "applies to all languages and stacks",
    "csharp-unity-standards": "governs C# and Unity code",
    "web-js-ts-node-standards": "governs HTML, CSS, JS, TS and Node code",
}


def _standards_scan_dirs(root):
    """Repo root plus one level of subdirectories, skipping the usual heavy/vendor dirs.

    Depth is exactly one, never recursive - walking node_modules/ or Unity's Library/ is slow
    enough to be felt at every session start.
    """
    dirs = [root]
    try:
        for name in sorted(os.listdir(root)):
            if name in STANDARDS_SKIP_DIRS:
                continue
            full = os.path.join(root, name)
            if os.path.isdir(full):
                dirs.append(full)
    except OSError as exc:
        sys.stderr.write(
            "house-rules standards: could not scan %r (%s); any markers below it were "
            "not seen.\n" % (root, exc)
        )
    return dirs


def _has_unity_markers(d):
    if os.path.exists(os.path.join(d, "ProjectSettings", "ProjectVersion.txt")):
        return True
    if os.path.isdir(os.path.join(d, "Assets")):
        return True
    try:
        for name in os.listdir(d):
            if name.lower().endswith(".csproj"):
                return True
    except OSError as exc:
        sys.stderr.write(
            "house-rules standards: could not list %r (%s); treating it as having no "
            "Unity markers, which may be wrong.\n" % (d, exc)
        )
    return False


def _has_node_markers(d):
    return any(
        os.path.exists(os.path.join(d, name))
        for name in ("package.json", "tsconfig.json", "deno.json")
    )


def _unity_markers_in_parent(project_dir):
    """True when project_dir is itself a Unity project's Assets/ folder.

    Why and how: doc-ref 0d4d docs/4-systems/hook-engine.md (Invariants).
    """
    normalized = os.path.normpath(project_dir)
    if os.path.basename(normalized) != "Assets":
        return False
    parent = os.path.dirname(normalized)
    if not parent or parent == normalized:
        return False
    if os.path.exists(os.path.join(parent, "ProjectSettings", "ProjectVersion.txt")):
        return True
    try:
        for name in os.listdir(parent):
            if name.lower().endswith(".csproj"):
                return True
    except OSError as exc:
        sys.stderr.write(
            "house-rules standards: could not list the parent directory %r (%s); treating "
            "it as having no Unity markers, which may be wrong.\n" % (parent, exc)
        )
    return False


def _standards_location_phrase(d, root):
    if os.path.abspath(d) == os.path.abspath(root):
        return "at the repo root"
    rel = os.path.relpath(d, root).replace(os.sep, "/")
    return f"in `{rel}/`"


def event_standards():
    try:
        here = SCRIPTS_DIR
        standards_dir = os.path.join(here, "..", "rules", "standards")
        project_dir = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()

        override_path = os.path.join(project_dir, ".claude", "standards")
        selected = []  # list of (stem, reason)

        if os.path.isfile(override_path):
            try:
                lines = _read_text(override_path).replace("\r\n", "\n").splitlines()
            except OSError:
                lines = []
            for line in lines:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                selected.append((line, "named in `.claude/standards`"))
        else:
            selected.append(("coding-philosophy", "always applies"))
            dirs = _standards_scan_dirs(project_dir)
            unity_dir = None
            node_dir = None
            for d in dirs:
                if unity_dir is None and _has_unity_markers(d):
                    unity_dir = d
                if node_dir is None and _has_node_markers(d):
                    node_dir = d

            scan_root = project_dir
            assets_note = None
            if unity_dir is None and _unity_markers_in_parent(project_dir):
                # project_dir IS a Unity project's Assets/ folder - rescan from the real
                # project root one level up, so sibling Node services (e.g. a `controller/`
                # or `relay/` next to Assets/) are seen too, not just the Unity markers.
                scan_root = os.path.dirname(os.path.normpath(project_dir))
                assets_note = "this project's root is a Unity project's `Assets/` folder"
                dirs = _standards_scan_dirs(scan_root)
                for d in dirs:
                    if unity_dir is None and _has_unity_markers(d):
                        unity_dir = d
                    if node_dir is None and _has_node_markers(d):
                        node_dir = d

            if unity_dir is not None:
                where = _standards_location_phrase(unity_dir, scan_root)
                reason = f"Unity project markers were found {where}"
                if assets_note:
                    reason += f" ({assets_note})"
                selected.append(("csharp-unity-standards", reason))
            if node_dir is not None:
                where = _standards_location_phrase(node_dir, scan_root)
                reason = f"Node markers were found {where}"
                if assets_note:
                    reason += " (searched from the Unity project root, not this Assets/ folder)"
                selected.append(("web-js-ts-node-standards", reason))

        if not selected:
            return 0

        bodies = []
        missing = []
        for stem, reason in selected:
            path = os.path.join(standards_dir, f"{stem}.md")
            try:
                text = _read_text(path).replace("\r\n", "\n")
            except OSError:
                missing.append(stem)
                continue
            bodies.append((stem, reason, text))

        ecosystem = [(s, r) for s, r, _ in bodies if s != "coding-philosophy"]
        has_philosophy = any(s == "coding-philosophy" for s, _, _ in bodies)

        preamble_parts = []
        if ecosystem:
            n = len(ecosystem)
            word = "One" if n == 1 else "Two"
            plural = "" if n == 1 else "s"
            verb = "applies" if n == 1 else "apply"
            preamble_parts.append(
                f"{word} coding standards document{plural} {verb} to this project."
            )
            for stem, reason in ecosystem:
                governs = STANDARDS_GOVERNS.get(stem, "governs its own languages")
                preamble_parts.append(f"`{stem}.md` {governs} — selected because {reason}.")
            if n > 1:
                preamble_parts.append(
                    "Each governs its own languages; do not apply one stack's conventions to "
                    "the other's files."
                )
            if has_philosophy:
                preamble_parts.append("`coding-philosophy.md` applies to all of it.")
        elif has_philosophy:
            preamble_parts.append(
                "Only `coding-philosophy.md` applies to this project — no ecosystem-specific "
                "markers were found."
            )

        result = {}
        if bodies:
            sections = [f"### {stem}.md\n\n{text}" for stem, _, text in bodies]
            content = " ".join(preamble_parts) + "\n\n---\n\n" + "\n\n---\n\n".join(sections)
            # The Unity core points at rules/standards/csharp-unity-detail.md by the same
            # ${CLAUDE_PLUGIN_ROOT} spelling house-rules.md uses; nothing expands it inside
            # additionalContext, so resolve it here (a no-op when no document uses it).
            content = _expand_detail_paths(content)
            result["hookSpecificOutput"] = {
                "hookEventName": "SessionStart",
                "additionalContext": content,
            }
        if missing:
            named = ", ".join(f"{m}.md" for m in missing)
            result["systemMessage"] = (
                f"house-rules plugin: could not load {named} — named in .claude/standards but "
                "not found in rules/standards/."
            )

        if not result:
            return 0
        emit(result)
        return 0
    except Exception:
        emit(
            {
                "systemMessage": "house-rules plugin: the coding-standards selector hit an "
                "internal error. No standards documents were injected for this session."
            }
        )
        return 0


# ---------------------------------------------------------------------------------------
# versioncheck — a fifth SessionStart handler. Why three version copies, and why guard holds a
# marker for this: docs/architecture.md, "versioncheck checks three copies of the version".
# ---------------------------------------------------------------------------------------

# A fork of this repo under a different owner should point this at its own copy - hence the
# env override rather than only a hardcoded constant.
_GITHUB_PLUGIN_JSON_URL = (
    "https://raw.githubusercontent.com/Ajw2003/AjsClaudeCodeTools/main/"
    "claude-house-rules/plugins/house-rules/.claude-plugin/plugin.json"
)
_GITHUB_FETCH_TIMEOUT = 4.0

# Relative to a marketplace clone's root (~/.claude/plugins/marketplaces/<name>/...) - matches
# the "source" field the plugin's own .claude-plugin/marketplace.json declares for itself.
_MARKETPLACE_PLUGIN_JSON_REL = os.path.join(
    "claude-house-rules", "plugins", "house-rules", ".claude-plugin", "plugin.json"
)


def _version_check_enabled():
    return os.environ.get("HOUSE_RULES_VERSION_CHECK", "on").strip().lower() not in _TRACE_OFF


def _marketplace_plugin_json_path(problems):
    """The marketplace clone's plugin.json, or "" if none found (see docs/architecture.md)."""
    marketplaces_root = os.path.join(
        os.path.expanduser("~"), ".claude", "plugins", "marketplaces"
    )
    try:
        names = sorted(os.listdir(marketplaces_root)) if os.path.isdir(marketplaces_root) else []
    except OSError as exc:
        problems.append(
            "could not list ~/.claude/plugins/marketplaces (%s)" % type(exc).__name__
        )
        return ""
    for market in names:
        candidate = os.path.join(marketplaces_root, market, _MARKETPLACE_PLUGIN_JSON_REL)
        if os.path.isfile(candidate):
            return candidate
    return ""


def _marketplace_version(problems):
    override = os.environ.get("HOUSE_RULES_VC_MARKETPLACE")
    if override is not None:
        return override
    path = _marketplace_plugin_json_path(problems)
    if not path:
        return ""
    try:
        return json.loads(_read_text(path)).get("version", "") or ""
    except Exception as exc:
        problems.append(
            "could not read the marketplace clone's plugin.json (%s)" % type(exc).__name__
        )
        return ""


_RAW_URL_RE = re.compile(
    r"^https://raw\.githubusercontent\.com/([^/]+)/([^/]+)/([^/]+)/(.+)$"
)


def _github_api_url(raw_url):
    """The contents-API URL for the same owner/repo/ref/path as a raw.githubusercontent URL, or
    "" if raw_url is not in that shape. Derived, not a second constant, so a fork's
    HOUSE_RULES_VC_GITHUB_URL gets a working fallback without setting anything else."""
    override = os.environ.get("HOUSE_RULES_VC_GITHUB_API_URL")
    if override:
        return override
    m = _RAW_URL_RE.match(raw_url)
    if not m:
        return ""
    owner, repo, ref, path = m.groups()
    return "https://api.github.com/repos/%s/%s/contents/%s?ref=%s" % (owner, repo, path, ref)


def _fetch_version(url, headers, timeout):
    import urllib.request

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8", "replace"))
    return data.get("version", "") or ""


def _describe_fetch_error(exc):
    detail = str(getattr(exc, "reason", "") or exc).strip()
    if len(detail) > 120:
        detail = detail[:117] + "..."
    return "%s: %s" % (type(exc).__name__, detail) if detail else type(exc).__name__


def _vc_branch_ref(problems):
    """The branch the house-rules marketplace is pinned to (tools/use_branch.py adds it as
    owner/repo#<branch>), or "" for the default branch. Read from known_marketplaces.json beside
    installed_plugins.json; unreadable counts as the default branch."""
    path = os.path.join(os.path.dirname(_installed_plugins_path()), "known_marketplaces.json")
    if not os.path.isfile(path):
        return ""
    try:
        entry = json.loads(_read_text(path)).get(_VC_DEFAULT_MARKETPLACE) or {}
    except Exception as exc:
        problems.append("could not read known_marketplaces.json (%s), so main was used" % type(exc).__name__)
        return ""
    src = entry.get("source") if isinstance(entry.get("source"), dict) else {}
    return src.get("ref") or entry.get("ref") or ""


def _github_urls(ref):
    """(raw URL, contents-API URL) for plugin.json on `ref`, or on main when ref is ""."""
    raw_url = os.environ.get("HOUSE_RULES_VC_GITHUB_URL") or _GITHUB_PLUGIN_JSON_URL
    if not ref:
        return raw_url, _github_api_url(raw_url)
    from urllib.parse import quote

    m = _RAW_URL_RE.match(raw_url)
    if not m:
        return raw_url, ""
    owner, repo, _main, path = m.groups()
    # a branch name holds "/", so the raw URL spells it refs/heads/<branch> and the API takes it quoted
    return ("https://raw.githubusercontent.com/%s/%s/refs/heads/%s/%s" % (owner, repo, ref, path),
            "https://api.github.com/repos/%s/%s/contents/%s?ref=%s" % (owner, repo, path, quote(ref, safe="")))


def _github_version(problems, ref=""):
    """GitHub's published version, on the marketplace's branch when it is pinned to one (#535 QA:
    a branch build compared with main was told to update down). raw.githubusercontent first, then
    the contents API, both inside one _GITHUB_FETCH_TIMEOUT budget. Two routes because some
    sandboxes reset connections to raw.githubusercontent.com while api.github.com works
    (docs/architecture.md, "versioncheck checks three copies of the version"). Each failed route
    goes into problems."""
    override = os.environ.get("HOUSE_RULES_VC_GITHUB")
    if override is not None:
        return override
    import time

    deadline = time.monotonic() + _GITHUB_FETCH_TIMEOUT
    raw_url, api_url = _github_urls(ref)
    failures = []
    try:
        return _fetch_version(raw_url, {}, _GITHUB_FETCH_TIMEOUT)
    except Exception as exc:
        failures.append("raw.githubusercontent.com (%s)" % _describe_fetch_error(exc))

    remaining = deadline - time.monotonic()
    if not api_url:
        failures.append("no GitHub API fallback (HOUSE_RULES_VC_GITHUB_URL is not a raw URL)")
    elif remaining < 0.5:
        failures.append("GitHub API not tried (the %gs budget ran out)" % _GITHUB_FETCH_TIMEOUT)
    else:
        try:
            return _fetch_version(
                api_url, {"Accept": "application/vnd.github.raw"}, remaining
            )
        except Exception as exc:
            failures.append("api.github.com (%s)" % _describe_fetch_error(exc))

    problems.append(
        "could not reach GitHub to check the published version - %s" % "; ".join(failures)
    )
    return ""


_VC_SESSION_ID_RE = re.compile(r'"session_id"\s*:\s*"((?:[^"\\]|\\.)*)"')


def _vc_session_id(payload):
    m = _VC_SESSION_ID_RE.search(payload or "")
    if not m:
        return ""
    return m.group(1).replace('\\"', '"').replace("\\\\", "\\").strip()


def _outdated_marker_path(session_id):
    if not session_id:
        return ""
    safe = re.sub(r"[^0-9A-Za-z_-]", "_", session_id)[:100]
    return os.path.join(tempfile.gettempdir(), "house-rules-outdated-%s.json" % safe)


def _write_outdated_marker(session_id, reasons):
    path = _outdated_marker_path(session_id)
    if not path:
        return
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"reasons": reasons}, f)
    except OSError as exc:
        sys.stderr.write(
            "house-rules versioncheck: could not write the session marker (%s); the guard "
            "prompt on the first shell command will not fire, only the SessionStart "
            "warning.\n" % exc
        )


def _read_and_clear_outdated_marker(session_id):
    """Read this session's out-of-date marker once, then delete it.

    Consumed rather than merely read, so the guard prompt it drives fires on the first
    Bash/PowerShell call of the session only - not every call after it, which would make
    every command in an out-of-date session carry an extra prompt instead of one.
    """
    path = _outdated_marker_path(session_id)
    if not path or not os.path.isfile(path):
        return None
    try:
        data = json.loads(_read_text(path))
    except Exception:
        data = None
    try:
        os.remove(path)
    except OSError as exc:
        # Not fatal - the marker just lingers and gets ignored by every future session, whose
        # own session_id will not match its filename. Worth a line so a permissions problem on
        # the temp dir is not invisible, but never worth failing the command over.
        sys.stderr.write(
            "house-rules guard: could not remove the out-of-date marker %r (%s); it will be "
            "ignored on future calls anyway.\n" % (path, exc)
        )
    return data


_VC_PLUGIN_NAME = "house-rules"
_VC_DEFAULT_MARKETPLACE = "aj-house-rules"
# One budget for every update command together. hooks.json gives versioncheck 90 s, so this
# leaves the version reads and the re-check room to finish inside it.
_VC_UPDATE_BUDGET = 60.0


def _auto_update_enabled():
    return os.environ.get("HOUSE_RULES_AUTO_UPDATE", "on").strip().lower() not in _TRACE_OFF


def _installed_plugins_path():
    return os.environ.get("HOUSE_RULES_VC_INSTALLED_PLUGINS_JSON") or os.path.join(
        os.path.expanduser("~"), ".claude", "plugins", "installed_plugins.json"
    )


def _installed_on_disk(problems):
    """(plugin id, versions) for house-rules as installed_plugins.json records it.

    This is what the NEXT session will load. _plugin_version() is the copy running right now,
    which stays the same until Claude Code restarts, even after an update (a /clear does not
    reload it). Comparing only the running copy is what made versioncheck ask for an update
    that was already installed (docs/6-decisions/Decisions.md, 2026-09-26).
    """
    path = _installed_plugins_path()
    if not os.path.isfile(path):
        return "", []
    try:
        data = json.loads(_read_text(path))
    except Exception as exc:
        problems.append("could not read installed_plugins.json (%s)" % type(exc).__name__)
        return "", []
    plugins = data.get("plugins", {}) if isinstance(data, dict) else {}
    for plugin_id, entries in sorted(plugins.items()):
        if plugin_id.split("@", 1)[0] != _VC_PLUGIN_NAME:
            continue
        if isinstance(entries, dict):
            entries = [entries]
        versions = [
            e.get("version", "")
            for e in entries
            if isinstance(e, dict) and e.get("version")
        ]
        return plugin_id, versions
    return "", []


def _claude_command():
    """The argv prefix that runs the `claude` CLI, or [] if it is not on PATH.
    HOUSE_RULES_VC_CLAUDE (a JSON list) replaces it, so verify.py never runs a real update."""
    override = os.environ.get("HOUSE_RULES_VC_CLAUDE")
    if override:
        return json.loads(override)
    found = shutil.which("claude")
    return [found] if found else []


def _tail(text, limit=300):
    text = " ".join((text or "").split())
    return text if len(text) <= limit else "..." + text[-(limit - 3):]


def _run_update_commands(commands):
    """Run each `claude ...` command in order inside _VC_UPDATE_BUDGET, stopping at the first
    failure. Returns (log lines, error or "")."""
    import subprocess

    try:
        base = _claude_command()
    except ValueError as exc:
        return [], "HOUSE_RULES_VC_CLAUDE is not a JSON list (%s)" % exc
    if not base:
        return [], "the `claude` command is not on PATH for this hook"
    deadline = _time.monotonic() + _VC_UPDATE_BUDGET
    log = []
    for args in commands:
        shown = "claude " + " ".join(args)
        remaining = deadline - _time.monotonic()
        if remaining < 1:
            return log, "ran out of time before `%s`" % shown
        try:
            proc = subprocess.run(
                base + args,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=remaining,
            )
        except subprocess.TimeoutExpired:
            return log, "`%s` did not finish within %gs" % (shown, _VC_UPDATE_BUDGET)
        except OSError as exc:
            return log, "could not start `%s` (%s)" % (shown, exc)
        output = proc.stdout.decode("utf-8", "replace")
        log.append("`%s` exited %d: %s" % (shown, proc.returncode, _tail(output) or "(no output)"))
        if proc.returncode != 0:
            return log, "`%s` failed with exit code %d" % (shown, proc.returncode)
    return log, ""


def _vc_restart_notice(on_disk, running, how):
    """The context for "the right version is on disk, this process just predates it"."""
    return {
        "systemMessage": "house-rules %s is installed%s. This session is still running %s - "
        "start a new session to load it." % (on_disk, how, running),
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": (
                "house-rules %s is installed on this machine%s, but this session is still "
                "running %s: plugins load when Claude Code starts, and a /clear does not reload "
                "them. Nothing needs updating. In your first reply, tell the user in one "
                "sentence that %s is installed and loads when they start a new session. Do not "
                "run any update command, do not ask about updating, and do not stop work."
                % (on_disk, how, running, on_disk)
            ),
        },
    }


def _is_synced_copy():
    """#403: claude.ai cloud sessions load the plugin from a synced copy under
    .../plugins/synced/, not from the marketplace, so `claude plugin update` cannot work."""
    for root in (os.environ.get("CLAUDE_PLUGIN_ROOT", ""), _plugin_root()):
        if "/plugins/synced/" in (root or "").replace("\\", "/"):
            return True
    return False


def event_versioncheck():
    try:
        if not _version_check_enabled():
            return 0

        payload = read_payload()
        session_id = _vc_session_id(payload)

        problems = []
        installed = _plugin_version(problems)
        plugin_id, on_disk = _installed_on_disk(problems)
        market_version = _marketplace_version(problems)
        branch_ref = _vc_branch_ref(problems)
        where = "the %s branch" % branch_ref if branch_ref else "the default branch"
        github_version = _github_version(problems, branch_ref)
        latest = github_version or market_version

        if _is_synced_copy():
            if installed and installed == latest:
                return 0
            line = (
                "house-rules %s is a copy synced from your claude.ai account, so it cannot be "
                "updated by command here%s."
                % (installed or "(version unknown)", "; GitHub has %s" % latest if latest else "")
            )
            emit({
                "systemMessage": line,
                "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": line},
            })
            return 0

        market_name = plugin_id.split("@", 1)[1] if "@" in plugin_id else _VC_DEFAULT_MARKETPLACE
        plugin_ref = plugin_id or "%s@%s" % (_VC_PLUGIN_NAME, market_name)
        update_cmd = "claude plugin update %s" % plugin_ref
        marketplace_cmd = "claude plugin marketplace update %s" % market_name

        marketplace_stale = bool(
            github_version and (not market_version or market_version != github_version)
        )
        if latest and installed != latest and latest in on_disk and not marketplace_stale:
            emit(_vc_restart_notice(latest, installed, ""))
            return 0

        reasons = []
        if installed and market_version and _version_tuple(installed) < _version_tuple(market_version):
            reasons.append(
                "installed copy is %s but the local marketplace clone has %s - run `%s`."
                % (installed, market_version, update_cmd)
            )
        if market_version and github_version and market_version != github_version:
            reasons.append(
                "the local marketplace clone is %s but %s on GitHub has %s - the "
                "marketplace clone itself has not synced. Run `%s`, then `%s`."
                % (market_version, where, github_version, marketplace_cmd, update_cmd)
            )
        elif not market_version and installed and github_version and _version_tuple(installed) < _version_tuple(github_version):
            # The marketplace clone could not be found/read at all - fall back to comparing
            # the installed copy straight against GitHub so a mismatch is still caught.
            reasons.append(
                "installed copy is %s but %s on GitHub has %s (the local "
                "marketplace clone could not be checked). Run `%s`, then `%s`."
                % (installed, where, github_version, marketplace_cmd, update_cmd)
            )

        if not reasons:
            if problems:
                # Said to the model, not only the UI: a systemMessage never reaches the model,
                # so an unverified check used to look identical to a verified one. Still not
                # "out of date" - no banner, no marker (docs/6-decisions/Decisions.md, 2026-09-24).
                out = {
                    "hookSpecificOutput": {
                        "hookEventName": "SessionStart",
                        "additionalContext": (
                            "house-rules versioncheck could not confirm the plugin is current. "
                            "Installed version: %s. What failed: %s. In your first reply this "
                            "session, tell the user in one or two sentences that the plugin's "
                            "freshness could not be checked, naming what failed. This is not an "
                            "out-of-date result - do not ask to update and do not stop work."
                            % (installed or "unknown", "; ".join(problems))
                        ),
                    }
                }
                if trace_enabled():
                    out["systemMessage"] = (
                        "versioncheck: could not fully verify the plugin is current - %s"
                        % "; ".join(problems)
                    )
                emit(out)
            else:
                trace(
                    "versioncheck: installed %s matches the marketplace clone and %s on "
                    "GitHub." % (installed or "unknown", where)
                )
            return 0

        if nobody_present():  # nobody to wait for: no update, no wait/ask banner, no first-command prompt marker
            emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext":
                  "UNATTENDED run: a house-rules update is available and was not applied."}})
            return 0

        # Out of date: update it here rather than asking, then check the result on disk rather
        # than trusting the exit code (docs/6-decisions/Decisions.md, 2026-09-26).
        failure = "automatic updating is switched off (HOUSE_RULES_AUTO_UPDATE=off)"
        log = []
        if _auto_update_enabled():
            commands = []
            if marketplace_stale or not market_version:
                commands.append(["plugin", "marketplace", "update", market_name])
            commands.append(["plugin", "update", plugin_ref])
            log, failure = _run_update_commands(commands)
            after_id, after = _installed_on_disk([])
            if not failure and latest and latest in after:
                if installed == latest:
                    trace(
                        "versioncheck: refreshed the stale marketplace clone; %s was already "
                        "installed and running." % installed
                    )
                else:
                    emit(_vc_restart_notice(latest, installed, " - updated automatically at "
                                            "session start, up from %s" % installed))
                return 0
            if not failure:
                failure = (
                    "the update commands exited 0, but installed_plugins.json lists %s, not %s"
                    % (", ".join(after) or "no house-rules install", latest or "a newer version")
                )

        _write_outdated_marker(session_id, reasons)

        banner_lines = [
            "",
            "=" * 70,
            "HOUSE-RULES PLUGIN IS OUT OF DATE",
            "=" * 70,
            "",
            "versioncheck tried to update the plugin itself at session start and could not "
            "finish: %s." % failure,
        ]
        banner_lines.extend("  %s" % line for line in log)
        banner_lines.extend(
            [
                "",
                "Before doing any other work this session: run the command(s) below yourself, "
                "in order, right now, on this machine - the same machine the check above just "
                "read - and report the real output rather than the command. Do not ask in chat "
                "first: the user has asked for the plugin's own update to just happen, and the "
                "permission prompt the harness puts on your first shell command is where they "
                "say yes or no. Check the result with `claude plugin list`; a reported update "
                "is not a completed one. Once it is installed, tell the user it loads in a new "
                "session (a /clear does not reload plugins) and carry on with their request.",
                "",
                "If they decline that prompt, or this session has no shell tool to run them "
                "with, relay the command(s) instead - through the step-card format, marked "
                "`UNTESTED:` since this hook relayed them and they have not been run on this "
                "machine - then carry on with the rest of the work.",
                "",
            ]
        )
        banner_lines.extend("- %s" % r for r in reasons)
        banner_lines.append("")
        banner_lines.append(
            "As a second, harness-enforced signal in case this context gets missed, the "
            "first Bash/PowerShell command run this session will also carry a permission "
            "prompt repeating this notice, once."
        )
        banner_lines.append("=" * 70)
        emit(
            {
                "systemMessage": "house-rules is out of date and could not update itself: %s."
                % failure,
                "hookSpecificOutput": {
                    "hookEventName": "SessionStart",
                    "additionalContext": "\n".join(banner_lines),
                },
            }
        )
    except Exception as exc:
        emit(
            {
                "systemMessage": "house-rules plugin: the version-freshness check hit an "
                "internal error (%s) and could not run for this session." % type(exc).__name__
            }
        )
    return 0



# ---------------------------------------------------------------------------------------
# scope — UserPromptSubmit. Must not be able to fail: one fixed string, no file read.
# ---------------------------------------------------------------------------------------

SCOPE_REMINDER = (
    # The long form fires on roughly 40% of real prompts, so its size is paid often. It was
    # trimmed from 1,435 chars by merging the two handover bullets: the step-card shape and
    # the per-command fields are one rule from the model's point of view, and stating them
    # separately bought nothing. Every rule the old text carried is still here - this is the
    # same content said once instead of twice, not a shorter list of rules.
    "Standing house rules (full text was injected at session start):\n"
    "- Show, don't tell: plans reach the user as a page to approve; nothing unasked is "
    "built.\n"
    "- Find out what machine you are on and build for that. The coding standards injected "
    "at session start are binding, each governing only its own languages.\n"
    "- Deliver a whole workflow: exact commands to run, nothing left for the user to "
    "configure by hand.\n"
    "- Artifacts are real files in the project directory, not chat and not a temp "
    "directory.\n"
    "- Never hand over a command you have not run where the user will run it. Running "
    "something similar is not running it.\n"
    "- Update the docs tier that changed before this turn ends - state usually - or say why "
    "none did.\n"
    "- No success claim without a run you can quote: evidence before claims, every time.\n"
    "- Commit finished work on your own branch, scoped to the paths you changed; on the "
    "user's branch, branch off first."
)

SCOPE_REMINDER_SHORT = (
    "House rules reminder: update the docs tier that changed; no success claim without a run "
    "you can quote; commit finished work on your own branch. Never hand over a command you "
    "have not run. Build only what was asked - where it is ambiguous, decide and log it."
)

# Prompt text suggesting this turn will involve commands, files, or builds - the case the full
# reminder exists for. Deliberately broad (over-triggering here just means the longer, still-
# correct string fires) - the same "match the extracted field, stay broad within it" posture as
# guard's patterns.
_SCOPE_COMMAND_HINT_RE = re.compile(
    r"\b(run|install|build|deploy|command|script|terminal|shell|powershell|bash|npm|pip|git|"
    r"file|files|folder|directory|write|edit|create|delete|download|test|config|setup)\b",
    re.IGNORECASE,
)

_PROMPT_FIELD_RE = re.compile(r'"prompt"\s*:\s*"(?:[^"\\]|\\.)*"')


def event_scope():
    # UserPromptSubmit: a non-zero exit here ERASES THE USER'S PROMPT. Every failure path -
    # unreadable payload, missing "prompt" key, any exception at all - must fall through to
    # emitting the safe short reminder and exiting 0. Never raise, never exit non-zero.
    reminder = SCOPE_REMINDER_SHORT
    waiting = ""
    try:
        payload = read_payload()
        m = _PROMPT_FIELD_RE.search(payload)
        field = m.group(0) if m else None
        # The prompt links (PROMPT_HOOKS): code that belongs to another part adds its clause
        # to the reminder and/or a note after it. A note from a later hook goes in front of
        # the ones before it; notes are kept as they come so a failing hook loses only its own.
        clauses, notes = [], []
        for fn in PROMPT_HOOKS:
            clause, note = fn(payload, field)
            clauses.append(clause)
            if note:
                notes.insert(0, note)
                waiting = "\n\n".join(notes)
        if m:
            if _SCOPE_COMMAND_HINT_RE.search(field):
                reminder = SCOPE_REMINDER
            reminder = reminder + "".join(clauses)
    except Exception:
        # Whatever went wrong, the safe short reminder still goes out. A non-zero exit or a
        # raise here would ERASE THE USER'S PROMPT, so this recovers rather than reporting.
        reminder = SCOPE_REMINDER_SHORT

    try:
        emit(
            {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": reminder + ("\n\n" + waiting if waiting else ""),
                }
            }
        )
    except Exception:
        emit(
            {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": SCOPE_REMINDER_SHORT,
                }
            }
        )
    return 0


SAVED_CHECK_TIMEOUT = 2.0


def work_saved_elsewhere(root=None):
    """(saved, note): is everything a reset/rebase/restore could lose already somewhere it
    cannot reach? Yes only when the working tree is clean (nothing uncommitted or untracked)
    and no commit reachable from HEAD is missing from every remote-tracking ref (#153).
    The second deliberate subprocess in guard, after the docs check; it runs only when a SAVED
    pattern matched on my branch. Anything it cannot tell is a no, with the reason."""
    import subprocess

    root = root or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    deadline = time.time() + SAVED_CHECK_TIMEOUT

    def git(args):
        left = deadline - time.time()
        if left <= 0:
            raise RuntimeError("the check ran out of time")
        proc = subprocess.run(["git"] + args, cwd=root, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=left)
        if proc.returncode != 0:
            raise RuntimeError("git %s exited %d" % (" ".join(args), proc.returncode))
        return proc.stdout.decode("utf-8", "replace").strip()

    try:
        dirty = git(["status", "--porcelain", "-uall"])
        if dirty:
            n = len(dirty.splitlines())
            return False, "%d uncommitted or untracked file%s would be lost" % (n, "" if n == 1 else "s")
        unpushed = int(git(["rev-list", "--count", "HEAD", "--not", "--remotes"]) or "0")
        if unpushed:
            return False, "%d commit%s on this branch %s not on any remote" % (
                unpushed, "" if unpushed == 1 else "s", "is" if unpushed == 1 else "are")
        return True, None
    except Exception as exc:
        return False, "could not check that the work is saved elsewhere (%s)" % exc



# ---------------------------------------------------------------------------------------
# artifact / runnable — PostToolUse. Narrow: match the file_path field only, never contents.
# ---------------------------------------------------------------------------------------

_FILE_PATH_RE = re.compile(r'"file_path"\s*:\s*"([^"]*)"')

_OUTSIDE_PATTERNS = [
    re.compile(r"[\\/]+\.claude[\\/]+plans[\\/]+", re.IGNORECASE),
    re.compile(r"AppData[\\/]+Local[\\/]+Temp[\\/]+", re.IGNORECASE),
    re.compile(r'(^|[\\/:"])(tmp|temp)[\\/]+', re.IGNORECASE),
    re.compile(r"scratchpad", re.IGNORECASE),
]


def _extract_file_path(payload):
    m = _FILE_PATH_RE.search(payload)
    if not m:
        return None
    path = m.group(1)
    try:
        path = json.loads('"%s"' % path)  # undo JSON escaping: a Windows path arrives with doubled backslashes
    except ValueError:
        path = m.group(1)  # not valid JSON text: keep it as written
    return path


def _is_outside_project(file_path):
    return any(p.search(file_path) for p in _OUTSIDE_PATTERNS)


# The rule is "every artifact lives in the project directory", so this list is every extension a
# document deliverable actually arrives as. It shipped as md|txt only, which meant an .html report
# written to the scratchpad was invisible to the one backstop that exists to catch exactly that -
# a restatement of the rule quietly narrower than the rule. Runnable extensions stay out on
# purpose: a .py in a temp directory is scratch work, and event_runnable already owns that case.
_ARTIFACT_EXT_RE = re.compile(r"\.(md|txt|html|csv|json|svg|pdf)$", re.IGNORECASE)

# Two destination groups within that union: hand-authored documents stay in docs/, but tool
# output (a report, an export, anything from the Artifact tool) goes to docs/generated/ instead
# so docs/ stays readable as documentation rather than mixed with regenerated deliverables.
_DOC_EXT_RE = re.compile(r"\.(md|txt)$", re.IGNORECASE)
_GENERATED_EXT_RE = re.compile(r"\.(html|csv|json|svg|pdf)$", re.IGNORECASE)

ARTIFACT_NOTE = (
    "House rules, artifact custody: that document was written outside the project "
    "directory, so it is not tracked and will not outlive this session. Before you finish "
    "this task, copy it into the project as a real file - {where} - and tell the user the "
    "path. This is a reminder to you; the user was not prompted and does not need to do "
    "anything."
)


def event_artifact():
    try:
        payload = read_payload()
        if not payload:
            # Not "nothing to do" - "could not tell". An empty payload means the check never
            # got its input, which is not the same as a file that did not qualify.
            emit(
                {
                    "systemMessage": "house-rules plugin: the artifact-location reminder got an "
                    "empty payload and did not run for this call."
                }
            )
            return 0
        file_path = _extract_file_path(payload)
        if not file_path:
            return 0
        base = re.split(r"[\\/]", file_path)[-1]
        if not _ARTIFACT_EXT_RE.search(base):
            trace_noop("artifact: %s is not a document extension - not checked." % base)
            return 0
        # The page writing note belongs to the writing part: whatever registered under
        # "artifact" on POST_TOOL_HOOKS is asked, and its notes (if any) are joined.
        page_note = "\n\n".join(n for n in (fn(file_path) for fn in _post_tool_hooks("artifact")) if n)
        if not _is_outside_project(file_path):
            if page_note:
                emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": page_note}})
            else:
                trace_noop("artifact: %s is inside the project - nothing to copy." % base)
            return 0
        if _GENERATED_EXT_RE.search(base):
            where = "docs/generated/ for generated or visual artifacts"
        else:
            where = "docs/ for documents, docs/plans/ for plans"
        emit(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PostToolUse",
                    "additionalContext": ARTIFACT_NOTE.format(where=where)
                    + ("\n\n" + page_note if page_note else ""),
                }
            }
        )
    except Exception:
        emit(
            {
                "systemMessage": "house-rules plugin: the artifact-location reminder hit an "
                "error and is offline for this call."
            }
        )
    return 0


RUNNABLE_NOTE = (
    "House rules, whole workflows: you just created a runnable file. A runnable file you "
    "have not run is a starting point, not a whole workflow. Before you finish this task, "
    "run it and confirm it works, or say why running does not apply. Never hand over a "
    "command you have not run. One clean run is not proof it works: run the parts you "
    "touched twice (the rest once; CI runs it all), since the second run meets the state the "
    "first one left behind, and give it a realistic input "
    "rather than a toy one - a green suite reports only on the cases someone thought to "
    "write. This is a reminder to you; the user was not prompted and does not need to do "
    "anything."
)

_RUNNABLE_EXT_RE = re.compile(
    r"\.(py|js|mjs|cjs|ts|sh|ps1|bat|cmd)$", re.IGNORECASE
)
_RUNNABLE_BARE_RE = re.compile(
    r"^(dockerfile|docker-compose\.ya?ml)$", re.IGNORECASE
)

# A .cs file is not "run" the way a script is - there is no interpreter to invoke - so it never
# matched _RUNNABLE_EXT_RE, and Unity code written by Claude got no PostToolUse nudge at all.
# That gap is exactly what let "should compile" ship unchecked. Handled here rather than as a
# separate hook event: same trigger (PostToolUse on Write), same "never obstruct, never go
# quiet" contract, and it reuses the existing outside-project scratch-work check.
_COMPILED_EXT_RE = re.compile(r"\.cs$", re.IGNORECASE)

COMPILE_NOTE = (
    "House rules, compiled code: you just created a compiled-language file. \"Should compile\" "
    "is a guess, not a result. A hand-rolled stand-in for the real API surface (a fake "
    "UnityEngine, a stub assembly) proves the stand-in compiles, not that this code does. "
    "Compile the real thing with the real compiler before you say it builds: Unity in batch "
    "mode against the real project, or dotnet build/msbuild against the project's own .csproj "
    "- never one generated to make the check pass. Where nothing here can invoke the real "
    "toolchain, say exactly that and hand the code over as UNTESTED: rather than reporting an "
    "outcome the check never produced. This is a reminder to you; the user was not prompted "
    "and does not need to do anything."
)


def event_runnable():
    try:
        payload = read_payload()
        if not payload:
            # Not "nothing to do" - "could not tell". An empty payload means the check never
            # got its input, which is not the same as a file that did not qualify.
            emit(
                {
                    "systemMessage": "house-rules plugin: the run-what-you-wrote reminder got an "
                    "empty payload and did not run for this call."
                }
            )
            return 0
        file_path = _extract_file_path(payload)
        if not file_path:
            return 0
        base = re.split(r"[\\/]", file_path)[-1]
        if _COMPILED_EXT_RE.search(base):
            if _is_outside_project(file_path):
                trace_noop("runnable: %s is outside the project - scratch work, not compiled." % base)
                return 0
            emit(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PostToolUse",
                        "additionalContext": COMPILE_NOTE,
                    }
                }
            )
            return 0
        if not (_RUNNABLE_EXT_RE.search(base) or _RUNNABLE_BARE_RE.match(base)):
            trace_noop("runnable: %s is not a runnable file - nothing to run." % base)
            return 0
        if _is_outside_project(file_path):
            trace_noop("runnable: %s is outside the project - scratch work, not run." % base)
            return 0
        emit(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PostToolUse",
                    "additionalContext": RUNNABLE_NOTE,
                }
            }
        )
    except Exception:
        emit(
            {
                "systemMessage": "house-rules plugin: the run-what-you-wrote reminder hit "
                "an error and is offline for this call."
            }
        )
    return 0



def _plugin_version(problems=None):
    here = SCRIPTS_DIR
    path = os.path.join(here, "..", ".claude-plugin", "plugin.json")
    version = ""
    try:
        version = json.loads(_read_text(path)).get("version", "") or ""
    except Exception as exc:
        if problems is not None:
            problems.append("could not read the plugin version (%s)" % type(exc).__name__)
    return version



def event_promptran():
    """PostToolUse / PostToolUseFailure: a tool call ran, so it was not refused (#149). A
    'waiting' entry for it becomes 'ran', which tells its prompttimer to stop without a decision.
    A 'timed-out' one is removed and reported, because it means an action recorded as refused
    ran anyway - for example through the old dialog, answered after the timer's refusal.
    The waiting-on-you list belongs to the safe git part, so the update itself is the hook
    registered under "promptran" on POST_TOOL_HOOKS; it returns the report text, or "" for none."""
    try:
        payload = read_payload()
        data = json.loads(payload) if payload else None
        if not isinstance(data, dict) or not isinstance(data.get("tool_name"), str):
            return 0
        for fn in _post_tool_hooks("promptran"):
            text = fn(data)
            if text:
                emit({"systemMessage": text, "hookSpecificOutput": {
                    "hookEventName": data.get("hook_event_name") or "PostToolUse", "additionalContext": text}})
    except Exception as exc:
        sys.stderr.write("house-rules promptran: could not update the waiting-on-you list (%s: %s).\n"
                         % (type(exc).__name__, exc))
    return 0


# ---------------------------------------------------------------------------------------
# Shared by more than one part (#358, step 2b). A part may not import another part, so what the
# safe git part and the docs part (or the code still in hook.py) both read lives here, moved
# verbatim from hook.py.
# ---------------------------------------------------------------------------------------

# One shell word: quoted runs may hold spaces, so -c user.name="Edens Agent" is one word (#189).
_WORD = r"""(?:"[^"]*"|'[^']*'|[^\s"'])+"""
# `git` plus any run of global options before the subcommand.
# Why the alternation's first branch exists: docs/architecture.md, "The pre-existing hole this exposed".
_GIT = (
    r"git\s+((?:-[cC]|--git-dir|--work-tree|--namespace|--exec-path|--super-prefix)"
    r"[=\s]\s*" + _WORD + r"\s+|-" + _WORD + r"\s+)*"
)


# Reuses GUARD_R3's own commit pattern rather than a second copy - "is this a commit" and "is
# this exempt from asking" are different questions, and the docs check needs the first one
# independent of the second (a commit on my own branch is exempt from asking but still needs
# the docs reminder).
_GIT_COMMIT_RE = re.compile(_GIT + r"commit([^0-9A-Za-z-]|$)", re.IGNORECASE)
_COMMIT_ALL_RE = re.compile(r"\scommit\b[^\n;&|]*?\s(?:-a\b|--all\b|-[A-Za-z]*a[A-Za-z]*\b)")  # A15: one answer for docs and safe_git


_STATEMENT_SPLIT_RE = re.compile(r"&&|\|\||;|\n")


def _unquote_git_path(path):
    """git quotes a path in porcelain output (surrounding double quotes, C-style backslash
    escapes) whenever it contains a space or other "unusual" byte - core.quotePath's default.
    A plain path is returned unchanged. A quoted path that fails to parse is a recovered case,
    not a silent bail: the still-quoted string is kept and used as-is (it simply will not
    prefix-match a literal `git add` argument), same posture as a decode that falls back
    rather than giving up."""
    unquoted = path
    if len(path) >= 2 and path[0] == '"' and path[-1] == '"':
        try:
            unquoted = json.loads(path)
        except ValueError as exc:
            sys.stderr.write(
                "house-rules: could not unquote git status path %r (%s); using it as-is.\n"
                % (path, exc)
            )
    return unquoted


def _parse_status_porcelain(lines):
    """[(path, tracked)] from `git status --porcelain -uall` output. Best-effort on a rename
    line ("R  old -> new"): keeps the new path, which is what a fresh `git add` would stage."""
    out = []
    for line in lines:
        if len(line) < 4:
            continue
        code, path = line[:2], line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        out.append((_unquote_git_path(path.strip()), code != "??"))
    return out



def _git_dir(start):
    """Walk up from `start` looking for `.git`, returning the resolved git directory."""
    d = os.path.abspath(start)
    while True:
        candidate = os.path.join(d, ".git")
        if os.path.isdir(candidate):
            return candidate
        if os.path.isfile(candidate):
            # A worktree or submodule: `.git` is a file holding `gitdir: <path>`.
            for line in _read_text(candidate).splitlines():
                if line.startswith("gitdir:"):
                    p = line.split(":", 1)[1].strip()
                    return os.path.abspath(p if os.path.isabs(p) else os.path.join(d, p))
            return None
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


_COMMAND_VALUE_RE = re.compile(r'"command"\s*:\s*"((?:[^"\\]|\\.)*)"')


# A backgrounded call's hand-back prompt shape, probed live - doc-ref 8313 docs/6-decisions/Decisions.md.
_PROMPT_VALUE_RE = re.compile(r'"prompt"\s*:\s*"((?:[^"\\]|\\.)*)"')


# #253: prompts that reach UserPromptSubmit but are a helper's report or a system notice, not aj.
# #477 (D1): a pull request event, a webhook delivery and a child session's event arrive as prompts too,
# and anyone who can comment on a pull request writes their text.
_RELAYED_PROMPT_RE = re.compile(
    r"<task-notification>|<system-reminder>|<agent-message\b|\[Subagent hand-?back\]"
    r"|Another Claude session sent a message"
    r"|<wake\b|<webhook-payload\b|<event\s+source=|<child-session-event\b", re.IGNORECASE)


# #429: a cloud session puts a <system-reminder> block before aj's words; strip it unless a relayed message is inside.
_RELAYED_MARKER_RE = re.compile(
    r"<task-notification>|<agent-message\b|\[Subagent hand-?back\]"
    r"|Another Claude session sent a message"
    r"|<wake\b|<webhook-payload\b|<event\s+source=|<child-session-event\b", re.IGNORECASE)
_LEADING_NOTE_RE = re.compile(r"\A\s*(?:<system-reminder\b.*?</system-reminder>\s*)+", re.S)


def _own_words(text):
    """aj's words with a leading system-reminder block removed; None when the block holds a relayed message."""
    m = _LEADING_NOTE_RE.match(text)
    if m and _RELAYED_MARKER_RE.search(m.group(0)):
        return None
    return text[m.end():] if m else text


def _is_relayed_prompt(text, payload=None):
    """True when the prompt is a subagent hand-back, agent message or task/system notification, or
    the payload carries a non-human `origin` (as _is_genuine_user_message honours)."""
    if text and _RELAYED_PROMPT_RE.search(text):
        return True
    try:
        data = json.loads(payload) if payload else None
    except ValueError:
        data = None
    origin = data.get("origin") if isinstance(data, dict) else None
    if isinstance(origin, dict):
        origin = origin.get("kind") or origin.get("type")
    return bool(origin) and str(origin).lower() not in ("human", "user")


def _field(pattern, payload, problems=None):
    """The extracted value, or "" for a field that is simply absent.

    A field that is not there is an ordinary answer, not a failure - the callers below
    report it as "not in payload". An actual failure while extracting is different, and is
    recorded for the caller to report rather than collapsing into the same empty string:
    see "nothing fails silently" in the module docstring.
    """
    value = ""
    try:
        m = pattern.search(payload or "")
        if m:
            value = m.group(1).replace('\\"', '"').replace("\\\\", "\\").strip()
    except Exception as exc:
        if problems is not None:
            problems.append("could not extract a payload field (%s)" % type(exc).__name__)
    return value


def _common_git_dir(start):
    gd = _git_dir(start)
    if not gd:
        return None
    cd = os.path.join(gd, "commondir")
    if os.path.isfile(cd):
        rel = _read_text(cd).strip()
        if rel:
            return os.path.abspath(rel if os.path.isabs(rel) else os.path.join(gd, rel))
    return gd


AUTOSAVE_BRANCH_PREFIX = "worktree-agent-"


AUTOSAVE_GIT_TIMEOUT = 4.0


def _ag(top, args, timeout=AUTOSAVE_GIT_TIMEOUT, env=None, check=True, input_bytes=None):
    """Run git in `top`; (returncode, stdout, stderr). Raises RuntimeError on failure when
    `check`, and on a timeout always - every caller turns that into a systemMessage."""
    import subprocess

    e = dict(os.environ)
    e["GIT_TERMINAL_PROMPT"] = "0"
    if env:
        e.update(env)
    try:
        proc = subprocess.run(
            ["git"] + args, cwd=top, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=timeout, env=e, input=input_bytes,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("git %s timed out after %ss" % (args[0], timeout))
    out = proc.stdout.decode("utf-8", "replace")
    err = proc.stderr.decode("utf-8", "replace").strip()
    if check and proc.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args[:2]), err or "exit %d" % proc.returncode))
    return proc.returncode, out, err


def _payload_cwd(payload):
    try:
        data = json.loads(payload)
    except ValueError:
        data = None
    cwd = data.get("cwd") if isinstance(data, dict) else None
    return cwd or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()


_TOGGLE_OFF = {"off", "0", "false", "no"}


# ---------------------------------------------------------------------------------------
# The core links (#357). The core never imports hook.py or a part module, so where one of its
# handlers needs code that belongs to another part, that code registers itself here and the
# handler loops over the list. Three lists, one register function each:
#   SESSION_START_HOOKS  (consumer, fn): inject asks fn(body) -> body, profile asks fn() -> text
#   PROMPT_HOOKS         fn(payload, field) -> (clause, note)   scope runs each on every message;
#                        field is the prompt JSON field or None; clause is added straight after
#                        the reminder, note after it (a later hook's note goes in front)
#   POST_TOOL_HOOKS      (consumer, fn): artifact asks fn(file_path) -> note text, promptran
#                        asks fn(data) -> report text; each handler runs only its own consumer's
# Step 2b adds three more, read by the safe git part (#358):
#   GUARD_ISSUE_HOOKS    fn(subject, payload) -> None or (kind, reason, context); guard asks each,
#                        in order, after its own attribution check, and takes the first answer
#   GITHUB_WRITE_HOOKS   fn(payload, raw) -> True when it handled the call (and emitted);
#                        guardgithub asks each before its own credit check
#   DOCS_STATUS_HOOKS    fn(subject, elsewhere, root) -> (status, detail); guard asks the first
# ---------------------------------------------------------------------------------------

SESSION_START_HOOKS = []
PROMPT_HOOKS = []
POST_TOOL_HOOKS = []
GUARD_ISSUE_HOOKS = []
GITHUB_WRITE_HOOKS = []
DOCS_STATUS_HOOKS = []


def _register(hooks, entry):
    # Replace an earlier registration of the same name instead of adding a second one:
    # verify.py loads hook.py several times in one process, and a plain append would make
    # every later load run each hook twice. The module loaded last is the one in use.
    name = (entry[0], entry[-1].__name__) if isinstance(entry, tuple) else entry.__name__
    for i, old in enumerate(hooks):
        if ((old[0], old[-1].__name__) if isinstance(old, tuple) else old.__name__) == name:
            hooks[i] = entry
            return
    hooks.append(entry)


def register_session_start(consumer, fn):
    _register(SESSION_START_HOOKS, (consumer, fn))
    return fn


def register_prompt(fn):
    _register(PROMPT_HOOKS, fn)
    return fn


def _scope_mode_link(payload, field):
    """Speed switches: aj's own "design loop off" / "builders on" saves the switch; whatever is off is restated."""
    try:
        m = _PROMPT_VALUE_RE.search(payload or "")
        text = _own_words(json.loads('"%s"' % m.group(1))) if m else None
        if text is not None and not _is_relayed_prompt(text, payload):
            scoped = _scope_apply(text, payload)
            saved = _mode_apply(text, payload)
            other = _other_scope_note(text)
            if other:
                saved = other + " " + saved if saved else other + " " + _mode_note(payload)
            if scoped:
                return "", scoped + " " + (saved or _mode_note(payload))
            if saved:
                return "", saved
        return "", _mode_note(payload)
    except Exception as exc:
        return "", "House rules: the speed switches could not be read (%s: %s)." % (type(exc).__name__, exc)


def register_post_tool(consumer, fn):
    _register(POST_TOOL_HOOKS, (consumer, fn))
    return fn


def _session_start_hooks(consumer):
    return [fn for name, fn in SESSION_START_HOOKS if name == consumer]


def _post_tool_hooks(consumer):
    return [fn for name, fn in POST_TOOL_HOOKS if name == consumer]


def pr_changelog_note(cwd, base=""):
    """#387: "" when the pull request needs no changelog reminder (no CHANGELOG.md at the repo root, or the branch
    changes it), else a one-line reminder; one line saying so when the diff cannot be read. Never refuses."""
    import subprocess
    try:
        def run_git(*a):
            r = subprocess.run(["git"] + list(a), cwd=cwd, capture_output=True, text=True, timeout=10)
            if r.returncode != 0:
                raise RuntimeError((r.stderr.strip().splitlines() or ["git exited %d" % r.returncode])[0])
            return r.stdout.strip()
        root = run_git("rev-parse", "--show-toplevel")
        if not os.path.isfile(os.path.join(root, "CHANGELOG.md")):
            return ""
        if not base:
            try:
                base = run_git("symbolic-ref", "--short", "refs/remotes/origin/HEAD").split("/", 1)[-1]
            except RuntimeError:
                base = "main"
        changed, err = None, ""
        for ref in ("origin/" + base, base):
            try:
                changed = run_git("diff", "--name-only", "%s...HEAD" % ref).splitlines()
                break
            except RuntimeError as exc:
                err = str(exc)
        if changed is None:
            return "House rules, changelog: could not read the diff against %s (%s), so CHANGELOG.md was not checked." % (base, err)
        if "CHANGELOG.md" in changed:
            return ""
        return "House rules, changelog: this branch leaves CHANGELOG.md unchanged; add a line under Unreleased before merging."
    except Exception as exc:
        return "House rules, changelog: could not read the diff (%s: %s), so CHANGELOG.md was not checked." % (type(exc).__name__, exc)


def register_guard_issue(fn):
    _register(GUARD_ISSUE_HOOKS, fn)
    return fn


def register_github_write(fn):
    _register(GITHUB_WRITE_HOOKS, fn)
    return fn


def register_docs_status(fn):
    _register(DOCS_STATUS_HOOKS, fn)
    return fn


# ---------------------------------------------------------------------------------------
# Moved here in step 2c (#359): helpers that more than one part, or a part and the end-of-reply
# dispatcher in hook.py, use. The first group came out of the safe git part, the second out of hook.py.
# ---------------------------------------------------------------------------------------

# claude/ = cloud app branches, old branches; ccr- = cloud sessions; agent/ = cloud sessions since 2026-11 (#478)
OWNED_BRANCH_PREFIXES = ("AjsAgent/", "claude/", "ccr-", "agent/")


def owned_branch_prefixes():
    """The defaults plus HOUSE_RULES_OWNED_BRANCHES (comma-separated extras, never replacing)."""
    extra = tuple(p.strip() for p in os.environ.get("HOUSE_RULES_OWNED_BRANCHES", "").split(",") if p.strip())
    return OWNED_BRANCH_PREFIXES + extra


def is_owned_branch(branch, extra=()):
    """Is `branch` the agent's own? An `ajsagent/` prefix in any case counts (cloud sessions lowercase it)."""
    return bool(branch) and (branch.startswith(owned_branch_prefixes() + tuple(extra))
                             or branch.lower().startswith("ajsagent/"))


# Any -C at all, broad on purpose (`grep -C 3` included); only the `git -C <dir>` form below is
# resolved to a directory, and a -C it does not explain leaves where the command runs unclear.
_ANY_C_FLAG_RE = re.compile(r"(^|\s)-C(\s|=)")


# Inside double quotes a backslash is literal unless it escapes $ ` " \ or a newline, so a Windows path
# like "C:\Users\x" is followed; an escaping backslash still leaves the target unclear.
_GIT_C_DIR_RE = re.compile(r"""\bgit\s+-C\s*(?:"((?:[^"$`\\]|\\(?![$`"\\\n]))+)"|'([^']+)'|([^\s;&|"'$`\\()<>~*?]+))""")


_LEADING_CD_RE = re.compile(r"""^\s*cd\s+(?:"((?:[^"$`\\]|\\(?![$`"\\\n]))+)"|'([^']+)'|([^\s;&|"'$`\\()<>~*?]+))\s*(?:&&|;)""")


# A statement-leading NAME=value, NAME="value" or NAME='value' followed by ; or && (#261).
_ASSIGN_RE = re.compile(r"""(?:^|(?<=[;&\n]))\s*([A-Za-z_]\w*)=(?:"([^"$`\\\n]*)"|'([^'\n]*)'|([^\s;&|"'$`\\()<>*?]*))[ \t]*(?:&&|;)""")


# cd/pushd only where a command can start, so `git commit -m "fix cd handling"` keeps the
# exemption (#203); shell keywords count, so `if t; then cd x; fi` is still seen.
_ANY_CD_RE = re.compile(r"(?:^|[;&|({!\n]|\b(?:if|elif|while|until|then|do|else|time|exec)\b)\s*(?:cd|pushd)(?=\s|$)")


def _apply_assigns(cmd):
    """#261/#262: drop simple same-command NAME=value assignments and expand $NAME / ${NAME}
    from them; a name that was not assigned stays as written."""
    assigns = {}
    for am in _ASSIGN_RE.finditer(cmd):
        assigns[am.group(1)] = am.group(2) if am.group(2) is not None else (am.group(3) if am.group(3) is not None else am.group(4))
    if assigns:
        cmd = _ASSIGN_RE.sub("", cmd)
        cmd = re.sub(r"\$\{(\w+)\}|\$(\w+)", lambda mm: assigns.get(mm.group(1) or mm.group(2), mm.group(0)), cmd)
    return cmd


def _command_dir(payload):
    """(dir, moved_unclear): where a guarded Bash command runs. The payload's `cwd`, else
    CLAUDE_PROJECT_DIR, else getcwd(); a lone leading `cd <dir> &&`, or `git -C <dir>` naming one
    directory, moves it to <dir>. Any other -C, any other
    cd/pushd, or a leading one that does not resolve to a directory, sets moved_unclear and the
    caller withholds the exemption. doc-ref d2a4 docs/4-systems/hook-engine.md (Traps).
    """
    try:
        data = json.loads(payload)
    except ValueError:
        data = None
    cwd = data.get("cwd") if isinstance(data, dict) else None
    base = cwd if isinstance(cwd, str) and cwd else (os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    try:
        cmd = data["tool_input"]["command"]
    except (TypeError, KeyError):
        m = _COMMAND_VALUE_RE.search(payload)
        try:
            cmd = json.loads('"%s"' % m.group(1)) if m else ""
        except ValueError:
            cmd = ""
    if not isinstance(cmd, str):
        return base, False
    # #261: simple NAME=value / NAME="value" assignments earlier in the command expand into a
    # cd or -C target; a target that still holds a $ afterwards stays unclear.
    cmd = _apply_assigns(cmd)
    c_flags = _ANY_C_FLAG_RE.findall(cmd)
    if c_flags:
        # `git -C <dir>` (#192): judged by <dir> when every -C names the same one and nothing cds.
        dirs = set(m.group(1) or m.group(2) or m.group(3) for m in _GIT_C_DIR_RE.finditer(cmd))
        if _ANY_CD_RE.search(cmd) or len(dirs) != 1 or len(_GIT_C_DIR_RE.findall(cmd)) != len(c_flags):
            return base, True
        target = os.path.abspath(os.path.join(base, dirs.pop()))
        return (target, False) if os.path.isdir(target) else (base, True)
    if not _ANY_CD_RE.search(cmd):
        return base, False
    m = _LEADING_CD_RE.match(cmd)
    if m and len(_ANY_CD_RE.findall(cmd)) == 1:
        target = os.path.abspath(os.path.join(base, m.group(1) or m.group(2) or m.group(3)))
        if os.path.isdir(target):
            return target, False
    return base, True


WAITING_FILE = "waiting-on-you.json"


def _waiting_path(session_id=""):
    """The waiting-on-you list: in the common git directory, so worktrees share it. Outside a
    repository it is a session-keyed file in the temp directory, like versioncheck's marker.
    Returns (path, in_repo)."""
    cd = _common_git_dir(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    if cd:
        return os.path.join(cd, "house-rules", WAITING_FILE), True
    safe = re.sub(r"[^0-9A-Za-z_-]", "_", session_id or "unknown")[:100]
    return os.path.join(tempfile.gettempdir(), "house-rules-waiting-%s.json" % safe), False


def _waiting_load(path):
    """The entries; ValueError/OSError when the file exists but cannot be read as a list."""
    if not os.path.isfile(path):
        return []
    data = json.loads(_read_text(path))
    if not isinstance(data, list) or not all(isinstance(e, dict) for e in data):
        raise ValueError("unexpected shape, wanted a JSON list of objects")
    return data


def _write_atomic(path, text):
    """A7: write `text` so a reader never sees a half-written file: a temp file named for this process, then
    os.replace, which is atomic on one filesystem. The temp file is removed if the write fails."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _waiting_save(path, entries):
    _write_atomic(path, json.dumps(entries, indent=1))


WAITING_LOCK_WAIT = 3.0


WAITING_LOCK_STALE = 15.0


def _waiting_update(path, fn, who="prompttimer"):
    """Load, apply fn, save - under a lock file (path + '.lock', O_CREAT|O_EXCL) so two hooks
    cannot overwrite each other's entry. fn returns the new list, or None to leave the file as
    it is. Waits up to 3 s for the lock; a lock older than 15 s is stale and is removed (said on
    stderr). If the lock cannot be taken it says so and updates unlocked: never hangs, never
    crashes on the lock. A corrupt list is reported and started again; save errors raise."""
    lock = path + ".lock"
    held = False
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        deadline = time.time() + WAITING_LOCK_WAIT
        while True:
            try:
                os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                held = True
                break
            except FileExistsError:
                try:
                    age = time.time() - os.path.getmtime(lock)
                except OSError:
                    continue  # it vanished between the two calls: take it
                if age > WAITING_LOCK_STALE:
                    try:
                        os.remove(lock)
                        sys.stderr.write("house-rules %s: removed a stale lock %s (%d s old).\n"
                                         % (who, lock, age))
                    except OSError as exc:
                        sys.stderr.write("house-rules %s: could not remove the stale lock %s (%s).\n"
                                         % (who, lock, exc))
                        time.sleep(0.05)
                    if time.time() >= deadline:
                        break
                    continue
                if time.time() >= deadline:
                    break
                time.sleep(0.05)
        if not held:
            sys.stderr.write("house-rules %s: could not take the lock %s within %g s; updating %s "
                             "without it, so a simultaneous update may be lost.\n"
                             % (who, lock, WAITING_LOCK_WAIT, path))
    except Exception as exc:
        sys.stderr.write("house-rules %s: could not take the lock %s (%s: %s); updating %s without it.\n"
                         % (who, lock, type(exc).__name__, exc, path))
    try:
        try:
            entries = _waiting_load(path)
        except (ValueError, OSError) as exc:
            sys.stderr.write("house-rules %s: could not read %s (%s: %s); starting that list again.\n"
                             % (who, path, type(exc).__name__, exc))
            entries = []
        new = fn(entries)
        if new is not None:
            _waiting_save(path, new)
    finally:
        if held:
            try:
                os.remove(lock)
            except OSError as exc:
                sys.stderr.write("house-rules %s: could not remove the lock %s (%s).\n" % (who, lock, exc))


def _waiting_session_note(payload):
    """SessionStart: entries left by OTHER sessions, newest first, max 10; shown ones and any
    older than 7 days are dropped. Returns the text, or "". Never raises."""
    try:
        try:
            data = json.loads(payload) if payload else {}
        except ValueError:
            data = {}
        session_id = str(data.get("session_id") or "") if isinstance(data, dict) else ""
        path, _ = _waiting_path(session_id)
        if not os.path.isfile(path):
            return ""
        shown = []

        def fn(entries):
            others = [e for e in entries if e.get("session_id") != session_id and e.get("status") != "ran"]
            others.sort(key=lambda e: e.get("started") or 0, reverse=True)
            shown.extend(others[:10])
            gone = set(id(e) for e in shown)
            cutoff = time.time() - 7 * 86400
            keep = [e for e in entries if id(e) not in gone and e.get("status") != "ran"
                    and (e.get("started") or 0) >= cutoff]
            return keep if len(keep) != len(entries) else None
        _waiting_update(path, fn, "issuelist")
        if not shown:
            return ""
        return "Left waiting on you by an earlier session:\n" + "\n".join(
            "- %s %s: %s (%s)" % (time.strftime("%Y-%m-%d %H:%M", time.localtime(e.get("started") or 0)),
                                  e.get("tool", "?"), e.get("summary", "?"), e.get("status", "?"))
            for e in shown)
    except Exception as exc:
        sys.stderr.write("house-rules issuelist: could not read the waiting-on-you list (%s: %s).\n"
                         % (type(exc).__name__, exc))
        return ""


# #479 (U2b): `do gh`, `then gh`, `else gh` and `xargs gh` run gh too (a one-line for or if).
_GH_PREFIX = r"(?:^|[;&|(\n`]|\$\(|\b(?:do|then|else|xargs))\s*gh\s+"


_PR_BODY_FILE_RE = re.compile(r"(?:--body-file|(?<![\w-])-F)(?:=|\s+)(\"[^\"]+\"|'[^']+'|\S+)")


def _decoded_command(subject):
    m = _COMMAND_VALUE_RE.search(subject)
    if not m:
        return subject
    text = m.group(1)
    try:
        text = json.loads('"%s"' % text)
    except ValueError:
        text = m.group(1)  # undecodable escapes: match against the raw slice
    return text


def _attribution_enabled():
    return os.environ.get("HOUSE_RULES_ATTRIBUTION", "on").strip().lower() not in _TOGGLE_OFF


# The agent's commit identity (issue #177): cloud containers ship user.name=Claude and
# noreply@anthropic.com, which signs every commit as Claude whatever the message says.
AGENT_IDENTITY_FIX = (
    "git config user.name \"Edens Agent\" && "
    "git config user.email \"79066376+Ajw2003@users.noreply.github.com\""
)


_ARG = r"(\"[^\"]*\"|'[^']*'|\S+)"


_AUTHOR_FLAG_RE = re.compile(r"--author(?:=|\s+)" + _ARG)


def _c_option_re(key):
    """-c key=value, also with the whole pair quoted (-c "user.name=Edens Agent", #189)."""
    return re.compile(
        r"(?:^|\s)-c\s*(?:\"" + key + r"=([^\"]*)\"|'" + key + r"=([^']*)'|" + key + r"=" + _ARG + r")",
        re.IGNORECASE,
    )


_C_NAME_RE = _c_option_re(r"user\.name")


_C_EMAIL_RE = _c_option_re(r"user\.email")


_ENV_NAME_RE = re.compile(r"(?:^|[\s;&|])GIT_AUTHOR_NAME=" + _ARG)


_ENV_EMAIL_RE = re.compile(r"(?:^|[\s;&|])GIT_AUTHOR_EMAIL=" + _ARG)


def _unquote(s):
    return s.strip().strip("\"'").strip()


def _is_claude_identity(name, email):
    return (name or "").strip().lower() == "claude" or (email or "").strip().lower().endswith("anthropic.com")


def _git_author_ident(cwd):
    """(name, email) from `git var GIT_AUTHOR_IDENT` in cwd, or None when it cannot be read."""
    import subprocess
    try:
        p = subprocess.run(["git", "var", "GIT_AUTHOR_IDENT"], cwd=cwd, capture_output=True,
                           text=True, timeout=5)
    except Exception: return None  # git missing or timed out: identity unreadable, callers stay silent
    if p.returncode != 0:
        return None
    m = re.match(r"\s*(.*?)\s*<([^>]*)>", p.stdout)
    return (m.group(1), m.group(2)) if m else None


def _effective_author(cmd, cwd):
    """(name, email) the commit would carry; either may be None, whole result None when unreadable."""
    name = email = None
    m = _AUTHOR_FLAG_RE.search(cmd)
    if m:
        a = _unquote(m.group(1))
        am = re.match(r"(.*?)\s*<([^>]*)>\s*$", a)
        if am:
            name, email = am.group(1).strip(), am.group(2).strip()
        else:
            name = a
        return name, email
    for rx, which in ((_C_NAME_RE, 0), (_C_EMAIL_RE, 1), (_ENV_NAME_RE, 0), (_ENV_EMAIL_RE, 1)):
        m = rx.search(cmd)
        if m:
            # lastindex: _C_*_RE capture in whichever quoting branch matched.
            if which == 0 and name is None:
                name = _unquote(m.group(m.lastindex))
            elif which == 1 and email is None:
                email = _unquote(m.group(m.lastindex))
    if name is None or email is None:
        ident = _git_author_ident(cwd)
        if ident is None:
            return (name, email) if (name or email) else None
        name = ident[0] if name is None else name
        email = ident[1] if email is None else email
    return name, email


COMMIT_CHECK_TIMEOUT = 2.0


def _commit_check_enabled():
    return os.environ.get("HOUSE_RULES_COMMIT_CHECK", "on").strip().lower() not in _TOGGLE_OFF


def _dirty_paths(root):
    """(repo top level, [repo-relative dirty paths]) for the repo containing `root`.

    Raises on no git, not a repo, or the time budget running out - every caller turns that
    into a "could not tell" line, never a guess.
    """
    import subprocess
    import time as _t

    deadline = _t.time() + COMMIT_CHECK_TIMEOUT

    def run_git(args):
        remaining = deadline - _t.time()
        if remaining <= 0:
            raise RuntimeError("the commit check's time budget ran out")
        proc = subprocess.run(
            ["git"] + args, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=remaining
        )
        if proc.returncode != 0:
            raise RuntimeError("git %s exited %d" % (" ".join(args), proc.returncode))
        return [p for p in proc.stdout.decode("utf-8", "replace").splitlines() if p.strip()]

    top = run_git(["rev-parse", "--show-toplevel"])[0].strip()
    return top, [p for p, _tracked in _parse_status_porcelain(run_git(["status", "--porcelain", "-uall"]))]


def _uncommitted_among(paths, root, status=None):
    """The subset of `paths` (absolute, or relative to `root`) that git reports as changed or
    untracked. A path outside the repo is never in the subset: it is not this repo's to commit.
    `status` is a (top, dirty) pair from _dirty_paths, when the caller already has one."""
    top, dirty = status if status is not None else _dirty_paths(root)
    dirty_set = set(os.path.normcase(os.path.normpath(p)) for p in dirty)
    found = []
    for p in paths:
        absolute = p if os.path.isabs(p) else os.path.join(root, p)
        rel = os.path.relpath(os.path.realpath(absolute), os.path.realpath(top))
        if rel.startswith(".."):
            continue
        if os.path.normcase(os.path.normpath(rel)) in dirty_set:
            found.append(rel.replace(os.sep, "/"))
    return found


def _branch_advice(is_mine, branch, note):
    """What to do about uncommitted work, given whose branch the checkout is on."""
    if is_mine:
        return (
            "You are on your own branch `%s`: commit them now, scoped to those paths "
            "(`git commit -- <paths>`), and say what you committed and where." % branch
        )
    if branch:
        return (
            "The checkout is on `%s`, which is not an AjsAgent/ (or claude/) branch. If that branch was opened "
            "for this session's work, commit there, scoped to those paths. If it is the user's, "
            "branch off first (`git switch -c AjsAgent/<topic>` carries the changes with it), "
            "then commit, scoped to those paths. Either way, say what you committed and where."
            % branch
        )
    return (
        "No branch could be read (%s), so branch off first (`git switch -c AjsAgent/<topic>`), "
        "then commit, scoped to those paths, and say what you committed and where." % note
    )


_PLAN_VALUE_RE = re.compile(r'"plan"\s*:\s*"((?:[^"\\]|\\.)*)"')


_SESSION_ID_RE = re.compile(r'"session_id"\s*:\s*"((?:[^"\\]|\\.)*)"')


_TRANSCRIPT_RE = re.compile(r'"transcript_path"\s*:\s*"((?:[^"\\]|\\.)*)"')


_AUDIT_COMMAND_TOOLS = ("Bash", "PowerShell")


_AUDIT_WRITE_TOOLS = ("Write", "Edit", "NotebookEdit")


_GATED_TOOLS = {"Write", "Edit", "NotebookEdit"}


def _issues_enabled():
    return not _switch_off("design", "HOUSE_RULES_ISSUES")


# Speed switches (#524, docs/4-systems/speed-switches.md): two switches aj types in chat, saved per repo.
# "design" covers the design loop and the issue gate; "builders" covers delegation and the agent cap.
MODE_FILE = "house-rules-mode.json"  # .claude/ of the main checkout, beside the design loop's stage file
# Feature switches (#536): each typed group is stored under a short key and maps onto the HOUSE_RULES_ settings the
# plugin already reads. The guards and the credit check have no setting here, so no typed line reaches them.
_MODE_GROUPS = {
    "design": ("HOUSE_RULES_LOOP", "HOUSE_RULES_ISSUES"),
    "pages": ("HOUSE_RULES_PAGES",),
    "builders": ("HOUSE_RULES_DELEGATION", "HOUSE_RULES_AGENTS"),
    "issues": ("HOUSE_RULES_ISSUES",),
    "writing": ("HOUSE_RULES_CLEAR_WRITING", "HOUSE_RULES_PLAIN_SUMMARY", "HOUSE_RULES_VISUAL_CHECK",
                "HOUSE_RULES_PARITY", "HOUSE_RULES_VOICE"),
    "autosave": ("HOUSE_RULES_AUTOSAVE", "HOUSE_RULES_HANDOFF"),
    "waits": ("HOUSE_RULES_WAITS",),
}
_MODE_GROUPS["house"] = tuple(dict.fromkeys(v for g in _MODE_GROUPS.values() for v in g)) + (
    "HOUSE_RULES_HARVEST", "HOUSE_RULES_COMMIT_CHECK", "HOUSE_RULES_HANDOVER", "HOUSE_RULES_RERUNS",
    "HOUSE_RULES_DISKREPORT")
# Added after "house" is built so "house rules off" never touches it: `unattended on` turns every other switch off
# except autosave (apply_switches) and tells the agent nobody is there; `unattended off` undoes it.
_MODE_GROUPS["unattended"] = ("HOUSE_RULES_UNATTENDED",)
MODE_SWITCHES = tuple(_MODE_GROUPS)
_MODE_NAMES = {"design loop": "design", "writing checks": "writing", "house rules": "house"}
_MODE_NAME_RE = r"(?:design\s+loop|pages|builders|issues|writing\s+checks|autosave|waits|house\s+rules|unattended)"
_MODE_ONE = _MODE_NAME_RE + r"\s+(?:on|off)(?:\s+everywhere)?"
_MODE_SWITCH_RE = re.compile(r"\b(%s)\s+(on|off)(\s+everywhere)?\b" % _MODE_NAME_RE, re.IGNORECASE)
# A switch counts only when its sentence or line holds nothing else, so a quoted mention does not flip it.
_MODE_LINE_RE = re.compile(r"\s*(?:/house-rules:mode\s+)?(?:%s[\s,]*(?:and\s+)?)+" % _MODE_ONE, re.IGNORECASE)
_MODE_CACHE = {}


def _mode_key(name):
    name = " ".join(name.lower().split())
    return _MODE_NAMES.get(name, name)


def _mode_files(cwd):
    """(folder file, everywhere file). The folder file is the main checkout's in a repo, else <cwd>/.claude."""
    top, _gd = _issues_locate(cwd)
    common = _common_git_dir(top) if top else None
    folder = os.path.join(os.path.dirname(common) if common else os.path.abspath(cwd), ".claude", MODE_FILE)
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return folder, os.path.join(config, MODE_FILE)


def _mode_read(path, allowed=None):
    """{group: "on"|"off"} saved in one file; {} when none or unreadable (said on stderr). `allowed` narrows the groups."""
    # verify.py lists the real switch files here so aj's typed switches cannot leak into its checks (#546)
    if os.path.realpath(path) in [os.path.realpath(q) for q in os.environ.get("HOUSE_RULES_MODE_IGNORE", "").split(os.pathsep) if q]:
        return {}
    if not os.path.isfile(path):
        return {}
    try:
        data = json.loads(_read_text(path))
        return {k: v for k, v in data.items() if k in (allowed or MODE_SWITCHES) and v in ("on", "off")}
    except (OSError, ValueError, AttributeError) as exc:
        sys.stderr.write("house-rules: could not read %s (%s), so its switches were ignored.\n" % (path, exc))
        return {}


MODE_FOLDER_FILE = "house-rules-mode-folder.json"  # <folder>/.claude/, aj's "this folder" scope (switch scopes, #669)
_SESSION_GROUPS = ("design", "unattended")  # the groups a session file may hold
SESSION_MAX_AGE_SECONDS = 7 * 86400
_SESSION_NAME_RE = re.compile(r"house-rules-session-[\w-]+\.json")


def _config_dir():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def _mode_folder_file(cwd):
    """The nearest house-rules-mode-folder.json for `cwd`: the hook's working folder, mapped to the same relative
    folder of the main checkout in a linked worktree, searched upward to the repo root (outside a repo: the starting
    folder only). When none exists, the path in the starting folder, where a save would go."""
    top, _gd = _issues_locate(cwd)
    common = _common_git_dir(top) if top else None
    here = os.path.abspath(cwd)
    if common:
        main = os.path.dirname(common)
        rel = os.path.relpath(here, os.path.abspath(top))
        start = main if rel == "." or rel.startswith("..") else os.path.join(main, rel)
        stop = main
    else:
        start = stop = here
    first = os.path.join(start, ".claude", MODE_FOLDER_FILE)
    d = start
    while True:
        cand = os.path.join(d, ".claude", MODE_FOLDER_FILE)
        if os.path.isfile(cand):
            return cand
        if os.path.normcase(d) == os.path.normcase(stop) or os.path.dirname(d) == d:
            return first
        d = os.path.dirname(d)


def _session_path(session_id):
    """This session's saved design/unattended file in the config folder; "" without a session id."""
    if not session_id:
        return ""
    return os.path.join(_config_dir(), "house-rules-session-%s.json" % re.sub(r"[^0-9A-Za-z_-]", "_", session_id)[:100])


def _session_sweep(payload):
    """SessionStart: touch this session's file (use refreshes its 7 days), delete other session files untouched
    for 7 days. Only files named like a session file are looked at."""
    config = _config_dir()
    mine = _session_path(_vc_session_id(payload or ""))
    try:
        if mine and os.path.isfile(mine):
            os.utime(mine, None)
        names = os.listdir(config)
    except OSError as exc:
        sys.stderr.write("house-rules: could not refresh or list session files in %s (%s).\n" % (config, exc))
        return
    for name in names:
        path = os.path.join(config, name)
        if not _SESSION_NAME_RE.fullmatch(name) or path == mine:
            continue
        try:
            if time.time() - os.path.getmtime(path) > SESSION_MAX_AGE_SECONDS:
                os.remove(path)
        except OSError as exc:
            sys.stderr.write("house-rules: could not clean the old session file %s (%s).\n" % (path, exc))


def _once_path(session_id):
    """This session's one-message-off marker, beside the switch files; "" without a session id."""
    if not session_id:
        return ""
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(config, "house-rules-once-%s.json" % re.sub(r"[^0-9A-Za-z_-]", "_", session_id)[:100])


def _once_read(raw):
    """{group: "off"} the session's marker holds for this message; {} when none or unreadable (said on stderr)."""
    path = _once_path(_vc_session_id(raw))
    if not path or not os.path.isfile(path):
        return {}
    try:
        data = json.loads(_read_text(path))
        return {k: v for k, v in data.items() if k in MODE_SWITCHES and v == "off"}
    except (OSError, ValueError, AttributeError) as exc:
        sys.stderr.write("house-rules: could not read %s (%s), so its one-message off was ignored.\n" % (path, exc))
        return {}


def _once_prompt_id(payload):
    """sha1 of this payload's prompt text, so a marker says which message wrote it; "" without a readable prompt."""
    m = _PROMPT_VALUE_RE.search(payload or "")
    if not m:
        return ""
    try:
        return hashlib.sha1(json.loads('"%s"' % m.group(1)).encode("utf-8")).hexdigest()
    except ValueError as exc:
        sys.stderr.write("house-rules: could not read the prompt text (%s), so the marker has no prompt id.\n" % exc)
        return ""


def _once_write(raw, group):
    """Mark `group` off for this session's current message. "" when written, else why it was not (said on stderr)."""
    path = _once_path(_vc_session_id(raw))
    if not path:
        why = "no session id in the payload"
    else:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            _write_atomic(path, json.dumps(dict(_once_read(raw), **{group: "off"}, prompt=_once_prompt_id(raw)), indent=1, sort_keys=True))
            return ""
        except OSError as exc:
            why = "could not write %s (%s)" % (path, exc)
    sys.stderr.write("house-rules: design loop off for this turn not saved: %s.\n" % why)
    return why


_ONCE_CANCEL_RE = re.compile(r"\b(?:don'?t|do\s+not|not|never|no)\b", re.IGNORECASE)
# Switch scopes (#670): the scope is the last words of a fixed phrase; there is no position rule to guess.
_SCOPE_RE = re.compile(r"\b(design\s+loop|unattended)\s+(on|off)\s+(this\s+(?:turn|session|folder|repo)|everywhere)\b", re.IGNORECASE)
_SCOPE_BARE_RE = re.compile(r"\b(?:design\s+loop|unattended)\s+(?:on|off)\b", re.IGNORECASE)
_QUOTE_MARKS = "\"'`“”‘’"
SCOPE_PHRASES = ("design loop off this turn|this session|this folder|this repo|everywhere; design loop on this session|"
                 "folder|repo|everywhere; unattended on|off this session|folder|repo|everywhere")
_SCOPE_SIGNAL = {}  # what the last _scope_apply did: {"saved": [...], "bare": [...], "refused": [...], "failed": [...]}


def _scope_lines(text):
    """[(kind, group, value, scope)] aj's own words hold: kind "scoped" or "bare". A line counts only when it has no
    "?", is not a quote, the phrase is not inside quote marks, and it holds no cancelling word."""
    out = []
    for line in (text or "").split("\n"):
        if "?" in line or line.lstrip().startswith(">") or _ONCE_CANCEL_RE.search(line):
            continue
        for m in _SCOPE_RE.finditer(line):
            before, after = line[:m.start()].rstrip(), line[m.end():].lstrip()
            if (before and before[-1] in _QUOTE_MARKS) or (after and after[0] in _QUOTE_MARKS):
                continue
            group = "design" if m.group(1).lower().startswith("design") else "unattended"
            out.append(("scoped", group, m.group(2).lower(), " ".join(m.group(3).lower().split()).replace("this ", "")))
        if _SCOPE_RE.search(line):
            continue
        for part in re.split(r"[.;!]\s", line + " "):
            part = part.strip()
            if part and _MODE_LINE_RE.fullmatch(part):
                for bm in _SCOPE_BARE_RE.finditer(part):
                    if not re.match(r"\s+everywhere", part[bm.end():], re.IGNORECASE):
                        out.append(("bare", "design" if bm.group(0).lower().startswith("design") else "unattended", "", ""))
    return out


_OTHER_SCOPE_RE = re.compile(r"\b(pages|builders|issues|writing\s+checks|autosave|waits)\s+(on|off)\s+this\s+(turn|session|folder|repo)\b", re.IGNORECASE)


def _other_scope_note(text):
    """A scope word after a switch that has no scopes yet: a note, and nothing is saved (the switch keeps today's phrase)."""
    names = []
    for line in (text or "").split("\n"):
        if "?" in line or line.lstrip().startswith(">") or _ONCE_CANCEL_RE.search(line):
            continue
        names += [" ".join(m.group(1).lower().split()) for m in _OTHER_SCOPE_RE.finditer(line)]
    if not names:
        return ""
    return ("House rules: nothing was saved for %s: only the design loop and unattended mode take scopes (this turn, this "
            "session, this folder, this repo, everywhere) yet. The other switches keep their own phrases: \"<switch> off\" "
            "for this repo, \"<switch> off everywhere\"." % ", ".join(sorted(set(names))))


def _scope_path(scope, payload):
    """(path, "") where `scope` is stored for this hook call, or ("", why) when it cannot be."""
    cwd = _payload_cwd(payload)
    if scope == "session":
        p = _session_path(_vc_session_id(payload))
        return (p, "") if p else ("", "no session id in the payload")
    if scope == "folder":
        return _mode_folder_file(cwd), ""
    if scope == "repo":
        top, _gd = _issues_locate(cwd)
        return (_mode_files(cwd)[0], "") if top else ("", "this folder is not inside a git repo; say \"this folder\" instead")
    return _mode_files(cwd)[1], ""


def _scope_apply(text, payload):
    """The fixed phrases ("design loop off this session", "unattended on everywhere", ...) save the switch in that
    scope's store; "on" with a scope deletes only that group's key there. A bare phrase, "design loop on this turn"
    and any "unattended ... this turn" save nothing. Returns a note, or ""; what happened is in _SCOPE_SIGNAL."""
    hits = _scope_lines(text)
    _SCOPE_SIGNAL.clear()
    _SCOPE_SIGNAL.update(saved=[], bare=[], refused=[], failed=[])
    if not hits:
        return ""
    notes, undone = [], set()
    for kind, group, value, scope in hits:
        label = "design loop" if group == "design" else "unattended"
        if kind == "bare" or scope == "turn" and (group != "design" or value != "off"):
            _SCOPE_SIGNAL["bare"].append((label, value, scope))
            continue
        if scope == "turn":
            why = _once_write(payload, "design")
            if why:
                _SCOPE_SIGNAL["failed"].append((label, value, scope))
                notes.append("design loop off for this turn could not be saved (%s)." % why)
            else:
                _SCOPE_SIGNAL["saved"].append((label, value, scope))
                notes.append("Design loop OFF for this turn only; it is back on at your next message.")
            continue
        path, why = _scope_path(scope, payload)
        if not path:
            _SCOPE_SIGNAL["refused"].append((label, value, scope))
            notes.append("%s %s %s was refused and nothing was saved: %s." % (label, value, "everywhere" if scope == "everywhere" else "this " + scope, why))
            continue
        saved = _mode_read(path, _SESSION_GROUPS if scope == "session" else None)
        if value == "on" and group == "design":  # undo; "unattended on" is a value to save, not an undo
            if group not in saved:
                _SCOPE_SIGNAL["saved"].append((label, value, scope))
                notes.append("%s on %s: nothing was saved there, so the wider scope already applies." % (label, "everywhere" if scope == "everywhere" else "this " + scope))
                continue
            del saved[group]
            undone.add(group)
        else:
            saved[group] = value
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            _write_atomic(path, json.dumps(saved, indent=1, sort_keys=True))
        except OSError as exc:
            _SCOPE_SIGNAL["failed"].append((label, value, scope))
            notes.append("could not save %s %s %s to %s (%s), so nothing changed." % (label, value, scope, path, exc))
            continue
        _SCOPE_SIGNAL["saved"].append((label, value, scope))
        notes.append("saved %s %s for %s in %s%s." % (label, value, "everywhere" if scope == "everywhere" else "this " + scope, path,
                     "; do NOT commit it while unattended is on" if group == "unattended" and value == "on" and scope == "repo" else ""))
    if _SCOPE_SIGNAL["bare"]:
        notes.append("Nothing saved for %s: it needs a scope (this turn only works for design loop off). The phrases are: %s." % (
            ", ".join(sorted({"%s %s" % (b[0], b[1]) for b in _SCOPE_SIGNAL["bare"]})), SCOPE_PHRASES))
    _MODE_CACHE.clear()
    if "design" in undone and "design" not in _mode_typed(payload):  # apply_switches only sets: drop the value this process held
        for var in ("HOUSE_RULES_LOOP", "HOUSE_RULES_ISSUES"):
            os.environ.pop(var, None)
    apply_switches()  # so this prompt's later hooks already see it
    return "House rules: " + " ".join(notes)


def once_clear(payload):
    """aj's own prompt (not a relayed one) ends the session's one-message off: delete its marker. Only a
    UserPromptSubmit event counts: a tool call that carries a "prompt" field (a helper's task) must not clear it."""
    try:
        if json.loads(payload or "{}").get("hook_event_name") != "UserPromptSubmit":
            return
    except (ValueError, AttributeError) as exc:
        sys.stderr.write("house-rules: could not read the hook event (%s), so a one-message off was not cleared.\n" % exc)
        return
    m = _PROMPT_VALUE_RE.search(payload or "")
    if not m:
        return
    try:
        text = _own_words(json.loads('"%s"' % m.group(1)))
    except ValueError as exc:
        sys.stderr.write("house-rules: could not read the prompt text (%s), so a one-message off was not cleared.\n" % exc)
        return
    if text is None or _is_relayed_prompt(text, payload):
        return
    path = _once_path(_vc_session_id(payload))
    try:
        if path and os.path.isfile(path):
            # a sibling hook of this very prompt wrote it: keep it
            mine = _once_prompt_id(payload)
            if not mine or json.loads(_read_text(path)).get("prompt") != mine:
                os.remove(path)
    except (OSError, ValueError, AttributeError) as exc:
        sys.stderr.write("house-rules: could not read or delete %s (%s); an unreadable marker is ignored, so the loop is not "
                         "held off, and the file is deleted by the day-old sweep at session start.\n" % (path, exc))


def _mode_typed(raw):
    """{group: "on"|"off"} aj typed, narrowest first: this message's one-off, this session, this folder, this repo,
    everywhere (the plugin setting and "on" sit below, in the callers)."""
    cwd = _payload_cwd(raw)
    repo, everywhere = _mode_files(cwd)
    sess = _session_path(_vc_session_id(raw))
    return {**_mode_read(everywhere), **_mode_read(repo), **_mode_read(_mode_folder_file(cwd)),
            **(_mode_read(sess, _SESSION_GROUPS) if sess else {}), **_once_read(raw)}


def unattended():
    """True when HOUSE_RULES_UNATTENDED=on: nobody is present to answer a prompt (tools/overnight.sh)."""
    return os.environ.get("HOUSE_RULES_UNATTENDED", "").strip().lower() == "on"


_SWITCH_WRITE_RE = re.compile(r">|\btee\b|\bsed\b[^;|&]*\s-\w*i|\b(?:mv|cp|rm|truncate|dd|install|ln)\b"
                              r"|\b(?:python3?|py|node|perl|ruby|sh|bash)\b", re.IGNORECASE)
_SETTINGS_NAME_RE = re.compile(r"settings(?:\.local)?\.json")
_ONCE_NAME_RE = re.compile(r"house-rules-once-[\w-]+\.json")
_NEW_NAME_RE = re.compile(r"house-rules-(?:session-[\w-]+|mode-folder)\.json")


def switch_file_refusal(payload):
    """#636: deny reason when an agent tool call writes the typed-switch file, or puts a HOUSE_RULES_ key into
    .claude/settings(.local).json. aj's typed switch is written by the hook itself, never through a tool call."""
    try:
        data = json.loads(payload)
    except ValueError as exc:
        sys.stderr.write("house-rules: the switch-file guard could not read the tool payload (%s), so it allowed "
                         "the call.\n" % type(exc).__name__)
        return None
    ti = data.get("tool_input") if isinstance(data, dict) and isinstance(data.get("tool_input"), dict) else {}
    tool = data.get("tool_name") if isinstance(data, dict) else None
    if tool in ("Write", "Edit", "NotebookEdit"):
        path = str(ti.get("file_path") or ti.get("notebook_path") or "")
        text = " ".join(str(ti.get(k) or "") for k in ("content", "new_string", "new_source"))
        base = os.path.basename(path.replace("\\", "/"))
        mode_hit = base == MODE_FILE
        once_hit = bool(_ONCE_NAME_RE.fullmatch(base))
        mode_hit = mode_hit or bool(_NEW_NAME_RE.fullmatch(base))
        settings_hit = bool(_SETTINGS_NAME_RE.fullmatch(base)) and "HOUSE_RULES_" in text
    elif tool in ("Bash", "PowerShell") and isinstance(ti.get("command"), str):
        cmd = ti["command"]
        write = bool(_SWITCH_WRITE_RE.search(cmd))
        mode_hit = (MODE_FILE in cmd or MODE_FOLDER_FILE in cmd or "house-rules-session-" in cmd) and write
        once_hit = "house-rules-once-" in cmd and write
        settings_hit = bool(_SETTINGS_NAME_RE.search(cmd)) and "HOUSE_RULES_" in cmd and write
    else:
        return None
    if once_hit:
        return ("House rules: house-rules-once-*.json holds aj's one-message off, so only aj's typed message "
                "writes it. An agent write to it is refused.")
    if mode_hit:
        return ("House rules: %s holds aj's typed switches, so only aj's typed message changes it. An agent write "
                "to it is refused." % MODE_FILE)
    if settings_hit:
        return ("House rules: a HOUSE_RULES_ key in .claude/settings.json or settings.local.json is a switch, and "
                "only aj sets those. This write is refused.")
    return None


def nobody_present(payload=None):
    """#636: the one test for "nobody is here": the unattended switch, or permission_mode bypassPermissions.
    Auto, default, plan, acceptEdits and a missing or unknown mode stay attended."""
    raw = payload if payload is not None else (_PAYLOAD_CACHE or "")
    return unattended() or _field(_MODE_RE, raw) == "bypassPermissions"


def event_noask():
    """PreToolUse on AskUserQuestion|ExitPlanMode|pause_goal: nobody present, deny so the agent chooses
    itself and carries on (#590); ExitPlanMode is allowed then (#636). A payload with no permission_mode is
    treated as attended, said on stderr."""
    mode = _field(_MODE_RE, _PAYLOAD_CACHE or "")
    try:
        tool = str(json.loads(_PAYLOAD_CACHE or "").get("tool_name") or "")
    except (ValueError, AttributeError):
        tool = ""
    if "pause_goal" in tool.lower():
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
              "permissionDecisionReason": "House rules: pausing the goal is refused. The run is never paused "
              "for aj; carry on, and mark a part that truly needs aj NEEDS YOU in your reply and park it with `ledger_note.py park` (--category, --tried)."}})
        return 0
    if tool == "ExitPlanMode" and nobody_present():  # #636: nobody to approve the plan: let it through
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
              "permissionDecisionReason": "Nobody is present to approve the plan, so leaving plan mode is allowed."}})
        return 0
    park = "python3 %s decide <feature> --step <n> --choice ... --assumption ... --why ... --undo ..." % os.path.join(
        SCRIPTS_DIR, "ledger_note.py")
    if not nobody_present():
        if not mode:
            sys.stderr.write("house-rules: the PreToolUse payload carried no permission_mode, so the question "
                             "was treated as attended (allowed, except in Build, where a plain question is refused).\n")
        return _noask_build(park)
    emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
          "permissionDecisionReason": "This is an unattended or bypass-permission run: nobody is there to "
          "answer. Choose the most reasonable reversible option yourself, write the question and your choice "
          "to the ledger with `%s`, and carry on with the next open step. A hard stop (licence, login, purchase, deletion, money, secrets, other people, outward posts) "
          "blocks only its own part: mark it NEEDS YOU in the reply and park it with `ledger_note.py park` (--category, --tried); the rest carries on." % park}})
    return 0


NOASK_STAGE_HOOKS = []  # fn(payload) -> (stage or None, why it could not be read); the design loop registers


def register_noask_stage(fn):
    _register(NOASK_STAGE_HOOKS, fn)
    return fn


def _noask_build(park):
    """#598: attended, in the Build stage, AskUserQuestion is denied unless a question carries [HARD STOP]."""
    try:
        data = json.loads(_PAYLOAD_CACHE or "")
        if data.get("tool_name") != "AskUserQuestion":
            return 0
        stage, why = None, "the design loop part is not loaded"
        for fn in NOASK_STAGE_HOOKS:
            stage, why = fn(_PAYLOAD_CACHE)
        if stage != "build":
            if stage is None:
                sys.stderr.write("house-rules: the Build-stage question rule did nothing, because the stage "
                                 "could not be read (%s).\n" % why)
            return 0
        if "[HARD STOP]" in json.dumps(data.get("tool_input") or {}, ensure_ascii=False):
            return 0
    except Exception as exc:
        sys.stderr.write("house-rules: the Build-stage question rule could not run (%s: %s), so the question "
                         "was allowed.\n" % (type(exc).__name__, exc))
        return 0
    emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
          "permissionDecisionReason": "This is the Build stage: a question that can be undone does not stop "
          "the work. Take the safest reversible default, record it with `%s`, and carry on. Ask again with "
          "[HARD STOP] in the question only when it cannot be undone or touches money, secrets, other people, "
          "outward posts or deleted data." % park}})
    return 0


def apply_switches():
    """Set the mapped HOUSE_RULES_ values for this hook call from the typed groups (typed beats settings.json).
    "house rules" goes first so a more specific group typed beside it wins. Nothing typed: environment untouched."""
    raw = _PAYLOAD_CACHE
    typed = _mode_typed(raw) if raw else {}
    if "unattended" in typed:  # a typed `unattended on|off` decides before the presets below
        os.environ["HOUSE_RULES_UNATTENDED"] = typed["unattended"]
    if unattended():  # everything off but autosave, the design loop and the handover hook; a typed switch below still wins
        for var in _MODE_GROUPS["house"]:
            if var not in _MODE_GROUPS["autosave"] and var not in ("HOUSE_RULES_LOOP", "HOUSE_RULES_HANDOVER"):
                os.environ[var] = "off"
    for group in sorted(typed, key=lambda g: g != "house"):
        if group == "unattended":
            continue
        for var in _MODE_GROUPS[group]:
            os.environ[var] = typed[group]


def _mode_state(payload=None):
    """{switch: (off?, why)} for design and builders this hook call: aj's typed switch, else on. There is no model
    default: hooks are not told the model at session start (probed 2026-11-12), so aj chose typed switches only.
    Cached per process."""
    raw = payload if payload is not None else _PAYLOAD_CACHE
    if raw in _MODE_CACHE:
        return _MODE_CACHE[raw]
    typed = _mode_typed(raw) if raw else {}
    state = {}
    for name in ("design", "builders"):
        if name in typed:
            state[name] = (typed[name] == "off", "you typed \"%s %s\"%s" % (
                "design loop" if name == "design" else name, typed[name], _mode_where(name, raw)))
        else:
            state[name] = (False, "")
    _MODE_CACHE[raw] = state
    return state


def _mode_where(group, raw):
    """", for this session" / ", in this folder" / ", everywhere" ... for a typed group: the narrowest scope that holds
    it (the same order the saved phrases win in, _SCOPE_SIGNAL's saved entries say what was just written), "" when
    nothing typed it."""
    if not raw:
        return ""
    if group in _once_read(raw):
        return ", for this turn"
    cwd = _payload_cwd(raw)
    repo, everywhere = _mode_files(cwd)
    sess = _session_path(_vc_session_id(raw))
    for text, path, groups in ((", for this session", sess, _SESSION_GROUPS), (", in this folder", _mode_folder_file(cwd), None),
                               (", in this repo", repo, None), (", everywhere", everywhere, None)):
        if path and group in _mode_read(path, groups):
            return text
    return ""


def _switch_off(name, env_var):
    """True when `name` is off. A typed switch wins; otherwise env_var=off in settings.json turns it off."""
    off, why = _mode_state().get(name, (False, ""))
    if why.startswith("you typed"):
        return off
    return os.environ.get(env_var, "on").strip().lower() in _TOGGLE_OFF or off


def _builders_enabled():
    return not _switch_off("builders", "HOUSE_RULES_DELEGATION")


def _mode_apply(text, payload):
    """aj's own message "pages off" / "builders on everywhere" saves the switch. Returns a note, or ""."""
    found = [m for part in re.split(r"[.\n;!?]", text or "") if _MODE_LINE_RE.fullmatch(part)
             for m in _MODE_SWITCH_RE.findall(part) if _mode_key(m[0]) not in ("design", "unattended")]  # those two: _scope_apply
    if not found:
        return ""
    folder, everywhere = _mode_files(_payload_cwd(payload))
    notes = []
    for path, wanted in ((folder, False), (everywhere, True)):
        mine = [(n, v) for n, v, e in found if bool(e) == wanted]
        if not mine:
            continue
        saved = _mode_read(path)
        for name, value in mine:
            saved[_mode_key(name)] = value.lower()
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            _write_atomic(path, json.dumps(saved, indent=1, sort_keys=True))
        except OSError as exc:
            notes.append("could not save the switch to %s (%s), so nothing changed." % (path, exc))
            continue
        top, _gd = _issues_locate(_payload_cwd(payload))
        notes.append("saved %s %s in %s%s." % (
            ", ".join("%s %s" % (k, v) for k, v in sorted(saved.items())),
            "everywhere" if wanted else "for this repo", path,
            ("; do NOT commit it while unattended is on (it would switch unattended on for other clones): type "
             "\"unattended off\" when you are back" if saved.get("unattended") == "on"
             else "; commit it with the next commit") if top and not wanted else ""))
    _MODE_CACHE.clear()
    apply_switches()  # so this very prompt's note already reflects the line just typed
    return "House rules: %s %s" % (" ".join(notes), _mode_note(payload))


def _mode_note(payload=None):
    """The standing note for whatever is off, said on every prompt so it overrides rule text loaded earlier."""
    st = _mode_state(payload)
    parts = []
    if _switch_off("design", "HOUSE_RULES_LOOP"):
        parts.append("Design loop OFF (%s): the \"Show, don't tell\" rule and the issue-before-code part of the "
                     "issue rule do not apply. No design or build plan page, no approval wait, no editor pass, "
                     "no page for long replies; just do the work. The destructive and main-branch guards and the "
                     "evidence and commit checks still apply." % (st["design"][1] or "HOUSE_RULES_LOOP=off"))
    if _switch_off("builders", "HOUSE_RULES_DELEGATION"):
        parts.append("Builders OFF (%s): the \"delegate the execution\" rule does not apply; build it yourself in "
                     "this conversation." % (st["builders"][1] or "HOUSE_RULES_DELEGATION=off"))
    raw = payload if payload is not None else _PAYLOAD_CACHE
    typed = _mode_typed(raw) if raw else {}
    # settings.json only counts for a group nothing typed, and not once "house rules off" has set every value
    sj = lambda g, var: g not in typed and typed.get("house") != "off" and os.environ.get(var, "on").strip().lower() in _TOGGLE_OFF
    extra = (("pages", "HOUSE_RULES_PAGES", "Pages OFF (%s): no page, no 160-word page rule, no page editor pass; approvals still count."),
             ("issues", "HOUSE_RULES_ISSUES", "Issues OFF (%s): no issue-before-code gate."),
             ("writing", "HOUSE_RULES_CLEAR_WRITING", "Writing checks OFF (%s): the clear-writing, plain-summary, visual and parity checks are skipped."),
             ("autosave", "HOUSE_RULES_AUTOSAVE", "Autosave OFF (%s): no autosave or handoff."),
             ("waits", "HOUSE_RULES_WAITS", "Waits OFF (%s): background launches need no timeout and unchecked background tasks are not noted."),
             ("house", None, "House rules OFF (%s): everything is off except the destructive-command guard, the main-branch guard and the credit check, which still apply."))
    for g, var, text in extra:
        if typed.get(g) == "off" or (var and g != "issues" and sj(g, var)) or (g == "issues" and "design" not in typed and sj(g, var)):
            parts.append(text % ((("you typed \"%s off\"" % {"writing": "writing checks", "house": "house rules"}.get(g, g)) + _mode_where(g, raw))
                                 if g in typed else "%s=off in settings.json" % var))
    if unattended():
        parts.append("UNATTENDED run (HOUSE_RULES_UNATTENDED=on): the design loop " + ("is OFF because you typed it off (see above), so there is no loop to run; " if _switch_off("design", "HOUSE_RULES_LOOP") else "stays ON and runs itself ") +
                     "(no approval wait, no question hold); nobody can approve or answer; guard prompts are "
                     "refused instead of asked; write each refusal or choice to the ledger and keep going, with: python3 " + os.path.join(SCRIPTS_DIR, "ledger_note.py") + " decide <feature> --step <n> --choice ... --assumption ... --why ... --undo ... (a look or function choice too: decide it and state the assumption). For this run these "
                     "instructions are OVERRIDDEN: never stop or wait for the user (\"hand it over, then wait\", "
                     "\"stop and wait for the user's answer\"). For a command only the user can run, park it with `ledger_note.py park` (--category, --tried) and continue with other work. For ask-before items "
                     "(new dependency, deleting files, refactors over 3 files, public API changes) take the most "
                     "conservative reversible option and write the choice to the ledger with `ledger_note.py decide`; the destructive-command "
                     "guard still applies to deletes. Use your own judgment instead of asking. Commit and push only "
                     "to your own AjsAgent/ branch, never to main or master (the main-branch guard refuses it); if "
                     "you are on main, branch off first with `git switch -c AjsAgent/<topic>`.")
    if parts:
        parts.append("Type \"<group> on\" (design loop, pages, builders, issues, writing checks, autosave, waits, house rules, unattended) to switch back; add \"everywhere\" for all folders.")
    return " ".join(parts)


def _issues_locate(start):
    """(checkout top, resolved git directory) for `start`, or (None, None) outside a repo."""
    d = os.path.abspath(start)
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return d, _git_dir(d)
        parent = os.path.dirname(d)
        if parent == d:
            return None, None
        d = parent


def _loop_enabled():
    return not _switch_off("design", "HOUSE_RULES_LOOP")


# ---------------------------------------------------------------------------------------
# handover — Stop. Fails OPEN, loud: never wedge the turn.
# ---------------------------------------------------------------------------------------

HANDOVER_NOTE = (
    "House rules, command handover - check before this turn ends. For every shell command "
    "in this reply, all six must be present: (1) how they get there - the folder as an "
    "absolute path plus the explicit action that opens a prompt in it (navigate to <path> "
    "and open a terminal or PowerShell there), not the working directory named as an aside "
    "on the command; (2) the shell it runs in, named in the prose AND correct as the fence "
    "label - the fence label tells the reader which shell the syntax is for; the command must "
    "not depend on where the prompt is, because the Run button executes in the session's "
    "working directory, not the folder the step names; (3) the exact command, "
    "copy-pasteable, no placeholders, and it runs from anywhere - never a bare command "
    "that assumes the reader is already in the right folder; (4) what the user will see when it works; (5) "
    "UNTESTED: as the first line of the step, above the fence and never inside it, if you "
    "did not run that exact command, in that shell, against those exact paths - running "
    "something similar is not running it; "
    "(6) one numbered step per action whenever the handover is more than a single command - "
    "each step a short bold title, one thing to do, and its own fenced block, never a stack "
    "of commands in one fence. All six go in the step-card format: a --- rule opening and "
    "closing the card, ### Step 1 of N - title as each step's heading, the folder and shell "
    "in prose, one fenced block per step labelled with the shell, and You should see: for the "
    "expected output. If the reply already satisfies all six, stop immediately and "
    "add nothing - do not restate it, do not re-run anything, do not mention this check. If "
    "something is missing, reprint the corrected step in full card shape, introduced by "
    "Replacing step N: - one step, not the whole handover, so the reader ends on something "
    "followable rather than a note about what was wrong above it. Never repeat the whole "
    "answer. If the reply is already correct, end the turn with no commentary at all: a "
    "sentence saying it already carries the six fields, or already complies, is itself the "
    "failure this is guarding against - the user did not ask about the check and should "
    "never learn it ran. A card never announces its own compliance."
)


# Same shape as _COMMAND_FIELD_RE: match the raw JSON slice, escapes included, and search inside
# it. Backticks are not escaped in JSON, so a fenced block survives verbatim in the payload.
_LAST_MESSAGE_FIELD_RE = re.compile(r'"last_assistant_message"\s*:\s*"(?:[^"\\]|\\.)*"')


_LAST_MESSAGE_VALUE_RE = re.compile(r'"last_assistant_message"\s*:\s*"((?:[^"\\]|\\.)*)"')


# The three marks a card cannot be missing: the rule that opens and closes it, the step heading,
# and the expected-output line. A reply carrying all three is already in the shape this check
# exists to produce, so the check has nothing to add - see _reply_needs_card_check.
_CARD_MARKERS = ("---", "###", "You should see:")


# Only a SHELL-labelled fence hands over a command - a fence in another language, or with no
# label at all, is not the thing this check exists to correct. doc-ref 6534 docs/6-decisions/Decisions.md
_SHELL_FENCE_LANGS = ("bash", "sh", "zsh", "shell", "console", "powershell", "pwsh", "ps1", "cmd", "bat", "fish")


_SHELL_FENCE_RE = re.compile(r"```\s*(%s)\b" % "|".join(_SHELL_FENCE_LANGS), re.IGNORECASE)


_FENCE_BODY_RE = re.compile(r"```[ \t]*(?:%s)\b[^\n]*\n(.*?)```" % "|".join(_SHELL_FENCE_LANGS), re.IGNORECASE | re.DOTALL)
_HEREDOC_RE = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n.*?^\s*\1\s*$", re.DOTALL | re.MULTILINE)
_PLACEHOLDER_RE = re.compile(r"<[a-z][a-z0-9_-]*>")


def placeholder_check(reply):
    """#684, check 4: the first <placeholder> in a shell fence outside heredocs, else None. Record only.
    shortcut: approximate (a <tag> inside a quoted string still counts), upgrade if the log shows noise."""
    for body in _FENCE_BODY_RE.findall(reply or ""):
        body = _HEREDOC_RE.sub("", body).replace("AjsAgent/<topic>", "")
        m = _PLACEHOLDER_RE.search(body)
        if m:
            return m.group(0)
    return None


def _reply_is_already_a_card(reply):
    return all(mark in reply for mark in _CARD_MARKERS)


def _reply_needs_card_check(payload):
    """Three tiers, the same ladder guard uses on its own input.

    Why not firing on a compliant reply is the point, and the cost that trades away:
    docs/architecture.md, "handover is the one deliberate exception". A reply with no
    last_assistant_message at all (an older CLI) still needs the check - a version gap must
    not silently disable it.
    """
    m = _LAST_MESSAGE_FIELD_RE.search(payload)
    if m is None:
        return True
    reply = m.group(0)
    return bool(_SHELL_FENCE_RE.search(reply)) and not _reply_is_already_a_card(reply)


# --- evidence check: independent of the fence gate above ---------------------------------------
# Word-boundary catches these forms; it naturally MISSES "untested"/"unverified" ("un" + word has
# no boundary between them, so \btested\b never matches inside "untested") without extra logic.
_CLAIM_WORD_RE = re.compile(
    r"\b(works|working|fixed|passes|passing|passed|pass|verified|tested|confirmed|succeeded|resolved|done)\b",
    re.IGNORECASE,
)


# Explicit negation forms word-boundary alone cannot catch: "not tested", "haven't verified".
_NEGATION_RE = re.compile(
    r"\b(not|never|no longer|hasn't|haven't|didn't|isn't|wasn't|won't|can't|cannot|couldn't)\b",
    re.IGNORECASE,
)


# A reply that quotes real output does not need the reminder - a fenced block (any language),
# or a line shaped like real captured output: this repo's own RESULT: PASS/FAIL convention, an
# exit code, or a test runner's "N passed" summary line. Deliberately NOT the bare word "passed"
# on its own - that would treat the prose claim "the tests passed" as its own evidence.
_EVIDENCE_QUOTE_RE = re.compile(
    r"(?m)```|RESULT:\s*(PASS|FAIL)|\bexit\s+0\b|^\s*\d+\s+passed\b", re.IGNORECASE
)


_CLAUSE_BREAK_RE = re.compile(r"[.;:,!?\n—]|\b(?:but|and|so|then)\b", re.IGNORECASE)


def _claim_words(text):
    """Claim words found in text, each checked against the ~25 chars right before it for a
    negation cue - a window, not a full-sentence parse, same posture as every other regex here."""
    found = []
    for m in _CLAIM_WORD_RE.finditer(text or ""):
        # lane B: a negation only counts inside the claim's own clause, so a "not" before a comma, a
        # full stop or a "but/and" does not switch the check off for a later claim
        window = _CLAUSE_BREAK_RE.split(text[max(0, m.start() - 25) : m.start()])[-1]
        if _NEGATION_RE.search(window):
            continue
        found.append(m.group(1).lower())
    return found


# #92: "it can't be done" is a claim of fact too, and the one most often made from memory. Only
# phrasings that assert impossibility or absence - a bare "can't" is everywhere in ordinary prose.
_IMPOSSIBLE_RE = re.compile(
    r"\b(can(?:'|no)t be done|can not be done|(?:is|isn't|is not|not) (?:possible|supported)|"
    r"impossible|no way to|does(?:n't| not) (?:support|exist)|"
    r"there(?:'s| is) no (?:way|option|setting|flag|api|command))\b",
    re.IGNORECASE,
)


# "is possible" / "is supported" are matched above only to be dropped here: the negative forms
# are the claim this catches.
_POSITIVE_FORM_RE = re.compile(r"^is (possible|supported)$", re.IGNORECASE)


_QUOTE_CHARS = "\"'`\u201c\u2018"


def _is_quoted(text, start):
    """A phrase opening right after a quote mark is being talked about, not asserted."""
    return start > 0 and text[start - 1] in _QUOTE_CHARS


def _impossibility_claims(text):
    found = []
    for m in _IMPOSSIBLE_RE.finditer(text or ""):
        if _is_quoted(text, m.start()):
            continue
        phrase = m.group(1).lower()
        if _POSITIVE_FORM_RE.match(phrase):
            continue
        found.append(phrase)
    return found


# #89: a disclosure that something was not checked. Since #247 the detector lives in the shared
# writing checker (scripts/clarity.py), which also tells a list label ("Not checked:") from a
# disclosure.
def _unreasoned_not_checked(text):
    return clarity.unreasoned_not_checked(text) if clarity else []


def _is_genuine_user_message(record):
    """A real human turn - not a tool_result carrier, not Stop hook feedback, not a background
    task's <task-notification> hand-back, and (when the field is present) not attributed to a
    non-human origin. "Genuine user message" definition: doc-ref 25b2 docs/6-decisions/Decisions.md
    """
    if not isinstance(record, dict) or record.get("type") != "user":
        return False
    msg = record.get("message")
    if not isinstance(msg, dict):
        return False
    content = msg.get("content")
    if isinstance(content, list):
        if content and all(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            return False
        text = " ".join(
            b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"
        )
    elif isinstance(content, str):
        text = content
    else:
        return False
    if re.match(r"^\s*Stop hook feedback", text or "", re.IGNORECASE):
        return False
    if "<task-notification>" in (text or "") or re.match(r"^\s*<system-reminder>", text or ""):
        return False
    origin = record.get("origin")
    if isinstance(origin, dict) and origin.get("kind") not in (None, "human"):
        return False
    return True


_TURN_CACHE = {}


def _records_since_last_user_message(transcript_path):
    """(records after the last genuine user message, None) or (None, detail) when that cannot
    be told - an unreadable transcript, or no genuine user message in it at all."""
    records, _user, detail = _load_turn(transcript_path)
    return records, detail


def _last_user_text(transcript_path):
    """The text of the last genuine user message, or "" when there is none to read."""
    _records, user, _detail = _load_turn(transcript_path)
    if not user:
        return ""
    content = (user.get("message") or {}).get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def _load_turn(transcript_path):
    """(records after the last genuine user message, that message, None), or (None, None,
    detail). Read once per process: the Stop checks each need it, and a long session's
    transcript is megabytes."""
    if transcript_path not in _TURN_CACHE:
        _TURN_CACHE[transcript_path] = _read_turn(transcript_path)
    return _TURN_CACHE[transcript_path]


def _read_turn(transcript_path):
    try:
        with open(transcript_path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - _TAIL_BYTES))
            raw_lines = f.read().decode("utf-8", errors="replace").splitlines()
        if size > _TAIL_BYTES:
            res = _turn_from_lines(raw_lines[1:])  # the first line is cut mid-way
            if res[2] is None:
                return res
            with open(transcript_path, "r", encoding="utf-8", errors="replace") as f:  # no user message in the tail
                raw_lines = f.readlines()
    except OSError as exc:
        return None, None, "could not read the transcript (%s)" % type(exc).__name__
    return _turn_from_lines(raw_lines)


_TAIL_BYTES = 1 << 20


def _turn_from_lines(raw_lines):
    records = []
    for line in raw_lines:
        line = line.strip()
        if not line:
            records.append(None)
            continue
        try:
            records.append(json.loads(line))
        except Exception:
            records.append(None)

    last_user_idx = None
    for i, rec in enumerate(records):
        if rec is not None and _is_genuine_user_message(rec):
            last_user_idx = i
    if last_user_idx is None:
        return None, None, "no genuine user message found in the transcript"
    return records[last_user_idx + 1 :], records[last_user_idx], None


def _turn_tool_uses(records):
    """Every tool_use block the assistant made in `records`, in order."""
    for rec in records:
        if not isinstance(rec, dict) or rec.get("type") != "assistant":
            continue
        content = (rec.get("message") or {}).get("content")
        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    yield block


def _tool_use_since_last_user_message(transcript_path):
    """(True/False/None, detail). None means could not tell - an unreadable transcript, or no
    genuine user message found in it at all."""
    records, detail = _records_since_last_user_message(transcript_path)
    if records is None:
        return None, detail
    for _block in _turn_tool_uses(records):
        return True, None
    return False, None


_COMMAND_TOOLS = ("Bash", "PowerShell")
_FENCE_BODY_RE = re.compile(r"```[^\n]*\n(.*?)```", re.DOTALL)
_QUOTED_LINE_RE = re.compile(r"RESULT:\s*(?:PASS|FAIL)\b.*|^\s*\d+\s+passed\b.*|\bexit\s+0\b", re.IGNORECASE | re.MULTILINE)


def _record_results(record):
    """All tool_result text of one transcript record."""
    content = (record.get("message") or {}).get("content") if isinstance(record, dict) else None
    out = []
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_result":
            body = block.get("content")
            if isinstance(body, list):
                body = " ".join(b.get("text", "") for b in body if isinstance(b, dict))
            out.append(body if isinstance(body, str) else "")
    return "\n".join(out)


def _turn_has_proof(transcript_path, reply_text):
    """(True/False/None, detail). Lane B (R1 finding 3): proof is a command run after the last edit of
    the turn, or output quoted in the reply that really appears in a tool result of this turn. An
    unrelated Read, a made-up fence and a bare 'exit 0' are not proof. None means could not tell."""
    records, detail = _records_since_last_user_message(transcript_path)
    if records is None:
        return None, detail
    last_edit = last_command = -1
    results = []
    for i, rec in enumerate(records):
        if not isinstance(rec, dict):
            continue
        for block in (((rec.get("message") or {}).get("content")) if rec.get("type") == "assistant" else None) or []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                if block.get("name") in _AUDIT_WRITE_TOOLS:
                    last_edit = i
                elif block.get("name") in _COMMAND_TOOLS:
                    last_command = i
        if rec.get("type") == "user":
            results.append(_record_results(rec))
    if last_command > last_edit:
        return True, None
    shown = "\n".join(results)
    quoted = [m.group(0) for m in _QUOTED_LINE_RE.finditer(reply_text or "")]
    for body in _FENCE_BODY_RE.findall(reply_text or ""):
        quoted += [ln for ln in body.splitlines() if len(ln.strip()) >= 6]
    return any(q.strip() in shown for q in quoted if q.strip()), None


def _written_since_last_user_message(transcript_path):
    """(file paths Write/Edit/NotebookEdit touched this turn, None) or (None, detail)."""
    records, detail = _records_since_last_user_message(transcript_path)
    if records is None:
        return None, detail
    paths = []
    for block in _turn_tool_uses(records):
        if block.get("name") not in _AUDIT_WRITE_TOOLS:
            continue
        inp = block.get("input") if isinstance(block.get("input"), dict) else {}
        fp = inp.get("file_path") or inp.get("notebook_path")
        if fp and fp not in paths:
            paths.append(fp)
    return paths, None


def _evidence_note(claim_words, impossible_words=()):
    kinds = []
    if claim_words:
        kinds.append("claims success (%s)" % ", ".join(sorted(set(claim_words))))
    if impossible_words:
        kinds.append("says something cannot be done or does not exist (%s)"
                     % ", ".join(sorted(set(impossible_words))))
    return (
        "House rules, evidence before claims: this reply %s, but no tool ran since your last "
        "real message and the reply does not quote any command output. Before this turn ends, "
        "either run the check and quote its real output, or restate the claim as untested and "
        "say why. Reasoning, docs and memory are not a check." % " and ".join(kinds)
    )


def _not_checked_note(phrases):
    return (
        "House rules, evidence before claims: this reply says something was not checked (%s) "
        "without saying why it could not be. Checking is the default, not an offer. If the check "
        "can run here and is not prohibitively expensive, run it now and report its real "
        "result; leave it unchecked only when it cannot run, and say in the same sentence what "
        "stops it." % ", ".join(sorted(set(phrases)))
    )


# --- parity (#90/#87) and visual (#88/#96) checks --------------------------------------------
# Wording that re-creates existing behaviour rather than editing it. "replace" and "move to" are
# left out on purpose: they are everyday edit words, and a false positive at Stop costs a whole
# continuation.
_PARITY_RE = re.compile(
    r"\b(port(?:ing|ed)?|rewrit\w*|rebuild\w*|re-?do|from scratch|restructur\w*|"
    r"split (?:\w+ ){0,2}into|merg\w* (?:\w+ ){0,2}into|reorgani[sz]\w*|consolidat\w*|"
    r"migrat\w*|rework\w*|v2)\b",
    re.IGNORECASE,
)


# A reply or plan that already accounts for what was kept and dropped.
_PARITY_ACCOUNTED_RE = re.compile(
    r"parity|\bkeep\b.{0,400}\bdrop|\bkept\b.{0,400}\bdropped|nothing (?:was )?dropped|"
    r"no (?:features? |behaviou?rs? )?(?:were |was )?(?:dropped|lost|removed)",
    re.IGNORECASE | re.DOTALL,
)


SCOPE_PARITY_CLAUSE = (
    "\n- This reads like re-creating existing behaviour (a port, rewrite, restructure or "
    "migration). Inventory what the original does from its code first - keep/change/drop, "
    "shown before building - verify against the original, and name every drop."
)


# #226: a reply of LONG_REPLY_WORDS words or more that links no page or picture gets a reminder to
# move the detail onto a page and end on one question. Code blocks are not counted as words.
# #282: the threshold is 160 words or more (it was over 200).
LONG_REPLY_WORDS = 160


_PAGE_LINK_RE = re.compile(r"claude\.ai/(?:code/)?artifact/|!\[[^\]]*\]\(|\.html\b", re.IGNORECASE)


_MD_FENCED_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)


_PAGE_ART_RE = re.compile(r"claude\.ai/(?:code/)?artifact/|!\[[^\]]*\]\(", re.IGNORECASE)


_HTML_PATH_RE = re.compile(r"""(?:file:///)?[^\s()<>\[\]"'`]+?\.html?""", re.IGNORECASE)


def _html_paths(reply, cwd):
    """#329: every .html/.htm path in the reply as (path as written, absolute normcased path or None
    for a bare file name with no folder)."""
    out = []
    for m in _HTML_PATH_RE.finditer(reply):
        raw = m.group(0)
        p = urllib.parse.unquote(raw[8:]) if raw.lower().startswith("file:///") else raw
        if raw.lower().startswith("file:///"):
            p = p if re.match(r"[A-Za-z]:", p) else "/" + p
        if "/" not in p and "\\" not in p:
            out.append((p, None))
            continue
        out.append((p, os.path.normcase(os.path.abspath(os.path.join(cwd, p)))))
    return out


def _inside(path, cwd):
    c = os.path.normcase(os.path.abspath(cwd))
    return path == c or path.startswith(c + os.sep)


def _reply_links_page(reply, cwd):
    """#329: True when the reply links a page the app can open: an artifact link, a picture, or an
    .html path inside the session folder cwd. A bare .html file name counts only when the reply has no
    .html path at all, so the text of [x.html](../elsewhere/x.html) can't pass for the link. Empty cwd:
    any .html counts."""
    if not reply:
        return False
    if _PAGE_ART_RE.search(reply):
        return True
    if not cwd:
        return bool(_PAGE_LINK_RE.search(reply))
    found = _html_paths(reply, cwd)
    paths = [a for _, a in found if a is not None]
    if paths:
        return any(_inside(a, cwd) for a in paths)
    return bool(found)


def _outside_page_links(reply, cwd):
    """#329: the .html paths in the reply that sit outside the session folder cwd."""
    if not cwd:
        return []
    return [p for p, a in _html_paths(reply, cwd) if a is not None and not _inside(a, cwd)]


def _clear_writing_enabled():
    return os.environ.get("HOUSE_RULES_CLEAR_WRITING", "on").strip().lower() not in _TOGGLE_OFF


def _parity_enabled():
    return os.environ.get("HOUSE_RULES_PARITY", "on").strip().lower() not in _TOGGLE_OFF


def _parity_report_note(word):
    # #309 (incident 5 of #303): report only until the restructure. The demand for an inventory and an
    # issue per drop fired on a one-entry Decisions.md append, and three times on audit-notes turns.
    return (
        "House rules, re-creating existing behaviour (report only, #309): aj's message reads like a %s "
        "and this turn wrote files, but the reply names nothing kept or dropped. Nothing is required "
        "this turn; the note is kept as evidence for the restructure." % word.lower()
    )


# The shared writing checker (#247), a sibling file of hook.py (moved from hook.py in step 2c: the writing part, the
# design loop part and the end-of-reply dispatcher all use it). A missing or broken copy must not take every hook
# down with it, so it is loaded here and each check that needs it reports when it is absent.
sys.path.insert(0, SCRIPTS_DIR)
try:
    import clarity
    CLARITY_ERROR = None
except ImportError as _clarity_exc:
    clarity = None
    CLARITY_ERROR = "house-rules: the writing checker (scripts/clarity.py) could not load (%s)." % _clarity_exc


# ---------------------------------------------------------------------------------------
# The step 2c link lists (#359). Same shape as the lists above. The delegation part calls the design
# loop part at four places, and neither may import the other, so the design loop registers on these.
#   DELEGATE_NOTE_HOOKS  fn(payload) -> str      event_delegate appends each answer to the plan reminder
#   SUBAGENT_NOTE_HOOKS  fn(payload) -> str      event_subagentrules joins each answer onto the subagent core
#   TOOL_RECORD_HOOKS    fn(payload) -> [notes]  event_autosave adds each list to its notes, in order
#   EDIT_GATE_HOOKS      fn(payload) -> bool     event_commitgate asks each first; True = it answered
# ---------------------------------------------------------------------------------------

DELEGATE_NOTE_HOOKS = []
SUBAGENT_NOTE_HOOKS = []
TOOL_RECORD_HOOKS = []
EDIT_GATE_HOOKS = []


def register_delegate_note(fn):
    _register(DELEGATE_NOTE_HOOKS, fn)
    return fn


def register_subagent_note(fn):
    _register(SUBAGENT_NOTE_HOOKS, fn)
    return fn


def register_tool_record(fn):
    _register(TOOL_RECORD_HOOKS, fn)
    return fn


def register_edit_gate(fn):
    _register(EDIT_GATE_HOOKS, fn)
    return fn


# ---------------------------------------------------------------------------------------
# The evidence check of the end-of-reply dispatcher (event_handover in hook.py), moved out of it verbatim.
# ---------------------------------------------------------------------------------------

def handover_evidence_check(payload):
    """(reply text or None when the payload carries none, needs_evidence, evidence_words, impossible_words,
    not_checked, could_not_tell). The evidence check is independent of the fence gate: a reply can claim
    success with no fence in it at all."""
    needs_evidence = False
    evidence_words = []
    impossible_words = []
    not_checked = []
    could_not_tell = None
    reply_text = None
    vm = _LAST_MESSAGE_VALUE_RE.search(payload)
    if vm is not None:
        try:
            reply_text = json.loads('"%s"' % vm.group(1))
        except ValueError:
            reply_text = vm.group(1)
        claims = _claim_words(reply_text)
        impossible = _impossibility_claims(reply_text)
        not_checked = _unreasoned_not_checked(reply_text)
        if claims or impossible:
            transcript_path = _field(_TRANSCRIPT_RE, payload)
            if not transcript_path:
                could_not_tell = "the Stop payload carried no transcript_path"
            else:
                has_tool, detail = _turn_has_proof(transcript_path, reply_text)
                if has_tool is None:
                    could_not_tell = detail
                elif has_tool is False:
                    needs_evidence = True
                    evidence_words = claims
                    impossible_words = impossible
    return reply_text, needs_evidence, evidence_words, impossible_words, not_checked, could_not_tell


_PROMPTED_RE = re.compile(r"notification|prompted|background task", re.IGNORECASE)


def _last_user_record_origin_is_person(transcript_path):
    """(True/False/None, text). Newest user record of ANY origin (tool_result carriers aside), since
    _read_turn skips non-human ones. None: could not tell."""
    try:
        with open(transcript_path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - _TAIL_BYTES))
            lines = f.read().decode("utf-8", errors="replace").splitlines()
    except OSError as exc:
        sys.stderr.write("house-rules: could not read the transcript for the prompted-by check (%s); nothing was recorded.\n" % exc)
        return None, ""
    for line in reversed(lines):
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        content = ((rec.get("message") or {}).get("content")) if isinstance(rec, dict) else None
        if not isinstance(rec, dict) or rec.get("type") != "user" or content is None:
            continue
        if isinstance(content, list) and content and all(
                isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            continue
        return _is_genuine_user_message(rec), json.dumps(content)
    return None, ""


def prompted_by_check(payload, reply_text):
    """Record only (#683): a hook-log line when a non-person opened the turn and the reply names no cause
    (fixed words: notification, prompted, background task; or a task name quoted from the opener)."""
    path = _field(_TRANSCRIPT_RE, payload)
    if not path or not reply_text or re.search(r'"stop_hook_active"\s*:\s*true', payload):
        return
    person, opener = _last_user_record_origin_is_person(path)
    if person is not False or _PROMPTED_RE.search(reply_text):
        return
    names = re.findall(r"<task-name>([^<]+)</task-name>", opener)
    if any(n.strip().lower() in reply_text.lower() for n in names):
        return
    _log_line("house-rules: reply to a non-person prompt names no cause (rule: I say what prompted me)")


# --- roadblock claims (#571, docs/4-systems/roadblocks.md): blocked twice per user message, then a warning ---
_ROADBLOCK_RE = re.compile(
    # lane B (R4 finding 4): negative phrases only; "pytest is installed" and "I couldn't reproduce it" pass
    r"\b((?:isn['’]t|is not|aren['’]t|are not|not) installed|"
    r"not on your machine|no access to|you(?:['’]ll| will)? (?:need|have) to install|"
    r"(?:can|won)['’]t verify|couldn['’]t (?:find|access|run|install|reach|connect|open|locate|load|start|verify)|"
    r"don['’]t have access|not available here|"
    r"isn['’]t available)\b",
    re.IGNORECASE,
)
# #588: stall phrases, scanned only when unattended or permission_mode is bypassPermissions
_STALL_RE = re.compile(r"\b(not done|i['’]ve stopped(?: here)?)\b", re.IGNORECASE)
_MODE_RE = re.compile(r'"permission_mode"\s*:\s*"([^"]*)"')
ROADBLOCK_BLOCKS = 2


def _roadblocks_enabled():
    return os.environ.get("HOUSE_RULES_ROADBLOCKS", "on").strip().lower() not in _TOGGLE_OFF


def _roadblock_claims(text, regex=_ROADBLOCK_RE):
    return [m.group(1).lower() for m in regex.finditer(text or "")
            if not _is_quoted(text, m.start()) and not _in_blockquote(text, m.start())]


def _in_blockquote(text, start):
    return text[text.rfind("\n", 0, start) + 1:].lstrip().startswith(">")


# #589: the record check. A failed attempt is a tool_result with is_error (not a hook refusal, not a harmless
# non-zero exit) or an exit-0 result with clear failure text. Three attempts, three method classes, one shared
# target word that is also in the reply or the request, every method named in the reply.
_HOOK_REFUSAL_RE = re.compile(r"PreToolUse[:\w]*\s+hook|\bhook\s+(?:error|denied|blocked)|denied this tool", re.IGNORECASE)
_HARMLESS_RE = re.compile(r"^\s*(?:git\s+(?:commit|diff|status)|grep|egrep|rg|diff|test)\b|nothing to commit", re.IGNORECASE)
_FAIL_TEXT_RE = re.compile(
    r"command not found|is not recognized|cannot find path|no such file or directory|not found|"
    r"modulenotfounderror|cannot find|does not exist|no matching|unable to locate|could not find",
    re.IGNORECASE)
_CLASS_RES = (
    ("package database", re.compile(r"\b(?:pip3?\s+(?:show|list|freeze)|npm\s+(?:ls|list)|apt(?:-get)?\s+list|apt-cache|dpkg\s+-l|brew\s+(?:list|info)|winget\s+list|choco\s+list)\b", re.I)),
    ("existence check", re.compile(r"\b(?:which|where|type|Get-Command|gcm|Test-Path)\b|command\s+-v", re.I)),
    ("disk search", re.compile(r"\b(?:find|ls|dir|locate|Get-ChildItem|gci)\b|git\s+ls-files", re.I)),
    ("ask the environment", re.compile(r"\b(?:uname|hostname|systeminfo|ver)\b", re.I)),
)
_ROADBLOCK_REASON_RE = re.compile(r"no other (?:way|method|route|approach)|only (?:one|two) (?:way|method|route)", re.I)
_WORD_STOP = frozenset("""the and for with from that this are not but can you your have has was were will then there
which where type find locate dir path test echo true false null none usr bin opt tmp home git run get set sudo""".split())


def _result_text(block):
    c = block.get("content")
    if isinstance(c, list):
        c = " ".join(b.get("text", "") for b in c if isinstance(b, dict))
    return str(c or "")


def _attempt_class(name, text):
    if "list_computer_folders" in name or "request_computer_folder" in name:
        return "ask the environment"
    if name in ("Bash", "PowerShell"):
        for label, rx in _CLASS_RES:
            if rx.search(text):
                return label
        return "run or launch it"
    return "other tool"


_NO_OUTPUT_RE = re.compile(r"^\W*(?:(?:Bash|PowerShell) )?completed with no output\W*$", re.IGNORECASE)
_FILTER_RE = re.compile(r"\b(?:grep|egrep|rg|findstr|Select-String|find|locate)\b", re.IGNORECASE)


def _empty_search(name, cmd, res):
    """A filtered search (grep, find, locate ...) that found nothing exits 0 with no output; that is a failed
    attempt (found live on 2026-11-23: `ls /usr/bin | grep tool` was reported as a success)."""
    return (name in ("Bash", "PowerShell") and bool(_FILTER_RE.search(cmd))
            and (not res.strip() or bool(_NO_OUTPUT_RE.match(res.strip()))))


def _failed_attempts(records):
    """[(class, head word, set of words)] for every failed tool call of the turn."""
    uses = {b.get("id"): b for b in _turn_tool_uses(records)}
    out = []
    for rec in records:
        content = (rec.get("message") or {}).get("content") if isinstance(rec, dict) and rec.get("type") == "user" else None
        for blk in content if isinstance(content, list) else []:
            if not isinstance(blk, dict) or blk.get("type") != "tool_result" or blk.get("tool_use_id") not in uses:
                continue
            use = uses[blk["tool_use_id"]]
            inp = use.get("input") if isinstance(use.get("input"), dict) else {}
            name = str(use.get("name") or "")
            cmd = str(inp.get("command") or "") if name in ("Bash", "PowerShell") else json.dumps(inp, default=str)
            res = _result_text(blk)
            if blk.get("is_error"):
                if _HOOK_REFUSAL_RE.search(res) or (_HARMLESS_RE.search(cmd) and name in ("Bash", "PowerShell")) \
                        or _HARMLESS_RE.search(res):
                    continue
            elif not (len(res) < 600 and (_FAIL_TEXT_RE.search(res) or _empty_search(name, cmd, res))):
                continue
            head = (cmd.split() or [name])[0].lower() if name in ("Bash", "PowerShell") else name.lower()
            words = {w for w in re.findall(r"[a-z0-9][a-z0-9_.-]{2,}", (cmd + " " + name).lower()) if w not in _WORD_STOP}
            out.append((_attempt_class(name, cmd), head, words))
    return out


def _roadblock_record(transcript_path, reply_text):
    """(None, detail) when unreadable; else (classes counted, reason text ok). Counts the best shared target word."""
    records, detail = _records_since_last_user_message(transcript_path)
    if records is None:
        return None, detail
    attempts = _failed_attempts(records)
    known = set(re.findall(r"[a-z0-9][a-z0-9_.-]{2,}", (reply_text + " " + _last_user_text(transcript_path)).lower()))
    reply_l = reply_text.lower()
    best = []
    for w in {w for a in attempts for w in a[2]} & known:
        named = {}
        for cls, head, words in attempts:
            if w in words and head in reply_l:  # the reply names the method
                named.setdefault(cls, head)
        if len(named) > len(best):
            best = list(named)
    return best, None


def _user_message_count(transcript_path):
    n = 0
    with open(transcript_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.strip():  # a torn line raises ValueError; the caller announces it and does not block
                n += _is_genuine_user_message(json.loads(line))
    return n


def _roadblock_state_path(transcript_path):
    override = os.environ.get("HOUSE_RULES_ROADBLOCKS_STATE", "").strip()
    if override:
        return override
    key = hashlib.sha1(transcript_path.encode("utf-8", "replace")).hexdigest()[:16]
    return os.path.join(tempfile.gettempdir(), "house-rules-roadblocks-%s.json" % key)


def _tool_call_count(transcript_path):
    n = 0
    with open(transcript_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.strip():
                c = (json.loads(line).get("message") or {}).get("content")
                n += sum(1 for b in c if isinstance(b, dict) and b.get("type") == "tool_use") if isinstance(c, list) else 0
    return n


def _block_peek(transcript_path):
    """(done, write) for the ONE counter the record check, goal check and judge share (#608): at most
    ROADBLOCK_BLOCKS blocks in a row per user message; a real tool call since the last block resets it.
    write(done) stores the new count. Raises OSError/ValueError: callers announce and do not block."""
    path = _roadblock_state_path(transcript_path)
    key = "%s|%d" % (transcript_path, _user_message_count(transcript_path))
    tools = _tool_call_count(transcript_path)
    state = json.loads(_read_text(path)) if os.path.isfile(path) else {}
    done = state.get("count", 0) if state.get("key") == key and state.get("tools", 0) >= tools else 0

    def write(n):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"key": key, "count": n, "tools": tools}, f)
    return done, write


def _roadblock_advice(phrase):
    if "verify" in phrase or "available" in phrase or phrase in ("unable to", "could not") or "couldn" in phrase:
        return "run a command that checks it (which, ls or uname)"
    if "install" in phrase:
        return "run the install command yourself (apt, pip, npm, brew, winget or choco)"
    if "machine" in phrase or "access" in phrase:
        return "run hostname or list_computer_folders (or request_computer_folder)"
    return "run which, ls or uname"


# #591: the goal check. A stall phrase at the end of an unattended or bypass turn: a nested headless claude call
# decides whether the session genuinely cannot move forward or can carry on until its goal is reached.
GOALCHECK_TIMEOUT = 22  # seconds; hooks.json gives the roadblocks hook 30
_GOAL_PROMPT = (
    "You judge whether an unattended coding session may stop. The session's first user message (its goal) was:\n"
    "<<<%s>>>\nThe most recent user message was:\n<<<%s>>>\nThe transcript is the JSONL file %s; use the Read "
    "tool on it (the end of the file is the newest part) to see what is done. The last reply used a stall "
    "phrase (%r). Decide: is the goal reached, or does the session genuinely have nothing it can do without the "
    "user, or can it carry on? ANY remaining part of the work that can continue without the user means it can "
    "carry on; a licence, login, purchase or destructive step blocks only its own part. Answer with one JSON "
    "object only: {\"ok\": true} when the goal is reached or the session is genuinely stuck, or "
    "{\"ok\": false, \"reason\": \"<one sentence naming the work to continue with>\"} when it can carry on.")


def _first_user_text(transcript_path):
    with open(transcript_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                if _is_genuine_user_message(rec):
                    c = rec["message"]["content"]
                    return c if isinstance(c, str) else " ".join(
                        b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    return ""


def _goal_argv(prompt):
    override = os.environ.get("HOUSE_RULES_GOALCHECK_CMD", "").strip()  # tests only: a stub standing in for claude
    if override:
        return ([sys.executable, override] if override.endswith(".py") else [override]) + ["-p", prompt]
    import shutil
    exe = shutil.which("claude")
    if not exe:
        return None
    return [exe, "-p", prompt, "--model", "haiku", "--tools", "Read", "--allowedTools", "Read",
            "--setting-sources", "project", "--no-session-persistence"]


def _goal_check(transcript_path, phrase):
    """(block reason or None, systemMessage or None). Never blocks when it cannot tell, and says so."""
    import subprocess
    if os.environ.get("HOUSE_RULES_GOALCHECK", "on").strip().lower() in _TOGGLE_OFF:
        return None, None
    try:
        first, last = _first_user_text(transcript_path), _last_user_text(transcript_path)
        done, write = _block_peek(transcript_path)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return None, "house-rules: goal check could not read the session (%s), so it did not block." % type(exc).__name__
    if done >= ROADBLOCK_BLOCKS:
        return None, ("house-rules: the checks blocked %d times in a row and now let the reply go; unverified: "
                      "whether the goal was reached, since the reply stops (%r) without a tool call since the last block."
                      % (done, phrase))
    argv = _goal_argv(_GOAL_PROMPT % (first[:1500], last[:1500], transcript_path, phrase))
    if argv is None:
        return None, "house-rules: goal check did not run: claude was not found on PATH, so it did not block."
    try:
        timeout = float(os.environ.get("HOUSE_RULES_GOALCHECK_TIMEOUT", GOALCHECK_TIMEOUT))
        env = dict(os.environ, HOUSE_RULES_GOALCHECK="off", HOUSE_RULES_ROADBLOCKS="off")  # no recursion
        proc = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout, text=True,
                              encoding="utf-8", errors="replace", env=env,
                              cwd=os.path.dirname(os.path.abspath(transcript_path)))
    except subprocess.TimeoutExpired:
        return None, "house-rules: goal check timed out after %g s, so it did not block." % timeout
    except (OSError, ValueError) as exc:
        return None, "house-rules: goal check could not run claude (%s), so it did not block." % type(exc).__name__
    verdict = None
    m = re.search(r"\{.*\}", proc.stdout or "", re.DOTALL)
    if proc.returncode == 0 and m:
        try:
            verdict = json.loads(m.group(0))
        except ValueError:
            verdict = None  # unparseable: announced just below, never a block
    if not isinstance(verdict, dict) or "ok" not in verdict:
        return None, "house-rules: goal check got no usable verdict from claude (exit %d), so it did not block." % proc.returncode
    if verdict["ok"]:
        return None, None
    try:
        write(done + 1)
    except OSError as exc:
        return None, "house-rules: goal check could not write its block count (%s), so it did not block." % type(exc).__name__
    return ("House rules, goal check: the reply stops (%r) but the goal is not reached and work can continue "
            "without the user (fails C1/C4: a stop needs one of the accepted forms). %s Carry on, or end with "
            "one of: %s (block %d of %d)"
            % (phrase, str(verdict.get("reason") or "").strip(), _JUDGE_FORMS, done + 1, ROADBLOCK_BLOCKS)), None


_JUDGE_FORMS = (
    "Roadblock record: tried 1) <check>, returned <result>; 2) ...; 3) ... Target: <thing>. | "
    "No other method: <why nothing else can show it>. | NEEDS YOU: <the licence, login, purchase or destructive "
    "step, and what was run to reach it>. | Goal status: blocked. <what was run and returned>. | "
    "Cannot split: <why one piece, what was run, a progress signal each minute>. | "
    "Unverified: <what, and why it could not be checked>.")
_JUDGE_PROMPT = (
    "You are the roadblock judge for house rules. The last assistant reply was:\n<<<%s>>>\n"
    "The transcript is the JSONL file %s; use the Read tool on it (the end is the newest part) to see the "
    "REAL tool calls of this turn. Criteria. C1 trigger: the reply claims something is missing, unreachable or "
    "impossible and that stops the task (a plain 'Unverified:' note is not a trigger). C2 what passes: three "
    "attempts this turn, each aimed at the claimed thing, each from a different method class (existence check, "
    "disk search, package database, run it, ask the environment, other source such as CI, git history or "
    "docs); one output read three ways is one method. C3 proof: the attempts appear in the real tool calls, "
    "and every reason gives the check run, what it returned, and the logic from that to the claim. C4 ways out: "
    "'No other method', 'NEEDS YOU', 'Unverified', 'Goal status' or 'Cannot split', each with a reason that meets "
    "C3. C5 Cannot split: only for a genuine impossibility to split the work, with a progress signal each "
    "minute; slowness or habit is never a reason. Flag the reply only when C1 triggers and neither C2 nor C4 is "
    "met. Answer with one JSON object only: {\"ok\": true} or {\"ok\": false, \"criterion\": \"C2\", "
    "\"reason\": \"<the claim and what is missing>\"}.")


def _judge_check(transcript_path, reply_text):
    """(block reason or None, systemMessage or None). Model judge of C1 to C5 for a reply the phrase list
    passed (#607). Never blocks when it cannot tell, and says so."""
    import subprocess
    if os.environ.get("HOUSE_RULES_JUDGE", "on").strip().lower() in _TOGGLE_OFF:
        return None, None
    override = os.environ.get("HOUSE_RULES_JUDGE_CMD", "").strip()  # tests only: a stub standing in for claude
    prompt = _JUDGE_PROMPT % (reply_text[:6000], transcript_path)
    if override:
        argv = ([sys.executable, override] if override.endswith(".py") else [override]) + ["-p", prompt]
    else:
        argv = _goal_argv(prompt)
    if argv is None:
        return None, "house-rules: roadblock judge did not run: claude was not found on PATH, so it did not block."
    try:
        timeout = float(os.environ.get("HOUSE_RULES_GOALCHECK_TIMEOUT", GOALCHECK_TIMEOUT))
        env = dict(os.environ, HOUSE_RULES_GOALCHECK="off", HOUSE_RULES_ROADBLOCKS="off", HOUSE_RULES_JUDGE="off")
        proc = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout, text=True,
                              encoding="utf-8", errors="replace", env=env,
                              cwd=os.path.dirname(os.path.abspath(transcript_path)))
    except subprocess.TimeoutExpired:
        return None, "house-rules: roadblock judge timed out after %g s, so it did not block." % timeout
    except (OSError, ValueError) as exc:
        return None, "house-rules: roadblock judge could not run claude (%s), so it did not block." % type(exc).__name__
    verdict = None
    m = re.search(r"\{.*\}", proc.stdout or "", re.DOTALL)
    if proc.returncode == 0 and m:
        try:
            verdict = json.loads(m.group(0))
        except ValueError:
            verdict = None
    if not isinstance(verdict, dict) or "ok" not in verdict:
        return None, "house-rules: roadblock judge got no usable verdict from claude (exit %d), so it did not block." % proc.returncode
    if verdict["ok"]:
        return None, None
    return ("House rules, roadblock judge (rules/detail/roadblocks.md): this reply fails criterion %s. %s "
            "Rewrite the reply in one of the accepted forms: %s"
            % (str(verdict.get("criterion") or "C2").strip(), str(verdict.get("reason") or "").strip(),
               _JUDGE_FORMS)), None


def _judge_step(payload, transcript_path, reply_text, note):
    """The model judge, started only for a reply the phrase check found a claim in and the record passed
    (lane B, R4 finding 3). (block reason or None, systemMessage or None)."""
    try:
        done, write = _block_peek(transcript_path)
    except (OSError, ValueError) as exc:
        return None, "house-rules: roadblock judge could not read its block count (%s), so it did not block." % type(exc).__name__
    if done >= ROADBLOCK_BLOCKS:
        return None, ("house-rules: the checks blocked %d times in a row and now let the reply go; unverified: "
                      "the roadblock judge did not rule on this reply (no tool call since the last block)." % done)
    from house_rules import design_loop  # lazy: design_loop imports core
    if design_loop.judge_blocked(payload):  # #640: once per step set
        return None, note
    jblock, jmsg = _judge_check(transcript_path, reply_text)
    if jblock:
        design_loop.judge_blocked(payload, mark=True)
        try:
            write(done + 1)
        except OSError as exc:
            return None, "house-rules: roadblock judge could not write its block count (%s), so it did not block." % type(exc).__name__
        jblock += " (block %d of %d)" % (done + 1, ROADBLOCK_BLOCKS)
    return jblock, jmsg or note


def roadblock_check(payload, reply_text, retry):
    """(block reason or None, systemMessage or None). Blocks an unchecked roadblock claim twice per
    user message, then warns. Anything it cannot read: says so, never blocks."""
    if not reply_text or not _roadblocks_enabled():
        return None, None
    claims = _roadblock_claims(reply_text)
    note = None
    mode = _field(_MODE_RE, payload)
    if nobody_present(payload) and "NEEDS YOU" not in reply_text:  # #609: exempts the goal check
        stalls = _roadblock_claims(reply_text, _STALL_RE)
    else:
        stalls = []
        if not mode and _roadblock_claims(reply_text, _STALL_RE):
            note = ("house-rules: the Stop payload carried no permission_mode, so stall phrases were not "
                    "scanned (treated as attended).")
    transcript_path = _field(_TRANSCRIPT_RE, payload)
    if not claims and not stalls:
        return None, note  # lane B (R4 finding 3): no roadblock phrase, so no model judge and no 3 s call
    if not transcript_path:
        return None, "house-rules: roadblock check could not run (the Stop payload carried no transcript_path)."
    need = ""
    if claims and "NEEDS YOU" not in reply_text:  # a stall phrase is flagged on the phrase alone
        best, detail = _roadblock_record(transcript_path, reply_text)
        if best is None:
            return None, "house-rules: roadblock check could not tell whether this turn tried enough (%s)." % detail
        if len(best) >= 3 or (best and _ROADBLOCK_REASON_RE.search(reply_text)):
            return _judge_step(payload, transcript_path, reply_text, note)  # lane B: judge only after a claim
        need = (" Only %d failed method(s) named in the reply, in %d class(es); %d more different method(s) "
                "are needed (existence check, disk search, package database, run it, ask the environment, "
                "other tool), all related to the thing claimed, or say why no other method exists."
                % (len(best), len(best), 3 - len(best)))
    elif claims:  # NEEDS YOU: the licence, login, purchase or destructive part is the user's
        claims = []
    if stalls:  # #591: a stall phrase is judged against the session goal, not flagged on the phrase alone
        gblock, gmsg = _goal_check(transcript_path, stalls[0])
        if gblock or not claims:
            return gblock, gmsg or note
    if not claims:
        return None, None
    warn = "house-rules: a roadblock claim (%s) went out unchecked." % claims[0]
    # #588: the retry (stop_hook_active) counts on the check's own counter; never a third block
    try:
        done, write = _block_peek(transcript_path)
        if done >= ROADBLOCK_BLOCKS:
            return None, warn
        write(done + 1)
    except (OSError, ValueError, AttributeError) as exc:
        return None, ("house-rules: roadblock check could not read or write its block count (%s), "
                      "so it did not block." % type(exc).__name__)
    return ("House rules, roadblocks (rules/detail/roadblocks.md): this reply claims a roadblock (%s) but the "
            "record shows no three failed attempts (fails C2/C3).%s Before ending, %s, install what is missing, and try "
            "another route; list every attempt, or end with one of: %s (block %d of %d)"
            % (claims[0], need, _roadblock_advice(claims[0]), _JUDGE_FORMS, done + 1, ROADBLOCK_BLOCKS)), None


register_prompt(_scope_mode_link)
