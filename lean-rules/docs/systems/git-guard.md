# git-guard (F3)

Status: specified, 0%.

Runs just before a Bash (or Windows PowerShell) command that looks risky.
- Asks the user first (permission pop-up with a reason) before: force-push, deleting a branch or tag, rewriting history, throwing away uncommitted changes, deleting files that are not committed, overwriting or moving onto a file that is not committed (`>`, `mv`, `cp`, `tee`, PowerShell equivalents).
- Blocks any commit while the current branch is `main` (the command does not run; Claude is told why).
- Nothing turns it off: no setting, phrase, variable or mode, unattended included.
- Ordinary commands (`ls`, `npm test`) never start it: 0 ms.

A safety net, not a sandbox (Known gaps). Segment = one simple command in a longer line.

## Files

- `lean-rules/plugins/lean-rules/scripts/git-guard.sh`: POSIX `sh`, no Python, no `jq`; ≤ 8,000 bytes.
- `hooks/hooks.json`: two `PreToolUse` groups. Every handler runs `sh "${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh"` with `"timeout": 10`, `"onFailure": "block"` (a missing or crashing script blocks the command; Claude Code ≥ v2.1.295):

```json
{"type": "command", "if": "Bash(git *)", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh\"", "timeout": 10, "onFailure": "block"}
```

Group `"matcher": "Bash"`, `if` values in order:
`Bash(git *)` `Bash(*/git *)` `Bash(rm *)` `Bash(*/rm *)` `Bash(unlink *)` `Bash(shred *)` `Bash(find *-delete*)` `Bash(find *-exec*)` `Bash(sudo *)` `Bash(env *)` `Bash(exec *)` `Bash(eval *)` `Bash(xargs *)` `Bash(sh *)` `Bash(bash *)` `Bash(zsh *)` `Bash(*>*)` `Bash(mv *)` `Bash(*/mv *)` `Bash(cp *)` `Bash(*/cp *)` `Bash(tee *)`

Group `"matcher": "PowerShell"`:
`PowerShell(git *)` `PowerShell(*git.exe *)` `PowerShell(Remove-Item *)` `PowerShell(remove-item *)` `PowerShell(rm *)` `PowerShell(del *)` `PowerShell(erase *)` `PowerShell(ri *)` `PowerShell(rd *)` `PowerShell(rmdir *)` `PowerShell(*>*)` `PowerShell(*Set-Content *)` `PowerShell(*set-content *)` `PowerShell(sc *)` `PowerShell(*Out-File *)` `PowerShell(*out-file *)` `PowerShell(Move-Item *)` `PowerShell(move-item *)` `PowerShell(mi *)` `PowerShell(move *)` `PowerShell(mv *)` `PowerShell(Copy-Item *)` `PowerShell(copy-item *)` `PowerShell(cpi *)` `PowerShell(copy *)` `PowerShell(cp *)`

`if` takes one rule, hence many handlers; wrapper handlers let the script look inside `bash -c`, `sudo`, `/bin/rm`. Two matches run it twice, same answer. `*>*` also starts the guard for harmless redirects (`2>&1`, `> /dev/null`): ~5 ms, then no output.
Unverified: that `if` sees a redirect as part of the subcommand text (the permissions docs say Bash rules "match the whole command text"). Live check 7 tests it. Fallback if it does not fire: add `Bash(echo *)` `Bash(printf *)` `Bash(cat *)` (they then start the guard every time).

## Input

Stdin JSON: `tool_input.command`, `cwd`, `permission_mode` (`default|plan|acceptEdits|auto|dontAsk|bypassPermissions`), `tool_name` (`Bash|PowerShell`).

