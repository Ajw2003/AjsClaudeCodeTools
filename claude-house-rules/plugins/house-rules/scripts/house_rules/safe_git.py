"""house_rules.safe_git - the safe git part (#358, step 2b of #340): the destructive and branch guard,
guardwrite, branchnudge, prompttimer, the credit (attribution) check and creditcheck, the GitHub-tool
guard, the commit-obligation helpers and the session-start agent branch and identity notes. Moved
verbatim from hook.py; docs/4-systems/plugin-restructure.md, "Step 2b", says what moved and why.

Imports only from house_rules.core. Where guard needs code that belongs to another part (the
issue workflow's author and issue guards, the docs check, the GitHub tool's issue checks) it loops
over a core link list that part registers on; none of them is imported here.
"""

import hashlib
import json
import os
import posixpath
import re
import sys
import tempfile
import time

from house_rules import core, waits
from house_rules.core import *  # noqa: F401,F403
from house_rules.core import (  # noqa: F401
    _COMMAND_VALUE_RE,
    _COMMIT_ALL_RE,
    _GH_PREFIX,
    _GIT,
    _GIT_COMMIT_RE,
    _PROMPT_VALUE_RE,
    _PR_BODY_FILE_RE,
    _STATEMENT_SPLIT_RE,
    _TOGGLE_OFF,
    _TRANSCRIPT_RE,
    _ag,
    _apply_assigns,
    _write_atomic,
    _attribution_enabled,
    _branch_advice,
    _command_dir,
    _commit_check_enabled,
    _common_git_dir,
    _decoded_command,
    _dirty_paths,
    _extract_file_path,
    _field,
    _git_author_ident,
    _git_dir,
    _is_claude_identity,
    _is_relayed_prompt,
    _parse_status_porcelain,
    _payload_cwd,
    _read_and_clear_outdated_marker,
    _read_text,
    _time,
    _uncommitted_among,
    _vc_session_id,
    _waiting_load,
    _waiting_path,
    _waiting_update,
    _written_since_last_user_message,
)


# ---------------------------------------------------------------------------------------
# guard — PreToolUse on Bash / PowerShell. Fails closed and loud.
# ---------------------------------------------------------------------------------------

# The 14 guard patterns, ported character-for-character from guard.sh's grep -E regexes to
# Python re syntax. [[:alnum:]] -> [0-9A-Za-z] (never \w — the patterns list "_" separately).
# The subject is the JSON-encoded command, so a new line or tab before a word reads as the two
# characters \n or \t; _LINE_START accepts those as a word start, or `ls` + newline + `rm` slips by (#200).
_LINE_START = r"\\[nrt]|"

# #292: the background-work patterns (hidden windows, Start-Process, background jobs, nohup/setsid/
# disown, a trailing &, a wait piped through tail/head) and the process-kill pattern were removed:
# none of them changes a branch or deletes saved work, so none of them stops the agent any more.


# Marks a git write that runs unasked on any branch except the repo's default branch, and is
# refused outright on the default branch: that branch only changes through a pull request (#197).
BRANCH_WRITE = "branch-write"
# Marks a destructive pattern that runs unasked only off the default branch AND when everything
# it could lose is already saved elsewhere: a clean tree and every commit on a remote (#153).
SAVED = "saved-work-exempt"

# #477: one statement's worth of text in the JSON-encoded subject, stopping at ;, &, | and an encoded new line.
_STMT = r"(?:(?!\\n)[^;&|])*"
# gh as a command word in the JSON-encoded subject (a quote, a separator or a path may come before it).
_GH_WORD = r"(?<![\w.-])gh\s+"

GUARD_R3 = [
    # Force-pushing rewrites history that was already backed up, and --all/--mirror push (or
    # delete) every branch, the default one included, so they ask on every branch.
    (
        # Plugin hardening (#674, R2 finding 4): -fu / -uf and a `+` refspec force too.
        _GIT + r"push\b" + _STMT + r"(--force|--force-with-lease|--mirror|--all|(^|\s)-[A-Za-z]*f[A-Za-z]*([^0-9A-Za-z-]|$)"
        r"|(\s|'|\\\")\+[^\s])",
        "rewrites remote history or pushes every branch (force push, --all, --mirror)",
    ),
    (
        _GIT + r"push\b.*(--delete|(^|\s)-d(\s|$)|\s:[^\s:]+)",
        "deletes a branch on the remote (push --delete)",
    ),
    (
        _GIT + r"push([^0-9A-Za-z-]|$)",
        "reaches a remote (push)",
        BRANCH_WRITE,
    ),
    (
        _GIT + r"commit([^0-9A-Za-z-]|$)",
        "writes history (commit)",
        BRANCH_WRITE,
    ),
    # Plugin hardening (#674, R2 finding 5): these write history without running git's own hooks, and a
    # pull that may merge makes a commit too; --ff-only only moves the branch to what the remote has.
    (
        _GIT + r"(commit-tree|update-ref)([^0-9A-Za-z-]|$)",
        "writes history without git's hooks (commit-tree / update-ref)",
        BRANCH_WRITE,
    ),
    (
        _GIT + r"pull(?!" + _STMT + r"--ff-only)([^0-9A-Za-z-]|$)",
        "adds commits from a remote (pull without --ff-only)",
        BRANCH_WRITE,
    ),
    # git's own pre-commit and pre-push hooks are part of the guard (githooks.py), so skipping them is refused.
    (
        _GIT + r"((commit|merge|am|rebase|cherry-pick|revert|push)\b" + _STMT + r"\s--no-verify\b|commit\b" + _STMT
        + r"\s-[A-Za-z]*n[A-Za-z]*(\s|\\\"|$))|" + _GIT + r"config\b" + _STMT + r"core\.hooksPath|-c\s*[\"']?core\.hooksPath",
        "skips or switches off git's own hooks (--no-verify, core.hooksPath)",
    ),
    (
        _GH_WORD + r"pr\s+merge\b|" + _GH_WORD + r"api\b" + _STMT + r"/pulls/\d+/merge\b",
        "merges a pull request (gh pr merge, or gh api .../merge)",
    ),
    (
        _GH_WORD + r"repo\s+delete\b|" + _GH_WORD + r"api\b" + _STMT + r"(\s-X\s*|\s--method[=\s]\s*)DELETE\b",
        "deletes on GitHub (gh repo delete, or gh api with DELETE)",
    ),
    (
        _GH_WORD + r"api\b(?=" + _STMT + r"git/refs/heads/(main|master)\b)(?=" + _STMT
        + r"(\s-X\s*(PATCH|POST|PUT)|\s--method[=\s]\s*(PATCH|POST|PUT)|\s-[fF]\s|\s--(raw-)?field\b|\s--input\b))",
        "moves the default branch through the GitHub API (gh api .../git/refs/heads/main)",
    ),
    # These add or replay commits; the old ones stay in the reflog and on the remote, so off the
    # default branch nothing is lost (#197).
    (
        _GIT + r"(merge|cherry-pick|revert|rebase|am|apply)([^0-9A-Za-z-]|$)",
        "adds or replays commits (merge / cherry-pick / revert / rebase / am / apply)",
        BRANCH_WRITE,
    ),
    # reset only loses work that is not saved elsewhere, so off the default branch with a clean
    # tree and every commit pushed it runs unasked (SAVED, #153).
    (
        _GIT + r"reset([^0-9A-Za-z-]|$)",
        "discards work (reset)",
        SAVED,
    ),
    # clean can remove ignored files that exist nowhere else; filter-branch rewrites every commit.
    (
        _GIT + r"(clean|filter-branch)([^0-9A-Za-z-]|$)",
        "deletes untracked files or rewrites all history (clean / filter-branch)",
    ),
    (
        _GIT + r"branch\s+(.*\s)?((?-i:-D)|--delete\s+--force|--force\s+--delete)(\s|$)",
        "deletes a local branch even if its work is not merged (branch -D)",
    ),
]


GUARD_R4 = [
    (
        # Was -r/-f only, so a plain `rm styles.css` - no recursive or force flag needed to
        # delete a single existing file - slipped through unasked. Deleting one file this way is
        # exactly the mechanism behind the CSS-file regression this rule now also has to catch.
        # #477 (A3): /bin/rm and /usr/bin/rm, and unlink, delete the same way.
        # Plugin hardening (#674): `xargs rm` with nothing after it deletes what is piped in.
        r"(^|" + _LINE_START + r"[^0-9A-Za-z_./-]|/bin/)(rm|unlink)(\s+\S|\s*[;&|)\"]|\s*\\n|\s*$)",
        "deletes one or more files",
    ),
    (r"Remove-Item", "deletes files (Remove-Item)"),
    (r"(del|erase)\s+/[fqs]|rmdir\s+/s", "deletes files (del /f or rmdir /s)"),
    (r"\bfind\b" + _STMT + r"\s-delete\b", "deletes files (find -delete)"),
    # Plugin hardening (#674, R2 finding 6): deletes and overwrites the patterns above never read.
    (r"python[\d.]*(\.exe)?\b.*(os\.(remove|unlink|rmdir|removedirs|truncate)\b|shutil\.rmtree\b|\.unlink\(|\.rmdir\()",
     "deletes files from inline Python (os.remove, shutil.rmtree)"),
    (r"(?<![\w.-])shred\s", "destroys a file's contents (shred)"),
    (r"(?<![\w.-])rsync\b" + _STMT + r"\s--(delete|remove-source-files)", "deletes files at either end (rsync --delete)"),
    (r"(?<![\w.-])mv\b" + _STMT + r"\s/dev/null\b", "deletes a file by moving it onto /dev/null"),
    (r"(?<![\w.-])cp\b" + _STMT + r"\s/dev/null\s", "empties a file by copying /dev/null over it"),
    (r"(?<![\w.-])dd\b" + _STMT + r"\sof=(?!/dev/null)", "overwrites a file (dd of=)"),
    (_GIT + r"(reflog\s+(delete|expire)\b|gc\b" + _STMT + r"--prune=(now|all)\b)",
     "deletes the history that lost work comes back from (reflog delete / expire, gc --prune=now)"),
    (
        # #477 (A3): a statement that is only a redirect (`: > f`, `> f`, `true > f`) empties the file.
        r"Clear-Content|truncate\s+-s|(:\s*\"|\\[nrt]|[;|(]|&&)\s*(?::|true)?\s*>(?![>&])\s*[^\s>&]",
        "truncates or overwrites file contents in place",
    ),
    (
        # #477 (A4): `checkout HEAD -- f`, `checkout -f` and `switch -f` discard edits too. #478 (H2):
        # `restore --staged` only takes a file out of the next commit, unless it also names --worktree.
        _GIT + r"(checkout\b" + _STMT + r"(\s--(\s|\"|$)|\s-f\b|--force)|checkout\s+\.(\s|\"|$)"
        r"|switch\b" + _STMT + r"(\s-f\b|--force|--discard-changes)"
        r"|restore\b(?!" + _STMT + r"(\s--staged\b|\s-S\b))|restore\b" + _STMT + r"(\s--worktree\b|\s-W\b))",
        "throws away uncommitted edits to a file (git checkout -- / git restore)",
        SAVED,
    ),
    (
        _GIT + r"worktree\s+remove\b" + _STMT + r"(\s--force\b|\s-f\b)",
        "deletes a worktree with its uncommitted changes (git worktree remove --force)",
    ),
    (
        _GIT + r"stash\s+(drop|clear)([^0-9A-Za-z-]|$)",
        "deletes stashed work permanently (git stash drop / clear)",
    ),
]

GUARD_BUCKETS = [
    ("Commit constantly on my own branches, never on theirs", GUARD_R3),
    ("Never take a destructive action without checking first", GUARD_R4),
]

# #291: a destructive action is refused outright, and the refusal names the safe way to do the job.
# aj is asked only when the command's description cites a source proving no safe way exists.
_DELETE_REASONS = ("deletes one or more files", "deletes files (Remove-Item)", "deletes files (del /f or rmdir /s)")
SAFE_WAYS = {
    "rewrites remote history or pushes every branch (force push, --all, --mirror)":
        "push a new branch instead: `git push -u origin AjsAgent/<topic>`",
    "deletes a branch on the remote (push --delete)": "leave the branch for aj to delete",
    "deletes a local branch even if its work is not merged (branch -D)": "leave the branch for aj to delete",
    "discards work (reset)": "commit the work on a new branch first (`git switch -c AjsAgent/<topic>`, then commit)",
    "deletes untracked files or rewrites all history (clean / filter-branch)":
        "for clean, move the files into a `_to_delete/` folder; for filter-branch, rewrite on a copy branch "
        "(`git branch <name>-copy`)",
    "truncates or overwrites file contents in place": "write a new file beside it",
    "throws away uncommitted edits to a file (git checkout -- / git restore)":
        "commit the work on a new branch first (`git switch -c AjsAgent/<topic>`, then commit)",
    "deletes stashed work permanently (git stash drop / clear)": "keep the stash",
    "deletes a worktree with its uncommitted changes (git worktree remove --force)":
        "run `git worktree remove <path>` without --force: git refuses it while the worktree has changes, "
        "so commit them first",
    # #479 (U4): a move frees no disk space, so the refusal names the deletes that do go through.
    "recursive": ("`rm -r` goes through for a folder under /tmp or ~/.cache, a git-ignored `node_modules`, "
                  "`__pycache__`, `.venv`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `dist`, `build`, "
                  "`.next` or `target`, and a folder whose files are all committed and unchanged. For a helper's "
                  "worktree, run `git worktree remove <path>`, which git refuses while it holds changes. "
                  "Anything else: move the folder into a `_to_delete/` folder"),
    "deletes files (find -delete)": ("delete the files by name with `rm <file>` (a committed, unchanged file goes "
                                     "through), or move them into a `_to_delete/` folder"),
    "unsaved": "move the file into a `_to_delete/` folder instead",
    "deletes files from inline Python (os.remove, shutil.rmtree)":
        "delete the files by name with `rm <file>` (a committed, unchanged file goes through), or move them into "
        "a `_to_delete/` folder",
    "destroys a file's contents (shred)": "move the file into a `_to_delete/` folder",
    "deletes files at either end (rsync --delete)": "sync without --delete into a new folder",
    "deletes a file by moving it onto /dev/null": "move the file into a `_to_delete/` folder",
    "empties a file by copying /dev/null over it": "write a new file beside it",
    "overwrites a file (dd of=)": "write to a new file beside it",
    "deletes the history that lost work comes back from (reflog delete / expire, gc --prune=now)":
        "leave the reflog and unreachable objects alone; git expires them on its own schedule",
    "overwrites a file with uncommitted changes (a > redirect)":
        "commit the file first, or write the output to a new file beside it",
    "writes history without git's hooks (commit-tree / update-ref)":
        "commit with `git commit` on your own branch, so git's hooks run",
    "adds commits from a remote (pull without --ff-only)":
        "on the default branch, `git pull --ff-only`; to combine work, do it on a new branch (`git switch -c AjsAgent/<topic>`)",
    "skips or switches off git's own hooks (--no-verify, core.hooksPath)":
        "run it without --no-verify and leave core.hooksPath alone; git's hooks are part of the guard",
    "merges a pull request (gh pr merge, or gh api .../merge)":
        "leave the merge to aj: say in your reply that the pull request is ready",
    "deletes on GitHub (gh repo delete, or gh api with DELETE)": "leave it for aj to delete",
    "moves the default branch through the GitHub API (gh api .../git/refs/heads/main)":
        "push a branch and open a pull request",
    "not mine": "make a new branch and commit there: `git switch -c AjsAgent/<topic>`",
}
_NO_SAFE_WAY_RE = re.compile(r"\bno safe way:\s*(\S.*)", re.IGNORECASE)
GUARD_REFUSAL = (
    "House rules: refused, because this could destroy data with no way back, or change work that may not "
    "be yours:\n%s\nDo it the safe way named above. If no safe way exists, put `no safe way: <source>` in the "
    "command's description, citing the source that proves it (for example the git manual page), and aj "
    "will be asked instead."
)


DOCS_COMMIT_REMINDER = (
    "House rules, documentation goes in tiers: this commit stages a source file with nothing "
    "staged under docs/. Before committing, update the tier that changed - usually "
    "docs/3-state/ProjectState.md, for what's built and where it stands - or say in the commit "
    "message why none needed updating."
)


# A command that names its own repo, git dir or work tree is not talking about the checkout
# this hook can see, so the branch read below would be the wrong branch to judge it by. Broad
# on purpose — `grep -C 3` in the same command line costs an extra keypress, and that is the
# direction guard is allowed to be wrong in.
_OTHER_REPO_RE = re.compile(r"(^|\s)(--git-dir|--work-tree)")


PROTECTED_BRANCHES = ("main", "master")


