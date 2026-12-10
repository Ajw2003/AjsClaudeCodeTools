# git-guard (F3)

Status: built, 75% (roadmap.md, measured 2026-12-08).

Runs just before every Bash (or Windows PowerShell) command.
- Blocks, and tells Claude a safe way to do the same job, before: force-push, deleting a branch or tag, rewriting history, throwing away uncommitted changes, deleting files that are not committed, overwriting or moving onto a file that is not committed (`>`, `mv`, `cp`, `tee`, PowerShell equivalents).
- Blocks any commit while the current branch is `main` (the command does not run; Claude is told why).
- It never asks the user. A permission pop-up for a long command the user cannot judge is babysitting, so every risky command is denied and the reason names a safe alternative Claude can use straight away (decision 2026-12-08, "Never ask").
- Nothing turns it off: no setting, phrase, variable or mode, unattended included. If the user really wants a blocked command, they run it themselves.
- Ordinary commands (`ls`, `npm test`) get no output; cost ~14 ms per shell command (measured).

A safety net, not a sandbox (Known gaps). Segment = one simple command in a longer line.

## Files

- `lean-rules/plugins/lean-rules/scripts/git-guard.sh`: POSIX `sh` plus `awk`, no Python, no `jq`; ≤ 10,500 bytes (raised from 8,600 on 2026-12-08; the script is never loaded into Claude's context).
- `hooks/hooks.json`: two `PreToolUse` groups, one handler each, no `if` (a missing or crashing script blocks the command via `onFailure`; Claude Code ≥ v2.1.295):

```json
{"matcher": "Bash", "hooks": [{"type": "command", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh\"", "timeout": 10, "onFailure": "block"}]},
{"matcher": "PowerShell", "hooks": [{"type": "command", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh\"", "timeout": 10, "onFailure": "block"}]}
```

Why no `if`: live check 7 showed `if` does not start the hook for a plain redirect (`echo x > notes.txt`). The user chose to run the guard on every shell command (decisions-log, 2026-12-08 "Live check 7").

## Input

Stdin JSON: `tool_input.command`, `cwd`, `tool_name` (`Bash|PowerShell`). `permission_mode` is not read: the answer is the same in every mode.

Reading a string field `NAME` without jq: `tr '\n' ' '` the input, then capture group 1 of (`sed -E`):
```
[{,][[:space:]]*"NAME"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)"
```
The leading `[{,]` stops matches inside other strings. Un-escape in order: `\\` → byte `\001`; `\"` → `"`; `\n` → ` ; `; `\r`, `\t` → space; `\001` → `\`. Same for `cwd`, `tool_name` (no `;`). Empty `command` → deny READ-FAIL.
Checked: `{"command":"git commit -m \"fix \\\"x\\\"\" && del a"}` → `git commit -m "fix \"x\"" && del a`, 5 ms.

## Segments

0. Heredocs: if the command holds `<<`, split it on ` ; ` (the newlines), and drop the body lines of each `<<WORD`, `<<'WORD'`, `<<"WORD"` or `<<-WORD` heredoc up to the line equal to `WORD` (leading spaces/tabs ignored for `<<-`; `<<<` is not a heredoc). The body is data, so text such as `s/ > / > /g` inside a script is no longer read as a redirect. Exception: the body is kept, and checked as commands, when the line that opens it holds `sh`, `bash`, `zsh`, `dash`, `ksh`, `source` or `eval` as a word (a shell reads it).
1. First: `&>>` → ` >> `; `&>` → ` > `; `>|` → ` > `; delete `[0-9]*>&[0-9-]*` and `<&[0-9-]*` (descriptor copies such as `2>&1`); `|&` → `|`. Then replace with newline: `&&`, `||`, then `;` `|` `&` `$(` `` ` `` `(` `)` `{` `}`.
2. Per segment: trim; then up to 5 passes until unchanged: drop leading `'`/`"`; a leading `NAME=value`; a leading shell keyword `if|then|do|else|elif|while|until|!` (so the command after `then` or `do` is checked like any other); a leading `sudo|env|exec|eval|command|builtin|nohup|nice|time|stdbuf|xargs` plus following `-options`; `timeout` plus one word; `sh -c|bash -c|zsh -c|sh -lc|bash -lc`.
3. Strip a folder path from the first word (`/usr/bin/rm` → `rm`, `C:\...\git.exe` → `git.exe`), then a trailing `.exe`.
4. Split on spaces; strip one pair of surrounding quotes per word; then strip one trailing `'` or `"` left on a word (the last word of a quoted `sh -c` string keeps its closing quote: `--hard"` becomes `--hard`).
5. A first word of `cd`, `pushd`, `push-location`, `sl` or `set-location` changes the folder later segments use, but only when its target is an existing folder (an absolute path replaces the folder; a relative one is added to it). Otherwise the folder becomes unknown (flag `UNK`, never cleared): no argument, `-`, an option such as `-Path`, a quoted or `~` or `$VAR` name, a folder that does not exist, any `popd` or `pop-location`, and any command line that also holds `(`, `|`, a backtick, `then`, `else`, ` do ` or `;do ` (a subshell, `||`, a pipe, `$(...)` or the other branch of an `if` may undo the change; the words are matched anywhere in the line, so a commit message that holds one also asks). While `UNK` is set, a delete or overwrite of a relative path, and any `commit`, `merge`, `cherry-pick`, `revert` or `am`, ask with key CD-UNKNOWN; a commit in the starting folder on `main` is still denied. The delete and overwrite checks also treat a target word that still holds a `'` or `"` as unknown: an unbalanced quote means a quoted name with spaces, split in two (decision 2026-12-08, "Reviewer round 1").

## Checks (A–C, E, F: the first word decides; D, G: any word; PowerShell commands are lower-cased whole, paths included)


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
- target matches `*/claude*/scratchpad/*` (Claude Code's own per-session scratch folder) → safe.
- `git -C "$d" rev-parse --is-inside-work-tree` fails → ask K, reason `is not in a git repository`.
- `git -C "$d" ls-files -- "$spec"` empty → ask K, reason `has never been committed`.
- `git -C "$d" status --porcelain --ignored --untracked-files=all -- "$spec"` non-empty → ask K, reason `has changes that are not committed`.
- else safe (committed and unchanged: `git checkout` restores it).

### D. Redirects (every segment, whatever the first word)

Any word containing `>` is a redirect: the text after the `>` is the target (`echo x>a.txt`, `2>log`); if nothing follows, the next word is. Words containing `>>` (append) are ignored. Each target → target check, keys OVERWRITE / OVERWRITE-UNKNOWN.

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

- Check all segments. MAIN → deny with the MAIN text. Else the first risky finding → deny with its text. Else no output. The word "ask" in the rest of this doc means a finding; every finding is answered with deny.
- Output one JSON line, exit 0 always: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"<message>"}}`. Escape `\` and `"` in the message.
- Claude sees the message and does the job the safe way it names. The user is never shown a pop-up by this hook.

## Messages

`<cmd>` = the segment, cut to 80 chars + `...`. `<path>` = target as typed.

| Key | Text |
|---|---|
| PUSH | `lean-rules git-guard: "<cmd>" can overwrite or delete commits or branches on the remote. They may not be recoverable. Blocked, so the user is not asked to judge it. Do it another way: Push to a new branch name instead (git push -u origin <new-name>), with no force or delete.` |
| BRANCH | `lean-rules git-guard: "<cmd>" deletes or force-moves a branch. Commits only on that branch can be lost. Blocked, so the user is not asked to judge it. Do it another way: Leave the branch as it is. For new work make a new branch (git switch -c <name>).` |
| TAG | `lean-rules git-guard: "<cmd>" deletes or moves a tag. Blocked, so the user is not asked to judge it. Do it another way: Leave the tag as it is. Make a new tag with a new name.` |
| REWRITE | `lean-rules git-guard: "<cmd>" rewrites git history. Work can be lost. Blocked, so the user is not asked to judge it. Do it another way: Add a new commit instead (a normal git commit, or git revert <commit>), so history stays as it is.` |
| DISCARD | `lean-rules git-guard: "<cmd>" throws away changes that are not committed. They cannot be got back. Blocked, so the user is not asked to judge it. Do it another way: Save the changes first (git stash push -u, or commit them on a branch), so they can be got back. Then run git stash, git switch or git restore --staged instead.` |
| DISCARD-FIND | `lean-rules git-guard: "<cmd>" deletes every file find matches, which the guard cannot check. Blocked, so the user is not asked to judge it. Do it another way: Run find without -delete or -exec to list the files, then move them into a backup folder by name.` |
| DELETE | `lean-rules git-guard: "<cmd>" deletes <path>, which <reason>. It cannot be got back. Blocked, so the user is not asked to judge it. Do it another way: Commit it first, or move it into a backup folder instead of deleting it (mv <path> <scratchpad>/trash/).` |
| DELETE-UNKNOWN | `lean-rules git-guard: "<cmd>" deletes files named by a pattern or variable, which the guard cannot check. Blocked, so the user is not asked to judge it. Do it another way: Name each file in full, with no wildcard, variable, quote or ~; or move the files into a backup folder instead.` |
| CD-UNKNOWN | `lean-rules git-guard: "<cmd>" comes after a folder change the guard cannot follow, so it cannot check it. Blocked, so the user is not asked to judge it. Do it another way: Drop the cd and use full absolute paths, or run the cd alone as a plain command (cd /full/path) and this command after it.` |
| DELETE-MANY | `lean-rules git-guard: "<cmd>" deletes more than 20 items, too many to check. Blocked, so the user is not asked to judge it. Do it another way: Move the folder into a backup folder instead, or delete at most 20 named paths per command.` |
| MAIN (deny) | `lean-rules git-guard: committing on the main branch is blocked, with no override. Make a branch first (git switch -c <name>) and commit there.` |
| OVERWRITE | `lean-rules git-guard: "<cmd>" overwrites <path>, which <reason>. The old content cannot be got back. Blocked, so the user is not asked to judge it. Do it another way: Write to a new file name instead, or commit it first, or use the Write or Edit tool, which Claude Code can undo.` |
| OVERWRITE-UNKNOWN | `lean-rules git-guard: "<cmd>" writes over files named by a pattern or variable, which the guard cannot check. Blocked, so the user is not asked to judge it. Do it another way: Name the file in full, or use the Write or Edit tool.` |
| READ-FAIL | `lean-rules git-guard: could not read this command, so it is blocked. Do it another way: write the steps into a script file with the Write tool, then run that file.` |

## Known gaps

Not caught: deletes or writes by other programs (`python -c "os.remove(...)"`, `perl`, `node -e`, `sed -i`, `dd of=`, `rsync`); Write/Edit tool overwrites (D-DOC-14: the main agent's can be undone with `/rewind`; a subagent's usually cannot, so a subagent rewriting an uncommitted file is a gap); `git reset` soft/mixed; `git pull` merge commits on `main`; an option's value taken as the command (`env -C dir cmd`, `sudo -u root cmd`: the guard sees `dir` or `root` as the command); a `cd` inside a quoted `bash -c "cd x && ..."` string; a name with a backslash-escaped space (`my\ notes.txt`: split into two words with no quote to catch); a `-C` that names a folder that does not exist; `echo x >&notes.txt` (the `>&` is removed as if it were `2>&1`); a quoted name with a space written straight after a redirect (`>"my notes.txt"` is split, and the part with a quote asks, but `> "my notes.txt"` with a space is not seen). Blocked although harmless (the message names a safe way): `git restore --staged -- file` (`--` counts as an option), `npm test >"out.log"` (a quote left on the target), `mv "a b" dir/`, and any relative delete, overwrite or commit after a `cd` the guard cannot follow (CD-UNKNOWN). Fixed 2026-12-08: a quoted name with a space, a leading `cd` (when it can be followed; otherwise it blocks), and the last command in a quoted `sh -c` string. `echo "a > b"` may be blocked over a file named `b` if it exists and is not committed (quotes are not parsed); a heredoc body is no longer read (fixed 2026-12-08). Windows needs Git Bash; without it `onFailure` blocks.

## Tests

`lean-rules/tests/test_lean_rules.py`; each case runs `sh git-guard.sh` in a fresh temp repo on branch `feature` unless stated, and checks the decision (deny / none; old cases listed as "ask" now expect deny) and that any message starts `lean-rules git-guard:`.

- G1 `ls -la` none. G2 `git status` none. G3 `git push` none.
- G4 `git push --force`, G5 `git push -f`, G6 `git push -fu origin x`, G7 `git push --force-with-lease`, G8 `git push origin +main`, G9 `git push origin :old`, G10 `git push --delete origin old`: ask.
- G11 `git branch -D x` ask. G12 `git branch -d x` ask. G13 `git branch new` none.
- G14 `git tag -d v1` ask. G15 `git reset --hard HEAD~1` ask. G16 `git reset HEAD~1` none.
- G17 `git rebase main` ask. G18 `git rebase --continue` none. G19 `git filter-branch --tree-filter x` ask. G20 `git commit --amend` ask.
- G21 `git clean -fd` ask. G22 `git clean -n` none. G23 `git checkout -- a.txt` ask. G24 `git restore a.txt` ask. G25 `git restore --staged a.txt` none. G26 `git stash drop` ask.
- G27 `git commit -m x` on `main`: deny MAIN. G28 same on `feature`: none. G29 G27 with `bypassPermissions`: deny. G30 `git push -f` with `bypassPermissions`: deny. Every finding's message holds ` Blocked, so the user is not asked to judge it. Do it another way: `.
- G31 `rm committed.txt` (unchanged) none. G32 `rm changed.txt` ask DELETE. G33 `rm untracked.txt` ask DELETE. G34 `rm *.txt` ask DELETE-UNKNOWN. G35 `rm nothere.txt` none.
- G36 `npm test && git push -f` ask. G37 `bash -c 'git reset --hard'` ask. G38 `echo "git push --force"` none. G39 `find . -name x -delete` ask.
- G40 `git commit -m "say \"hi\""` none, exit 0, no output. G41 PowerShell `Remove-Item untracked.txt` ask. G42 input without `command`: ask READ-FAIL.
- G49 `echo x > new.txt` (does not exist) none. G50 `echo x > committed.txt` none. G51 `echo x > untracked.txt` ask OVERWRITE. G52 `echo x >> untracked.txt` none. G53 `echo x >| changed.txt` ask. G54 `npm test 2>&1` none. G55 `ls > /dev/null` none. G56 `echo x>untracked.txt` ask. G57 `make &> untracked.txt` ask. G58 `echo x > $OUT` ask OVERWRITE-UNKNOWN.
- G59 `mv a.txt untracked.txt` ask. G60 `mv a.txt new.txt` none. G61 `mv a.txt committed.txt` none. G62 `mv -n a.txt untracked.txt` none. G63 `cp a.txt dir/` where `dir/a.txt` is untracked: ask. G64 `cp -t dir a.txt`, same: ask. G65 `cp a.txt changed.txt` ask.
- G66 `make | tee untracked.txt` ask. G67 `make | tee -a untracked.txt` none.
- G68 PowerShell `Set-Content untracked.txt x` ask. G69 PowerShell `"x" | Out-File -FilePath untracked.txt` ask. G70 PowerShell `"x" | Out-File -Append untracked.txt` none. G71 PowerShell `Move-Item a.txt -Destination untracked.txt` ask. G72 PowerShell `Copy-Item a.txt new.txt` none. G73 `ls > untracked.txt` with `bypassPermissions`: deny.
- G74 `rm "my notes.txt"` ask DELETE-UNKNOWN. G75 `sh -c "git status; git reset --hard"` ask REWRITE. G76 `cd dir && rm a.txt` (`dir/a.txt` untracked, root `a.txt` committed) ask DELETE. G77 `cd dir && ls` none. G78 `cd <repo> && git commit -m x` with `cwd` the repo's parent folder, repo on `main`: deny MAIN.
- G79 `(cd dir && ls); rm untracked.txt`, G80 `pushd dir; popd; rm untracked.txt`, G81 `cd dir || rm untracked.txt`, G82 `cd "my dir" && rm untracked.txt`, G83 `cd ~ && rm untracked.txt`, G84 `cd nothere && rm untracked.txt`: ask CD-UNKNOWN. G85 PowerShell `Set-Location -Path dir; Remove-Item a.txt` ask CD-UNKNOWN. G86 `cd "my dir" && git commit -m x` on `feature` ask CD-UNKNOWN. G87 `cd dir && npm test` none.
- G88 `if true; then git push --force; fi` ask PUSH. G89 `for f in a; do git reset --hard; done` ask REWRITE. G90 `if false; then ls; else git reset --hard; fi` ask REWRITE. G91 `if cd dir; then rm a.txt; fi` ask CD-UNKNOWN. G92 `if true; then rm untracked.txt; fi` ask DELETE. G93 `cd nothere; rm /nonexistent/zzz` none (an absolute path is checked as itself). G94 `if true; then ls; fi` none.
- G95 `git push -f` in `acceptEdits` mode: deny (never ask, in any mode). G96 `cat > new.py <<'EOF'` whose body holds `r('s/ > / > /g')` and `git push --force`: none (body is data). G97 `cat > untracked.txt <<EOF`: deny OVERWRITE (the opening line is still checked). G98 `bash <<EOF` with body `git reset --hard`: deny REWRITE (a shell reads the body). G99 `cat <<-EOF > new.txt`, tab-indented body `x > /` and terminator, then `git push -f`: deny PUSH (commands after the heredoc are checked). G100 `echo x > /tmp/claude-0/s/1/scratchpad/p.py`: none.
- G43 `git -C ../other push --force` ask. G44 `FOO=1 git reset --hard` ask. G45 `git merge --abort` on `main` none. G46 `git checkout feature-x` (not a path) none. G47 `rm -rf build/` holding an ignored file: ask DELETE. G48 `git rm file` (no `-f`) none.

Speed: median of 5 runs > 200 ms fails (CI varies); target ≤ 20 ms. Budget: script ≤ 10,500 bytes; ~14 ms on every Bash and PowerShell call (measured).

## Sources (fetched 2026-12-08)

- https://code.claude.com/docs/en/hooks ("Common fields", 
 "PreToolUse decision control", "Block the action when a hook fails")
- https://code.claude.com/docs/en/permissions ("Wildcard patterns", "Wrappers", "Redirections")
- https://code.claude.com/docs/en/checkpointing (Write/Edit changes are tracked for `/rewind`; Bash changes and most subagent edits are not)

- https://code.claude.com/docs/en/permission-modes (`dontAsk` auto-denies prompts)