Reading a string field `NAME` without jq: `tr '\n' ' '` the input, then capture group 1 of (`sed -E`):
```
[{,][[:space:]]*"NAME"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)"
```
The leading `[{,]` stops matches inside other strings. Un-escape in order: `\\` → byte `\001`; `\"` → `"`; `\n` → ` ; `; `\r`, `\t` → space; `\001` → `\`. Same for `cwd`, `permission_mode`, `tool_name` (no `;`). Empty `command` → ask READ-FAIL.
Checked: `{"command":"git commit -m \"fix \\\"x\\\"\" && del a"}` → `git commit -m "fix \"x\"" && del a`, 5 ms.

## Segments

1. First: `&>>` → ` >> `; `&>` → ` > `; `>|` → ` > `; delete `[0-9]*>&[0-9-]*` and `<&[0-9-]*` (descriptor copies such as `2>&1`); `|&` → `|`. Then replace with newline: `&&`, `||`, then `;` `|` `&` `$(` `` ` `` `(` `)` `{` `}`.
2. Per segment: trim; then up to 5 passes until unchanged: drop leading `'`/`"`; a leading `NAME=value`; a leading `sudo|env|exec|eval|command|builtin|nohup|nice|time|stdbuf|xargs` plus following `-options`; `timeout` plus one word; `sh -c|bash -c|zsh -c|sh -lc|bash -lc`.
3. Strip a folder path from the first word (`/usr/bin/rm` → `rm`, `C:\...\git.exe` → `git.exe`), then a trailing `.exe`.
4. Split on spaces; strip one pair of surrounding quotes per word.

## Checks (A–C, E, F: the first word decides; D, G: any word; lower-case PowerShell words)


Cluster = one `-` then 2+ letters (`-fu`).

### A. git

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
| rm | `-f` `--force` or cluster with `f`: run check C on its non-option words | (C) |

Main block: subcommand `commit|merge|cherry-pick|revert|am`, without `--abort`/`--quit`: run `git -C "<dir>" symbolic-ref --short -q HEAD` (dir = `-C` dir, else `cwd`). Output exactly `main` → deny MAIN. Git fails or other output → nothing.

### B. find

Ask DISCARD-FIND if a word is `-delete`, or `-exec|-execdir|-ok|-okdir` is followed by `rm|unlink|shred`.

### C. File deletes

First word `rm|unlink|shred`; or, for PowerShell, `remove-item|ri|del|erase|rd|rmdir|rm`. (Bash `rmdir` removes only empty folders: not covered.)
Targets = later words not starting `-`; after `--`, all words. More than 20 → ask DELETE-MANY. Each target → target check, keys DELETE / DELETE-UNKNOWN.

### Target check (used by C to G)

For one target, with message key K, in order:
- `/dev/null`, `/dev/stdout`, `/dev/stderr`, `/dev/tty`, `nul`, `$null` → safe.
- contains `* ? [ ] $ { } ~ %` or backtick → ask K-UNKNOWN.
- full path = as typed if it starts `/` or a drive letter, else `cwd/` + target (`git rm`: the `-C` dir).
- `[ ! -e p ] && [ ! -L p ]` → safe (nothing to lose; a new file).
- folder: `d`=path, `spec`=`.`; else `d`=its folder, `spec`=file name.
- `git -C "$d" rev-parse --is-inside-work-tree` fails → ask K, reason `is not in a git repository`.
- `git -C "$d" ls-files -- "$spec"` empty → ask K, reason `has never been committed`.
- `git -C "$d" status --porcelain --ignored --untracked-files=all -- "$spec"` non-empty → ask K, reason `has changes that are not committed`.
- else safe (committed and unchanged: `git checkout` restores it).

### D. Redirects (every segment, whatever the first word)

A word `>` or `N>` (N = digits) → target = next word. A word `>X` or `N>X` → target = `X`. Words starting `>>` or `N>>` (append) are ignored. Each target → target check, keys OVERWRITE / OVERWRITE-UNKNOWN.

### E. Moves and copies

First word `mv`, `cp`; for PowerShell also `move-item`, `mi`, `move`, `copy-item`, `cpi`, `copy`.
- Skip if `-n`, `--no-clobber`, `--update=none` or a cluster with `n` is present.
- Destination: Bash: the value of `-t` / `--target-directory[=]`, else the last non-option word. PowerShell: the word after `-Destination`, else the second non-option word.
- Sources = the other non-option words. Destination is an existing folder → targets = `destination/<source file name>` per source; else target = destination.
- Each target → target check, OVERWRITE keys.

### F. tee

First word `tee`. Skip if `-a`, `--append` or a cluster with `a`. Targets = non-option words → target check, OVERWRITE keys.

### G. PowerShell writers

`tool_name` PowerShell and any word is `set-content`, `sc` or `out-file`. Skip if `-Append` or `-NoClobber` is present. Target = word after `-Path`, `-FilePath` or `-LiteralPath`, else the first non-option word after the cmdlet → target check, OVERWRITE keys.

## Answer

- Check all segments. Any deny → deny. Else first ask → ask. Else no output.
- `permission_mode` `bypassPermissions` or `dontAsk`: ask becomes deny, message + BYPASS (whether a hook ask prompts under bypass is undocumented, so not relied on).
- Output one JSON line, exit 0 always: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"<message>"}}` (or `"deny"`). Escape `\` and `"` in the message.
- Ask: the user sees the message, labelled `[plugin:lean-rules]`. Deny: Claude sees it. In `claude -p` an ask is denied.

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
| OVERWRITE | `lean-rules git-guard: "<cmd>" overwrites <path>, which <reason>. The old content cannot be got back. Allow only if you asked for exactly this.` |
| OVERWRITE-UNKNOWN | `lean-rules git-guard: "<cmd>" writes over files named by a pattern or variable, which the guard cannot check. Allow only if you asked for exactly this.` |
| READ-FAIL | `lean-rules git-guard: could not read this command, so it asks to be safe.` |
| BYPASS (appended) | ` This permission mode cannot show a confirmation, so the command is blocked. Ask the user in chat. If they agree, they run it themselves or switch to a mode that asks.` |

## Known gaps