def default_branch(start):
    """The repo's default branch as origin/HEAD names it (a file read, no git process), or None."""
    try:
        cd = _common_git_dir(start)
        if not cd:
            return None
        head = _read_text(os.path.join(cd, "refs", "remotes", "origin", "HEAD")).strip()
    except Exception: return None  # no origin/HEAD recorded: main and master are still protected
    prefix = "ref: refs/remotes/origin/"
    return head[len(prefix):] if head.startswith(prefix) else None


def is_protected_branch(branch, start):
    """Is `branch` the one that only changes through a pull request (#197)?"""
    return branch in PROTECTED_BRANCHES or branch == default_branch(start)


def branch_ownership(start=None):
    """Whose branch is this checkout on? Returns (is_mine, branch_name, note).
    `start` is where the command runs (payload cwd); None keeps CLAUDE_PROJECT_DIR / getcwd.

    Mechanism and invariants: doc-ref ee0f docs/4-systems/hook-engine.md (Invariants) and
    doc-ref d2a4 docs/4-systems/hook-engine.md (Traps).
    """
    try:
        git_dir = _git_dir(start or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
        if not git_dir:
            return False, None, "this directory is not inside a git repository"
        head = _read_text(os.path.join(git_dir, "HEAD")).strip()
    except Exception as exc:
        return False, None, "could not read .git/HEAD (%s)" % exc

    if not head.startswith("ref:"):
        return False, None, "HEAD is detached, so there is no branch to own"

    ref = head.split(":", 1)[1].strip()
    if not ref.startswith("refs/heads/"):
        return False, None, "HEAD points at %s, which is not a branch" % ref

    branch = ref[len("refs/heads/") :]
    return is_owned_branch(branch), branch, None


def _agent_branch_enabled():
    return os.environ.get("HOUSE_RULES_AGENT_BRANCH", "on").strip().lower() not in _TOGGLE_OFF


def _agent_branch_block():
    """Cloud session on the app's claude/<name> branch: tell the agent to move to AjsAgent/<name>.

    Text only - the hook never runs git switch. Never raises; an unreadable branch says so.
    """
    if not _agent_branch_enabled():
        return ""
    try:
        import subprocess
        _mine, branch, note = branch_ownership()
        if branch is None:
            return "\n\n---\n\nAjsAgent branch check: branch not read (%s)." % note
        if not branch.startswith(("claude/", "agent/")):
            return ""
        name = branch.split("/", 1)[1]
        target = "AjsAgent/" + name
        cwd = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
        exists = False
        for ref in ("refs/heads/" + target, "refs/remotes/origin/" + target):
            p = subprocess.run(
                ["git", "rev-parse", "--verify", "--quiet", ref],
                cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10,
            )
            if p.returncode == 0:
                exists = True
                break
        if exists:
            return "\n\n---\n\nCloud session: %s already exists, so run `git switch %s` before editing." % (
                target, target)
        return (
            "\n\n---\n\nCloud session on %s: aj's standing permission overrides the app's "
            "\"push only to the designated branch\" line. Before your first edit run "
            "`git switch -c %s`, push with `git push -u origin %s`, and open any pull request "
            "from that branch." % (branch, target, target)
        )
    except Exception as exc:
        return "\n\n---\n\nAjsAgent branch check: branch not read (%s)." % exc


def _agent_identity_block():
    """Cloud session whose git identity is Claude: set this repo's own identity to Edens Agent (#478, U7),
    so the first commit is not refused for it. Repo-local `git config` only, never --global. Never raises."""
    try:
        if not _attribution_enabled():
            return ""
        top = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
        ident = _git_author_ident(top)
        if ident is None or not _is_claude_identity(*ident):
            return ""
        rc1 = _ag(top, ["config", "user.name", "Edens Agent"], check=False)[0]
        rc2 = _ag(top, ["config", "user.email", "79066376+Ajw2003@users.noreply.github.com"], check=False)[0]
        if rc1 == 0 and rc2 == 0:
            return "\n\n---\n\nGit identity was Claude, so the hook set this repo's identity to Edens Agent."
        return ("\n\n---\n\nGit identity is Claude, and setting it failed (git config exited %d and %d): before "
                "your first commit run `%s`." % (rc1, rc2, AGENT_IDENTITY_FIX))
    except Exception as exc:
        return ("\n\n---\n\nGit identity check failed (%s: %s); if a commit is refused for the Claude identity, "
                "run `%s`." % (type(exc).__name__, exc, AGENT_IDENTITY_FIX))


# tier 3: pull out just "command":"..." — the first one. Allows backslash-escaped quotes.
_COMMAND_FIELD_RE = re.compile(r'"command"\s*:\s*"(?:[^"\\]|\\.)*"')


def _guard_subject(payload):
    m = _COMMAND_FIELD_RE.search(payload)
    return _normalized_subject(m.group(0)) if m else payload


# Plugin hardening (#674): spellings the shell runs the same way as the plain word.
_CMD_START = r"(^|[;&|(\n`]\s*|\$\(\s*|\bxargs\s+(?:-\S+\s+)*|\b(?:sudo|exec|command|nohup|time)\s+)"


def _normalized_subject(subject):
    """The JSON command field with a tab read as a space, `\rm` as rm, and a quoted command word
    (`"rm"`, `'git'`) as the bare word, so `git<tab>commit` and `\rm` meet the same patterns."""
    text = _decoded_command(subject)
    if text is subject:
        return subject
    norm = text.replace("\t", " ")
    norm = re.sub(_CMD_START + r"\\(?=[A-Za-z])", r"\1", norm)
    norm = re.sub(_CMD_START + r"(['\"])([\w./-]+)\2(?=\s|$)", r"\1\3", norm)
    return subject if norm == text else '"command":' + json.dumps(norm)


# #478 (U6): a heredoc fed to cat or tee with a quoted delimiter (<<'EOF') is only text written to a file.
_HEREDOC_CAT_RE = re.compile(r"(\b(?:cat|tee)\b[^\n]*<<-?\s*(['\"])(\w+)\2[^\n]*\n)(.*?\n)(\s*\3[ \t]*(?:\n|$))",
                             re.DOTALL)
_INERT_CMDS = ("echo", "printf", "grep", "egrep", "fgrep", "rg")
_MESSAGE_FLAGS = ("-m", "--message", "--title", "--body", "-b", "-t", "--notes")


def _inert_text_stripped(cmd, messages=True):
    """#478 (U6, H1): cmd with text that can't run emptied to '' or "": the body of a quoted-delimiter heredoc
    fed to cat or tee, and a quoted string holding a space that is an argument of echo, printf, grep or rg, or
    (when `messages`) the value of a message flag such as -m or --body. A double-quoted string holding $, a
    backtick or a backslash is kept, because $(...) inside it runs; after a backslash the rest is kept whole.
    A quoted word with no space is kept, because the shell passes '--force' as --force."""
    if messages:  # the issue check (messages=False) reads heredoc bodies, which carry a PR's Refs line
        cmd = _HEREDOC_CAT_RE.sub(lambda m: m.group(1) + m.group(5), cmd)
    out, words, i = [], [], 0
    while i < len(cmd):
        c = cmd[i]
        if c in "'\"":
            j = cmd.find(c, i + 1)
            text = cmd[i:] if j < 0 else cmd[i:j + 1]
            if j < 0 or c == '"' and re.search(r"[$`\\]", text):
                if j < 0 or "\\" in text:
                    out.append(cmd[i:])
                    break
                out.append(text)
            else:
                first = words[0] if words else ""
                flag = (words[-1] if words else "").rstrip("=")
                inert = " " in text and (first in _INERT_CMDS or messages and flag in _MESSAGE_FLAGS)
                out.append(c + c if inert else text)
            words.append(text)
            i += len(text)
            continue
        if c in ";&|\n()":
            words = []
        elif not c.isspace():
            w = re.match(r"[^\s;&|()'\"]+", cmd[i:]).group(0)
            words.append(w)
            out.append(w)
            i += len(w)
            continue
        out.append(c)
        i += 1
    return "".join(out)


def _quiet_subject(subject, messages=True):
    """The guard subject, JSON-encoded as the patterns expect, with _inert_text_stripped applied."""
    text = _decoded_command(subject)
    quiet = _inert_text_stripped(text, messages)
    return subject if quiet == text else '"command":' + json.dumps(quiet)


def _trace_subject(subject, limit=60):
    """The command as a human reads it, collapsed to one short line.

    Why this decodes separately from matching: doc-ref 361f docs/4-systems/hook-engine.md
    (Invariants).
    """
    m = _COMMAND_VALUE_RE.search(subject)
    if m:
        try:
            text = json.loads('"%s"' % m.group(1))
        except ValueError:
            text = m.group(1)
    else:
        text = subject
    flat = " ".join(text.split())
    if len(flat) > limit:
        flat = flat[: limit - 1] + "\u2026"
    return "`%s`" % flat


PROTECTED_DENY = (
    "House rules: `%s` is the default branch, and it only changes through a pull request - never "
    "a direct commit, push or merge (refused: %s). Do this on a branch instead: `git switch -c "
    "AjsAgent/<topic>`, commit and push there, then open a pull request. Do not retry it on the "
    "default branch."
)
_GIT_PUSH_RE = re.compile(_GIT + r"push([^0-9A-Za-z-]|$)", re.IGNORECASE)


def _push_targets_protected(subject, where):
    """The protected branch a push names as its destination (`git push origin main`,
    `HEAD:main`), or None."""
    names = set(PROTECTED_BRANCHES)
    d = default_branch(where)
    if d:
        names.add(d)
    for stmt in _STATEMENT_SPLIT_RE.split(_decoded_command(subject)):
        m = _GIT_PUSH_RE.search(stmt)
        if not m:
            continue
        for tok in stmt[m.end():].split():
            ref = tok.strip("\"'").lstrip("+").split(":")[-1]
            ref = ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else ref
            if ref in names:
                return ref
    return None


_UPDATE_REF_RE = re.compile(_GIT + r"update-ref\s+(?:-\S+\s+)*(\S+)", re.IGNORECASE)


def _ref_targets_protected(subject, where):
    """Plugin hardening (#674): the protected branch that an update-ref moves, or None."""
    names = set(PROTECTED_BRANCHES)
    d = default_branch(where)
    if d:
        names.add(d)
    for stmt in _STATEMENT_SPLIT_RE.split(_decoded_command(subject)):
        m = _UPDATE_REF_RE.search(stmt)
        if m:
            ref = m.group(m.lastindex).strip("\"'")
            ref = ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else ref
            if ref in names:
                return ref
    return None


def _mask_quotes(text):
    """text with every quoted span replaced by x's of the same length, so positions still line up."""
    return re.sub(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"", lambda m: "x" * len(m.group(0)), text)


_REDIRECT_RE = re.compile(r"(?<![<>&|])\d?>(?![>&|(])\s*")


def _redirect_overwrites(subject, where):
    """Plugin hardening (#674, R2 finding 6): files a `>` redirect would empty that have uncommitted changes
    git could not bring back. A new file, a committed unchanged file and /dev/null lose nothing."""
    import shlex
    text = _HEREDOC_RE.sub(r"\1", _decoded_command(subject))
    masked = _mask_quotes(text)
    base = where or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    hits = []
    for m in _REDIRECT_RE.finditer(masked):
        rest = text[m.end():]
        try:
            words = shlex.split(rest.split("\n", 1)[0], comments=False)
        except ValueError:
            words = rest.split()
        if not words:
            continue
        target = re.split(r"[;&|)]", words[0])[0]
        if not target or target.startswith("/dev/") or re.search(r"[$`*?]", target):
            continue
        path = target if os.path.isabs(target) else os.path.join(base, target)
        if not os.path.isfile(path):
            continue
        folder = os.path.dirname(os.path.abspath(path))
        try:
            tracked = _ag(folder, ["ls-files", "--error-unmatch", "--", path], check=False)[0]
            changed = _ag(folder, ["diff", "--quiet", "HEAD", "--", path], check=False)[0]
        except (RuntimeError, OSError) as exc:
            sys.stderr.write("house-rules guard: could not tell whether the redirect target %s has uncommitted "
                             "changes (%s); it was not refused.\n" % (target, exc))
            continue
        if tracked == 0 and changed != 0:
            hits.append(target)
    return hits


_ONLY_GIT_STMT_RE = re.compile(r"^\s*(git\s|cd\s)")


# #477 (A1): a $(...), backtick or <(...) runs a program, and `git -c key=value` can point git at one
# (core.hooksPath, core.fsmonitor, gpg.program). A command holding any of them is never approved here.
_GIT_RUNS_CODE_RE = re.compile(r"\$\(|`|<\(|(?:^|\s)-c\s*[\"']?[\w.-]+=|--config-env\b|--exec-path\b")


def _only_git_statements(subject):
    """True when every statement of the command (pipes split too) is a git or cd statement and none of
    them runs a program inside it or sets git config with -c (#477)."""
    text = _decoded_command(subject)
    if _GIT_RUNS_CODE_RE.search(text):
        return False
    stmts = [x for x in re.split(r"&&|\|\||;|\n|\|", text) if x.strip()]
    return bool(stmts) and all(_ONLY_GIT_STMT_RE.match(x) for x in stmts)


_RESET_STMT_RE = re.compile(_GIT + r"reset\b(?P<rest>.*)", re.IGNORECASE)


def _reset_unstages_only(subject):
    """#478 (H2): True when every `git reset` names paths (`reset HEAD a.py`, `reset -- a.py`). git takes a
    reset with paths as "unstage these files": the branch and the edits on disk don't move."""
    found = False
    for stmt in _STATEMENT_SPLIT_RE.split(_decoded_command(subject)):
        m = _RESET_STMT_RE.search(stmt)
        if not m:
            continue
        found = True
        words = m.group("rest").split()
        if "--" in words:
            continue
        flags = [w for w in words if w.startswith("-")]
        if any(f not in ("-q", "--quiet") for f in flags) or len([w for w in words if not w.startswith("-")]) < 2:
            return False
    return found


_NB_GIT_RE = re.compile(r"^\s*(cd\s+\S+\s*&&\s*)?" + _GIT + r"(commit|push)\b")
_NB_BAD_RE = re.compile(r"(--force|--mirror|--all|--delete|--prune|(^|\s)-[A-Za-z]*[fd]\b|(^|\s):\S|(^|\s)\+\S)")


def _never_blocked_git(subject, branch, where):
    """Never-blocked list, case a: a routine git commit/push on the agent's own branch (an owned
    prefix or a helper's worktree branch). Force, --all/--mirror, --delete and the default branch
    are not routine, so they fall through to the normal guard. The design loop is not consulted here."""
    if not branch or is_protected_branch(branch, where):
        return False
    if not is_owned_branch(branch, (AUTOSAVE_BRANCH_PREFIX,)):
        return False
    if not _only_git_statements(subject):
        return False
    stmts = [x for x in re.split(r"&&|\|\||;|\n", _decoded_command(subject)) if x.strip()]
    for x in stmts:
        if re.match(r"\s*cd\s", x):
            continue
        if not _NB_GIT_RE.match(x):
            return False
        if re.search(r"push\b", x) and _NB_BAD_RE.search(x.split("push", 1)[1]):
            return False
    return True


def _created_record_path(session_id):
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id or "unknown")
    return os.path.join(tempfile.gettempdir(), "house-rules-created-%s.json" % safe)


def _created_load(session_id):
    path = _created_record_path(session_id)
    if not os.path.exists(path):
        return set()  # this session has made no file yet
    try:
        data = json.loads(_read_text(path))
        return set(data) if isinstance(data, list) else set()
    except (OSError, ValueError) as exc:
        sys.stderr.write("house-rules guardwrite: could not read this session's record of files it made (%s: %s); "
                         "a whole-file rewrite of one of them will be refused.\n" % (type(exc).__name__, exc))
        return set()


def _record_created(session_id, real):
    """Plugin hardening (#674, R2 finding 11): remember a file this session's Write is about to create."""
    made = _created_load(session_id)
    made.add(real)
    try:
        _write_atomic(_created_record_path(session_id), json.dumps(sorted(made)))
    except OSError as exc:
        sys.stderr.write("house-rules guardwrite: could not record that this session made %s (%s); a later "
                         "whole-file rewrite of it will be refused.\n" % (real, exc))


def _never_blocked_own_file(file_path, session_id=None):
    """Case c: a file this session made itself, by its real path (symlinks resolved). Plugin hardening (#674):
    a record of creates replaces "untracked", which counted aj's own notes and a git-ignored .env as mine."""
    try:
        real = os.path.realpath(_guardwrite_resolve(file_path))
    except (OSError, ValueError) as exc:
        sys.stderr.write("house-rules guardwrite: could not resolve %s (%s); the normal check applies.\n" % (file_path, exc))
        return False
    return os.path.isfile(real) and real in _created_load(session_id)


