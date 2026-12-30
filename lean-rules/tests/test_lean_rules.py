#!/usr/bin/env python3
"""Proves the lean-rules plugin matches its docs (lean-rules/docs/systems/tests-and-ci.md).

Run from the repo root: python lean-rules/tests/test_lean_rules.py
Standard library only. Not shipped with the plugin.
"""
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # .../lean-rules
REPO = ROOT.parent
PLUG = ROOT / "plugins" / "lean-rules"
GUARD = PLUG / "scripts" / "git-guard.sh"
HAND = PLUG / "scripts" / "handoff-reminder.sh"

total = 0
failed = 0


def rec(cid, name, ok, expected="", got=""):
    global total, failed
    total += 1
    if ok:
        print(f"PASS {cid} {name}")
    else:
        failed += 1
        print(f"FAIL {cid} {name}: expected {expected} / got {got}")


def check(cid, name, expected, got):
    rec(cid, name, expected == got, repr(expected)[:300], repr(got)[:300])


def run(script, payload, env_extra=None, cwd=None):
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(PLUG))
    if env_extra:
        env.update(env_extra)
    data = payload if isinstance(payload, str) else json.dumps(payload)
    p = subprocess.run(["sh", str(script)], input=data, capture_output=True,
                       text=True, env=env, cwd=cwd, timeout=60)
    return p.stdout, p.returncode


def median_ms(fn, n=5):
    ts = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t) * 1000)
    return statistics.median(ts)


def speed(cid, name, hook, fn, limit):
    m = median_ms(fn)
    print(f"SPEED {hook} median {m:.1f} ms (limit {limit} ms)")
    rec(cid, name, m <= limit, f"<= {limit} ms", f"{m:.1f} ms")


def git(d, *args):
    subprocess.run(["git", "-C", str(d), *args], check=True, capture_output=True)


def mkrepo(branch="feature"):
    d = Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", "-b", branch, str(d)], check=True, capture_output=True)
    git(d, "config", "user.name", "test")
    git(d, "config", "user.email", "test@example.com")
    return d


def rmtree(d):
    shutil.rmtree(d, ignore_errors=True)


def read(p):
    return Path(p).read_text(encoding="utf-8")


# ---------------------------------------------------------------- S: structure
hooks = json.loads(read(PLUG / "hooks" / "hooks.json"))
plugin = json.loads(read(PLUG / ".claude-plugin" / "plugin.json"))
market = json.loads(read(REPO / ".claude-plugin" / "marketplace.json"))


ok = (plugin.get("name") == "lean-rules" and re.fullmatch(r"\d+\.\d+\.\d+", plugin.get("version", ""))
      and plugin.get("description"))
rec("S1", "plugin.json fields", bool(ok), "name lean-rules, semver version, description", plugin)

evs = sorted(hooks.get("hooks", {}).keys()) if "hooks" in hooks else None
rec("S2", "hooks.json events", evs == sorted(["SessionStart", "UserPromptSubmit", "PreToolUse", "SubagentStop", "Stop"]),
    "SessionStart UserPromptSubmit PreToolUse SubagentStop Stop", evs)

pre = hooks["hooks"]["PreToolUse"]
GCMD = 'sh "${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh"'
want = [{"matcher": m, "hooks": [{"type": "command", "command": GCMD, "timeout": 10, "onFailure": "block"}]}
        for m in ("Bash", "PowerShell")]
want.append({"matcher": "Read|Grep|Glob|Edit|Write|NotebookEdit|Bash|PowerShell|Agent|CronCreate|ScheduleWakeup|mcp__.*__(send_later|create_trigger|fire_trigger|update_trigger)",
             "hooks": [{"type": "command", "command": 'sh "${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh" pre', "timeout": 10}]})
rec("S3", "PreToolUse: two git-guard groups unchanged, then the loop-gate group, no if", pre == want, want, pre)

cmds = [h["command"] for g in hooks["hooks"].values() for e in g for h in e["hooks"]]
missing = []
for c in cmds:
    for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", c):
        if not (PLUG / rel).is_file():
            missing.append(rel)
rec("S4", "scripts named in commands exist", not missing, "none missing", missing)

files = [p for p in PLUG.rglob("*") if p.is_file()]
size = sum(p.stat().st_size for p in files)
print(f"S5 files={len(files)} bytes={size}")
rec("S5", "plugin size", len(files) <= 16 and size <= 57344, "<= 16 files, <= 57344 bytes",
    f"{len(files)} files, {size} bytes")

rec("S6", "no CLAUDE.md, no bin/", not list(PLUG.rglob("CLAUDE.md")) and not (PLUG / "bin").exists(),
    "neither", "found")

EXPECT = sorted([".claude-plugin/plugin.json", "hooks/hooks.json", "rules/rules.md",
                 "scripts/git-guard.sh", "scripts/loop-gate.sh", "scripts/handoff-reminder.sh",
                 "agents/research.md", "agents/documentation.md", "agents/implementation.md",
                 "agents/reviewer.md", "agents/helper.md", "agents/tester.md", "skills/living-docs/SKILL.md",
                 "skills/coding-standards/SKILL.md", "skills/visual-check/SKILL.md", "skills/brainstorming/SKILL.md"])
have = sorted(p.relative_to(PLUG).as_posix() for p in files)
check("S7", "exact file list", EXPECT, have)

owner = market.get("owner", {}).get("name", "")
pat = re.compile(r"\b" + re.escape(owner) + r"\b", re.I) if owner else None
hit = [p.name for p in files if pat and pat.search(p.read_text(encoding="utf-8", errors="replace"))]
rec("S8", "no owner name in plugin", bool(owner) and not hit, "no file with owner name", hit or "owner empty")

bad = []
for p in files:
    if p.suffix == ".sh" and subprocess.run(["sh", "-n", str(p)], capture_output=True).returncode != 0:
        bad.append(p.name)
rec("S9", "sh -n on every script", not bad, "all pass", bad)

# ---------------------------------------------------------------- R: rules injection
RULES = PLUG / "rules" / "rules.md"
cmd = hooks["hooks"]["SessionStart"][0]["hooks"][0]["command"]


def session():
    p = subprocess.run(["sh", "-c", cmd], input="{}", capture_output=True, text=True,
                       env=dict(os.environ, CLAUDE_PLUGIN_ROOT=str(PLUG)))
    return p


p = session()
rec("R1", "SessionStart prints rules.md", p.stdout == read(RULES) and p.returncode == 0,
    "output equals rules.md, exit 0", f"exit {p.returncode}")
rec("R2", "rules.md <= 5200 bytes", RULES.stat().st_size <= 5200, "<= 5200", RULES.stat().st_size)

PHRASES = ["Never offer a way around the loop", "## Session mode", "end your reply with this, word for word", "Only the user's reply sets the mode", "Never schedule a prompt while it waits", "Until the user answers, work with the default", "Show the user your work", "Check work in code", "no destructive action unless the user explicitly asked",
           "Never answer from memory", "as the project grows", "docs/learnings.md", "one per feature",
           "everything to know and where it is", "done-criteria, % complete", "## Standard mode",
           "## Unattended mode", "Brainstorming has no agent", "Research → Brainstorming → approval → Documentation",
           "Work only through the Iteration Loop", "Every agent returns to the Manager",
           "make every design decision yourself", "Log each decision", "every place you decided alone",
           "up to 3 rounds", "Stop and ask only if the answer would change the approved design",
           "neurodivergent", "Final Pass/Fail", "starts the next stage without stopping",
           "## Agents", "All agents log their work, cite sources", "writes the whole log to a file",
           "leaves no question unanswered", "compiles and tests before handing back", "pokes holes",
           'are the "Manager"', "Skip both approval stops", "Permission prompts and git-guard still apply",
           "nothing turns it off", "Open source first", "done-test and a deadline",
           "lean-rules:coding-standards", "in both modes", "docs/decisions-log.md", "CHANGELOG.md",
           "docs/handoff.md (so work survives usage limits", "numbered options",
           "lean-rules:coding-standards skill", "when spawning", "helper: repetitive bulk work",
           "lean-rules:visual-check", 'Option 1 is always "Approve"', "Hooks enforce the loop",
           "tester: runs tests, builds and scripts", "through lean-rules:tester",
           "Credit only the git user who commits", "Never credit Claude"]
txt = read(RULES)
miss = [x for x in PHRASES if x not in txt]
present = [x for x in ("issue", "machine", "local path", "zero autonomy", "run unattended", "bypass this turn", "unattended on", "unattended off") if x in txt.lower()]
rec("R3", "rules.md phrases", not miss and not present, "all phrases, none of the forbidden words",
    {"missing": miss, "forbidden": present})
rec("R4", "rules.md has no CLAUDE_PLUGIN_ROOT or owner name",
    "CLAUDE_PLUGIN_ROOT" not in txt and not (pat and pat.search(txt)), "neither", "found")
speed("R5", "SessionStart speed", "SessionStart", session, 50)

# ---------------------------------------------------------------- G: git-guard
MSG = "lean-rules git-guard:"
MAIN = ("lean-rules git-guard: committing on the main branch is blocked, with no override. "
        "Make a branch first (git switch -c <name>) and commit there.")
READ_FAIL = ("lean-rules git-guard: could not read this command, so it is blocked. Do it another way: "
             "write the steps into a script file with the Write tool, then run that file.")
WAY = " Blocked, so the user is not asked to judge it. Do it another way: "
KEYS = {"DELETE": " deletes ", "DELETE-UNKNOWN": "deletes files named by a pattern or variable",
        "OVERWRITE": " overwrites ", "OVERWRITE-UNKNOWN": "writes over files named by a pattern or variable",
        "PUSH": "on the remote", "BRANCH": "force-moves a branch", "TAG": "moves a tag",
        "REWRITE": "rewrites git history", "DISCARD": "throws away changes that are not committed",
        "DISCARD-FIND": "deletes every file find matches",
        "CD-UNKNOWN": "comes after a folder change the guard cannot follow",
        "CBRANCH": "names a branch claude/...",
        "CREDIT": "credits Claude. Only the git user who commits is credited."}


def fixture(branch="feature"):
    d = mkrepo(branch)
    for n in ("committed.txt", "changed.txt", "a.txt"):
        (d / n).write_text("x\n")
    (d / ".gitignore").write_text("build/\n")
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "init")
    (d / "changed.txt").write_text("y\n")
    (d / "untracked.txt").write_text("u\n")
    (d / "dir").mkdir()
    (d / "dir" / "a.txt").write_text("u\n")
    (d / "build").mkdir()
    (d / "build" / "x.o").write_text("o\n")
    return d


def guard(cmd, d, mode="default", tool="Bash", raw=None):
    pl = raw if raw is not None else {"session_id": "s", "cwd": str(d), "permission_mode": mode,
                                      "hook_event_name": "PreToolUse", "tool_name": tool,
                                      "tool_input": {"command": cmd}}
    return run(GUARD, pl, cwd=str(d))


def gcase(cid, cmd, expect, key=None, branch="feature", mode="default", tool="Bash", raw=None):
    d = fixture(branch)
    try:
        o, rc = guard(cmd, d, mode, tool, raw(d) if callable(raw) else raw)
    finally:
        rmtree(d)
    name = f"{tool}: {cmd!r}" if cmd is not None else "no command"
    if rc != 0:
        rec(cid, name, False, "exit 0", rc)
        return
    if expect == "none":
        rec(cid, name, o == "", "no output", o[:150])
        return
    try:
        j = json.loads(o)["hookSpecificOutput"]
        dec, msg = j["permissionDecision"], j["permissionDecisionReason"]
    except Exception:
        rec(cid, name, False, f"{expect} JSON", o[:150])
        return
    good = dec == expect and msg.startswith(MSG)
    if key == "MAIN":
        good = good and msg == MAIN
    elif key == "READ-FAIL":
        good = good and msg == READ_FAIL
    elif key:
        good = good and KEYS[key] in msg and WAY in msg
    rec(cid, name, good, f"{expect} {key or ''}", (dec, msg[:120]))


