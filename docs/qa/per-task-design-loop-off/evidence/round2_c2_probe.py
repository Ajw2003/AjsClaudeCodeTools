"""C2: repo-wide "design loop off" saves .claude/house-rules-mode.json exactly as origin/main's hook does, no marker,
and the earlier repo-wide switch still holds on later prompts. Runs this branch's hook and origin/main's (git archive)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import round2_probe_lib as probe_lib
from round2_probe_lib import *

MAIN_HOOK = ("/tmp/claude-0/-home-user-AjsClaudeCodeTools/97bf831f-b13d-53d3-bfa1-a77abc6a05fc/scratchpad/mainsrc2/"
             "claude-house-rules/plugins/house-rules/scripts/hook.py")
BRANCH_HOOK = probe_lib.HOOK
res = {}
for prompt_text in ("design loop off", "Fix the typo. Design loop off."):
    for name, h in (("branch", BRANCH_HOOK), ("main", MAIN_HOOK)):
        probe_lib.HOOK = h
        tag = "%s-%s" % (name, "only" if prompt_text == "design loop off" else "sentence")
        proj, cfg = setup("c2-" + tag)
        S = "sessR"
        p = prompt(proj, cfg, S, prompt_text, "%s: %r" % (tag, prompt_text))
        mf = os.path.join(proj, ".claude", "house-rules-mode.json")
        content = open(mf).read() if os.path.isfile(mf) else None
        print("--- %s repo mode file %s: %r" % (tag, mf, content))
        m = marker(cfg, S)
        note = [l for l in p.stdout.split("\\n") if "esign loop" in l]
        e1 = denied(edit(proj, cfg, S, tag + " edit same message"))
        prompt(proj, cfg, S, "thanks, now rename the function", tag + " next prompt")
        e2 = denied(edit(proj, cfg, S, tag + " edit after next prompt"))
        res[tag] = dict(mode_file=content, marker=m, edit1_denied=e1, edit2_denied=e2,
                        mode_file_after=open(mf).read() if os.path.isfile(mf) else None)
probe_lib.HOOK = BRANCH_HOOK
print("\n##### RESULTS")
for k, v in res.items():
    print(k, json.dumps(v))
for kind in ("only", "sentence"):
    same = res["branch-" + kind] == res["main-" + kind]
    ok = same and res["branch-" + kind]["mode_file"] and not res["branch-" + kind]["marker"] \
        and not res["branch-" + kind]["edit2_denied"]
    print("%s: %s branch == main, repo file saved, no marker, still off on next prompt" % ("OK " if ok else "BAD", kind))