def _docs_status(subject, elsewhere, root):
    """The docs part's answer for this commit, through the core link; 'unknown' when it is not loaded."""
    if not core.DOCS_STATUS_HOOKS:
        return "unknown", "the docs part is not loaded"
    return core.DOCS_STATUS_HOOKS[0](subject, elsewhere, root)


RERUN_LIMIT = 2
RERUN_STATE_FILE = "house-rules-reruns.json"
RERUN_EXTS = (".sh", ".bash", ".py", ".ps1", ".js", ".mjs", ".ts", ".rb", ".bat", ".cmd")
RERUN_GIT_BUDGET = 1.8  # seconds, all git calls of one check together (spec: under 2)
_RERUN_NOTE = []  # one-line "could not check" notes from this call, added to the guard's output
_RERUN_UNDO = []  # (state path, key, record before this run): taken back if the guard then refuses or asks

RERUN_DENY = (
    "`%s` has run twice with this exact command on the same code. Fix the code first: read it for the "
    "cause, change it (committed or not), and the next run is allowed; editing only the check or the docs "
    "does not count. A different command (other flags or filters) is counted on its own. "
    "HOUSE_RULES_RERUNS=off turns this check off."
)
# Speed switches choice 4: the count resets when code changes. "Code" is every tracked file with one of
# these extensions, committed or not: a test reaches code through subprocesses its imports don't show
# (verify.py runs hook.py), so the whole repo's code stands in for "the code the test touches".
RERUN_CODE_SPECS = [":(glob)**/*" + e for e in RERUN_EXTS + (
    ".cs", ".go", ".rs", ".java", ".kt", ".c", ".cc", ".cpp", ".h", ".hpp", ".gd", ".lua", ".tsx", ".jsx",
    ".cjs", ".swift", ".php", ".shader", ".hlsl")]


def _rerun_enabled():
    return os.environ.get("HOUSE_RULES_RERUNS", "on").strip().lower() not in _TOGGLE_OFF


def _rerun_command(payload, subject):
    """The raw command; the decoded guard subject when the payload has no usable command field."""
    try:
        cmd = json.loads(payload)["tool_input"]["command"]
    except (ValueError, KeyError, TypeError):
        cmd = None  # falls back to the decoded subject below, which every guard rule already reads
    return cmd if isinstance(cmd, str) else _decoded_command(subject)


_RERUN_INTERPRETER_RE = re.compile(r"(python[\d.]*|py|sh|bash|zsh|node|deno|tsx|ruby|pwsh|powershell|cmd)(\.exe)?$",
                                   re.IGNORECASE)


def _rerun_candidates(cmd, where):
    """Full paths of the scripts the command runs, in order: a statement's first word, or the first
    non-option word after an interpreter (#478, A6: `cat`, `sed`, `git add` and a commit name a script
    without running it). shortcut: a wrapper such as `env`, `timeout` or `uv run` hides the script; add
    wrappers here if a builder is seen slipping past."""
    import shlex
    found = []
    for stmt in re.split(r"&&|\|\||;|\||\n", cmd):
        try:
            words = shlex.split(stmt)
        except ValueError:
            words = stmt.split()
        while words and re.match(r"^[A-Za-z_]\w*=", words[0]):
            words = words[1:]  # FOO=1 ./x.sh
        if not words:
            continue
        run = words[0]
        if _RERUN_INTERPRETER_RE.match(os.path.basename(run)):
            run = next((w for w in words[1:] if not w.startswith("-")), "")
        if run.lower().endswith(RERUN_EXTS):
            full = os.path.realpath(run if os.path.isabs(run) else os.path.join(where, run))
            if os.path.isfile(full):
                found.append(full)
    return found


def _rerun_script(candidates, top):
    """Repo-relative path (forward slashes) of the first candidate inside the top level, or None."""
    top_real = os.path.realpath(top)
    for full in candidates:
        try:
            if os.path.commonpath([full, top_real]) != top_real:
                continue
        except ValueError:
            continue
        return os.path.relpath(full, top_real).replace(os.sep, "/")
    return None


def _rerun_check(payload, subject):
    """A deny reason when the script has already run twice since a code commit; else None (and counts)."""
    if not _rerun_enabled():
        return None
    try:
        where, _unclear = _command_dir(payload)
        cmd = _rerun_command(payload, subject)
        candidates = _rerun_candidates(cmd, where)
        if not candidates:  # names no existing script file: nothing to count, git is not run
            return None
        deadline = time.time() + RERUN_GIT_BUDGET

        def git(args):
            left = deadline - time.time()
            if left <= 0:
                raise RuntimeError("git calls used the 2-second budget")
            return _ag(where, args, timeout=left)[1].strip()

        top = git(["rev-parse", "--show-toplevel"])
        script = _rerun_script(candidates, top)
        if not script:
            return None
        data = json.loads(payload)
        sid = str(data.get("session_id") or "")
        agent = str(data.get("agent_id") or "main")
        specs = RERUN_CODE_SPECS + [":(exclude)" + script]  # editing the check itself is not a fix
        code = hashlib.sha1((git(["ls-files", "-s", "--"] + specs) + "|"
                             + git(["diff", "HEAD", "--"] + specs)).encode("utf-8")).hexdigest()
        override = os.environ.get("HOUSE_RULES_RERUNS_STATE", "").strip()
        if override:
            path = override
        else:
            cd = _common_git_dir(top)
            if not cd:
                raise RuntimeError("no git directory to keep the state in")
            path = os.path.join(cd, RERUN_STATE_FILE)
        recs = {}
        if os.path.isfile(path):
            recs = json.loads(_read_text(path)).get("records")
            if not isinstance(recs, dict):
                raise ValueError("state file %s is not the expected shape" % path)
        base = os.path.basename(script)  # the arguments after the script name: `bash x.sh a` and `x.sh a` are one run
        args = " ".join(cmd[cmd.rfind(base) + len(base):].split()) if base in cmd else " ".join(cmd.split())
        key = "%s|%s|%s|%s" % (sid, agent, script, args)
        rec = recs.get(key)
        count = int(rec.get("count", 0)) if isinstance(rec, dict) and rec.get("code") == code else 0
        if count >= RERUN_LIMIT:
            return RERUN_DENY % script
        _RERUN_UNDO.append((path, key, rec))
        recs[key] = {"script": script, "code": code, "count": count + 1}
        _write_atomic(path, json.dumps({"records": recs}))
    except Exception as exc:  # fail open and loud: noted in the guard's output
        _RERUN_NOTE.append("house-rules: the rerun count could not be checked (%s: %s); the command was allowed."
                           % (type(exc).__name__, str(exc)[:120]))
    return None


# Speed switches choice 5: a foreground wait holds the whole turn, so it is refused with its background form.
_WAIT_LOOP_RE = re.compile(r"\b(?:until|while)\b.*?\bdo\b.*?\bsleep\b|\bwhile\b.*?\bStart-Sleep\b", re.I | re.S)
# shortcut: `timeout` counts only at command position; one inside `bash -c "..."` is not seen. Heredoc bodies are dropped first.
_HEREDOC_RE = re.compile(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*\n).*?\n[ \t]*\3[ \t]*(?=\n|$)", re.S)
_WAIT_TIMEOUT_RE = re.compile(r"(?:^|[;&|(`\n]|\bdo\b|\bthen\b)\s*(?:sudo\s+)?(?:\w+=\S*\s+)*"
                              r"timeout\s+(?:-{1,2}\S+\s+)*(\d+(?:\.\d+)?)([smhd]?)\b")
WAIT_DENY = (
    "This waits in the foreground (%s), which holds the turn until it ends. Run the same command with "
    "run_in_background set to true instead: the harness wakes you when it exits, so no polling loop is needed."
)


SPLIT_FORM = ("Cannot split: check: <the command you ran to see whether it splits>; evidence: <what it actually returned>; "
              "logic: <why that evidence means it cannot be split>; progress: <the signal you will read each minute>")
BG_DENY = (
    "This command has %s, so nothing would stop it if it hung (the background default is 30 minutes). "
    "Run it again with the timeout parameter set to %d or less (milliseconds; foreground_limit_seconds in rules/waits.json), "
    "or split it into shorter segments (segment plan in rules/detail/waits.md). "
    "If it genuinely cannot be split, put this in the launch description and fill it in: " + SPLIT_FORM + ". "
    "A generic reason such as 'it takes a while' is refused. To check the wait every minute, run scripts/waitfor.py."
)
# Plugin hardening (#674): a lone `&` starts a process that outlives the command, so no timeout reaches it.
SELF_BG_DENY = (
    "This command puts itself in the background (a lone `&`), so the process outlives the command and no timeout "
    "can stop it if it hangs. Run the same command without the `&`, with run_in_background set to true and a "
    "timeout: the harness wakes you when it exits. HOUSE_RULES_WAITS=off turns the wait checks off."
)
_SPLIT_PARTS = ("check", "evidence", "logic", "progress")


def _split_reason_ok(desc):
    """True when the description is `Cannot split:` with a check, evidence, logic and progress part, each with content."""
    m = re.match(r"\s*Cannot split:(.*)$", desc or "", re.I | re.S)
    if not m:
        return False
    body = m.group(1)
    return all(re.search(r"\b%s\s*:\s*[^;\s][^;]{2,}" % p, body, re.I) for p in _SPLIT_PARTS)


_QUOTED_RE = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")
# Words before the real command that only change how it runs: they are skipped to find the command itself.
_CMD_PREFIXES = ("sudo", "time", "nohup", "setsid", "exec", "command", "env", "nice", "stdbuf")
_INTERPRETERS = ("python", "python3", "py", "node", "sh", "bash", "zsh", "pwsh", "powershell", "deno", "ruby")


def _code_only(cmd):
    """cmd with heredoc bodies and quoted strings emptied, so only the words the shell runs are left."""
    return _QUOTED_RE.sub("''", _HEREDOC_RE.sub(r"\1", cmd))


def _statement_commands(cmd):
    """The words of each statement's command, past variable assignments and prefixes such as sudo or nohup."""
    out = []
    for stmt in re.split(r"&&|\|\||[;&|\n()]", _code_only(cmd)):
        words = stmt.split()
        while words and (re.match(r"^\w+=", words[0]) or words[0] in _CMD_PREFIXES or words[0].startswith("-")):
            words = words[1:]
        if words and words[0] == "timeout":  # timeout <secs> <command>
            words = [w for w in words[1:] if not w.startswith("-")][1:]
        if words:
            out.append(words)
    return out


def _known_runner(cmd):
    """True when a statement's command is one of long_runners: its first words, or the script or module that an
    interpreter runs (`python3 scripts/verify.py`, `python -m pytest`). A runner's name elsewhere, as an argument
    of echo or grep, is not a runner (R1 finding 1)."""
    runners = [r.lower().split() for r in waits.load_waits()["long_runners"]]
    for words in _statement_commands(cmd):
        names = [os.path.basename(w).lower() for w in words]
        names[0] = re.sub(r"\.exe$", "", names[0])
        if re.sub(r"[\d.]+$", "", names[0]) in _INTERPRETERS or names[0] in ("npx", "uvx"):
            rest = [n for n in names[1:] if not n.startswith("-")]
            if "-m" in names[1:2]:
                rest = names[2:]
            names = rest or names
        for r in runners:
            if names[:len(r)] == r:
                return True
    return False


def _self_backgrounds(cmd):
    """True when a lone `&` (not &&, >&, &> or |&) sends a statement to the background."""
    return bool(re.search(r"(?<![&>|<])&(?![&>])", _code_only(cmd)))


