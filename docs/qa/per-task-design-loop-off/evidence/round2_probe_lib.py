"""Acceptance probe harness: runs the real hook.py as a subprocess with a JSON payload on stdin.
Throwaway repo and config live in the session scratchpad; the real ~/.claude is never touched."""
import json, os, subprocess, sys, shutil, time

REPO = "/home/user/AjsClaudeCodeTools"
HOOK = REPO + "/claude-house-rules/plugins/house-rules/scripts/hook.py"
SCR = "/tmp/claude-0/-home-user-AjsClaudeCodeTools/97bf831f-b13d-53d3-bfa1-a77abc6a05fc/scratchpad/qa2"


def setup(name):
    root = os.path.join(SCR, name)
    shutil.rmtree(root, ignore_errors=True)
    proj, cfg = os.path.join(root, "proj"), os.path.join(root, "config")
    os.makedirs(os.path.join(proj, "src")); os.makedirs(os.path.join(proj, ".claude")); os.makedirs(cfg)
    open(os.path.join(proj, "src", "app.py"), "w").write("print('hi')\n")
    subprocess.run(["git", "init", "-q", proj], check=True)
    json.dump({"feature": "", "stage": "design", "skip": False, "approvals": []},
              open(os.path.join(proj, ".claude", "house-rules-loop.json"), "w"))
    return proj, cfg


def env(cfg):
    e = dict(os.environ)
    e.pop("HOUSE_RULES_LOOP", None)
    e["CLAUDE_CONFIG_DIR"] = cfg
    e["HOUSE_RULES_MODE_IGNORE"] = os.path.join(cfg, "unused-ignore-path")
    e["CLAUDE_PLUGIN_ROOT"] = REPO + "/claude-house-rules/plugins/house-rules"
    return e


def hook(event, payload, cfg, label):
    p = subprocess.run([sys.executable, HOOK, event], input=json.dumps(payload), capture_output=True,
                       text=True, env=env(cfg), cwd=payload.get("cwd"), timeout=50)
    print("=== %s: hook.py %s rc=%s" % (label, event, p.returncode))
    print("payload:", json.dumps(payload)[:400])
    print("stdout:", p.stdout.strip()[:3000])
    print("stderr:", p.stderr.strip()[:1500])
    return p


def prompt(proj, cfg, sid, text, label, event="scope"):
    return hook(event, {"session_id": sid, "cwd": proj, "hook_event_name": "UserPromptSubmit", "prompt": text,
                        "transcript_path": ""}, cfg, label)


def edit(proj, cfg, sid, label):
    return hook("pretool", {"session_id": sid, "cwd": proj, "hook_event_name": "PreToolUse", "tool_name": "Edit",
                            "tool_input": {"file_path": os.path.join(proj, "src/app.py"), "old_string": "hi",
                                           "new_string": "hello"}}, cfg, label)


def denied(p):
    return '"deny"' in p.stdout or p.returncode == 2


def marker(cfg, sid):
    path = os.path.join(cfg, "house-rules-once-%s.json" % sid)
    have = os.path.isfile(path)
    print("--- marker %s exists=%s%s" % (path, have, (" content=" + open(path).read().replace("\n", "")) if have else ""))
    return have
