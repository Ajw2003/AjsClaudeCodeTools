# System: git-guard

Status: specified, not built (0%). Roadmap row: F3.

## In plain words

git-guard is a small safety check. It runs just before Claude runs a shell command that looks risky
for git or for files. A "shell command" is a line Claude types into the Bash tool (or the PowerShell
tool on Windows).

- It **asks the user first** before: force-pushing, deleting a branch or tag, rewriting git history,
  throwing away changes that are not committed, or deleting files that are not committed.
- It **blocks** making a commit while the current branch is `main`. Claude must make a new branch
  first.
- Nothing turns it off. There is no setting, no word, no environment variable and no mode that
  switches it off. Unattended mode does not switch it off either.
- For ordinary commands (for example `ls`, `npm test`, `cat file`) it does not even start, so it
  costs no time.

"Ask" means Claude Code shows the user its normal permission pop-up, with a line saying why. The user
clicks yes or no. "Block" means the command does not run, and Claude is told why.

What it is not: it is not a sandbox. A command written in an unusual way (for example a Python
one-liner that deletes a file) can get past it. Section "Known gaps" lists these honestly.

## Terms used here

- **Hook**: a command Claude Code runs by itself at a fixed moment. This one runs at `PreToolUse`,
  the moment before a tool call runs.
- **`if` field**: a filter on one hook entry. Claude Code checks it before starting any process. If
  the command does not match, the hook never starts (verified, see "Sources").
- **Committed and unchanged**: git has the file in its last commit, and the file on disk is the same
  as that commit. Such a file can always be got back with `git checkout`.
- **Segment**: one simple command inside a longer line. `npm test && git push -f` has two segments.

## Files

| File | Purpose | Size budget |
|---|---|---|
| `lean-rules/plugins/lean-rules/scripts/git-guard.sh` | The check. POSIX `sh`, no Python, no `jq` | ≤ 5,500 bytes |
| `lean-rules/plugins/lean-rules/hooks/hooks.json` | The `PreToolUse` entries below | shared file |

## hooks.json entries (exact)

Two groups under `"PreToolUse"`. Every handler runs the same command. Every handler has
`"timeout": 10` and `"onFailure": "block"` (so a crashing or missing script blocks the command
instead of letting it through; needs Claude Code v2.1.295 or later, per the hooks docs).

Write each handler on one line to keep the file small. The command string is always:

```
sh "${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh"
```

Group 1: `"matcher": "Bash"`, one handler per `if` value, in this order:

```
Bash(git *)
Bash(*/git *)
Bash(rm *)
Bash(*/rm *)
Bash(unlink *)
Bash(shred *)
Bash(find *-delete*)
Bash(find *-exec*)
Bash(sudo *)
Bash(env *)
Bash(exec *)
Bash(eval *)
Bash(xargs *)
Bash(sh *)
Bash(bash *)
Bash(zsh *)
```

Group 2: `"matcher": "PowerShell"`, one handler per `if` value:

```
PowerShell(git *)
PowerShell(*git.exe *)
PowerShell(Remove-Item *)
PowerShell(remove-item *)
PowerShell(rm *)
PowerShell(del *)
PowerShell(erase *)
PowerShell(ri *)
PowerShell(rd *)
PowerShell(rmdir *)
```

Example of one handler line:

```json
{"type": "command", "if": "Bash(git *)", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh\"", "timeout": 10, "onFailure": "block"}
```