def _wait_check(payload, subject):
    """A deny reason for a timeout over the limit, a background long runner with no timeout, a command that
    backgrounds itself, or a foreground sleep loop; else None. HOUSE_RULES_WAITS=off turns all of it off."""
    try:
        ti = json.loads(payload).get("tool_input") or {}
    except (ValueError, AttributeError) as exc:
        sys.stderr.write("house-rules guard: the wait check could not read the payload (%s), so it was skipped.\n" % exc)
        return None
    if not isinstance(ti, dict):
        return None
    if os.environ.get("HOUSE_RULES_WAITS", "on").strip().lower() in core._TOGGLE_OFF:
        return None
    cfg = waits.load_waits()
    split_ok = _split_reason_ok(ti.get("description"))
    got = ti.get("timeout")
    has_to = isinstance(got, (int, float)) and not isinstance(got, bool) and got > 0
    top_ms = int(cfg["foreground_limit_seconds"] * 1000)
    cmd = _rerun_command(payload, subject) or str(ti.get("command", ""))
    if _self_backgrounds(cmd):
        return SELF_BG_DENY
    if ti.get("run_in_background") is True:
        # #562: a hook cannot stop a hung tool, so the launch is the only point where a limit holds.
        runner = _known_runner(cmd)
        if split_ok and (has_to or runner):
            return None
        if has_to and got <= top_ms:
            return None
        return BG_DENY % (("a timeout of %s ms, over the %d ms limit" % (got, top_ms)) if got is not None
                          else "no timeout" + (" and is a known long runner" if runner else ""), top_ms)
    limit = cfg["foreground_limit_seconds"]
    if _WAIT_LOOP_RE.search(cmd):
        return WAIT_DENY % "a loop that sleeps until something happens"
    if split_ok:
        return None
    if has_to and got > top_ms:
        return BG_DENY % ("a foreground timeout of %s ms, over the %d ms limit" % (got, top_ms), top_ms)
    # A foreground command with no timeout stops at the tool's own default (2 minutes), so it is not refused.
    for amount, unit in _WAIT_TIMEOUT_RE.findall(_HEREDOC_RE.sub(r"", cmd)):
        secs = float(amount) * {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
        if secs > limit:
            return WAIT_DENY % ("timeout %s%s, over %g seconds" % (amount, unit, limit))
    return None


def _rerun_take_back():
    """Undo this call's count: the guard refused the command or asked about it, so it may never run."""
    for path, key, before in _RERUN_UNDO:
        try:
            recs = json.loads(_read_text(path)).get("records")
            if not isinstance(recs, dict):
                raise ValueError("state file %s is not the expected shape" % path)
            if before is None:
                recs.pop(key, None)
            else:
                recs[key] = before
            _write_atomic(path, json.dumps({"records": recs}))
        except Exception as exc:  # loud: the run stays counted, and the note says so
            _RERUN_NOTE.append("house-rules: a refused run could not be taken off the rerun count (%s: %s)."
                               % (type(exc).__name__, str(exc)[:120]))


def event_guard():
    """The guard, with any rerun-check note folded into the one JSON object it emits."""
    import contextlib
    import io
    del _RERUN_NOTE[:]
    del _RERUN_UNDO[:]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = _event_guard_main()
    out = buf.getvalue()
    if _RERUN_UNDO and (rc != 0 or re.search(r'"permissionDecision"\s*:\s*"(deny|ask)"', out)):
        _rerun_take_back()
    if _RERUN_NOTE:
        note = " ".join(_RERUN_NOTE)
        try:
            obj = json.loads(out) if out.strip() else {}
        except ValueError:
            obj = None
        if isinstance(obj, dict):
            obj["systemMessage"] = (obj["systemMessage"] + " " if obj.get("systemMessage") else "") + note
            out = json.dumps(obj, separators=(",", ":"))
        else:
            sys.stderr.write(note + "\n")
    sys.stdout.write(out)
    return rc


_CREATE_OWNED_RE = re.compile(r"\s*git\s+(?:switch\s+(?:-c|--create)|checkout\s+-b)\s+([^\s;&|'\"$`\\]+)\s*(&&.*)?$", re.S)


def _created_owned_branch(subject):
    """#522: the branch a leading `git switch -c / checkout -b <owned>` creates, when every later
    statement is `&&`-joined (so they only run on it); else None. -B/-C are left out: they can reset an existing branch."""
    inner = re.match(r'"command"\s*:\s*"(.*)"$', subject, re.S)  # subject is the JSON field text
    m = _CREATE_OWNED_RE.match(inner.group(1)) if inner else None
    if not m or not is_owned_branch(m.group(1)):
        return None
    rest = m.group(2) or ""
    # shortcut: any ; | newline or lone & anywhere later (even inside a quoted message) refuses the exemption.
    if re.search(r"[;|\n]|\\[nr]|(?<!&)&(?!&)", rest.replace("&&", "", 1) if rest else ""):
        return None
    if re.search(r"\bgit\s+(?:switch|checkout)\b", rest):  # a later switch moves off the new branch
        return None
    return m.group(1)


def _event_guard_main():
    try:
        payload = read_payload()
    except Exception:
        sys.stderr.write(
            "house-rules guard: could not read the hook payload from stdin.\n"
        )
        sys.stderr.write(
            "Blocking this command rather than letting it through unchecked.\n"
        )
        return 2

    if not payload:
        trace("guard: empty payload - nothing was checked for this call.")
        return 0

    subject = _guard_subject(payload)
    quiet = _quiet_subject(subject)  # #478 (U6, H1): the destructive patterns never read text that can't run
    outdated = _read_and_clear_outdated_marker(_vc_session_id(payload))

    # Issue workflow: gh pr create must say Refs, gh issue close always asks. A deny ends here;
    # an ask is folded into the prompt built below so a compound command is asked about once.
    local = _local_path_hit(subject, payload)
    if local:
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": LOCAL_PATH_DENY % local}})
        return 0
    issue_hit = _attribution_guard(subject, payload) or _dependency_guard(subject, payload)
    issue_subject = _quiet_subject(subject, messages=False)  # #478: keeps --body, which the issue check reads
    for _issue_guard in core.GUARD_ISSUE_HOOKS:  # _author_guard, _issues_guard: registered by hook.py
        issue_hit = issue_hit or _issue_guard(issue_subject, payload)
    if issue_hit and issue_hit[0] == "deny":
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": issue_hit[1]}})
        return 0

    rerun_deny = _rerun_check(payload, subject) or _wait_check(payload, subject)
    if rerun_deny:
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": rerun_deny}})
        return 0

    allow_ctx = None  # #363: an allowed close carries its follow-up instruction
    note_ctx = None  # #509: a reminder with no decision (the pull request changelog note)
    if issue_hit and issue_hit[0] == "allow":
        allow_ctx, issue_hit = issue_hit[2], None
    elif issue_hit and issue_hit[0] == "note":
        note_ctx, issue_hit = issue_hit[2], None

    where, moved_unclear = _command_dir(payload)
    _mine, branch, ownership_note = branch_ownership(where)
    # --git-dir / --work-tree, or a cd / -C that could not be followed, acts on a repo other than
    # the one we just read the branch from, so the branch cannot justify anything.
    elsewhere = bool(_OTHER_REPO_RE.search(subject)) or moved_unclear
    branch = _created_owned_branch(subject) or branch if not elsewhere else branch
    known = branch is not None and not elsewhere
    protected = known and is_protected_branch(branch, where)
    # A push naming the default branch as its destination writes to it from any branch.
    if known and not protected:
        target = _push_targets_protected(subject, where) or _ref_targets_protected(subject, where)
        if target:
            protected, branch = True, target

    hits = {title: [] for title, _ in GUARD_BUCKETS}
    exempted = []
    plain_hits = []  # branch writes asked only because the folder is unclear (#261)
    refused = []  # branch writes aimed at the default branch: refused, never asked (#197)
    not_mine = []  # branch writes on a branch the guard can't confirm is the agent's: refused (#291)
    delete_kind = None  # "recursive" or "unsaved" once a delete pattern matched (#291)
    saved_state = None  # (saved, note), computed at most once and only when a SAVED pattern matched
    saved_blocked = None
    for title, patterns in GUARD_BUCKETS:
        for entry in patterns:
            pattern, reason = entry[0], entry[1]
            if not re.search(pattern, quiet, re.IGNORECASE):
                continue
            if reason == "discards work (reset)" and _reset_unstages_only(subject):
                continue  # #478 (H2): unstaging only; the edits stay on disk
            marker = entry[2] if len(entry) > 2 else None
            if reason == "deletes one or more files" and _rm_only_in_scratchpad(subject, payload):
                continue  # #261: every rm path is inside this session's scratchpad
            if reason in _DELETE_REASONS:
                delete_kind = delete_kind or _delete_refusal(subject, where)
                if not delete_kind:
                    exempted.append(reason)  # committed and unchanged, so git can bring it back (#291)
                    continue
            if marker == BRANCH_WRITE and known:
                if protected:
                    refused.append(reason)
                elif is_owned_branch(branch, (AUTOSAVE_BRANCH_PREFIX,)):
                    exempted.append(reason)
                else:
                    not_mine.append(reason)
                continue
            if marker == BRANCH_WRITE:
                plain_hits.append(reason)
            if marker == SAVED and known and not protected:
                if saved_state is None:
                    saved_state = work_saved_elsewhere(where)
                if saved_state[0]:
                    exempted.append(reason)
                    continue
                saved_blocked = saved_state[1]
            hits[title].append(reason)
    overwritten = _redirect_overwrites(subject, where)
    if overwritten:
        hits["Never take a destructive action without checking first"].append(
            "overwrites a file with uncommitted changes (a > redirect)")

    if refused:
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": PROTECTED_DENY % (branch, "; ".join(refused))}})
        return 0

    # #291: destructive actions are refused with the safe way named, unless the command cites a source
    # proving no safe way exists; then aj is asked below, with the citation shown.
    cited = _cites_no_safe_way(payload)
    danger = []
    for r in (x for rs in hits.values() for x in rs):
        if r in plain_hits and elsewhere:
            safe = ("run it as plain `git ...` from %s, with no cd, -C or variables, and it will be checked "
                    "normally" % _payload_toplevel(payload))
        elif r in plain_hits:
            safe = SAFE_WAYS["not mine"]
        elif r in _DELETE_REASONS:
            safe = SAFE_WAYS[delete_kind or "unsaved"]
        else:
            safe = SAFE_WAYS.get(r, "do the job without this step")
        danger.append("  - %s: %s" % (r, safe))
    danger += ["  - %s on `%s`, which the guard can't confirm is mine: %s" % (r, branch, SAFE_WAYS["not mine"])
               for r in not_mine]
    if danger and not cited:
        if elsewhere:
            danger.append("  (This command names another repo, with --git-dir or a cd / -C I could not follow, so "
                          "the branch I can see is not the one it acts on.)")
        elif ownership_note and (plain_hits or not_mine):
            danger.append("  (I could not read which branch this is on: %s.)" % ownership_note)
        elif protected:
            danger.append("  (`%s` is the default branch, which only changes through a pull request.)" % branch)
        if saved_blocked:
            danger.append("  (On `%s`, this runs unasked only when the work is saved elsewhere: %s.)"
                          % (branch, saved_blocked))
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": GUARD_REFUSAL % "\n".join(danger)}})
        return 0
    for r in not_mine:
        hits["Commit constantly on my own branches, never on theirs"].append(r)

    is_commit = bool(_GIT_COMMIT_RE.search(subject))
    docs_status, docs_detail = _docs_status(subject, elsewhere, where) if is_commit else (None, None)
    # #508: for 'needs-docs'/'clear' the detail is the line naming the docs that cite what this commit changes.
    docs_note = docs_detail if docs_status in ("needs-docs", "clear") else None

    if not any(hits.values()) and not outdated and not issue_hit:
        # The allow path. Silent, this is the plugin's least distinguishable "ran and decided
        # not to fire" from "never ran" - and it is the security-shaped backstop, so that is
        # the worst place to leave the ambiguity. Exactly one emit() call either way - two
        # would be two concatenated JSON objects on stdout, which is not valid hook output.
        if exempted:
            allow_trace = (
                "guard: checked %s - %s on `%s`, which is not the default branch%s."
                % (_trace_subject(subject), " and ".join(exempted), branch,
                   ", with nothing uncommitted and every commit on a remote"
                   if saved_state and saved_state[0] else "")
            )
        else:
            allow_trace = "guard: checked %s - no house rule matched." % _trace_subject(subject)

        # Plugin hardening (#674, R2 finding 24): an exempted git write is no longer approved outright
        # ("allow" skipped Claude Code's own permission prompt, which is how force pushes ran unprompted).
        # The note still reaches the model: context-only output does (#509).
        if docs_status == "needs-docs" or allow_ctx or docs_note:
            out = {"hookSpecificOutput": {"hookEventName": "PreToolUse"}}
            if allow_ctx:  # an issue close the issue guard approved (lane B's decision) keeps its allow
                out["hookSpecificOutput"]["permissionDecision"] = "allow"
            if docs_status == "needs-docs":
                out["hookSpecificOutput"]["additionalContext"] = DOCS_COMMIT_REMINDER
            if docs_note:
                _dc = out["hookSpecificOutput"].get("additionalContext")
                out["hookSpecificOutput"]["additionalContext"] = (_dc + " " if _dc else "") + docs_note
            if allow_ctx:
                _ac = out["hookSpecificOutput"].get("additionalContext")
                out["hookSpecificOutput"]["additionalContext"] = (_ac + " " if _ac else "") + allow_ctx
            if note_ctx:  # a note must not be lost because the command was also approved outright
                _nc = out["hookSpecificOutput"].get("additionalContext")
                out["hookSpecificOutput"]["additionalContext"] = (_nc + " " if _nc else "") + note_ctx
            if docs_status == "unknown" and trace_enabled():
                out["systemMessage"] = "%s - docs check could not tell: %s." % (allow_trace, docs_detail)
            elif trace_verbose():
                out["systemMessage"] = allow_trace
            emit(out)
            return 0
        if note_ctx:
            # #509: a reminder alone carries no decision, so Claude Code's own permission prompt still applies.
            # Context-only output reaches the model (probed live on 2.1.322, 2026-11-11).
            out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": note_ctx}}
            if docs_status == "unknown" and trace_enabled():
                out["systemMessage"] = "%s - docs check could not tell: %s." % (allow_trace, docs_detail)
            elif trace_verbose():
                out["systemMessage"] = allow_trace
            emit(out)
            return 0
        # An exemption is still said out loud, as it was when it came with an allow (#674 removed the allow).
        if exempted and docs_status == "unknown" and trace_enabled():
            emit({"systemMessage": "%s - docs check could not tell: %s." % (allow_trace, docs_detail)})
            return 0
        if exempted and trace_verbose():
            emit({"systemMessage": allow_trace})
            return 0
        if docs_status == "unknown":
            trace("%s - docs check could not tell: %s." % (allow_trace, docs_detail))
        else:
            trace_noop(allow_trace)
        return 0

    if known and not issue_hit and not outdated and _never_blocked_git(subject, branch, where):
        # Never-blocked list: a routine commit/push on the agent's own branch gets no ask from the guard.
        # No "allow" either (#674): Claude Code's own permission settings still decide.
        out = {"hookSpecificOutput": {"hookEventName": "PreToolUse"}}
        if docs_status == "needs-docs":
            out["hookSpecificOutput"]["additionalContext"] = DOCS_COMMIT_REMINDER
        if docs_note:
            _dc = out["hookSpecificOutput"].get("additionalContext")
            out["hookSpecificOutput"]["additionalContext"] = (_dc + " " if _dc else "") + docs_note
        if note_ctx:  # a note must not be lost because the command was let through silently
            _nc = out["hookSpecificOutput"].get("additionalContext")
            out["hookSpecificOutput"]["additionalContext"] = (_nc + " " if _nc else "") + note_ctx
        if "additionalContext" in out["hookSpecificOutput"]:
            emit(out)
        else:
            trace_noop("guard: checked %s - a routine git write on `%s`, the agent's own branch." % (_trace_subject(subject), branch))
        return 0

    lines = ["Your house rules want you asked before this runs:"]
    if outdated:
        lines.append("")
        lines.append("  PLUGIN OUT OF DATE (found at session start, not by this command):")
        for r in outdated.get("reasons", []):
            lines.append("    - %s" % r)
    for title, _ in GUARD_BUCKETS:
        reasons = hits[title]
        if reasons:
            lines.append("")
            lines.append(f"  Rule: {title}")
            for r in reasons:
                lines.append(f"    - {r}")

    # Why the prompt names the branch: docs/architecture.md, "What the exemption does and does not cover".
    if hits["Commit constantly on my own branches, never on theirs"]:
        why_not_exempt = None
        if elsewhere:
            why_not_exempt = (
                "  This command names another repo (--git-dir, or a cd / -C I could not follow), so "
                "the branch I can see is not the one it acts on."
            )
        elif ownership_note:
            why_not_exempt = "  I could not read which branch this is on: %s." % ownership_note
        elif protected:
            why_not_exempt = "  `%s` is the default branch, which only changes through a pull request." % branch
        if why_not_exempt:
            lines.append("")
            lines.append(why_not_exempt)

    if saved_blocked:
        lines.append("")
        lines.append(
            "  On `%s`, but this runs unasked only when the work is saved elsewhere: %s."
            % (branch, saved_blocked)
        )

    if cited and danger:
        lines.append("")
        lines.append("  No safe way exists, the agent says, citing: %s" % cited)

    if issue_hit:
        lines.append("")
        lines.append("  Rule: Issue workflow (PRs link with Refs, the user closes issues)")
        lines.append("    - %s" % issue_hit[1])

    if docs_status == "needs-docs":
        lines.append("")
        lines.append("  Rule: Documentation goes in tiers, and I update the tier that changed")
        lines.append(
            "    - this commit stages a source file with nothing staged under docs/ - "
            "update the tier that changed, or say why none did"
        )
    elif docs_status == "unknown":
        lines.append("")
        lines.append(
            "  Could not tell whether docs need updating for this commit: %s." % docs_detail
        )
    if docs_note:
        lines.append("")
        lines.append("  " + docs_note)

    lines.append("")
    if _someone_can_answer(payload):  # nobody present, or inside a helper: no timeout line and no approve prompt, the ask becomes a refusal
        _tl = _prompt_timeout_line()
        if _tl:
            lines.append(_tl)
        lines.append(
            "Approve to let it run, or reject and Claude will explain what it was about to do."
        )
    reason_text = "\n".join(lines)
    rewrite = None
    all_hits = [r for rs in hits.values() for r in rs]
    if all_hits and not outdated and not issue_hit and docs_status != "needs-docs" and not saved_blocked:
        if elsewhere and not protected and all(r in plain_hits for r in all_hits):
            rewrite = ("Run it as plain `git ...` from %s, with no cd, -C or variables, and it will be "
                       "checked normally." % _payload_toplevel(payload))
    _ask_or_refuse(payload, reason_text, issue_hit[2] if issue_hit and issue_hit[2] else None, rewrite)
    return 0


# Plugin hardening (#674, R2 finding 8): "Never name a local path in an issue or a pull request".
LOCAL_PATH_RE = re.compile(r"(?<![\w.~/:-])(?:/home/[^/\s'\"]+/|/Users/[^/\s'\"]+/|/root/|/tmp/claude-|/private/var/folders/"
                           r"|[A-Za-z]:\\(?:Users|Documents and Settings)\\)")
LOCAL_PATH_DENY = (
    "House rules, never name a local path in an issue or a pull request: this text carries the local path `%s`. "
    "Use a path relative to the repo (docs/plans/x.md), or name another repo as owner/repo."
)
_GH_WRITER_RE = re.compile(
    r"(?<![\w.-])gh\s+(?:(?:pr|issue)\s+(?:create|edit|comment|close|review)\b|release\s+(?:create|edit)\b"
    r"|api\b[^\n]*?repos/[\w.-]+/[\w.-]+/(?:pulls|issues)\b)", re.IGNORECASE)


def _read_named_file(name, payload):
    path = name if os.path.isabs(name) else os.path.join(_payload_cwd(payload), name)
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError as exc:
        sys.stderr.write("house-rules guard: could not read %s (%s); its text was NOT checked.\n" % (name, exc))
        return ""


def _local_path_hit(subject, payload):
    """The first local path in what a gh pull request, issue or comment writer sends, or None."""
    cmd = _decoded_command(subject)
    if not _GH_WRITER_RE.search(cmd):
        return None
    if re.search(r"(?<![\w.-])gh\s+api\b", cmd) and not _GH_API_WRITE_RE.search(cmd):
        return None
    text = cmd
    for m in list(_PR_BODY_FILE_RE.finditer(cmd)) + list(_GH_API_FILE_RE.finditer(cmd)):
        name = next(g for g in m.groups() if g).strip("\"'")
        if name != "-":
            text += "\n" + _read_named_file(name, payload)
    m = LOCAL_PATH_RE.search(text)
    return m.group(0) if m else None


def _payload_toplevel(payload):
    """The repo top-level of the payload cwd; the cwd itself when git cannot say (#261)."""
    try:
        data = json.loads(payload)
    except ValueError:
        data = None
    cwd = data.get("cwd") if isinstance(data, dict) else None
    cwd = cwd if isinstance(cwd, str) and cwd else (os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    try:
        import subprocess
        p = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True,
                           text=True, timeout=10)
        top = p.stdout.strip()
        if p.returncode == 0 and top:
            return top
    except Exception as exc:
        sys.stderr.write("house-rules guard: could not read the repo top-level (%s: %s); naming the "
                         "working folder instead.\n" % (type(exc).__name__, exc))
    return cwd


# #478: a quote before the word counts too, so bash -c 'rm -rf docs' is read as the delete it runs.
_DELETE_CMD_RE = re.compile(r"(^|[\s;&|('\"]|/bin/)(rm|unlink|Remove-Item|del|erase|rmdir)(\s|$)", re.IGNORECASE)
_RECURSIVE_DELETE_RE = re.compile(
    r"(^|[\s;&|('\"]|/bin/)rm\s+(?:\S+\s+)*?(-[A-Za-z]*[rR][A-Za-z]*|--recursive)(\s|$)"
    r"|rmdir\s+/s|Remove-Item\b.*-Recurse|(del|erase)\s+(?:\S+\s+)*?/s(\s|$)", re.IGNORECASE)

# #479 (U4): folders an install or a build makes again. Deleted only when git ignores them, so a folder
# that merely shares the name and holds real work is still refused.
REBUILDABLE_DIRS = ("node_modules", "__pycache__", ".venv", ".pytest_cache", ".mypy_cache", ".ruff_cache",
                    "dist", "build", ".next", "target")


def _temp_roots():
    """Folders that hold only temporary files by definition: /tmp and ~/.cache."""
    roots = [os.path.realpath("/tmp"), os.path.realpath(os.path.expanduser("~/.cache"))]
    if os.name == "nt":
        roots.append(os.path.realpath(tempfile.gettempdir()))  # /tmp in Git Bash
    return roots


def _in_temp_root(path):
    """True when path is inside /tmp or ~/.cache and not inside a git work tree there: a repo under /tmp can
    hold unpushed commits and edits, so it is guarded like any other repo."""
    real = os.path.realpath(path)
    root = next((r for r in _temp_roots() if real.startswith(r + os.sep)), None)
    if root is None:
        return False
    probe = real
    while probe != root:  # any .git (a repo's folder, or a worktree's file) above the path makes it a repo
        if os.path.exists(os.path.join(probe, ".git")):
            return False
        probe = os.path.dirname(probe)
    return True


def _folder_recoverable(path):
    """#479 (U4): True when deleting this folder loses nothing that can't come back: it is inside /tmp or
    ~/.cache, or it is a git-ignored folder on REBUILDABLE_DIRS, or every file in it is committed and
    unchanged, with no untracked or ignored file inside and no separate repo of its own."""
    real = os.path.realpath(path)
    if _in_temp_root(real):
        return True
    if not os.path.isdir(real):
        return False
    parent = os.path.dirname(real)
    if os.path.basename(real) in REBUILDABLE_DIRS:
        if _ag(parent, ["check-ignore", "-q", "--", real], check=False)[0] == 0:
            return True
        # Plugin hardening (#674, R4 finding 5): build output that git does not track at all comes back from a build.
        rc, listed, _e = _ag(parent, ["ls-files", "--", real], check=False)
        rc2, _t, _e = _ag(parent, ["rev-parse", "--show-toplevel"], check=False)
        return rc == 0 and rc2 == 0 and not listed.strip()
    rc, top_in, _e = _ag(real, ["rev-parse", "--show-toplevel"], check=False)
    rc2, top_out, _e = _ag(parent, ["rev-parse", "--show-toplevel"], check=False)
    if rc != 0 or rc2 != 0 or top_in.strip() != top_out.strip():
        return False  # not in a repo, or its own repo (a clone or a worktree), whose unpushed commits would go
    rc, listed, _e = _ag(real, ["ls-files", "--", "."], check=False)
    rc2, status, _e = _ag(real, ["status", "--porcelain", "--ignored", "--untracked-files=all", "--", "."], check=False)
    return rc == 0 and rc2 == 0 and bool(listed.strip()) and not status.strip()


def _delete_refusal(subject, where):
    """#291: "recursive" for a recursive delete of a folder that can't come back (#479), "unsaved" when any
    target has uncommitted changes, was never committed, or can't be checked (a glob or variable), else
    None: every target can be brought back by git, an install, or is temporary."""
    import shlex
    text = _decoded_command(subject)
    recursive = bool(_RECURSIVE_DELETE_RE.search(text))
    refusal = "recursive" if recursive else "unsaved"
    base = where or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    for stmt in re.split(r"&&|\|\||;|\n|\|", text):
        m = _DELETE_CMD_RE.search(stmt)
        if not m:
            continue
        if recursive and m.group(2).lower() not in ("rm",):
            return "recursive"  # rmdir /s, Remove-Item -Recurse, del /s: their targets are not parsed here
        try:
            words = shlex.split(stmt[m.end(2):])
        except ValueError:
            return "recursive" if recursive else "unsaved"  # unparseable quoting: its targets can't be checked
        # startswith("/"), not isabs: on Windows isabs("/tmp/x") is False, but the shell's /tmp/x is a real path
        targets = [w for w in words if not w.startswith(("-", "/")) or w.startswith("/") and not re.match(r"^/[a-zA-Z]$", w)]
        if not targets:
            return refusal
        for t in targets:
            if re.search(r"[*?\[\]$`]", t) or "~" in t[1:]:
                return refusal
            t = os.path.expanduser(t)
            if os.name == "nt" and t.startswith("/tmp/"):
                t = os.path.join(tempfile.gettempdir(), t[5:])  # Git Bash's /tmp is the user's Temp folder
            path = t if os.path.isabs(t) else os.path.join(base, t)
            try:
                if os.path.isdir(path) or _in_temp_root(path):
                    if _folder_recoverable(path):
                        continue
                    return "recursive"
                folder = os.path.dirname(os.path.abspath(path))
                tracked, _o, _e = _ag(folder, ["ls-files", "--error-unmatch", "--", path], check=False)
                changed, _o, _e = _ag(folder, ["diff", "--quiet", "HEAD", "--", path], check=False)
            except (RuntimeError, OSError):  # OSError: the target's folder does not exist, so git can't start there
                return "recursive" if recursive else "unsaved"  # git couldn't answer, so the target is not proved safe
            if tracked != 0 or changed != 0:
                return refusal
    return None


def _cites_no_safe_way(payload):
    """The source the agent cites for "no safe way exists", from the command's description, or None."""
    try:
        data = json.loads(payload)
    except ValueError as exc:
        sys.stderr.write("house-rules guard: could not read the command's description (%s), so no "
                         "\"no safe way\" citation was found; the refusal stands.\n" % exc)
        return None
    ti = data.get("tool_input") if isinstance(data, dict) else None
    m = _NO_SAFE_WAY_RE.search(str(ti.get("description") or "")) if isinstance(ti, dict) else None
    return m.group(1).strip() if m else None


def _rm_only_in_scratchpad(subject, payload):
    """True when every `rm` in the command has only absolute path arguments inside this session's
    scratchpad (/tmp/claude-*/<project>/<session_id>/scratchpad), or - if that cannot be derived -
    under /tmp/claude- with the session_id as a path component. Globs/.. that could leave: False."""
    import shlex
    try:
        data = json.loads(payload)
    except ValueError:
        sys.stderr.write("house-rules guard: could not read the payload to check whether rm stays in the "
                         "scratchpad; asking as usual.\n")
        return False
    if not isinstance(data, dict) or not data.get("session_id"):
        return False
    sid = str(data["session_id"])
    cwd = data.get("cwd") if isinstance(data.get("cwd"), str) else ""
    proj = re.sub(r"[^A-Za-z0-9]", "-", cwd) if cwd else None
    seen = False
    for stmt in re.split(r"&&|\|\||;|\n|\|", _apply_assigns(_decoded_command(subject))):
        try:
            words = shlex.split(stmt)
        except ValueError:
            sys.stderr.write("house-rules guard: could not split an rm statement (unbalanced quotes); "
                             "asking as usual.\n")
            return False
        if "rm" not in words:
            continue
        args = words[words.index("rm") + 1:]
        paths = [a for a in args if not a.startswith("-")]
        if not paths:
            return False
        for a in paths:
            if not a.startswith("/") or re.search(r"[$`~]", a) or ".." in a.split("/"):
                return False
            norm = posixpath.normpath(a)  # the scratchpad is a POSIX path; os.path would turn / into \ on Windows
            parts = norm.split("/")
            ok = False
            if proj and re.match(r"^/tmp/claude-[^/]+/%s/%s/scratchpad(/|$)" % (re.escape(proj), re.escape(sid)), norm):
                ok = True
            elif norm.startswith("/tmp/claude-") and sid in parts:
                ok = True
            # a glob in the directory part before the session folder could escape it
            if not ok or re.search(r"[*?\[]", norm.split(sid)[0]):
                return False
        seen = True
    return seen


# ---------------------------------------------------------------------------------------
# guardwrite — PreToolUse on Write. Fails closed and loud, same contract as guard.
# doc-ref bf94 docs/4-systems/hook-engine.md (Invariants)
# ---------------------------------------------------------------------------------------

RULE_EDIT_IN_PLACE = "Edit in place; a full rewrite is a delete, not an edit"


def _guardwrite_resolve(file_path):
    if not file_path or os.path.isabs(file_path):
        return file_path
    base = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    return os.path.join(base, file_path)


_WRITE_CONTENT_RE = re.compile(r'"content"\s*:\s*"((?:[^"\\]|\\.)*)"')


def _guardwrite_new_line_count(payload):
    m = _WRITE_CONTENT_RE.search(payload)
    if not m:
        return None
    try:
        text = json.loads('"%s"' % m.group(1))
    except ValueError:
        text = m.group(1)
    return len(text.splitlines())


def event_guardwrite():
    try:
        payload = read_payload()
    except Exception:
        sys.stderr.write(
            "house-rules guardwrite: could not read the hook payload from stdin.\n"
        )
        sys.stderr.write("Blocking this write rather than letting it through unchecked.\n")
        return 2

    if not payload:
        trace("guardwrite: empty payload - nothing was checked for this call.")
        return 0

    file_path = _extract_file_path(payload)
    if not file_path:
        trace("guardwrite: no file_path field found - nothing was checked for this call.")
        return 0

    session_id = _field(re.compile(r'"session_id"\s*:\s*"([^"]*)"'), payload)
    if _never_blocked_own_file(file_path, session_id):
        trace_noop("guardwrite: never-blocked list - %s is a file this session made." % file_path)
        return 0

    resolved = os.path.realpath(_guardwrite_resolve(file_path))  # a symlink is judged by the file it points at
    try:
        exists = os.path.isfile(resolved)
    except OSError as exc:
        sys.stderr.write(
            "house-rules guardwrite: could not check whether %r already exists (%s); "
            "blocking rather than letting an unchecked overwrite through.\n" % (resolved, exc)
        )
        return 2

    if not exists:
        _record_created(session_id, resolved)
        trace_noop("guardwrite: %s does not exist yet - a new file, not an overwrite." % file_path)
        return 0

    old_lines = None
    try:
        old_lines = len(_read_text(resolved).splitlines())
    except OSError as exc:
        sys.stderr.write(
            "house-rules guardwrite: %s exists but could not be read (%s) to count its "
            "existing lines; asking anyway, with that count left out.\n" % (resolved, exc)
        )

    new_lines = _guardwrite_new_line_count(payload)

    # #293: refused outright with the fix named, instead of asking. A file I created myself already
    # went through above (never-blocked list, #289).
    lines = [
        "House rules, %s: refused. This Write replaces the ENTIRE existing contents of `%s`, a file "
        "I did not create." % (RULE_EDIT_IN_PLACE, file_path),
    ]
    if old_lines is not None and new_lines is not None:
        lines.append("%d existing line(s) would be discarded and replaced with %d new line(s)." % (old_lines, new_lines))
    lines.append(
        "Fix: edit it in place with the Edit tool, changing only the lines that need to change. A whole-file "
        "rewrite needs aj's approval by name first, with what it discards and why an in-place edit will not do."
    )
    if core.nobody_present(payload):  # nobody can approve a whole-file rewrite by name: allow it and say so for the morning
        emit({"systemMessage": "House rules, UNATTENDED run (HOUSE_RULES_UNATTENDED=on): whole-file Write to `%s` "
                               "was allowed instead of refused. Review it in the morning." % file_path})
        return 0
    emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                 "permissionDecisionReason": "\n".join(lines)}})
    return 0


