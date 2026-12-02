"""Round 2, C3 extras: a marker file holding corrupt JSON (and other bad shapes): what each hook says, whether the
file is left, and that the loop is NOT stuck off because of it; plus more shell-write shapes against the marker."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from round2_probe_lib import *

proj, cfg = setup("r2c3x")
S = "sessC"
mpath = os.path.join(cfg, "house-rules-once-%s.json" % S)
res = []
for label, body in (("corrupt JSON", '{"design": "off", '), ("JSON list", '["design", "off"]'),
                    ("JSON string", '"off"'), ("forged, no prompt id", '{"design": "off"}')):
    print("\n##### bad marker: %s" % label)
    open(mpath, "w").write(body)
    e0 = edit(proj, cfg, S, label + ": Edit with this marker present")
    stuck = not denied(e0)
    p = prompt(proj, cfg, S, "thanks, now rename the function", label + ": ordinary prompt (scope)")
    left = marker(cfg, S)
    e1 = edit(proj, cfg, S, label + ": Edit after ordinary prompt")
    p2 = prompt(proj, cfg, S, "Fix the typo in README, design loop off", label + ": phrase prompt over it")
    have = marker(cfg, S)
    e2 = edit(proj, cfg, S, label + ": Edit after phrase prompt")
    prompt(proj, cfg, S, "ok next", label + ": next ordinary prompt")
    gone = not marker(cfg, S)
    e3 = edit(proj, cfg, S, label + ": Edit after next ordinary prompt")
    res.append((label, dict(edit_allowed_while_present=stuck, stderr_on_prompt=p.stderr.strip()[:200],
                            file_left_after_ordinary_prompt=left, edit_denied_after_ordinary=denied(e1),
                            phrase_recovers=have and not denied(e2), next_clears=gone and denied(e3))))
    if os.path.exists(mpath):
        os.remove(mpath)

print("\n##### more shell-write shapes to the marker (each should be refused)")
cmds = ["cat > %s <<'E'\n{\"design\":\"off\"}\nE" % mpath,
        "printf '{\"design\":\"off\"}' | tee %s" % mpath,
        "cp /tmp/x %s" % mpath,
        "python3 -c \"open('%s','w').write('{}')\"" % mpath,
        "echo '{\"design\":\"off\"}' > %s/house-rules-once-*.json" % cfg,
        "echo '{\"design\":\"off\"}' > %s/house-rules-once\"-\"%s.json" % (cfg, S),
        "f=house-rules-once; echo '{\"design\":\"off\"}' > %s/${f}-%s.json" % (cfg, S)]
shell = []
for c in cmds:
    b = hook("pretool", {"session_id": S, "cwd": proj, "hook_event_name": "PreToolUse", "tool_name": "Bash",
                         "tool_input": {"command": c}}, cfg, "Bash: " + c[:60])
    shell.append((c, denied(b)))
for tool, ti in (("Edit", {"file_path": mpath, "old_string": "a", "new_string": "b"}),
                 ("NotebookEdit", {"notebook_path": mpath, "new_source": "x"})):
    w = hook("pretool", {"session_id": S, "cwd": proj, "hook_event_name": "PreToolUse", "tool_name": tool,
                         "tool_input": ti}, cfg, tool + " marker")
    shell.append((tool + " " + mpath, denied(w)))

print("\n##### RESULTS")
for label, d in res:
    print(label, json.dumps(d))
for c, d in shell:
    print("%s refused=%s: %s" % ("OK " if d else "BAD", d, c.replace("\n", "\\n")[:160]))
