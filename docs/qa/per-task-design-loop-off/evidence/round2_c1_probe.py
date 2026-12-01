"""C1: per-message off through the real hook: deny -> phrase -> allow -> next prompt -> deny; start-of-line form;
and the real UserPromptSubmit fan-out (scope, userpromptaudit, worktreesweep each run hook.py)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from round2_probe_lib import *

proj, cfg = setup("c1")
S = "sessS"
r = {}
r["1 edit no marker denied"] = denied(edit(proj, cfg, S, "edit before any phrase"))
p = prompt(proj, cfg, S, "Fix the typo in README, design loop off", "end-of-line phrase")
r["2 marker written"] = marker(cfg, S)
r["3 note says this message only"] = "for this message only" in p.stdout
r["4 edit allowed"] = not denied(edit(proj, cfg, S, "edit after phrase"))
p = prompt(proj, cfg, S, "thanks, now rename the function", "next ordinary prompt")
r["5 marker cleared"] = not marker(cfg, S)
r["5b clearing prompt sees loop on (no OFF note)"] = "OFF for this message" not in p.stdout
r["6 edit denied again"] = denied(edit(proj, cfg, S, "edit after next prompt"))
p = prompt(proj, cfg, S, "design loop off: fix the typo", "start-of-line phrase")
r["7 start-of-line marker"] = marker(cfg, S)
r["8 start-of-line edit allowed"] = not denied(edit(proj, cfg, S, "edit after start-of-line phrase"))
prompt(proj, cfg, S, "ok next", "clear again")
marker(cfg, S)

print("\n##### Real UserPromptSubmit fan-out: all three hooks.json UserPromptSubmit commands, in file order")
p = prompt(proj, cfg, S, "Fix the typo in README, design loop off", "fan-out: scope", "scope")
marker(cfg, S)
prompt(proj, cfg, S, "Fix the typo in README, design loop off", "fan-out: userpromptaudit", "userpromptaudit")
marker(cfg, S)
prompt(proj, cfg, S, "Fix the typo in README, design loop off", "fan-out: worktreesweep", "worktreesweep")
r["9 marker survives the other UserPromptSubmit hooks"] = marker(cfg, S)
r["10 edit allowed after full fan-out"] = not denied(edit(proj, cfg, S, "edit after full fan-out"))

print("\n##### RESULTS")
for k, v in r.items():
    print("%s: %s" % ("OK " if v else "BAD", k))