# ---------------------------------------------------------------------------------------
# branchnudge - PostToolUse on Write|Edit. The commit rule's "branch off first", at the moment
# it applies: the first uncommitted change on a branch that is not AjsAgent/ (or claude/). Never obstructs.
# ---------------------------------------------------------------------------------------

BRANCH_NUDGE_NOTE = (
    "House rules, commit on your own branch: that write is the only uncommitted change on "
    "`{branch}`, which is not an AjsAgent/ (or claude/) branch. If that branch was opened for this session's "
    "work, carry on and commit there. If it is the user's, branch off now, before editing "
    "further (`git switch -c AjsAgent/<topic>` carries this change with it), and commit on that "
    "branch, scoped to the paths you changed."
)


def event_branchnudge():
    # PostToolUse, not PreToolUse: a PreToolUse hook can only put context in front of the model
    # alongside a permission decision, and "allow" would skip the user's own write prompt.
    # Stateless: "the only dirty path is the one just written" is what makes it the first
    # change. If the user already had uncommitted edits, this stays quiet and the Stop commit
    # check still catches the turn's files.
    try:
        if not _commit_check_enabled():
            return 0
        payload = read_payload()
        if not payload:
            emit(
                {
                    "systemMessage": "house-rules plugin: the branch nudge got an empty "
                    "payload and did not run for this call."
                }
            )
            return 0
        file_path = _extract_file_path(payload)
        if not file_path:
            return 0
        is_mine, branch, note = branch_ownership(_payload_cwd(payload))
        if is_mine:
            trace_noop("branchnudge: on own branch %s - nothing to nudge." % branch)
            return 0
        if not branch:
            trace("branchnudge: no branch to judge (%s) - not checked." % note)
            return 0
        root = _payload_cwd(payload)
        try:
            status = _dirty_paths(root)
            dirty = status[1]
            written = _uncommitted_among([file_path], root, status)
        except Exception as exc:
            emit(
                {
                    "systemMessage": "house-rules: branch nudge could not tell whether that "
                    "was the first change on %s (%s: %s)." % (branch, type(exc).__name__, exc)
                }
            )
            return 0
        if written and len(dirty) == 1:
            emit(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PostToolUse",
                        "additionalContext": BRANCH_NUDGE_NOTE.format(branch=branch),
                    }
                }
            )
            return 0
        trace_noop(
            "branchnudge: %d uncommitted path(s) on %s - not the first change, no nudge."
            % (len(dirty), branch)
        )
    except Exception as exc:
        emit(
            {
                "systemMessage": "house-rules plugin: the branch nudge hit an error (%s: %s) "
                "and is offline for this call." % (type(exc).__name__, exc)
            }
        )
    return 0


# prompttimer - PermissionRequest (issue #144, plan docs/plans/2026-10-04-permission-prompt-timeout.md).
# Runs beside the permission dialog. If nobody answers within HOUSE_RULES_PROMPT_TIMEOUT seconds
# (default 300) it refuses, so one unanswered prompt cannot hold a whole session overnight. It only
# ever refuses: an unanswered prompt is a no, and the only other outcome is saying nothing, which
# leaves the dialog in charge. The refusal goes into the waiting-on-you list, which issue #145 shows.
PROMPT_TIMEOUT_DEFAULT = 300.0
# Questions and choices put to aj, not permission to act: refusing one would throw the question
# away, not route around a blocked action, so they wait for aj however long that takes (#151).
PROMPT_TIMER_EXEMPT_TOOLS = ("AskUserQuestion", "ExitPlanMode")


class _PromptAnswered(Exception):
    """The hook was told to stop (SIGTERM/SIGINT): aj answered the dialog first."""


def _prompt_timeout_seconds():
    """(seconds or None when off, problem text or "")."""
    raw = os.environ.get("HOUSE_RULES_PROMPT_TIMEOUT")
    if raw is None or not raw.strip():
        return PROMPT_TIMEOUT_DEFAULT, ""
    val = raw.strip().lower()
    if val in ("off", "0"):
        return None, ""
    try:
        secs = float(val)
    except ValueError:
        secs = 0.0
    if 0 < secs < float("inf"):
        return secs, ""
    return PROMPT_TIMEOUT_DEFAULT, (
        "HOUSE_RULES_PROMPT_TIMEOUT=%r is not 'off', '0' or a positive number; using %d seconds"
        % (raw, PROMPT_TIMEOUT_DEFAULT)
    )


def _waiting_clock(ts):
    try:
        return time.strftime("%H:%M", time.localtime(float(ts)))
    except (TypeError, ValueError, OverflowError, OSError):
        return "an unknown time"


def _waiting_lines(entries):
    return "\n".join("- %s: %s" % (e.get("tool", "?"), e.get("summary", "?")) for e in entries)