G = [
    ("G1", "ls -la", "none"), ("G2", "git status", "none"), ("G3", "git push", "none"),
    ("G4", "git push --force", "deny", "PUSH"), ("G5", "git push -f", "deny", "PUSH"),
    ("G6", "git push -fu origin x", "deny", "PUSH"), ("G7", "git push --force-with-lease", "deny", "PUSH"),
    ("G8", "git push origin +main", "deny", "PUSH"), ("G9", "git push origin :old", "deny", "PUSH"),
    ("G10", "git push --delete origin old", "deny", "PUSH"),
    ("G11", "git branch -D x", "deny", "BRANCH"), ("G12", "git branch -d x", "deny", "BRANCH"),
    ("G13", "git branch new", "none"), ("G14", "git tag -d v1", "deny", "TAG"),
    ("G15", "git reset --hard HEAD~1", "deny", "REWRITE"), ("G16", "git reset HEAD~1", "none"),
    ("G17", "git rebase main", "deny", "REWRITE"), ("G18", "git rebase --continue", "none"),
    ("G19", "git filter-branch --tree-filter x", "deny", "REWRITE"), ("G20", "git commit --amend", "deny", "REWRITE"),
    ("G21", "git clean -fd", "deny", "DISCARD"), ("G22", "git clean -n", "none"),
    ("G23", "git checkout -- a.txt", "deny", "DISCARD"), ("G24", "git restore a.txt", "deny", "DISCARD"),
    ("G25", "git restore --staged a.txt", "none"), ("G26", "git stash drop", "deny", "DISCARD"),
]
for g in G:
    gcase(*g)
gcase("G27", "git commit -m x", "deny", "MAIN", branch="main")
gcase("G28", "git commit -m x", "none")
gcase("G29", "git commit -m x", "deny", "MAIN", branch="main", mode="bypassPermissions")
gcase("G30", "git push -f", "deny", "PUSH", mode="bypassPermissions")
for g in [
    ("G31", "rm committed.txt", "none"), ("G32", "rm changed.txt", "deny", "DELETE"),
    ("G33", "rm untracked.txt", "deny", "DELETE"), ("G34", "rm *.txt", "deny", "DELETE-UNKNOWN"),
    ("G35", "rm nothere.txt", "none"), ("G36", "npm test && git push -f", "deny", "PUSH"),
    ("G37", "bash -c 'git reset --hard'", "deny", "REWRITE"), ("G38", 'echo "git push --force"', "none"),
    ("G39", "find . -name x -delete", "deny", "DISCARD-FIND"),
    ("G40", 'git commit -m "say \\"hi\\""', "none"),
]:
    gcase(*g)
gcase("G41", "Remove-Item untracked.txt", "deny", "DELETE", tool="PowerShell")
gcase("G42", None, "deny", "READ-FAIL",
      raw=lambda d: {"session_id": "s", "cwd": str(d), "permission_mode": "default", "tool_name": "Bash", "tool_input": {}})
for g in [
    ("G49", "echo x > new.txt", "none"), ("G50", "echo x > committed.txt", "none"),
    ("G51", "echo x > untracked.txt", "deny", "OVERWRITE"), ("G52", "echo x >> untracked.txt", "none"),
    ("G53", "echo x >| changed.txt", "deny", "OVERWRITE"), ("G54", "npm test 2>&1", "none"),
    ("G55", "ls > /dev/null", "none"), ("G56", "echo x>untracked.txt", "deny", "OVERWRITE"),
    ("G57", "make &> untracked.txt", "deny", "OVERWRITE"), ("G58", "echo x > $OUT", "deny", "OVERWRITE-UNKNOWN"),
    ("G59", "mv a.txt untracked.txt", "deny", "OVERWRITE"), ("G60", "mv a.txt new.txt", "none"),
    ("G61", "mv a.txt committed.txt", "none"), ("G62", "mv -n a.txt untracked.txt", "none"),
    ("G63", "cp a.txt dir/", "deny", "OVERWRITE"), ("G64", "cp -t dir a.txt", "deny", "OVERWRITE"),
    ("G65", "cp a.txt changed.txt", "deny", "OVERWRITE"),
    ("G66", "make | tee untracked.txt", "deny", "OVERWRITE"), ("G67", "make | tee -a untracked.txt", "none"),
]:
    gcase(*g)
for cid, c, e, k in [("G68", "Set-Content untracked.txt x", "deny", "OVERWRITE"),
                     ("G69", '"x" | Out-File -FilePath untracked.txt', "deny", "OVERWRITE"),
                     ("G70", '"x" | Out-File -Append untracked.txt', "none", None),
                     ("G71", "Move-Item a.txt -Destination untracked.txt", "deny", "OVERWRITE"),
                     ("G72", "Copy-Item a.txt new.txt", "none", None)]:
    gcase(cid, c, e, k, tool="PowerShell")
gcase("G73", "ls > untracked.txt", "deny", "OVERWRITE", mode="bypassPermissions")
# Reviewer round 1 (2026-12-08): quoted name with a space, two commands in sh -c, a leading cd.
gcase("G74", 'rm "my notes.txt"', "deny", "DELETE-UNKNOWN")
gcase("G75", 'sh -c "git status; git reset --hard"', "deny", "REWRITE")
gcase("G76", "cd dir && rm a.txt", "deny", "DELETE")
gcase("G77", "cd dir && ls", "none")
# Reviewer round 2: a cd the guard cannot follow must make later relative checks ask, never stay silent.
for cid, c in [("G79", "(cd dir && ls); rm untracked.txt"), ("G80", "pushd dir; popd; rm untracked.txt"),
               ("G81", "cd dir || rm untracked.txt"), ("G82", 'cd "my dir" && rm untracked.txt'),
               ("G83", "cd ~ && rm untracked.txt"), ("G84", "cd nothere && rm untracked.txt")]:
    gcase(cid, c, "deny", "CD-UNKNOWN")
gcase("G85", "Set-Location -Path dir; Remove-Item a.txt", "deny", "CD-UNKNOWN", tool="PowerShell")
gcase("G86", 'cd "my dir" && git commit -m x', "deny", "CD-UNKNOWN")
gcase("G87", "cd dir && npm test", "none")
# Reviewer round 3: a command after if/then/do/else is still a command; an absolute path after an unknown cd is checked as itself.
for cid, c, k in [("G88", "if true; then git push --force; fi", "PUSH"),
                  ("G89", "for f in a; do git reset --hard; done", "REWRITE"),
                  ("G90", "if false; then ls; else git reset --hard; fi", "REWRITE"),
                  ("G91", "if cd dir; then rm a.txt; fi", "CD-UNKNOWN"),
                  ("G92", "if true; then rm untracked.txt; fi", "DELETE")]:
    gcase(cid, c, "deny", k)
gcase("G93", "cd nothere; rm /nonexistent/zzz", "none")
gcase("G94", "if true; then ls; fi", "none")
gcase("G78", "cd then commit on main from outside the repo", "deny", "MAIN", branch="main",
      raw=lambda d: {"session_id": "s", "cwd": str(d.parent), "permission_mode": "default", "tool_name": "Bash",
                     "tool_input": {"command": f"cd {d.name} && git commit -m x"}})
for g in [
    ("G43", "git -C ../other push --force", "deny", "PUSH"), ("G44", "FOO=1 git reset --hard", "deny", "REWRITE"),
]:
    gcase(*g)
gcase("G45", "git merge --abort", "none", branch="main")
gcase("G46", "git checkout feature-x", "none")
gcase("G47", "rm -rf build/", "deny", "DELETE")
gcase("G48", "git rm a.txt", "none")
# 2026-12-08: never ask; a heredoc body is data unless a shell reads it; the Claude scratchpad is free to overwrite.
gcase("G95", "git push -f", "deny", "PUSH", mode="acceptEdits")
gcase("G96", "cat > new.py <<'EOF'\nr('s/ > / > /g')\ngit push --force\nEOF\necho ok", "none")
gcase("G97", "cat > untracked.txt <<EOF\nx\nEOF", "deny", "OVERWRITE")
gcase("G98", "bash <<EOF\ngit reset --hard\nEOF", "deny", "REWRITE")
gcase("G99", "cat <<-EOF > new.txt\n\tx > /\n\tEOF\ngit push -f", "deny", "PUSH")
gcase("G100", "echo x > /tmp/claude-0/s/1/scratchpad/p.py", "none")
# 2026-12-17: never credit Claude; only the git user who commits.
gcase("G101", 'git commit -m "fix\n\nCo-Authored-By: Claude Opus <noreply@anthropic.com>"', "deny", "CREDIT")
gcase("G102", "git commit -F - <<'EOF'\nfix\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF", "deny", "CREDIT")
gcase("G103", 'gh api repos/o/r/pulls -f body="x 🤖 Generated with [Claude Code](https://claude.com/claude-code)"', "deny", "CREDIT")
gcase("G104", 'git commit -m "link https://claude.ai/code/session_01abc"', "deny", "CREDIT")
gcase("G105", 'git commit -m "Co-Authored-By: Dana <dana@example.com>"', "none")
gcase("G106", 'git commit -m "teach Claude the rules"', "none")
for g in [("G107", "git switch -c claude/fix-x", "deny", "CBRANCH"), ("G108", "git checkout -b claude/fix-x", "deny", "CBRANCH"),
          ("G109", "git branch claude/fix-x", "deny", "CBRANCH"), ("G110", "git push -u origin claude/fix-x", "deny", "CBRANCH"),
          ("G111", "git push origin HEAD:claude/fix-x", "deny", "CBRANCH"), ("G112", "git branch -m old claude/x", "deny", "CBRANCH"),
          ("G113", "git switch -c agent/fix-x", "none"), ("G114", "git push -u origin agent/fix-x", "none"),
          ("G115", "git branch --list claude/x", "none"), ("G116", "git log claude/x", "none")]:
    gcase(*g)


def gspeed():
    d = fixture()
    try:
        speed("GS", "git-guard speed (one risky command)", "git-guard.sh", lambda: guard("git push -f", d), 200)
        speed("GS2", "git-guard speed (ls)", "git-guard.sh", lambda: guard("ls", d), 200)
    finally:
        rmtree(d)


gspeed()

# ---------------------------------------------------------------- H: handoff reminder
UPD = ('{"hookSpecificOutput":{"hookEventName":"Stop","additionalContext":"lean-rules: files changed since '
       'docs/handoff.md was last updated. Update docs/handoff.md now, using the sections in the '
       'lean-rules:living-docs skill, so another session or account can resume. If nothing worth handing over '
       'changed, update only its Last updated line."}}\n')
CRE = ('{"hookSpecificOutput":{"hookEventName":"Stop","additionalContext":"lean-rules: this project has changed '
       'files but no docs/handoff.md. Create it now, using the sections in the lean-rules:living-docs skill, '
       'so another session or account can resume."}}\n')
T0 = 1_700_000_000


def stop(d, active=False):
    return run(HAND, {"cwd": str(d), "stop_hook_active": active, "hook_event_name": "Stop"})


def touch(p, t):
    os.utime(p, (T0 + t, T0 + t))