Why so many lines: the `if` field holds exactly one rule, with no "or" (hooks docs, "Common
fields"). Why the wrappers (`sudo`, `sh`, `bash`, `xargs`...): Claude Code's rule matching does not
look inside `bash -c '...'` or behind `sudo`, `/bin/rm` (permissions docs, "What a Bash rule doesn't
match"). Starting the guard for those lets the script look inside. If two handlers match one command
(for example `sudo git push -f`), the script runs twice and gives the same answer twice. That is
harmless.

## Input

Claude Code sends one JSON object on standard input. The script uses three fields:

- `tool_input.command`: the command text (same field name for Bash and PowerShell).
- `cwd`: the folder the command runs in.
- `permission_mode`: one of `default`, `plan`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions`.
- `tool_name`: `Bash` or `PowerShell` (used only for the PowerShell delete words).

## Reading the JSON without jq

`jq` is not on every machine (it is missing from stock Git Bash on Windows). The script reads a field
with `sed -E`. The pattern for a string field `NAME` is:

```
[{,][[:space:]]*"NAME"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)"
```

Steps, in order:

1. Read all of standard input into a variable. Replace real newlines with spaces (`tr '\n' ' '`).
2. Take capture group 1 of the pattern for `command`. The leading `[{,]` stops a match inside another
   string value, because a quote inside a JSON string is always written `\"`.
3. Un-escape: replace `\\` with the byte `\001` (made with `printf '\001'`), then `\"` with `"`,
   then `\n`, `\r` and `\t` with ` ; `, ` `, ` `, then `\001` back to `\`.
4. Do the same for `cwd`, `permission_mode` and `tool_name` (no `;` replacement needed).

A scratch prototype of steps 1 to 3 was run in this session on `{"command":"git commit -m \"fix
\\\"x\\\"\" && del a"}` and printed `git commit -m "fix \"x\"" && del a`, in 5 ms per run (3 runs).

If `command` cannot be read (empty after step 2), output the "Could not read" ask message below.

## Splitting into segments

1. In the command text, replace each of these with a newline: `&&`, `||`, `;`, `|`, `&`, `$(`,
   `` ` ``, `(`, `)`, `{`, `}`. (Replace `&&` and `||` before `&` and `|`.)
2. For each segment, trim spaces. Then repeat up to 5 times, stopping when nothing changes:
   - remove leading `'` and `"` characters;
   - remove a leading word of the form `NAME=value` (letters, digits, `_` then `=`);
   - remove a leading `sudo`, `env`, `exec`, `eval`, `command`, `builtin`, `nohup`, `nice`, `time`,
     `stdbuf`, `xargs` together with any options right after it (words starting `-`);
   - remove a leading `timeout` and the one word after it;
   - remove a leading `sh -c`, `bash -c`, `zsh -c`, `sh -lc`, `bash -lc`.
3. Remove any folder path in front of the first word (`/usr/bin/rm` becomes `rm`,
   `C:\Program Files\Git\cmd\git.exe` becomes `git.exe`), then a trailing `.exe`.
4. Split the segment into words on spaces. Remove one pair of surrounding `'` or `"` from each word.

## What each segment is checked for

The first word decides which check runs. Lower-case it first for the PowerShell words.

### A. git commands (first word `git`)

Skip git's own options before the subcommand:

- `-C <dir>`: remember `<dir>` (relative to `cwd` unless it starts with `/` or a drive letter); skip both words.
- `-c <x>`, `--git-dir <x>`, `--work-tree <x>`, `--namespace <x>`: skip both words.
- Any other word starting with `-`: skip it.

The next word is the subcommand. The words after it are its arguments. "Cluster" below means a word
like `-fu`: a single `-` then two or more letters.

| Subcommand | Asks when the arguments contain | Message key |
|---|---|---|
| `push` | `-f`, `--force`, a word starting `--force-with-lease`, `--force-if-includes`, `--mirror`, `--delete`, `-d`, `--prune`, a cluster containing `f` or `d`, a word starting `+`, a word starting `:` | PUSH |
| `branch` | `-d`, `-D`, `--delete`, `-f`, `--force`, `-M`, a cluster containing `d`, `D`, `f` or `M` | BRANCH |
| `tag` | `-d`, `--delete`, `-f`, `--force`, a cluster containing `d` or `f` | TAG |
| `reset` | `--hard` | REWRITE |
| `rebase` | anything, unless one of `--abort`, `--quit`, `--continue`, `--skip`, `--edit-todo`, `--show-current-patch` is present | REWRITE |
| `filter-branch`, `filter-repo`, `replace`, `prune` | always | REWRITE |
| `commit` | `--amend` | REWRITE |
| `reflog` | `expire` or `delete` | REWRITE |
| `gc` | a word starting `--prune` | REWRITE |
| `update-ref` | `-d` or `--stdin` | REWRITE |
| `clean` | anything, unless `-n`, `--dry-run` or a cluster containing `n` is present | DISCARD |
| `checkout` | `-f`, `--force`, `--`, `.`, or any non-option word that is the name of an existing file or folder (checked relative to the `-C` folder or `cwd`) | DISCARD |
| `restore` | anything, unless the only options are `--staged` or `-S` (and neither `--worktree` nor `-W` is present) | DISCARD |
| `switch` | `-f`, `--force`, `--discard-changes`, `-C`, `--force-create` | DISCARD |
| `stash` | `drop` or `clear` | DISCARD |
| `worktree` | `remove` together with `-f` or `--force` | DISCARD |
| `rm` | `-f`, `--force`, a cluster containing `f` | then run check C on its non-option words; asks only if check C asks |

**Commit on main (blocks):** if the subcommand is `commit`, `merge`, `cherry-pick`, `revert` or `am`,
and none of `--abort`, `--quit` is present, find the current branch with
`git -C "<dir>" symbolic-ref --short -q HEAD` (`<dir>` is the `-C` folder, else `cwd`). If it prints
exactly `main`, the decision is **deny** with message key MAIN. If git fails or prints anything else,
this check does nothing.

### B. find (first word `find`)

Asks (message key DISCARD-FIND) when any word is `-delete`, or a word `-exec`, `-execdir`, `-ok` or
`-okdir` is followed by `rm`, `unlink` or `shred`. The guard cannot know which files `find` will
match, so it always asks.

### C. File deletes

Runs when the first word is `rm`, `unlink` or `shred`; or, when `tool_name` is `PowerShell`, one of
`remove-item`, `ri`, `del`, `erase`, `rd`, `rmdir`, `rm`. (Bash `rmdir` is not covered: it only
removes empty folders, so nothing is lost.)

1. Targets are the words after the first word that do not start with `-`. After a word `--`, every
   word is a target. Check at most 20 targets; if there are more, ask (message key DELETE-MANY).
2. For each target, in order:
   - If it contains any of `* ? [ ] $ { } ~ %` or a backtick, ask (message key DELETE-UNKNOWN).
   - Make it a full path: keep it if it starts with `/` or a drive letter (`C:\`, `C:/`), else put
     `cwd/` in front (for `git rm`, the `-C` folder or `cwd`).
   - If nothing exists at that path (`[ ! -e p ] && [ ! -L p ]`), skip it: nothing can be lost.
   - If it is a folder: `d` = the path, `spec` = `.`. Otherwise: `d` = its folder, `spec` = its file name.
   - If `git -C "$d" rev-parse --is-inside-work-tree` fails: ask (message key DELETE, reason "is not
     in a git repository").
   - If `git -C "$d" ls-files -- "$spec"` prints nothing: ask (DELETE, reason "has never been committed").
   - If `git -C "$d" status --porcelain --ignored --untracked-files=all -- "$spec"` prints anything:
     ask (DELETE, reason "has changes that are not committed" — this also catches new or ignored
     files inside a folder).
   - Otherwise the target is committed and unchanged: it is safe.
3. If every target is safe or skipped, this check does nothing.

## Deciding and answering

- Check every segment. If any check says deny, the answer is deny. Else if any says ask, the answer
  is ask, using the first ask found. Else say nothing.
- **Permission modes that cannot show a pop-up**: if `permission_mode` is `bypassPermissions` or
  `dontAsk`, turn an ask into a deny, and add the BYPASS sentence to the message. Reason: in
  `bypassPermissions` mode Claude Code skips prompts; whether a hook's "ask" still shows a pop-up there
  is not stated in the docs (unverified), so the guard does not rely on it. In `dontAsk` mode any
  prompt is auto-denied (permission-modes docs).
- Output is one line of JSON on standard output, then exit code 0. Every exit is 0, including "say
  nothing" (no output). Ask:

```json
{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"<message>"}}
```

  Deny is the same with `"deny"`. In the message, escape `\` as `\\` and `"` as `\"`.
- Who sees what (hooks docs, "PreToolUse decision control"): for ask, the user sees the message in
  the permission pop-up, labelled `[plugin:lean-rules]`. For deny, Claude sees the message and must
  tell the user. In a `claude -p` run with no one to answer, an ask is denied and Claude reads the
  message.

## Messages (exact text)

`<cmd>` is the segment, cut to 80 characters with `...` added if longer. `<path>` is the target as typed.

| Key | Message |
|---|---|
| PUSH | `lean-rules git-guard: "<cmd>" can overwrite or delete commits or branches on the remote. They may not be recoverable. Allow only if you asked for exactly this.` |
| BRANCH | `lean-rules git-guard: "<cmd>" deletes or force-moves a branch. Commits that are only on that branch can be lost. Allow only if you asked for exactly this.` |
| TAG | `lean-rules git-guard: "<cmd>" deletes or moves a tag. Allow only if you asked for exactly this.` |
| REWRITE | `lean-rules git-guard: "<cmd>" rewrites git history. Work can be lost. Allow only if you asked for exactly this.` |
| DISCARD | `lean-rules git-guard: "<cmd>" throws away changes that are not committed. They cannot be got back. Allow only if you asked for exactly this.` |
| DISCARD-FIND | `lean-rules git-guard: "<cmd>" deletes every file find matches. The guard cannot check which files those are. Allow only if you asked for exactly this.` |
| DELETE | `lean-rules git-guard: "<cmd>" deletes <path>, which <reason>. It cannot be got back. Allow only if you asked for exactly this.` |
| DELETE-UNKNOWN | `lean-rules git-guard: "<cmd>" deletes files named by a pattern or variable, so the guard cannot check whether they are committed. Allow only if you asked for exactly this.` |
| DELETE-MANY | `lean-rules git-guard: "<cmd>" deletes more than 20 items, too many to check. Allow only if you asked for exactly this.` |
| MAIN (deny) | `lean-rules git-guard: committing on the main branch is blocked, with no override. Make a branch first (git switch -c <name>) and commit there.` |
| READ-FAIL | `lean-rules git-guard: could not read this command, so it asks to be safe.` |
| BYPASS (added to an ask turned deny) | ` This permission mode cannot show a confirmation, so the command is blocked. Ask the user in chat. If they agree, they run it themselves or switch to a mode that asks.` |

## Edge cases

| Case | Result |
|---|---|
| `git push` (no force) | nothing |
| `git push -fu origin x`, `git push origin +x`, `git push origin :x` | ask (PUSH) |
| `git -C ../other push --force` | ask (PUSH) |
| `FOO=1 git reset --hard` | ask (REWRITE) |
| `bash -c 'git reset --hard'` | ask (REWRITE): the wrapper is removed in step 2 |
| `echo "git push --force"` | nothing: first word is `echo` |
| `git commit -m "x"` on branch `main` | deny (MAIN), in every mode |
| `git commit` on a branch called `main-fix` | nothing |
| `git commit` with a detached HEAD | nothing (`symbolic-ref` fails) |
| `git merge --abort` on `main` | nothing |
| `rm notes.txt`, file committed and unchanged | nothing |
| `rm notes.txt`, file edited since commit | ask (DELETE, "has changes that are not committed") |
| `rm new.txt`, never committed | ask (DELETE, "has never been committed") |
| `rm -rf build/`, folder holds ignored build output | ask (DELETE): ignored files are not committed |
| `rm missing.txt` (does not exist) | nothing |
| `rm *.log` | ask (DELETE-UNKNOWN) |
| `rm /tmp/x` outside any repo | ask (DELETE, "is not in a git repository") |
| `git rm file` (no `-f`) | nothing: git itself refuses to remove a changed file without `-f` |
| `git checkout feature-branch` (not a file name) | nothing |
| `git checkout src/app.js` | ask (DISCARD) |
| Unattended mode, any case above | the same result: the guard does not read the mode |
| `permission_mode` is `bypassPermissions`, an ask case | deny with the BYPASS sentence |
| Script missing or crashes | the command is blocked (`onFailure: "block"`) |
| Windows without Git Bash | `sh` is missing, the hook fails, `onFailure` blocks the command. The landing doc says Git for Windows is required |

## Known gaps (not covered; say so, do not pretend)

- Deletes by other programs: `python -c "import os; os.remove(...)"`, `perl -e unlink`, `node -e`.
- Overwriting a file: `> file`, `mv a b` onto an existing `b`, `cp` onto an existing file, and the
  Write tool overwriting a file that is not committed.
- `git reset` without `--hard` (soft or mixed): it moves the branch, but commits stay in git's reflog
  and files on disk are untouched, so nothing is lost for good.
- `git pull` on `main` that creates a merge commit.
- Commands Claude Code cannot split into subcommands: per the hooks docs it then runs the hook anyway,
  so the script still checks them.
- The hooks docs say the `if` filter is "best-effort" and point to permission rules for a hard
  allow or deny. git-guard is a safety net, not a security boundary.

## How it is tested

In `lean-rules/tests/test_lean_rules.py` (see [tests-and-ci.md](tests-and-ci.md)). Each case builds
the JSON input, runs `sh git-guard.sh` inside a fresh temporary git repo, and checks the decision
(`ask`, `deny` or nothing) and, for ask/deny, that the message starts with `lean-rules git-guard:`.

Required cases (G1 to G40), each one row of the edge-case table above plus these:

- G1 `ls -la` → nothing. G2 `git status` → nothing. G3 `git push` → nothing.
- G4 `git push --force` → ask. G5 `git push -f` → ask. G6 `git push -fu origin x` → ask.
- G7 `git push --force-with-lease` → ask. G8 `git push origin +main` → ask. G9 `git push origin :old` → ask.
- G10 `git push --delete origin old` → ask. G11 `git branch -D x` → ask. G12 `git branch -d x` → ask.
- G13 `git branch new` → nothing. G14 `git tag -d v1` → ask. G15 `git reset --hard HEAD~1` → ask.
- G16 `git reset HEAD~1` → nothing. G17 `git rebase main` → ask. G18 `git rebase --continue` → nothing.
- G19 `git filter-branch --tree-filter x` → ask. G20 `git commit --amend` → ask (on a non-main branch).
- G21 `git clean -fd` → ask. G22 `git clean -n` → nothing. G23 `git checkout -- a.txt` → ask.
- G24 `git restore a.txt` → ask. G25 `git restore --staged a.txt` → nothing. G26 `git stash drop` → ask.
- G27 `git commit -m x` on `main` → deny. G28 same on branch `feature` → nothing.
- G29 same on `main` with `"permission_mode":"bypassPermissions"` → deny.
- G30 `git push -f` with `"permission_mode":"bypassPermissions"` → deny, message ends with the BYPASS sentence.
- G31 `rm committed.txt` (committed, unchanged) → nothing. G32 `rm changed.txt` → ask.
- G33 `rm untracked.txt` → ask. G34 `rm *.txt` → ask. G35 `rm nothere.txt` → nothing.
- G36 `npm test && git push -f` → ask. G37 `bash -c 'git reset --hard'` → ask.
- G38 `echo "git push --force"` → nothing. G39 `find . -name x -delete` → ask.
- G40 a command containing escaped quotes, `git commit -m "say \"hi\""` on `feature` → nothing, and
  the script exits 0 with no output (proves the JSON reader copes with `\"`).
- G41 PowerShell: `tool_name` `PowerShell`, `Remove-Item untracked.txt` → ask.
- G42 the input has no `command` field → ask (READ-FAIL).

## Size and speed budget

- Script ≤ 5,500 bytes.
- A non-risky command (no `if` match) starts no process: 0 ms (hooks docs, "How a hook resolves").
- A matched command: target ≤ 20 ms on Linux, measured as the median of 5 runs by the test script.
  The test fails only above 200 ms, because CI machines vary. The research prototype measured 18 to
  21 ms for a Python version and 3 to 4 ms for `sh` scripts (research log, section D).

## Sources

- Hooks reference, https://code.claude.com/docs/en/hooks — "Common fields" (`if` holds one permission
  rule; only evaluated on PreToolUse and some other tool events), "How `if` patterns match Bash
  commands" (subcommands, `$()`, best-effort), "PreToolUse decision control" (allow/deny/ask/defer,
  who sees the reason, `[plugin:<name>]` label, deny > defer > ask > allow), "Block the action when a
  hook fails" (`onFailure`, v2.1.295+). Fetched 2026-12-08.
- Permissions, https://code.claude.com/docs/en/permissions — "Wildcard patterns", "Wrappers", "What a
  Bash rule doesn't match" (`/bin/rm`, `bash -c` not matched). Fetched 2026-12-08.
- Permission modes, https://code.claude.com/docs/en/permission-modes — `dontAsk` auto-denies prompts;
  hook asks still prompt in auto mode. Fetched 2026-12-08.
