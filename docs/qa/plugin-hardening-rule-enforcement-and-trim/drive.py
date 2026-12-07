#!/usr/bin/env python3
"""drive.py - acceptance driver for plugin hardening rule enforcement and trim (#680-#686).

Runs the real hook.py as a subprocess in temp git repos. Prints one CHECK line per claim and RESULT: PASS|FAIL.
Usage: python drive.py [C1 C2 ...]   (no argument = all). Reads this repo only; removes its temp dirs.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PLUGIN = os.path.join(ROOT, "claude-house-rules", "plugins", "house-rules")
HOOK = os.path.join(PLUGIN, "scripts", "hook.py")
BASE = tempfile.mkdtemp(prefix="qa-rule-enf-")
PID = os.getpid()
FAILS = []


def check(ok, what):
    print("CHECK %s: %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


def env(tmp=None, **extra):
    e = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": BASE, "CLAUDE_CONFIG_DIR": os.path.join(BASE, "cfg"),
         "TMPDIR": tmp or BASE, "HOUSE_RULES_ISSUES": "off", "HOUSE_RULES_AUTOSAVE": "off", "HOUSE_RULES_HANDOFF": "off",
         "HOUSE_RULES_WORKTRAIL_DIR": os.path.join(BASE, "wt")}
    e.update(extra)
    return e


def hook(event, payload, cwd=ROOT, **kw):
    p = subprocess.run([sys.executable, HOOK, event], input=json.dumps(payload).encode(), env=env(**kw), cwd=cwd,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=40)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def git(d, *a):
    return subprocess.run(["git", "-c", "user.name=qa", "-c", "user.email=qa@example.invalid", "-C", d] + list(a),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode().strip()


def write(d, rel, text="x\n"):
    p = os.path.join(d, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def repo(branch="main"):
    d = tempfile.mkdtemp(prefix="repo-", dir=BASE)
    git(d, "init", "-q", "-b", branch)
    write(d, "base.py", "base\n")
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "base")
    return d


def decision(out):
    try:
        return json.loads(out)["hookSpecificOutput"].get("permissionDecision")
    except (ValueError, KeyError, TypeError):
        return None


def reason(out):
    try:
        return json.loads(out)["hookSpecificOutput"].get("permissionDecisionReason", "")
    except (ValueError, KeyError, TypeError):
        return ""


def context(out):
    try:
        return json.loads(out)["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError, TypeError):
        return out


def c1_c2():
    d = repo()
    git(d, "switch", "-q", "-c", "AjsAgent/deps")
    write(d, "package.json", '{\n  "dependencies": {\n    "left-pad": "1.0.0"\n  }\n}\n')
    git(d, "add", "package.json")
    git(d, "commit", "-q", "-m", "deps")
    write(d, ".claude/house-rules-loop.json", json.dumps({"feature": "Dep Demo", "stage": "build"}))
    write(d, "docs/qa/dep-demo/ledger.md", "## Choices\n\n| # | Step | Choice made |\n|---|---|---|\n| K1 | 1 | use a thing |\n")

    def commit(msg, sid):
        pl = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": sid, "cwd": d,
              "tool_input": {"command": 'git commit -m "%s"' % msg}}
        return hook("guard", pl, cwd=d)[1]
    write(d, "package.json", '{\n  "dependencies": {\n    "left-pad": "1.1.0"\n  }\n}\n')
    git(d, "add", "package.json")
    bump = commit("chore: bump", "dep-a-%d" % PID)
    write(d, "package.json", '{\n  "dependencies": {\n    "left-pad": "1.1.0",\n    "chalk": "5.0.0"\n  }\n}\n')
    git(d, "add", "package.json")
    first = commit("feat: chalk", "dep-b-%d" % PID)
    again = commit("feat: chalk", "dep-b-%d" % PID)
    print("first: %r\nagain: %r\nbump: %r" % (first[:300], again[:120], bump[:200]))
    check(decision(first) == "deny" and "ledger_note.py decide" in reason(first),
          "C1 first commit adding chalk is refused, naming ledger_note.py decide")
    check(decision(again) != "deny", "C1 the second try of the same commit is allowed")
    check(decision(bump) != "deny", "C2 a version bump of left-pad 1.0.0 -> 1.1.0 is allowed")


def edit(d, reads, sid, **extra):
    tp = os.path.join(d, "t-%s.jsonl" % sid)
    with open(tp, "w", encoding="utf-8") as f:
        for name, inp in reads:
            f.write(json.dumps({"message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}) + "\n")
    pl = {"hook_event_name": "PreToolUse", "tool_name": "Edit", "session_id": sid, "cwd": d,
          "tool_input": {"file_path": os.path.join(d, "b.py")}, "transcript_path": tp}
    pl.update(extra)
    return hook("commitgate", pl, cwd=d, CLAUDE_PROJECT_DIR=d)[1]


def c3():
    d = repo()
    write(d, "docs/1-landing/README.md")
    noread = [("Read", {"file_path": os.path.join(d, "base.py")})]
    s = "c3-%d" % PID
    a, b = edit(d, noread, s), edit(d, noread, s)
    print("first: %r\nsecond: %r" % (a[:200], b[:80]))
    check(decision(a) == "deny" and "docs/1-landing/README.md" in reason(a), "C3 first Edit with no docs Read is refused, naming docs/1-landing/README.md")
    check(b.strip() == "", "C3 the second try goes through")
    c = edit(d, [("Read", {"file_path": os.path.join(d, "docs", "x.md")})], "c3r-%d" % PID)
    check(c.strip() == "", "C3 an Edit after a Read of docs/x.md is allowed")
    n = repo()
    check(edit(n, noread, "c3n-%d" % PID).strip() == "", "C3 a repo with no docs/ is allowed")


def stop_log(lines, reply):
    tmp = tempfile.mkdtemp(prefix="log-", dir=BASE)
    tp = write(tmp, "t.jsonl", "\n".join(json.dumps(x) for x in lines) + "\n")
    pl = {"session_id": "qa", "hook_event_name": "Stop", "stop_hook_active": False, "transcript_path": tp,
          "last_assistant_message": reply}
    hook("handover", pl, tmp=tmp, HOUSE_RULES_LOOP="off")
    p = os.path.join(tmp, "house-rules-hook-log.txt")
    return open(p, encoding="utf-8").read() if os.path.isfile(p) else ""


def c4():
    asst = {"type": "assistant", "message": {"content": [{"type": "text", "text": "ok"}]}}
    note = {"type": "user", "origin": {"kind": "task-notification"}, "message": {"content": "<task-notification>build done</task-notification>"}}
    person = {"type": "user", "origin": {"kind": "human"}, "message": {"content": "please fix the bug"}}
    r = "All good, moving on."
    a, b = stop_log([note, asst], r), stop_log([person, asst], r)
    check("I say what prompted me" in a, "C4 a no-cause reply to a task notification writes a hook-log line")
    check("I say what prompted me" not in b, "C4 the same reply to a person-opened turn writes none")


def c5():
    fire = "Run:\n\n```bash\ngit checkout <branch-name>\n```\n"
    quiet = "Run:\n\n```bash\ncat <<EOF\nuse <thing> here\nEOF\n```\n"
    h = {"type": "user", "origin": {"kind": "human"}, "message": {"content": "go"}}
    a, b = stop_log([h], fire), stop_log([h], quiet)
    check("shell fence holds the placeholder <branch-name>" in a, "C5 a bash fence holding `git checkout <branch-name>` writes a hook-log line naming <branch-name>")
    check("shell fence holds the placeholder" not in b, "C5 a bash fence with heredoc `cat <<EOF` writes none")


def c6():
    d = json.load(open(os.path.join(PLUGIN, "rules", "checks.json"), encoding="utf-8"))
    check(list(d.get("unenforced", {})) == ["Build for a human working alone"],
          "C6 checks.json unenforced lists exactly 'Build for a human working alone'")
    p = subprocess.run([sys.executable, os.path.join(PLUGIN, "scripts", "verify.py"), "--parts", "docs", "--only", "unenforced"],
                       cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=55)
    out = p.stdout.decode("utf-8", "replace")
    print(out[-600:])
    check("RESULT: PASS" in out, "C6 verify.py --parts docs --only unenforced prints RESULT: PASS")


def c7():
    texts = {}
    for ev in ("inject", "showrule", "standards"):
        _, out, _ = hook(ev, {"session_id": "S1", "cwd": ROOT, "hook_event_name": "SessionStart", "source": "startup"})
        texts[ev] = context(out)
        print("SIZE %s: %d" % (ev, len(texts[ev])))
    total = sum(len(t) for t in texts.values())
    print("TOTAL: %d" % total)
    # The inject text carries a machine-profile section that differs per environment, so the size is compared with the
    # pre-trim commit measured in this same run, not with a fixed number (round 1 showed 13,592 does not reproduce here).
    pre_dir = os.path.join(BASE, "pre")
    os.makedirs(pre_dir)
    arc = subprocess.run(["git", "-C", ROOT, "archive", "7708b46e", "claude-house-rules/plugins/house-rules"], stdout=subprocess.PIPE, timeout=30)
    subprocess.run(["tar", "-x", "-C", pre_dir], input=arc.stdout, timeout=30, check=True)
    pre_hook = os.path.join(pre_dir, "claude-house-rules", "plugins", "house-rules", "scripts", "hook.py")
    pre_total = 0
    for ev in ("inject", "showrule", "standards"):
        p = subprocess.run([sys.executable, pre_hook, ev], input=json.dumps({"session_id": "S1", "cwd": ROOT, "hook_event_name": "SessionStart", "source": "startup"}).encode(),
                           env=env(), cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        pre_total += len(context(p.stdout.decode("utf-8", "replace")))
    print("PRE-TRIM TOTAL: %d (commit 7708b46e)" % pre_total)
    check(0 < total and pre_total - total >= 700, "C7 combined additionalContext is %d, at least 700 characters under the pre-trim %d (saved %d)" % (total, pre_total, pre_total - total))
    allt = "\n".join(texts.values())
    for n in ("An install or update counts only once the target changed", "my suggestion marked", "#### The card", "[HARD STOP]"):
        check(n in allt, "C7 injected text contains %r" % n)


STEPS = {"C1": c1_c2, "C2": c1_c2, "C3": c3, "C4": c4, "C5": c5, "C6": c6, "C7": c7}
want = sys.argv[1:] or ["C1", "C3", "C4", "C5", "C6", "C7"]
done = []
try:
    for k in want:
        if STEPS[k] not in done:
            done.append(STEPS[k])
            STEPS[k]()
finally:
    shutil.rmtree(BASE, ignore_errors=True)
print("RESULT: %s" % ("FAIL" if FAILS else "PASS"))
sys.exit(1 if FAILS else 0)