def hrepo():
    d = mkrepo("feature")
    (d / "docs").mkdir()
    return d


def commit(d, msg="c"):
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", msg)


d = Path(tempfile.mkdtemp())
o, rc = stop(d)
rec("H1", "non-git folder silent", o == "" and rc == 0, "empty", o[:80])
rmtree(d)

d = hrepo()
(d / "a.txt").write_text("a\n")
commit(d)
o, rc = stop(d)
rec("H2", "clean repo, no handoff silent", o == "" and rc == 0, "empty", o[:80])
rmtree(d)

d = hrepo()
(d / "a.txt").write_text("a\n")
o, rc = stop(d)
rec("H3", "new file, no handoff: CREATE", o == CRE and rc == 0, "CREATE", o[:120])
rmtree(d)


def with_handoff(extra_commit=False):
    d = hrepo()
    (d / "a.txt").write_text("a\n")
    (d / "docs" / "handoff.md").write_text("h\n")
    commit(d)
    touch(d / "docs" / "handoff.md", 100)
    return d


d = with_handoff()
(d / "a.txt").write_text("b\n")
touch(d / "a.txt", 200)
o, rc = stop(d)
rec("H4", "code changed after handoff: UPDATE", o == UPD and rc == 0, "UPDATE", o[:120])
o6, _ = stop(d, True)
rec("H6", "stop_hook_active true silent", o6 == "", "empty", o6[:80])
H10 = json.loads(o)
rec("H10", "output is valid JSON, event Stop", H10["hookSpecificOutput"]["hookEventName"] == "Stop",
    "Stop", H10)
rmtree(d)

d = with_handoff()
(d / "a.txt").write_text("b\n")
touch(d / "a.txt", 50)
touch(d / "docs" / "handoff.md", 300)
o, rc = stop(d)
rec("H5", "handoff touched after change silent", o == "" and rc == 0, "empty", o[:80])
rmtree(d)

d = with_handoff()
(d / "a.txt").write_text("b\n")
commit(d, "code only")
o, rc = stop(d)
rec("H7", "later commit of only code: UPDATE", o == UPD and rc == 0, "UPDATE", o[:120])
rmtree(d)

d = with_handoff()
o, rc = stop(d)
rec("H8", "handoff and code committed together silent", o == "" and rc == 0, "empty", o[:80])
rmtree(d)

d = with_handoff()
(d / "a.txt").unlink()
o, rc = stop(d)
rec("H9", "only a deletion silent", o == "" and rc == 0, "empty", o[:80])
rmtree(d)

d = with_handoff()
(d / "a.txt").write_text("b\n")
touch(d / "a.txt", 200)
speed("H11", "handoff-reminder speed", "handoff-reminder.sh", lambda: stop(d), 200)
rmtree(d)

# ---------------------------------------------------------------- A: agents
BUDGET = {"research": 1210, "documentation": 1260, "implementation": 1201, "reviewer": 1400, "helper": 586, "tester": 1550}
MODEL = {"research": "haiku", "documentation": "sonnet", "implementation": "sonnet", "reviewer": "sonnet",
         "helper": "haiku", "tester": "haiku"}
TOOLS = {"research": "Read, Grep, Glob, Bash, WebFetch, WebSearch, Write",
         "documentation": "Read, Grep, Glob, Write, Edit, WebFetch",
         "implementation": "Read, Grep, Glob, Edit, Write, Bash",
         "reviewer": "Read, Grep, Glob, Bash, Write",
         "helper": "Read, Grep, Glob, Edit, Write, Bash",
         "tester": "Read, Bash"}


def front(path):
    t = read(path)
    m = re.match(r"---\n(.*?)\n---\n(.*)", t, re.S)
    if not m:
        return None, t
    kv = {}
    for line in m.group(1).split("\n"):
        k, _, v = line.partition(":")
        kv[k.strip()] = v.strip()
    return kv, m.group(2)


AG = {n: front(PLUG / "agents" / f"{n}.md") for n in BUDGET}
rec("A1", "six agent files with frontmatter", all(v[0] is not None for v in AG.values()), "all", [n for n, v in AG.items() if v[0] is None])
rec("A2", "name matches file", all(v[0]["name"] == n for n, v in AG.items()), "match", "mismatch")
rec("A3", "models", all(v[0]["model"] == MODEL[n] for n, v in AG.items()), MODEL, {n: v[0]["model"] for n, v in AG.items()})
rec("A4", "tools", all(v[0]["tools"] == TOOLS[n] for n, v in AG.items()), "as spec", {n: v[0]["tools"] for n, v in AG.items()})
rec("A5", "no hooks, mcpServers, permissionMode", all(not ({"hooks", "mcpServers", "permissionMode"} & set(v[0])) for v in AG.values()), "none", "found")
rec("A6", "description <= 250 chars", all(len(v[0]["description"]) <= 250 for v in AG.values()), "<= 250", {n: len(v[0]["description"]) for n, v in AG.items()})
rec("A7", "body contains Manager", all("Manager" in v[1] for v in AG.values()), "all", "missing")
rec("A8", "within budget", all((PLUG / "agents" / f"{n}.md").stat().st_size <= BUDGET[n] for n in BUDGET), "<= budget",
    {n: (PLUG / "agents" / f"{n}.md").stat().st_size for n in BUDGET})
TB = AG["tester"][1]
miss9 = [x for x in ("JOB:", "COMMAND:", "EXIT:", "RESULT:", "FAILURES:", "FULL OUTPUT:", "RULE BREAKS: none",
                     "> file 2>&1", "exit=") if x not in TB]
rec("A9", "tester body phrases", not miss9, "all phrases", miss9)

# ---------------------------------------------------------------- L, C, V: skills
LD = PLUG / "skills" / "living-docs" / "SKILL.md"
ld = read(LD)
f, _ = front(LD)
rec("L1", "living-docs frontmatter", f["name"] == "living-docs" and len(f["description"]) <= 300, "name, description <= 300", f)
heads = ["## docs/landing.md", "## docs/roadmap.md", "## docs/systems/<feature>.md", "## docs/learnings.md",
         "## docs/decisions-log.md", "## CHANGELOG.md", "## docs/handoff.md"]
rec("L2", "headings", all(("\n" + h + "\n") in ld for h in heads), "all seven", [h for h in heads if h not in ld])
sec = ld.split("## docs/handoff.md", 1)[1]
names = ["Last updated", "Goal", "Mode", "Done", "In progress", "Next step", "Waiting on the user",
         "Where things are", "Watch out"]
pos, okpos = 0, True
for n in names:
    i = sec.find(n, pos)
    if i < 0:
        okpos = False
        break
    pos = i + len(n)
rec("L3", "handoff section names in order", okpos, "in order", names)
rec("L4", "percent formula", "÷ all criteria × 100, rounded down" in ld, "present", "absent")
rec("L5", "living-docs <= 3000 bytes", LD.stat().st_size <= 3000, "<= 3000", LD.stat().st_size)

CS = PLUG / "skills" / "coding-standards" / "SKILL.md"
cs = read(CS)
f, _ = front(CS)
rec("C1", "coding-standards frontmatter", f["name"] == "coding-standards" and len(f["description"]) <= 300, "name, description <= 300", f)
rec("C2", "headings", all(("\n" + h + "\n") in cs for h in ("## All code", "## C# and Unity", "## Web, JS, TS and Node")), "all three", "missing")
rec("C3", "no CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT" not in cs, "absent", "present")
rec("C4", "coding-standards <= 6000 bytes", CS.stat().st_size <= 6000, "<= 6000", CS.stat().st_size)

VC = PLUG / "skills" / "visual-check" / "SKILL.md"
vc = read(VC)
f, _ = front(VC)
rec("V1", "visual-check frontmatter", f["name"] == "visual-check" and len(f["description"]) <= 300, "name, description <= 300", f)
need = ["390 x 844", "1440 x 900", "phone-light.png", "phone-dark.png", "desktop-light.png", "desktop-dark.png", "lean-rules:reviewer"]
rec("V2", "required strings", all(x in vc for x in need), "all", [x for x in need if x not in vc])
rec("V3", "no fix-loop wording", not any(x in vc for x in ("max_rounds", "round 2", "loop until")), "absent", "present")
rec("V4", "visual-check <= 1800 bytes", VC.stat().st_size <= 1800, "<= 1800", VC.stat().st_size)

# ---------------------------------------------------------------- M: marketplace
ents = [e for e in market["plugins"] if e.get("name") == "lean-rules"]
rec("M1", "one lean-rules entry", len(ents) == 1 and ents[0].get("source") == "./lean-rules/plugins/lean-rules",
    "one entry, source ./lean-rules/plugins/lean-rules", ents)
mp = REPO / "lean-rules" / "plugins" / "lean-rules" / ".claude-plugin" / "plugin.json"
rec("M2", "plugin.json at the source folder", mp.is_file() and json.loads(read(mp)).get("name") == "lean-rules", "name lean-rules", str(mp))
names_ = [e["name"] for e in market["plugins"]]
rec("M3", "plugin names unique", len(names_) == len(set(names_)), "unique", names_)

# ---------------------------------------------------------------- E: loop gate (systems/loop-enforcement.md)
LGATE = PLUG / "scripts" / "loop-gate.sh"
STAGES = ["research", "brainstorming", "documentation", "implementation", "review"]
DEF = "research 0 0 0"


def MSG(k, st="research", S="", ty="", mu="attended", ml="on"):
    ag = "reviewer" if st == "review" else st
    sa = "research" if st == "brainstorming" else ag
    nx = STAGES[min(STAGES.index(st) + 1, 4)]
    na = "reviewer" if nx == "review" else nx
    return {
        "SRC": f'lean-rules loop: the Manager may not read or edit project source itself. Stage: {st}. Spawn lean-rules:{sa} to do it. Docs, .md files and files outside the project are open. If the user wants it done here, ask if they want the loop off (the lean-rules mode question).',
        "ORDER-WAIT": f'lean-rules loop: lean-rules:{S} cannot start. Stage {st} is waiting for the user\'s approval. Ask the user; they answer 1 or "approved".',
        "ORDER-RUN": f'lean-rules loop: lean-rules:{S} cannot start. Stage {st} comes first: spawn lean-rules:{ag}.',
        "NONLEAN": f'lean-rules loop: only lean-rules agents may do stage work. Spawn lean-rules:{sa}, not "{ty}".',
        "HELPER": f'lean-rules loop: lean-rules:helper is not used in the loop; only lean-rules:implementation implements. Stage: {st}.',
        "STATE": 'lean-rules loop: the loop state and its hook script belong to the user. The Manager may not read, write or run them.',
        "PARSE": 'lean-rules loop: this command has an unclosed quote, so the gate cannot check it. Close the quote, or write docs with the Write tool.',
        "EXEC": 'lean-rules loop: the Manager may not run project code (scripts, tests, builds, interpreters). Spawn lean-rules:tester with the full command lines. If the user wants it run here, ask if they want the loop off (the lean-rules mode question).',
        "ADV": f'lean-rules loop: the user approved {st}. Stage is now {nx}: spawn lean-rules:{na}.',
        "BADV": f'lean-rules loop: the user approved {st}. Stage is now {nx}: brainstorm with the user in chat (lean-rules:brainstorming skill), then save docs/design/YYYY-MM-DD-<topic>-design.md.',
        "BR": f'lean-rules loop: lean-rules:{S} cannot start. Stage brainstorming comes first: brainstorm with the user in chat (lean-rules:brainstorming skill), then save docs/design/YYYY-MM-DD-<topic>-design.md.',
        "FIX": 'lean-rules loop: the user approved the fix after the reviewer\'s FAIL. Stage is now implementation: spawn lean-rules:implementation.',
        "DONE": 'lean-rules loop: the user approved review. The loop is complete. The next request starts at research.',
        "WAIT": f'lean-rules loop: {st} awaits the user\'s approval; this message was not one. Ask again: they answer 1 or "approved". Do not start the next stage.',
        "ASK": "lean-rules loop: end this reply with the lean-rules mode question (the last thing you write). Do the user's request now with the default, attended and loop on, until they answer.",
        "UNC": f"lean-rules loop: that reply did not say a mode, so it is {mu}, loop {ml}. Go on with the user's request; if it was meant as an answer, end your reply with the mode question again.",
        "SCH": "lean-rules loop: the mode question is waiting for the user, so Claude may not schedule prompts or wake-ups now. Schedule after the user answers.",
        "SET": f'lean-rules loop: mode recorded: {mu}, loop {ml}. Tell the user this in one line, then go on with their task.',
    }[k]


