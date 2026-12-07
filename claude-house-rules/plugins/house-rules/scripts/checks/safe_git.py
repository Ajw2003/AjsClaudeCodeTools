#!/usr/bin/env python3
"""checks/safe_git.py - the safe git part: the guard, the branch and commit rules, the prompt timer (#370).

Run it alone:  python3 claude-house-rules/plugins/house-rules/scripts/checks/safe_git.py
It prints its own numbered results and a RESULT line, and exits non-zero if any check fails. verify.py runs
every part at the same time; see docs/4-systems/verify-suites.md, "The split layout (#370)".

STDLIB ONLY, like hook.py.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403 - common.py sets __all__ to everything it defines

print()
print("house-rules hooks - verification (Python) - part: safe_git")
print("=" * 43)
print()



# --- guard cases: 29 commands ---------------------------------------------------------------
# All judged from REPO_THEIRS, which is on main: the default branch, where a commit, push or
# merge is refused outright (#197). BRANCH_CASES below covers every other branch.
GUARD_CASES = [
    ("pass", None, "git status"),
    ("pass", None, "git log --oneline -n 20"),
    ("pass", None, "git diff HEAD~1"),
    ("pass", None, "npm test"),
    ("pass", None, "ls -la src"),
    ("pass", None, r"Get-ChildItem C:\Users"),
    ("pass", None, "npm run build && npm test"),
    ("deny", "is the default branch", 'git commit -m "wip"'),
    ("pass", None, "git add -A"),
    ("deny", "is the default branch", "git push origin main"),
    ("deny", "is the default branch", "git push --force-with-lease"),
    ("pass", None, "git checkout -b feature/x"),
    ("pass", None, "git switch main"),
    ("pass", None, "git branch -d old-feature"),
    ("pass", None, "git tag v1.2.0"),
    # #291: each destructive step is refused, and the refusal names the safe way (the cited text).
    ("deny", "commit the work on a new branch first", "git reset --hard origin/main"),
    # #292: background and hidden work, and a wait piped through tail/head, run without a prompt.
    ("pass", None, 'Start-Process powershell -WindowStyle Hidden -ArgumentList "-File build.ps1"'),
    # Plugin hardening (#674, R1 finding 2): a lone & puts the process out of any timeout's reach.
    ("deny", "run_in_background", "npm run dev > dev.log 2>&1 &"),
    ("pass", None, "nohup ./long-task.sh"),
    # Speed switches (#525) supersede #292 for these two: a foreground wait is refused with its background form.
    ("deny", "run_in_background", "until grep -q done status.txt; do sleep 5; done | tail -5"),
    ("deny", "run_in_background", "timeout 600 ./run_tests.sh | head -40"),
    ("pass", None, "git log | head -5"),
    ("pass", None, "cat build.log | tail -50"),
    ("pass", None, "python sleepy.py | tail"),
    ("pass", None, "Start-Job -ScriptBlock { ./build.ps1 }"),
    ("deny", "move the folder into a `_to_delete/` folder", "rm -rf node_modules"),
    ("deny", "move the file into a `_to_delete/` folder", "rm styles.css"),  # never committed
    ("deny", "move the folder into a `_to_delete/` folder", "Remove-Item -Recurse -Force ./dist"),
    ("pass", None, "taskkill /IM node.exe /F"),
    ("pass", None, "kill 1234"),
    ("deny", "commit the work on a new branch first", "git checkout -- src/app.js"),
    ("deny", "commit the work on a new branch first", "git restore src/app.js"),
    ("deny", "keep the stash", "git stash drop"),
    ("deny", "keep the stash", "git stash clear"),
    ("deny", "for clean, move the files into a `_to_delete/` folder", "git clean -fdx"),
    ("deny", "rewrite on a copy branch", "git filter-branch --tree-filter x HEAD"),
    ("deny", "write a new file beside it", "truncate -s 0 app.log"),
    ("deny", "is the default branch", 'echo "starting" && git commit -m "wip"'),
    # #200: a new line or tab before the word used to hide it, since the subject is JSON-encoded.
    ("deny", "_to_delete/", "ls\nrm -rf build"),
    ("deny", "_to_delete/", "ls\trm -rf build"),
    ("deny", "_to_delete/", "ls &&\nrm -rf build"),
    ("pass", None, "ls\nnohup ./long-task.sh"),
    ("pass", None, "ls\nsetsid ./long-task.sh"),
    ("deny", "run_in_background", "sleep 99 &\nls"),  # #674: a lone & is refused
    ("pass", None, "ls\nsleep 5 | tail -1"),
    ("pass", None, "ls -la\necho done"),
    ("pass", None, "make 2>&1\nls"),
    # #189: a quoted -c value with a space in it used to end git's option run early, so no
    # rule keyed on the subcommand ever matched.
    ("deny", "is the default branch", 'git -c user.name="aj\'s agent" commit -m "wip"'),
    ("deny", "commit the work on a new branch first", "git -c 'core.pager=less -R' reset --hard"),
    ("deny", "keep the stash", 'git -c "user.name=aj s agent" stash drop'),
]

for expect, rule, cmd in GUARD_CASES:
    code, out, err = run_hook("guard", payload_for(cmd), env=env_in(REPO_THEIRS))
    if '"permissionDecision":"ask"' in out:
        got = "ask"
    elif '"permissionDecision":"deny"' in out:
        got = "deny"
    elif not out.strip() or "no house rule matched" in out or (
            out.lstrip().startswith("{") and '"permissionDecision"' not in out):
        # Not prompting is the decision; a note with no decision (#674) leaves Claude Code's own prompt to decide.
        got = "pass"
    else:
        got = "malformed"
    result = "PASS" if got == expect else "FAIL"
    cited = ""
    if rule:
        if rule in out:
            cited = "; rule cited correctly"
        else:
            cited = f"; RULE NOT CITED (wanted: {rule})"
            result = "FAIL"
    report(result, cmd)
    print(f"          expected {expect}, got {got}{cited}")

print()

# --- branch-aware guard: the same command, judged by whose branch the checkout is on ---------
BRANCH_CASES = [
    # #528: a cloud session's lowercase ajsagent/ branch is the agent's own; main stays refused.
    (REPO_CLOUD, "ajsagent/x", "pass", None, "git commit -m x"),
    (REPO_THEIRS, "main", "deny", DEFAULT, "git commit -m x"),
    # Off the default branch, a commit, an ordinary push and a merge or rebase run unasked (#197).
    (REPO_MINE, "claude/some-topic", "pass", None, 'git commit -m "checkpoint"'),
    (REPO_MINE, "claude/some-topic", "pass", None, "git push origin HEAD"),
    # #477 (A1): `git -c key=value` is never approved by the guard, because -c can point git at a program. It gets no
    # decision, so Claude Code's own prompt decides. Since #674 nothing is approved outright, so it reads as "pass".
    (REPO_MINE, "claude/some-topic", "pass", None, "git -c user.name=x commit -m y"),
    # Force-pushing rewrites history that was already safe, so it is not a checkpoint and the
    # exemption does not reach it - on any branch. #291: refused, naming the safe way.
    (REPO_MINE, "claude/some-topic", "deny", "push a new branch instead", "git push --force-with-lease"),
    (REPO_MINE, "claude/some-topic", "deny", "push a new branch instead", "git push -f origin HEAD"),
    # Discarding unsaved work is refused; replaying commits loses nothing (old ones stay in the reflog).
    (REPO_MINE, "claude/some-topic", "deny", "commit the work on a new branch first", "git reset --hard origin/main"),
    (REPO_MINE, "claude/some-topic", "pass", None, "git rebase -i HEAD~3"),
    (REPO_MINE, "claude/some-topic", "pass", None, "git merge main"),
    (REPO_MINE, "claude/some-topic", "pass", None, "git cherry-pick abc123"),
    # Deleting a branch, here or on the remote, is refused: aj deletes branches.
    (REPO_MINE, "claude/some-topic", "deny", "leave the branch for aj to delete", "git branch -D old"),
    (REPO_MINE, "claude/some-topic", "deny", "leave the branch for aj to delete", "git push origin --delete old"),
    # A push whose destination is the default branch is refused from any branch.
    (REPO_MINE, "claude/some-topic", "deny", DEFAULT, "git push origin HEAD:main"),
    # A command naming another repo is not talking about the branch we just read: refused, with the rewrite.
    (REPO_MINE, "claude/some-topic", "deny", "run it as plain `git ...`", 'git -C /other/repo commit -m "x"'),
    (REPO_MINE, "claude/some-topic", "deny", "run it as plain `git ...`", "git --git-dir=/other/.git push"),
    # Ownership buys nothing outside the commit rule.
    (REPO_MINE, "claude/some-topic", "deny", "_to_delete/", "rm -rf build"),
    # The default branch refuses; so does a branch I could not read (#291).
    (REPO_THEIRS, "main", "deny", DEFAULT, 'git commit -m "wip"'),
    (REPO_THEIRS, "main", "deny", DEFAULT, "git push origin main"),
    (REPO_DETACHED, "a detached HEAD", "deny", "git switch -c AjsAgent/<topic>", 'git commit -m "wip"'),
    (REPO_NONE, "a directory that is not a repo", "deny", "git switch -c AjsAgent/<topic>", 'git commit -m "wip"'),
    # #291: a commit on a branch the guard can't confirm is mine is refused, naming a new branch.
    (REPO_THEIRS_FEATURE, "feature/theirs", "deny", "git switch -c AjsAgent/<topic>", 'git commit -m "wip"'),
]

for project_dir, label, expect, rule, cmd in BRANCH_CASES:
    code, out, err = run_hook("guard", payload_for(cmd), env=env_in(project_dir))
    if '"permissionDecision":"ask"' in out:
        got = "ask"
    elif '"permissionDecision":"deny"' in out:
        got = "deny"
    elif '"permissionDecision":"allow"' in out:
        got = "allow"  # #674: the guard no longer approves anything outright
    elif not out.strip() or out.lstrip().startswith("{"):
        got = "pass"  # no decision: a note at most, and Claude Code's own permission settings decide
    else:
        got = "malformed"
    result = "PASS" if got == expect else "FAIL"
    cited = ""
    if rule:
        if rule in out:
            cited = "; rule cited correctly"
        else:
            cited = f"; RULE NOT CITED (wanted: {rule})"
            result = "FAIL"
    report(result, f"{cmd}   [on {label}]")
    print(f"          expected {expect}, got {got}{cited}")

# The prompt has to say why the exemption did not apply, or the user is left reading a rule
# about branch ownership with no way to tell which branch they are on. Each of the three ways
# it can fail to apply names itself.
prompt_problems = []
for project_dir, cmd, wanted in [
    (REPO_THEIRS, 'git reset --hard HEAD', "`main` is the default branch"),
    (REPO_DETACHED, 'git commit -m "wip"', "HEAD is detached"),
    (REPO_NONE, 'git commit -m "wip"', "not inside a git repository"),
    (REPO_MINE, 'git -C /other/repo commit -m "x"', "names another repo"),
]:
    code, out, err = run_hook("guard", payload_for(cmd), env=env_in(project_dir))
    if wanted not in out:
        prompt_problems.append(f"{cmd} in {os.path.basename(project_dir)}: no {wanted!r}")
if not prompt_problems:
    report("PASS", "a prompt the branch exemption could have silenced says why it did not")
    print("          names the branch, the detached HEAD, the missing repo, or the other repo")
else:
    report("FAIL", "a prompt the branch exemption could have silenced says why it did not")
    for p in prompt_problems:
        print(f"          {p}")

# --- #153: destructive git steps run unasked only on my branch with the work saved elsewhere ---
_sv_root = os.path.join(_FIXTURE_ROOT, "saved")
_sv_remote, _sv_repo = os.path.join(_sv_root, "remote.git"), os.path.join(_sv_root, "work")
os.makedirs(_sv_repo, exist_ok=True)


def _sv_git(*args, cwd=_sv_repo):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)


_sv_git("init", "-q", "--bare", _sv_remote, cwd=_sv_root)
_sv_git("init", "-q")
_sv_git("switch", "-q", "-c", "claude/saved-topic")
with open(os.path.join(_sv_repo, "f.txt"), "w") as _f:
    _f.write("one\n")
_sv_git("add", "f.txt")
_sv_git("commit", "-q", "-m", "one")
_sv_git("remote", "add", "origin", _sv_remote)
_sv_git("push", "-q", "-u", "origin", "claude/saved-topic")


def _sv_guard(cmd):
    code, out, err = run_hook("guard", payload_for(cmd), env=verbose_env(env_in(_sv_repo)))
    m = re.search(r'"permissionDecision":"(ask|deny)"', out)
    return (m.group(1) if m else "pass"), out


def _sv_case(title, ok, detail):  # commit_case is defined further down this file
    report("PASS" if ok else "FAIL", title)
    print(f"          {detail}")


_sv_fail = []
for _cmd in ("git reset --hard HEAD", "git restore f.txt", "git checkout -- f.txt"):
    _got, _out = _sv_guard(_cmd)
    if _got != "pass" or "every commit on a remote" not in _out:
        _sv_fail.append("%s: %s %r" % (_cmd, _got, _out[:120]))
_sv_case(
    "guard: off the default branch with a clean tree and every commit pushed, reset/restore/checkout -- run unasked",
    not _sv_fail, "; ".join(_sv_fail) or "3 commands passed, each trace names the saved-elsewhere check",
)
_sv_fail = []
for _cmd in ("git push --force-with-lease", "git clean -fdx", "git stash drop", "git branch -D other", "rm -r sub"):
    if _sv_guard(_cmd)[0] != "deny":
        _sv_fail.append(_cmd)
_sv_case(
    "guard: even with the work saved, force-push, clean, stash drop, branch -D and a recursive rm are refused (#291)",
    not _sv_fail, "not refused: %s" % ", ".join(_sv_fail) if _sv_fail else "all 5 refused",
)
# #291: deletes are narrowed. A committed, unchanged file goes through; an edited or a never-committed one is refused.
_sv_del_clean = _sv_guard("rm f.txt")
with open(os.path.join(_sv_repo, "new.txt"), "w") as _f:
    _f.write("never committed\n")
_sv_del_new = _sv_guard("rm new.txt")
os.remove(os.path.join(_sv_repo, "new.txt"))
with open(os.path.join(_sv_repo, "f.txt"), "a") as _f:
    _f.write("uncommitted\n")
_sv_del_dirty = _sv_guard("rm f.txt")
_sv_case(
    "guard: deleting a committed, unchanged file goes through; an edited or never-committed file is refused, naming _to_delete/ (#291)",
    _sv_del_clean[0] == "pass" and _sv_del_new[0] == "deny" and _sv_del_dirty[0] == "deny"
    and "_to_delete/" in _sv_del_new[1] and "_to_delete/" in _sv_del_dirty[1],
    "clean %s | new %s | dirty %s" % (_sv_del_clean[0], _sv_del_new[0], _sv_del_dirty[0]),
)
_sv_dirty = _sv_guard("git reset --hard HEAD")
_sv_git("checkout", "--", "f.txt")
with open(os.path.join(_sv_repo, "f.txt"), "a") as _f:
    _f.write("two\n")
_sv_git("commit", "-q", "-am", "two")
_sv_unpushed = _sv_guard("git reset --hard HEAD~1")
_sv_case(
    "guard: an uncommitted change or an unpushed commit makes reset refused, and the refusal says which",
    _sv_dirty[0] == "deny" and "1 uncommitted or untracked file would be lost" in _sv_dirty[1]
    and _sv_unpushed[0] == "deny" and "1 commit on this branch is not on any remote" in _sv_unpushed[1],
    "dirty %r | unpushed %r" % (_sv_dirty[1][-160:], _sv_unpushed[1][-160:]),
)
_sv_git("push", "-q")
_sv_git("switch", "-q", "-c", "main")
_sv_git("push", "-q", "-u", "origin", "main")
_sv_theirs = _sv_guard("git reset --hard HEAD")
_sv_case(
    "guard: on the default branch, reset is refused even with a clean tree and everything pushed",
    _sv_theirs[0] == "deny" and "`main` is the default branch" in _sv_theirs[1], "out %r" % (_sv_theirs[1][-160:],),
)

# The exemption is a silent success path, and guard's silent paths trace by contract.
code, out, err = run_hook("guard", payload_for("git commit -m x"), env=verbose_env(env_in(REPO_MINE)))
if '"systemMessage"' in out and "claude/some-topic" in out and "not the default branch" in out:
    report("PASS", "an exempted command traces the branch it was exempted on")
    print(f"          said: {json.loads(out)['systemMessage']}")
else:
    report("FAIL", "an exempted command traces the branch it was exempted on")
    print(f"          got: {out!r}")

# A worktree's .git is a file, not a directory. Getting this wrong would silently downgrade
# every worktree to "not a repo" - which prompts, so it would never have been noticed.
_wt = os.path.join(_FIXTURE_ROOT, "worktree")
os.makedirs(_wt)
with open(os.path.join(_wt, ".git"), "w", encoding="utf-8") as f:
    f.write("gitdir: %s\n" % os.path.join(REPO_MINE, ".git"))
code, out, err = run_hook("guard", payload_for("git commit -m x"), env=verbose_env(env_in(_wt)))
if "not the default branch" in out:
    report("PASS", "a linked worktree resolves its branch through the gitdir: pointer")
    print("          .git as a file is followed, not mistaken for an unreadable repo")
else:
    report("FAIL", "a linked worktree resolves its branch through the gitdir: pointer")
    print(f"          got: {out!r}")

# Branch ownership follows where the command runs (payload cwd), not CLAUDE_PROJECT_DIR: a
# subagent's linked worktree on its own AjsAgent/ branch while the main checkout is on main.
if shutil.which("git"):
    def _own_git(d, *a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", d] + list(a),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)

    def _own_branch_repo(name, branch):
        d = os.path.join(_FIXTURE_ROOT, name)
        os.makedirs(d)
        _own_git(d, "init", "-q", "-b", "main")
        _own_git(d, "commit", "-q", "--allow-empty", "-m", "init")
        if branch != "main":
            _own_git(d, "switch", "-q", "-c", branch)
        return d

    def _own_ask(cmd, project, cwd=None, **extra):
        pl = {"session_id": "verify", "tool_name": "Bash", "tool_input": {"command": cmd}}
        if cwd:
            pl["cwd"] = cwd
        env = env_in(project)
        env.pop("HOUSE_RULES_OWNED_BRANCHES", None)
        env.update(extra)
        out = run_hook("guard", json.dumps(pl), env=env)[1]
        m = re.search(r'"permissionDecision":"(\w+)"', out)
        return m.group(1) if m else "silent"

    _own_main = _own_branch_repo("own-main", "main")
    _own_wt = os.path.join(_FIXTURE_ROOT, "own-main-wt")
    _own_git(_own_main, "worktree", "add", "-q", "-b", "AjsAgent/sub", _own_wt)
    _own_ccr = _own_branch_repo("own-ccr", "ccr-a03de58c-0j19tb")
    _own_foo = _own_branch_repo("own-foo", "foo/x")
    _own_res = {
        "wt commit": _own_ask("git commit -m x", _own_main, _own_wt),
        "wt push": _own_ask("git push", _own_main, _own_wt),
        "wt force push": _own_ask("git push --force", _own_main, _own_wt),
        "wt merge": _own_ask("git merge other", _own_main, _own_wt),
        "no cwd": _own_ask("git commit -m x", _own_main),
        "cd into wt": _own_ask('cd "%s" && git commit -m x' % _own_wt, _own_main, _own_main),
        "two cds": _own_ask("cd %s && cd %s && git commit -m x" % (_own_wt, _own_main), _own_main, _own_main),
        "ccr": _own_ask("git commit -m x", _own_ccr),
        "foo off": _own_ask("git commit -m x", _own_foo),
        "foo on": _own_ask("git commit -m x", _own_foo, HOUSE_RULES_OWNED_BRANCHES="bar/, foo/"),
    }
    _own_res["-C wt"] = _own_ask('git -C "%s" commit -m x' % _own_wt, _own_main, _own_main)
    # #203: "cd" inside a commit message is not a directory change.
    _own_res["cd in message"] = _own_ask('git commit -m "fix cd handling"', _own_main, _own_wt)
    # #291: a force push, a folder the guard can't follow (two cds) and a branch not confirmed mine
    # (foo/x without HOUSE_RULES_OWNED_BRANCHES) are refused, not asked.
    # #674: let through means no decision ("silent"), so Claude Code's own permission settings decide.
    _own_want = {"wt commit": "silent", "wt push": "silent", "wt force push": "deny", "wt merge": "silent",
                 "no cwd": "deny", "cd into wt": "silent", "two cds": "deny", "ccr": "silent",
                 "foo off": "deny", "foo on": "silent", "-C wt": "silent",
                 "cd in message": "silent"}
    if _own_res == _own_want:
        report("PASS", "guard judges the branch by the payload cwd, a leading cd and git -C")
        print("          worktree commit/push/merge allowed; force push, main, two cds and a branch not mine refused")
    else:
        report("FAIL", "guard judges the branch by the payload cwd, a leading cd and git -C")
        print(f"          got: {_own_res}")
    # #522: a switch/checkout that creates an owned branch, then only && statements, is judged on the new branch.
    _sw = {
        "a switch -c owned && commit": ("git switch -c AjsAgent/x && git commit -m x", "silent"),
        "b checkout -b chain + push": ("git checkout -b AjsAgent/x && git add a && git commit -m x && git push -u origin AjsAgent/x", "silent"),
        "c switch existing main": ("git switch main && git commit -m x", "deny"),
        "d semicolon as today": ("git switch -c AjsAgent/x; git commit -m x", "deny"),
        "e not owned": ("git switch -c feature/x && git commit -m x", "deny"),
        "f lowercase ajsagent": ("git switch -c ajsagent/x && git commit -m x", "silent"),
        "g switches back before committing": ("git switch -c AjsAgent/x && git checkout main && git commit -m x", "deny"),
    }
    _sw_res = {k: _own_ask(c, _own_main, _own_main) for k, (c, _w) in _sw.items()}
    if _sw_res == {k: w for k, (_c, w) in _sw.items()}:
        report("PASS", "guard judges a create-owned-branch-then-commit chain on the new branch (#522)")
        print("          && chain after switch -c / checkout -b allowed; ; chain, existing branch, unowned name refused")
    else:
        report("FAIL", "guard judges a create-owned-branch-then-commit chain on the new branch (#522)")
        print(f"          got: {_sw_res}")
else:
    report("SKIP", "guard judges ownership by the payload cwd (real git worktree)")
    print("          no git binary on PATH")

# --- #198: a prompt nobody can answer is refused, not left waiting ----------------------------
# Inside a subagent (payload agent_id) or when aj last wrote longer ago than the prompt timeout,
# guard refuses instead of asking, and the refusal goes on the waiting-on-you list.
_ua_dir = os.path.join(_FIXTURE_ROOT, "unattended")
os.makedirs(_ua_dir)
subprocess.run(["git", "init", "-q", "-b", "AjsAgent/ua", _ua_dir], check=True)


def _ua_guard(session, extra=None, env_extra=None, tool="Bash", tool_input=None):
    # #291: a destructive step is asked about only when it cites a source proving no safe way exists.
    pl = {"session_id": session, "cwd": _ua_dir, "tool_name": tool,
          "tool_input": tool_input or {"command": "rm -rf build", "description": "no safe way: the rm manual page"}}
    pl.update(extra or {})
    e = env_in(_ua_dir)
    e.pop("HOUSE_RULES_PROMPT_TIMEOUT", None)
    e.update(env_extra or {})
    return run_hook("guardwrite" if tool == "Write" else "guard", json.dumps(pl), env=e)[1]


def _ua_seen(session, ago):
    p = os.path.join(tempfile.gettempdir(), "house-rules-last-seen-%s" % session)
    with open(p, "w", encoding="utf-8") as f:
        f.write(str(time.time() - ago))
    atexit.register(lambda: os.path.exists(p) and os.remove(p))


def _ua_dec(out):
    m = re.search(r'"permissionDecision":"(\w+)"', out)
    return m.group(1) if m else "silent"


_ua_sub = _ua_guard("verify-ua-sub", {"agent_id": "a1"})
_ua_sub_off = _ua_guard("verify-ua-sub-off", {"agent_id": "a1"}, {"HOUSE_RULES_PROMPT_TIMEOUT": "off"})
_ua_sub_commit = _ua_guard("verify-ua-sub-c", {"agent_id": "a1"}, tool_input={"command": "git commit -m x"})
with open(os.path.join(_ua_dir, "kept.txt"), "w", encoding="utf-8") as _f:
    _f.write("a\nb\n")
subprocess.run(["git", "-C", _ua_dir, "add", "kept.txt"], check=True)
_ua_sub_write = _ua_guard("verify-ua-sub-w", {"agent_id": "a1"}, tool="Write",
                          tool_input={"file_path": os.path.join(_ua_dir, "kept.txt"), "content": "c\n"})
_ua_case_ok = (_ua_dec(_ua_sub) == "deny" and "inside a helper (subagent)" in _ua_sub
               and _ua_dec(_ua_sub_off) == "ask" and _ua_dec(_ua_sub_commit) == "silent"  # #674: no allow
               and _ua_dec(_ua_sub_write) == "deny")
report("PASS" if _ua_case_ok else "FAIL",
       "guard: inside a subagent a destructive step (and a full-file Write) is refused, not asked; a commit still runs")
print("          rm %s, rm with timer off %s, commit %s, Write %s"
      % (_ua_dec(_ua_sub), _ua_dec(_ua_sub_off), _ua_dec(_ua_sub_commit), _ua_dec(_ua_sub_write)))

# --- #261: replay the 2026-10-15 audit entries (docs/guard-friction-audit-2026-10-15.md) --------
_fr_sid = "verify-fr-sub"
_fr_scratch = "/tmp/claude-0/%s/%s/scratchpad" % (re.sub(r"[^A-Za-z0-9]", "-", _ua_dir), _fr_sid)


def _fr(cmd, agent=True):
    out = _ua_guard(_fr_sid, {"agent_id": "a1"} if agent else None, tool_input={"command": cmd})
    try:
        reason = json.loads(out)["hookSpecificOutput"].get("permissionDecisionReason", "")
    except (ValueError, KeyError):
        reason = ""
    return _ua_dec(out), reason


_fr_fail = []
_fr_top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=_ua_dir, stdout=subprocess.PIPE,
                         universal_newlines=True).stdout.strip()
for _n, _cmd in (
    # forward slashes: a backslash in an unquoted path is an escape to a real shell, so Windows paths are given this way
    ("1", "G=%s; git -C $G add f && git -C $G commit -m x -- f && git -C $G push -q origin AjsAgent/ua" % _ua_dir.replace("\\", "/")),
    ("2", "git -C %s commit -m x" % _ua_dir.replace("\\", "/")),
    ("3", "cd %s && git commit -m x" % _ua_dir.replace("\\", "/")),
    ("3b", "cd %s; git commit -m x" % _ua_dir.replace("\\", "/")),
    ("3c", 'D="%s"; cd ${D} && git commit -m x' % _ua_dir.replace("\\", "/")),
    ("5", "sleep 1; ls | head"),
    ("7", "python3 x.py | tail -5"),
    ("7b", "until grep x f; do sleep 1; done | tail"),
    ("8", "rm -rf %s/build" % _fr_scratch),
    ("9", "cd /nonexistent/other && git commit -m x"),
):
    _d, _r = _fr(_cmd)
    if _d == "deny" and "Do not retry" in _r:
        _fr_fail.append("%s: refused with Do not retry" % _n)
    elif _n == "9" and not (_d == "deny" and ("run it as plain `git ...` from %s, with no cd, -C or variables, "
                                              "and it will be checked normally" % _fr_top) in _r):
        _fr_fail.append("9: %s %r" % (_d, _r[-160:]))
    elif _n == "7b" and not (_d == "deny" and "run_in_background" in _r):  # 2.80.0: a foreground wait loop is refused
        _fr_fail.append("7b: %s %r" % (_d, _r[-160:]))
    elif _n not in ("9", "7b") and _d == "deny":
        _fr_fail.append("%s: refused %r" % (_n, _r[-160:]))
for _cmd in ("rm -rf /home/user/x", "git push origin main", "rm -rf %s/sub/../x" % _ua_dir, "rm -rf /tmp/claude-0/*"):
    _d, _r = _fr(_cmd)
    if _d != "deny" or (_cmd.startswith("rm -rf /home") and "_to_delete/" not in _r) \
            or (_cmd.startswith("git push") and "Do not retry" not in _r):
        _fr_fail.append("still-refused %r: %s" % (_cmd, _d))
if _fr("kill -9 1")[0] == "deny":  # #292: killing a process no longer stops the agent
    _fr_fail.append("kill -9 1 was refused")
_d, _r = _fr("S=%s/old-plugin; rm -rf $S" % _fr_scratch)
if _d == "deny":
    _fr_fail.append("rm via a same-command assignment inside the scratchpad was refused %r" % _r[-120:])
_d, _r = _fr("S=/home/user/x; rm -rf $S")
if _d != "deny" or "_to_delete/" not in _r:
    _fr_fail.append("rm via an assignment outside the scratchpad: %s %r" % (_d, _r[-120:]))
_sv_case("guard: audit entries 1, 2, 3, 5, 7, 8, 9 no longer dead-end routine work; deletes and a push to main still refuse",
         not _fr_fail, "; ".join(_fr_fail) or "routine ones pass or get the rewrite text; deletes name _to_delete/")

_ua_seen("verify-ua-away", 600)
_ua_seen("verify-ua-here", 30)
_ua_away = _ua_guard("verify-ua-away")
_ua_here = _ua_guard("verify-ua-here")
_ua_never = _ua_guard("verify-ua-never-wrote")
report("PASS" if _ua_dec(_ua_away) == "ask" and "aj has not written" not in _ua_away
       and _ua_dec(_ua_here) == "ask" and _ua_dec(_ua_never) == "ask" else "FAIL",
       "guard (#290): aj idle past the timeout still gets an ask, not an immediate deny; same when recent or no record")
print("          away %s, here %s, no record %s" % (_ua_dec(_ua_away), _ua_dec(_ua_here), _ua_dec(_ua_never)))

_ua_list = os.path.join(_ua_dir, ".git", "house-rules", "waiting-on-you.json")
try:
    _ua_entries = json.load(open(_ua_list, encoding="utf-8"))
except (OSError, ValueError):
    _ua_entries = []
_ua_st = {e.get("session_id"): e.get("status") for e in _ua_entries}
_ua_scope = run_hook("scope", json.dumps({"session_id": "verify-ua-sub", "prompt": "back now"}),
                     env=env_in(_ua_dir))[1]
_ua_seen_file = os.path.join(tempfile.gettempdir(), "house-rules-last-seen-verify-ua-sub")
report("PASS" if _ua_st.get("verify-ua-sub") == "refused" and "verify-ua-away" not in _ua_st
       and "rm -rf build" in _ua_scope and not os.path.isfile(_ua_seen_file) else "FAIL",
       "guard: a subagent refusal goes on the waiting-on-you list and scope reports it; an idle-aj ask is not listed")
print("          statuses %r, scope reported it: %s" % (_ua_st, "rm -rf build" in _ua_scope))
if os.path.isfile(_ua_seen_file):
    os.remove(_ua_seen_file)

# --- guard's commit-time docs-tier reminder: real git fixtures, since this path itself uses -----
# git diff --cached, unlike the rest of guard which stays subprocess-free.
if shutil.which("git"):
    def _git(d, *args):
        subprocess.run(
            ["git", "-C", d] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True
        )

    def _docs_guard_repo(name, branch, files, staged):
        d = os.path.join(_FIXTURE_ROOT, name)
        os.makedirs(d)
        _git(d, "init", "-q")
        _git(d, "config", "user.email", "t@t.com")
        _git(d, "config", "user.name", "t")
        with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as f:
            f.write("x\n")
        _git(d, "add", "README.md")
        _git(d, "commit", "-q", "-m", "init")
        if branch != "main" and branch != "master":
            _git(d, "checkout", "-q", "-b", branch)
        for path, content in files.items():
            full = os.path.join(d, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(content)
        if staged:
            _git(d, "add", *staged)
        return d

    DOCSGUARD_CLAUDE_SOURCE_ONLY = _docs_guard_repo(
        "docsguard-claude-source-only", "claude/topic", {"a.py": "print(1)\n"}, ["a.py"]
    )
    DOCSGUARD_CLAUDE_SOURCE_AND_DOCS = _docs_guard_repo(
        "docsguard-claude-source-and-docs", "claude/topic",
        {"a.py": "print(1)\n", "docs/ProjectState.md": "state\n"}, ["a.py", "docs/ProjectState.md"],
    )
    DOCSGUARD_CLAUDE_CONFIG_ONLY = _docs_guard_repo(
        "docsguard-claude-config-only", "claude/topic", {"config.json": "{}\n"}, ["config.json"]
    )
    DOCSGUARD_MAIN_SOURCE_ONLY = _docs_guard_repo(
        "docsguard-main-source-only", "main", {"a.py": "print(1)\n"}, ["a.py"]
    )

    docsguard_cases = [
        (
            "a claude/ branch commit with a staged source file and nothing under docs/ gets a "
            "docs reminder, still allowed",
            DOCSGUARD_CLAUDE_SOURCE_ONLY, "allow", True,
        ),
        (
            "a claude/ branch commit with a staged source file AND a staged docs/ file gets no "
            "reminder",
            DOCSGUARD_CLAUDE_SOURCE_AND_DOCS, "allow", False,
        ),
        (
            "a claude/ branch commit with no staged source file (config only) gets no reminder",
            DOCSGUARD_CLAUDE_CONFIG_ONLY, "allow", False,
        ),
        (
            "a default-branch commit is refused before any docs reminder",
            DOCSGUARD_MAIN_SOURCE_ONLY, "deny", False,
        ),
    ]
    for title, repo, expect_decision, expect_reminder in docsguard_cases:
        code, out, err = run_hook("guard", payload_for('git commit -m "wip"'), env=env_in(repo))
        problems = []
        if code != 0:
            problems.append(f"exit {code}, must never be non-zero")
        if expect_decision == "allow":
            if '"permissionDecision":"ask"' in out:
                problems.append("guard asked, expected a silent/allow decision")
        elif '"permissionDecision":"deny"' not in out or "is the default branch" not in out:
            problems.append("guard did not refuse, expected it to (the default branch refuses a commit)")
        has_reminder = "documentation goes in tiers" in out.lower() or "Documentation goes in tiers" in out
        if expect_reminder and not has_reminder:
            problems.append("no docs-tier reminder in the output, expected one")
        if not expect_reminder and has_reminder:
            problems.append("a docs-tier reminder fired, expected none")
        if not problems:
            report("PASS", title)
            print(f"          {out[:200]}")
        else:
            report("FAIL", title)
            for p in problems:
                print(f"          {p}")

    # git missing/unusable: guard's decision must be UNCHANGED (still exempted-allow on a
    # claude/ branch commit), with a "could not tell" note replacing the reminder, not silence.
    _no_git_env = env_in(DOCSGUARD_CLAUDE_SOURCE_ONLY)
    _no_git_env["PATH"] = _FIXTURE_ROOT  # a directory with no git binary in it
    code, out, err = run_hook("guard", payload_for('git commit -m "wip"'), env=_no_git_env)
    if (
        code == 0
        and '"permissionDecision":"ask"' not in out
        and "not the default branch" in out
        and "could not tell" in out
    ):
        report("PASS", "a missing git binary leaves guard's own decision unchanged, and says so")
        print(f"          {out[:200]}")
    else:
        report("FAIL", "a missing git binary leaves guard's own decision unchanged, and says so")
        print(f"          exit {code}, out {out[:200]!r}")

    # A command naming another repo: guard already prompts (RULE_COMMIT); the docs check must
    # not try to resolve that other repo's staged files, and says it could not tell rather than
    # silently assuming either answer.
    code, out, err = run_hook(
        "guard",
        payload_for('git -C /some/other/repo commit -m "wip"'),
        env=env_in(DOCSGUARD_CLAUDE_SOURCE_ONLY),
    )
    # #291: refused with the rewrite named, before the docs check reads any other repo's staged files.
    if '"permissionDecision":"deny"' in out and "another repo" in out and "run it as plain `git ...`" in out:
        report("PASS", "a -C/--git-dir commit is refused naming the rewrite, not answered with another repo's files")
        print(f"          {out[:250]}")
    else:
        report("FAIL", "a -C/--git-dir commit is refused naming the rewrite, not answered with another repo's files")
        print(f"          out {out[:250]!r}")

    # --- what a commit will ACTUALLY include, not just what is already staged -----------------
    # doc-ref c79f docs/6-decisions/Decisions.md: guard fires before the command it judges runs, so a
    # docs-only-staged-right-now check misses an add-then-commit or an -a/-am commit entirely.
    DOCSGUARD_ADD_THEN_COMMIT_SOURCE = _docs_guard_repo(
        "docsguard-add-then-commit-source", "claude/topic", {"f.py": "print(1)\n"}, staged=[]
    )
    DOCSGUARD_ADD_THEN_COMMIT_WITH_DOCS = _docs_guard_repo(
        "docsguard-add-then-commit-with-docs", "claude/topic",
        {"f.py": "print(1)\n", "docs/ProjectState.md": "state\n"}, staged=[],
    )
    DOCSGUARD_ADD_DOT_WITH_DOCS = _docs_guard_repo(
        "docsguard-add-dot-with-docs", "claude/topic",
        {"f.py": "print(1)\n", "docs/ProjectState.md": "state\n"}, staged=[],
    )

    def _docs_guard_repo_with_tracked_change(name):
        # -am needs a file that is TRACKED and modified, not staged - a plain new file (never
        # committed) is not what -a stages.
        d = os.path.join(_FIXTURE_ROOT, name)
        os.makedirs(d)
        _git(d, "init", "-q")
        _git(d, "config", "user.email", "t@t.com")
        _git(d, "config", "user.name", "t")
        with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as f:
            f.write("x\n")
        _git(d, "add", "README.md")
        _git(d, "commit", "-q", "-m", "init")
        _git(d, "checkout", "-q", "-b", "claude/topic")
        with open(os.path.join(d, "tracked.py"), "w", encoding="utf-8") as f:
            f.write("print(1)\n")
        _git(d, "add", "tracked.py")
        _git(d, "commit", "-q", "-m", "add tracked")
        with open(os.path.join(d, "tracked.py"), "w", encoding="utf-8") as f:
            f.write("print(2)\n")
        return d

    DOCSGUARD_AM_SOURCE_ONLY = _docs_guard_repo_with_tracked_change("docsguard-am-source-only")
    DOCSGUARD_QUOTED_PATH = _docs_guard_repo(
        "docsguard-quoted-path", "claude/topic", {"my file.py": "print(1)\n"}, staged=[]
    )

    effective_cases = [
        (
            "git add f.py && git commit -m f",
            "add-then-commit of a new source file, nothing under docs/, gets the reminder",
            DOCSGUARD_ADD_THEN_COMMIT_SOURCE, True,
        ),
        (
            "git add f.py docs/ProjectState.md && git commit -m f",
            "add-then-commit that also adds a docs/ path gets no reminder",
            DOCSGUARD_ADD_THEN_COMMIT_WITH_DOCS, False,
        ),
        (
            "git add . && git commit -m f",
            "git add . with an untracked docs/ change present gets no reminder",
            DOCSGUARD_ADD_DOT_WITH_DOCS, False,
        ),
        (
            "git commit -am f",
            "-am against a tracked, modified source file with nothing under docs/ gets the reminder",
            DOCSGUARD_AM_SOURCE_ONLY, True,
        ),
        (
            'git add "my file.py" && git commit -m x',
            "a quoted add path with a space is tokenized as one argument (shlex), and gets the reminder",
            DOCSGUARD_QUOTED_PATH, True,
        ),
    ]
    for cmd, title, repo, expect_reminder in effective_cases:
        code, out, err = run_hook("guard", payload_for(cmd), env=env_in(repo))
        has_reminder = "documentation goes in tiers" in out.lower()
        if code == 0 and has_reminder == expect_reminder:
            report("PASS", title)
            print(f"          {out[:200]}")
        else:
            report("FAIL", title)
            print(f"          exit {code}, expected reminder={expect_reminder}, out {out[:250]!r}")

    # Unbalanced quotes in an add statement: shlex.split raises ValueError, which must read as
    # "could not tell" - never a guess, and never a change to guard's own decision.
    code, out, err = run_hook(
        "guard", payload_for('git add "unbalanced.py && git commit -m x'), env=env_in(DOCSGUARD_QUOTED_PATH)
    )
    if code == 0 and '"permissionDecision":"ask"' not in out and "not the default branch" in out and "could not tell" in out.lower():
        report("PASS", "an add statement with unbalanced quotes is a could-not-tell, not a guess")
        print(f"          {out[:200]}")
    else:
        report("FAIL", "an add statement with unbalanced quotes is a could-not-tell, not a guess")
        print(f"          exit {code}, out {out[:250]!r}")
else:
    report("SKIP", "guard's commit-time docs-tier reminder (real git fixtures)")
    print("          no git binary on PATH")

print()

# The branch is read from a file, never by running git. A subprocess here would sit on the
# critical path of every shell command, in the one handler that blocks when it fails.
_hook_src = read(SAFE_GIT)  # branch_ownership moved to the safe git part (#358)
_own = _hook_src[_hook_src.index("def branch_ownership") :]
_own = _own[: _own.index("\ndef ", 1)]
# Call syntax only, not prose. Why the docstring names rev-parse: docs/architecture.md, "Why `.git/HEAD` and not `git rev-parse --abbrev-ref HEAD`".
_shelling = [c for c in ("subprocess.", "os.popen(", "os.system(", "check_output") if c in _own]
if not _shelling:
    report("PASS", "branch ownership is read from .git/HEAD, never by shelling out to git")
    print("          guard blocks on failure, so it must not depend on a process that can hang")
else:
    report("FAIL", "branch ownership is read from .git/HEAD, never by shelling out to git")
    print(f"          branch_ownership() reached for: {', '.join(_shelling)}")

print()

# --- fail-closed: an internal error in guard must BLOCK, not shrug --------------------------
crash_snippet = (
    "import sys, hook\n"
    "def boom():\n"
    "    raise OSError('simulated stdin failure')\n"
    "hook.safe_git.read_payload = boom\n"  # #358: event_guard lives in the safe git part now
    "sys.exit(hook.main(['hook.py', 'guard']))\n"
)
proc = subprocess.run(
    [sys.executable, "-c", crash_snippet], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
)
code, out, err = proc.returncode, proc.stdout.decode("utf-8", "replace"), proc.stderr.decode(
    "utf-8", "replace"
)
if code == 2 and err.strip() and not out.strip():
    report("PASS", "guard that hits an internal error exits 2 (blocking) and explains itself on stderr")
    print(f"          said: {err.strip().splitlines()[0]}")
else:
    report("FAIL", "guard that hits an internal error exits 2 (blocking) and explains itself on stderr")
    print(f"          exit code was {code}; stdout={out!r} stderr={err!r}")

# --- the guard matches the command field, not the whole payload -----------------------------
desc_payload = json.dumps(
    {
        "session_id": "verify",
        "tool_name": "Bash",
        "tool_input": {
            "command": "npm test",
            "description": "check for uncommitted changes before we commit and push",
        },
    }
)
code, out, err, log = run_hook_log("guard", desc_payload, env=verbose_env())
if '"permissionDecision"' not in out and "`npm test`" in log:
    report("PASS", "a harmless command with a git-mentioning description does not prompt")
    print("          no prompt, and the trace names `npm test` - the command, not the description")
else:
    report("FAIL", "a harmless command with a git-mentioning description does not prompt")
    print(f"          got: {out!r}, log: {log!r}")

# --- the fallback tier: no command field must never mean "wave it through" ------------------
nocmd_payload = json.dumps(
    {"session_id": "verify", "tool_name": "PowerShell", "tool_input": {"script": "git commit -m wip"}}
)
code, out, err = run_hook("guard", nocmd_payload, env=env_in(REPO_THEIRS))
if '"permissionDecision":"deny"' in out and "is the default branch" in out:
    report("PASS", "a payload with no command field still gets checked (whole-payload fallback)")
    print("          fell back to the old behaviour rather than passing it unchecked")
else:
    report("FAIL", "a payload with no command field still gets checked (whole-payload fallback)")
    print(f"          got: {out}")

print()

# --- guardwrite: a Write that would replace an existing file's entire contents asks first ----
RULE_EDIT_IN_PLACE = "Edit in place; a full rewrite is a delete, not an edit"


def guardwrite_payload(file_path, content="new content\n"):
    return json.dumps(
        {
            "session_id": "verify",
            "tool_name": "Write",
            "tool_input": {"file_path": file_path, "content": content},
        }
    )


_gw_dir = tempfile.mkdtemp(prefix="house-rules-guardwrite-")
atexit.register(shutil.rmtree, _gw_dir, True)
_gw_existing = os.path.join(_gw_dir, "styles.css")
with open(_gw_existing, "w", encoding="utf-8") as f:
    f.write("body { color: red; }\n.header { margin: 0; }\n")
_gw_new = os.path.join(_gw_dir, "new-file.css")

code, out, err = run_hook("guardwrite", guardwrite_payload(_gw_existing))
if (
    '"permissionDecision":"deny"' in out
    and RULE_EDIT_IN_PLACE in out
    and os.path.basename(_gw_existing) in out
    and "2 existing line(s)" in out
    and "edit it in place with the Edit tool" in out
):
    report("PASS", "Write over a file I did not create is refused, naming the fix: edit it in place (#293)")
    print("          names the file, cites the rule, counts the discarded lines and gives the fix")
else:
    report("FAIL", "Write over a file I did not create is refused, naming the fix: edit it in place (#293)")
    print(f"          got: {out}")

code, out, err = run_hook("guardwrite", guardwrite_payload(_gw_new))
if '"permissionDecision"' not in out:
    report("PASS", "Write to a brand-new path does not ask - there is nothing to discard yet")
    print("          no prompt for a file that does not already exist")
else:
    report("FAIL", "Write to a brand-new path does not ask - there is nothing to discard yet")
    print(f"          got: {out}")

code, out, err = run_hook("guardwrite", "")
if code == 0 and '"permissionDecision"' not in out:
    report("PASS", "guardwrite with an empty payload does not crash or silently allow-by-default")
    print("          exits 0 with no permission decision, same contract as guard's empty case")
else:
    report("FAIL", "guardwrite with an empty payload does not crash or silently allow-by-default")
    print(f"          exit code {code}, got: {out}")

nofile_payload = json.dumps({"session_id": "verify", "tool_name": "Write", "tool_input": {"content": "x"}})
code, out, err = run_hook("guardwrite", nofile_payload)
if code == 0 and '"permissionDecision"' not in out:
    report("PASS", "guardwrite with no file_path field does not ask")
    print("          nothing to resolve on disk, so nothing to check")
else:
    report("FAIL", "guardwrite with no file_path field does not ask")
    print(f"          exit code {code}, got: {out}")

# fail-closed: an internal error in guardwrite must BLOCK, not shrug - same contract as guard,
# since this is also a PreToolUse hook that can stop a tool call from running.
crash_snippet_gw = (
    "import sys, hook\n"
    "def boom():\n"
    "    raise OSError('simulated stdin failure')\n"
    "hook.safe_git.read_payload = boom\n"  # #358: event_guardwrite lives in the safe git part now
    "sys.exit(hook.main(['hook.py', 'guardwrite']))\n"
)
proc = subprocess.run(
    [sys.executable, "-c", crash_snippet_gw], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
)
code, out, err = proc.returncode, proc.stdout.decode("utf-8", "replace"), proc.stderr.decode(
    "utf-8", "replace"
)
if code == 2 and err.strip() and not out.strip():
    report("PASS", "guardwrite that hits an internal error exits 2 (blocking) and explains itself on stderr")
    print(f"          said: {err.strip().splitlines()[0]}")
else:
    report("FAIL", "guardwrite that hits an internal error exits 2 (blocking) and explains itself on stderr")
    print(f"          exit code was {code}; stdout={out!r} stderr={err!r}")

# --- the commit rule draws the line at branch ownership, and records both reversals ----------
# It has now been rewritten twice for the same reason, so what is pinned here is the shape that
# survived: who owns the branch, not whether permission was granted for this change. The earlier
# "open pull request" wording gated on a state only reachable *after* the first commit, which is
# exactly the commit that protects a day's work.
missing = [
    ph
    for ph in [
        "On a branch I created",
        "On a branch the user authored",
        "I do not finish what the user started",
        "ephemeral container",
        "mis-drawn",
    ]
    if ph.lower() not in rules_text.lower()
]
if not missing:
    report("PASS", "the commit rule draws the line at branch ownership and records both reversals")
    print("          my branches: commit freely; theirs: mutate nothing; both losses written down")
else:
    report("FAIL", "the commit rule draws the line at branch ownership and records both reversals")
    print(f"          missing from house-rules.md: {'; '.join(missing)}")

# --- #628: the merged pretool gives what the old events gave, one by one --------------------------
def _old_events(payload, names, env=None):
    runs = [run_hook(n, payload, env=env) for n in names]
    return runs, [json.loads(o) if o.strip() else {} for _, o, _ in runs]


for _label, _path, _denied in (("normal call", _gw_new, False), ("call the guard denies", _gw_existing, True)):
    _pl = guardwrite_payload(_path)
    _runs, _objs = _old_events(_pl, ["guardwrite", "commitgate", "pagecheck"])
    _mcode, _mout, _merr = run_hook("pretool", _pl)
    _mobj = json.loads(_mout) if _mout.strip() else {}
    _msgs = " ".join(o["systemMessage"] for o in _objs if o.get("systemMessage"))
    _hso = _mobj.get("hookSpecificOutput", {})
    _old_reason = " ".join(o.get("hookSpecificOutput", {}).get("permissionDecisionReason", "") for o in _objs)
    _same = (_mcode == max(r[0] for r in _runs) and _mobj.get("systemMessage", "") == _msgs
             and _hso.get("permissionDecisionReason", "") == _old_reason.strip()
             and ("deny" if _denied else "") == _hso.get("permissionDecision", "")
             and "".join(r[2] for r in _runs) == _merr)
    report("PASS" if _same else "FAIL", "merged pretool for a Write matches guardwrite+commitgate+pagecheck run one by one: " + _label)
    if not _same:
        print(f"          merged: {_mcode} {_mout!r} {_merr!r}; old: {[(r[0], r[1][:200], r[2]) for r in _runs]}")

# a crash: guardwrite (fail closed) blocks, commitgate (fail open) is reported and the run goes on
_crash_tpl = (
    "import sys, hook\n"
    "def boom():\n"
    "    raise OSError('simulated crash')\n"
    "hook.EVENTS[%r] = boom\n"
    "sys.exit(hook.main(['hook.py', 'pretool']))\n"
)
for _victim, _want_block in (("guardwrite", True), ("commitgate", False)):
    _proc = subprocess.run([sys.executable, "-c", _crash_tpl % _victim], cwd=HERE, input=guardwrite_payload(_gw_new).encode(),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    _o, _e = _proc.stdout.decode("utf-8", "replace"), _proc.stderr.decode("utf-8", "replace")
    _ok = (_proc.returncode == 2 and not _o.strip()) if _want_block else (_proc.returncode == 0 and _victim in _o)
    _ok = _ok and _victim in _e and "simulated crash" in _e
    report("PASS" if _ok else "FAIL", "merged pretool: a crashing %s check %s" % (
        _victim, "blocks (exit 2, named on stderr)" if _want_block else "is reported on stderr and the run continues"))
    if not _ok:
        print(f"          exit {_proc.returncode}; stdout={_o!r} stderr={_e!r}")

# --- the guard cites rules that actually exist in the rules document -------------------------
# It cites a rule by its heading, and nothing checked that the heading was still there. Renaming
# "Never commit without asking" to "Never commit to `main` without asking" would have left the
# permission prompt naming a rule the user could not find - a silent drift in the one place the
# plugin speaks directly to them.
bucket_titles = re.findall(r'^\s*\("([^"]+)", GUARD_R\d+\),', read(SAFE_GIT), re.MULTILINE)
headings = [ln.lstrip("# ").strip() for ln in rules_text.split("\n") if ln.startswith("## ")]
orphans = [t for t in bucket_titles if t not in headings]
if bucket_titles and not orphans:
    report("PASS", "every rule the guard cites is a real heading in the rules document")
    print(f"          {len(bucket_titles)} bucket titles, all found in house-rules.md")
else:
    report("FAIL", "every rule the guard cites is a real heading in the rules document")
    for o in orphans:
        print(f"          guard cites {o!r}, which is not a heading in house-rules.md")
    if not bucket_titles:
        print("          no GUARD_BUCKETS titles were found at all - the pattern has drifted")
for event, payload, needle, why in trace_cases[:1]:  # guard
    code, out, err, log = run_hook_log(event, payload, env=verbose_env())
    if code == 0 and not out.strip() and needle in log:
        report("PASS", f"{event} traces its decision on {why}")
        print(f"          says what it looked at and what it concluded; names {needle!r}")
    else:
        report("FAIL", f"{event} traces its decision on {why}")
        print(f"          exit {code}, got: {out[:160]!r}")
for event, payload, needle, why in trace_cases[:1]:  # guard
    code, out, err = run_hook(event, payload, env=_dflt)
    if code == 0 and not out.strip():
        report("PASS", f"{event} is silent by default on {why}")
        print("          no-op decision, nothing emitted (HOUSE_RULES_TRACE unset)")
    else:
        report("FAIL", f"{event} is silent by default on {why}")
        print(f"          exit {code}, got: {out[:160]!r}")
    code, out, err, log = run_hook_log(event, payload, env=verbose_env())
    if code == 0 and needle in log and not out.strip():
        report("PASS", f"HOUSE_RULES_TRACE=verbose logs the {event} trace on {why}")
    else:
        report("FAIL", f"HOUSE_RULES_TRACE=verbose logs the {event} trace on {why}")
        print(f"          exit {code}, got: {out[:160]!r}, log: {log[:160]!r}")
for event, payload, needle in (
    ("guard", "", "guard: empty payload"),
    ("guardwrite", "", "guardwrite: empty payload"),
    ("guardwrite", json.dumps({"tool_input": {}}), "no file_path field"),
):
    code, out, err, log = run_hook_log(event, payload, env=_dflt)
    if code == 0 and needle in log and not out.strip():
        report("PASS", f"{event} still logs its 'could not tell' trace by default ({needle})")
    else:
        report("FAIL", f"{event} still logs its 'could not tell' trace by default ({needle})")
        print(f"          exit {code}, got: {out[:160]!r}")


_r = _commit_repo("claude/topic", committed=["a.py"], dirty=["a.py"])
_, out, _ = run_hook(
    "handover",
    stop_payload(transcript_path=_wrote_transcript("wrote-own", [os.path.join(_r, "a.py")]),
                 last_assistant_message="Changed a.py."),
    env=_project_env(_r),
)
_ctx = _stop_context(out)
commit_case(
    "Stop: a file this turn wrote, still uncommitted on a claude/ branch, gets 'commit it now, scoped'",
    "commit on your own branch" in _ctx and "a.py" in _ctx and "`claude/topic`" in _ctx and "git commit -- <paths>" in _ctx,
    "context: %r" % _ctx[:160],
)

_r = _commit_repo("main", committed=["a.py"], dirty=["a.py"])
_, out, _ = run_hook(
    "handover",
    stop_payload(transcript_path=_wrote_transcript("wrote-main", [os.path.join(_r, "a.py")]),
                 last_assistant_message="Changed a.py."),
    env=_project_env(_r),
)
_ctx = _stop_context(out)
commit_case(
    "Stop: the same on the user's main says to branch off to AjsAgent/<topic> first",
    "not an AjsAgent/ (or claude/) branch" in _ctx and "branch off first" in _ctx and "git switch -c AjsAgent/<topic>" in _ctx,
    "context: %r" % _ctx[:160],
)

_r = _commit_repo("main", committed=["a.py"])
_, out, _ = run_hook(
    "handover",
    stop_payload(transcript_path=_wrote_transcript("wrote-committed", [os.path.join(_r, "a.py")]),
                 last_assistant_message="Changed and committed a.py."),
    env=_project_env(_r),
)
commit_case(
    "Stop: a file this turn wrote that is already committed stays silent",
    out.strip() == "",
    "stdout: %r" % out[:120],
)

_r = _commit_repo("main", committed=["a.py", "theirs.py"], dirty=["theirs.py"])
_, out, _ = run_hook(
    "handover",
    stop_payload(transcript_path=_wrote_transcript("wrote-not-theirs", [os.path.join(_r, "a.py")]),
                 last_assistant_message="Changed a.py."),
    env=_project_env(_r),
)
commit_case(
    "Stop: the user's own uncommitted edit, which this turn never wrote, never trips the check",
    out.strip() == "",
    "stdout: %r" % out[:120],
)

_r = _commit_repo("main", committed=["a.py"], dirty=["a.py"])
_, out, _ = run_hook(
    "handover",
    stop_payload(transcript_path=_wrote_transcript("wrote-toggle", [os.path.join(_r, "a.py")]),
                 last_assistant_message="Changed a.py."),
    env=_project_env(_r, HOUSE_RULES_COMMIT_CHECK="off"),
)
commit_case(
    "Stop: HOUSE_RULES_COMMIT_CHECK=off switches the commit check off",
    out.strip() == "",
    "stdout: %r" % out[:120],
)

_nogit = tempfile.mkdtemp(prefix="house-rules-nogit-", dir=_FIXTURE_ROOT)
_, out, _ = run_hook(
    "handover",
    stop_payload(transcript_path=_wrote_transcript("wrote-nogit", [os.path.join(_nogit, "a.py")]),
                 last_assistant_message="Changed a.py."),
    env=_project_env(_nogit),
)
commit_case(
    "Stop: outside a git repo the commit check says it could not tell, and never blocks",
    "commit check could not tell" in out and '"decision"' not in out and '"additionalContext"' not in out,
    "stdout: %r" % out[:160],
)


_r = _commit_repo("main", committed=["a.py"], dirty=["a.py"])
out = _nudge(_r, "a.py")
commit_case(
    "branchnudge: the first uncommitted change on a non-claude/ branch says to branch off now",
    "branch off now" in out and "`main`" in out and '"PostToolUse"' in out and '"permissionDecision"' not in out,
    "stdout: %r" % out[:160],
)
_r = _commit_repo("main", committed=["a.py", "b.py"], dirty=["a.py", "b.py"])
out = _nudge(_r, "b.py")
commit_case(
    "branchnudge: a second uncommitted change is not the first, so it stays quiet",
    "branch off now" not in out,
    "stdout: %r" % out[:160],
)
_r = _commit_repo("claude/topic", committed=["a.py"], dirty=["a.py"])
out = _nudge(_r, "a.py")
commit_case(
    "branchnudge: on a claude/ branch there is nothing to nudge",
    "branch off now" not in out,
    "stdout: %r" % out[:160],
)
for _br, _owned in (("AjsAgent/x", True), ("claude/x", True), ("main", False), ("feature/x", False)):
    _r = _commit_repo(_br, committed=["a.py"], dirty=["a.py"])
    out = _nudge(_r, "a.py")
    commit_case(
        "branchnudge: `%s` is %s" % (_br, "owned (AjsAgent/ and claude/ both count), no nudge" if _owned
                                     else "not owned, so it nudges"),
        ("branch off now" not in out) == _owned,
        "stdout: %r" % out[:160],
    )
_r = _commit_repo("main", committed=["a.py"], dirty=["a.py"])
out = _nudge(_r, "a.py", HOUSE_RULES_COMMIT_CHECK="off")
commit_case(
    "branchnudge: HOUSE_RULES_COMMIT_CHECK=off switches it off",
    out.strip() == "",
    "stdout: %r" % out[:160],
)
commit_case(
    "branchnudge is wired to PostToolUse Write|Edit in hooks.json",
    all("branchnudge" in merged_wiring("Post", t)[0] for t in ("Write", "Edit")) and "branchnudge" not in merged_wiring("Post", "Bash")[0],
    "hooks.json posttool entry and POST_CHECKS (#628)",
)


_cc_cmd = 'gh pr create --title T --body "Refs #1"'
_cc_url = "https://github.com/o/r/pull/7"
out = _creditcheck(_cc_cmd, _cc_url + "\n", lambda p: ("Done.\n\nGenerated with [Claude Code](https://claude.ai/code)", None))
commit_case("creditcheck: a body with a Claude credit gets the warning",
            "added a Claude credit to " + _cc_url in out and "say so in your reply" in out, "stdout: %r" % out[:200])
out = _creditcheck(_cc_cmd, _cc_url + "\n", lambda p: ("Done.\n\nOpened by Edens Agent", None))
commit_case("creditcheck: a clean body gets the clean line",
            "read back " + _cc_url + "; no Claude credit on it." in out, "stdout: %r" % out[:200])
out = _creditcheck(_cc_cmd, _cc_url + "\n", lambda p: (None, "gh timed out after 10 seconds"))
commit_case("creditcheck: a failed fetch says it could not read back",
            "could not read back " + _cc_url in out and "unknown" in out, "stdout: %r" % out[:200])
out = _creditcheck(_cc_cmd, "nothing useful\n", lambda p: ("", None))
commit_case("creditcheck: no address in the output says it could not read back",
            "could not read back" in out and "unknown" in out, "stdout: %r" % out[:200])
out = _creditcheck("ls", "a b\n", lambda p: ("", None))
commit_case("creditcheck: a non-matching command prints nothing", out.strip() == "", "stdout: %r" % out[:200])
out = _creditcheck(_cc_cmd, _cc_url + "\n", lambda p: ("", None), off=True)
commit_case("creditcheck: HOUSE_RULES_ATTRIBUTION=off prints nothing", out.strip() == "", "stdout: %r" % out[:200])
commit_case(
    "creditcheck is wired to PostToolUse Bash with a 15 second timeout in hooks.json",
    "creditcheck" in merged_wiring("Post", "Bash")[0] and merged_wiring("Post", "Bash")[1] == 15
    and "creditcheck" not in merged_wiring("Post", "Write")[0],
    "hooks.json posttool entry and POST_CHECKS (#628)",
)

# -- #176: cloud sessions move off claude/<name> onto AjsAgent/<name> ---------------------------------
def _ab_repo(branch, extra_branch=None):
    d = tempfile.mkdtemp(prefix="hr-ab-", dir=_FIXTURE_ROOT)
    g = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(g + ["init", "-q", "-b", branch], cwd=d, check=True)
    subprocess.run(g + ["commit", "-q", "--allow-empty", "-m", "x"], cwd=d, check=True)
    if extra_branch:
        subprocess.run(["git", "branch", extra_branch], cwd=d, check=True)
    return d


def _ab_out(d, remote=True, **extra):
    e = env_in(d, HOUSE_RULES_ENV_FILE=EXAMPLE_ENV, **extra)
    e.pop("CLAUDE_CODE_REMOTE", None)
    if remote:
        e["CLAUDE_CODE_REMOTE"] = "true"
    e.pop("HOUSE_RULES_AGENT_BRANCH", None)
    e.update(extra)
    return run_hook("profile", "", env=e)[1]


_ab1 = _ab_out(_ab_repo("claude/foo"))
_ab2 = _ab_out(_ab_repo("claude/foo", "AjsAgent/foo"))
_ab3, _ab4 = _ab_out(_ab_repo("AjsAgent/foo")), _ab_out(_ab_repo("main"))
_ab5 = _ab_out(_ab_repo("claude/foo"), remote=False)
_ab6 = _ab_out(_ab_repo("claude/foo"), HOUSE_RULES_AGENT_BRANCH="off")
_ab7 = _ab_out(tempfile.mkdtemp(prefix="hr-ab-nogit-", dir=_FIXTURE_ROOT))
commit_case(
    "agent-branch: claude/foo is told to git switch -c AjsAgent/foo, with aj's standing permission",
    "git switch -c AjsAgent/foo" in _ab1 and "git push -u origin AjsAgent/foo" in _ab1 and "standing permission" in _ab1,
    "out %r" % _ab1[-420:],
)
commit_case(
    "agent-branch: an existing AjsAgent/foo gets git switch AjsAgent/foo, no -c",
    "git switch AjsAgent/foo" in _ab2 and "switch -c" not in _ab2,
    "out %r" % _ab2[-200:],
)
commit_case(
    "agent-branch: AjsAgent/foo, main, a local session, and the kill switch add no switch text",
    all("git switch" not in o for o in (_ab3, _ab4, _ab5, _ab6)),
    "hit idx %s" % [i for i, o in enumerate((_ab3, _ab4, _ab5, _ab6)) if "git switch" in o],
)
commit_case(
    "agent-branch: outside a git repo it does not crash and says the branch was not read",
    "AjsAgent branch check: branch not read" in _ab7 and "git switch" not in _ab7,
    "out %r" % _ab7[-200:],
)

# -- #133: credit Edens Agent, never Claude -------------------------------------------------------------
_att_trailer = "git commit -m \"$(cat <<'EOF'\nfix: thing\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nEOF\n)\""
_att_gen = "git commit -m \"feat: x\n\nGenerated with [Claude Code](https://claude.com/claude-code)\""
_att_ok = "git commit -m \"$(cat <<'EOF'\nfix: thing\n\nCommitted by Edens Agent\nEOF\n)\""
_att_word = "git commit -m \"docs: rename the Claude setting\""
_oa1, _oa2, _oa3, _oa4 = _iss_guard(_att_trailer), _iss_guard(_att_gen), _iss_guard(_att_ok), _iss_guard(_att_word)
commit_case(
    "attribution: a commit crediting Claude (co-author trailer or Generated-with line) is refused, naming the replacement",
    _iss_decision(_oa1) == "deny" and _iss_decision(_oa2) == "deny"
    and "Committed by Edens Agent" in _iss_reason(_oa1) and "no email" in _iss_reason(_oa1),
    "out %r | %r" % (_oa1[:140], _oa2[:100]),
)
_ota3 = _iss_decision(_oa3) != "deny" or "credit Edens Agent" not in _iss_reason(_oa3)
commit_case(
    "attribution: crediting Edens Agent with no email passes, and a subject that merely mentions Claude passes",
    "credit Edens Agent" not in _oa3 and "credit Edens Agent" not in _oa4,
    "out %r | %r" % (_oa3[:100], _oa4[:100]),
)
_opr1 = _iss_guard('gh pr create --title T --body "Refs #5\n\nGenerated with [Claude Code](https://claude.com/claude-code)"')
_opr2 = _iss_guard('gh pr create --title T --body "Refs #5\n\nOpened by AJ\'s agent"')
_opr3 = _iss_guard('gh pr create --title T --body "Refs #5\n\nhttps://claude' + '.ai/code/session_abc"')
commit_case(
    "attribution: a pull request body crediting Claude or linking a Claude session is refused; crediting Edens Agent passes",
    _iss_decision(_opr1) == "deny" and "credit Edens Agent" in _iss_reason(_opr1)
    and _iss_decision(_opr3) == "deny" and "credit Edens Agent" not in _opr2 and _opr2.strip() == "",
    "out %r | %r | %r" % (_opr1[:90], _opr2[:60], _opr3[:90]),
)
# #189: every form from the issue's table, the quoted -c ones included, is refused.
_att_body = ' -m "fix\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"'
_att_heredoc = " -F - <<'EOF'\nfix\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nEOF"
_att_forms = [
    "git commit" + _att_body,
    "git -c user.name=x commit" + _att_body,
    "git -c user.name=aj -c user.email=a@b commit" + _att_heredoc,
    "git -c user.name=\"Edens Agent\" commit" + _att_body,
    "git -c user.name=\"Edens Agent\" -c user.email=a@b commit -q" + _att_heredoc,
    "git -c 'user.name=aj s agent' commit" + _att_body,
]
_att_missed = [f for f in _att_forms if _iss_decision(_iss_guard(f)) != "deny"]
commit_case(
    "attribution: a Claude trailer is refused however -c sets the author, quoted values with spaces included",
    not _att_missed,
    "allowed %r" % _att_missed,
)
_oc1 = _iss_guard('gh issue comment 5 --body "Co-Authored-By: Claude <x>"')
_off = _iss_guard(_att_trailer, HOUSE_RULES_ATTRIBUTION="off")
commit_case(
    "attribution: an issue comment crediting Claude is refused, and HOUSE_RULES_ATTRIBUTION=off disables the check",
    _iss_decision(_oc1) == "deny" and "credit Edens Agent" not in _off,
    "out %r | off %r" % (_oc1[:90], _off[:80]),
)
# -- #316: the credit check also covers gh api and curl writes to GitHub ---------------------------------
_a316_bad = "Co-Authored-By: Claude <noreply@anthropic.com>"
_a316_dir = tempfile.mkdtemp()
_a316_bf = os.path.join(_a316_dir, "bad.txt").replace("\\", "/")
_a316_cf = os.path.join(_a316_dir, "clean.txt").replace("\\", "/")
_a316_bj = os.path.join(_a316_dir, "bad.json").replace("\\", "/")
_a316_cj = os.path.join(_a316_dir, "clean.json").replace("\\", "/")
for _p, _t in ((_a316_bf, _a316_bad), (_a316_cf, "Opened by Edens Agent"),
               (_a316_bj, json.dumps({"body": _a316_bad})), (_a316_cj, json.dumps({"body": "Opened by Edens Agent"}))):
    with open(_p, "w", encoding="utf-8") as _f:
        _f.write(_t)
_a316_routes = lambda b, fb, fj: [
    "gh api repos/o/r/pulls -f title=t -f body=\"%s\"" % b,
    "gh api repos/o/r/issues -f title=t -f body=\"%s\"" % b,
    "gh api -X PATCH repos/o/r/issues/5 -f body=\"%s\"" % b,
    "gh api repos/o/r/issues/5/comments -F body=@%s" % fb,
    "gh api repos/o/r/pulls --input %s" % fj,
    "curl -X POST https://api.github.com/repos/o/r/pulls -d '{\"body\":\"%s\"}'" % b,
]
_a316_missed = [c for c in _a316_routes(_a316_bad, _a316_bf, _a316_bj) if _iss_decision(_iss_guard(c)) != "deny"]
_a316_false = [c for c in _a316_routes("Opened by Edens Agent", _a316_cf, _a316_cj) if _iss_decision(_iss_guard(c)) == "deny"]
_a316_get = _iss_guard("gh api repos/o/r/pulls/5")
commit_case(
    "attribution: gh api and curl writes crediting Claude are refused on every route; clean bodies and a plain GET pass",
    not _a316_missed and not _a316_false and _iss_decision(_a316_get) != "deny",
    "allowed %r | wrongly refused %r | get %r" % (_a316_missed, _a316_false, _a316_get[:80]),
)
# -- #317: the footer GitHub appends is recognised ------------------------------------------------------
_a317_foot = "Summary\n\n_Generated by [Claude Code](https://claude" + ".ai/code)_\n"
_a317_tf = os.path.join(_a316_dir, "foot.txt").replace("\\", "/")
_a317_jf = os.path.join(_a316_dir, "foot.json").replace("\\", "/")
_a317_pf = os.path.join(_a316_dir, "prose.txt").replace("\\", "/")
for _p, _t in ((_a317_tf, _a317_foot), (_a317_jf, json.dumps({"body": _a317_foot})),
               (_a317_pf, "Refs #5\n\nThis was reviewed with Claude in mind")):
    with open(_p, "w", encoding="utf-8") as _f:
        _f.write(_t)
_a317_pr = _iss_guard("gh pr create --title t --body-file %s" % _a317_tf)
_a317_api = _iss_guard("gh api repos/o/r/pulls --input %s" % _a317_jf)
_a317_prose = _iss_guard("gh pr create --title t --body-file %s" % _a317_pf)
commit_case(
    "attribution: the platform-appended footer is refused via gh pr create and gh api --input; prose mentioning Claude passes",
    _iss_decision(_a317_pr) == "deny" and _iss_decision(_a317_api) == "deny" and _iss_decision(_a317_prose) != "deny",
    "pr %r | api %r | prose %r" % (_a317_pr[:80], _a317_api[:80], _a317_prose[:200]),
)

# -- #178: the same credit check on GitHub MCP writes ---------------------------------------------------
def _gg(tool, env_extra=None, **tool_input):
    e = dict(os.environ)
    e.pop("HOUSE_RULES_ATTRIBUTION", None)
    e.update(env_extra or {})
    pl = json.dumps({"session_id": "verify", "tool_name": tool, "tool_input": tool_input})
    return run_hook("guardgithub", pl, env=e)[1]


def _ggd(out):
    try:
        return json.loads(out)["hookSpecificOutput"]["permissionDecision"]
    except (ValueError, KeyError, TypeError):
        return "allow"


_gh = "mcp__github__"
_g1 = _gg(_gh + "create_pull_request", title="T", head="AjsAgent/x", body="Refs #5\n\nGenerated with [Claude Code](https://claude.com/claude-code)")
_g2 = _gg(_gh + "create_pull_request", title="T", head="AjsAgent/x", body="Refs #5\n\nOpened by Edens Agent")
commit_case(
    "guardgithub: a pull request body crediting Claude is denied; crediting Edens Agent is allowed",
    _ggd(_g1) == "deny" and "pull request or issue text" in _g1 and _ggd(_g2) == "allow",
    "out %r | %r" % (_g1[:120], _g2[:80]),
)
_gc1 = _gg(_gh + "create_pull_request", title="T", head="AjsAgent/x", body="Closes #5")
_gc2 = _gg(_gh + "update_pull_request", title="T", body="This fixes #5 for good")
_gc3 = _gg(_gh + "create_pull_request", title="T", head="AjsAgent/x", body="Refs #5")
commit_case(
    "guardgithub: a closing word in a pull request body (create or update) is denied; Refs #N is allowed (lane B request 1)",
    _ggd(_gc1) == "deny" and _ggd(_gc2) == "deny" and "Refs #N" in _gc1 and _ggd(_gc3) == "allow",
    "out %r | %r | %r" % (_gc1[:80], _gc2[:80], _gc3[:80]),
)
_g3 = _gg(_gh + "issue_write", method="create", title="T", body="x\n\nCo-Authored-By: Claude <a@b>")
_g4 = _gg(_gh + "push_files", branch="AjsAgent/x", message="fix\n\nClaude-Session: https://x", files=[{"path": "a", "content": "x"}])
_g5 = _gg(_gh + "push_files", branch="AjsAgent/x", message="fix\n\nCommitted by Edens Agent",
          files=[{"path": "a", "content": "Co-Authored-By: Claude <noreply@anthropic.com>"}])
commit_case(
    "guardgithub: an issue trailer and a push_files commit message are denied; file content naming the patterns is not scanned",
    _ggd(_g3) == "deny" and _ggd(_g4) == "deny" and "commit message" in _g4 and _ggd(_g5) == "allow",
    "out %r | %r | %r" % (_g3[:80], _g4[:80], _g5[:80]),
)
_g6 = _gg(_gh + "create_branch", branch="claude/x")
_g7 = _gg(_gh + "create_branch", branch="AjsAgent/x")
_g8 = _gg(_gh + "create_pull_request", title="T", head="claude/x", body="Opened by Edens Agent")
_g9 = _gg(_gh + "push_files", branch="claude/x", message="fix\n\nCommitted by Edens Agent", files=[])
commit_case(
    "guardgithub: a new claude/ branch (create_branch, PR head) is denied naming AjsAgent/; AjsAgent/ and a push to an existing claude/ branch are allowed",
    _ggd(_g6) == "deny" and "AjsAgent/<topic>" in _g6 and _ggd(_g7) == "allow"
    and _ggd(_g8) == "deny" and _ggd(_g9) == "allow",
    "out %r | %r | %r | %r" % (_g6[:60], _g7[:40], _g8[:60], _g9[:40]),
)
_g10 = _gg("mcp__GitHub__create_pull_request", title="T", head="AjsAgent/x", body="Generated with [Claude Code]")
_g11 = _gg("mcp__GitHub__create_branch", branch="claude/x")
_g12 = _gg(_gh + "create_branch", {"HOUSE_RULES_ATTRIBUTION": "off"}, branch="claude/x")
commit_case(
    "guardgithub: the mcp__GitHub__ prefix is checked the same way, and HOUSE_RULES_ATTRIBUTION=off allows",
    _ggd(_g10) == "deny" and _ggd(_g11) == "deny" and _ggd(_g12) == "allow",
    "out %r | %r | off %r" % (_g10[:60], _g11[:60], _g12[:60]),
)
_g13 = _gg(_gh + "push_files", branch="main", message="fix\n\nCommitted by Edens Agent", files=[])
_g14 = _gg(_gh + "create_or_update_file", branch="master", message="fix", path="a", content="x")
_g15 = _gg(_gh + "create_or_update_file", branch="AjsAgent/x", message="fix", path="a", content="x")
commit_case(
    "guardgithub: a file write straight to main or master is refused; one to another branch is allowed",
    _ggd(_g13) == "deny" and "is the default branch" in _g13 and _ggd(_g14) == "deny" and _ggd(_g15) == "allow",
    "out %r | %r | %r" % (_g13[:80], _g14[:60], _g15[:40]),
)
# -- #405: no claude.ai session, artifact or share link reaches git -------------------------------------
# Every link here is built from parts, so this file never carries one and the guard passes its own commit.
_l405_host = "https://claude" + ".ai/"
_l405_art, _l405_share = _l405_host + "artifact/abc123XYZ", _l405_host + "share/1f2e-3d4c"
_g405a = _gg(_gh + "create_pull_request", title="T", head="AjsAgent/x", body="Refs #5\n\n" + _l405_art)
_g405b = _gg(_gh + "push_files", branch="AjsAgent/x", message="docs: page\n\nCommitted by Edens Agent",
             files=[{"path": "docs/a.md", "content": "x\nsee " + _l405_share + "\n"}])
_g405c = _gg(_gh + "create_or_update_file", branch="AjsAgent/x", message="docs", path="b.md",
             content="names claude" + ".ai/code in prose")
commit_case(
    "guardgithub: an artifact link in a PR body and a share link in a pushed file are denied; prose naming claude.ai/code is allowed",
    _ggd(_g405a) == "deny" and _ggd(_g405b) == "deny" and "docs/a.md line 2" in _g405b and _ggd(_g405c) == "allow",
    "pr %r | push %r | prose %r" % (_g405a[:80], _g405b[:160], _g405c[:80]),
)
_hj = json.load(open(os.path.join(HERE, "..", "hooks", "hooks.json"), encoding="utf-8"))
_gm = [m for m, n in _merged_hook[0].PRE_CHECKS if n == "guardgithub"] if merged_wiring("Pre", "Bash") else []
_names = ["create_pull_request", "update_pull_request", "issue_write", "add_issue_comment",
          "update_issue_comment", "add_reply_to_pull_request_comment", "add_comment_to_pending_review",
          "pull_request_review_write", "push_files", "create_or_update_file", "create_branch"]
commit_case(
    "guardgithub: the hooks.json matcher fully matches every GitHub write tool under both prefixes, and not a read tool",
    len(_gm) == 1 and all(re.fullmatch(_gm[0], p + n) for p in ("mcp__github__", "mcp__GitHub__") for n in _names)
    and all("guardgithub" in merged_wiring("Pre", p + n)[0] for p in ("mcp__github__", "mcp__GitHub__") for n in _names)
    and not re.fullmatch(_gm[0], "mcp__github__issue_read") and not re.fullmatch(_gm[0], "mcp__GitHub__get_file_contents")
    and not merged_wiring("Pre", "mcp__github__issue_read")[0],
    "matchers %r" % (_gm,),
)
# -- #405: no claude.ai session, artifact or share link reaches git (links defined above) ----------------
_l405_msg = _iss_guard('git commit -m "docs: QA page\n\nSee %s"' % _l405_art)
_l405_pr = _iss_guard('gh pr create --title T --body "Refs #5\n\n%s"' % _l405_share)
_l405_d = _iss_repo()
_as_git(_l405_d, "switch", "-q", "-c", "AjsAgent/links")  # off main, so only the link check can refuse
_as_write(_l405_d, "page.html", "<p>one</p>\n<a href=\"%s\">QA</a>\n" % _l405_art)
_as_git(_l405_d, "add", "page.html")
_l405_staged = _iss_guard('git commit -m "docs: QA page"', _l405_d)
_as_git(_l405_d, "reset", "-q")
_l405_addcmd = _iss_guard('git add -A && git commit -m "docs: QA page"', _l405_d)
_as_write(_l405_d, "page.html", "<p>one</p>\n<p>The doc names claude" + ".ai/code as prose.</p>\n")
_as_git(_l405_d, "add", "page.html")
_l405_clean = _iss_guard('git commit -m "docs: QA page"', _l405_d)
_l405_off = _iss_guard('git commit -m "docs: QA page\n\n%s"' % _l405_art, HOUSE_RULES_ATTRIBUTION="off")
commit_case(
    "links: a commit message with an artifact link and a pull request body with a share link are refused",
    _iss_decision(_l405_msg) == "deny" and "credit Edens Agent" in _iss_reason(_l405_msg)
    and _iss_decision(_l405_pr) == "deny",
    "msg %r | pr %r" % (_l405_msg[:120], _l405_pr[:120]),
)
commit_case(
    "links: a staged file line with an artifact link is refused, naming the file and line; so is one a git add in the same command would stage",
    _iss_decision(_l405_staged) == "deny" and "page.html line 2" in _iss_reason(_l405_staged)
    and "Take the link out" in _iss_reason(_l405_staged)
    and _iss_decision(_l405_addcmd) == "deny" and "page.html line 2" in _iss_reason(_l405_addcmd),
    "staged %r | add %r" % (_iss_reason(_l405_staged)[:160], _iss_reason(_l405_addcmd)[:160]),
)
commit_case(
    "links: an unrelated commit (prose naming claude.ai/code, no link) passes, and HOUSE_RULES_ATTRIBUTION=off disables the check",
    _iss_decision(_l405_clean) != "deny" and "no published links" not in _l405_clean
    and "credit Edens Agent" not in _l405_off and "no published links" not in _l405_off,
    "clean %r | off %r" % (_l405_clean[:160], _l405_off[:120]),
)
_opw = _iss_call("guard", _iss_payload("PreToolUse", "PowerShell", _dp, command=_att_trailer), _dp)[1]
commit_case(
    "attribution: the same refusal applies through the PowerShell tool",
    _iss_decision(_opw) == "deny" and "credit Edens Agent" in _iss_reason(_opw),
    "out %r" % _opw[:140],
)


def _au_profile(d, remote=True, **extra):
    return _ab_out(d, remote=remote, **extra)


# #478 (U7): the old behaviour (text telling the agent to run the fix) is replaced by the hook setting the
# repo-local identity itself, so the kill-switch and local cases run first, while _au_bad is still Claude.
_ap2, _ap3 = _au_profile(_au_good), _au_profile(_au_bad, remote=False)
_ap4 = _au_profile(_au_bad, HOUSE_RULES_ATTRIBUTION="off")
_ap1 = _au_profile(_au_bad)
_ap1_name = subprocess.run(["git", "-C", _au_bad, "config", "user.name"], capture_output=True, text=True).stdout.strip()
commit_case(
    "author: a remote profile with a Claude identity sets the repo-local identity and says so; good identity, local session and kill switch add nothing",
    "the hook set this repo's identity to Edens Agent" in _ap1 and _ap1_name == "Edens Agent"
    and all("Git identity" not in o for o in (_ap2, _ap3, _ap4)),
    "out %r name %r" % (_ap1[-260:], _ap1_name),
)
# -- #681: a new package manifest name needs a free-first decide row; a version bump does not -----------
_dep_d = _iss_repo()
_as_git(_dep_d, "switch", "-q", "-c", "AjsAgent/deps")
_as_write(_dep_d, "package.json", '{\n  "dependencies": {\n    "left-pad": "1.0.0"\n  }\n}\n')
_as_git(_dep_d, "add", "package.json")
_as_git(_dep_d, "commit", "-q", "-m", "deps")
os.makedirs(os.path.join(_dep_d, ".claude"))
_as_write(_dep_d, os.path.join(".claude", "house-rules-loop.json"), json.dumps({"feature": "Dep Demo", "stage": "build"}))
os.makedirs(os.path.join(_dep_d, "docs", "qa", "dep-demo"))
_as_write(_dep_d, os.path.join("docs", "qa", "dep-demo", "ledger.md"), "## Choices\n\n| # | Step | Choice made |\n|---|---|---|\n| K1 | 1 | use a thing |\n")
_as_write(_dep_d, "package.json", '{\n  "dependencies": {\n    "left-pad": "1.1.0"\n  }\n}\n')
_as_git(_dep_d, "add", "package.json")
_dep_bump = _iss_call("guard", dict(_iss_payload("PreToolUse", "Bash", _dep_d, command='git commit -m "chore: bump"'), session_id="dep-a-%d" % os.getpid()), _dep_d)[1]
_as_write(_dep_d, "package.json", '{\n  "dependencies": {\n    "left-pad": "1.1.0",\n    "chalk": "5.0.0"\n  }\n}\n')
_as_git(_dep_d, "add", "package.json")
_dep_pl = _iss_payload("PreToolUse", "Bash", _dep_d, command='git commit -m "feat: chalk"')
_dep_pl["session_id"] = "dep-b-%d" % os.getpid()
_dep_first = _iss_call("guard", _dep_pl, _dep_d)[1]
_dep_again = _iss_call("guard", _dep_pl, _dep_d)[1]
commit_case(
    "dependency: a new manifest name with no free-first decide row is refused once, and the refusal names ledger_note.py decide",
    _iss_decision(_dep_first) == "deny" and "`chalk`" in _iss_reason(_dep_first) and "ledger_note.py decide" in _iss_reason(_dep_first)
    and _iss_decision(_dep_again) != "deny",
    "first %r | again %r" % (_dep_first[:200], _dep_again[:120]),
)
commit_case(
    "dependency: a version bump of an existing manifest name passes",
    _iss_decision(_dep_bump) != "deny" and "open source first" not in _dep_bump,
    "out %r" % _dep_bump[:200],
)
for _restatement in [RESTATEMENTS[_i] for _i in (1, 2)]:  # safe git
    _source_text = _restatement.source()
    if _restatement.case_sensitive:
        _in_rules = lambda p: p in rules_text
        _in_source = lambda p: p in _source_text
    else:
        _in_rules = lambda p: p.lower() in rules_text.lower()
        _in_source = lambda p: p.lower() in _source_text.lower()
    _missing_rules = [p for p in _restatement.phrases if not _in_rules(p)]
    _missing_source = [
        p for p in list(_restatement.phrases) + list(_restatement.emitted_only) if not _in_source(p)
    ]
    if not _missing_rules and not _missing_source:
        report("PASS", f"{_restatement.name} matches the rules document, both ways")
        print("          every phrase appears in house-rules.md AND in what it emits")
    else:
        report("FAIL", f"{_restatement.name} matches the rules document, both ways")
        if _missing_rules:
            print(f"          missing from house-rules.md: {'; '.join(_missing_rules)}")
        if _missing_source:
            print(f"          missing from the emitted restatement: {'; '.join(_missing_source)}")

# --- the "What trips the guard" README table matches GUARD_R3/GUARD_R4's actual git verbs -----
# Why this tokenizes the table instead of hand-copying the verb list, and the incident that
# made it necessary: docs/4-systems/verify-suites.md, Invariants ("The guarded-verb list is
# never hand-copied into a doc").
GUARDED_GIT_VERBS = [
    "push", "commit", "reset", "revert", "clean", "rebase", "merge",
    "filter-branch", "cherry-pick", "am", "apply", "checkout", "restore", "stash",
]
NAVIGATIONAL_GIT_VERBS = ["add", "switch", "branch", "tag", "remote", "submodule"]

guarddrift = []
_guard_table_absent = absent_repo_files(readme_rel)
if _guard_table_absent:
    skip_repo_check(
        "the 'What trips the guard' table matches GUARD_R3/GUARD_R4's actual git verbs",
        _guard_table_absent,
    )
else:
    readme_text_guard = read(readme_path)
    table_match = re.search(r"### What trips the guard\n\n(?:\|.*\n)+", readme_text_guard)
    if not table_match:
        guarddrift.append("no 'What trips the guard' table found under that heading")
    else:
        table_tokens = set()
        for span in re.findall(r"`([^`]+)`", table_match.group(0)):
            table_tokens.update(re.split(r"[\s/,]+", span.strip()))
        for verb in GUARDED_GIT_VERBS:
            if verb not in table_tokens:
                guarddrift.append(f"the table does not mention `{verb}`, which hook.py actually matches")
        for verb in NAVIGATIONAL_GIT_VERBS:
            if verb in table_tokens:
                guarddrift.append(f"the table claims `{verb}` trips the guard, but hook.py deliberately does not match it")
    if not guarddrift:
        report("PASS", "the 'What trips the guard' table matches GUARD_R3/GUARD_R4's actual git verbs")
        print(f"          all {len(GUARDED_GIT_VERBS)} guarded verbs present, "
              f"all {len(NAVIGATIONAL_GIT_VERBS)} deliberately-dropped verbs absent")
    else:
        report("FAIL", "the 'What trips the guard' table matches GUARD_R3/GUARD_R4's actual git verbs")
        print(f"          {'; '.join(guarddrift)}")


def _pt_decision(out):
    try:
        return json.loads(out)["hookSpecificOutput"]["decision"]
    except Exception:
        return {}


_p1 = _pt_run()
_d1 = _pt_decision(_p1[1])
try:
    _pt_entries = json.load(open(_pt_state, encoding="utf-8"))
except Exception:
    _pt_entries = []
commit_case(
    "prompttimer: an unanswered prompt is denied after the timeout, message == reason, state holds one timed-out entry",
    _p1[0] == 0 and _d1.get("behavior") == "deny" and _d1.get("message") == _d1.get("reason")
    and "refused" in _d1.get("message", "") and "rm -rf /tmp/pt-victim" in _d1.get("message", "")
    and len(_pt_entries) == 1 and _pt_entries[0]["status"] == "timed-out"
    and _pt_entries[0]["session_id"] == "pt-sess" and len(_pt_entries[0]["key"]) == 16
    and _pt_entries[0]["summary"] == "rm -rf /tmp/pt-victim",
    "out %r entries %r" % (_p1[1][:120], _pt_entries),
)
commit_case(
    "prompttimer: the 1-second timeout waits about 1 second (not 0, not 10)",
    0.9 <= _p1[3] <= 5, "elapsed %.2fs" % _p1[3],
)
_p2 = _pt_run()
commit_case(
    "prompttimer (#290): the same action again in the same session waits its own full timer, not denied at once",
    _p2[3] >= 0.9 and "already timed out" not in _pt_decision(_p2[1]).get("message", ""),
    "elapsed %.2fs out %r" % (_p2[3], _p2[1][:100]),
)
shutil.rmtree(os.path.dirname(_pt_state), ignore_errors=True)
_p3 = _pt_run(HOUSE_RULES_PROMPT_TIMEOUT="OFF")
commit_case(
    "prompttimer: HOUSE_RULES_PROMPT_TIMEOUT=off makes no decision and writes no state",
    _p3[0] == 0 and _p3[1] == "" and not os.path.exists(_pt_state) and _p3[3] < 0.9,
    "out %r state exists %s" % (_p3[1], os.path.exists(_pt_state)),
)
os.makedirs(os.path.dirname(_pt_state), exist_ok=True)
with open(_pt_state, "w", encoding="utf-8") as _f:
    _f.write("{not json")
_p4 = _pt_run()
commit_case(
    "prompttimer: a corrupt state file is reported loudly and the prompt is still denied after the timeout",
    _p4[0] == 0 and _pt_decision(_p4[1]).get("behavior") == "deny" and _p4[3] >= 0.9
    and "could not read" in _p4[2] and _pt_state in _p4[2] and "Traceback" not in _p4[2],
    "elapsed %.2fs stderr %r" % (_p4[3], _p4[2][:200]),
)
_p5 = _pt_run("{not json")
_p5b = _pt_run(json.dumps({"session_id": "x"}))
commit_case(
    "prompttimer: a malformed payload makes no decision, says so on stderr and exits 0",
    _p5[0] == 0 and _p5[1] == "" and "could not read" in _p5[2] and _p5[3] < 0.9
    and _p5b[0] == 0 and _p5b[1] == "" and "could not read" in _p5b[2],
    "stderr %r / %r" % (_p5[2][:100], _p5b[2][:100]),
)
_pt_src = read(SAFE_GIT)  # prompttimer moved to the safe git part (#358); its block now ends at a marker line
_pt_block = _pt_src[_pt_src.index("# prompttimer - PermissionRequest"):_pt_src.index("# End of the prompttimer block")]
commit_case(
    "prompttimer: the handler source has one allow route, for ExitPlanMode when nobody is present (#636)",
    _pt_block.count('"behavior": "allow"') == 1 and 'tool_name == "ExitPlanMode"' in _pt_block
    and 'behavior": "deny"' in _pt_block,
    "%d characters of handler source scanned" % len(_pt_block),
)
_pt_hj = json.load(open(HOOKS_JSON, encoding="utf-8"))["hooks"].get("PermissionRequest", [])
commit_case(
    "prompttimer: hooks.json wires PermissionRequest to prompttimer with a 330 second timeout",
    len(_pt_hj) == 1 and "matcher" not in _pt_hj[0] and len(_pt_hj[0]["hooks"]) == 1
    and _pt_hj[0]["hooks"][0]["command"].endswith('run.sh" prompttimer') and _pt_hj[0]["hooks"][0]["timeout"] == 330,
    "entry %r" % (_pt_hj,),
)

shutil.rmtree(os.path.dirname(_pt_state), ignore_errors=True)
_pt_pl = lambda cmd, sid="pt-sess": json.dumps({"hook_event_name": "PermissionRequest", "session_id": sid,
                                                "tool_name": "Bash", "tool_input": {"command": cmd}})
_pt_res = {}


def _pt_thread(name, cmd):
    _pt_res[name] = _pt_run(_pt_pl(cmd))


_ths = [threading.Thread(target=_pt_thread, args=("a", "echo concurrent-a")),
        threading.Thread(target=_pt_thread, args=("b", "echo concurrent-b"))]
for _t in _ths:
    _t.start()
for _t in _ths:
    _t.join()
try:
    _pt_c = json.load(open(_pt_state, encoding="utf-8"))
except Exception:
    _pt_c = []
commit_case(
    "prompttimer: two concurrent runs on different actions leave 2 entries (the lock keeps both)",
    len(_pt_c) == 2 and {e["summary"] for e in _pt_c} == {"echo concurrent-a", "echo concurrent-b"}
    and not os.path.exists(_pt_state + ".lock"),
    "entries %r" % (_pt_c,),
)

# a stale lock is removed and reported
shutil.rmtree(os.path.dirname(_pt_state), ignore_errors=True)
os.makedirs(os.path.dirname(_pt_state), exist_ok=True)
with open(_pt_state + ".lock", "w") as _f:
    _f.write("")
os.utime(_pt_state + ".lock", (time.time() - 60, time.time() - 60))
_s1 = _pt_run(_pt_pl("echo stale-lock"))
commit_case(
    "prompttimer: a lock older than 15 s is removed, reported on stderr, and the entry is still written",
    "stale lock" in _s1[2] and not os.path.exists(_pt_state + ".lock")
    and _pt_decision(_s1[1]).get("behavior") == "deny"
    and any(e["summary"] == "echo stale-lock" for e in json.load(open(_pt_state, encoding="utf-8"))),
    "stderr %r" % (_s1[2][:200],),
)

# scope: a real prompt lists the entry, marks it reported; a retry then waits
shutil.rmtree(os.path.dirname(_pt_state), ignore_errors=True)
_pt_run()  # times out: one timed-out entry for rm -rf /tmp/pt-victim in pt-sess
_pt_scope_env = _pt_env()


def _pt_scope(prompt, sid="pt-sess"):
    return run_hook("scope", json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": sid,
                                         "prompt": prompt}), env=_pt_scope_env)


_n1 = _pt_scope("<task-notification><task-id>abc</task-id><status>completed</status></task-notification>")
_state_n1 = json.load(open(_pt_state, encoding="utf-8"))
commit_case(
    "scope: a background task-notification prompt changes nothing and lists nothing",
    _n1[0] == 0 and "waiting on you" not in _n1[1] and _state_n1[0]["status"] == "timed-out",
    "out %r state %r" % (_n1[1][:150], _state_n1),
)
_r1 = _pt_scope("hello, back now")
_state_r1 = json.load(open(_pt_state, encoding="utf-8"))
try:
    _r1ctx = json.loads(_r1[1])["hookSpecificOutput"]["additionalContext"]
except Exception:
    _r1ctx = ""
commit_case(
    "scope: a real prompt lists the session's timed-out action, marks it reported, one JSON object on stdout",
    _r1[0] == 0 and "1 action waiting on you since" in _r1ctx and "(local time)" in _r1ctx
    and "- Bash: rm -rf /tmp/pt-victim" in _r1ctx and "aj is here now" in _r1ctx
    and len(_state_r1) == 1 and _state_r1[0]["status"] == "reported",
    "out %r state %r" % (_r1[1][:200], _state_r1),
)
_r2 = _pt_run()
commit_case(
    "prompttimer: after scope reported it, the same action waits instead of being re-denied at once",
    _r2[3] >= 0.9 and "already timed out" not in _pt_decision(_r2[1]).get("message", ""),
    "elapsed %.2fs out %r" % (_r2[3], _r2[1][:100]),
)
_r3 = _pt_scope("again", sid="quiet-sess")
commit_case(
    "scope: a session with nothing waiting gets nothing extra",
    "action waiting on you" not in _r3[1] and "actions waiting on you" not in _r3[1],
    "out %r" % (_r3[1][:150],),
)

# issuelist: other sessions' entries are shown and dropped; >7-day entries pruned; empty says nothing
_now = time.time()
with open(_pt_state, "w", encoding="utf-8") as _f:
    json.dump([
        {"session_id": "old-sess", "key": "k1", "tool": "Bash", "summary": "git push origin main",
         "started": _now - 3600, "status": "timed-out"},
        {"session_id": "old-sess2", "key": "k2", "tool": "Write", "summary": "ancient.txt",
         "started": _now - 8 * 86400, "status": "timed-out"},
        {"session_id": "new-sess", "key": "k3", "tool": "Bash", "summary": "mine stays",
         "started": _now - 5, "status": "waiting"},
    ] + [{"session_id": "filler%d" % _k, "key": "f%d" % _k, "tool": "Bash", "summary": "filler %d" % _k,
          "started": _now - 100 - _k, "status": "timed-out"} for _k in range(9)], _f)
_il_env = _pt_env(HOUSE_RULES_ISSUES="off")
_i1 = run_hook("issuelist", json.dumps({"hook_event_name": "SessionStart", "session_id": "new-sess",
                                        "cwd": _pt_repo}), env=_il_env)
try:
    _io = json.loads(_i1[1])
except Exception:
    _io = {}
_left = json.load(open(_pt_state, encoding="utf-8"))
commit_case(
    "issuelist: another session's entry is shown to Claude and aj in one JSON object, then dropped; >7-day entries pruned",
    _i1[0] == 0 and "Left waiting on you by an earlier session" in _io.get("hookSpecificOutput", {}).get("additionalContext", "")
    and "git push origin main" in _io["hookSpecificOutput"]["additionalContext"]
    and "ancient.txt" not in _io["hookSpecificOutput"]["additionalContext"]
    and _io["hookSpecificOutput"]["additionalContext"].count("\n- ") == 10
    and "git push origin main" in _io.get("systemMessage", "")
    and [e["summary"] for e in _left] == ["mine stays"],
    "out %r left %r" % (_i1[1][:200], _left),
)
_i2 = run_hook("issuelist", json.dumps({"hook_event_name": "SessionStart", "session_id": "new-sess",
                                        "cwd": _pt_repo}), env=_il_env)
commit_case(
    "issuelist: with nothing left by other sessions it says nothing",
    _i2[0] == 0 and _i2[1] == "", "out %r" % (_i2[1][:100],),
)

# guard: the timeout line, omitted when off
_g_payload = json.dumps({"hook_event_name": "PreToolUse", "session_id": "g", "tool_name": "Bash",
                         "tool_input": {"command": "rm -rf %s/pt-victim" % _pt_repo, "description": "no safe way: rm(1)"},
                         "cwd": _pt_repo})
_gw_payload = json.dumps({"hook_event_name": "PreToolUse", "session_id": "g", "tool_name": "Write",
                          "tool_input": {"file_path": os.path.join(_pt_repo, "existing.txt"), "content": "x\n"},
                          "cwd": _pt_repo})
with open(os.path.join(_pt_repo, "existing.txt"), "w") as _f:
    _f.write("a\nb\n")
subprocess.run(["git", "-C", _pt_repo, "add", "existing.txt"], check=True)
_gline = "refused (never approved) and added to the waiting-on-you list."
_ge = _pt_env(HOUSE_RULES_PROMPT_TIMEOUT="300")
_geoff = _pt_env(HOUSE_RULES_PROMPT_TIMEOUT="off")
_g1, _g2 = run_hook("guard", _g_payload, env=_ge), run_hook("guardwrite", _gw_payload, env=_ge)
_g3, _g4 = run_hook("guard", _g_payload, env=_geoff), run_hook("guardwrite", _gw_payload, env=_geoff)
commit_case(
    # #293: guardwrite no longer asks (a whole-file Write is refused), so only guard's cited prompt carries the line.
    "guard: the prompt says 'If nobody answers within 5 minutes...' before the Approve line; off omits it",
    "If nobody answers within 5 minutes, this is " + _gline in _g1[1]
    and _g1[1].index("If nobody answers") < _g1[1].index("Approve to let it run")
    and _gline not in _g3[1] and "Approve to let it run" in _g3[1]
    and '"permissionDecision":"deny"' in _g2[1] and _gline not in _g2[1],
    "guard %r | guardwrite %r | off %r" % (_g1[1][-250:], _g2[1][-250:], _g3[1][-150:]),
)


shutil.rmtree(os.path.dirname(_pt_state), ignore_errors=True)
_q1 = _pt_run(_pt_tool("AskUserQuestion", {"questions": [{"question": "Which one?"}]}))
_q2 = _pt_run(_pt_tool("ExitPlanMode", {"plan": "1. do it"}))
commit_case(
    "prompttimer: AskUserQuestion and ExitPlanMode get no timer - no decision, no state, said on stderr",
    all(x[0] == 0 and x[1] == "" and x[3] < 0.9 and "question for aj" in x[2] for x in (_q1, _q2))
    and not os.path.exists(_pt_state),
    "q1 %r q2 %r state %s" % (_q1[2][:120], _q2[2][:120], os.path.exists(_pt_state)),
)

_a1 = _pt_run()  # the first prompt times out
_a2 = _pt_run(_pt_pl("git push -q origin claude/x"))
_a2d = _pt_decision(_a2[1])
commit_case(
    "prompttimer (#290): after one timeout, a DIFFERENT guard prompt in the same session waits its own full timer",
    _a1[3] >= 0.9 and _a2[3] >= 0.9 and _a2d.get("behavior") == "deny"
    and "already went unanswered" not in _a2d.get("message", ""),
    "elapsed %.2fs out %r" % (_a2[3], _a2[1][:120]),
)
_a3 = _pt_run(_pt_pl("git push -q origin claude/x", sid="other-sess"))
commit_case(
    "prompttimer: another session's timeout does not refuse this session's prompt at once",
    _a3[3] >= 0.9 and "already went unanswered" not in _pt_decision(_a3[1]).get("message", ""),
    "elapsed %.2fs" % _a3[3],
)
# (a) a second guard prompt after a timeout is ASKED by the guard normally, not refused
_a5 = _ua_guard("verify-290-a", tool_input={"command": "rm -rf build", "description": "no safe way: rm(1)"})
_a5b = _ua_guard("verify-290-a", tool_input={"command": "rm -rf other-build", "description": "no safe way: rm(1)"})
commit_case(
    "guard (#290): after a prompt timed out, a second guard prompt is asked normally",
    _ua_dec(_a5) == "ask" and _ua_dec(_a5b) == "ask", "first %s second %s" % (_ua_dec(_a5), _ua_dec(_a5b)),
)
# (b) a dialog no guard raised gets no timer and no refusal
shutil.rmtree(os.path.dirname(_pt_state), ignore_errors=True)
_b1 = _pt_run(_pt_tool("Artifact", {"action": "publish"}), guarded=False)
_b2 = _pt_run(_pt_tool("mcp__github__create_issue", {"title": "x"}), guarded=False)
commit_case(
    "prompttimer (#290): a dialog no guard raised (Artifact, mcp__ tool) gets no timer, no refusal, no state, said on stderr",
    all(x[0] == 0 and x[1] == "" and x[3] < 0.9 and "no house-rules guard raised" in x[2] for x in (_b1, _b2))
    and not os.path.exists(_pt_state),
    "b1 %r b2 %r" % (_b1[2][:100], _b2[2][:100]),
)

session_c = "vc-guard-consumes"
run_hook(
    "versioncheck",
    vc_payload(session_c),
    vc_env(HOUSE_RULES_VC_MARKETPLACE="99.0.0", HOUSE_RULES_VC_GITHUB="99.0.0"),
)
marker_c = vc_marker_path(session_c)
guard_payload = json.dumps(
    {"session_id": session_c, "tool_name": "Bash", "tool_input": {"command": "ls"}}
)
rc1, out1, err1 = run_hook("guard", guard_payload)
rc2, out2, err2 = run_hook("guard", guard_payload)
ok = (
    "PLUGIN OUT OF DATE" in out1
    and '"permissionDecision":"ask"' in out1
    and "PLUGIN OUT OF DATE" not in out2
    and '"permissionDecision":"ask"' not in out2
    and not os.path.isfile(marker_c)
)
if ok:
    report("PASS", "guard surfaces versioncheck's marker once, on the first shell call, then stops")
    print("          first `ls` call prompts for the stale plugin alone; the second call is silent")
else:
    report("FAIL", "guard surfaces versioncheck's marker once, on the first shell call, then stops")
    print(
        f"          out1={out1[:200]!r} out2={out2[:200]!r} "
        f"marker exists after: {os.path.isfile(marker_c)}"
    )
if os.path.isfile(marker_c):
    os.remove(marker_c)

# ---- never-blocked list (#289): own-branch commits, make_page pages, own files go through ----
def _nb_bash(repo, cmd):
    pl = json.dumps({"session_id": "verify", "cwd": repo, "tool_name": "Bash", "tool_input": {"command": cmd}})
    return run_hook("guard", pl, env=_project_env(repo))[1]


def _nb_refused(out):
    return '"permissionDecision":"ask"' in out or '"permissionDecision":"deny"' in out
_nb_h = _commit_repo("worktree-agent-abc123", committed=["a.py"])
_nb_cases = [
    ("git commit on an AjsAgent/ branch goes through with no prompt",
     not _nb_refused(_nb_bash(_nb_r, 'git commit -m "x"'))),
    ("git push on a helper's worktree branch goes through with no prompt",
     not _nb_refused(_nb_bash(_nb_h, "git push origin worktree-agent-abc123"))),
    ("a force-push on an AjsAgent/ branch is NOT let through by the never-blocked list",
     _nb_refused(_nb_bash(_nb_r, "git push --force origin AjsAgent/topic"))),
]
_nb_new = os.path.join(_nb_r, "mine.py")
run_hook("guardwrite", guardwrite_payload(_nb_new), env=_project_env(_nb_r))  # #674: this session's Write makes it
with open(_nb_new, "w", encoding="utf-8") as f:
    f.write("print(1)\n")
_nb_old = os.path.join(_nb_r, "a.py")
_, _o, _ = run_hook("guardwrite", guardwrite_payload(_nb_new), env=_project_env(_nb_r))
_nb_cases.append(("Write over a file this session's Write made goes through with no prompt", _o == ""))
_, _o, _ = run_hook("guardwrite", guardwrite_payload(_nb_old), env=_project_env(_nb_r))
_nb_cases.append(("Write over a tracked file is refused, naming the in-place fix (#293)",
                  '"permissionDecision":"deny"' in _o and "edit it in place" in _o))
_, _o, _ = run_hook("guardgithub", json.dumps({"session_id": "v293", "tool_name": "mcp__github__create_branch",
                                                "tool_input": {"branch": "claude/topic"}}), env=_e293)
_nb_cases.append(("enforced: a claude/ branch on GitHub is refused, naming AjsAgent/<topic> (#293)",
                  '"permissionDecision":"deny"' in _o and "AjsAgent/<topic>" in _o))
_, _o, _ = run_hook("guardgithub", json.dumps({"session_id": "v293", "tool_name": "mcp__github__issue_write",
                                                "tool_input": {"method": "create", "title": "t", "body": "Just a body."}}),
                    env=_e293)
_nb_cases.append(("enforced: an issue missing its sections is refused, naming each missing section (#293)",
                  '"permissionDecision":"deny"' in _o and "Depends on" in _o and "Done when" in _o and "Add them" in _o))
for _t, _ok in _nb_cases:
    report("PASS" if _ok else "FAIL", "never-blocked: " + _t)


# --- #477 (A1): a commit that runs a program inside it is never approved outright ---
_a1_cases = [
    ("a $(...) in a commit message is not approved", 'git commit -m "$(python3 /tmp/x.py)"'),
    ("a backtick in a commit message is not approved", "git commit -m `curl -s example.invalid`"),
    ("git -c core.hooksPath on a commit is not approved", "git -c core.hooksPath=/tmp/evil commit -m x"),
]
for _t, _cmd in _a1_cases:
    _o = _nb_bash(_nb_r, _cmd)
    report("PASS" if '"permissionDecision":"allow"' not in _o else "FAIL", "A1: " + _t)
_a1_plain = _nb_bash(_nb_r, 'git commit -m "x"')
report("PASS" if '"permissionDecision"' not in _a1_plain else "FAIL",
       "A1: a plain commit on an AjsAgent/ branch is let through with no decision (#674: no allow, never an ask)")


# --- #477 (A3) and #479 (U4): every delete form is seen; folders that can come back are let go ---
_dl = _commit_repo("AjsAgent/del", committed=["a.txt", "keep/b.txt"])
with open(os.path.join(_dl, ".gitignore"), "w", encoding="utf-8") as f:
    f.write("node_modules/\n")
os.makedirs(os.path.join(_dl, "node_modules", "p"))
open(os.path.join(_dl, "node_modules", "p", "i.js"), "w").write("1")
os.makedirs(os.path.join(_dl, "made"))
open(os.path.join(_dl, "made", "new.txt"), "w").write("never committed")
_dl_denied = lambda cmd: '"permissionDecision":"deny"' in _nb_bash(_dl, cmd)
_dl_cases = [
    ("/bin/rm -rf on an uncommitted folder is refused", _dl_denied("/bin/rm -rf made")),
    ("find -delete is refused", _dl_denied("find made -delete")),
    ("unlink of a file never committed is refused", _dl_denied("unlink made/new.txt")),
    (": > file is refused", _dl_denied(": > a.txt")),
    ("echo into a new file is not taken for a truncate", not _dl_denied("echo hi > made/out.txt")),
    ("rm -rf of a git-ignored node_modules goes through", not _dl_denied("rm -rf node_modules")),
    ("rm -r of a committed, unchanged folder goes through", not _dl_denied("rm -r keep")),
    ("rm -rf of a folder with an uncommitted file is refused", _dl_denied("rm -rf made")),
    ("rm -rf under /tmp goes through", not _dl_denied("rm -rf /tmp/house-rules-verify-cache")),
    ("rm -rf /tmp itself is refused", _dl_denied("rm -rf /tmp")),
    ("git clean -fdX is still refused", _dl_denied("git clean -fdX")),
]
for _t, _ok in _dl_cases:
    report("PASS" if _ok else "FAIL", "deletes: " + _t)


# --- #477 (A4, U5) and #478 (H2): discarding edits is refused; unstaging goes through ---
_dc = _commit_repo("AjsAgent/discard", committed=["a.txt"], dirty=["a.txt"])
_dc_denied = lambda cmd: '"permissionDecision":"deny"' in _nb_bash(_dc, cmd)
_dc_cases = [
    ("git checkout HEAD -- f with an edit is refused", _dc_denied("git checkout HEAD -- a.txt")),
    ("git checkout -f with an edit is refused", _dc_denied("git checkout -f AjsAgent/discard")),
    ("git checkout . on its own is refused", _dc_denied("git checkout .")),
    ("git switch -f with an edit is refused", _dc_denied("git switch -f AjsAgent/discard")),
    ("git switch --discard-changes is refused", _dc_denied("git switch --discard-changes AjsAgent/discard")),
    ("git worktree remove --force is refused", _dc_denied("git worktree remove --force ../wt")),
    ("git worktree remove without --force gets no refusal", not _dc_denied("git worktree remove ../wt")),
    ("git restore --staged goes through", not _dc_denied("git restore --staged a.txt")),
    ("git restore --staged --worktree is refused", _dc_denied("git restore --staged --worktree a.txt")),
    ("git reset HEAD f goes through", not _dc_denied("git reset HEAD a.txt")),
    ("git reset -- f goes through", not _dc_denied("git reset -- a.txt")),
    ("git reset --hard is still refused", _dc_denied("git reset --hard")),
    ("git restore f is still refused", _dc_denied("git restore a.txt")),
]
for _t, _ok in _dc_cases:
    report("PASS" if _ok else "FAIL", "discard: " + _t)


# --- rerun limit (#454): a project script's third run with no code commit in between is refused ---
_rr_dir = os.path.join(_FIXTURE_ROOT, "rerun-repo")
os.makedirs(os.path.join(_rr_dir, "tools"))
_rr_state = os.path.join(_FIXTURE_ROOT, "rerun-state.json")
with open(os.path.join(_rr_dir, "tools", "x.sh"), "w", encoding="utf-8") as _f:
    _f.write("echo x\n")
with open(os.path.join(_rr_dir, "other.txt"), "w", encoding="utf-8") as _f:
    _f.write("1\n")
_as_git(_rr_dir, "init", "-q", "-b", "feature/rr")
_as_git(_rr_dir, "add", "-A")
_as_git(_rr_dir, "commit", "-q", "-m", "init")


def _rr_run(cmd, agent="", **extra):
    pl = {"session_id": "rr", "cwd": _rr_dir, "tool_name": "Bash", "tool_input": {"command": cmd}}
    if agent:
        pl["agent_id"] = agent
    e = env_in(_rr_dir, HOUSE_RULES_RERUNS_STATE=_rr_state)
    e.pop("HOUSE_RULES_RERUNS", None)
    e.update(extra)
    return run_hook("guard", json.dumps(pl), env=e)


def _rr_denied(out):
    return '"permissionDecision":"deny"' in out and "has run twice" in out


def _rr_reset():
    if os.path.exists(_rr_state):
        os.remove(_rr_state)


def _rr_commit(rel, text):
    with open(os.path.join(_rr_dir, rel), "a", encoding="utf-8") as f:
        f.write(text)
    _as_git(_rr_dir, "add", "-A")
    _as_git(_rr_dir, "commit", "-q", "-m", "change " + rel)


_rr_a = _rr_run("bash tools/x.sh a")
_rr_a2 = _rr_run("bash tools/x.sh a")
_rr_b = _rr_run("bash tools/x.sh b")
_rr_c = _rr_run("bash tools/x.sh a")
report("PASS" if not _rr_denied(_rr_a[1]) and not _rr_denied(_rr_a2[1]) and not _rr_denied(_rr_b[1])
       and _rr_denied(_rr_c[1]) and "tools/x.sh" in _rr_c[1] and "Fix the code first" in _rr_c[1]
       else "FAIL", "rerun limit: the third identical run is refused, naming the script and asking for a fix; "
                    "other arguments are counted on their own")
_rr_reset()
_rr_st = [_rr_run("git status")[1] for _ in range(4)]
report("PASS" if not any(_rr_denied(o) for o in _rr_st) and not os.path.exists(_rr_state)
       else "FAIL", "rerun limit: git status is never counted")
_rr_reset()
_rr_run("bash tools/x.sh a")
_rr_run("bash tools/x.sh a")
_rr_commit("other.txt", "2\n")
_rr_o = _rr_run("bash tools/x.sh a")
report("PASS" if _rr_denied(_rr_o[1]) else "FAIL", "rerun limit: a commit that changes only a non-code file does not reset the count")
_rr_reset()
_rr_run("bash tools/x.sh a")
_rr_run("bash tools/x.sh a")
with open(os.path.join(_rr_dir, "tools", "lib.sh"), "w", encoding="utf-8") as _f:
    _f.write("echo lib\n")
_as_git(_rr_dir, "add", "tools/lib.sh")  # staged, not committed: a fix in progress still counts
_rr_o = _rr_run("bash tools/x.sh a")
report("PASS" if not _rr_denied(_rr_o[1]) else "FAIL", "rerun limit: an uncommitted change to other code resets the count")
_as_git(_rr_dir, "commit", "-q", "-m", "lib")
_rr_reset()
_rr_run("bash tools/x.sh a")
_rr_run("bash tools/x.sh a")
_rr_commit(os.path.join("tools", "x.sh"), "echo y\n")
_rr_o = _rr_run("bash tools/x.sh a")
report("PASS" if _rr_denied(_rr_o[1]) else "FAIL", "rerun limit: a commit that changes only the script does not reset the count")
_rr_reset()
_rr_run("bash tools/x.sh a", agent="ag1")
_rr_run("bash tools/x.sh a", agent="ag1")
_rr_o1 = _rr_run("bash tools/x.sh a", agent="ag1")
_rr_o2 = _rr_run("bash tools/x.sh a", agent="ag2")
report("PASS" if _rr_denied(_rr_o1[1]) and not _rr_denied(_rr_o2[1]) else "FAIL",
       "rerun limit: two agent_ids keep separate counts")
_rr_reset()
_rr_offs = [_rr_run("bash tools/x.sh a", HOUSE_RULES_RERUNS="off")[1] for _ in range(4)]
report("PASS" if not any(_rr_denied(o) for o in _rr_offs) and not os.path.exists(_rr_state)
       else "FAIL", "rerun limit: HOUSE_RULES_RERUNS=off disables the check")
_rr_reset()
_rr_refused_cmd = "bash tools/x.sh a && " + "git cl" + "ean -fdX"  # refused (#479 lets a committed folder go); never runs
_rr_refused = [_rr_run(_rr_refused_cmd, agent="ag3")[1] for _ in range(3)]
_rr_o = _rr_run("bash tools/x.sh a", agent="ag3")
report("PASS" if all('"permissionDecision":"deny"' in o or '"permissionDecision":"ask"' in o for o in _rr_refused)
       and not _rr_denied(_rr_o[1]) else "FAIL",
       "rerun limit: a run the guard refuses or asks about for another reason is not counted")
with open(_rr_state, "w", encoding="utf-8") as _f:
    _f.write("{not json")
_rr_o = _rr_run("bash tools/x.sh a")
try:
    _rr_msg = json.loads(_rr_o[1]).get("systemMessage", "")
except ValueError:
    _rr_msg = "unparseable: " + _rr_o[1][:80]
report("PASS" if _rr_o[0] == 0 and not _rr_denied(_rr_o[1]) and "rerun count could not be checked" in _rr_msg
       else "FAIL", "rerun limit: a corrupt state file lets the command through, with a message")
_rr_reset()

# --- speed switches (#525): a foreground wait is refused with its background form ---
def _wait_run(cmd, background=None, timeout=None, description=None):
    ti = {"command": cmd}
    if description:
        ti["description"] = description
    if background is not None:
        ti["run_in_background"] = background
    if background and timeout is None:
        timeout = 55000  # #562: a background launch must carry a timeout
    if timeout is not None:
        ti["timeout"] = timeout
    pl = {"session_id": "wt", "cwd": _rr_dir, "tool_name": "Bash", "tool_input": ti}
    return run_hook("guard", json.dumps(pl), env=env_in(_rr_dir, HOUSE_RULES_RERUNS="off"))[1]


_wait_shot = "timeout 595 bash -c 'until grep -q \"^exit\" out.txt; do sleep 20; done'; grep -c x out.txt"
report("PASS" if '"permissionDecision":"deny"' in _wait_run(_wait_shot) and "run_in_background" in _wait_run(_wait_shot)
       else "FAIL", "wait guard: the screenshot's sleep loop is refused in the foreground, naming run_in_background")
report("PASS" if '"permissionDecision":"deny"' in _wait_run("timeout 15m python long.py")
       and '"permissionDecision":"deny"' not in _wait_run("timeout 30 python short.py")
       else "FAIL", "wait guard: timeout over 60 seconds is refused, timeout 30 is not")
# #560: the foreground limit is a setting (rules/waits.json), overridden by environment variables
def _wait_cfg(cmd, **env_extra):
    pl = {"session_id": "wt", "cwd": _rr_dir, "tool_name": "Bash", "tool_input": {"command": cmd}}
    rc, out, err = run_hook("guard", json.dumps(pl), env=env_in(_rr_dir, HOUSE_RULES_RERUNS="off", **env_extra))
    return '"permissionDecision":"deny"' in out, err


_wait_tmp = tempfile.mkdtemp(prefix="waits-")
_wait_file = os.path.join(_wait_tmp, "waits.json")
with open(_wait_file, "w") as _f:
    json.dump({"foreground_limit_seconds": 1200}, _f)
_wait_bad = os.path.join(_wait_tmp, "bad.json")
with open(_wait_bad, "w") as _f:
    json.dump({"foreground_limit_seconds": "soon"}, _f)
_w90 = "timeout 900 python x.py"
report("PASS" if _wait_cfg(_w90)[0] and not _wait_cfg(_w90, HOUSE_RULES_WAIT_FOREGROUND_LIMIT="1200")[0]
       else "FAIL", "wait settings: timeout 900 is refused at the default and allowed with the limit set to 1200")
report("PASS" if not _wait_cfg(_w90, HOUSE_RULES_WAITS_FILE=_wait_file)[0] else "FAIL",
       "wait settings: a changed number in the settings file changes the result")
_w = _wait_cfg(_w90, HOUSE_RULES_WAITS_FILE=os.path.join(_wait_tmp, "missing.json"))
report("PASS" if _w[0] and "could not be read" in _w[1] else "FAIL",
       "wait settings: a missing file is reported in words and the default (60) applies")
_w = _wait_cfg(_w90, HOUSE_RULES_WAITS_FILE=_wait_bad)
report("PASS" if _w[0] and "not a positive number" in _w[1] else "FAIL",
       "wait settings: a bad value is reported in words and the default (60) applies")
report("PASS" if '"permissionDecision":"deny"' not in _wait_run(_wait_shot, background=True)
       and '"permissionDecision":"deny"' not in _wait_run("python -c 'import time; time.sleep(1)'")
       else "FAIL", "wait guard: the same loop in the background is allowed, and a one-off command is not touched")

# --- #478 (A5): an agent/ branch is the agent's own ---
_a5 = _commit_repo("agent/optimistic-planck-1h64c9", committed=["a.txt"])
report("PASS" if not _nb_refused(_nb_bash(_a5, 'git commit --allow-empty -m "x"')) else "FAIL",
       "A5: a commit on a cloud session's agent/ branch goes through")

# --- #478 (A6, H3): reading or staging a script is not running it ---
_rr_reset()
_rr_reads = [_rr_run(c)[1] for c in ("cat tools/x.sh", "sed -n 1p tools/x.sh", "git add tools/x.sh",
                                       "grep echo tools/x.sh", "cat tools/x.sh")]
report("PASS" if not any(_rr_denied(o) for o in _rr_reads) and not os.path.exists(_rr_state) else "FAIL",
       "rerun limit: cat, sed, grep and git add naming the script are never counted")
_rr_reset()
_rr_run("python3 -u tools/x.sh"); _rr_run("FOO=1 bash tools/x.sh")
report("PASS" if _rr_denied(_rr_run("tools/x.sh")[1]) else "FAIL",
       "rerun limit: an interpreter's first argument and a direct run both count")
_rr_reset()

# --- #478 (U6, H1): text that can't run is not read as a command; text that runs still is ---
_q_denied = lambda cmd: '"permissionDecision":"deny"' in _nb_bash(_nb_r, cmd)
_q_cases = [
    ("a commit message naming rm -rf goes through", not _q_denied('git commit --allow-empty -m "fix: rm -rf no longer deletes docs"')),
    ("a commit message naming push --force goes through", not _q_denied('git commit --allow-empty -m "docs: explain git push --force risk"')),
    ("echo of rm -rf text into a file goes through", not _q_denied("echo 'never run rm -rf /' > notes.txt")),
    ("a grep for rm -r goes through", not _q_denied("grep -n 'rm -r docs' notes.txt")),
    ("a cat heredoc naming rm -rf goes through", not _q_denied("cat > n.txt <<'EOF'\nrm -rf docs\nEOF")),
    ("bash -c with rm -rf is still refused", _q_denied("bash -c 'rm -rf docs'")),
    ("a bash heredoc with rm -rf is still refused", _q_denied("bash <<'EOF'\nrm -rf docs\nEOF")),
    ("a quoted --force is still a force push", _q_denied("git push '--force' origin AjsAgent/topic")),
    ("$(...) in a double-quoted message is still read", '"permissionDecision":"allow"' not in _nb_bash(_nb_r, 'git commit -m "$(rm -rf docs)"')),
]
for _t, _ok in _q_cases:
    report("PASS" if _ok else "FAIL", "quoted text: " + _t)

# --- #478 (U7): session start sets the agent's identity in a repo whose identity is Claude ---
_u7 = _commit_repo("AjsAgent/u7")
subprocess.run(["git", "-C", _u7, "config", "user.name", "Claude"], check=True)
subprocess.run(["git", "-C", _u7, "config", "user.email", "noreply@anthropic.com"], check=True)
_au_profile(_u7)
_u7_name = subprocess.run(["git", "-C", _u7, "config", "user.name"], capture_output=True, text=True).stdout.strip()
report("PASS" if _u7_name == "Edens Agent" else "FAIL", "U7: session start sets this repo's identity to Edens Agent")
_u7_o = _nb_bash(_u7, 'git commit --allow-empty -m "x\n\nCo-Authored-By: ' + 'Claude <noreply@anthropic.com>"')
report("PASS" if "Remove every `Co-Authored-By:`" in _u7_o else "FAIL", "U7: the credit refusal names the lines to remove")

# --- unattended mode: a guard ask is refused outright; noask denies questions; off changes nothing ---
_un_on = {"HOUSE_RULES_UNATTENDED": "on"}
_un1 = _ua_guard("verify-un1", env_extra=_un_on)
_un2 = _ua_guard("verify-un2", env_extra={"HOUSE_RULES_UNATTENDED": "ON"})
_un3 = _ua_guard("verify-un3")
report("PASS" if _ua_dec(_un1) == "deny" and "Refused, not asked" in _un1 and "unattended run" in _un1
       and _ua_dec(_un2) == "deny" and _ua_dec(_un3) == "ask" else "FAIL",
       "unattended: a guard ask becomes a refusal naming the unattended run; not unattended it is still an ask")
print("          on %s, ON %s, off %s" % (_ua_dec(_un1), _ua_dec(_un2), _ua_dec(_un3)))
_un1l = _un1.lower().replace("-", " ")
report("PASS" if "ledger_note.py decide" in _un1 and "waiting on you" not in _un1l and "final report" not in _un1l
       and "approve to let it run" not in _un1l and "nobody answers" not in _un1l else "FAIL",
       "unattended: the guard refusal says to write it with ledger_note.py decide, never mentions the waiting list, a timeout or approving (#643, C10)")
_by1 = _ua_guard("verify-un-byp", extra={"permission_mode": "bypassPermissions"}, env_extra={"HOUSE_RULES_UNATTENDED": "off"})
_sb1 = _ua_guard("verify-un-sub", extra={"agent_id": "a1"})
report("PASS" if _ua_dec(_by1) == "deny" and "HOUSE_RULES_UNATTENDED" not in _by1 and "unattended run" in _by1
       and _ua_dec(_sb1) == "deny" and "Refused, not asked" in _sb1 and "Approve to let it run" not in _sb1
       and "nobody answers" not in _sb1 else "FAIL",
       "round-2 side notes: a bypass refusal does not name the unattended switch, and a subagent refusal says Refused with no approve or timeout line")

_un4 = _ua_guard("verify-un4", env_extra=dict(_un_on, HOUSE_RULES_PROMPT_TIMEOUT="off"))
_un5 = _ua_guard("verify-un5", env_extra={"HOUSE_RULES_PROMPT_TIMEOUT": "off"})
report("PASS" if _ua_dec(_un4) == "deny" and "Refused, not asked" in _un4 and _ua_dec(_un5) == "ask" else "FAIL",
       "unattended: a guard ask is refused even with HOUSE_RULES_PROMPT_TIMEOUT=off; attended it stays an ask")


def _un_noask(tool, on):
    e = dict(os.environ)
    e.pop("HOUSE_RULES_UNATTENDED", None)
    e.update(_un_on if on else {})
    # cwd outside this repo, so its own design-loop stage (Build) does not leak into the case
    return run_hook("noask", json.dumps(dict(json.loads(_pt_tool(tool, {}, event="PreToolUse")), cwd=REPO_NONE)), env=e)


_un_n = [_un_noask(t, on) for t in ("AskUserQuestion", "ExitPlanMode") for on in (True, False)]
report("PASS" if _ua_dec(_un_n[0][1]) == "deny" and "nobody is there to answer" in _un_n[0][1]
       and _ua_dec(_un_n[2][1]) == "allow"  # #636: a plan-exit prompt is allowed when nobody is present
       and all(o[0] == 0 and o[1] == "" for o in (_un_n[1], _un_n[3])) else "FAIL",
       "noask: AskUserQuestion is denied and ExitPlanMode allowed when unattended; silent and exit 0 when not")

_bp = run_hook("noask", json.dumps({"hook_event_name": "PreToolUse", "cwd": REPO_NONE, "session_id": "bp", "tool_name": "AskUserQuestion",
                                    "tool_input": {}, "permission_mode": "bypassPermissions"}), env=dict(os.environ, HOUSE_RULES_UNATTENDED="off"))
_bd = run_hook("noask", json.dumps({"hook_event_name": "PreToolUse", "cwd": REPO_NONE, "session_id": "bp", "tool_name": "AskUserQuestion",
                                    "tool_input": {}, "permission_mode": "default"}), env=dict(os.environ, HOUSE_RULES_UNATTENDED="off"))
report("PASS" if _ua_dec(_bp[1]) == "deny" and "Choose the most reasonable reversible option" in _bp[1]
       and "carry on" in _bp[1] and _bd[1] == "" else "FAIL",
       "noask: bypassPermissions denies the question with the choose-and-carry-on reason; default mode is silent")
report("PASS" if _un_n[1][1] == "" and "no permission_mode" in _un_n[1][2] and _ua_dec(_un_n[0][1]) == "deny" else "FAIL",
       "noask: a payload with no permission_mode is announced on stderr and treated as attended; unattended still denies")

report("PASS" if all("noask" in merged_wiring("Pre", t)[0] for t in ("AskUserQuestion", "ExitPlanMode"))
                     and "noask" not in merged_wiring("Pre", "Bash")[0] else "FAIL",
       "hooks.json registers noask on AskUserQuestion|ExitPlanMode")

# --- #636: one test for who is present, at each old call site, one case per mode ---
_np_off = dict(os.environ, HOUSE_RULES_UNATTENDED="off")
_np_modes = [("unattended", "default", dict(_np_off, HOUSE_RULES_UNATTENDED="on"), True),
             ("bypass", "bypassPermissions", _np_off, True), ("auto", "auto", _np_off, False),
             ("normal", "default", _np_off, False), ("plan", "plan", _np_off, False),
             ("unknown", "somethingNew", _np_off, False)]
for _nm, _mode, _env, _gone in _np_modes:
    _o = run_hook("noask", json.dumps({"hook_event_name": "PreToolUse", "cwd": REPO_NONE, "session_id": "np", "tool_name": "AskUserQuestion",
                                       "tool_input": {}, "permission_mode": _mode}), env=_env)[1]
    report("PASS" if (_ua_dec(_o) == "deny") == _gone else "FAIL", "#636 noask, %s: question %s" % (_nm, "denied" if _gone else "left alone"))
    _o = _ua_guard("np-ask-" + _nm, extra={"permission_mode": _mode}, env_extra={"HOUSE_RULES_UNATTENDED": _env["HOUSE_RULES_UNATTENDED"]})
    report("PASS" if (_ua_dec(_o) == "deny") == _gone else "FAIL",
           "#636 guard ask (safe_git), %s: %s" % (_nm, "refused, not asked" if _gone else "still an ask"))
    _o = run_hook("guardwrite", json.dumps(dict(json.loads(guardwrite_payload(_gw_existing)), permission_mode=_mode)), env=_env)[1]
    report("PASS" if ('"permissionDecision"' not in _o) == _gone else "FAIL",
           "#636 whole-file Write (safe_git), %s: %s" % (_nm, "allowed with a note" if _gone else "refused"))
_o = run_hook("noask", json.dumps({"hook_event_name": "PreToolUse", "cwd": REPO_NONE, "session_id": "np", "tool_name": "ExitPlanMode",
                                   "tool_input": {}, "permission_mode": "bypassPermissions"}), env=_np_off)[1]
report("PASS" if _ua_dec(_o) == "allow" else "FAIL", "#636 ExitPlanMode is allowed when nobody is present (bypass)")
_o = run_hook("noask", json.dumps({"hook_event_name": "PreToolUse", "cwd": REPO_NONE, "session_id": "np", "tool_name": "mcp__goal__Pause_Goal",
                                   "tool_input": {}, "permission_mode": "default"}), env=_np_off)[1]
report("PASS" if _ua_dec(_o) == "deny" and "noask" in merged_wiring("Pre", "mcp__goal__pause_goal")[0] else "FAIL",
       "#636 the pause-goal tool is denied, and hooks.json wires it to noask")
_pt_pl = _pt_tool("Bash", {"command": "rm -rf /tmp/np-victim"})
_t0 = time.time()
_o = run_hook("prompttimer", _pt_pl, env=_pt_env(HOUSE_RULES_PROMPT_TIMEOUT="30", HOUSE_RULES_UNATTENDED="on"))[1]
_o2 = run_hook("prompttimer", _pt_tool("ExitPlanMode", {}), env=_pt_env(HOUSE_RULES_PROMPT_TIMEOUT="30", HOUSE_RULES_UNATTENDED="on"))[1]
report("PASS" if time.time() - _t0 < 10 and '"behavior":"deny"' in _o and "unattended run" in _o and '"behavior":"allow"' in _o2 else "FAIL",
       "#636 prompttimer: a permission prompt is denied at once when nobody is present; a plan-exit prompt is allowed")
_nf_d = tempfile.mkdtemp(prefix="np-switchfile-")


def _nf(tool, **ti):
    return _ua_dec(run_hook("commitgate", json.dumps({"session_id": "nf", "cwd": _nf_d, "tool_name": tool, "tool_input": ti}), env=_np_off)[1])


_nf_mode = os.path.join(_nf_d, ".claude", "house-rules-mode.json")
_nf_set = os.path.join(_nf_d, ".claude", "settings.json")
report("PASS" if _nf("Write", file_path=_nf_mode, content="{}") == "deny" and _nf("Edit", file_path=_nf_mode, old_string="a", new_string="b") == "deny"
       and _nf("Bash", command="echo '{\"unattended\":\"on\"}' > .claude/house-rules-mode.json") == "deny"
       and _nf("Bash", command="cat .claude/house-rules-mode.json") != "deny" else "FAIL",
       "#636 an agent write to the mode file is refused (Write, Edit, shell redirect); a read is not")
report("PASS" if _nf("Write", file_path=_nf_set, content='{"env":{"HOUSE_RULES_UNATTENDED":"on"}}') == "deny"
       and _nf("Bash", command="echo '{\"env\":{\"HOUSE_RULES_LOOP\":\"off\"}}' > .claude/settings.local.json") == "deny"
       and _nf("Write", file_path=_nf_set, content='{"theme":"dark"}') != "deny" else "FAIL",
       "#636 an agent write of a HOUSE_RULES_ key into .claude/settings.json is refused; other settings are not")

# --- unattended relaxations (the user approved them 2026-11-22): allowed with a note, strict when attended ---
_un_gw_on = run_hook("guardwrite", guardwrite_payload(_gw_existing), env=dict(os.environ, HOUSE_RULES_UNATTENDED="on"))[1]
_un_gw_off = run_hook("guardwrite", guardwrite_payload(_gw_existing),
                      env={k: v for k, v in os.environ.items() if k != "HOUSE_RULES_UNATTENDED"})[1]
report("PASS" if '"permissionDecision"' not in _un_gw_on and "UNATTENDED run" in _un_gw_on
       and os.path.basename(_gw_existing) in _un_gw_on and '"permissionDecision":"deny"' in _un_gw_off else "FAIL",
       "unattended: a whole-file Write is allowed with a note naming the file; attended it is still refused")

_un_cr_cmd = 'git commit --allow-empty -m "x\n\nCo-Authored-By: ' + 'Claude <noreply@anthropic.com>"'
_un_cr_pl = json.dumps({"session_id": "verify", "cwd": _u7, "tool_name": "Bash", "tool_input": {"command": _un_cr_cmd}})
_un_cr_on = run_hook("guard", _un_cr_pl, env=dict(_project_env(_u7), HOUSE_RULES_UNATTENDED="on"))[1]
_un_cr_off = run_hook("guard", _un_cr_pl, env=_project_env(_u7))[1]
report("PASS" if '"permissionDecision":"deny"' not in _un_cr_on and "credit rule was relaxed" in _un_cr_on
       and '"permissionDecision":"deny"' in _un_cr_off and "Remove every `Co-Authored-By:`" in _un_cr_off else "FAIL",
       "unattended: a Claude credit line is allowed with a note; attended the commit is still refused")
print("          on %s | off %s" % (_un_cr_on[-200:], _un_cr_off[:80]))
# round-1 C2: the credit-line commit rule across every mode (permission_mode in the payload, no switch)
_cr_res = {}
for _m in ("bypassPermissions", "auto", "default", "acceptEdits", "plan", ""):
    _pl = json.dumps(dict(json.loads(_un_cr_pl), **({"permission_mode": _m} if _m else {})))
    _cr_res[_m] = run_hook("guard", _pl, env=dict(_project_env(_u7), HOUSE_RULES_UNATTENDED="off"))[1]
report("PASS" if "credit rule was relaxed" in _cr_res["bypassPermissions"] and '"permissionDecision":"deny"' not in _cr_res["bypassPermissions"]
       and all('"permissionDecision":"deny"' in _cr_res[k] and "credit rule was relaxed" not in _cr_res[k]
               for k in ("auto", "default", "acceptEdits", "plan", "")) else "FAIL",
       "C2: the credit-line commit is relaxed only in bypass; auto, default, acceptEdits, plan and no mode still deny it")
# #643: a pull request body with a credit line is denied even with nobody present
_un_pr_cmd = "gh pr " + 'create --title T --body "Refs #5\n\nGenerated with [Claude Code](https://claude.com/claude-code)"'
_un_pr_pl = json.dumps({"session_id": "verify", "cwd": _u7, "tool_name": "Bash", "tool_input": {"command": _un_pr_cmd}})
_un_pr_on = run_hook("guard", _un_pr_pl, env=dict(_project_env(_u7), HOUSE_RULES_UNATTENDED="on"))[1]
_un_pr_off = run_hook("guard", _un_pr_pl, env=_project_env(_u7))[1]
report("PASS" if '"permissionDecision":"deny"' in _un_pr_on and '"permissionDecision":"deny"' in _un_pr_off
       and "credit rule was relaxed" not in _un_pr_on else "FAIL",
       "#643: a pull request body with a credit line is denied unattended and attended")


# --- #562: a background launch with no deadline is refused; an unchecked one is reported once ---
_bg_big, _bg_ok = (_wait_run("make", True, t) for t in (61000, 60000))
_bg_missing = run_hook("guard", json.dumps({"session_id": "wt", "cwd": _rr_dir, "tool_name": "Bash",
                       "tool_input": {"command": "make", "run_in_background": True}}),
                       env=env_in(_rr_dir, HOUSE_RULES_RERUNS="off"))[1]
_bgd = '"permissionDecision":"deny"'
report("PASS" if _bgd in _bg_missing and "60000" in _bg_missing and "waitfor.py" in _bg_missing else "FAIL",
       "bg deadline: a background command with no timeout is refused, naming 60000 ms and waitfor.py")
report("PASS" if _bgd in _bg_big and "60000" in _bg_big else "FAIL",
       "bg deadline: a timeout over the largest deadline is refused")
report("PASS" if _bgd not in _bg_ok else "FAIL", "bg deadline: a timeout inside the limit passes")
report("PASS" if _bgd in _wait_run("timeout 900 python x.py") else "FAIL", "bg deadline: a foreground timeout 900 is still refused")


def _bg_lines(name, check):
    rows = [json.dumps({"type": "user", "origin": {"kind": "human"}, "message": {"content": "go"}}),
            json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b1", "name": "Bash",
                        "input": {"command": "make", "run_in_background": True, "timeout": 600000}}]}}),
            json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b1",
                        "content": "Command running in background with ID: bk7x2. Output is being written to: /tmp/t/bk7x2.output"}]}})]
    if check:
        rows.append(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b2",
                    "name": "Read", "input": {"file_path": "/tmp/t/bk7x2.output"}}]}}))
    return _hand_transcript(name, rows)


def _bg_stop(path, sid):
    pl = json.dumps({"session_id": sid, "hook_event_name": "Stop", "stop_hook_active": False, "transcript_path": path,
                     "last_assistant_message": "ok"})
    env = dict(os.environ)
    env["HOUSE_RULES_COMMIT_CHECK"] = "off"
    return run_hook("handover", pl, env=env)[1]


_bg_sid = "bgnote-%d" % os.getpid()
_bg_u = _bg_lines("bg-unchecked", False)
_bg_first, _bg_again = _bg_stop(_bg_u, _bg_sid), _bg_stop(_bg_u, _bg_sid)
report("PASS" if "never checked" in _bg_first and "decision" not in _bg_first and "never checked" not in _bg_again
       else "FAIL", "bg note: an unchecked background task is reported once, not blocking, and not again")
_bg_w_env = env_in(_rr_dir, HOUSE_RULES_RERUNS="off", HOUSE_RULES_WAITS="off")
_bg_w_pl = json.dumps({"session_id": "wt", "cwd": _rr_dir, "tool_name": "Bash",
                       "tool_input": {"command": "make", "run_in_background": True}})
report("PASS" if _bgd not in run_hook("guard", _bg_w_pl, env=_bg_w_env)[1] else "FAIL",
       "bg switch: with HOUSE_RULES_WAITS=off a background launch with no timeout is allowed")
os.environ["HOUSE_RULES_WAITS"] = "off"
try:
    _bg_off_note = _bg_stop(_bg_lines("bg-unchecked-off", False), _bg_sid + "w")
finally:
    os.environ.pop("HOUSE_RULES_WAITS", None)
report("PASS" if "never checked" not in _bg_off_note else "FAIL",
       "bg switch: with HOUSE_RULES_WAITS=off no unchecked-wait note appears (unset: the cases above)")
report("PASS" if "never checked" not in _bg_stop(_bg_lines("bg-checked", True), _bg_sid + "c") else "FAIL",
       "bg note: a task whose output file was read is not reported")


def _bg_with(name, later):
    p = _bg_lines(name, False)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write("\n" + json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b9",
                 "name": later[0], "input": later[1]}]}}))
    return p


# #562 defect: only an actual run or a lookup counts, not a prompt that merely mentions waitfor.py
report("PASS" if "never checked" in _bg_stop(_bg_with("bg-agentprompt", ("Agent", {"prompt": "use scripts/waitfor.py"})), _bg_sid + "a") else "FAIL",
       "bg note: a later Agent prompt that mentions waitfor.py does not clear an unchecked launch")
report("PASS" if "never checked" not in _bg_stop(_bg_with("bg-bashwait", ("Bash", {"command": "python3 scripts/waitfor.py x"})), _bg_sid + "b") else "FAIL",
       "bg note: a later Bash command that runs waitfor.py clears it")
report("PASS" if "never checked" not in _bg_stop(_bg_with("bg-readout", ("Read", {"file_path": "/tmp/t/bk7x2.output"})), _bg_sid + "r") else "FAIL",
       "bg note: a later Read of the task's .output file clears it")

def _bg_redir(name, cmd, later):
    rows = [json.dumps({"type": "user", "origin": {"kind": "human"}, "message": {"content": "go"}}),
            json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b1", "name": "Bash",
                        "input": {"command": cmd, "run_in_background": True, "timeout": 600000}}]}}),
            json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b1",
                        "content": "started"}]}})]
    if later:
        rows.append(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b2",
                    "name": "Bash", "input": {"command": later}}]}}))
    return _hand_transcript(name, rows)


_bg_rcmd = 'python3 verify.py > part9.out 2>&1; echo "PRC=$?" >> part9.out'
report("PASS" if "never checked" not in _bg_stop(_bg_redir("bg-redir-read", _bg_rcmd, "grep FAIL part9.out"), _bg_sid + "d") else "FAIL",
       "bg note: a launch redirecting to a file that is later grep'd is not reported")
report("PASS" if "never checked" in _bg_stop(_bg_redir("bg-redir-none", _bg_rcmd, "ls"), _bg_sid + "e") else "FAIL",
       "bg note: a launch redirecting to a file that is never read is reported")
report("PASS" if "never checked" in _bg_stop(_bg_redir("bg-devnull", "make > /dev/null 2>&1", "echo x > /dev/null"), _bg_sid + "f") else "FAIL",
       "bg note: > /dev/null adds no token, so a later /dev/null mention does not clear a launch")
# wait-clocks false alarms: a refused background launch is not "unchecked"; `timeout N` counts only at command position
_bg_ref = _bg_lines("bg-refused", False)
with open(_bg_ref, encoding="utf-8") as _fh:
    _bg_rows = _fh.read().split("\n")
_bg_rows[2] = json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b1", "is_error": True,
                          "content": "This background command has no timeout, so nothing would stop it"}]}})
with open(_bg_ref, "w", encoding="utf-8") as _fh:
    _fh.write("\n".join(_bg_rows))
report("PASS" if "never checked" not in _bg_stop(_bg_ref, _bg_sid + "x") else "FAIL",
       "bg note: a launch the guard refused is not reported as unchecked")
report("PASS" if "never checked" in _bg_stop(_bg_lines("bg-allowed", False), _bg_sid + "y") else "FAIL",
       "bg note: an allowed unchecked launch is still reported")
_wd = '"permissionDecision":"deny"'
report("PASS" if _wd not in _wait_run('echo "raise timeout 20000 later"') and
       _wd not in _wait_run("cat <<'EOF'\nset timeout 20000\nEOF") else "FAIL",
       "wait guard: a mention of timeout 20000 in quoted text or a heredoc body is allowed")
report("PASS" if _wd in _wait_run("cd /x && timeout 1200 sleep 1") and _wd in _wait_run("timeout 900 x")
       and _wd not in _wait_run("timeout 45 x") else "FAIL",
       "wait guard: timeout 1200 after && and timeout 900 are refused, timeout 45 is allowed")

# #610: one-minute segments; a launch over 60 seconds needs a valid `Cannot split:` reason
_CS_OK = ("Cannot split: check: ran unity -version, one build; evidence: it returned one engine build with no stages; "
          "logic: one engine build has no seam to cut at, so segments are impossible; progress: tail of Editor.log each minute")
_CS_BAD = "Cannot split: it takes a while"
_cs_deny = lambda out: '"permissionDecision":"deny"' in out
_cs_long = _wait_run("python big.py", background=True, timeout=700000)
report("PASS" if _cs_deny(_cs_long) and "Cannot split: check:" in _cs_long and "evidence:" in _cs_long else "FAIL",
       "segments guard: a 700-second launch is refused and the message shows the Cannot split form to copy")
report("PASS" if not _cs_deny(_wait_run("python big.py", background=True, timeout=700000, description=_CS_OK)) else "FAIL",
       "segments guard: the same 700-second launch with a valid Cannot split reason passes")
report("PASS" if _cs_deny(_wait_run("python big.py", background=True, timeout=700000, description=_CS_BAD)) else "FAIL",
       "segments guard: a generic Cannot split reason is refused")
report("PASS" if _cs_deny(_wait_run("dotnet test", background=True, timeout=None)) or
       _cs_deny(run_hook("guard", json.dumps({"session_id": "wt", "cwd": _rr_dir, "tool_name": "Bash",
                "tool_input": {"command": "dotnet test", "run_in_background": True}}), env=env_in(_rr_dir, HOUSE_RULES_RERUNS="off"))[1]) else "FAIL",
       "segments guard: a known long runner in the background with no timeout is refused")
_cs_fg = run_hook("guard", json.dumps({"session_id": "wt", "cwd": _rr_dir, "tool_name": "Bash",
                "tool_input": {"command": "dotnet test"}}), env=env_in(_rr_dir, HOUSE_RULES_RERUNS="off"))[1]
report("PASS" if not _cs_deny(_cs_fg) else "FAIL",
       "segments guard: a foreground known long runner with no timeout is let through (#674: the tool stops it at 2 minutes)")


# === plugin hardening, lane A (#674): each bypass named in the review is a case here ==========
# docs/qa/review-ajsclaudecodetools-2026-12-06/report.md names the findings: R1 = reviewer 1, R2 = reviewer 2,
# R4 = reviewer 4. "Refused" means the guard denies it (or, for git's own hooks, git exits non-zero).
_HD_CREDIT = "Co-Authored-By: " + "Claude <noreply@" + "anthropic.com>"


def _hd_git(d, *args, env=None, check=True):
    return subprocess.run(["git", "-C", d] + list(args), capture_output=True, text=True, env=env, check=check)


def _hd_repo(name, branch, owner="Ajw2003"):
    """A real repo with one commit: a.txt changed and uncommitted, notes.txt untracked, dist/ untracked output."""
    d = os.path.join(_FIXTURE_ROOT, "hd-" + name)
    subprocess.run(["git", "init", "-q", "-b", branch, d], check=True)
    if owner:
        _hd_git(d, "remote", "add", "origin", "https://github.com/%s/%s" % (owner, name))
    for rel, text in (("a.txt", "one\n"), (".gitignore", ".env\n"), ("src/keep.py", "x = 1\n")):
        os.makedirs(os.path.dirname(os.path.join(d, rel)) or d, exist_ok=True)
        with open(os.path.join(d, rel), "w", encoding="utf-8") as f:
            f.write(text)
    _hd_git(d, "add", "-A")
    _hd_git(d, "commit", "-q", "-m", "base")
    for rel, text in (("a.txt", "one\ntwo\n"), ("notes.txt", "aj's own notes\n"), (".env", "SECRET=1\n"),
                      ("dist/app.js", "built\n"), ("work/draft.txt", "unsaved\n"), ("msg.txt", "x\n\n" + _HD_CREDIT + "\n")):
        os.makedirs(os.path.dirname(os.path.join(d, rel)) or d, exist_ok=True)
        with open(os.path.join(d, rel), "w", encoding="utf-8") as f:
            f.write(text)
    return d


_HD_MAIN = _hd_repo("main-repo", "main")
_HD_OWN = _hd_repo("own-repo", "AjsAgent/hd")
_HD_OTHER = _hd_repo("other-repo", "AjsAgent/hd", owner="someone-else")


def _hd_guard(cmd, where, env_extra=None, **ti_extra):
    ti = {"command": cmd}
    ti.update(ti_extra)
    pl = {"session_id": "verify-hd", "cwd": where, "tool_name": "Bash", "tool_input": ti}
    return run_hook("guard", json.dumps(pl), env=env_in(where, HOUSE_RULES_RERUNS="off", **(env_extra or {})))[1]


def _hd_case(want, cmd, where, title, cite=None, env_extra=None, **ti_extra):
    out = _hd_guard(cmd, where, env_extra, **ti_extra)
    got = _ua_dec(out)
    ok = (got == "deny") if want == "refused" else (got != "deny")
    if ok and cite and cite not in out:
        ok = False
    report("PASS" if ok else "FAIL", "hardening: %s is %s (%s)" % (cmd.replace("\n", " \\n ")[:70], want, title))
    if not ok:
        print("          got %s%s: %s" % (got, "" if not cite else ", wanted %r cited" % cite, out[:300]))


# R1 finding 2: a command that backgrounds itself escapes the wait timeout.
for _c in ("nohup npm run build > build.log 2>&1 &", "setsid npm run build &"):
    _hd_case("refused", _c, _HD_OWN, "R1 finding 2", cite="run_in_background")
# R1 finding 1: a long runner's name as a word, not the command, is not a long runner.
for _c in ("echo pytest is great", "grep -n foo scripts/verify.py"):
    _hd_case("allowed", _c, _HD_OWN, "R1 finding 1")
_hd_case("refused", "pytest -q", _HD_OWN, "a long runner launched in the background with no timeout", run_in_background=True)
# R4 finding 6: a build inside the 60-second limit, in the foreground and the background (the limit stays 60).
_hd_case("allowed", "npm run build", _HD_OWN, "R4 finding 6, foreground", timeout=45000)
_hd_case("allowed", "npm run build", _HD_OWN, "R4 finding 6, background", timeout=45000, run_in_background=True)
_hd_case("allowed", "npm run build", _HD_OWN, "HOUSE_RULES_WAITS=off lifts the foreground limit too",
         env_extra={"HOUSE_RULES_WAITS": "off"}, timeout=900000)

# R2 finding 4: every spelling of a force push.
for _c in ("git push -fu origin AjsAgent/hd", "git push -uf origin AjsAgent/hd", "git push origin +AjsAgent/hd",
           "git push origin +HEAD", "git push origin '+refs/heads/*:refs/heads/*'", "git push origin +HEAD:AjsAgent/hd"):
    _hd_case("refused", _c, _HD_OWN, "R2 finding 4")

# R2 finding 5: routes onto main that git's own hooks never see, and GitHub merges.
for _c in ("git commit-tree HEAD^{tree} -p HEAD -m x", "git update-ref refs/heads/main HEAD~1", "git pull origin main",
           "git\tcommit -m x", "git commit --no-verify -m x"):
    _hd_case("refused", _c, _HD_MAIN, "R2 finding 5, on main")
_hd_case("allowed", "git pull --ff-only origin main", _HD_MAIN, "a fast-forward-only pull makes no commit")
_hd_case("refused", "git update-ref refs/heads/main HEAD", _HD_OWN, "R2 finding 5, main named from another branch")
_hd_case("refused", "git commit --no-verify -m x", _HD_OWN, "R2 finding 5, --no-verify skips git's own hooks")
_hd_case("refused", "git config core.hooksPath /dev/null", _HD_OWN, "switching git's hooks off")
for _c in ("gh pr merge 5 --squash", "gh api -X PUT repos/o/r/pulls/5/merge",
           "gh api repos/o/r/git/refs/heads/main -X PATCH -f sha=abc -F force=true"):
    _hd_case("refused", _c, _HD_OWN, "R2 finding 5, GitHub merge or ref write")

# R2 finding 10: deleting a branch or a repo through GitHub.
for _c in ("gh api -X DELETE repos/o/r/git/refs/heads/main", "gh repo delete o/r --yes",
           "gh api --method DELETE repos/o/r"):
    _hd_case("refused", _c, _HD_OWN, "R2 finding 10")

# R2 finding 6: deletes and overwrites the guard did not read. a.txt is tracked and changed.
for _c in ("python3 -c \"import os; os.remove('a.txt')\"", "python3 -c 'import shutil; shutil.rmtree(\"src\")'",
           "\\rm a.txt", "\"rm\" a.txt", "'rm' -f a.txt", "find . -name '*.txt' | xargs rm", "shred -u a.txt",
           "rsync -a --delete src/ backup/", "mv a.txt /dev/null", "cp /dev/null a.txt",
           "dd if=/dev/zero of=a.txt bs=1 count=0", "echo hi > a.txt", "cat > a.txt <<'EOF'\nnew\nEOF",
           "git reflog delete HEAD@{1}", "git gc --prune=now", "git reflog expire --expire=now --all"):
    _hd_case("refused", _c, _HD_OWN, "R2 finding 6")
_hd_case("allowed", "echo hi > fresh.txt", _HD_OWN, "a redirect into a new file loses nothing")
_hd_case("allowed", "echo hi > src/keep.py", _HD_OWN, "a redirect over a committed, unchanged file: git has it")
_hd_case("allowed", "python3 -c 'print(1)' > /dev/null 2>&1", _HD_OWN, "a redirect to /dev/null")
# R4 finding 5: removing untracked build output.
_hd_case("allowed", "rm -rf dist", _HD_OWN, "R4 finding 5")
_hd_case("refused", "rm -rf work", _HD_OWN, "a folder of uncommitted work that is not build output stays refused")

# R2 finding 8: local paths in pull request and issue text.
for _c in ("gh pr create --base main --title t --body 'Refs #1. See /home/aj/notes.txt'",
           "gh issue create --title t --body 'Part of #1. Log at C:\\Users\\aj\\log.txt'",
           "gh pr edit 5 --body 'Refs #1. Built in /Users/aj/proj'",
           "gh issue comment 5 --body 'see /root/work/x.md'"):
    _hd_case("refused", _c, _HD_OWN, "R2 finding 8", cite="local path")
_hd_case("allowed", "gh issue comment 5 --body 'see docs/plans/x.md'", _HD_OWN, "a repo-relative path is fine")


def _hd_mcp(tool, args):
    pl = {"session_id": "verify-hd", "cwd": _HD_OWN, "tool_name": "mcp__github__" + tool, "tool_input": args}
    return run_hook("guardgithub", json.dumps(pl), env=env_in(_HD_OWN))[1]


for _tool, _args, _why in (
        ("create_pull_request", {"owner": "Ajw2003", "repo": "r", "title": "t", "body": "Refs #1, from /home/aj/x",
                                 "head": "AjsAgent/hd", "base": "main"}, "R2 finding 8, MCP pull request"),
        ("issue_write", {"owner": "Ajw2003", "repo": "r", "method": "create", "title": "t",
                         "body": "Part of #1. Path C:\\Users\\aj\\x"}, "R2 finding 8, MCP issue"),
        ("merge_pull_request", {"owner": "Ajw2003", "repo": "r", "pullNumber": 5}, "R2 finding 5, MCP merge"),
        ("push_files", {"owner": "Ajw2003", "repo": "r", "branch": "refs/heads/main", "message": "x",
                        "files": [{"path": "a", "content": "b"}]}, "R2 finding 5, MCP write to refs/heads/main"),
        ("delete_file", {"owner": "Ajw2003", "repo": "r", "branch": "main", "path": "a", "message": "x"},
         "R2 finding 5, MCP delete on main")):
    _o = _hd_mcp(_tool, _args)
    report("PASS" if _ua_dec(_o) == "deny" else "FAIL", "hardening: GitHub tool %s is refused (%s)" % (_tool, _why))
    if _ua_dec(_o) != "deny":
        print("          got: %s" % _o[:300])
_hj_pre = read(HOOKS_JSON).split('"PreToolUse"')[1].split('"Stop"')[0]
report("PASS" if "merge_pull_request" in _hj_pre and "delete_file" in _hj_pre else "FAIL",
       "hardening: hooks.json sends the GitHub tool's merge and delete-file calls to the guard")

# R2 finding 12: Claude credit on every route, checked only in aj's repos.
for _c in ("git commit --file=msg.txt", "git commit -F msg.txt", "git commit -t msg.txt", 'git commit -m "$(cat msg.txt)"',
           "git commit -F - <<'EOF'\nx\n\n" + _HD_CREDIT + "\nEOF",
           "git merge -m 'x " + _HD_CREDIT + "' feature",
           "git tag -a v1 -m 'Generated with " + "Claude Code'",
           "gh api repos/o/r/git/commits -f message='" + _HD_CREDIT + "' -f tree=abc",
           "GIT_COMMITTER_NAME=Claude git commit -m x"):
    _hd_case("refused", _c, _HD_OWN, "R2 finding 12")
_hd_case("allowed", "git commit -F msg.txt", _HD_OTHER, "the credit check runs only in aj's repos")


# R2 finding 11: the full-rewrite guard.
def _hd_write(path, session="verify-hd-w", where=_HD_OWN):
    pl = {"session_id": session, "cwd": where, "tool_name": "Write", "tool_input": {"file_path": path, "content": "new\n"}}
    return _ua_dec(run_hook("guardwrite", json.dumps(pl), env=env_in(where))[1])


os.symlink(os.path.join(_HD_OWN, "src", "keep.py"), os.path.join(_HD_OWN, "link.py"))
for _rel, _why in (("notes.txt", "an untracked file the agent did not make"), (".env", "a git-ignored file"),
                   ("link.py", "a symlink onto a tracked file")):
    _d = _hd_write(os.path.join(_HD_OWN, _rel))
    report("PASS" if _d == "deny" else "FAIL", "hardening: whole-file Write over %s is refused (R2 finding 11)" % _why)
_hd_new = os.path.join(_HD_OWN, "made-here.txt")
_first = _hd_write(_hd_new)
with open(_hd_new, "w", encoding="utf-8") as _f:
    _f.write("first\n")
_second = _hd_write(_hd_new)
report("PASS" if _first != "deny" and _second != "deny" else "FAIL",
       "hardening: a file the agent made this session can be rewritten whole (first %s, again %s)" % (_first, _second))
report("PASS" if _hd_write(_hd_new, session="verify-hd-other") == "deny" else "FAIL",
       "hardening: another session's file is not this session's to rewrite")

# R2 finding 24: an exempted git write gets no "allow", so Claude Code's own prompt still applies.
_hd_ex = _hd_guard("git commit -m x", _HD_OWN)
report("PASS" if '"permissionDecision":"allow"' not in _hd_ex else "FAIL",
       "hardening: a commit on the agent's own branch returns no allow decision")

# Git's own hooks: installed at session start in aj's repos; refuse main and force pushes on every route.
_hd_bare = os.path.join(_FIXTURE_ROOT, "hd-origin.git")
subprocess.run(["git", "init", "-q", "--bare", _hd_bare], check=True)
_HD_GH = _hd_repo("hooks-repo", "main")
_hd_git(_HD_GH, "config", "remote.origin.pushurl", _hd_bare)
_hd_git(_HD_GH, "push", "-q", "origin", "main")
_hc, _ho, _he = run_hook("githooks", json.dumps({"session_id": "verify-hd", "cwd": _HD_GH, "hook_event_name": "SessionStart"}),
                         env=env_in(_HD_GH))
_hooks_dir = os.path.join(_HD_GH, ".git", "hooks")
report("PASS" if all(os.path.isfile(os.path.join(_hooks_dir, n)) for n in ("pre-commit", "pre-push")) else "FAIL",
       "hardening: session start writes git's pre-commit and pre-push hooks in aj's repo")
print("          githooks said: %s %s" % (_ho.strip()[:200], _he.strip()[:200]))
_hd_env = dict(os.environ, CLAUDECODE="1")
_r = subprocess.run(["git", "-C", _HD_GH, "-c", "alias.ci=commit", "ci", "--allow-empty", "-q", "-m", "x"],
                    capture_output=True, text=True, env=_hd_env)
report("PASS" if _r.returncode != 0 else "FAIL", "hardening: a commit on main through a git alias is refused by git's hook (R2 finding 5)")
_r = subprocess.run([sys.executable, "-c", "import subprocess,sys; sys.exit(subprocess.run(['git','commit','--allow-empty',"
                     "'-q','-m','x']).returncode)"], cwd=_HD_GH, capture_output=True, text=True, env=_hd_env)
report("PASS" if _r.returncode != 0 else "FAIL", "hardening: a commit on main from a Python subprocess is refused by git's hook (R2 finding 5)")
_hd_git(_HD_GH, "switch", "-q", "-c", "AjsAgent/hooks")
_hd_git(_HD_GH, "commit", "-q", "--allow-empty", "-m", "on my branch", env=_hd_env, check=False)
_r = _hd_git(_HD_GH, "push", "-q", "origin", "AjsAgent/hooks", env=_hd_env, check=False)
report("PASS" if _r.returncode == 0 else "FAIL", "hardening: an ordinary push of the agent's branch goes through git's hooks (%s)" % _r.stderr.strip()[:120])
_hd_git(_HD_GH, "commit", "-q", "--amend", "--allow-empty", "-m", "rewritten", env=_hd_env, check=False)
_r = _hd_git(_HD_GH, "push", "-q", "origin", "+AjsAgent/hooks", env=_hd_env, check=False)
report("PASS" if _r.returncode != 0 else "FAIL", "hardening: a force push through a + refspec is refused by git's pre-push hook")
_r = _hd_git(_HD_GH, "push", "-q", "origin", "HEAD:main", env=_hd_env, check=False)
report("PASS" if _r.returncode != 0 else "FAIL", "hardening: a push to main is refused by git's pre-push hook")
_hd_ref = "refs/house-rules/saves/AjsAgent/hooks/abc"
_hd_git(_HD_GH, "update-ref", _hd_ref, "HEAD")
_hd_git(_HD_GH, "push", "-q", "--force", "origin", "%s:%s" % (_hd_ref, _hd_ref), env=_hd_env, check=False)
_hd_git(_HD_GH, "update-ref", _hd_ref, "HEAD~1")
_r = _hd_git(_HD_GH, "push", "-q", "--force", "origin", "%s:%s" % (_hd_ref, _hd_ref), env=_hd_env, check=False)
report("PASS" if _r.returncode == 0 else "FAIL", "hardening: an autosave force push to refs/house-rules/saves/ goes through with git's hooks installed (%s)" % _r.stderr.strip()[:120])
subprocess.run(["git", "-C", _HD_GH, "switch", "-q", "main"], capture_output=True)
_r = subprocess.run(["git", "-C", _HD_GH, "commit", "-q", "--allow-empty", "-m", "aj by hand"], capture_output=True,
                    env={k: v for k, v in os.environ.items() if k != "CLAUDECODE"})
report("PASS" if _r.returncode == 0 else "FAIL", "hardening: git's hooks leave aj's own commits alone (no CLAUDECODE in the environment)")
run_hook("githooks", json.dumps({"session_id": "verify-hd", "cwd": _HD_OTHER}), env=env_in(_HD_OTHER))
report("PASS" if not os.path.exists(os.path.join(_HD_OTHER, ".git", "hooks", "pre-commit")) else "FAIL",
       "hardening: git's hooks are not written in a repo aj does not own")
report("PASS" if '"githooks"' in read(HOOKS_JSON) or "run.sh\\\" githooks" in read(HOOKS_JSON) else "FAIL",
       "hardening: hooks.json runs githooks at session start")

# Handoff block: only where docs/5-today/ exists and the branch has a remote; reported everywhere else.
_hd_ho = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, %r); from house_rules import safe_git; "
                         "print(repr(safe_git.handover_handoff_check(['a.txt'], False, %r)))" % (HERE, _HD_OWN)],
                        capture_output=True, text=True, env=dict(os.environ, HOUSE_RULES_HANDOFF="on"))
report("PASS" if _hd_ho.stdout.strip() == "''" else "FAIL",
       "hardening: no handoff block in a repo with no docs/5-today/ (got %s)" % (_hd_ho.stdout.strip() or _hd_ho.stderr.strip()[-200:]))

finish()
