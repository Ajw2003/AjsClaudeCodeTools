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
UNATT = PLUG / "scripts" / "unattended.sh"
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
rec("S2", "hooks.json events", evs == sorted(["SessionStart", "UserPromptSubmit", "PreToolUse", "Stop"]),
    "SessionStart UserPromptSubmit PreToolUse Stop", evs)

pre = hooks["hooks"]["PreToolUse"]
GCMD = 'sh "${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh"'
want = [{"matcher": m, "hooks": [{"type": "command", "command": GCMD, "timeout": 10, "onFailure": "block"}]}
        for m in ("Bash", "PowerShell")]
rec("S3", "PreToolUse: two groups, one handler each, no if", pre == want, want, pre)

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
rec("S5", "plugin size", len(files) <= 15 and size <= 40960, "<= 15 files, <= 40960 bytes",
    f"{len(files)} files, {size} bytes")

rec("S6", "no CLAUDE.md, no bin/", not list(PLUG.rglob("CLAUDE.md")) and not (PLUG / "bin").exists(),
    "neither", "found")

EXPECT = sorted([".claude-plugin/plugin.json", "hooks/hooks.json", "rules/rules.md",
                 "scripts/unattended.sh", "scripts/git-guard.sh", "scripts/handoff-reminder.sh",
                 "agents/research.md", "agents/documentation.md", "agents/implementation.md",
                 "agents/reviewer.md", "agents/helper.md", "skills/living-docs/SKILL.md",
                 "skills/coding-standards/SKILL.md", "skills/visual-check/SKILL.md"])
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
rec("R2", "rules.md <= 3100 bytes", RULES.stat().st_size <= 3100, "<= 3100", RULES.stat().st_size)

PHRASES = ["Show the user your work", "Check work in code", "no destructive action unless the user explicitly asked",
           "Never answer from memory", "as the project grows", "docs/learnings.md", "one per feature",
           "everything to know and where it is", "done-criteria, % complete", "## Standard mode",
           "## Unattended mode", "Execute instructions strictly", "Zero autonomy",
           "Work only through the Iteration Loop", "Every agent returns to the Manager",
           "make every design decision yourself", "Log each decision", "every place you decided alone",
           'starts or ends with "run unattended"', "keep working until that prompt's goal is done",
           "neurodivergent", "Final Pass/Fail", "stops for the user's sign-off before spawning the next",
           "## Agents", "All agents log their work, cite sources", "writes the whole log to a file",
           "leaves no question unanswered", "compiles and tests before handing back", "pokes holes",
           'are the "Manager"', "Skip the three approval stops", "Permission prompts and git-guard still apply",
           "nothing turns it off", "Open source first", "done-test and a deadline",
           "lean-rules:coding-standards", "in both modes", "docs/decisions-log.md", "CHANGELOG.md",
           "docs/handoff.md (so work survives usage limits", "numbered options",
           "lean-rules:coding-standards skill", "when spawning", "helper: repetitive bulk work",
           "lean-rules:visual-check"]
txt = read(RULES)
miss = [x for x in PHRASES if x not in txt]
present = [x for x in ("issue", "machine", "local path") if x in txt.lower()]
rec("R3", "rules.md phrases", not miss and not present, "all phrases, none of issue/machine/local path",
    {"missing": miss, "forbidden": present})
rec("R4", "rules.md has no CLAUDE_PLUGIN_ROOT or owner name",
    "CLAUDE_PLUGIN_ROOT" not in txt and not (pat and pat.search(txt)), "neither", "found")
speed("R5", "SessionStart speed", "SessionStart", session, 50)

# ---------------------------------------------------------------- U: unattended
ON = ('lean-rules: unattended mode is ON for this prompt\'s goal, because the prompt starts or ends with '
      '"run unattended". The three approval stops are skipped. Every design decision is made without asking '
      'the user and is logged in docs/decisions-log.md with "Mode: unattended". Work continues until the goal '
      'is done. The run ends with a plain summary of the work and of every decision made without the user. '
      'Claude Code permission prompts and the git-guard still apply.')