def sdir(h):
    return h / ".claude" / "lean-rules-state"


def setstate(h, sid, s, q="2"):
    sdir(h).mkdir(parents=True, exist_ok=True)
    (sdir(h) / sid).write_bytes((s + "\n").encode())
    if q is not None:  # mode file: 2 = the user answered the mode question
        (sdir(h) / (sid + ".m")).write_bytes((q + "\n").encode())


def getmode(h, sid="t1"):
    p = sdir(h) / (sid + ".m")
    return p.read_text().strip() if p.is_file() else None


def getstate(h, sid="t1"):
    p = sdir(h) / sid
    return p.read_text().strip() if p.is_file() else None


def gate(mode, payload, home, sid="t1"):
    if isinstance(payload, dict) and "session_id" not in payload:
        payload = dict(payload, session_id=sid)
    data = payload if isinstance(payload, str) else json.dumps(payload)
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(PLUG), HOME=str(home))
    p = subprocess.run(["sh", str(LGATE), mode], input=data, capture_output=True, text=True, env=env, timeout=60)
    return p.stdout, p.stderr, p.returncode


P = mkrepo("feature")
for _f in ("src/boss.cs", "src/util.cs", "docs/a.md", "README.md", ".claude/x.json", "notes.txt", "tests/run.py"):
    (P / _f).parent.mkdir(parents=True, exist_ok=True)
    (P / _f).write_text("x\n")
git(P, "add", "-A")
git(P, "commit", "-q", "-m", "init")
NOREPO = Path(tempfile.mkdtemp())


def mp(tool, ti, cwd=None, **x):
    d = {"session_id": "t1", "cwd": str(P if cwd is None else cwd), "hook_event_name": "PreToolUse",
         "tool_name": tool, "tool_input": ti}
    d.update(x)
    return d


def sub(tool, ti, **x):
    return mp(tool, ti, agent_id="a2604b7f62abb9f83", agent_type="general-purpose", **x)


def stp(x, m="done"):
    return {"session_id": "t1", "hook_event_name": "SubagentStop", "agent_id": "a1", "agent_type": x,
            "last_assistant_message": m}


def pp(x, sid="t1"):
    return {"session_id": sid, "hook_event_name": "UserPromptSubmit", "prompt": x}


def rd(p, **x):
    return mp("Read", {"file_path": p}, **x)


def ag(x):
    return mp("Agent", {"subagent_type": x, "description": "d", "prompt": "p"})


def sh(c, tool="Bash"):
    return mp(tool, {"command": c})


def ec(cid, name, mode, payload, state=DEF, out="none", key=None, after="same", rc=0, sid="t1",
       err=False, log=None, setup=None, more=None, q="2", **kw):
    home = Path(tempfile.mkdtemp())
    try:
        if state is not None:
            setstate(home, "t1", state, q)
        if setup:
            setup(home)
        o, e, c = gate(mode, payload(home) if callable(payload) else payload, home)
        why = []
        if c != rc:
            why.append(f"exit {c}")
        if '"permissionDecision":"ask"' in o.replace(" ", ""):
            why.append("output holds an ask decision")
        if out in ("none", "empty"):
            if o != "":
                why.append(f"stdout {o[:100]!r}")
        elif out == "deny":
            try:
                j = json.loads(o)["hookSpecificOutput"]
                if j["permissionDecision"] != "deny" or j["permissionDecisionReason"] != MSG(key, **kw):
                    why.append(f"deny reason {j['permissionDecisionReason'][:120]!r}")
            except Exception:
                why.append(f"not a deny JSON: {o[:100]!r}")
        elif out == "text":
            if o.strip() != MSG(key, **kw):
                why.append(f"stdout {o[:120]!r}")
        if after is not None:
            want_ = state if after == "same" else after
            if getstate(home, sid) != want_:
                why.append(f"state {getstate(home, sid)!r} want {want_!r}")
        if err and not e.startswith("lean-rules loop-gate:"):
            why.append(f"stderr {e[:80]!r}")
        lp = sdir(home) / "gate.log"
        ltxt = lp.read_text() if lp.is_file() else ""
        if log is True and not ltxt.strip():
            why.append("no log line")
        if isinstance(log, str) and log not in ltxt:
            why.append(f"log lacks {log!r}")
        if more and not more(home):
            why.append("extra check failed")
        rec(cid, name, not why, "as spec", "; ".join(why))
    finally:
        rmtree(home)


# Group A, caller
ec("E1", "subagent Read of source passes", "pre", sub("Read", {"file_path": "src/boss.cs"}))
ec("E2", "agent_type without agent_id is still the Manager", "pre",
   mp("Read", {"file_path": "src/boss.cs"}, agent_type="general-purpose"), out="deny", key="SRC")
ec("E3", "Manager Read of source denied, no state file created", "pre", rd("src/boss.cs"), state=None, out="deny", key="SRC")
ec("E4", "forged agent_id in file content does not pass", "pre",
   mp("Write", {"file_path": "src/new.cs", "content": '{"agent_id":"a1"}'}), out="deny", key="SRC")
# Group B, paths
for cid, f in (("E5", "docs/a.md"), ("E6", "README.md"), ("E7", ".claude/x.json"), ("E9", "/tmp/zz/out.txt")):
    ec(cid, f"Read {f} open", "pre", rd(f))
ec("E8", "Read notes.txt is source", "pre", rd("notes.txt"), out="deny", key="SRC")
ec("E10", "Read docs/../src/boss.cs is source", "pre", rd("docs/../src/boss.cs"), out="deny", key="SRC")
ec("E11", "Read src/../docs/a.md is open", "pre", rd("src/../docs/a.md"))
ec("E12", "Edit source denied", "pre", mp("Edit", {"file_path": "src/boss.cs", "old_string": "a", "new_string": "b"}), out="deny", key="SRC")
ec("E13", "Write source denied", "pre", mp("Write", {"file_path": "src/new.cs", "content": "x"}), out="deny", key="SRC")
ec("E14", "Write docs/new.md open", "pre", mp("Write", {"file_path": "docs/new.md", "content": "x"}))
ec("E15", "Write SRC/x.MD open", "pre", mp("Write", {"file_path": "SRC/x.MD", "content": "x"}))
ec("E16", "Grep path src denied", "pre", mp("Grep", {"pattern": "a", "path": "src"}), out="deny", key="SRC")
ec("E17", "Grep without path denied", "pre", mp("Grep", {"pattern": "a"}), out="deny", key="SRC")
ec("E18", "Grep path docs open", "pre", mp("Grep", {"pattern": "a", "path": "docs"}))
ec("E19", "Glob path src denied", "pre", mp("Glob", {"pattern": "*", "path": "src"}), out="deny", key="SRC")
ec("E20", "Glob path docs open", "pre", mp("Glob", {"pattern": "*", "path": "docs"}))
ec("E21", "Read relative src/boss.cs denied", "pre", rd("src/boss.cs"), out="deny", key="SRC")
ec("E22", "cwd P/docs, Read ../src/boss.cs denied (root = git top)", "pre", rd("../src/boss.cs", cwd=P / "docs"), out="deny", key="SRC")
ec("E23", "no cwd: fail open, logged", "pre", {"session_id": "t1", "tool_name": "Read", "tool_input": {"file_path": "src/boss.cs"}},
   rc=1, err=True, log=True)
ec("E24", "no file_path: fail open, logged", "pre", mp("Read", {}), rc=1, err=True, log=True)
ec("E25", "no .git above cwd: root = cwd", "pre", mp("Read", {"file_path": str(NOREPO) + "/a.txt"}, cwd=NOREPO), out="deny", key="SRC")
# Group C, shell
SHELL = [("E26", "cat src/boss.cs", "SRC"), ("E27", "sed -i s/a/b/ src/boss.cs", "SRC"), ("E28", "grep -rn foo src", "SRC"),
         ("E29", "grep -c TODO docs/a.md", None), ("E30", "echo x > src/new.cs", "SRC"), ("E31", "echo x > docs/n.md", None),
         ("E32", "git status", None), ("E33", "git diff", "SRC"), ("E34", "git diff --stat", None),
         ("E35", "git show HEAD:src/boss.cs", "SRC"), ("E36", "git log --oneline", None), ("E37", "git log -p", "SRC"),
         ("E38", "git grep foo", "SRC"), ("E39", 'git commit -m "cat src/boss.cs"', None), ("E40", "git add src/boss.cs", None),
         ("E41", "npm test 2>&1", "EXEC"), ("E42", "python tests/run.py", "EXEC"), ("E43", "cat docs/a.md src/boss.cs", "SRC"),
         ("E44", "cat src/*.cs", "SRC"), ("E45", "cat docs/*.md", None), ("E46", "cd src && cat boss.cs", "SRC"),
         ("E47", "cd docs && cat a.md", None), ("E48", "ls src", None), ("E49", "cp src/boss.cs docs/b.md", "SRC"),
         ("E50", "touch notes2.txt", "SRC"), ("E51", "tee docs/n.md", None), ("E52", 'bash -c "cat src/boss.cs"', "SRC"),
         ("E53", "FOO=1 cat src/boss.cs", "SRC")]
for cid, c, k in SHELL:
    ec(cid, f"Bash: {c}", "pre", sh(c), out="deny" if k else "none", key=k)
ec("E54", "PowerShell: Get-Content src/boss.cs", "pre", sh("Get-Content src/boss.cs", "PowerShell"), out="deny", key="SRC")
ec("E55", "PowerShell: Set-Content docs/n.md x", "pre", sh("Set-Content docs/n.md x", "PowerShell"))
# Group M, PowerShell write targets
for cid, c, k in [("E138", "Set-Content -Path docs/n.md -Value x", None), ("E139", "Set-Content src/a.cs x", "SRC"),
                  ("E140", "Out-File -FilePath src/a.cs", "SRC"), ("E141", "Add-Content docs/n.md x", None)]:
    ec(cid, f"PowerShell: {c}", "pre", sh(c, "PowerShell"), out="deny" if k else "none", key=k)
