"""C1 follow-up: Claude Code starts every UserPromptSubmit hook in hooks.json for one prompt (scope,
userpromptaudit, worktreesweep) concurrently. Fire the three at once, 5 rounds, and see if the marker survives."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from round2_probe_lib import *

proj, cfg = setup("c1par")
S = "sessP"
survived = 0
for i in range(5):
    pay = json.dumps({"session_id": S, "cwd": proj, "hook_event_name": "UserPromptSubmit",
                      "prompt": "Fix the typo in README, design loop off", "transcript_path": ""})
    procs = [subprocess.Popen([sys.executable, HOOK, ev], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env=env(cfg), cwd=proj)
             for ev in ("scope", "userpromptaudit", "worktreesweep")]
    for p in procs:
        p.stdin.write(pay); p.stdin.close()
    for p in procs:
        p.wait(timeout=40)
    print("round %d:" % (i + 1), end=" ")
    have = marker(cfg, S)
    e = edit(proj, cfg, S, "round %d edit" % (i + 1))
    print("round %d edit %s" % (i + 1, "DENIED" if denied(e) else "ALLOWED"))
    survived += have
    prompt(proj, cfg, S, "next", "reset")
print("\n##### RESULT: marker survived %d of 5 concurrent fan-outs" % survived)
