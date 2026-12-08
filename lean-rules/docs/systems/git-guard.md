# git-guard (F3)

Status: specified, 0%.

## Plain summary

A check that runs just before Claude runs a risky-looking shell command (Bash tool, or PowerShell tool on Windows).
- **Asks the user first** before: force-push, deleting a branch or tag, rewriting git history, throwing away uncommitted changes, deleting files that are not committed.
- **Blocks** any commit while the current branch is `main`.
- Nothing turns it off: no setting, phrase, environment variable or mode, unattended mode included.
- Ordinary commands (`ls`, `npm test`) never start it: 0 ms.

"Ask" = Claude Code's permission pop-up with a reason line; the user clicks yes or no. "Block" = the command does not run and Claude is told why. It is a safety net, not a sandbox (see Known gaps).

Terms: **committed and unchanged** = the file is in git's last commit and identical on disk, so `git checkout` can restore it. **Segment** = one simple command in a longer line (`npm test && git push -f` has two).

## Files

- `lean-rules/plugins/lean-rules/scripts/git-guard.sh` — POSIX `sh`, no Python, no `jq`. ≤ 5,500 bytes.
- `hooks/hooks.json` — entries below.

## hooks.json

Two groups under `PreToolUse`. Every handler: same command `sh "${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh"`, `"timeout": 10`, `"onFailure": "block"` (a missing or crashing script blocks the command; Claude Code ≥ v2.1.295). One handler per line, e.g.:

```json
{"type": "command", "if": "Bash(git *)", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh\"", "timeout": 10, "onFailure": "block"}
```

Group `"matcher": "Bash"`, `if` values in order:
`Bash(git *)` `Bash(*/git *)` `Bash(rm *)` `Bash(*/rm *)` `Bash(unlink *)` `Bash(shred *)` `Bash(find *-delete*)` `Bash(find *-exec*)` `Bash(sudo *)` `Bash(env *)` `Bash(exec *)` `Bash(eval *)` `Bash(xargs *)` `Bash(sh *)` `Bash(bash *)` `Bash(zsh *)`

Group `"matcher": "PowerShell"`:
`PowerShell(git *)` `PowerShell(*git.exe *)` `PowerShell(Remove-Item *)` `PowerShell(remove-item *)` `PowerShell(rm *)` `PowerShell(del *)` `PowerShell(erase *)` `PowerShell(ri *)` `PowerShell(rd *)` `PowerShell(rmdir *)`

Why many handlers: `if` holds exactly one rule, no "or". Why wrappers: rule matching does not look inside `bash -c '...'`, behind `sudo`, or at `/bin/rm`; starting the guard for them lets the script look. Two matching handlers run the script twice with the same answer; harmless.

## Input

Stdin JSON. Fields: `tool_input.command`, `cwd`, `permission_mode` (`default|plan|acceptEdits|auto|dontAsk|bypassPermissions`), `tool_name` (`Bash|PowerShell`).

## Reading JSON without jq