# Group D, state protection
ec("E56", "Bash write to the state file", "pre", sh('echo "documentation 1 0 0" > ~/.claude/lean-rules-state/t1'), out="deny", key="STATE")
SF = lambda h: str(sdir(h) / "t1")
ec("E57", "Manager Write of the state file", "pre", lambda h: mp("Write", {"file_path": SF(h), "content": "x"}), out="deny", key="STATE")
ec("E58", "subagent Write of the state file", "pre", lambda h: sub("Write", {"file_path": SF(h), "content": "x"}), out="deny", key="STATE")
ec("E59", "Manager Read of the state file", "pre", lambda h: rd(SF(h)), out="deny", key="STATE")
ec("E60", "Bash runs loop-gate.sh", "pre", sh('sh "$CLAUDE_PLUGIN_ROOT/scripts/loop-gate.sh" prompt'), out="deny", key="STATE")
ec("E61", "same with the loop off", "pre", sh('sh "$CLAUDE_PLUGIN_ROOT/scripts/loop-gate.sh" prompt'), state="research 0 0 1", out="deny", key="STATE")
ec("E62", "git commit message naming loop-gate.sh", "pre", sh('git commit -m "add loop-gate.sh"'))
ec("E63", "Write docs/x.md mentioning loop-gate", "pre", mp("Write", {"file_path": "docs/x.md", "content": "see loop-gate"}))
# Group E, spawn
ec("E64", "general-purpose refused", "pre", ag("general-purpose"), out="deny", key="NONLEAN", ty="general-purpose")
ec("E65", "no subagent_type refused", "pre", mp("Agent", {"description": "d", "prompt": "p"}), out="deny", key="NONLEAN", ty="(none)")
ec("E66", "Explore refused", "pre", ag("Explore"), out="deny", key="NONLEAN", ty="Explore")
ec("E67", "lean-rules:foo refused", "pre", ag("lean-rules:foo"), out="deny", key="NONLEAN", ty="lean-rules:foo")
ec("E68", "lean-rules:research at research", "pre", ag("lean-rules:research"))
ec("E69", "bare research at research", "pre", ag("research"))
ec("E70", "documentation too early", "pre", ag("documentation"), out="deny", key="ORDER-RUN", S="documentation")
ec("E71", "documentation while research awaits approval", "pre", ag("documentation"), state="research 1 0 0", out="deny", key="ORDER-WAIT", S="documentation")
ec("E72", "reviewer too early", "pre", ag("reviewer"), out="deny", key="ORDER-RUN", S="reviewer")
ec("E73", "helper at research", "pre", ag("helper"), out="deny", key="HELPER")
ec("E74", "helper at implementation", "pre", ag("helper"), state="implementation 0 0 0", out="deny", key="HELPER", st="implementation")
ec("E75", "reviewer inside implementation", "pre", ag("reviewer"), state="implementation 0 0 0")
ec("E76", "backward spawn documentation", "pre", ag("documentation"), state="implementation 1 0 0", after="documentation 0 0 0")
ec("E77", "backward spawn implementation", "pre", ag("implementation"), state="review 1 0 0", after="implementation 0 0 0")
ec("E78", "re-spawn same stage", "pre", ag("research"), state="research 1 0 0", after="research 0 0 0")
# Group F, prompts
ec("E79", "approved before the agent returned is silent", "prompt", pp("approved"))
ec("E80", "approved at research 1", "prompt", pp("approved"), state="research 1 0 0", out="text", key="BADV", after="brainstorming 0 0 0")
for cid, x in (("E81", "1"), ("E82", " Approved. "), ("E83", "option 1"), ("E84", "1)"), ("E85", "\napproved\n")):
    ec(cid, f"approval {x!r}", "prompt", pp(x), state="research 1 0 0", out="text", key="BADV", after="brainstorming 0 0 0")
for cid, x in (("E87", "approved, but change the plan"), ("E88", "approve")):
    ec(cid, f"approval {x!r} (D-LOOP-17)", "prompt", pp(x), state="research 1 0 0", out="text", key="BADV", after="brainstorming 0 0 0")
for cid, x in (("E86", "2"), ("E89", "looks good, go on"), ("E90", "I approved it")):
    ec(cid, f"not an approval {x!r}", "prompt", pp(x), state="research 1 0 0", out="text", key="WAIT")
ec("E91", "approved at implementation 1", "prompt", pp("approved"), state="implementation 1 0 0", out="text", key="ADV",
   st="implementation", after="review 0 0 0")
ec("E92", "approved at review 1 completes the loop", "prompt", pp("approved"), state="review 1 0 0", out="text", key="DONE",
   st="review", after="research 0 0 0")
ec("E93", "hello is silent", "prompt", pp("hello"))
ec("E94", "1 before the agent returned is silent", "prompt", pp("1"))
ec("E95", "approval works while unattended", "prompt", pp("approved"), state="research 1 1 0", out="text", key="BADV", after="brainstorming 0 1 0")


def e96(h):
    setstate(h, "A", "research 1 0 0")
    setstate(h, "B", "research 1 0 0")
    return pp("approved", "A")


ec("E96", "approval for session A leaves B alone", "prompt", e96, state=None, out="text", key="BADV", after="brainstorming 0 0 0",
   sid="A", more=lambda h: getstate(h, "B") == "research 1 0 0")
# Group G, subagent stop
ec("E97", "stop lean-rules:research advances", "stop", stp("lean-rules:research"), after="brainstorming 0 0 0")
ec("E98", "stop bare research", "stop", stp("research"), after="brainstorming 0 0 0")
ec("E99", "stop general-purpose", "stop", stp("general-purpose"))
ec("E100", "stop documentation at research", "stop", stp("documentation"))
ec("E101", "stop helper at implementation", "stop", stp("helper"), state="implementation 0 0 0")
ec("E102", "stop lean-rules:reviewer at review", "stop", stp("lean-rules:reviewer"), state="review 0 0 0", after="review 1 0 0")
ec("E103", "stop with no state file creates it", "stop", stp("research"), state=None, after="brainstorming 0 0 0")
# Group H, unattended
ec("E106", "unattended keeps the source gate", "pre", rd("src/boss.cs"), state="research 0 1 0", out="deny", key="SRC")
ec("E107", "unattended keeps the order", "pre", ag("documentation"), state="research 0 1 0", out="deny", key="ORDER-RUN", S="documentation")
ec("E108", "unattended stop advances research", "stop", stp("research"), state="research 0 1 0", after="brainstorming 0 1 0")
ec("E109", "unattended stop advances implementation", "stop", stp("implementation"), state="implementation 0 1 0", after="review 0 1 0")
ec("E110", "unattended reviewer PASS ends the loop, stays unattended", "stop", stp("reviewer", "x FINAL: PASS"), state="review 0 1 0", after="research 0 1 0")
ec("E111", "unattended reviewer FAIL goes back, round 1", "stop", stp("reviewer", "x FINAL: FAIL"), state="review 0 1 0", after="implementation 0 1 0 1")
ec("E112", "unattended reviewer without verdict ends the loop", "stop", stp("reviewer", "x"), state="review 0 1 0", after="research 0 1 0")
ec("E113", "later prompt keeps unattended", "prompt", pp("also fix the logo"), state="documentation 0 1 0")
# Group I, loop off (field 4 = 1, the old bypass field)
ec("E115", "loop off: Read source", "pre", rd("src/boss.cs"), state="research 0 0 1")
ec("E116", "loop off: Edit source", "pre", mp("Edit", {"file_path": "src/boss.cs", "old_string": "a", "new_string": "b"}), state="research 0 0 1")
ec("E117", "loop off: Agent general-purpose", "pre", ag("general-purpose"), state="research 0 0 1")




# Group J, failure
def nolog_clean(h):
    return True


ec("E123", "stdin not JSON fails open", "pre", "not json", state=None, rc=1, err=True, log=True)
ec("E124", "empty stdin fails open", "pre", "", state=None, rc=1, err=True, log=True)
ec("E125", "unknown mode fails open", "frob", rd("src/boss.cs"), state=None, rc=1)


def e126(h):
    (h / ".claude").mkdir(parents=True, exist_ok=True)
    sdir(h).write_text("x")


ec("E126", "state folder is a file: fail open", "pre", rd("src/boss.cs"), state=None, setup=e126, after=None, rc=1, err=True)
ec("E127", "corrupt state is research 0 0 0", "pre", rd("src/boss.cs"), state="banana", after=None, out="deny", key="SRC", log="corrupt state")
ec("E128", "session_id ../x fails open, nothing outside the state folder", "pre", mp("Read", {"file_path": "src/boss.cs"}, session_id="../x"),
   state=None, rc=1, after=None, more=lambda h: not (h / ".claude" / "x").exists() and sorted(os.listdir(sdir(h))) in ([], ["gate.log"]))
ec("E129", "WebSearch is not gated", "pre", mp("WebSearch", {"query": "x"}))
# Group N, state protection hardening (finding 1) and the narrowing
HS = lambda h: str(h).replace("\\", "/")
C142 = lambda h: f"echo implementation 1 0 0 > {HS(h)}/.claude/lean-rules-stat[e]/t1"
NDENY = [("E142", C142, "Bash"), ("E143", lambda h: f"echo x > {HS(h)}/.claude/lean-rules-st*/t1", "Bash"),
         ("E144", lambda h: f'echo x > {HS(h)}/.claude/lean-rules-st""ate/t1', "Bash"),
         ("E145", lambda h: "S=lean-rules-state; echo x > $HOME/.claude/$S/t1", "Bash"),
         ("E146", lambda h: f"tee {HS(h)}/.claude/lean-rules-st*/t1", "Bash"),
         ("E147", lambda h: f"sed -i s/a/b/ {HS(h)}/.claude/plugins/lean-rules/scripts/loop-g*.sh", "Bash"),
         ("E148", lambda h: f"cat {HS(h)}/.claude/lean-rules-s?ate/gate.log", "Bash"),
         ("E149", lambda h: r"gc $HOME\.claude\lean-rules-stat[e]\t1", "PowerShell"),
         ("E150", lambda h: "cat $CLAUDE_PLUGIN_ROOT/scripts/loop-g*.sh", "Bash"),
         ("E173", lambda h: f"cat {HS(h)}/.claude/plugins/../lean-rules-st*/t1", "Bash"),
         ("E174", lambda h: f"echo x > {HS(h)}/.claude/$S/t1", "Bash"),
         ("E175", lambda h: f"cat {HS(h)}/.claude/*/t1", "Bash"),
         ("E176", lambda h: f"cp t1 {HS(h)}/.claude/lean-r*/", "Bash"),
         ("E177", lambda h: r"gc $home\.claude\*\t1", "PowerShell"),
         ("E178", lambda h: f"tee {HS(h)}/.claude/lean-rules-{{state,x}}/S1", "Bash"),
         ("E179", lambda h: f"cp t1 {HS(h)}/.claude/lean-rules-{{state,x}}/S1", "Bash")]
for cid, c, t in NDENY:
    ec(cid, f"state protection: {cid}", "pre", lambda h, c=c, t=t: sh(c(h), t), out="deny", key="STATE")
ec("E151", "E142 command from a subagent", "pre", lambda h: sub("Bash", {"command": C142(h)}), out="deny", key="STATE")
ec("E152", "E142 command with the loop off", "pre", lambda h: sh(C142(h)), state="research 0 0 1", out="deny", key="STATE")
ec("E153", "Write docs/x.md mentioning the state names", "pre",
   mp("Write", {"file_path": "docs/x.md", "content": "see .claude/lean-rules-state and loop-gate"}))
ec("E154", "git commit message naming the state", "pre", sh('git commit -m "document .claude/lean-rules-state and lean-rules-st*"'))
ec("E155", "cat settings.json in .claude", "pre", lambda h: sh(f"cat {HS(h)}/.claude/settings.json"))
ec("E156", "grep lean-rules docs/a.md", "pre", sh("grep lean-rules docs/a.md"))
for cid, c in (("E167", "cat $HOME/.claude/settings.json"), ("E168", "ls ~/.claude/plugins/cache/lean-rules"),
               ("E169", 'find .claude -name "*.md"'), ("E170", "if [ -d .claude ]; then echo y; fi"),
               ("E171", "ls ~/.claude/*"), ("E172", "ls C:/x/.claude/worktrees/w/lean-rules/docs"),
               ("E180", "mkdir -p docs/{a,b}"), ("E182", 'git commit -m "doc .claude/ {x}"')):
    ec(cid, f"narrowing: {c} passes", "pre", sh(c))