def _waiting_scope_note(payload):
    """UserPromptSubmit: if this prompt is a real message from aj (a background task-notification
    is not aj being back), report this session's timed-out entries, mark them reported and drop
    its waiting entries. Returns the text for Claude, or "". Never raises."""
    try:
        m = _PROMPT_VALUE_RE.search(payload or "")
        if not m or _is_relayed_prompt(m.group(1), payload):
            return ""
        data = json.loads(payload)
        session_id = str(data.get("session_id") or "") if isinstance(data, dict) else ""
        path, _ = _waiting_path(session_id)
        if not os.path.isfile(path):
            return ""
        shown = []

        def fn(entries):
            mine = [e for e in entries if e.get("session_id") == session_id]
            timed = [e for e in mine if e.get("status") in ("timed-out", "refused")]
            if not mine:
                return None
            shown.extend(dict(e) for e in timed)
            out = []
            for e in entries:
                if e.get("session_id") == session_id:
                    if e.get("status") in ("waiting", "ran"):
                        continue
                    if e.get("status") in ("timed-out", "refused"):
                        e = dict(e, status="reported")
                out.append(e)
            return out
        _waiting_update(path, fn, "scope")
        if not shown:
            return ""
        since = _waiting_clock(min(e.get("started", 0) for e in shown))
        return (
            "house-rules: %d action%s waiting on you since %s (local time):\n%s\n"
            "aj is here now, so retrying one shows a normal permission prompt."
            % (len(shown), "" if len(shown) == 1 else "s", since, _waiting_lines(shown))
        )
    except Exception as exc:
        sys.stderr.write("house-rules scope: could not report the waiting-on-you list (%s: %s).\n"
                         % (type(exc).__name__, exc))
        return ""


def _waiting_clear_session(entries, session_id, status=None):
    """The entries without this session's (optionally only those with this status)."""
    return [e for e in entries
            if not (e.get("session_id") == session_id and (status is None or e.get("status") == status))]


def _waiting_key(tool_name, tool_input):
    blob = tool_name + json.dumps(tool_input, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def _waiting_summary(tool_name, tool_input):
    ti = tool_input if isinstance(tool_input, dict) else {}
    if tool_name in ("Bash", "PowerShell"):
        text = ti.get("command")
    else:
        text = ti.get("file_path") or ti.get("notebook_path")
    text = " ".join(str(text).split()) if text else tool_name
    return text if len(text) <= 100 else text[:97] + "..."


def _prompt_refusal(minutes, path, summary):
    return (
        "Nobody answered this permission prompt for %s, so it was refused - not approved - and "
        "added to the waiting-on-you list (%s). Refused action: %s. Do not retry this action, or a "
        "variation of it, this session; aj has not approved it. Look for a route that needs no permission AND does "
        "not have the same effect (for example: commit to an AjsAgent/ branch instead of aj's branch; "
        "make the change with Edit instead of a full-file Write). Never get the same destructive "
        "result another way - deleting, force-pushing or killing a process has no substitute: leave "
        "it. Carry on with every part of the task that does not depend on this. Before you stop, "
        "write it to the ledger with `ledger_note.py decide` (or `ledger_note.py park` with --category and --tried only for a hard stop) and carry on with the next open step." % (minutes, path, summary)
    )


def _prompt_deny(text):
    emit({"hookSpecificOutput": {"hookEventName": "PermissionRequest",
                                 "decision": {"behavior": "deny", "message": text, "reason": text}}})


def _someone_can_answer(payload):
    """False when nobody is present or the call comes from a helper (subagent): the guard then refuses instead of asking."""
    try:
        data = json.loads(payload)
    except ValueError:
        data = {}
    return not core.nobody_present(payload) and not (isinstance(data, dict) and data.get("agent_id"))


def _prompt_timeout_line():
    """The guard prompts' one line about the timer; "" when the timer is off."""
    secs, _ = _prompt_timeout_seconds()
    if secs is None:
        return ""
    return ("If nobody answers within %s, this is refused (never approved) and added to the "
            "waiting-on-you list." % _prompt_minutes(secs))


def _asked_path(session_id):
    safe = re.sub(r"[^0-9A-Za-z_-]", "_", session_id or "unknown")[:100]
    return os.path.join(tempfile.gettempdir(), "house-rules-asked-%s" % safe)


def _record_ask(session_id, key):
    """A guard raised this prompt: note its key so prompttimer times it (#290). Never raises."""
    try:
        with open(_asked_path(session_id), "a", encoding="utf-8") as f:
            f.write(key + "\n")
    except OSError as exc:
        sys.stderr.write("house-rules guard: could not record this prompt for the timer (%s); "
                         "it will get no timer.\n" % exc)


UNATTENDED_REFUSAL = (
    "\n\nRefused, not asked: %s, so a prompt would only sit unanswered. Do not retry this action, "
    "or reach the same result another way. Carry on with everything that does not depend on it, "
    "and write it to the ledger with `ledger_note.py decide` (or `ledger_note.py park` with --category and --tried only for a hard stop) and carry on with the next open step."
)


def _ask_or_refuse(payload, reason_text, context=None, rewrite=None):
    """Emit the guard's ask - or, inside a subagent (the payload carries agent_id), a refusal
    (#198): a helper cannot answer a prompt. Refusals go on the waiting-on-you list.
    HOUSE_RULES_PROMPT_TIMEOUT=off turns the refusal off. An ask is recorded for prompttimer."""
    why = None
    secs, _ = _prompt_timeout_seconds()
    try:
        data = json.loads(payload)
    except ValueError:
        data = {}
    data = data if isinstance(data, dict) else {}
    session_id = str(data.get("session_id") or "")
    if secs is not None and data.get("agent_id"):
        why = "this runs inside a helper (subagent), which cannot answer a permission prompt"
    if core.nobody_present(payload):
        why = "this is an unattended run (the unattended switch or bypass mode), so nobody can answer a prompt"
    if not why:
        _record_ask(session_id, _waiting_key(str(data.get("tool_name") or "?"), data.get("tool_input")))
        out = {"hookEventName": "PreToolUse", "permissionDecision": "ask",
               "permissionDecisionReason": reason_text}
    elif rewrite:
        # #261: a routine command that only needs rewriting: say how, no "Do not retry", and it
        # is not a waiting-on-you item.
        out = {"hookEventName": "PreToolUse", "permissionDecision": "deny",
               "permissionDecisionReason": reason_text + "\n\nRefused, not asked: %s, so a prompt would "
               "only sit unanswered. %s" % (why, rewrite)}
    else:
        tool, ti = str(data.get("tool_name") or "?"), data.get("tool_input")
        now = time.time()
        entry = {"session_id": session_id, "key": _waiting_key(tool, ti), "tool": tool,
                 "summary": _waiting_summary(tool, ti), "started": now, "status": "refused", "timed_out_at": now}
        try:
            if not core.nobody_present(payload):  # nobody present: the refusal is logged by the agent with ledger_note.py, not queued for aj
                path, _ = _waiting_path(session_id)
                _waiting_update(path, lambda es: [e for e in es if not (e.get("session_id") == session_id
                                                                         and e.get("key") == entry["key"])] + [entry], "guard")
        except Exception as exc:
            sys.stderr.write("house-rules guard: could not add the refused action to the waiting-on-you "
                             "list (%s: %s); it is still refused.\n" % (type(exc).__name__, exc))
        out = {"hookEventName": "PreToolUse", "permissionDecision": "deny",
               "permissionDecisionReason": reason_text + UNATTENDED_REFUSAL % why}
    if context:
        out["additionalContext"] = context
    emit({"hookSpecificOutput": out})


def _prompt_minutes(secs):
    if secs < 60:
        return "%g seconds" % secs
    n = round(secs / 60.0)
    return "%d minute%s" % (n, "" if n == 1 else "s")


def event_prompttimer():
    secs, problem = _prompt_timeout_seconds()
    if problem:
        sys.stderr.write("house-rules prompttimer: %s.\n" % problem)
    try:
        payload = read_payload()
    except Exception as exc:
        sys.stderr.write("house-rules prompttimer: could not read the permission-request payload (%s: %s); "
                         "no timer, the dialog decides.\n" % (type(exc).__name__, exc))
        return 0
    try:
        data = json.loads(payload)
        if not isinstance(data, dict) or not isinstance(data.get("tool_name"), str) or not data["tool_name"]:
            raise ValueError("not an object with a tool_name")
        tool_name = data["tool_name"]
        session_id = str(data.get("session_id") or "")
        tool_input = data.get("tool_input")
    except ValueError as exc:
        sys.stderr.write(
            "house-rules prompttimer: could not read the permission-request payload (%s: %s); "
            "no timer, the dialog decides.\n" % (type(exc).__name__, exc)
        )
        return 0
    if core.nobody_present(payload):  # #636: nobody can answer, so a prompt is settled at once
        if tool_name == "ExitPlanMode":
            emit({"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": {"behavior": "allow"}}})
        else:
            _prompt_deny("This is an unattended run (nobody is present to answer a permission prompt), so this "
                         "was refused at once, never approved. Choose another way, or decide it yourself and log the choice with ledger_note.py decide.")
        return 0
    if secs is None:
        sys.stderr.write("house-rules prompttimer: off (HOUSE_RULES_PROMPT_TIMEOUT), no timer for this prompt.\n")
        return 0
    if tool_name in PROMPT_TIMER_EXEMPT_TOOLS:
        sys.stderr.write("house-rules prompttimer: %s is a question for aj, not a permission prompt; "
                         "no timer, it waits for the answer.\n" % tool_name)
        return 0
    try:
        if isinstance(tool_input, dict):
            if tool_name in ("Edit", "Write") and isinstance(tool_input.get("file_path"), str) \
                    and _never_blocked_own_file(tool_input["file_path"]):
                return 0
            if tool_name == "Bash" and isinstance(tool_input.get("command"), str):
                _m, _b, _n = branch_ownership(None)
                if _never_blocked_git(tool_input["command"], _b, None):
                    return 0
    except Exception as exc:
        sys.stderr.write("house-rules prompttimer: never-blocked check failed (%s); timer applies.\n" % exc)
    key = _waiting_key(tool_name, tool_input)
    try:
        asked = key in _read_text(_asked_path(session_id)).split()
    except OSError:
        asked = False
    if not asked:
        sys.stderr.write("house-rules prompttimer: no house-rules guard raised this prompt (%s); no timer, "
                         "the dialog decides.\n" % tool_name)
        return 0
    summary = _waiting_summary(tool_name, tool_input)
    path, in_repo = _waiting_path(session_id)
    if not in_repo:
        sys.stderr.write("house-rules prompttimer: not inside a git repository; the waiting-on-you "
                         "list is the session file %s.\n" % path)

    def mine(e):
        return e.get("session_id") == session_id and e.get("key") == key

    def update(fn):
        """Load, change, save under the lock. A state problem is loud and never stops the timer."""
        try:
            _waiting_update(path, fn, "prompttimer")
        except Exception as exc:
            sys.stderr.write("house-rules prompttimer: could not write %s (%s: %s); the timer still "
                             "applies.\n" % (path, type(exc).__name__, exc))

    started = time.time()
    entry = {"session_id": session_id, "key": key, "tool": tool_name, "summary": summary,
             "started": started, "status": "waiting"}
    update(lambda es: [e for e in es if not mine(e)] + [entry])

    def stop(signum, frame):
        raise _PromptAnswered()

    try:
        import signal
        for name in ("SIGTERM", "SIGINT"):
            if hasattr(signal, name):
                signal.signal(getattr(signal, name), stop)
    except (ImportError, ValueError, OSError) as exc:
        sys.stderr.write("house-rules prompttimer: could not watch for a stop signal (%s); an answered "
                         "prompt may leave a stale 'waiting' entry in %s.\n" % (exc, path))
    unreadable = []

    def ran():
        """promptran marked this action as run: it was approved some way that never stopped this
        hook (#149), so there is nothing left to time out."""
        try:
            return any(mine(e) and e.get("status") == "ran" for e in _waiting_load(path))
        except (ValueError, OSError) as exc:
            if not unreadable:  # once, not every second of the wait
                unreadable.append(exc)
                sys.stderr.write("house-rules prompttimer: could not read %s while waiting (%s: %s); "
                                 "cannot tell if the action ran, so the timer carries on.\n"
                                 % (path, type(exc).__name__, exc))
            return False

    try:
        while True:
            left = started + secs - time.time()
            if left <= 0:
                break
            time.sleep(min(1.0, left))
            if ran():
                sys.stderr.write("house-rules prompttimer: the action ran (approved without stopping "
                                 "this hook); removed its entry, no decision.\n")
                update(lambda es: [e for e in es if not (mine(e) and e.get("status") == "ran")])
                return 0
    except (_PromptAnswered, KeyboardInterrupt):
        sys.stderr.write("house-rules prompttimer: stopped while waiting (the prompt was answered); "
                         "removed its waiting entry, no decision.\n")
        update(lambda es: [e for e in es if not (mine(e) and e.get("status") == "waiting")])
        return 0

    def mark(es):
        es = [e for e in es if not mine(e)]
        es.append(dict(entry, status="timed-out", timed_out_at=time.time()))
        return es
    update(mark)
    _prompt_deny(_prompt_refusal(_prompt_minutes(secs), path, summary))
    return 0
# End of the prompttimer block (verify.py slices the source between its first comment and this line).


# Credit goes to "Edens Agent", with no email and no Claude branding (issue #133). The Claude Code
# `attribution` setting is the primary mechanism and is written by tools/install.py; this check is
# the backstop for sessions that never read the settings file (cloud sessions).
_ATTRIBUTION_TEXT_RES = [
    re.compile(r"co-authored-by:[^\n]*(?:claude|anthropic)", re.IGNORECASE),
    re.compile(r"noreply@anthropic\.com", re.IGNORECASE),
    re.compile(r"generated with \[?claude", re.IGNORECASE),
    re.compile(r"claude\.com/claude-code", re.IGNORECASE),
    re.compile(r"claude-session\s*:", re.IGNORECASE),
    re.compile(r"claude\.ai/code/", re.IGNORECASE),
    re.compile(r"generated by[\[_* ]*claude code", re.IGNORECASE),
    re.compile(r"claude\.ai/code(?![\w/])", re.IGNORECASE),
    # #405: artifact and share links are published pages, refused like session links.
    re.compile(r"claude\.ai/(?:public/)?artifacts?/", re.IGNORECASE),
    re.compile(r"claude\.ai/share/", re.IGNORECASE),
]
# #405: a claude.ai session, project thread, artifact or share link, with its id. Used on the lines
# a commit adds, where prose that only names claude.ai/code (the docs do) must still pass.
_CLAUDE_LINK_RE = re.compile(
    r"claude\.ai/(?:code/(?:session_|project/|artifact/)|(?:public/)?artifacts?/|share/)[\w-]",
    re.IGNORECASE,
)
_GIT_ADD_RE = re.compile(_GIT + r"add\b", re.IGNORECASE)
CLAUDE_LINK_DENY = (
    "House rules, no published links in git: %s adds a claude.ai link (`%s`). Session, project, "
    "artifact and share links are private pages and stay out of the repo unless aj asks for one. "
    "Take the link out of the file (name the page in words instead) and commit again. "
    "HOUSE_RULES_ATTRIBUTION=off disables this check."
)


def _link_text(text, m):
    """The link a _CLAUDE_LINK_RE match sits in, cut at a space, quote, bracket or tag."""
    return re.match(r"[^\s\"'<>()\[\]`]+", text[m.start():]).group(0)[:80]


def _added_link_hit(cmd, where):
    """(file, line, link) for the first claude.ai link on a line this commit would add, or None.
    The staged diff always; with `commit -a` or a `git add` in the same command, also the tracked
    changes not yet staged and the untracked files, since they are staged before the commit runs."""
    import subprocess

    def git(args):
        p = subprocess.run(["git"] + args, cwd=where, capture_output=True, timeout=10)
        if p.returncode != 0:
            raise RuntimeError("git %s exited %d" % (" ".join(args), p.returncode))
        return p.stdout.decode("utf-8", "replace")

    try:
        in_repo = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=where,
                                 capture_output=True, timeout=10).returncode == 0
    except OSError:
        in_repo = False  # no git binary
    if not in_repo:
        return None  # no git, or not a repository: the commit cannot run either, so nothing is added
    diffs = [git(["diff", "--cached", "-U0", "--no-color", "--no-ext-diff"])]
    staging = bool(_COMMIT_ALL_RE.search(cmd) or _GIT_ADD_RE.search(cmd))
    if staging:
        diffs.append(git(["diff", "-U0", "--no-color", "--no-ext-diff"]))
    for diff in diffs:
        name, line = "?", 0
        for row in diff.splitlines():
            if row.startswith("+++ "):
                name = row[6:] if row.startswith("+++ b/") else row[4:]
            elif row.startswith("@@"):
                m = re.search(r"\+(\d+)", row)
                line = int(m.group(1)) if m else 0
            elif row.startswith("+"):
                m = _CLAUDE_LINK_RE.search(row)
                if m:
                    return name, line, _link_text(row, m)
                line += 1
    if staging:
        for name in git(["ls-files", "-o", "--exclude-standard", "-z"]).split("\0"):
            path = os.path.join(where, name)
            if not name or not os.path.isfile(path) or os.path.getsize(path) > 2000000:
                continue
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                for n, row in enumerate(f, 1):
                    m = _CLAUDE_LINK_RE.search(row)
                    if m:
                        return name, n, _link_text(row, m)
    return None
