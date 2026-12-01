"""Round 2, C1: the three hooks.json UserPromptSubmit hooks (scope, userpromptaudit, worktreesweep) for the SAME prompt,
(a) in hooks.json order, (b) truly concurrently (Popen all three, then feed stdin), 12 rounds each; after each, PreToolUse
Edit must be ALLOWED; then the NEXT ordinary prompt through all three hooks (same mode) and Edit must be DENIED.
Also (c) the same as (b) but with a previous message's marker already present (a different phrase prompt before it),
the read-then-delete race; (d) the same phrase text repeated as a later message, then a different prompt."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from round2_probe_lib import *

UPS = ("scope", "userpromptaudit", "worktreesweep")
PHRASE = "Fix the typo in README, design loop off"
PHRASE2 = "Rename the helper in app.py, design loop off"


def payload(proj, sid, text):
    return json.dumps({"session_id": sid, "cwd": proj, "hook_event_name": "UserPromptSubmit", "prompt": text,
                       "transcript_path": ""})


def fan(proj, cfg, sid, text, concurrent):
    pay = payload(proj, sid, text)
    outs = []
    if concurrent:
        procs = [subprocess.Popen([sys.executable, HOOK, ev], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, env=env(cfg), cwd=proj) for ev in UPS]
        for p in procs:
            p.stdin.write(pay); p.stdin.close()
        for ev, p in zip(UPS, procs):
            p.wait(timeout=40)
            outs.append((ev, p.returncode, p.stdout.read(), p.stderr.read()))
    else:
        for ev in UPS:
            p = subprocess.run([sys.executable, HOOK, ev], input=pay, capture_output=True, text=True, env=env(cfg),
                               cwd=proj, timeout=40)
            outs.append((ev, p.returncode, p.stdout, p.stderr))
    for ev, rc, out, err in outs:
        print("   %s rc=%s once-note=%s stderr=%r" % (ev, rc, "OFF for this message only" in out, err.strip()[:300]))
    return outs


res = {}
for mode, concurrent in (("ordered", False), ("concurrent", True)):
    proj, cfg = setup("r2fan-" + mode)
    S = "sessF" + mode
    ok_allow = ok_deny = 0
    N = 12
    for i in range(N):
        print("##### %s round %d: phrase prompt through all three hooks" % (mode, i + 1))
        fan(proj, cfg, S, PHRASE, concurrent)
        marker(cfg, S)
        a = not denied(edit(proj, cfg, S, "%s r%d edit after phrase" % (mode, i + 1)))
        print("##### %s round %d: next ordinary prompt through all three hooks" % (mode, i + 1))
        outs = fan(proj, cfg, S, "thanks, now rename the function (round %d)" % (i + 1), concurrent)
        gone = not marker(cfg, S)
        d = denied(edit(proj, cfg, S, "%s r%d edit after next prompt" % (mode, i + 1)))
        noteless = not any("OFF for this message only" in o[2] for o in outs)
        ok_allow += a
        ok_deny += d and gone and noteless
    res["%s: edit allowed after phrase fan-out" % mode] = (ok_allow, N)
    res["%s: marker gone, no OFF note, edit denied after next fan-out" % mode] = (ok_deny, N)

# (c) race: a previous message's marker exists, new phrase prompt fans out concurrently
proj, cfg = setup("r2fan-race")
S = "sessRace"
N = 15
ok = 0
for i in range(N):
    fan(proj, cfg, S, PHRASE if i % 2 == 0 else PHRASE2, True)  # alternate texts so the old marker is another prompt's
    have = marker(cfg, S)
    a = not denied(edit(proj, cfg, S, "race r%d edit" % (i + 1)))
    ok += have and a
res["race: phrase prompt right after a different phrase prompt, marker kept and edit allowed"] = (ok, N)
fan(proj, cfg, S, "ok, stop", True)
res["race: then ordinary prompt clears"] = (int(not marker(cfg, S) and denied(edit(proj, cfg, S, "race final edit"))), 1)

# (d) same phrase text repeated as a later message, then a different prompt
proj, cfg = setup("r2fan-repeat")
S = "sessRep"
fan(proj, cfg, S, PHRASE, True)
m1 = marker(cfg, S)
c1 = open(os.path.join(cfg, "house-rules-once-%s.json" % S)).read() if m1 else ""
e1 = not denied(edit(proj, cfg, S, "repeat: msg1 edit"))
outs = fan(proj, cfg, S, PHRASE, True)  # aj sends the very same text again as a new message
m2 = marker(cfg, S)
note2 = any("OFF for this message only" in o[2] for o in outs)
e2 = not denied(edit(proj, cfg, S, "repeat: msg2 (same text) edit"))
fan(proj, cfg, S, "now something else", True)
m3 = marker(cfg, S)
e3 = denied(edit(proj, cfg, S, "repeat: msg3 (different) edit"))
res["repeat: msg1 marker+allowed"] = (int(m1 and e1), 1)
res["repeat: msg2 same text has its own OFF note, marker, allowed"] = (int(m2 and note2 and e2), 1)
res["repeat: msg3 different text clears, denied"] = (int(not m3 and e3), 1)
print("repeat marker content after msg1:", c1.replace("\n", ""))

print("\n##### RESULTS")
for k, (got, n) in res.items():
    print("%s %d/%d %s" % ("OK " if got == n else "BAD", got, n, k))