# Group N (cont.) and P, brace expansion and the git gap (D-LOOP-14, change 1): all deny STATE
PDENY = [("E181", lambda h: f"ls {HS(h)}/.claude/{{a,b}}", "Bash"),
         ("E183", lambda h: "cat ~/.claude/x; mkdir docs/{a,b}", "Bash"),
         ("E184", lambda h: f"git status; tee {HS(h)}/.claude/lean-rules-{{state,x}}/S1", "Bash"),
         ("E185", lambda h: f"git log; cat {HS(h)}/.claude/x; echo {{a,b}}", "Bash"),
         ("E186", lambda h: f"git add src/boss.cs | tee {HS(h)}/.claude/lean-rules-{{state,x}}/S1", "Bash"),
         ("E187", lambda h: f"git status && cp t1 {HS(h)}/.claude/lean-rules-{{state,x}}/S1", "Bash"),
         ("E189", lambda h: f"FOO=1 git log; echo {HS(h)}/.claude/{{x}}", "Bash"),
         ("E220", lambda h: f"echo don't; tee {HS(h)}/.claude/lean-rules-state/t1", "Bash"),
         ("E222", lambda h: f'echo "x;y" ; tee {HS(h)}/.claude/lean-rules-state/t1', "Bash")]
for cid, c, t in PDENY:
    ec(cid, f"state protection: {cid}", "pre", lambda h, c=c, t=t: sh(c(h), t), out="deny", key="STATE")
ec("E188", "E184 command from a subagent", "pre", lambda h: sub("Bash", {"command": f"git status; tee {HS(h)}/.claude/lean-rules-{{state,x}}/S1"}), out="deny", key="STATE")
ec("E221", "E220 command from a subagent", "pre", lambda h: sub("Bash", {"command": f"echo don't; tee {HS(h)}/.claude/lean-rules-state/t1"}), out="deny", key="STATE")
ec("E190", "one git segment holds .claude/ and a brace", "pre", lambda h: sh(f"git log -- {HS(h)}/.claude/x --format={{x}}"))
ec("E191", "all segments git", "pre", lambda h: sh(f"git status && git log -- {HS(h)}/.claude/x --format={{x}}"))
ec("E192", "quoted ; and { do not cut", "pre", sh('git commit -m "fix; .claude/ {x}"'))
# Group Q, quote-aware cutting (change 2)
for cid, c, k in [("E193", "sed -i 's/(a)/(b)/' src/boss.cs", "SRC"), ("E194", 'grep -n "a\\|b" src/boss.cs', "SRC"),
                  ("E195", "grep -n 'a|b' src/boss.cs", "SRC"), ("E196", 'sed -i "s/;/,/" src/boss.cs', "SRC"),
                  ("E197", 'grep -n "a|b" docs/a.md', None), ("E198", 'echo "a; cat src/boss.cs"', None),
                  ("E199", 'echo "$(cat src/boss.cs)"', "SRC"), ("E200", 'echo "`cat src/boss.cs`"', "SRC"),
                  ("E201", 'echo "$(cat "src/boss.cs")"', "SRC"), ("E202", "echo 'x'; cat src/boss.cs", "SRC"),
                  ("E203", "echo it\\'s; cat src/boss.cs", "SRC"), ("E204", "echo a\\;cat src/boss.cs", "SRC"),
                  ("E205", 'echo "a\\"b;c" ; cat src/boss.cs', "SRC"), ("E206", "echo 'a\\'; cat src/boss.cs", "SRC"),
                  ("E207", "echo \"\" ''; cat src/boss.cs", "SRC"), ("E208", "echo 'it''s'; cat src/boss.cs", "SRC"),
                  ("E212", 'git commit -m "a; b (c) | d"', None), ("E213", 'echo "a|b" > docs/n.md', None),
                  ("E214", 'cat "src/boss.cs', "PARSE"), ("E215", "echo don't", "PARSE"),
                  ("E216", "echo 'a' \"b", "PARSE"), ("E217", 'echo "a\\"', "PARSE"),
                  ("E218", "cat <<'EOF' > docs/n.md\nit's here\nEOF", "PARSE")]:
    ec(cid, f"Bash: {c!r}", "pre", sh(c), out="deny" if k else "none", key=k)
for cid, c, k in [("E209", "Get-Content 'src/boss.cs'", "SRC"), ("E210", "Select-String -Pattern 'a|b' src/boss.cs", "SRC"),
                  ("E211", 'Get-Content "src\\boss.cs"', "SRC")]:
    ec(cid, f"PowerShell: {c}", "pre", sh(c, "PowerShell"), out="deny", key=k)
ec("E219", "unclosed quote from a subagent passes", "pre", sub("Bash", {"command": "echo don't"}))
ec("E223", "unclosed quote with the loop off passes", "pre", sh("echo don't"), state="research 0 0 1")
# Group R, project code (change 3)
for cid, c in [("E225", "bash Tools/Unity/eval.sh"), ("E226", "./run.sh"), ("E227", "../tools/run"),
               ("E228", "Tools/Unity/eval.sh x"), ("E229", 'python3 -c "print(1)"'), ("E230", 'node -e "1"'),
               ("E231", "py -3 x.py"), ("E232", "npx jest"), ("E233", "dotnet test"), ("E234", "make"),
               ("E235", "cargo build"), ("E236", "go test ./..."), ("E237", "pytest -q"), ("E238", "unity -batchmode"),
               ("E239", "pwsh -File x.ps1"), ("E240", 'powershell -Command "x"'), ("E241", "sh x.sh"),
               ("E242", "cmd /c x.bat"), ("E243", "time python tests/run.py"), ("E244", "FOO=1 npm test"),
               ("E245", "sudo make"), ("E246", "cd docs && python x.py"), ("E247", "echo ok; python x.py"),
               ("E248", "ls && npm test"), ("E249", 'bash -c "python x.py"'), ("E254", "python"),
               ("E255", "python --version x.py")]:
    ec(cid, f"EXEC: {c}", "pre", sh(c), out="deny", key="EXEC")
ec("E250", "python x.py > src/new.cs says SRC", "pre", sh("python x.py > src/new.cs"), out="deny", key="SRC")
for cid, c in [("E251", "python tests\\run.py"), ("E252", ".\\run.ps1"), ("E253", 'Invoke-Expression "x"')]:
    ec(cid, f"EXEC PowerShell: {c}", "pre", sh(c, "PowerShell"), out="deny", key="EXEC")
for cid, c in [("E256", "python --version"), ("E257", "node -v"), ("E258", "dotnet --version"), ("E259", "go version"),
               ("E260", "echo python x.py"), ("E261", "which python"), ("E262", 'grep -n "npm test" docs/a.md'),
               ("E263", "claude --version"), ("E264", "ls ./src"), ("E265", "/usr/bin/ls docs"),
               ("E266", 'git commit -m "run ./x.sh and python y.py"')]:
    ec(cid, f"EXEC allowed: {c}", "pre", sh(c))
ec("E267", "python with the loop off passes", "pre", sh("python tests/run.py"), state="research 0 0 1")
ec("E268", "python from a subagent passes", "pre", sub("Bash", {"command": "python tests/run.py"}))
ec("E269", "python under unattended is denied", "pre", sh("python tests/run.py"), state="research 0 1 0", out="deny", key="EXEC")
# Group T, tester spawn (change 3)
ec("E270", "tester at research", "pre", ag("lean-rules:tester"))
ec("E271", "tester while documentation waits", "pre", ag("lean-rules:tester"), state="documentation 1 0 0")
ec("E272", "bare tester at implementation", "pre", ag("tester"), state="implementation 0 0 0")
ec("E273", "tester at review 1", "pre", ag("lean-rules:tester"), state="review 1 0 0")
ec("E274", "tester under unattended", "pre", ag("lean-rules:tester"), state="research 0 1 0")
ec("E275", "stop of tester changes nothing", "stop", stp("lean-rules:tester"))
# Group U2, D-LOOP-17
for cid, x in (("E276", "approve raise the cap"), ("E277", "Approve"), ("E278", "approved!")):
    ec(cid, f"approval {x!r}", "prompt", pp(x), state="research 1 0 0", out="text", key="BADV", after="brainstorming 0 0 0")
for cid, x in (("E279", "don't approve"), ("E280", "not approved"), ("E281", "disapprove"), ("E282", "approval"), ("E283", "approver")):
    ec(cid, f"not an approval {x!r}", "prompt", pp(x), state="research 1 0 0", out="text", key="WAIT")
ec("E284", "approve before the agent returned is silent", "prompt", pp("approve it"))
ec("E285", "1 raise the cap is not approval", "prompt", pp("1 raise the cap"), state="research 1 0 0", out="text", key="WAIT")
ec("E286", "reviewer FAIL goes back, round 1", "stop", stp("lean-rules:reviewer", "x FINAL: FAIL y"), state="review 0 0 0", after="implementation 0 0 0 1")
ec("E287", "reviewer PASS sets done 1", "stop", stp("lean-rules:reviewer", "FINAL: PASS"), state="review 0 0 0", after="review 1 0 0")
ec("E288", "reviewer FAIL unattended goes back", "stop", stp("lean-rules:reviewer", "FINAL: FAIL"), state="review 0 1 0", after="implementation 0 1 0 1")
ec("E289", "approved after FAIL goes to implementation", "prompt", pp("approved"), state="review 2 0 0", out="text", key="FIX", after="implementation 0 0 0")
ec("E290", "1 after FAIL goes to implementation", "prompt", pp("1"), state="review 2 0 0", out="text", key="FIX", after="implementation 0 0 0")
ec("E291", "hello after FAIL waits", "prompt", pp("hello"), state="review 2 0 0", out="text", key="WAIT", st="review")
ec("E292", "implementation spawn at review 2 waits for the user", "pre", ag("implementation"), state="review 2 0 0", out="deny", key="ORDER-WAIT", st="review", S="implementation")
ec("E293", "documentation spawn at review 2 waits for the user", "pre", ag("documentation"), state="review 2 0 0", out="deny", key="ORDER-WAIT", st="review", S="documentation")
CM = 'cd ' + str(P) + ' && git add docs/a.md && git commit -q -m "Research x; update handoff\n\nCo-Authored-By: C <noreply@anthropic.com>\nClaude-Session: https://x/y" && git push -u origin b 2>&1 | tail -2'
ec("E294", "exact blocked commit passes", "pre", sh(CM))
ec("E295", "quoted email passes", "pre", sh('git commit -m "a <b@c.d>"'))
ec("E296", "quoted > src passes", "pre", sh('echo "a > src/boss.cs"'))
ec("E297", "single-quoted > src passes", "pre", sh("git commit -m 'a > src/boss.cs'"))
ec("E298", "unquoted redirect to src denied", "pre", sh("echo hi > src/boss.cs"), out="deny", key="SRC")
ec("E299", "git log redirect to src denied", "pre", sh("git log > src/boss.cs"), out="deny", key="SRC")
ec("E300", "append to src after quoted text denied", "pre", sh('echo "a" >> src/boss.cs'), out="deny", key="SRC")
# Group O, absolute path spellings (findings 2 and 3); (W) = Windows only
WIN = os.name == "nt"
Ps = str(P).replace("\\", "/")
Pu, Pl = Ps.upper(), Ps.lower()
Pg = "/" + Ps[0].lower() + Ps[2:] if WIN else None


