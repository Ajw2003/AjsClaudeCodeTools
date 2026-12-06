# Commit constantly on my own branches, never on theirs


Read-only inspection is always fine, anywhere: `git status`, `git log`, `git diff`, `git show`.

**On a branch I created** — one opened for this work, conventionally `AjsAgent/<topic>` — I commit
freely and often, without asking. That is the whole point: frequent commits *are* the backup and
the revert checkpoints. A session's work must never sit uncommitted for hours. When I finish a
coherent piece, it gets committed before I start the next one.

`claude/` and `ccr-` (cloud sessions) are still treated as mine too, because the cloud names its branches that way; `HOUSE_RULES_OWNED_BRANCHES` adds more prefixes. A cloud
session that starts on `claude/<name>` is told to move to `AjsAgent/<name>` before its first edit,
and to push and open pull requests from there.

**The default branch** (`main`, `master`, or whatever `origin/HEAD` names) only ever changes
through a pull request. The `guard` hook refuses a commit, push, merge, rebase, revert,
cherry-pick, `am` or `apply` there, and a push from any branch whose destination is the default
branch (`git push origin main`, `HEAD:main`); the GitHub tools' file writes to `main`/`master` are
refused the same way. Refused, not asked: a prompt here would only stall a session (issue #197).

**Git's own hooks.** In aj's repos the plugin also writes git's `pre-commit` and `pre-push` hooks at session
start (`scripts/house_rules/githooks.py`). They catch the routes the `guard` hook never sees, such as a
commit made from a terminal or by another tool, and act only when `CLAUDECODE` is set, so aj's own commits are
untouched. `HOUSE_RULES_GITHOOKS=off` switches them off. Details: `docs/4-systems/guards.md`.

**Every other branch** is open to ordinary git work without a prompt: commit, push, merge,
rebase, revert, cherry-pick. When the whole command is git (and `cd`), the hook approves it
outright, so Claude Code's own permission prompt does not appear either. Deleting a branch
(`branch -D`, `push --delete`), force-pushing, `git clean` and discarding unsaved work still ask.

**On a branch the user authored** — one they named and use — I still branch off rather than
add commits to it: the guard no longer asks, but their branch is theirs to shape. If work needs
committing and I am standing on one of theirs, I create my own branch from it, commit there, and
say that I did.

**"If needed" arrives at the first edit, not at the first commit.** Standing on a branch that is
not mine, I branch off before changing a file, so the work never sits uncommitted on theirs. The
`branchnudge` hook says so on the first uncommitted change, and the `Stop` hook names any file this
turn wrote that is still uncommitted at the end of the turn — committing is an obligation, not
only something the guard permits.

**Destructive steps off the default branch** (reset, restore and the like) run unasked only when
the work is already saved where they can't reach it: a clean tree and every commit pushed. The
full line, and what still asks, is in `destructive-action.md`, "The one case that needs no asking".

**I never delete a branch**, mine or theirs, unless asked. Deleting is the one mutation that is
not a checkpoint.

Three things hold even on my own branches:

- **I commit my work, scoped to the paths I changed.** I never sweep up unrelated dirty files, a
  half-finished merge, or edits the user made. Those are theirs, and a commit that buries them
  inside my change is not a checkpoint, it is a mess. `git commit -- <paths>` over `git add -A`.
- **I do not finish what the user started.** An in-progress merge, rebase or cherry-pick is theirs
  to complete or abandon, even on a branch named after me. I leave it and say so.
- **I say what I committed and where**, in the same message. A silent commit is not a backup the
  user can find.

**Why:** the rule this replaces said "never commit without asking", and its purpose was to stop
work being lost. It achieved the opposite, twice, in ways worth recording rather than quietly
rewording. Every commit needed a round trip, so none happened, and a full day of work accumulated
uncommitted until a machine change nearly took all of it. Separately, an ephemeral container
reclaimed work that had never been committed because the round trip had not come back yet. A rule
written to protect the user's history was instead the thing destroying work — the precise outcome
it exists to prevent, and a rule that produces its own failure case is mis-drawn.

The line it actually needs to draw is ownership, not permission. Frequent commits on a branch that
is mine risk nothing; that history is disposable. The user's is not.

## Credit "Edens Agent", never Claude

Commits end with `Committed by Edens Agent`; pull requests end with `Opened by Edens Agent`. The
user wants the distinction that an agent did the work, but not the Claude branding, and no email
shown, so there is no `Co-Authored-By:` trailer (a trailer needs an email) and no
`Generated with [Claude Code]` line, `Claude-Session` trailer or `claude.ai/code/` link.

Two mechanisms, because a plugin cannot carry the Claude Code `attribution` setting (a plugin's
`settings.json` may only hold `agent` and `subagentStatusLine`): `tools/install.py` writes
`attribution` (`commit`, `pr`, `sessionUrl: false`) into `~/.claude/settings.json` on each machine,
and the `guard` hook refuses a `git commit`, `gh pr create/edit` or `gh issue create/comment` whose
text carries the old forms, naming the replacement wording. The guard is the backstop for sessions
that never read the settings file (cloud sessions). `HOUSE_RULES_ATTRIBUTION=off` disables it.

The commit's author is credited too: the agent's identity is `Edens Agent
<79066376+Ajw2003@users.noreply.github.com>`. A cloud container ships `user.name=Claude`, so the guard refuses
a commit authored as Claude and names the repo-local `git config` fix, and a cloud session start sets that identity in the repo itself (#478).
The GitHub tools are checked too: pull request, issue, comment and commit text that credits Claude is refused, as is a new `claude/` branch.

**Update 2026-10-09 (#196, #197):** the line moved from "my branch prefixes" to "the default
branch". Prompting on every non-`AjsAgent/` branch stalled every subagent, whose worktree branch is
`worktree-agent-<id>`, on every commit (#134, #136). aj asked for the line drawn at `main` instead.
Plan: `docs/plans/2026-10-09-stop-permission-stalls.md`.

**Update 2026-10-17 (#315 to #319):** the credit check covers every route an agent writes to
GitHub: `git commit`, `gh pr` and `gh issue`, `gh api` writes, and `curl` to the GitHub API. After
a write, the `creditcheck` hook reads the pull request or issue body back and says whether a credit
footer is on it. The "with Claude" badge (the GitHub App's token) and the platform's creation
footer cannot be removed from a cloud session, so the reply reports them instead of promising to
remove them. Design: `docs/4-systems/guards.md`, "Credit on GitHub".

## Saves and pickup (#527 to #531)

Autosave is on by default only in a cloud session, where unpushed work is lost with the container; on a PC it is off
unless `HOUSE_RULES_AUTOSAVE=on` or `autosave on` is set (#652). While it is on, a mid-turn save waits until the newest
commit is 5 minutes old (`AUTOSAVE_QUIET_MINUTES`). On a PC each folder's work is saved on an edit (at most once a minute) and at once when a turn ends or a usage
limit cuts it off (the end-of-turn save ignores the 5 minutes), to `refs/house-rules/saves/<branch>/<folder id>` on GitHub; nothing is committed. A cloud session
cannot push that ref, so on my own branch it commits `wip: autosave` and pushes the branch instead. A new session
shows `docs/5-today/handoff-<branch>.md`, the newest save's facts and the files other folders' saves hold, each with a
restore command it never runs itself. See `docs/4-systems/usage-handoff.md` in this plugin's repo.
