#!/usr/bin/env python3
"""drive.py - acceptance driver for plugin hardening lane C (rule text).

Runs the real hook.py as a subprocess: the three session-start hooks (inject, showrule, standards) and a PreToolUse
Bash call. Prints one CHECK line per claim and RESULT: PASS|FAIL at the end. Reads this repo only.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
HOOK = os.path.join(ROOT, "claude-house-rules", "plugins", "house-rules", "scripts", "hook.py")
BASE = tempfile.mkdtemp(prefix="qa-lane-c-")
ENV = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": BASE, "CLAUDE_CONFIG_DIR": os.path.join(BASE, "cfg"),
       "TMPDIR": BASE, "HOUSE_RULES_ISSUES": "off", "HOUSE_RULES_AUTOSAVE": "off", "HOUSE_RULES_HANDOFF": "off"}
FAILS = []


def check(ok, what):
    print("CHECK %s: %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


def hook(event, payload):
    p = subprocess.run([sys.executable, HOOK, event], input=json.dumps(payload).encode(), env=ENV, cwd=ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    out, err = p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
    print("--- hook %s exit=%d stdout=%d chars stderr=%d chars" % (event, p.returncode, len(out), len(err)))
    return p.returncode, out, err


def context(out):
    try:
        return json.loads(out)["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError, TypeError):
        return out


def c1_c2():
    texts = {}
    for ev in ("inject", "showrule", "standards"):
        _, out, _ = hook(ev, {"session_id": "S1", "cwd": ROOT, "hook_event_name": "SessionStart", "source": "startup"})
        texts[ev] = context(out)
        print("SIZE %s: %d" % (ev, len(texts[ev])))
        check(0 < len(texts[ev]) < 10000, "%s emits %d characters, under 10,000" % (ev, len(texts[ev])))
    print("TOTAL: %d" % sum(len(t) for t in texts.values()))
    allt = "\n".join(texts.values())
    for needle in ("Every wait has a done-test and a deadline", "An install or update counts only once the target changed",
                   "AjsAgent/", "claude/", "ccr-", "agent/", "Rewrite approved: <file>",
                   "unless it is a constant I measured"):
        check(needle in allt, "injected text contains %r" % needle)


def bash(cmd, extra=None):
    ti = {"command": cmd}
    ti.update(extra or {})
    code, out, err = hook("pretool", {"session_id": "S1", "cwd": ROOT, "hook_event_name": "PreToolUse",
                                      "tool_name": "Bash", "tool_input": ti})
    denied = code == 2 or '"deny"' in out
    print("=> %s %s" % (cmd, "REFUSED" if denied else "ALLOWED"))
    return denied


def c3():
    check(bash("while ! test -f /nonexistent; do sleep 5; done") is True, "a foreground sleep-until loop is refused")
    check(bash("echo hi", {"timeout": 61000}) is True, "a foreground tool timeout of 61000 ms is refused")
    check(bash("echo hi", {"timeout": 45000}) is False, "a foreground tool timeout of 45000 ms is allowed")


c1_c2()
c3()
print("RESULT: %s" % ("FAIL" if FAILS else "PASS"))
sys.exit(1 if FAILS else 0)
