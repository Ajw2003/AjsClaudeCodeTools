"""Round 2, C1 in the Plan stage (the other probes use Design): deny -> phrase -> allow -> next prompt -> deny."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from round2_probe_lib import *

proj, cfg = setup("r2plan")
json.dump({"feature": "demo", "stage": "plan", "skip": False, "approvals": []},
          open(os.path.join(proj, ".claude", "house-rules-loop.json"), "w"))
S = "sessPlan"
r = {}
e = edit(proj, cfg, S, "plan: edit before phrase")
r["edit denied, reason names Plan stage"] = denied(e) and "Plan stage" in e.stdout
p = prompt(proj, cfg, S, "design loop off: fix the typo in app.py", "plan: phrase prompt")
r["note says this message only"] = "for this message only" in p.stdout
r["edit allowed"] = not denied(edit(proj, cfg, S, "plan: edit after phrase"))
prompt(proj, cfg, S, "thanks", "plan: next prompt")
r["edit denied again"] = denied(edit(proj, cfg, S, "plan: edit after next prompt"))
print("\n##### RESULTS")
for k, v in r.items():
    print("%s %s" % ("OK " if v else "BAD", k))
