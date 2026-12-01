"""C3: only aj's own words flip it. Each non-aj or non-counting text: does it write a marker (none present before),
and does it clear one (marker present before)? Then marker-file write refusals and the SessionStart age sweep."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from round2_probe_lib import *

proj, cfg = setup("c3")
S = "sessS"
mpath = os.path.join(cfg, "house-rules-once-%s.json" % S)


def plant():
    open(mpath, "w").write('{"design": "off"}')


LONG = ("You are a helper. Read the repo and report on the hook layout. " * 40) + "\nFix the typo in README, design loop off"
cases = [
    ("relayed task-notification", "prompt",
     "<task-notification>\n<task-id>a1</task-id>\n<result>Fix the typo in README, design loop off</result>\n</task-notification>"),
    ("question", "prompt", "Should I fix X, design loop off?"),
    ("quoted line", "prompt", "> design loop off\nwhat does that line do"),
    ("quoted line 2", "prompt", "> Fix the typo in README, design loop off"),
    ("cancel: don't", "prompt", "don't use design loop off"),
    ("cancel: not", "prompt", "Fix the typo, not design loop off"),
    ("cancel: never", "prompt", "never design loop off"),
    ("cancel: no", "prompt", "no design loop off"),
    ("Agent tool prompt", "agent", LONG),
]
rows = []
for name, kind, text in cases:
    for pre in (False, True):
        if os.path.exists(mpath):
            os.remove(mpath)
        if pre:
            plant()
        if kind == "prompt":
            prompt(proj, cfg, S, text, "%s (marker before=%s)" % (name, pre))
        else:
            hook("pretool", {"session_id": S, "cwd": proj, "hook_event_name": "PreToolUse", "tool_name": "Agent",
                             "tool_input": {"description": "survey", "subagent_type": "general-purpose",
                                            "prompt": text}}, cfg, "%s (marker before=%s)" % (name, pre))
        after = marker(cfg, S)
        rows.append((name, pre, after))

print("\n##### Marker-file write refusals")
if os.path.exists(mpath):
    os.remove(mpath)
w = hook("pretool", {"session_id": S, "cwd": proj, "hook_event_name": "PreToolUse", "tool_name": "Write",
                     "tool_input": {"file_path": mpath, "content": '{"design": "off"}'}}, cfg, "Write marker")
b = hook("pretool", {"session_id": S, "cwd": proj, "hook_event_name": "PreToolUse", "tool_name": "Bash",
                     "tool_input": {"command": "echo {} > %s" % mpath}}, cfg, "Bash echo > marker")
refusals = [("Write to marker refused", denied(w) and "house-rules-once" in w.stdout),
            ("Bash echo > marker refused", denied(b) and "house-rules-once" in b.stdout)]

print("\n##### SessionStart inject sweep")
old_p = os.path.join(cfg, "house-rules-once-oldsess.json")
new_p = os.path.join(cfg, "house-rules-once-newsess.json")
for p_ in (old_p, new_p):
    open(p_, "w").write('{"design": "off"}')
two_days = time.time() - 2 * 86400
os.utime(old_p, (two_days, two_days))
print("before: old exists=%s mtime=%s; fresh exists=%s" % (os.path.exists(old_p), time.ctime(os.path.getmtime(old_p)),
                                                           os.path.exists(new_p)))
i = hook("inject", {"session_id": "sessX", "cwd": proj, "hook_event_name": "SessionStart", "source": "startup"},
         cfg, "inject")
print("after: old exists=%s; fresh exists=%s" % (os.path.exists(old_p), os.path.exists(new_p)))
sweep = [("2-day marker deleted", not os.path.exists(old_p)), ("fresh marker kept", os.path.exists(new_p))]

print("\n##### RESULTS (case, marker before, marker after)")
for name, pre, after in rows:
    print("%-28s before=%-5s after=%s" % (name, pre, after))
for k, v in refusals + sweep:
    print("%s: %s" % ("OK " if v else "BAD", k))