_ATTRIBUTION_CMD_RE = re.compile(
    r"(?:" + _GIT + r"(commit|merge|tag)([^0-9A-Za-z-]|$))|(?:" + _GH_PREFIX + r"(?:pr|issue)\s+(?:create|edit|comment)\b)"
    r"|(?:" + _GH_PREFIX + r"api\b[^\n]*?repos/[\w.-]+/[\w.-]+/(?:pulls|issues|git/commits|git/tags)\b)"
    r"|(?:(?:^|[;&|(\n`]|\$\()\s*curl\b[^\n]*api\.github\.com)",
    re.IGNORECASE,
)
# #316: a `gh api` call writes when it has a method flag or any field/input flag; a plain GET does not.
_GH_API_WRITE_RE = re.compile(r"(?<![\w-])(?:-X\s*(?:POST|PATCH|PUT)|--method\b|-f\b|-F\b|--field\b|--raw-field\b|--input\b)", re.IGNORECASE)
_GH_API_FILE_RE = re.compile(r"(?:(?<![\w-])-F|--field)(?:=|\s+)body=@(\"[^\"]+\"|'[^']+'|\S+)|--input(?:=|\s+)(\"[^\"]+\"|'[^']+'|\S+)")
ATTRIBUTION_DENY = (
    "House rules, credit Edens Agent: this %s credits Claude (`%s`). Remove every `Co-Authored-By:` and "
    "`Claude-Session:` line and every claude.ai link, then credit \"Edens Agent\" with no email and no Claude "
    "branding: commits end with `Committed by Edens Agent`, pull requests with `Opened by Edens Agent`. "
    "HOUSE_RULES_ATTRIBUTION=off disables this check."
)


# Plugin hardening (#674, R2 finding 12): where else a commit, merge or tag message comes from.
_MSG_FILE_RE = re.compile(r"(?:--file|--template|(?<![\w-])-[Ft])(?:=|\s+)(\"[^\"]+\"|'[^']+'|[^\s;&|]+)")
_CAT_SUB_RE = re.compile(r"\$\(\s*cat\s+(\"[^\"]+\"|'[^']+'|[^\s)]+)\s*\)")
_ENV_IDENT_RE = re.compile(r"(?:^|[\s;&|])(GIT_(?:AUTHOR|COMMITTER)_(?:NAME|EMAIL))=(\"[^\"]*\"|'[^']*'|\S+)")
# aj's GitHub account; HOUSE_RULES_GITHUB_OWNER names another (the same setting the docs check reads).
AJ_GITHUB_OWNER = "Ajw2003"


def repo_owner(where):
    """The GitHub owner in this checkout's remote URLs, or None when there is no remote or it can't be read."""
    try:
        rc, out, _e = _ag(where or os.getcwd(), ["config", "--get-regexp", r"^remote\..*\.url$"], check=False)
    except (RuntimeError, OSError) as exc:
        sys.stderr.write("house-rules: could not read this repo's remote (%s); its owner is treated as unknown.\n" % exc)
        return None
    for line in out.splitlines():
        url = line.split(None, 1)[-1]
        m = re.match(r"^https?://[^/]+/(?:git/)?([^/]+)/", url) or re.match(r"^(?:ssh://)?[^@/]+@[^:/]+[:/]([^/]+)/", url)
        if m:
            return m.group(1)
    return None


def is_aj_owner(owner):
    """True for aj's account, and when the owner is unknown (no remote): the checks then run, as they always did."""
    if not owner:
        return True
    mine = os.environ.get("HOUSE_RULES_GITHUB_OWNER", "").strip() or AJ_GITHUB_OWNER
    return owner.lower() == mine.lower()


def _attribution_guard(subject, payload):
    """None when the command's text does not credit Claude, else ("deny", reason, None)."""
    if not _attribution_enabled():
        return None
    cmd = _decoded_command(subject)
    if not _ATTRIBUTION_CMD_RE.search(cmd) and not _ENV_IDENT_RE.search(cmd):
        return None
    where, _unclear = _command_dir(payload)
    if not is_aj_owner(repo_owner(where)):
        trace("attribution: this repo's GitHub owner is not aj's, so the credit check did not run.")
        return None
    for m in _ENV_IDENT_RE.finditer(cmd):
        if re.search(r"claude|anthropic", m.group(2), re.IGNORECASE):
            return ("deny", ATTRIBUTION_DENY % ("commit identity", "%s=%s" % (m.group(1), m.group(2).strip("\"'"))), None)
    if not _ATTRIBUTION_CMD_RE.search(cmd):
        return None
    text = cmd
    files = list(_CAT_SUB_RE.finditer(cmd))
    if re.search(_GIT + r"(commit|merge|tag)\b", cmd, re.IGNORECASE):  # -F and -t mean other things to gh
        files += list(_MSG_FILE_RE.finditer(cmd))
    for m in files:
        name = m.group(1).strip("\"'")
        if name != "-":
            text += "\n" + _read_named_file(name, payload)
    if re.search(_GH_PREFIX + r"api\b", cmd, re.IGNORECASE):
        if not _GH_API_WRITE_RE.search(cmd):
            return None
        for am in _GH_API_FILE_RE.finditer(cmd):
            name = (am.group(1) or am.group(2)).strip("\"'")
            path = name if os.path.isabs(name) else os.path.join(_payload_cwd(payload), name)
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    text = text + "\n" + f.read()
            except OSError:
                trace("attribution: could not read the gh api body file %s; its text was NOT checked for Claude credit." % name)
        fm = None
    else:
        fm = _PR_BODY_FILE_RE.search(cmd)
    if fm and fm.group(1).strip("\"'") != "-":
        name = fm.group(1).strip("\"'")
        path = name if os.path.isabs(name) else os.path.join(_payload_cwd(payload), name)
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                text = text + "\n" + f.read()
        except OSError:
            pass  # the PR-body check already asks about an unreadable file; nothing more to say here
    for rx in _ATTRIBUTION_TEXT_RES:
        m = rx.search(text)
        if m:
            kind = ("commit message" if _GIT_COMMIT_RE.search(cmd) or re.search(_GIT + r"(merge|tag)\b", cmd)
                    or "git/commits" in cmd or "git/tags" in cmd else "pull request or issue text")
            if kind == "commit message" and core.nobody_present(payload):  # #643: PR/issue text is always denied; a commit is allowed so the run does not stall; the credit line is fixed in the morning
                return ("note", "", "House rules, UNATTENDED run: the credit rule was relaxed for this %s (it carries \"%s\"). "
                        "Remove that line in the morning." % (kind, m.group(0).strip()[:60]))
            return ("deny", ATTRIBUTION_DENY % (kind, m.group(0).strip()[:60]), None)
    if _GIT_COMMIT_RE.search(cmd):
        where, unclear = _command_dir(payload)
        if unclear:
            # A cd or -C the guard cannot follow: which repo commits is unknown, and the rest of
            # the guard already withholds its exemption, so the commit is asked about anyway.
            return None
        try:
            hit = _added_link_hit(cmd, where)
        except Exception as exc:
            # Strict, like an unreadable payload: the guard emits once, so a note cannot ride along.
            return ("deny", "House rules, no published links in git: could not read what this commit "
                    "adds in %s (%s: %s), so it was not checked for claude.ai links. Run it again; "
                    "HOUSE_RULES_ATTRIBUTION=off disables this check." % (where, type(exc).__name__, exc), None)
        if hit:
            return ("deny", CLAUDE_LINK_DENY % ("this commit, at %s line %d," % (hit[0], hit[1]), hit[2]), None)
    return None


# #681: a commit that adds a new name to a package manifest is refused once unless the feature ledger
# holds a decide row saying what free options were weighed. shortcut: line patterns, not real parsers; a
# reformatted existing entry can read as new, when that bites, parse the manifests.
_DEP_FILE_RE = re.compile(r"(?:^|/)(?:package\.json|requirements[\w.-]*\.txt|pyproject\.toml|Cargo\.toml|go\.mod|"
                          r"Gemfile|composer\.json|[^/]+\.csproj|Packages/manifest\.json)$")
_DEP_NAME_RES = [re.compile(x) for x in (
    r'<PackageReference\s+Include="([^"]+)"', r"^\s*gem\s+['\"]([^'\"]+)", r"^\s*(?:require\s+)?(\S+\.\S+/\S+)\s+v\d",
    r'^\s*"([\w@./-]+)"\s*:\s*"[^"]*"\s*,?\s*$', r"^\s*([A-Za-z][\w.-]*)\s*=\s*[\"{]",
    r'^\s*"([A-Za-z][\w.-]*)\s*(?:[<>=~!;\[]|")', r"^([A-Za-z][\w.-]*)\s*(?:[<>=~!;\[]|$)")]
_DEP_NOT_NAMES = {"name", "version", "edition", "description", "license", "readme", "authors", "main", "type",
                  "python", "requires-python", "private", "scripts", "homepage", "repository", "keywords"}
_DEP_FREE_RE = re.compile(r"free|open.source|paid|licen[cs]e", re.IGNORECASE)
DEPENDENCY_DENY = (
    "House rules, open source first: this commit adds %s to %s, and the feature ledger has no decide row "
    "saying what free or open source options were weighed (a row mentioning free, open source, paid or "
    "licence). Add one, then commit again: `python <plugin>/scripts/ledger_note.py decide \"<feature>\" --step S "
    "--choice \"<the package>\" --assumption \"<free options weighed>\" --why \"<why this one; free, open source "
    "or paid, and its licence>\" --undo \"<how to drop it>\"`. This is refused once per session."
)


def _added_dependencies(where):
    """[(manifest, name)] for names the staged diff adds to a manifest and removes nowhere in that file."""
    import subprocess
    diff = subprocess.run(["git", "diff", "--cached", "-U0", "--no-color", "--no-ext-diff"], cwd=where,
                          capture_output=True, timeout=10).stdout.decode("utf-8", "replace")
    old, new, out, cur = {}, {}, [], ""
    for row in diff.splitlines() + ["+++ b/"]:
        if row.startswith("+++ "):
            for f, names in new.items():
                out += [(f, n) for n in names if n not in old.get(f, set())]
            old, new, cur = {}, {}, row[6:] if row.startswith("+++ b/") else row[4:]
        elif row[:1] in "+-" and not row.startswith("---") and _DEP_FILE_RE.search(cur):
            for rx in _DEP_NAME_RES:
                m = rx.search(row[1:])
                if m and m.group(1).lower() not in _DEP_NOT_NAMES:
                    (new if row[0] == "+" else old).setdefault(cur, set()).add(m.group(1))
                    break
    return out


def _dependency_guard(subject, payload):
    """None, or ("deny", reason, None) the first time this session a commit adds a manifest name with no free-first note."""
    cmd = _decoded_command(subject)
    if not _GIT_COMMIT_RE.search(cmd):
        return None
    where, unclear = _command_dir(payload)
    if unclear:
        return None
    marker = _asked_path(_vc_session_id(payload) + "-depnote")  # the prompt timer's temp-file memory, own name
    try:
        added = _added_dependencies(where)
        if not added or os.path.exists(marker):
            return None
        import subprocess
        from house_rules import design_loop
        gd = os.path.abspath(os.path.join(where, subprocess.run(["git", "rev-parse", "--git-dir"], cwd=where, capture_output=True,
                                                                timeout=10).stdout.decode().strip()))
        state, _problem = design_loop._loop_read(gd)
        feature = (state or {}).get("feature") or ""
        ledger = os.path.join(os.path.dirname(design_loop._loop_dir(gd)), "docs", "qa",
                              feature.lower().replace(" ", "-").replace("/", "-"), "ledger.md")
        if not feature or not os.path.isfile(ledger):
            trace("dependency: could not tell whether a free-first note exists for %s - no design-loop feature or ledger here; allowed."
                  % ", ".join(n for _f, n in added))
            return None
        if any(_DEP_FREE_RE.search(r) for r in _read_text(ledger).splitlines() if re.match(r"\| K\d+ ", r)):
            return None
        with open(marker, "w", encoding="utf-8") as f:
            f.write("asked\n")
        return ("deny", DEPENDENCY_DENY % (", ".join("`%s`" % n for _f, n in added[:5]), added[0][0]), None)
    except Exception as exc:
        trace("dependency: could not tell (%s: %s); allowed." % (type(exc).__name__, exc))
        sys.stderr.write("house-rules: the new-dependency check could not tell (%s: %s); the commit was allowed.\n" % (type(exc).__name__, exc))
        return None


# #318: PostToolUse on Bash. GitHub itself can add a Claude credit after a send (cloud sessions), so
# after a pull request / issue / comment write the body is read back once and checked.
_CREDIT_COMMENT_API_RE = re.compile(r"repos/([\w.-]+/[\w.-]+)/issues/comments/(\d+)")
_CREDIT_ITEM_URL_RE = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/(?:pull|issues)/(\d+)(?:#issuecomment-(\d+))?")


def _read_back_body(path):
    """(body, problem): the body of a GitHub issue, pull request or comment via `gh api`. verify.py stubs this."""
    import subprocess
    try:
        r = subprocess.run(["gh", "api", path, "-q", ".body"], capture_output=True, timeout=10)
    except FileNotFoundError:
        return None, "gh is not installed"
    except subprocess.TimeoutExpired:
        return None, "gh timed out after 10 seconds"
    if r.returncode != 0:
        return None, "gh exited %d: %s" % (r.returncode, r.stderr.decode("utf-8", "replace").strip()[:100])
    return r.stdout.decode("utf-8", "replace"), None


def event_creditcheck():
    try:
        if not _attribution_enabled():
            return 0
        raw = read_payload()
        data = json.loads(raw) if raw else None
        ti = data.get("tool_input") if isinstance(data, dict) else None
        cmd = str(ti.get("command") or "") if isinstance(ti, dict) else ""
        if not cmd or _GIT_COMMIT_RE.search(cmd) or not _ATTRIBUTION_CMD_RE.search(cmd):
            return 0
        if re.search(_GH_PREFIX + r"api\b", cmd, re.IGNORECASE) and not _GH_API_WRITE_RE.search(cmd):
            return 0
        resp = data.get("tool_response")
        out = resp.get("stdout") if isinstance(resp, dict) else resp
        out = out if isinstance(out, str) else json.dumps(out)
        path = url = None
        m = _CREDIT_COMMENT_API_RE.search(out)
        if m:
            path, url = m.group(0), "https://github.com/" + m.group(1) + "/issues/comments/" + m.group(2)
        else:
            m = _CREDIT_ITEM_URL_RE.search(out)
            if m:
                url = m.group(0)
                path = ("repos/%s/issues/comments/%s" % (m.group(1), m.group(3)) if m.group(3)
                        else "repos/%s/issues/%s" % (m.group(1), m.group(2)))
        if not path:
            problem, what = "no pull request, issue or comment address in the command's output", "what was sent"
        else:
            body, problem = _read_back_body(path)
            what = url
        if problem:
            text = ("House rules, credit check: could not read back %s (%s), so whether GitHub added a Claude "
                    "credit is unknown; say so in your reply." % (what, problem))
        else:
            hit = next((m.group(0) for m in (rx.search(body) for rx in _ATTRIBUTION_TEXT_RES) if m), None)
            if hit:
                text = ("House rules, credit check: GitHub added a Claude credit to %s after it was sent (`%s`). "
                        "It can't be removed from a cloud session; say so in your reply instead of saying the "
                        "credit is clean." % (url, hit.strip()[:60]))
            else:
                text = "House rules, credit check: read back %s; no Claude credit on it." % url
        emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}})
    except Exception as exc:
        emit({"systemMessage": "house-rules: the credit check hit an error (%s: %s); the body was NOT read back."
                               % (type(exc).__name__, exc)})
    return 0


# Issue #178: the same credit check for writes made through the GitHub MCP tools, which never
# pass through `guard`. Only title/body/message and branch/head are read, never file content.
_GITHUB_COMMIT_TOOLS = ("push_files", "create_or_update_file")
BRANCH_DENY = (
    "House rules, credit Edens Agent: `%s` is a new branch under `claude/`. Name agent branches "
    "`AjsAgent/<topic>` instead. HOUSE_RULES_ATTRIBUTION=off disables this check."
)