Not caught: deletes or writes by other programs (`python -c "os.remove(...)"`, `perl`, `node -e`, `sed -i`, `dd of=`, `rsync`); Write/Edit tool overwrites (D-DOC-14: the main agent's can be undone with `/rewind`; a subagent's usually cannot, so a subagent rewriting an uncommitted file is a gap); `git reset` soft/mixed; `git pull` merge commits on `main`. `echo "a > b"` may ask about a file named `b` (quotes are not parsed); it asks, never blocks. Windows needs Git Bash; without it `onFailure` blocks.

## Tests

`lean-rules/tests/test_lean_rules.py`; each case runs `sh git-guard.sh` in a fresh temp repo on branch `feature` unless stated, and checks the decision (ask / deny / none) and that any message starts `lean-rules git-guard:`.

- G1 `ls -la` none. G2 `git status` none. G3 `git push` none.
- G4 `git push --force`, G5 `git push -f`, G6 `git push -fu origin x`, G7 `git push --force-with-lease`, G8 `git push origin +main`, G9 `git push origin :old`, G10 `git push --delete origin old`: ask.
- G11 `git branch -D x` ask. G12 `git branch -d x` ask. G13 `git branch new` none.
- G14 `git tag -d v1` ask. G15 `git reset --hard HEAD~1` ask. G16 `git reset HEAD~1` none.
- G17 `git rebase main` ask. G18 `git rebase --continue` none. G19 `git filter-branch --tree-filter x` ask. G20 `git commit --amend` ask.
- G21 `git clean -fd` ask. G22 `git clean -n` none. G23 `git checkout -- a.txt` ask. G24 `git restore a.txt` ask. G25 `git restore --staged a.txt` none. G26 `git stash drop` ask.
- G27 `git commit -m x` on `main`: deny MAIN. G28 same on `feature`: none. G29 G27 with `bypassPermissions`: deny. G30 `git push -f` with `bypassPermissions`: deny, ends with BYPASS.
- G31 `rm committed.txt` (unchanged) none. G32 `rm changed.txt` ask DELETE. G33 `rm untracked.txt` ask DELETE. G34 `rm *.txt` ask DELETE-UNKNOWN. G35 `rm nothere.txt` none.
- G36 `npm test && git push -f` ask. G37 `bash -c 'git reset --hard'` ask. G38 `echo "git push --force"` none. G39 `find . -name x -delete` ask.
- G40 `git commit -m "say \"hi\""` none, exit 0, no output. G41 PowerShell `Remove-Item untracked.txt` ask. G42 input without `command`: ask READ-FAIL.
- G49 `echo x > new.txt` (does not exist) none. G50 `echo x > committed.txt` none. G51 `echo x > untracked.txt` ask OVERWRITE. G52 `echo x >> untracked.txt` none. G53 `echo x >| changed.txt` ask. G54 `npm test 2>&1` none. G55 `ls > /dev/null` none. G56 `echo x>untracked.txt` ask. G57 `make &> untracked.txt` ask. G58 `echo x > $OUT` ask OVERWRITE-UNKNOWN.
- G59 `mv a.txt untracked.txt` ask. G60 `mv a.txt new.txt` none. G61 `mv a.txt committed.txt` none. G62 `mv -n a.txt untracked.txt` none. G63 `cp a.txt dir/` where `dir/a.txt` is untracked: ask. G64 `cp -t dir a.txt`, same: ask. G65 `cp a.txt changed.txt` ask.
- G66 `make | tee untracked.txt` ask. G67 `make | tee -a untracked.txt` none.
- G68 PowerShell `Set-Content untracked.txt x` ask. G69 PowerShell `"x" | Out-File -FilePath untracked.txt` ask. G70 PowerShell `"x" | Out-File -Append untracked.txt` none. G71 PowerShell `Move-Item a.txt -Destination untracked.txt` ask. G72 PowerShell `Copy-Item a.txt new.txt` none. G73 `ls > out.txt` with `bypassPermissions`, `out.txt` untracked: deny + BYPASS.
- G43 `git -C ../other push --force` ask. G44 `FOO=1 git reset --hard` ask. G45 `git merge --abort` on `main` none. G46 `git checkout feature-x` (not a path) none. G47 `rm -rf build/` holding an ignored file: ask DELETE. G48 `git rm file` (no `-f`) none.

Speed: median of 5 runs > 200 ms fails (CI varies); target ≤ 20 ms. Budget: script ≤ 8,000 bytes; 0 ms for non-matching commands, ~5-20 ms for matched.

## Sources (fetched 2026-12-08)

- https://code.claude.com/docs/en/hooks ("Common fields", "How `if` patterns match Bash commands", "PreToolUse decision control", "Block the action when a hook fails")
- https://code.claude.com/docs/en/permissions ("Wildcard patterns", "Wrappers", "Redirections")
- https://code.claude.com/docs/en/checkpointing (Write/Edit changes are tracked for `/rewind`; Bash changes and most subagent edits are not)

- https://code.claude.com/docs/en/permission-modes (`dontAsk` auto-denies prompts)