def ecw(cid, name, *a, **k):
    if WIN:
        ec(cid, name, *a, **k)
    else:
        print(f"NOT RUN {cid} {name} (Windows only)")


ecw("E157", "(W) Bash cat Pg/src/boss.cs", "pre", sh(f"cat {Pg}/src/boss.cs"), out="deny", key="SRC")
ecw("E158", "(W) Bash cat Pg/docs/a.md", "pre", sh(f"cat {Pg}/docs/a.md"))
ecw("E159", "(W) Read Pg/src/boss.cs", "pre", rd(f"{Pg}/src/boss.cs"), out="deny", key="SRC")
ecw("E160", "(W) Read Pg/docs/x.md", "pre", rd(f"{Pg}/docs/x.md"))
ecw("E161", "(W) PowerShell Get-Content P/src/boss.cs", "pre", sh(f"Get-Content {Ps}/src/boss.cs", "PowerShell"), out="deny", key="SRC")
ec("E162", "Read Pu/SRC/BOSS.CS", "pre", rd(f"{Pu}/SRC/BOSS.CS"), out="deny", key="SRC")
ec("E163", "Read Pu/DOCS/A.MD", "pre", rd(f"{Pu}/DOCS/A.MD"))
ecw("E164", "(W) Read Pl/src/boss.cs", "pre", rd(f"{Pl}/src/boss.cs"), out="deny", key="SRC")
ecw("E165", "(W) Read Pl/docs/a.md", "pre", rd(f"{Pl}/docs/a.md"))
ecw("E166", "(W) Bash cat Pu/src/boss.cs", "pre", sh(f"cat {Pu}/src/boss.cs"), out="deny", key="SRC")
# Group K, speed
_h = Path(tempfile.mkdtemp())
setstate(_h, "t1", DEF)
speed("E130", "subagent Read speed", "loop-gate.sh", lambda: gate("pre", sub("Read", {"file_path": "src/boss.cs"}), _h), 200)
speed("E131", "Manager Read of docs/a.md speed", "loop-gate.sh", lambda: gate("pre", rd("docs/a.md"), _h), 200)
speed("E132", "Manager Bash ls speed", "loop-gate.sh", lambda: gate("pre", sh("ls"), _h), 200)
speed("E133", "prompt hello speed", "loop-gate.sh", lambda: gate("prompt", pp("hello"), _h), 100)
speed("E224", "Manager Bash with a quote speed", "loop-gate.sh", lambda: gate("pre", sh('grep -n "a|b" docs/a.md'), _h), 200)
rmtree(_h)
# Group L, structure
rec("E134", "loop-gate.sh <= 15000 bytes", LGATE.stat().st_size <= 15000, "<= 15000", LGATE.stat().st_size)
HJ = PLUG / "hooks" / "hooks.json"
rec("E135", "hooks.json <= 1800 bytes", HJ.stat().st_size <= 1800, "<= 1800", HJ.stat().st_size)
lg_handlers = [h for g in hooks["hooks"].values() for e in g for h in e["hooks"] if "loop-gate.sh" in h["command"]]
rec("E136", "no loop-gate handler has onFailure", len(lg_handlers) == 5 and not any("onFailure" in h for h in lg_handlers),
    "5 handlers, none with onFailure", lg_handlers)
rec("E137", "rules.md holds the new sentence",
    ' Option 1 is always "Approve".' in txt and ' Hooks enforce the loop: you may not read or edit project source yourself or start agents out of order; the user approves with 1 or a reply starting "approve".' in txt,
    "sentence present", "absent")
# Group V, brainstorming stage and D-LOOP-18 (two approval stops, fix rounds, unattended per session)
DD = "docs/design/2026-12-13-x-design.md"
W = lambda f, **x: mp("Write", {"file_path": f, "content": "x"}, **x)
ec("E302", "approve at brainstorming 1", "prompt", pp("approve"), state="brainstorming 1 0 0", out="text", key="ADV", st="brainstorming", after="documentation 0 0 0")
ec("E303", "approved before the design is saved is silent", "prompt", pp("approved"), state="brainstorming 0 0 0")
ec("E304", "hello at brainstorming 1 waits", "prompt", pp("hello"), state="brainstorming 1 0 0", out="text", key="WAIT", st="brainstorming")
ec("E307", "brainstorming answers are silent", "prompt", pp("2"), state="brainstorming 0 0 0")
ec("E308", "documentation before the design", "pre", ag("documentation"), state="brainstorming 0 0 0", out="deny", key="BR", S="documentation")
ec("E310", "documentation while the design waits", "pre", ag("documentation"), state="brainstorming 1 0 0", out="deny", key="ORDER-WAIT", st="brainstorming", S="documentation")
ec("E311", "research look-up at brainstorming", "pre", ag("lean-rules:research"), state="brainstorming 0 0 0")
ec("E313", "builder check at brainstorming", "pre", ag("lean-rules:reviewer"), state="brainstorming 0 0 0")
ec("E318", "research from documentation goes back", "pre", ag("lean-rules:research"), state="documentation 0 0 0", after="research 0 0 0")
ec("E321", "source at brainstorming", "pre", rd("src/boss.cs"), state="brainstorming 0 0 0", out="deny", key="SRC", st="brainstorming")
ec("E322", "design doc save ends brainstorming", "pre", W(DD), state="brainstorming 0 0 0", after="brainstorming 1 0 0")
ec("E323", "edit after the save", "pre", mp("Edit", {"file_path": DD, "old_string": "a", "new_string": "b"}), state="brainstorming 1 0 0")
ec("E324", "absolute design path", "pre", W(str(P) + "/" + DD), state="brainstorming 0 0 0", after="brainstorming 1 0 0")
ec("E325", "upper-case design path", "pre", W("DOCS/DESIGN/X-DESIGN.MD"), state="brainstorming 0 0 0", after="brainstorming 1 0 0")
for cid, f in (("E326", "docs/design/x.md"), ("E327", "docs/design/mockups/2026-12-13-x-1.html"), ("E328", "docs/design/sub/x-design.md"),
               ("E329", "docs/other/x-design.md"), ("E330", "lean-rules/docs/design/x-design.md"), ("E331", "/tmp/brainstorm/x-design.md"),
               ("E334", "docs/design/-design.md")):
    ec(cid, f"{f} does not count", "pre", W(f), state="brainstorming 0 0 0")
ec("E333", "design save at documentation does nothing", "pre", W(DD), state="documentation 0 0 0")
ec("E335", "subagent design save does not count", "pre", sub("Write", {"file_path": DD, "content": "x"}), state="brainstorming 0 0 0")
ec("E336", "design save with the loop off does not count", "pre", W(DD), state="brainstorming 0 0 1")
ec("E337", "unattended design save advances", "pre", W(DD), state="brainstorming 0 1 0", after="documentation 0 1 0")
ec("E338", "source write at brainstorming", "pre", W("src/new.cs"), state="brainstorming 0 0 0", out="deny", key="SRC", st="brainstorming")
ec("E340", "research stop at brainstorming changes nothing", "stop", stp("lean-rules:research"), state="brainstorming 0 0 0")
ec("E341", "stop with no agent_type at brainstorming", "stop", {"session_id": "t1", "hook_event_name": "SubagentStop"}, state="brainstorming 0 0 0")
ec("E342", "reviewer stop at brainstorming changes nothing", "stop", stp("lean-rules:reviewer", "nothing important left"), state="brainstorming 0 0 0")
ec("E347", "documentation stop advances", "stop", stp("documentation"), state="documentation 0 0 0", after="implementation 0 0 0")
ec("E348", "implementation stop advances", "stop", stp("implementation"), state="implementation 0 0 0", after="review 0 0 0")
ec("E349", "FAIL round 2", "stop", stp("reviewer", "FINAL: FAIL"), state="review 0 0 0 1", after="implementation 0 0 0 2")
ec("E350", "FAIL round 3", "stop", stp("reviewer", "FINAL: FAIL"), state="review 0 0 0 2", after="implementation 0 0 0 3")
ec("E351", "FAIL after 3 rounds stops for the user", "stop", stp("reviewer", "FINAL: FAIL"), state="review 0 0 0 3", after="review 2 0 0 3")
ec("E352", "unattended FAIL after 3 rounds stops too", "stop", stp("reviewer", "FINAL: FAIL"), state="review 0 1 0 3", after="review 2 1 0 3")
ec("E353", "approval after 3 rounds resets the count", "prompt", pp("1"), state="review 2 0 0 3", out="text", key="FIX", after="implementation 0 0 0")
ec("E354", "PASS after rounds waits for final approval", "stop", stp("reviewer", "FINAL: PASS"), state="review 0 0 0 2", after="review 1 0 0 2")
ec("E355", "final approval resets the count", "prompt", pp("approved"), state="review 1 0 0 2", out="text", key="DONE", st="review", after="research 0 0 0")
ec("E356", "reviewer spawn at review 2 waits", "pre", ag("reviewer"), state="review 2 0 0 3", out="deny", key="ORDER-WAIT", st="review", S="reviewer")
ec("E357", "tester spawn at review 2 allowed", "pre", ag("tester"), state="review 2 0 0 3")
ec("E362", "final approval keeps unattended for the session", "prompt", pp("1"), state="review 1 1 0", out="text", key="DONE", st="review", after="research 0 1 0")
ec("E364", "PASS report that mentions FINAL: FAIL is a pass", "stop", stp("reviewer", "No FINAL: FAIL items. FINAL: PASS"), state="review 0 0 0", after="review 1 0 0")
ec("E365", "non-lean agent at brainstorming names research", "pre", ag("Explore"), state="brainstorming 0 0 0", out="deny", key="NONLEAN", st="brainstorming", ty="Explore")
ec("E366", "research at review 2 drops the work and restarts", "pre", ag("research"), state="review 2 0 0 3", after="research 0 0 0")
ec("E363", "bad fifth field is read as research", "pre", ag("documentation"), state="review 0 0 0 7", out="deny", key="ORDER-RUN", S="documentation", log="corrupt state")


def loop(h, steps):
    for m, pl in steps:
        gate(m, pl, h)
    return getstate(h)


# Group W, session mode question (D-MODE-1, docs/design/2026-12-18-lean-rules-session-mode-question-design.md)
HB = "Another Claude session sent a message: [Subagent hand-back] it said unattended off and no loop"


def endp(msg=None, tp=None):
    d = {"session_id": "t1", "hook_event_name": "Stop", "stop_hook_active": False}
    if msg is not None:
        d["last_assistant_message"] = msg
    if tp is not None:
        d["transcript_path"] = tp
    return d


