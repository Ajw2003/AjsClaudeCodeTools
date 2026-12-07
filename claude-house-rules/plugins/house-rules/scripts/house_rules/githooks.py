"""house_rules.githooks - git's own pre-commit and pre-push hooks, written at session start (plugin hardening, #674).

The guard in safe_git.py reads a command's text, so every new spelling (a git alias, a Python subprocess, a GUI) was a
new way round it. git runs its own hooks whatever started the commit or the push, so these two refuse what the
house rules forbid on every route that runs them:

  pre-commit  a commit on the default branch (main, master, or what origin/HEAD names).
  pre-push    a push to the default branch, a force push (the remote's commit is not an ancestor of the new one),
              and a branch delete. Autosave's own refs under refs/house-rules/saves/ are let through, force included.

Both act only when CLAUDECODE is set, which Claude Code sets for every command it runs, so aj's own commits and
pushes from a terminal or a GUI are never touched. HOUSE_RULES_GITHOOKS=off switches both off, in the session's
environment or for one command. Routes that skip git's hooks (commit-tree, update-ref, --no-verify, core.hooksPath)
are refused by the guard instead.

Written only in a repo whose GitHub owner is aj's (HOUSE_RULES_GITHUB_OWNER names another account), never over a
hook the plugin did not write, and never where core.hooksPath points somewhere else (a hook manager owns it).
Part of the safe git part: it imports safe_git for the owner check, and nothing imports it but hook.py.
"""

import os
import stat

from house_rules import core
from house_rules.core import _ag, _payload_cwd, emit, read_payload, trace
from house_rules.safe_git import is_aj_owner, repo_owner

MARKER = "# house-rules githooks v1"

_PREAMBLE = """#!/bin/sh
%s - written by the house-rules plugin at session start; it rewrites this file when it changes.
# Delete this file to remove it; set HOUSE_RULES_GITHOOKS=off to switch it off. Acts only for Claude Code (CLAUDECODE set).
[ -n "$CLAUDECODE" ] || exit 0
case "$HOUSE_RULES_GITHOOKS" in off|OFF|Off|0|false|no) exit 0 ;; esac
default=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null)
default=${default#origin/}
is_default() { [ "$1" = main ] || [ "$1" = master ] || { [ -n "$default" ] && [ "$1" = "$default" ]; }; }
""" % MARKER

PRE_COMMIT = _PREAMBLE + """branch=$(git symbolic-ref --quiet --short HEAD 2>/dev/null) || exit 0
if is_default "$branch"; then
  echo "House rules (git pre-commit hook): \\`$branch\\` is the default branch, and it only changes through a pull request. Make a branch first: git switch -c AjsAgent/<topic>" >&2
  exit 1
fi
exit 0
"""

PRE_PUSH = _PREAMBLE + """while read -r lref lsha rref rsha; do
  case "$rref" in refs/house-rules/saves/*) continue ;; esac
  name=${rref#refs/heads/}
  if is_default "$name"; then
    echo "House rules (git pre-push hook): a push to \\`$name\\`, the default branch, is refused. Push a branch and open a pull request." >&2
    exit 1
  fi
  case "$lsha" in *[!0]*) ;; *)
    echo "House rules (git pre-push hook): deleting \\`$name\\` on the remote is refused. Leave the branch for aj to delete." >&2
    exit 1 ;;
  esac
  case "$rsha" in *[!0]*)
    if ! git merge-base --is-ancestor "$rsha" "$lsha" 2>/dev/null; then
      echo "House rules (git pre-push hook): this push to \\`$name\\` rewrites history the remote already has (a force push). Push a new branch instead: git push -u origin AjsAgent/<topic>" >&2
      exit 1
    fi ;;
  esac
done
exit 0
"""

HOOKS = {"pre-commit": PRE_COMMIT, "pre-push": PRE_PUSH}


def _enabled():
    return os.environ.get("HOUSE_RULES_GITHOOKS", "on").strip().lower() not in core._TOGGLE_OFF


def install(start):
    """Write the hooks into the repo at `start`. Returns one plain sentence saying what happened."""
    rc, top, err = _ag(start, ["rev-parse", "--show-toplevel"], check=False)
    if rc != 0:
        return "not a git repository here, so git's hooks were not written."
    top = top.strip()
    owner = repo_owner(top)
    if not owner or not is_aj_owner(owner):
        return "this repo's GitHub owner is %s, not aj's, so git's hooks were not written." % (owner or "unknown (no remote)")
    rc, custom, _e = _ag(top, ["config", "--get", "core.hooksPath"], check=False)
    if rc == 0 and custom.strip():
        return ("core.hooksPath is set (%s), so a hook manager owns git's hooks here and none were written; the guard "
                "still checks commands." % custom.strip())
    rc, hooks_dir, err = _ag(top, ["rev-parse", "--git-path", "hooks"], check=False)
    if rc != 0:
        return "git could not name its hooks folder (%s), so no hooks were written." % err
    hooks_dir = hooks_dir.strip()
    hooks_dir = hooks_dir if os.path.isabs(hooks_dir) else os.path.join(top, hooks_dir)
    os.makedirs(hooks_dir, exist_ok=True)
    written, kept = [], []
    for name, body in HOOKS.items():
        path = os.path.join(hooks_dir, name)
        current = None
        if os.path.exists(path):
            with open(path, encoding="utf-8", errors="replace") as fh:
                current = fh.read()
            if MARKER.split(" v")[0] not in current:
                kept.append(name)  # aj's own hook, or another tool's: never overwritten
                continue
        if current != body:
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(body)
            written.append(name)
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    parts = []
    if written:
        parts.append("wrote git's %s hook%s" % (" and ".join(written), "s" if len(written) > 1 else ""))
    if kept:
        parts.append("left the existing %s hook alone (not the plugin's)" % " and ".join(kept))
    return ("; ".join(parts) + ".") if parts else "git's hooks were already in place."


def event_githooks():
    """SessionStart: write git's own hooks into the project repo. Never blocks; says what it did in the hook log."""
    try:
        if not _enabled():
            trace("githooks: HOUSE_RULES_GITHOOKS=off - no hooks were written.")
            return 0
        raw = read_payload() or ""
        start = os.environ.get("CLAUDE_PROJECT_DIR") or _payload_cwd(raw) or os.getcwd()
        trace("githooks: %s" % install(start))
    except Exception as exc:
        emit({"systemMessage": "house-rules githooks: could not write git's hooks (%s: %s); the guard still checks "
                               "commands, but routes it cannot read (an alias, a script) are not stopped."
                               % (type(exc).__name__, exc)})
    return 0