def up(prompt, extra=None):
    d = {"session_id": "s", "hook_event_name": "UserPromptSubmit", "prompt": prompt}
    if extra:
        d.update(extra)
    return run(UNATT, d)


for cid, pr in (("U1", "Run unattended: build X"), ("U2", "build X. RUN UNATTENDED!"),
                ("U3", "build X\n\nrun unattended\n"), ("U4", "  run unattended build X")):
    o, rc = up(pr)
    rec(cid, f"ON for {pr!r}", o.strip() == ON and rc == 0, "ON message, exit 0", (o[:80], rc))
for cid, pr in (("U5", "please run unattended and build X"), ("U6", "build X, and run unattended tests later"),
                ("U7", "hello")):
    o, rc = up(pr)
    rec(cid, f"silent for {pr!r}", o == "" and rc == 0, "empty, exit 0", (o[:80], rc))
t = time.perf_counter()
o, rc = up("x" * 199_985 + " run unattended")
dt = time.perf_counter() - t
rec("U8", "200,000-char prompt", o.strip() == ON and dt < 1, "ON in < 1 s", (o[:30], f"{dt:.2f}s"))
raw = '{"session_id":"s","prompt":' + json.dumps("build X. run unattended") + ',"session_title":"x"}'
o, rc = run(UNATT, raw)
rec("U9", "prompt followed by another field", o.strip() == ON, "ON", o[:80])
o, rc = up("Run unattended: build X")
rec("U10", "ON message byte for byte", o == ON + "\n" and rc == 0, "exact ON message + newline", o[:80])
speed("U11", "unattended speed", "unattended.sh", lambda: up("hello"), 50)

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
        "CD-UNKNOWN": "comes after a folder change the guard cannot follow"}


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
BUDGET = {"research": 1070, "documentation": 1196, "implementation": 1201, "reviewer": 1170, "helper": 586}
MODEL = {"research": "haiku", "documentation": "sonnet", "implementation": "sonnet", "reviewer": "sonnet",
         "helper": "haiku"}
TOOLS = {"research": "Read, Grep, Glob, Bash, WebFetch, WebSearch, Write",
         "documentation": "Read, Grep, Glob, Write, Edit, WebFetch",
         "implementation": "Read, Grep, Glob, Edit, Write, Bash",
         "reviewer": "Read, Grep, Glob, Bash, Write",
         "helper": "Read, Grep, Glob, Edit, Write, Bash"}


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
rec("A1", "five agent files with frontmatter", all(v[0] is not None for v in AG.values()), "all", [n for n, v in AG.items() if v[0] is None])
rec("A2", "name matches file", all(v[0]["name"] == n for n, v in AG.items()), "match", "mismatch")
rec("A3", "models", all(v[0]["model"] == MODEL[n] for n, v in AG.items()), MODEL, {n: v[0]["model"] for n, v in AG.items()})
rec("A4", "tools", all(v[0]["tools"] == TOOLS[n] for n, v in AG.items()), "as spec", {n: v[0]["tools"] for n, v in AG.items()})
rec("A5", "no hooks, mcpServers, permissionMode", all(not ({"hooks", "mcpServers", "permissionMode"} & set(v[0])) for v in AG.values()), "none", "found")
rec("A6", "description <= 250 chars", all(len(v[0]["description"]) <= 250 for v in AG.values()), "<= 250", {n: len(v[0]["description"]) for n, v in AG.items()})
rec("A7", "body contains Manager", all("Manager" in v[1] for v in AG.values()), "all", "missing")
rec("A8", "within budget", all((PLUG / "agents" / f"{n}.md").stat().st_size <= BUDGET[n] for n in BUDGET), "<= budget",
    {n: (PLUG / "agents" / f"{n}.md").stat().st_size for n in BUDGET})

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

if failed:
    print(f"RESULT: FAIL ({failed} of {total} failed)")
    sys.exit(1)
print(f"RESULT: PASS ({total} cases)")
