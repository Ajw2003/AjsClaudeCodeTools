#!/usr/bin/env python3
"""drive.py C1|C2|C3|C4 - acceptance driver for switch scopes (round 1).

Runs the real hook.py as a subprocess (UserPromptSubmit "scope", PreToolUse "pretool") under throwaway config,
home, repo and worktree folders made with tempfile. Never reads or writes the real ~/.claude or this repo's .claude.
Prints every hook call's exit code, stdout and stderr, one CHECK line per claim, and RESULT: PASS|FAIL at the end.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PLUGIN = os.path.join(ROOT, "claude-house-rules", "plugins", "house-rules")
HOOK = os.path.join(PLUGIN, "scripts", "hook.py")

BASE = tempfile.mkdtemp(prefix="qa-switch-scopes-")
CFG = os.path.join(BASE, "cfg")
HOMED = os.path.join(BASE, "home")
for _d in (CFG, HOMED):
    os.makedirs(_d)
ENV = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": HOMED, "CLAUDE_CONFIG_DIR": CFG, "TMPDIR": BASE,
       "HOUSE_RULES_ISSUES": "off", "HOUSE_RULES_AUTOSAVE": "off", "HOUSE_RULES_HANDOFF": "off",
       "HOUSE_RULES_WORKTRAIL_DIR": os.path.join(BASE, "worktrail"),
       "GIT_AUTHOR_NAME": "qa", "GIT_AUTHOR_EMAIL": "qa@example.invalid",
       "GIT_COMMITTER_NAME": "qa", "GIT_COMMITTER_EMAIL": "qa@example.invalid"}
FAILS = []


def check(ok, what):
    print("CHECK %s: %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)
    return ok


def hook(event, payload):
    p = subprocess.run([sys.executable, HOOK, event], input=json.dumps(payload).encode(), env=ENV,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    out, err = p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
    print("--- hook %s | %s" % (event, json.dumps({k: v for k, v in payload.items() if k != "hook_event_name"})))
    print("exit=%d" % p.returncode)
    print("stdout: %s" % (out.strip() or "(empty)"))
    print("stderr: %s" % (err.strip() or "(empty)"))
    return p.returncode, out, err


def say(prompt, cwd, sid):
    return hook("scope", {"session_id": sid, "cwd": cwd, "hook_event_name": "UserPromptSubmit", "prompt": prompt})


def edit(cwd, sid, path):
    code, out, err = hook("pretool", {"session_id": sid, "cwd": cwd, "hook_event_name": "PreToolUse", "tool_name": "Edit",
                                      "tool_input": {"file_path": path, "old_string": "x", "new_string": "y"}})
    denied = code == 2 or '"deny"' in out
    print("=> Edit %s" % ("REFUSED" if denied else "ALLOWED"))
    return not denied, out + err


def write_tool(cwd, sid, path):
    code, out, err = hook("pretool", {"session_id": sid, "cwd": cwd, "hook_event_name": "PreToolUse", "tool_name": "Write",
                                      "tool_input": {"file_path": path, "content": "{\"design\": \"off\"}"}})
    denied = code == 2 or '"deny"' in out
    print("=> Write %s" % ("REFUSED" if denied else "ALLOWED"))
    return denied, out + err


def git(cwd, *a):
    subprocess.run(["git", "-C", cwd] + list(a), check=True, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def make_repo(name):
    """A git repo on a feature branch whose loop file says stage plan, with src/a.py and sub/b.py committed."""
    r = os.path.join(BASE, name)
    os.makedirs(os.path.join(r, ".claude"))
    os.makedirs(os.path.join(r, "src"))
    os.makedirs(os.path.join(r, "sub"))
    git(r, "init", "-q")
    with open(os.path.join(r, ".claude", "house-rules-loop.json"), "w") as f:
        json.dump({"feature": "demo", "stage": "plan", "skip": False, "approvals": []}, f)
    for p in ("src/a.py", "sub/b.py"):
        with open(os.path.join(r, p), "w") as f:
            f.write("x = 1\n")
    git(r, "add", "-A")
    git(r, "commit", "-qm", "init")
    git(r, "checkout", "-qb", "feature-demo")
    return r


def jread(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f)


def switch_files(*roots):
    """Every switch store under cfg and the given roots, with its content."""
    found = {}
    for pat in [os.path.join(CFG, "house-rules-session-*.json"), os.path.join(CFG, "house-rules-once-*.json"),
                os.path.join(CFG, "house-rules-mode.json")]:
        for p in glob.glob(pat):
            found[p] = jread(p)
    for r in roots:
        for p in glob.glob(os.path.join(r, "**", ".claude", "house-rules-mode*.json"), recursive=True):
            found[p] = jread(p)
    return found


def c1():
    r = make_repo("repo1")
    a = os.path.join(r, "src", "a.py")
    ok, _ = edit(r, "S1", a)
    check(not ok, "before any phrase, the Plan stage refuses a source edit")
    _, out, _ = say("design loop off this session", r, "S1")
    check("for this session" in out, "the standing note says 'for this session'")
    check(jread(os.path.join(CFG, "house-rules-session-S1.json")) == {"design": "off"}, "session file holds design off")
    ok, _ = edit(r, "S1", a)
    check(ok, "same session: the source edit goes through in Plan")
    say("now fix the other bug please", r, "S1")
    ok, _ = edit(r, "S1", a)
    check(ok, "a later prompt and call of the same session still lets it through")
    ok, _ = edit(r, "S2", a)
    check(not ok, "a different session id stays locked")
    _, out, _ = say("design loop on this session", r, "S1")
    ok, _ = edit(r, "S1", a)
    check(not ok, "'design loop on this session' locks it again")


def c2():
    r = make_repo("repo2")
    sub = os.path.join(r, "sub")
    b = os.path.join(sub, "b.py")
    fold = os.path.join(sub, ".claude", "house-rules-mode-folder.json")
    repo_f = os.path.join(r, ".claude", "house-rules-mode.json")
    every = os.path.join(CFG, "house-rules-mode.json")
    sid = "C2"
    before = switch_files(r)
    say("design loop off this folder", sub, sid)
    now = switch_files(r)
    check(now.get(fold) == {"design": "off"} and set(now) - set(before) == {fold},
          "'this folder' writes only <working folder>/.claude/house-rules-mode-folder.json: %s" % sorted(set(now) - set(before)))
    check(edit(sub, sid, b)[0], "folder off: edit allowed from the folder")
    say("design loop on this folder", sub, sid)
    check(jread(fold) == {}, "'design loop on this folder' deleted the key: %s" % jread(fold))
    check(not edit(sub, sid, b)[0], "after folder undo, the loop is back on (edit refused)")
    before = switch_files(r)
    say("design loop off this repo", sub, sid)
    now = switch_files(r)
    changed = sorted(p for p in now if now.get(p) != before.get(p))
    check(changed == [repo_f] and now[repo_f] == {"design": "off"}, "'this repo' from a subfolder writes only the main checkout's repo file: %s" % changed)
    before = now
    say("design loop off everywhere", sub, sid)
    now = switch_files(r)
    changed = sorted(p for p in now if now.get(p) != before.get(p))
    check(changed == [every] and now[every] == {"design": "off"}, "'everywhere' writes only the config folder's file: %s" % changed)
    # undo order: repo then everywhere
    say("design loop on this repo", sub, sid)
    check(jread(repo_f) == {} and jread(every) == {"design": "off"}, "'on this repo' removes only the repo key")
    check(edit(sub, sid, b)[0], "with the repo key gone, everywhere (off) applies: edit allowed")
    say("design loop on everywhere", sub, sid)
    check(jread(every) == {}, "'on everywhere' removes the key")
    check(not edit(sub, sid, b)[0], "nothing saved: loop on, edit refused")
    # narrower wins, two saved with opposite values (files set directly as fixture)
    put(repo_f, {"design": "off"})
    put(fold, {"design": "on"})
    check(not edit(sub, sid, b)[0], "folder on + repo off: the narrower folder wins (edit refused)")
    put(repo_f, {"design": "on"})
    put(fold, {"design": "off"})
    check(edit(sub, sid, b)[0], "folder off + repo on: the narrower folder wins (edit allowed)")
    put(every, {"design": "on"})
    put(repo_f, {"design": "off"})
    put(fold, {})
    check(edit(sub, sid, b)[0], "repo off + everywhere on: the narrower repo wins (edit allowed)")
    say("design loop off this session", sub, "C2s")
    put(repo_f, {"design": "on"})
    check(edit(sub, "C2s", b)[0], "session off + repo on: session wins (edit allowed)")
    check(not edit(sub, "C2other", b)[0], "other session, repo on: edit refused")
    # unattended values via phrases: narrower wins in the saved values
    say("unattended on this repo", sub, sid)
    say("unattended off this folder", sub, sid)
    check(jread(repo_f).get("unattended") == "on" and jread(fold).get("unattended") == "off",
          "unattended saved per scope: repo=%s folder=%s" % (jread(repo_f), jread(fold)))
    for p in (repo_f, fold, every):
        os.remove(p)
    # worktree
    wt = os.path.join(BASE, "wt2")
    git(r, "worktree", "add", "-q", "-b", "wt-branch", wt)
    wsub = os.path.join(wt, "sub")
    before = switch_files(r, wt)
    say("design loop off this folder", wsub, "C2w")
    now = switch_files(r, wt)
    changed = sorted(p for p in now if now.get(p) != before.get(p))
    check(changed == [fold] and now[fold] == {"design": "off"},
          "'this folder' inside a linked worktree writes the main checkout's same folder: %s" % changed)
    check(edit(wsub, "C2w", os.path.join(wsub, "b.py"))[0], "worktree subfolder: edit allowed")
    check(not edit(wt, "C2w", os.path.join(wt, "src", "a.py"))[0], "worktree root (outside that folder): edit still refused")
    say("design loop on this folder", wsub, "C2w")
    check(jread(fold) == {}, "undo from the worktree removed the key in the main checkout's folder file")
    # outside a repo
    plain = os.path.join(BASE, "plain")
    os.makedirs(plain)
    before = switch_files(plain)
    _, out, _ = say("design loop off this repo", plain, "C2p")
    now = switch_files(plain)
    check(now == before and "repo" in out.lower(), "'this repo' outside a repo writes nothing and a note says so")
    _, out, _ = say("design loop off this folder", plain, "C2p")
    check(jread(os.path.join(plain, ".claude", "house-rules-mode-folder.json")) == {"design": "off"},
          "'this folder' works outside a repo")


def c3():
    r = make_repo("repo3")
    a = os.path.join(r, "src", "a.py")
    cases = [("design loop off", "bare off"), ("design loop on", "bare on"),
             ("design loop on this turn", "on this turn"), ("unattended on this turn", "unattended this turn"),
             ("unattended on", "bare unattended"),
             ("Should I say design loop off this session?", "question"), ("> design loop off this session", "quoted line"),
             ("type \"design loop off this session\" to stop it", "inside quote marks"),
             ("<task-notification>design loop off this session</task-notification>", "relayed message"),
             ("don't design loop off this session", "don't"), ("design loop off this session is not what I want", "not"),
             ("never design loop off this session", "never"), ("no design loop off this session", "no")]
    for i, (prompt, why) in enumerate(cases):
        sid = "C3n%d" % i
        before = switch_files(r)
        _, out, _ = say(prompt, r, sid)
        now = switch_files(r)
        check(now == before, "%s: writes nothing (%s)" % (why, sorted(set(now) ^ set(before)) or "no change"))
        check(not edit(r, sid, a)[0], "%s: edit still refused" % why)
        if why in ("bare off", "bare on", "on this turn", "unattended this turn", "bare unattended"):
            check("The phrases are: design loop off this turn|this session|this folder|this repo|everywhere" in out
                  and "unattended on|off this session|folder|repo|everywhere" in out,
                  "%s: the note lists the phrases" % why)
    sid = "C3t"
    say("design loop off this turn\nfix the typo in a.py", r, sid)
    check(edit(r, sid, a)[0], "'design loop off this turn': edit allowed in that turn")
    check(edit(r, sid, a)[0], "a second tool call in the same turn: still allowed")
    say("thanks, now look at the next thing", r, sid)
    check(not edit(r, sid, a)[0], "aj's next real prompt ends it: edit refused")
    _, out, _ = say("pages off this session", r, "C3p")
    check("only the design loop and unattended" in out.lower() or ("design loop" in out and "unattended" in out and "scope" in out.lower()),
          "a scope word after 'pages off' gets the only-design-loop-and-unattended note")
    repo_f = os.path.join(r, ".claude", "house-rules-mode.json")
    _, out, _ = say("house rules off", r, "C3h")
    check((jread(repo_f) or {}).get("house") == "off" and "Design loop OFF" in out,
          "'house rules off' saves its group key in the repo file and the note says the loop is off: %s" % jread(repo_f))
    check(edit(r, "C3h", a)[0] and edit(r, "C3h2", a)[0], "'house rules off': edit allowed repo-wide (any session)")
    say("house rules on", r, "C3h")


def c4():
    r = make_repo("repo4")
    sub = os.path.join(r, "sub")
    d1, out1 = write_tool(r, "C4", os.path.join(CFG, "house-rules-session-C4.json"))
    check(d1 and not os.path.exists(os.path.join(CFG, "house-rules-session-C4.json")), "Write to house-rules-session-<id>.json refused")
    d2, out2 = write_tool(r, "C4", os.path.join(sub, ".claude", "house-rules-mode-folder.json"))
    check(d2, "Write to house-rules-mode-folder.json refused")
    ok, out = edit(r, "C4", os.path.join(r, "src", "a.py"))
    check(not ok and "design loop off this turn" in out, "the edit-lock refusal names 'design loop off this turn'")
    docs = [os.path.join(ROOT, "docs", "4-systems", n) for n in ("speed-switches.md", "design-loop.md", "per-task-design-loop.md")]
    docs.append(os.path.join(PLUGIN, "commands", "mode.md"))
    for p in docs:
        t = open(p, encoding="utf-8").read()
        print("doc %s: 'design loop off this session' x%d, 'house-rules-session-' x%d"
              % (os.path.relpath(p, ROOT), t.count("design loop off this session"), t.count("house-rules-session-")))
        check("design loop off this session" in t and "house-rules-session-" in t, "%s names both" % os.path.relpath(p, ROOT))
    v = json.load(open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json")))["version"]
    print("plugin.json version: %s" % v)
    check(v == "2.96.0", "plugin.json says 2.96.0")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    print("drive.py %s; hook %s; temp base %s" % (which, HOOK, BASE))
    {"C1": c1, "C2": c2, "C3": c3, "C4": c4}[which]()
    print("RESULT: %s%s" % ("FAIL" if FAILS else "PASS", (" (%d failed: %s)" % (len(FAILS), "; ".join(FAILS))) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