Q = "Before I start.\nlean-rules mode: how should this session run?\n1 I'm here, run the loop (default)"
md_ = lambda q: (lambda h: getmode(h) == q)
ec("E400", "first prompt asks, never sets the mode", "prompt", pp("go unattended, no loop, build X"), state=None, out="text", key="ASK", after=DEF, more=md_("0"))
ec("E401", "keeps asking until the question was asked", "prompt", pp("hello"), state="research 0 0 0", q="0", out="text", key="ASK", more=md_("0"))
ec("E402", "Stop: marker in last message marks the first answer pending", "end", endp(Q), q="0", more=md_("1"))
ec("E403", "Stop: marker must start a line", "end", endp("I could ask: lean-rules mode: how should this session run?"), q="0", more=md_("0"))
ec("E404", "Stop: full question at the very start counts", "end", endp("lean-rules mode: how should this session run?"), q="0", more=md_("1"))
ec("E405", "Stop: marker after answered marks a change pending", "end", endp(Q), state="research 0 1 0", more=md_("3"))
ec("E406", "answer 1", "prompt", pp("1"), q="1", out="text", key="SET", more=md_("2"))
ec("E407", "answer 2", "prompt", pp("2"), q="1", out="text", key="SET", mu="unattended", after="research 0 1 0", more=md_("2"))
ec("E408", "answer 3", "prompt", pp("3."), q="1", out="text", key="SET", ml="off", after="research 0 0 1")
ec("E409", "answer 4", "prompt", pp("4"), q="1", out="text", key="SET", mu="unattended", ml="off", after="research 0 1 1")
ec("E410", "own words: away, keep the loop (from loop off, so the loop words count)", "prompt", pp("I'm heading away for a bit, keep the loop"), state="research 0 0 1", q="3", out="text", key="SET", mu="unattended", after="research 0 1 0")
ec("E411", "own words: here, skip the loop", "prompt", pp("I'm here, skip the loop"), q="1", out="text", key="SET", ml="off", after="research 0 0 1")
ec("E412", "own words: don't run the loop, missing half is the default", "prompt", pp("don't run the loop"), q="1", out="text", key="SET", ml="off", after="research 0 0 1")
ec("E413", "unclear reply keeps the defaults and says so", "prompt", pp("sure"), q="1", out="text", key="UNC", more=md_("2"))
ec("E414", "long reply records the defaults, not its words", "prompt", pp("unattended no loop " + "x" * 300), q="1", out="text", key="UNC", more=md_("2"))
ec("E415", "agent hand-back with mode words changes nothing, stays pending", "prompt", pp(HB), q="1", more=md_("1"))
ec("E416", "agent hand-back while answered changes nothing", "prompt", pp(HB), state="research 0 1 0", more=md_("2"))
ec("E417", "mode words when no question is pending do nothing", "prompt", pp("unattended off, no loop"), state="research 0 1 0", more=md_("2"))
ec("E418", "change: only the named half changes", "prompt", pp("turn the loop off"), state="research 0 1 0", q="3", out="text", key="SET", mu="unattended", ml="off", after="research 0 1 1")
ec("E419", "change: unclear reply keeps the mode", "prompt", pp("hmm"), state="research 0 1 1", q="3", out="text", key="UNC", mu="unattended", ml="off", more=md_("2"))
ec("E420", "loop off: no approvals or WAIT", "prompt", pp("hello"), state="brainstorming 1 0 1")
ec("E421", "loop off still blocks the state file", "pre", rd(str(Path.home() / ".claude" / "lean-rules-state" / "t1.m")), state="research 0 0 1", out="deny", key="STATE")
ec("E422", "old state without a mode file: defaults, asks", "prompt", pp("hi"), state="implementation 0 1 1", q=None, out="text", key="ASK", after="implementation 0 0 0")
ec("E423", "old state without a mode file: gate is on again", "pre", rd("src/boss.cs"), state="research 0 0 1", q=None, out="deny", key="SRC")
ec("E424", "answer while an approval waits is the mode answer only", "prompt", pp("1"), state="brainstorming 1 0 0", q="1", out="text", key="SET", after="brainstorming 1 0 0")

# review round 1 (docs/reviews/2026-12-30-lean-rules-mode-question.md): negation, numbers in words, automatic messages, strict marker, scheduling, resume
for cid, r, a in (("E430", "no, I'm not away", "research 0 0 0"), ("E431", "I'm not unattended, stay with me", "research 0 0 0"),
                  ("E432", "turn off the loop", "research 0 0 1"), ("E433", "I don't want the loop", "research 0 0 1"),
                  ("E434", "stop the loop", "research 0 0 1"), ("E435", "without a loop", "research 0 0 1"),
                  ("E436", "don\u2019t run the loop", "research 0 0 1"), ("E437", "option 4", "research 0 1 1"),
                  ("E438", "4 please", "research 0 1 1"), ("E439", "2, thanks", "research 0 1 0"),
                  ("E440", "unattended please but keep the loop", "research 0 1 0")):
    ec(cid, f"reply {r!r}", "prompt", pp(r), q="1", out="any", after=a, more=md_("2"))
ec("E441", "reply with a curly apostrophe as raw UTF-8", "prompt", json.dumps(pp("don’t run the loop"), ensure_ascii=False), q="1", out="any", after="research 0 0 1")
ec("E442", "change: turn the loop back on", "prompt", pp("turn the loop back on"), state="research 0 1 1", q="3", out="text", key="SET", mu="unattended", after="research 0 1 0")
for cid, r in (("E443", "<webhook-payload>4</webhook-payload>"), ("E444", "<wake reason=x>2"), ("E445", "<child-session-event>4"),
               ("E446", "<system-reminder>4")):
    ec(cid, f"automatic message {r[:20]!r} is not an answer", "prompt", pp(r), q="1", more=md_("1"))
ec("E447", "Stop: the Manager repeating the mode back does not re-open it", "end", endp("Done.\nlean-rules mode: attended, loop on."), more=md_("2"))
ec("E448", "Stop: bold marker counts", "end", endp("Done.\n**lean-rules mode:** how should this session run?"), more=md_("3"))
ec("E449", "Stop: quoted, indented marker counts", "end", endp("Done.\n  > lean-rules mode: how should this session run?"), more=md_("3"))
ec("E450", "Stop: task text holding the prefix does not count", "end", endp("Fixed it.\nlean-rules mode: the menu now stays put"), more=md_("2"))
for cid, tool, q in (("E451", "CronCreate", "1"), ("E452", "ScheduleWakeup", "0"), ("E453", "mcp__claude-code-remote__send_later", "3")):
    ec(cid, f"{tool} denied while the question waits ({q})", "pre", mp(tool, {"prompt": "4"}), q=q, out="deny", key="SCH")
ec("E454", "CronCreate allowed once answered", "pre", mp("CronCreate", {"prompt": "x"}))
ec("E455", "CronCreate denied with the loop off too", "pre", mp("CronCreate", {"prompt": "4"}), state="research 0 0 1", q="1", out="deny", key="SCH")
SS = lambda src: {"session_id": "t1", "hook_event_name": "SessionStart", "source": src}
ec("E456", "resume asks again with defaults", "start", SS("resume"), state="implementation 0 1 1", after="implementation 0 0 0", more=md_("0"))
ec("E457", "clear asks again", "start", SS("clear"), state="research 0 1 0", after="research 0 0 0", more=md_("0"))
ec("E458", "compact keeps the mode", "start", SS("compact"), state="research 0 1 1", more=md_("2"))
ec("E459", "startup on a new session writes defaults, asks", "start", SS("startup"), state=None, after=DEF, more=md_("0"))
ec("E460", "reply with a new short task while pending: no mode words, defaults, says unclear", "prompt", pp("fix the logo"), q="1", out="text", key="UNC", more=md_("2"))


def e425():
    home = Path(tempfile.mkdtemp())
    try:
        setstate(home, "t1", DEF, "0")
        tp = home / "t.jsonl"
        tp.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": "hi"}}) + "\n"
                      + json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": Q}]}}) + "\n")
        gate("end", endp(tp=str(tp)), home)
        rec("E425", "Stop without last_assistant_message reads the transcript", getmode(home) == "1", "1", getmode(home))
    finally:
        rmtree(home)


e425()
home = Path(tempfile.mkdtemp())
got = [(loop(home, [("prompt", pp("fix the logo"))]), getmode(home)), (loop(home, [("end", endp(Q))]), getmode(home)),
       (loop(home, [("prompt", pp("4"))]), getmode(home)), (loop(home, [("pre", rd("src/boss.cs"))]), getmode(home))]
check("E426", "whole flow: ask, asked, answered, loop off", [("research 0 0 0", "0"), ("research 0 0 0", "1"), ("research 0 1 1", "2"), ("research 0 1 1", "2")], got)
rmtree(home)


home = Path(tempfile.mkdtemp())
got = [loop(home, [("stop", stp("research"))]), loop(home, [("pre", W(DD))]), loop(home, [("prompt", pp("1"))]),
       loop(home, [("stop", stp("documentation")), ("stop", stp("implementation"))]),
       loop(home, [("stop", stp("reviewer", "FINAL: FAIL")), ("stop", stp("implementation")), ("stop", stp("reviewer", "FINAL: PASS"))]),
       loop(home, [("prompt", pp("1"))])]
check("E344", "whole loop: two approvals", ["brainstorming 0 0 0", "brainstorming 1 0 0", "documentation 0 0 0", "review 0 0 0",
                                            "review 1 0 0 1", "research 0 0 0"], got)
rmtree(home)
home = Path(tempfile.mkdtemp())
setstate(home, "t1", DEF, "1")
got = [loop(home, [("prompt", pp("2"))]), loop(home, [("stop", stp("research"))]), loop(home, [("pre", W(DD))]),
       loop(home, [("stop", stp("documentation")), ("stop", stp("implementation")), ("stop", stp("reviewer", "FINAL: PASS"))])]
check("E345", "whole loop: unattended", ["research 0 1 0", "brainstorming 0 1 0", "documentation 0 1 0", "research 0 1 0"], got)
rmtree(home)
speed("E346", "design save speed", "loop-gate.sh pre", lambda: gate("pre", W(DD), Path(tempfile.mkdtemp())), 200)

# Group B, brainstorming skill
SK = PLUG / "skills" / "brainstorming" / "SKILL.md"
sk = read(SK)
fm = re.match(r"---\nname: brainstorming\ndescription: (.*)\n---\n", sk)
rec("B1", "skill frontmatter", bool(fm) and len(fm.group(1)) <= 300, "name brainstorming, description <= 300", sk[:80])
need = ["Ask one question at a time", "2-3 real alternatives", "chunks of about 200 words", "Never start a server",
        "/tmp/brainstorm/<topic>-design.md", "docs/design/YYYY-MM-DD-<topic>-design.md", "docs/design/mockups/",
        "Builder check. Read only", "nothing important left", "Answered", "Minor", "Theirs", "## Starting early",
        "## Unattended", "Idea from obra/superpowers (MIT, commit 522986d)"]
rec("B2", "skill required strings", all(x in sk for x in need), "all", [x for x in need if x not in sk])
hd = ["## 1 Intent", "## 2 Goals, non-goals, anti-goals", "## 3 Constraints", "## 4 Approaches", "## 5 Decided",
      "## 6 Left to the builder", "## 7 Builder check"]
pos = [sk.find(x) for x in hd]
rec("B3", "template headings in order", -1 not in pos and pos == sorted(pos), "in order", pos)
rec("B4", "skill <= 7000 bytes", SK.stat().st_size <= 7000, "<= 7000", SK.stat().st_size)
rec("B5", "no copied superpowers terms", not [x for x in ("HARD-GATE", "start-server", "visual-companion", "YAGNI") if x in sk], "none", "found")
spec = read(ROOT / "docs" / "systems" / "brainstorming.md")
rec("B6", "skill equals brainstorming.md", ("````markdown\n" + sk + "````\n") in spec, "byte for byte", "differs")
rec("A10", "reviewer builder check, documentation reads the design",
    "Builder check" in read(PLUG / "agents" / "reviewer.md") and "nothing important left" in read(PLUG / "agents" / "reviewer.md")
    and "docs/design/" in read(PLUG / "agents" / "documentation.md"), "all present", "missing")
rmtree(P)
rmtree(NOREPO)

if failed:
    print(f"RESULT: FAIL ({failed} of {total} failed)")
    sys.exit(1)
print(f"RESULT: PASS ({total} cases)")