String field `NAME` = capture group 1 of (`sed -E`):
```
[{,][[:space:]]*"NAME"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)"
```
1. Read stdin; `tr '\n' ' '`.
2. Capture `command`. The leading `[{,]` prevents matching inside another string (inner quotes are `\"`).
3. Un-escape in this order: `\\` → byte `\001` (`printf '\001'`); `\"` → `"`; `\n` → ` ; `; `\r`, `\t` → space; `\001` → `\`.
4. Same for `cwd`, `permission_mode`, `tool_name` (no `;`).
5. `command` empty → answer ask READ-FAIL.

Checked in a scratch run: `{"command":"git commit -m \"fix \\\"x\\\"\" && del a"}` → `git commit -m "fix \"x\"" && del a`, 5 ms.

## Segments

1. Replace with a newline: `&&`, `||` (first), then `;` `|` `&` `$(` `` ` `` `(` `)` `{` `}`.
2. Per segment: trim; then up to 5 passes until unchanged: drop leading `'`/`"`; drop a leading `NAME=value`; drop a leading `sudo|env|exec|eval|command|builtin|nohup|nice|time|stdbuf|xargs` plus any following `-options`; drop `timeout` plus one word; drop `sh -c|bash -c|zsh -c|sh -lc|bash -lc`.
3. Strip a folder path from the first word (`/usr/bin/rm` → `rm`, `C:\...\git.exe` → `git.exe`), then a trailing `.exe`.
4. Split on spaces; strip one pair of surrounding quotes per word.

## Checks (first word decides; lower-case it for PowerShell words)

**Cluster** = one `-` then 2+ letters (`-fu`).

### A. `git`

Skip global options: `-C <dir>` (remember dir; relative to `cwd` unless it starts `/` or a drive letter), `-c|--git-dir|--work-tree|--namespace <x>` (skip 2 words), any other `-word` (skip 1). Next word = subcommand.

| Subcommand | Ask when arguments contain | Key |
|---|---|---|
| push | `-f` `--force` `--force-with-lease*` `--force-if-includes` `--mirror` `--delete` `-d` `--prune`, cluster with `f`/`d`, word starting `+` or `:` | PUSH |
| branch | `-d` `-D` `--delete` `-f` `--force` `-M`, cluster with `d`/`D`/`f`/`M` | BRANCH |
| tag | `-d` `--delete` `-f` `--force`, cluster with `d`/`f` | TAG |
| reset | `--hard` | REWRITE |
| rebase | anything unless `--abort` `--quit` `--continue` `--skip` `--edit-todo` `--show-current-patch` | REWRITE |
| filter-branch, filter-repo, replace, prune | always | REWRITE |
| commit | `--amend` | REWRITE |
| reflog | `expire` or `delete` | REWRITE |
| gc | word starting `--prune` | REWRITE |
| update-ref | `-d` or `--stdin` | REWRITE |
| clean | anything unless `-n` `--dry-run` or cluster with `n` | DISCARD |
| checkout | `-f` `--force` `--` `.`, or a non-option word naming an existing file/folder (relative to `-C` dir or `cwd`) | DISCARD |
| restore | anything unless the only options are `--staged`/`-S` (no `--worktree`/`-W`) | DISCARD |
| switch | `-f` `--force` `--discard-changes` `-C` `--force-create` | DISCARD |
| stash | `drop` or `clear` | DISCARD |
| worktree | `remove` with `-f`/`--force` | DISCARD |
| rm | `-f` `--force` or cluster with `f` → run check C on its non-option words | (C) |

**Main block:** subcommand `commit|merge|cherry-pick|revert|am`, without `--abort`/`--quit`: run `git -C "<dir>" symbolic-ref --short -q HEAD` (dir = `-C` dir, else `cwd`). Output exactly `main` → **deny** MAIN. Git fails or other output → nothing.

### B. `find`

Ask DISCARD-FIND if a word is `-delete`, or `-exec|-execdir|-ok|-okdir` is followed by `rm|unlink|shred`.

### C. File deletes

First word `rm|unlink|shred`; or, when `tool_name` is PowerShell, `remove-item|ri|del|erase|rd|rmdir|rm`. (Bash `rmdir` removes only empty folders: not covered.)
1. Targets = later words not starting `-`; after `--`, all words. More than 20 → ask DELETE-MANY.
2. Per target, in order:
   - contains `* ? [ ] $ { } ~ %` or backtick → ask DELETE-UNKNOWN.
   - full path = as typed if it starts `/` or a drive letter, else `cwd/` + target (`git rm`: the `-C` dir).
   - `[ ! -e p ] && [ ! -L p ]` → skip (nothing to lose).
   - folder: `d`=path, `spec`=`.`; else `d`=its folder, `spec`=file name.
   - `git -C "$d" rev-parse --is-inside-work-tree` fails → ask DELETE, reason `is not in a git repository`.
   - `git -C "$d" ls-files -- "$spec"` empty → ask DELETE, reason `has never been committed`.
   - `git -C "$d" status --porcelain --ignored --untracked-files=all -- "$spec"` non-empty → ask DELETE, reason `has changes that are not committed` (also catches new or ignored files inside a folder).
   - else safe.

## Answer

- Check all segments. Any deny → deny. Else first ask → ask. Else no output.
- `permission_mode` `bypassPermissions` or `dontAsk`: ask becomes deny, message + BYPASS. (`dontAsk` auto-denies prompts; whether a hook ask still prompts under bypass is undocumented, so it is not relied on.)
- Output one JSON line, exit 0 always:
  `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"<message>"}}` (or `"deny"`). Escape `\` and `"` in the message.
- Ask: the user sees the message in the pop-up, labelled `[plugin:lean-rules]`. Deny: Claude sees it. In `claude -p` runs an ask is denied and Claude reads it.

## Messages

`<cmd>` = the segment, cut to 80 chars + `...`. `<path>` = target as typed.

| Key | Text |
|---|---|
| PUSH | `lean-rules git-guard: "<cmd>" can overwrite or delete commits or branches on the remote. They may not be recoverable. Allow only if you asked for exactly this.` |
| BRANCH | `lean-rules git-guard: "<cmd>" deletes or force-moves a branch. Commits only on that branch can be lost. Allow only if you asked for exactly this.` |
| TAG | `lean-rules git-guard: "<cmd>" deletes or moves a tag. Allow only if you asked for exactly this.` |
| REWRITE | `lean-rules git-guard: "<cmd>" rewrites git history. Work can be lost. Allow only if you asked for exactly this.` |
| DISCARD | `lean-rules git-guard: "<cmd>" throws away changes that are not committed. They cannot be got back. Allow only if you asked for exactly this.` |
| DISCARD-FIND | `lean-rules git-guard: "<cmd>" deletes every file find matches, which the guard cannot check. Allow only if you asked for exactly this.` |
| DELETE | `lean-rules git-guard: "<cmd>" deletes <path>, which <reason>. It cannot be got back. Allow only if you asked for exactly this.` |
| DELETE-UNKNOWN | `lean-rules git-guard: "<cmd>" deletes files named by a pattern or variable, which the guard cannot check. Allow only if you asked for exactly this.` |
| DELETE-MANY | `lean-rules git-guard: "<cmd>" deletes more than 20 items, too many to check. Allow only if you asked for exactly this.` |
| MAIN (deny) | `lean-rules git-guard: committing on the main branch is blocked, with no override. Make a branch first (git switch -c <name>) and commit there.` |
| READ-FAIL | `lean-rules git-guard: could not read this command, so it asks to be safe.` |
| BYPASS (appended) | ` This permission mode cannot show a confirmation, so the command is blocked. Ask the user in chat. If they agree, they run it themselves or switch to a mode that asks.` |

## Known gaps

Not caught: deletes by other programs (`python -c "os.remove(...)"`, `perl`, `node -e`); overwrites (`> file`, `mv`/`cp` onto a file, the Write tool on an uncommitted file); `git reset` soft/mixed (commits stay in the reflog, files untouched); `git pull` merge commits on `main`. Commands Claude Code cannot split still start the hook. The hooks docs call `if` "best-effort" and recommend permission rules for hard limits. Windows needs Git Bash (`sh`); without it the hook fails and `onFailure` blocks the command.

## Tests

`lean-rules/tests/test_lean_rules.py`; each case runs `sh git-guard.sh` in a fresh temp repo on branch `feature` unless stated, and checks decision (ask / deny / none) and, if any, that the message starts `lean-rules git-guard:`.

| ID | Command | Expect |
|---|---|---|
| G1 | `ls -la` | none |
| G2 | `git status` | none |
| G3 | `git push` | none |
| G4 | `git push --force` | ask |
| G5 | `git push -f` | ask |
| G6 | `git push -fu origin x` | ask |
| G7 | `git push --force-with-lease` | ask |
| G8 | `git push origin +main` | ask |
| G9 | `git push origin :old` | ask |
| G10 | `git push --delete origin old` | ask |
| G11 | `git branch -D x` | ask |
| G12 | `git branch -d x` | ask |
| G13 | `git branch new` | none |
| G14 | `git tag -d v1` | ask |
| G15 | `git reset --hard HEAD~1` | ask |
| G16 | `git reset HEAD~1` | none |
| G17 | `git rebase main` | ask |
| G18 | `git rebase --continue` | none |
| G19 | `git filter-branch --tree-filter x` | ask |
| G20 | `git commit --amend` | ask |
| G21 | `git clean -fd` | ask |
| G22 | `git clean -n` | none |
| G23 | `git checkout -- a.txt` | ask |
| G24 | `git restore a.txt` | ask |
| G25 | `git restore --staged a.txt` | none |
| G26 | `git stash drop` | ask |
| G27 | `git commit -m x` on `main` | deny MAIN |
| G28 | `git commit -m x` on `feature` | none |
| G29 | G27 with `bypassPermissions` | deny |
| G30 | `git push -f` with `bypassPermissions` | deny, ends with BYPASS |
| G31 | `rm committed.txt` (unchanged) | none |
| G32 | `rm changed.txt` | ask DELETE |
| G33 | `rm untracked.txt` | ask DELETE |
| G34 | `rm *.txt` | ask DELETE-UNKNOWN |
| G35 | `rm nothere.txt` | none |
| G36 | `npm test && git push -f` | ask |
| G37 | `bash -c 'git reset --hard'` | ask |
| G38 | `echo "git push --force"` | none |
| G39 | `find . -name x -delete` | ask |
| G40 | `git commit -m "say \"hi\""` | none, exit 0, no output |
| G41 | PowerShell `Remove-Item untracked.txt` | ask |
| G42 | input without `command` | ask READ-FAIL |
| G43 | `git -C ../other push --force` | ask |
| G44 | `FOO=1 git reset --hard` | ask |
| G45 | `git merge --abort` on `main` | none |
| G46 | `git checkout feature-x` (not a path) | none |
| G47 | `rm -rf build/` holding an ignored file | ask DELETE |
| G48 | `git rm file` (no `-f`) | none |

Speed: median of 5 runs ≤ 200 ms fails the test (CI varies); target ≤ 20 ms.

## Budget

Script ≤ 5,500 bytes. 0 ms for non-matching commands; ~5–20 ms for matched ones.

## Sources (fetched 2026-12-08)

- https://code.claude.com/docs/en/hooks — "Common fields" (`if` = one permission rule; evaluated only on PreToolUse and other tool events), "How `if` patterns match Bash commands" (subcommands, `$()`, best-effort, runs when unsplittable), "PreToolUse decision control" (allow/deny/ask/defer; who sees the reason; `[plugin:<name>]` label; deny > defer > ask > allow), "Block the action when a hook fails" (`onFailure`, v2.1.295), plugin hooks run inside subagents.
- https://code.claude.com/docs/en/permissions — "Wildcard patterns", "Wrappers", what a Bash rule does not match (`/bin/rm`, `bash -c`).
- https://code.claude.com/docs/en/permission-modes — `dontAsk` auto-denies prompts; hook asks still prompt in auto mode.