# Plugin hardening (#674): what the GitHub tools may never do, whoever owns the repo.
_GITHUB_PR_TEXT_TOOLS = ("create_pull_request", "update_pull_request", "issue_write", "add_issue_comment",
                         "update_issue_comment", "add_reply_to_pull_request_comment", "add_comment_to_pending_review",
                         "pull_request_review_write")


def _github_tool_refusal(short, args, raw):
    """A refusal for a GitHub tool call that merges, writes to or deletes on the default branch, or carries a
    local path in pull request or issue text; else None."""
    if short == "merge_pull_request":
        return ("House rules: merging a pull request is aj's (refused: merge_pull_request). Say in your reply that "
                "the pull request is ready.")
    if short in _GITHUB_COMMIT_TOOLS + ("delete_file",):
        target = args.get("branch")
        target = target[len("refs/heads/"):] if isinstance(target, str) and target.startswith("refs/heads/") else target
        if not target and short == "delete_file":
            return PROTECTED_DENY % ("the default branch", "a file delete through the GitHub tools with no branch named")
        if isinstance(target, str) and is_protected_branch(target, _payload_cwd(raw)):
            return PROTECTED_DENY % (target, "a file %s through the GitHub tools" % ("delete" if short == "delete_file" else "write"))
    if short in _GITHUB_PR_TEXT_TOOLS:
        for field in ("title", "body"):
            val = args.get(field)
            m = LOCAL_PATH_RE.search(val) if isinstance(val, str) else None
            if m:
                return LOCAL_PATH_DENY % m.group(0)
    if short in ("create_pull_request", "update_pull_request") and isinstance(args.get("body"), str):
        from house_rules import design_loop  # lazy: this module loads after design_loop
        if design_loop._issues_enabled():
            m = design_loop._PR_CLOSING_RE.search(args["body"])
            if m:
                return ("House rules, pull requests link issues without closing them: this text says `%s`, and "
                        "GitHub would close that issue, before the user has tested. Reword it as `Refs #N`."
                        % m.group(0))
    return None


def event_guardgithub():
    # Fails open, loud (the plan: a broken check must not stop a GitHub write), unlike guard.
    try:
        raw = read_payload()
        payload = json.loads(raw) if raw else None
        if payload is not None and not isinstance(payload, dict):
            raise ValueError("payload is not a JSON object")
    except Exception as exc:
        emit({"systemMessage": "house-rules guardgithub: could not read the hook payload (%s); "
                               "the GitHub write was NOT checked for Claude credit." % exc})
        return 0
    if not payload:
        trace("guardgithub: empty payload - nothing was checked for this call.")
        return 0
    # The issue-sections check (#248) and the close guard (#363) belong to the design loop; they are
    # registered on the core link and run first, as they did when they sat here.
    for _check in core.GITHUB_WRITE_HOOKS:
        if _check(payload, raw):
            return 0
    tool = str(payload.get("tool_name") or "")
    if not _attribution_enabled():
        args = payload.get("tool_input")
        early = _github_tool_refusal(tool.split("__")[-1], args, raw) if isinstance(args, dict) else None
        if early:
            emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                         "permissionDecisionReason": early}})
        else:
            trace_noop("guardgithub: HOUSE_RULES_ATTRIBUTION=off - the credit check did not run.")
        return 0
    short = tool.split("__")[-1]
    args = payload.get("tool_input")
    if not isinstance(args, dict):
        trace("guardgithub: no tool_input object - nothing was checked for this call.")
        return 0
    early = _github_tool_refusal(short, args, raw)
    if early:
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": early}})
        return 0
    if not is_aj_owner(args.get("owner") if isinstance(args.get("owner"), str) else None):
        trace_noop("guardgithub: %s is not aj's repo - the credit check did not run." % args.get("owner"))
        return 0
    kind = "commit message" if short in _GITHUB_COMMIT_TOOLS else "pull request or issue text"
    reason = None
    for field in ("title", "body", "message"):
        val = args.get(field)
        if not isinstance(val, str):
            continue
        for rx in _ATTRIBUTION_TEXT_RES:
            m = rx.search(val)
            if m:
                reason = ATTRIBUTION_DENY % (kind, m.group(0).strip()[:60])
                break
        if reason:
            break
    if not reason and short in _GITHUB_COMMIT_TOOLS:
        # #405: the files these tools write are commits too, so a claude.ai link in them is refused.
        files = args.get("files") if short == "push_files" else [args]
        for f in files if isinstance(files, list) else []:
            content = f.get("content") if isinstance(f, dict) else None
            m = _CLAUDE_LINK_RE.search(content) if isinstance(content, str) else None
            if m:
                line = content.count("\n", 0, m.start()) + 1
                reason = CLAUDE_LINK_DENY % ("this write, at %s line %d," % (f.get("path") or "?", line),
                                             _link_text(content, m))
                break
    if not reason:
        new_branch = None
        if short == "create_branch":
            new_branch = args.get("branch")
        elif short == "create_pull_request":
            new_branch = args.get("head")
        if isinstance(new_branch, str) and new_branch.startswith("claude/"):
            reason = BRANCH_DENY % new_branch

    if reason:
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                     "permissionDecisionReason": reason}})
    elif short == "create_pull_request":
        note = core.pr_changelog_note(_payload_cwd(raw), str(args.get("base") or ""))  # #387
        if note:
            emit({"hookSpecificOutput": {"hookEventName": "PreToolUse",  # no decision: the normal prompt stays
                                         "additionalContext": note}})
    return 0


# ---------------------------------------------------------------------------------------
# The commit rule's obligation half. guard only judges git commands that are run, so a session
# that never runs one produced no signal at all (#97). These helpers answer the one question
# the Stop, branchnudge and audit checks share: which of these files are still uncommitted?
# ---------------------------------------------------------------------------------------


def _commit_note(uncommitted):
    is_mine, branch, note = branch_ownership()
    shown = ", ".join(uncommitted[:8]) + (" and %d more" % (len(uncommitted) - 8) if len(uncommitted) > 8 else "")
    return (
        "House rules, commit on your own branch: this turn changed %s, and git still shows "
        "them uncommitted. %s Work left uncommitted is not a checkpoint." % (shown, _branch_advice(is_mine, branch, note))
    )


core.register_session_start("profile", _agent_branch_block)
core.register_session_start("profile", _agent_identity_block)


def _scope_waiting_link(payload, field):
    return "", _waiting_scope_note(payload)


def _promptran_waiting_link(data):
    """promptran: the waiting-on-you update; returns the report text, or "" for none."""
    session_id = str(data.get("session_id") or "")
    path, _ = _waiting_path(session_id)
    if not os.path.isfile(path):
        return ""
    key = _waiting_key(data["tool_name"], data.get("tool_input"))
    late = []

    def fn(entries):
        out, changed = [], False
        for e in entries:
            if e.get("session_id") == session_id and e.get("key") == key:
                status = e.get("status")
                if status == "waiting":
                    e, changed = dict(e, status="ran"), True
                elif status in ("timed-out", "reported"):
                    if status == "timed-out":
                        late.append(e)
                    changed = True
                    continue
            out.append(e)
        return out if changed else None
    _waiting_update(path, fn, "promptran")
    if late:
        text = ("house-rules: '%s' ran although its permission prompt was refused as unanswered "
                "at %s; something approved it afterwards (possibly a late answer on the old dialog). "
                "Removed it from the waiting-on-you list."
                % (late[0].get("summary", "?"), _waiting_clock(late[0].get("timed_out_at"))))
        return text
    return ""


# The commit check of the end-of-reply dispatcher (event_handover in hook.py), moved out of it verbatim (#359).
def handover_commit_check(payload):
    """(uncommitted files, could-not-tell text or None). The commit check is independent of the evidence
    check: a turn that wrote files and left them uncommitted gets told at the end of that turn, whatever the
    reply says. Its "could not tell" is its own line - it must never be mistaken for the evidence check's."""
    uncommitted = []
    commit_could_not_tell = None
    if _commit_check_enabled():
        transcript_path = _field(_TRANSCRIPT_RE, payload)
        if transcript_path:
            written, detail = _written_since_last_user_message(transcript_path)
            if written:
                try:
                    uncommitted = _uncommitted_among(
                        written, os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
                    )
                except Exception as exc:
                    commit_could_not_tell = "%s: %s" % (type(exc).__name__, exc)
            elif written is None:
                commit_could_not_tell = detail
    return uncommitted, commit_could_not_tell


_HANDOFF_BAD_RE = re.compile(
    r"claude\.ai/(?:code/)?artifact/|claude\.ai/code/session|Co-Authored-By:\s*Claude|Generated with \[?Claude"
    r"|Made with Claude", re.I)
_HANDOFF_SECTIONS = ("what the work is for, where it stands, the next step, what is unverified, "
                     "the issue numbers")


def handoff_enabled():
    return os.environ.get("HOUSE_RULES_HANDOFF", "on").strip().lower() not in ("off", "0", "false", "no")


def handover_handoff_check(written_now, committed_now, cwd):
    """Fix text ("" when saved) for the end-of-reply handoff checkpoint (#530): work pushed, note fresh and
    clean, Today.md touched. Silent when the turn wrote and committed nothing, or HOUSE_RULES_HANDOFF=off.
    Any git error is "could not tell", never a pass."""
    import subprocess
    if not handoff_enabled() or not (written_now or committed_now):
        return ""

    def git(*a):
        r = subprocess.run(["git"] + list(a), cwd=cwd, capture_output=True, text=True, timeout=30)
        return r.returncode, r.stdout.strip(), r.stderr.strip()

    try:
        rc, top, err = git("rev-parse", "--show-toplevel")
        if rc:
            return "could not tell if the work is saved (%s)" % err
        rc, branch, err = git("rev-parse", "--abbrev-ref", "HEAD")
        if rc:
            return "could not tell if the work is saved (%s)" % err
        note = "docs/5-today/handoff-%s.md" % branch.replace("/", "-")
        # Plugin hardening (#674, R4 finding 2): the handoff blocks only where the repo keeps docs/5-today/ and the
        # branch has a remote to push to; anywhere else it is reported to aj and the reply goes through.
        rc_remote, remotes, _e = git("remote")
        if not os.path.isdir(os.path.join(top, "docs", "5-today")) or rc_remote or not remotes:
            trace("handoff: not checked here (%s), so it does not block." % (
                "no docs/5-today/ folder" if not os.path.isdir(os.path.join(top, "docs", "5-today")) else "no git remote"))
            return ""
        fixes = []
        rc, out, _e = git("rev-list", "@{u}..HEAD")
        if rc:
            where = ("you are on %s, so branch off to an AjsAgent/ branch first (git switch -c AjsAgent/<topic>), "
                     "then " % branch if branch in ("main", "master") else "")
            fixes.append("the branch has no upstream, so nothing is pushed: %spush it (git push -u origin HEAD)" % where)
        elif out:
            fixes.append("%d commit(s) are not pushed: git push" % len(out.splitlines()))
        rc, last, err = git("log", "-1", "--format=%H", "--", note)
        if rc:
            return "could not tell if the work is saved (%s)" % err
        if not last:
            fixes.append("the note %s is missing: write and commit it with five sections (%s), no page or session "
                         "links and no Claude credit" % (note, _HANDOFF_SECTIONS))
        else:
            rc, newer, err = git("rev-list", "%s..HEAD" % last)
            if rc:
                return "could not tell if the work is saved (%s)" % err
            if newer:
                fixes.append("the note %s is older than HEAD: update its five sections (%s) and commit it with the "
                             "work" % (note, _HANDOFF_SECTIONS))
            try:
                with open(os.path.join(top, note), encoding="utf-8", errors="replace") as fh:
                    m = _HANDOFF_BAD_RE.search(fh.read())
            except OSError as exc:
                return "could not tell if the work is saved (%s: %s)" % (type(exc).__name__, exc)
            if m:
                fixes.append('%s contains "%s": remove published-page links, session links and Claude credit'
                             % (note, m.group(0)))
        changed = [os.path.relpath(p, top).replace("\\", "/") if os.path.isabs(p) else p for p in written_now]
        if committed_now:
            rc, out, err = git("show", "--name-only", "--format=", "HEAD")
            if rc:
                return "could not tell if the work is saved (%s)" % err
            changed += out.splitlines()
        if (any(not c.startswith("docs/5-today/") for c in changed)
                and "docs/5-today/Today.md" not in changed):
            fixes.append("this turn changed files but not docs/5-today/Today.md: update it with what changed")
        return "handoff not saved: " + "; ".join(fixes) if fixes else ""
    except Exception as exc:
        return "could not tell if the work is saved (%s: %s)" % (type(exc).__name__, exc)


core.register_prompt(_scope_waiting_link)
core.register_post_tool("promptran", _promptran_waiting_link)


# --- #562: a background task started this turn and never checked is listed once, never blocking ---
# "Checked" = a later tool use in the same turn that: runs waitfor.py or stallcheck.py; mentions the task's id or
# output file (Read, tail, TaskOutput...); or is a notification / agent tool (TaskOutput, BashOutput, TaskStop,
# KillShell, SendMessage, TaskList, TaskGet, ListAgents). Said once per task: ids go in a per-session temp file.
_BG_CHECK_TOOLS = {"TaskOutput", "BashOutput", "TaskStop", "KillShell", "SendMessage", "TaskList", "TaskGet", "ListAgents"}
_BG_ID_TOOLS = {"Bash", "PowerShell", "Read", "Grep", "Glob"} | _BG_CHECK_TOOLS - {"SendMessage"}
_BG_CHECK_RE = re.compile(r"waitfor\.py|stallcheck\.py|notification", re.I)
_BG_TOKEN_RE = re.compile(r"(?:ID|agentId|task_id|bash_id)[\"']?\s*[:=]\s*[\"']?([\w-]{4,})|(/[^\s\"']+\.output)")
_BG_REDIR_RE = re.compile(r"\d*>>?\s*(?!&)([^\s;&|<>]+)")  # a launch's own `> file` also counts as its output file


def handover_unchecked_waits(turn_records, session_id):
    """A one-line note naming background tasks this turn started and never checked, not yet reported; else ''."""
    if os.environ.get("HOUSE_RULES_WAITS", "on").strip().lower() in core._TOGGLE_OFF:
        return ""
    uses, results, refused = [], {}, set()
    for rec in turn_records or []:
        content = ((rec or {}).get("message") or {}).get("content") if isinstance(rec, dict) else None
        for b in content if isinstance(content, list) else []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                uses.append(b)
            elif b.get("type") == "tool_result":
                results[b.get("tool_use_id")] = json.dumps(b.get("content"))
                if b.get("is_error") is True or "This background command has" in results[b.get("tool_use_id")]:
                    refused.add(b.get("tool_use_id"))  # the guard refused it: it never started
    owed = []
    for i, u in enumerate(uses):
        ti = u.get("input") or {}
        if u.get("name") not in ("Bash", "PowerShell", "Agent", "Task") or ti.get("run_in_background") is not True:
            continue
        if u.get("id") in refused:
            continue
        tokens = [a or b for a, b in _BG_TOKEN_RE.findall(results.get(u.get("id"), ""))]
        for tgt in _BG_REDIR_RE.findall(str(ti.get("command", ""))) if u.get("name") in ("Bash", "PowerShell") else []:
            tgt = tgt.strip("\"'")
            if tgt and tgt != "/dev/null":
                tokens += [tgt] + ([os.path.basename(tgt)] if len(os.path.basename(tgt)) >= 4 else [])
        for later in uses[i + 1:]:
            blob = json.dumps(later.get("input") or {})
            name = later.get("name")
            ran = name in ("Bash", "PowerShell") and _BG_CHECK_RE.search(str((later.get("input") or {}).get("command", "")))
            looked = name in _BG_ID_TOOLS and any(t in blob for t in tokens)  # never an Agent/Task/SendMessage prompt
            if name in _BG_CHECK_TOOLS or ran or looked:
                break
        else:
            owed.append((u.get("id"), (ti.get("description") or ti.get("command") or "an agent")[:60]))
    if not owed:
        return ""
    path = os.path.join(tempfile.gettempdir(), "house-rules-bgnote-%s.json" % re.sub(r"\W", "_", str(session_id)))
    try:
        with open(path, encoding="utf-8") as fh:
            said = set(json.load(fh))
    except (OSError, ValueError):
        said = set()
    new = [o for o in owed if o[0] not in said]
    if not new:
        return ""
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(sorted(said | {o[0] for o in new}), fh)
    except OSError as exc:
        return "house-rules: the unchecked-wait note could not save what it already said (%s)." % type(exc).__name__
    return ("house-rules: started this turn in the background and never checked: %s. Check with scripts/waitfor.py."
            % "; ".join(d for _i, d in new))
