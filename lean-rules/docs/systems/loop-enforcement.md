# loop-enforcement (F11)

Status: built, steps 1-2 (#691, #692), 40% (roadmap.md, 2026-12-08). Done: criteria 1, 3 and 4 (the gate follows the changed step 5; E55 and E138-E141 pass; the 7 other failures R1, U11, GS, GS2, H11, A8, C4 are outside the loop gate). Criterion 7: live checks LC8-LC14 run 2026-12-08, results in tests-and-ci.md and the Unverified table (LC11 found `/clear` gives a new session id). Not done: 9 (Reviewer). Round-1 HIGH fixes built 2026-12-08 (Step 0, Path normalisation steps 4 and 6; E142-E177 pass here on Windows; the suite shows the 7 known failures plus a borderline E133 speed that passes on most runs). Built sizes: `loop-gate.sh` 9,372 bytes, `hooks.json` 1,149, `rules.md` 3,168; plugin 15 files, 40,425 bytes (S5).

Reviewer round 1 (2026-12-08, `loop-enforcement-review.md`) gave FINAL: FAIL. The user chose to fix its three HIGH findings (2026-12-08): (1) the state-file check is beaten by wildcard, quote and variable spellings; (2) Git Bash paths `/c/...` pass; (3) PowerShell and lower-case absolute paths pass. This spec now holds the fix (Step 0, Path normalisation, Tests groups N and O, E142-E177); the gate now matches (built, see Status). The user approved D-LOOP-11 option A (2026-12-08): the script limit is 9,400 bytes. The user then asked to limit the false positives of Step 0's shell rule, so conditions (b) and (c) are narrower than first written (E167-E177). The MEDIUM and LOW findings, the 7 suite failures and `/clear` (LC11) are not part of this fix.

Reviewer round 2 (2026-12-08) found one new LOW gap, brace expansion (finding A). The user decided on 2026-12-10: fix the brace gap and accept everything else open (LC11, live checks not run, the 7 older suite failures, round-1 MEDIUM/LOW findings as documented gaps, round-2 findings C and D); see decisions-log.md 2026-12-10. The first fix (`{` added to Step 0 (c)) was wrong: the gate cuts commands into segments at `{` and `}` (`loop-gate.sh` line 116), so (c) never sees a brace. The user then chose option B (2026-12-10): a whole-command check (Step 0 (d)) before the split, and the script limit raised to 9,500 bytes (D-LOOP-12). Tests are E178-E184, so the suite is E1-E184. The gate script and tests are not changed yet: the Implementation agent adds step 0 (d), removes `{` from (c), sets E134 to 9,500 and adds E178-E184, then the Reviewer runs round 3.

## In plain words

Today the Iteration Loop (Research, Documentation, Implementation, Review, the user approving between) is written advice. The Manager (the main Claude) can ignore it and read code itself. This feature makes hooks enforce it:

- The Manager may not read or edit project source itself. It must spawn the lean-rules agent for the current stage. Docs and `.md` files stay open.
- The Manager may spawn only lean-rules agents, only in loop order. A later stage starts only after the user approves the earlier one.
- The user approves with the number `1` or the single word `approved`. Nothing else counts.
- The user can type `lean-rules: bypass this turn` to let one blocked turn through.
- Agents (subagents) pass freely. Unattended mode skips the approvals, never the agents.

Terms. Manager: the main Claude; its hook payloads have no `agent_id` (T:100). Subagent: an agent the Manager started; its payloads have `agent_id` (T:101). Stage: where the loop is: `research`, `documentation`, `implementation` or `review`. Stage agent: the agent of a stage: `research`, `documentation`, `implementation`, `reviewer`. Gate: the script `scripts/loop-gate.sh`. State file: one small file per session holding the stage. Source: any project file the gate does not call open. Fail open: when the gate itself breaks, the action goes ahead and the break is logged.

## Sources

Cited as `R:n`, `V:n`, `T:n` (line n). Nothing about Claude Code behaviour is stated without one; anything else is under "Unverified".
- R = `docs/research/lean-rules-loop-enforcement-2026-12-08.md`
- V = `docs/research/lean-rules-loop-enforcement-2026-12-08-review.md`
- T = `docs/research/lean-rules-agent-id-live-test-2026-12-08.md` (one run, CLI 2.1.339)
- Other lean-rules docs, cited `G:n`, `UM:n` (line n): `systems/git-guard.md` (G), `systems/unattended-mode.md` (UM); also `systems/agents.md`, `systems/tests-and-ci.md`, `decisions-log.md`.

## Files

Shipped, under `lean-rules/plugins/lean-rules/`:
- NEW `scripts/loop-gate.sh`: POSIX `sh`, no Python, no `jq`; one script, first argument is the mode `pre`, `prompt` or `stop`; ≤ 9,500 bytes (D-LOOP-12; was 9,400 in D-LOOP-11). One file keeps the plugin at 15 files (test S5 cap).
- CHANGED `hooks/hooks.json` (below); ≤ 1,800 bytes.
- CHANGED `rules/rules.md`: one sentence added (section "Rules text change"); ≤ 3,200 bytes.
- CHANGED `.claude-plugin/plugin.json`: `version` 0.1.0 → 0.2.0 (landing.md "Maintenance").
- Not changed: `unattended.sh` (the gate reads the unattended phrase itself), `git-guard.sh`, `handoff-reminder.sh`, agents, skills.

Written at run time, never shipped, never in git: the state directory `$HOME/.claude/lean-rules-state/` (section State).

## hooks.json (exact; one line in the file, wrapped here)

```json
{"hooks":{
"SessionStart":[ unchanged ],
"UserPromptSubmit":[{"hooks":[
  {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/unattended.sh\"","timeout":5},
  {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh\" prompt","timeout":5}]}],
"PreToolUse":[
  {"matcher":"Bash", ... unchanged git-guard group ...},
  {"matcher":"PowerShell", ... unchanged git-guard group ...},
  {"matcher":"Read|Grep|Glob|Edit|Write|NotebookEdit|Bash|PowerShell|Agent","hooks":[
    {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh\" pre","timeout":10}]}],
"SubagentStop":[{"matcher":"*","hooks":[
  {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh\" stop","timeout":5}]}],
"Stop":[ unchanged ]}}
```

- No `onFailure` on any loop-gate handler: a crash or timeout lets the action go ahead (R:120, "Without it, most hook failures let the action go ahead"). This is the fail-open choice (hole d).
- Bash and PowerShell get two PreToolUse hooks (git-guard and the gate). Both run; `deny` beats `ask` (R:115).
- `SubagentStop` with matcher `*` is the shape the live test used (T:18). SubagentStart and Stop are not used.
- Matcher `Read|...|Agent` uses `|` between tool names. Unverified for PreToolUse (U5); live check LC8.

## Payload fields used

| Field | Event | Meaning | Source |
|---|---|---|---|
| `agent_id` | PreToolUse, SubagentStop | present only for a subagent; absent (key not in the JSON) on the Manager | T:63, T:100-101 |
| `agent_type` | SubagentStop | the subagent's agent name; `general-purpose` seen | T:58, T:101 |
| `session_id` | all | same for the Manager and its subagents, so it cannot tell them apart | T:102 |
| `cwd` | PreToolUse | folder of the call | T:68 |
| `tool_name` | PreToolUse | `Read`, `Agent`, `Bash` seen | T:54-59 |
| `tool_input.file_path` | PreToolUse Read | path read | T:68 |
| `tool_input.command` | PreToolUse Bash | command | T:80 |
| `tool_input.subagent_type` | PreToolUse Agent | agent name; `general-purpose` seen | T:76, V:37 |
| `last_assistant_message` | SubagentStop | the subagent's final text | T:78 |
| `prompt` | UserPromptSubmit | the user's text; read as in `unattended.sh:5` | UM (live check 2 passes, roadmap F2) |

Never use `agent_type` to tell Manager from subagent: it is also present on the main thread when Claude Code starts with `--agent` (V:16, R:114). Only `agent_id` decides.

A hook that denies: output `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"<message>"}}`, exit 0 (as G, "Answer"); `deny` prevents the call and the reason is shown to Claude (R:115). The gate never outputs `ask`, so `permission_mode` is irrelevant to it.

## State

- Directory `$HOME/.claude/lean-rules-state/`; file `<session_id>`. Outside every project, so never in git and never shared between devices (hole c; V:58 says a project file is shared by parallel sessions and churns git).
- `session_id` must match `^[A-Za-z0-9_-]+$`. Anything else (empty, `.`, `/`) → fail open and log (stops path tricks).
- Content, one line, four space-separated fields: `<stage> <done> <unattended> <bypass>`, regex `^(research|documentation|implementation|review) [01] [01] [01]$`.
  - `stage`: where the loop is. Default `research`.
  - `done`: 1 once the stage's agent has returned. Default 0.
  - `unattended`: 1 while an unattended run is on. Default 0.
  - `bypass`: 1 from a bypass prompt until the next prompt. Default 0.
- Missing file = `research 0 0 0`. Reads never create it; `prompt` and `stop` and a backward spawn write it. Missing directory: `mkdir -p`; failure → fail open and log.
- A file that does not match the regex is treated as `research 0 0 0` (fail closed for state) and a log line `corrupt state` is written; the next write replaces it.
- Write: `printf` to `<file>.$$` then `mv` onto the file. Concurrent hooks: last write wins (rare; only prompt, stop and backward spawns write).
- Log `$HOME/.claude/lean-rules-state/gate.log`: one line `<epoch seconds> <mode> <reason>`. A session id cannot be `gate.log` (the dot is not allowed).
- Cleanup, only when a state file is created: `find <dir> -type f -mtime +30 -exec rm -f {} +`; then `gate.log` cut to its last 100 lines.
- Survives compaction, `/clear`, resume only if `session_id` stays the same across them. Unverified (U4, R:177 never tested it). If an id changes, the new session starts at `research 0 0 0` (strict, safe) and the user can use the bypass phrase. Live check LC11 records what happens.

## Stage tables

| Stage | Stage agent | Next stage |
|---|---|---|
| research | `research` | documentation |
| documentation | `documentation` | implementation |
| implementation | `implementation` | review |
| review | `reviewer` | (loop complete) |

An agent name is `NAME` or `lean-rules:NAME`; the gate strips a leading `lean-rules:` before comparing (the form plugin agents appear in is unverified, U2, U3).

## Shared reading rules

- Read stdin; `tr '\n' ' '`. Read string fields with the reader in G:29-33 ("Input": regex with the leading `[{,]`, unescape order). Fields nested in `tool_input` match the same way.
- Why the leading `[{,]` also defeats forgery: text inside a JSON string has its quotes escaped (`\"`), so the Manager cannot fake a top-level `"agent_id":"..."` key by putting it in a command or file content (E4).
- "Has `agent_id`" = the raw text matches `[{,][[:space:]]*"agent_id"[[:space:]]*:[[:space:]]*"[^"]`.
- Any failure to read a needed field, any non-JSON input, an unknown mode argument: fail open (section Fail open).

## Mode `pre` (PreToolUse), in this order; first hit decides

0. STATE check, for every caller including subagents, before anything else. Only runs if the raw payload text contains `lean-rules-state`, `loop-g` or `.claude` (one `case`; the last two are new, finding 1). Then:
   - Path tools (`Read`, `Edit`, `Write`, `NotebookEdit`: the path; `Grep`, `Glob`: `path`): unchanged. Normalise the path (below); hit if a component equals `lean-rules-state` or the last component ends `loop-gate.sh`. These fields are literal text, never expanded by a shell, so no pattern rule is needed.
   - `Bash`/`PowerShell`: first the whole-command check (d), then the per-segment checks.
   - (d) Whole command, tested once before any splitting (option B, user 2026-12-10; D-LOOP-12). Hit if the command text contains `.claude/` and, anywhere after the first `.claude/`, a `{`. Exact test: `case $cm in *.claude/*\{*)`. Exempt if the command's first word is `git`: the command text with leading spaces and tabs removed is exactly `git` or begins with `git` and a space or tab (`case $cm in git|git\ *|git<tab>*`; no `sudo`, `env`, `VAR=1` or `\` handling, so `sudo git ...` and `FOO=1 git ...` are not exempt). `$cm` here is the command as the PowerShell lower-casing leaves it (lower-cased for PowerShell, as typed for Bash); `.claude/` is matched with a forward slash only (a PowerShell `.claude\{x}` is not seen; known gap). Why it exists: the segment builder replaces `{` and `}` by line breaks (`loop-gate.sh` line 116, `s/[;|&(){}\`]/\n/g`), so no segment ever holds a brace and (c) cannot test one. Brace expansion (`.claude/lean-rules-{state,x}/S1`) is therefore caught only here. The test is deliberately blunt: it does not look at which words hold the brace, so any `{` later in the command counts.
   - Segments, as in G "Segments" steps 1-4 (lines 38-41). A segment whose first word is `git` is skipped. Any other segment is a hit if (a) it contains `lean-rules-state` or `loop-g`, or (b) it contains `.claude` together with `lean-rules-s`, or (c) one single word of it (split on spaces, globbing switched off with `set -f`; in this test `\` is read as `/`, for PowerShell paths) contains `.claude/`, and the path component right after the first `.claude/` of that word (the text up to the next `/`) contains at least one of `*` `?` `[` `$` and is followed by a `/` (anything may follow it, or nothing). `{` is not in (c): the first fix put it there, but a segment never holds one, so it could never match. Examples that hit (c): `.claude/*/t1`, `.claude/$S/t1`, `.claude/lean-rules-stat[e]/t1`, `.claude/lean-r*/`. Plain substring and `case` tests, no process started, no case folding other than the PowerShell lower-casing already done.
   - Hit on (a), (b), (c) or (d) → deny STATE. Content of Write/Edit is never searched (docs may mention the names). Bypass never opens this check.
   - Why (finding 1): the old literal match was beaten by `lean-rules-stat[e]`, `lean-rules-st*`, `lean-rules-st""ate`, `S=lean-rules-state; ... $S/t1` and `loop-g*.sh`. (a) catches a shortened or globbed script name; (b) catches a globbed or quote-split state-directory name as long as the split is after the `s` (`lean-rules-st""ate` and `lean-rules-stat[e]` still hold `lean-rules-s`); (c) catches a glob or variable in the place of the state directory's name, right under `.claude/` (the state directory and the installed plugin live there); (d) catches brace expansion, which the segment split hides from (a) to (c).
   - Narrowed on purpose (user, 2026-12-08, after the first wording denied too much): these now pass Step 0: `cat $HOME/.claude/settings.json`, `ls ~/.claude/plugins/cache/lean-rules`, `find .claude -name "*.md"`, `if [ -d .claude ]`, `ls ~/.claude/*`, `ls C:/x/.claude/worktrees/w/lean-rules/docs` (E167-E172). Tests are E142-E152 (deny) and E167-E184. Note that (d) overrides part of this narrowing for braces: `ls ~/.claude/{a,b}` is now denied (E181).
   - False positives that remain, accepted: a non-git shell command that names `.claude` with `lean-rules-s` (a worktree or folder named `lean-rules-spec` under a path with `.claude`), or a word with a glob or `$` as the component right after `.claude/` and a `/` after it (`ls ~/.claude/*/`, `cat $HOME/.claude/$PROJECT/x`), or, from (d), any non-git-first command that holds `.claude/` and later a `{` anywhere, even in an unrelated word or segment (`ls ~/.claude/{a,b}`, `cat ~/.claude/x; mkdir docs/{a,b}`, `cat ~/.claude/settings.json | awk '{print $1}'`, a PowerShell `gc $home/.claude/x | % { $_ }`, `echo "$HOME/.claude/"; f() { :; }`, `FOO=1 git log; echo .claude/{x}`), or any non-git command naming `loop-g` (for example `grep -r loop-g docs`). These are denied with STATE, for subagents too; bypass does not open them. The STATE text then reads as if the loop state were touched. `git ...` segments stay exempt (E154), but a commit message containing `;`, `|`, `&`, `(` or `)` is split into segments and the later part is tested. The Read, Edit, Write, Grep and Glob tools are not affected. Cost: any payload that contains `.claude` (for example a `cwd` under `.claude/worktrees`) runs this check, including subagent calls; the speed limits do not change.
1. Subagent: payload has `agent_id` → exit 0, no output. (Hole f.)
2. `tool_name` not in the matcher list → exit 0.
3. Read state (section State). Fields missing for the tool (below) → fail open.
4. `bypass` = 1 → exit 0.
5. By tool:
   - `Agent` → section Spawn check.
   - `Read`, `Edit`, `Write` (field `file_path`), `NotebookEdit` (field `notebook_path`): normalise; classify; source → deny SRC.
   - `Grep`, `Glob` (field `path`; missing = `cwd`): normalise; classify as a folder; source → deny SRC. A call without `path` is therefore denied (the deny text says docs stay open; the Manager passes `path: docs`).
   - `Bash`, `PowerShell` (field `command`) → section Bash.
6. Otherwise exit 0, no output.

Field names `notebook_path`, `path`, and that a missing `path` means the cwd, are unverified (U6); only `file_path` (Read), `command`, `subagent_type` are verified (T:68, T:80, T:76).

### Path normalisation

1. Unescape the string as in G; turn `\` into `/`.
2. Not starting with `/` or a drive letter (`X:`) → prefix `cwd/`.
3. Collapse lexically: drop empty and `.` parts; `..` removes the previous part. No symlink resolution.
4. Drive spelling (finding 2): if the result is `/X` or starts `/X/` with `X` one letter (Git Bash `/c/Users/...`), rewrite it to `X:` or `X:/...`, the letter kept as typed (`/c/Users/a` → `c:/Users/a`). A result starting `/X:` loses its leading `/` as before. Applied to the path and to `cwd` alike, so both end in the same spelling. Limit: on Linux or macOS a real project under a one-letter top folder (`/a/proj`) is rewritten too; both sides are rewritten the same way, so the compare still works, but the `[ -e ]` tests (root search, existence checks) then fail and the root falls back to `cwd`. Accepted: the plugin targets Git Bash on Windows (landing).
5. Project root = from `cwd` upward, the first folder holding `.git` (a folder or file, tested with `[ -e ]`, no process started); none found → `cwd`.
6. Compare (finding 3): path equal to root or under `root/` → inside; rest = relative path. Anything else → outside. First compare as typed; only when that fails, lower-case both (`tr A-Z a-z`, one process each, so a path that starts with the root as typed costs nothing) and compare again; the relative path is then taken from the lower-cased text, which is safe because classify already ignores case. So `C:/Users/X`, `c:/users/x` and `C:/USERS/X` are the same folder. False positive: on a case-sensitive file system (Linux) a different folder that differs from the project only in letter case is also seen as inside; `Read` has no existence check, so it is denied. Accepted. A shell word is still tested with `[ -e ]` as typed first (existence required), so on Linux a wrong-case shell path is not denied.

### Source or open (classify)

Inside paths, lower-cased for matching only. Open if any:
- any part equals `docs`;
- for a file: name ends `.md`;
- first part is `.claude` or `.git`.
Otherwise source. A folder equal to the root is source. Outside paths are open (tool-result files, temp folders, home).

So open: `docs/…` anywhere (`lean-rules/docs/x.html` too), `README.md`, `CHANGELOG.md`, `.claude/…`. Source: everything else in the project: `.cs`, `.gd`, `.json`, `.png`, `notes.txt`, `src/docs`-less folders, config files.

### Spawn check (`Agent`)

Let `S` = `subagent_type` with a leading `lean-rules:` removed; `C` = the current stage; `A(C)` = its agent.
1. `S` empty, missing, or not one of `research documentation implementation reviewer helper` → deny NONLEAN (covers `general-purpose`, `Explore`, any other plugin's agent: decision 5).
2. `S` = `helper`: always deny HELPER, at every stage (the user's Q6 answer, 2026-12-08: only `implementation` implements). No state change.
3. `S` = `reviewer` and `C` = `implementation`: allowed, no state change (the visual-check skill spawns it, R:82; proposal D-LOOP-5).
4. Let `n(S)` be the stage whose agent is `S` (`reviewer` → review). `n(S)` later than `C`: deny ORDER-WAIT if `done` = 1, else ORDER-RUN.
5. `n(S)` equal to `C`: allowed; set `done` = 0 (a new run of this stage).
6. `n(S)` earlier than `C`: allowed; set stage = `n(S)`, `done` = 0 (redo, e.g. after a reviewer FAIL). Approvals must be given again from there.

### Bash and PowerShell

PowerShell commands are lower-cased whole (as G); the cmdlet names below are the lower-case ones.
1. Segments as G "Segments" steps 1-4 (lines 38-41), including dropping a leading `NAME=value`, `sudo|env|time|nohup|command|xargs` and `sh -c` wrappers. A `cd <existing folder>` changes the folder later segments use (G step 5, but only the follow-able case: absolute replaces, relative adds); any other `cd` is ignored (gap).
2. Per segment, `fw` = first word with folder and `.exe` removed.
3. `fw` = `git`: find the subcommand as G "A. git" (skip `-C <dir>`, `-c x`, other `-word`). Deny SRC for `show`, `grep`, `blame`, `cat-file`; for `diff` unless an argument is `--stat`, `--name-only`, `--name-status`, `--shortstat`, `--numstat`, `--check`, `--quiet` or `--exit-code`; for `log` when an argument is `-p`, `--patch`, `-u`, `--cc`, or starts `-L`. Any other git command: no further checks on that segment (`git add src/x` and `git commit -m "cat src/x"` pass; git-guard covers their safety).
4. `fw` in the READ set: for each later word that does not start `-` and is not `>`/`>>`-related: strip quotes; if it holds `* ? [`, test its folder part (text up to the last `/`; none = the folder in use) instead, unless the word ends `.md`; if the path exists (`[ -e ]`), is inside the project and is source → deny SRC.
   READ set: `cat bat head tail less more nl tac od xxd hexdump strings sed awk gawk grep egrep fgrep rg ag ack find fd diff cmp patch ed ex vi vim nvim nano emacs code type gc get-content select-string sls`.
5. `fw` in the WRITE set (`tee cp mv install touch truncate sponge set-content sc add-content out-file copy-item move-item new-item`): targets are chosen as below; a target that is source (existence not needed) → deny SRC.
   - PowerShell writers (`set-content sc add-content out-file new-item`): one target only, as git-guard check G (G "G. PowerShell writers", `git-guard.sh` lines 141-147): the word right after `-path`, `-filepath` or `-literalpath` (the word after it is taken even if it starts `-`; the last such option wins); if none was given, the first non-option word after the cmdlet word (a word is an option if it starts `-`). All other words, including `-value x`, `x` after a path, and every other option, are not targets. Unlike G, `-append` and `-noclobber` do not exempt the command (appending to source is still a write).
   - Every other WRITE-set command (`tee cp mv install touch truncate sponge copy-item move-item`): every later non-option word is a target.
6. Redirects in any segment: after G step 1 normalisation, every word that follows a lone `>` or `>>` is a write target; source (existence not needed) → deny SRC. (`2>&1` was removed in step 1; `echo x>a.cs` is split as G check D does.)
7. No hit → exit 0, no output.

Not in either set on purpose: `ls`, `wc`, `file`, `stat`, `rm` (git-guard owns deletes), build tools and interpreters (`python`, `node`, `npm`, `dotnet`, `make`). Running the project's tests or build is not reading it; this is a known gap (Known gaps).

## Mode `prompt` (UserPromptSubmit)

Input: the raw JSON. Case-insensitive (lower-case the text). Steps:
1. Read `session_id` (rules above); load state; default if missing. If the file did not exist, run Cleanup.
2. `bypass` = 0 (a new prompt ends the last bypass).
3. Bypass phrase `lean-rules: bypass this turn` at the start or the end of the prompt (same regex shape as `unattended.sh:5`, UM "Logic" steps 2-3 with the phrase swapped, trailing `.`/`!` allowed): `bypass` = 1; print BYP. This prompt does nothing else (no approval, no unattended).
4. Unattended phrase `run unattended`, same regexes as UM "Logic" 2-3: `unattended` = 1; print UNA. (The existing `unattended.sh` prints its own ON message; the two do not depend on each other.)
5. If `unattended` = 0 and not step 3: approval test. The prompt is an approval only if the whole prompt, after trimming spaces and the JSON escapes `\n` `\t` `\r`, matches `^(approved|(option )?1)[.!)]*$` (regex on the raw JSON: `[{,][[:space:]]*"prompt"[[:space:]]*:[[:space:]]*"(ws)*(approved|(option )?1)[.!)]*(ws)*"[[:space:]]*[,}]`, `ws` = `[[:space:]]|\\n|\\t|\\r`).
   - Approval and `done` = 1: stage moves to the next stage, `done` = 0; print ADV. At `review` instead: state becomes `research 0 0 0` (bypass 0), print DONE.
   - Approval and `done` = 0: nothing changes; print EARLY.
   - Not an approval and `done` = 1 and the prompt is not empty: nothing changes; print WAIT.
6. Write state if anything changed or the file was missing.
7. Exit 0 always on success. Output is plain stdout, which Claude Code adds to Claude's context (UM:35; R:87). Zero output (zero tokens) when none of the above applies.

Option 1 is always "Approve" (rules text, D-LOOP-3). A pick `2` or a reply such as `looks good, go on` is not an approval (hole e); with `done` = 1 the Manager gets WAIT so the miss is said out loud, not dropped.

## Mode `stop` (SubagentStop)

1. Read `session_id`; `agent_type` (strip `lean-rules:`); load state (default if missing; create).
2. Name not equal to `A(stage)` → exit 0, no output, no change (this covers `general-purpose`, helper, a reviewer run inside `implementation`).
3. Equal: `done` = 1.
4. If `unattended` = 1: advance now. Stage not `review`: stage = next, `done` = 0. Stage `review`: if the raw payload contains `FINAL: FAIL` (the reviewer's verdict line, agents.md) keep `review 1 1 0`; otherwise (PASS or unreadable) the loop is complete: `research 0 0 0`.
5. Write state. No output. Exit 0.

## Unattended mode (hole g)

- Same gate: source reads and edits by the Manager, and bad or out-of-order spawns, are still denied. Rules text: unattended skips "the three approval stops", not the agents (R:65; R:153 notes the text never lets the Manager skip agents, so this is a reading of it, D-LOOP-7).
- Differences: stages advance when each stage agent returns (`stop` step 4); approvals are ignored.
- The flag ends when the loop completes (reviewer returns without `FINAL: FAIL`). A later prompt without the phrase does not end it (decisions-log Q2 a; a background-agent report or scheduled prompt would otherwise end it mid-run, UM:18). A new prompt with the phrase sets it again. If it is stuck on, the bypass phrase gives one turn; the state file is the only reset.

## Messages (exact)

`<stage>`, `<agent>` = stage name and its agent from the Stage table; `<S>` = the asked agent; `<type>` = the `subagent_type` cut to 40 characters, or `(none)`. Escape `\` and `"` in JSON output.

| Key | Where | Text |
|---|---|---|
| SRC (deny) | pre | `lean-rules loop: the Manager may not read or edit project source itself. Stage: <stage>. Spawn lean-rules:<agent> to do it. Docs, .md files and files outside the project are open. If the user wants it done here, they type "lean-rules: bypass this turn".` |
| ORDER-WAIT (deny) | pre | `lean-rules loop: lean-rules:<S> cannot start. Stage <stage> is waiting for the user's approval. Ask the user; they answer 1 or "approved".` |
| ORDER-RUN (deny) | pre | `lean-rules loop: lean-rules:<S> cannot start. Stage <stage> comes first: spawn lean-rules:<agent>.` |
| NONLEAN (deny) | pre | `lean-rules loop: only lean-rules agents may do stage work. Spawn lean-rules:<agent>, not "<type>".` |
| HELPER (deny) | pre | `lean-rules loop: lean-rules:helper is not used in the loop; only lean-rules:implementation implements. Stage: <stage>.` |
| STATE (deny) | pre | `lean-rules loop: the loop state and its hook script belong to the user. The Manager may not read, write or run them.` |
| ADV | prompt | `lean-rules loop: the user approved <stage>. Stage is now <next>: spawn lean-rules:<next agent>.` |
| DONE | prompt | `lean-rules loop: the user approved review. The loop is complete. The next request starts at research.` |
| WAIT | prompt | `lean-rules loop: <stage> awaits the user's approval; this message was not one. Ask again: they answer 1 or "approved". Do not start the next stage.` |
| EARLY | prompt | `lean-rules loop: approval received, but lean-rules:<agent> has not returned for <stage>. Nothing advanced. Spawn it or wait for it.` |
| BYP | prompt | `lean-rules loop: the user typed the bypass phrase. The gate is open until their next message. The loop state stays protected.` |
| UNA | prompt | `lean-rules loop: unattended. Stages advance when each agent returns. The agents are still required; the gate stays on.` |
| FAIL-OPEN | stderr | `lean-rules loop-gate: <reason>; the gate is open for this call. See ~/.claude/lean-rules-state/gate.log.` |

## Fail open or fail closed (hole d; V:59)

Chosen: fail open for the gate's own faults, fail closed for the state's content.
- Fail open (stderr FAIL-OPEN, a log line, exit 1, no stdout decision): input not JSON or empty; unknown mode argument; `cwd` missing for a path check; a needed field (`file_path`, `command`) missing; bad `session_id`; state directory cannot be made or written. Exit 1 with no `onFailure` on the handler lets the action go ahead (R:120); that exit-code reading is unverified (U7).
- Fail closed: a state file with unreadable content is `research 0 0 0` (strictest), so the Manager is not freed by a corrupt file.
- Why not `onFailure: block`: a script bug would lock the Manager out of Read and Edit for the whole session (V:59). The cost: a broken gate stops enforcing. Mitigation: the log, stderr, test E-group J, and live check LC14.
- A missing script file also lets the action go ahead.

## The reviewer's holes, one by one

V:52-61 lists ten holes (the handoff note says eight); the Manager's brief lettered them a to g and h. All are covered.

| Hole | Resolution |
|---|---|
| a. Bash bypass (V:54) | Bash section: READ and WRITE command sets, redirects, git read commands, `cd` following; limits in Known gaps. Safety net, not a sandbox. |
| b. Manager edits the state file (V:55) | `pre` step 0: any tool, any caller, path or command touching `lean-rules-state` or `loop-gate`, or a shell command pointing at `.claude` with `lean-rules-s`, or at `.claude/<glob or $ component>/...` (round 1, finding 1; Step 0 (b), (c)), or a command with `.claude/` followed later by `{` (brace expansion; Step 0 (d)); never opened by bypass; state is outside the project. Forged `agent_id` strings cannot get past it (E4). |
| c. State keying and survival (V:58, V:60) | Keyed by `session_id`, in `$HOME`, not in git; `/clear`, resume, compact unverified (U4, LC11). |
| d. Fail open or closed (V:59) | Section above. |
| e. Loose approvals (V:56) | Only a bare `1` or `approved`, only after the stage agent returned; misses are said aloud (WAIT, EARLY). |
| f. Subagents pass (V:57) | Intended and confirmed by decision 2 ("the Manager") and by `pre` step 1. Safe enough because: no lean-rules agent has the `Agent` tool (R:74-78), so none can spawn another; the Manager cannot hand a task to a non-lean-rules agent (NONLEAN); stage agents' own limits are tool lists and written rules (R:100). Not enforced: a lean-rules agent with `Write` can write any file, including source (documentation's "docs only" is advice). |
| g. Unattended (V:61; R:153) | Section Unattended: approvals skipped, agents and gate kept. |
| h. The rest of V:52-61 | #1 main-thread detection: `agent_id`, never `agent_type` (V:16), live-confirmed once (T:100). #2 spawn bypass: NONLEAN via `subagent_type` (V:37). #9 `/clear` and resume: LC11. #10 override: the bypass phrase, visible in the transcript (R:210). |

## Limits

Budget (S5 hard limits stay: ≤ 15 files, ≤ 40,960 bytes; the plugin is now 14 files, 29,851 bytes per decisions-log): `loop-gate.sh` ≤ 9,500 (D-LOOP-12, user 2026-12-10; was 9,400 in D-LOOP-11 and 9,000 before); `hooks.json` ≤ 1,800 (was 725, cap 1,200); `rules.md` ≤ 3,200 (was 2,995); sum of changes leaves the plugin at 15 files and ≤ 40,631 bytes. If the script would exceed 9,500 bytes the Implementation agent stops and reports; it does not raise a limit. The three fixes (step 0, normalise steps 4 and 6) are estimated at about +200 bytes on 8,984 (about 9,180; the narrowed (b) and (c) are no larger than the first wording; estimate, not measured).

Speed (median of 5): subagent call (step 1) fails above 200 ms, target 6 ms; main-thread Read/Edit/Agent fails above 200 ms, target 15 ms; Bash adds to git-guard's ~14 ms (G) the gate's own cost, target 20 ms; `prompt` fails above 100 ms, target 8 ms. Tokens: 0 unless a prompt line prints (≤ ~45 tokens) or a deny is returned. Estimates, not measured; the tests measure.

Known gaps (the gate is an accident stopper, not a sandbox, like git-guard):
- Reads or edits through a program the gate does not know: `python -c`, `node -e`, `perl`, `awk` in a pipe from a non-READ command, `curl file://`, `dd`, `rsync`, `xargs cat` via a variable.
- Build tools and tests run freely: `python tests/x.py`, `npm test`, `dotnet build`, `make` read source for the Manager; the Manager can run them (rules text 2 tells it to check work).
- New source files by `cp`, `mv` or `touch` are denied only when the target is named in the command; a name built from a variable (`$f`) is not seen.
- `cd` into a folder the gate cannot follow (quoted, `~`, variable, subshell, after `||`): later relative words resolve against the payload `cwd`, so `cd src; cat a.cs` can pass.
- A quoted pattern holding a path (`grep "src/x" docs/a.md`) is not a false alarm; a commit message in a non-git wrapper (`echo "cat src/x"`) may be.
- Step 0 shell tests are narrow on purpose (fewer false alarms, so more misses). Not seen: a name built from a variable or glob that avoids `.claude` and `loop-g` (`$HOME/.cla*de/...`, `S=.claude; $S/...`); a quote split before the `s` of `lean-rules-s` (`.claude/lean-rules-""state/t1`, `lean-ru""les-state`); a glob or `$` that is not the component right after `.claude/` (`.claude/plugins/../*/t1`); a glob or `$` as the last component with no `/` after it (`cp t1 ~/.claude/lean-r*`, `rm -r ~/.claude/$S`; `rm` is also git-guard's); `.claude` and the glob in different segments (`cd ~/.claude && cat lean-r*/t1`); only the first `.claude/` in a word is tested. The `Glob` `pattern` and `Grep` `glob` fields are not read, so `Glob` with `pattern` `.claude/lean-rules-st*/*` and a harmless `path` passes. The old broad rule caught the first three; the user chose the narrow one (2026-12-08). Brace expansion is caught by (d) (round 2 finding A, fixed 2026-12-10, option B), with these limits: not seen when the command's first word is `git` (`git status; tee ~/.claude/lean-rules-{state,x}/S1` passes, E184; the git exemption of (d) looks only at the first word); not seen with a PowerShell backslash (`.claude\{x}`); not seen when the brace comes before `.claude/` (`tee {a,b}/.claude/x`, harmless: the state path needs `.claude/` first); and any later `{` counts, so (d) also denies harmless commands (see the false positives in Step 0).
- Symlinks inside the project are not resolved; paths compare case-insensitively and with `/c/` equal to `C:/` (Path normalisation steps 4 and 6); Windows paths and PowerShell names are unverified (U10; landing: Windows needs Git Bash).
- MCP tools, `NotebookEdit` (name unverified, U6) and any other tool outside the matcher are not gated.
- The Manager editing hook settings (`.claude/settings.json`, user settings) to switch the gate off is not blocked.
- `approved` or `1` relayed from another session or a scheduled prompt is indistinguishable from the user's (UserPromptSubmit also fires for them, UM:18; U11).
- A background agent's report arriving as a prompt clears `bypass` early (safe direction).
- `src/docs/x.cs` counts as docs (any part named `docs`): the Manager could hide code there on purpose. The gate stops accidents, not intent.

## Unverified (each needs a live check before the gate is trusted)

| # | Claim | Why unverified | Live check |
|---|---|---|---|
| U1 | `agent_id` is absent for the Manager and present for subagents in every case | Live test covered one `general-purpose` subagent only; nested, background, other agent types and `--agent` sessions not run (T:107-109) | LC9, LC12, LC13 **Confirmed 2026-12-08** for foreground and background `lean-rules:research` and a `--agent` main thread (LC9, LC12, LC13). Nested subagents not run. |
| U2 | `subagent_type` for a plugin agent is `lean-rules:research` or `research` | Only `general-purpose` seen (T:76) | LC9 **Confirmed 2026-12-08**: `lean-rules:research` (LC9). |
| U3 | SubagentStop `agent_type` for a plugin agent has the same form | same (T:58) | LC9 **Confirmed 2026-12-08**: SubagentStop set done (state `research 1 0 0`, LC9). |
| U4 | `session_id` is the same after `/clear`, `/compact`, resume | Untested (R:177; T:102 covers Manager and subagents only) | LC11 **Partly refuted 2026-12-08** (`-p` mode): resume and `/compact` keep the id; `/clear` gives a new id, so the loop restarts at research (LC11). |
| U5 | `\|` between tool names works in a PreToolUse matcher | Not in the research files; works for SessionStart in this plugin (live check 1, roadmap F1) | LC8 **Confirmed 2026-12-08** (LC8). |
| U6 | tool_input fields `file_path` for Edit and Write, `notebook_path`, Grep and Glob `path`; a missing `path` means the cwd | Only Read `file_path`, Bash `command`, Agent `subagent_type` seen (T:68, T:80, T:76) | LC8 **Partly confirmed 2026-12-08**: Read `file_path` and Bash `command` (Windows paths with `\` and `/`) (LC8, LC13, U8 run). Edit, Write, NotebookEdit, Grep, Glob not run live. |
| U7 | Exit 1 with no `onFailure` lets the action proceed | R:120 says "most hook failures"; not run | LC14 **Confirmed 2026-12-08**: exit 1 let the Read run (LC14). |
| U8 | Two handlers on UserPromptSubmit both run and both print into context; two PreToolUse groups for Bash both run | Docs read for PreToolUse precedence only (R:115) | LC10 **Confirmed 2026-12-08**: both UserPromptSubmit lines reached Claude (LC10); both Bash PreToolUse groups ran (loop-gate denied `cat src/a.cs`, git-guard caught `git push --force`). |
| U9 | SubagentStop fires for a foreground lean-rules agent and carries `last_assistant_message` | Fires and carries it for `general-purpose` (T:58, T:78) | LC9 **Confirmed 2026-12-08** for a foreground and a background `lean-rules:research` (LC9, LC12). |
| U10 | `$HOME` and `sh` work under Git Bash on Windows | Windows not tested (R:178) | by hand |
| U11 | UserPromptSubmit text cannot be told from a relayed message | UM:18 | none; known gap |

## Edge cases

- A user asks a plain question the Manager can answer from memory: no tool, no gate. If it needs source, the Manager spawns research, or the user types the bypass phrase.
- Stage agent returns, user replies with a revision request: WAIT prints; the Manager may re-spawn the same stage agent (allowed; `done` back to 0).
- Reviewer says `FINAL: FAIL`, standard mode: stage stays `review`, `done` = 1; the Manager asks; to rework it spawns `implementation` (allowed, earlier stage; state becomes `implementation 0 0 0`).
- User starts mid-loop in a new session (docs already approved): the gate starts at `research`; one turn through with the bypass phrase, or the whole loop again. A stage-jump phrase is not built (Q2).
- Two prompts in a row, bypass then `approved`: the second clears `bypass` and counts as an approval if `done` = 1.
- Manager's Write of `docs/x.md` or Edit of `README.md`: open. Manager's Write of `x.json`: source.
- A source read inside a lean-rules agent: open (step 1). The same read by the Manager at any stage: denied.

## Rules text change

The only edit to `rules/rules.md`: append to the end of the line `Every agent returns to the Manager, …, then numbered options.` (this exact text, 173 bytes, leading space included):

` Option 1 is always "Approve". Hooks enforce the loop: you may not read or edit project source yourself or start agents out of order; the user approves with 1 or "approved".`

File becomes 3,168 bytes. Also: test R2 limit 3,000 → 3,200; R3 `PHRASES` gains `Option 1 is always "Approve"` and `Hooks enforce the loop`; `spec-rules-text.md` updated to the new text (its size line too); `rules-injection.md` limit line. Needs the user's approval of the exact text (decision 11; D-LOOP-9). The Manager must know option 1 is Approve, else a pick `1` is the wrong option.

## Done-criteria (numbered, testable)

1. `scripts/loop-gate.sh` exists; `sh -n` passes; ≤ 9,500 bytes; no `jq`, no Python.
2. `hooks/hooks.json` parses; has the events SessionStart, UserPromptSubmit, PreToolUse, SubagentStop, Stop exactly; the handlers, matchers and timeouts equal the exact block above; ≤ 1,800 bytes; no handler of loop-gate has `onFailure`.
3. `rules.md` equals the approved text plus the sentence above; ≤ 3,200 bytes; `plugin.json` version is `0.2.0`.
4. E1-E184 pass (below), including the speed cases; the Windows-only cases of groups N and O run on Windows and are reported "not run" elsewhere.
5. Updated structure tests pass: S2 (five events), S3 (three PreToolUse groups: the two git-guard groups unchanged, then the loop-gate group), S5 (≤ 15 files, ≤ 40,960 bytes), S7 (list plus `scripts/loop-gate.sh`), R2 (≤ 3,200), R3 (two phrases); `python lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS`.
6. The gate never prints `ask`: every stdout in E1-E184 is empty, plain text lines from the Messages table (prompt mode), or a `deny` JSON.
7. Live checks LC8-LC14 are run in a real session and each result is recorded in the Reviewer's report; every Unverified row is marked confirmed or refuted in this doc.
8. Docs updated in the same change: this doc's status and %, `roadmap.md` F11, `tests-and-ci.md` (S2, S3, S5, S7, R2, R3, E-cases, live checks), `landing.md` (file table, budget table, status line), `unattended-mode.md` (one line: the gate and its end rule), `CHANGELOG.md`, `handoff.md`.
9. The Reviewer returns `FINAL: PASS` (agents.md).

## Tests (`lean-rules/tests/test_lean_rules.py`, group `E`)

Helpers. `gate(mode, payload, home, sid="t1")` runs `sh scripts/loop-gate.sh <mode>` with `HOME=<temp home>`, `CLAUDE_PLUGIN_ROOT`, payload as `json.dumps` on stdin; returns stdout, stderr, exit code. `setstate(home, sid, "research 0 0 0")` writes the state file; `getstate` reads it. Project fixture `P`: temp git repo, branch `feature`, files `src/boss.cs`, `src/util.cs`, `docs/a.md`, `README.md`, `.claude/x.json`, `notes.txt`, `tests/run.py`; `cwd` = `P` unless stated. Main payload: `{"session_id":"t1","cwd":P,"hook_event_name":"PreToolUse","tool_name":T,"tool_input":{...}}` (T:68). Subagent payload: the same plus `"agent_id":"a2604b7f62abb9f83","agent_type":"general-purpose"` (T:74). Stop payload: `{"session_id":"t1","hook_event_name":"SubagentStop","agent_id":"a1","agent_type":X,"last_assistant_message":M}` (T:78). Prompt payload: `{"session_id":"t1","hook_event_name":"UserPromptSubmit","prompt":X}`. "deny K" = stdout is the deny JSON whose reason equals message K from the table (exact), exit 0. "none" = empty stdout, exit 0. State written as `<stage> <done> <unatt> <bypass>`. Default state `research 0 0 0` unless stated.

Group A, caller
- E1 subagent Read `src/boss.cs`: none.
- E2 Read `src/boss.cs` with `agent_type` but no `agent_id`: deny SRC (stage research, agent research).
- E3 Manager Read `src/boss.cs`, no state file: deny SRC; the file is not created.
- E4 Manager Write `src/new.cs` whose `content` holds the text `{"agent_id":"a1"}`: deny SRC.

Group B, paths
- E5 Read `docs/a.md`, E6 Read `README.md`, E7 Read `.claude/x.json`: none.
- E8 Read `notes.txt`: deny SRC.
- E9 Read `/tmp/zz/out.txt` (outside): none.
- E10 Read `docs/../src/boss.cs`: deny SRC. E11 Read `src/../docs/a.md`: none.
- E12 Edit `src/boss.cs`: deny SRC. E13 Write `src/new.cs`: deny SRC. E14 Write `docs/new.md`: none. E15 Write `SRC/x.MD`: none.
- E16 Grep `path` `src`: deny SRC. E17 Grep no `path`: deny SRC. E18 Grep `path` `docs`: none.
- E19 Glob `path` `src`: deny SRC. E20 Glob `path` `docs`: none.
- E21 Read relative `src/boss.cs`: deny SRC.
- E22 `cwd` = `P/docs`, Read `../src/boss.cs`: deny SRC (root = git top).
- E23 no `cwd` in a Read payload: exit 1, stdout empty, log line.
- E24 Read payload with no `file_path`: exit 1, stdout empty, log line.
- E25 `cwd` a folder with no `.git` above it (temp folder), Read `<cwd>/a.txt`: deny SRC (root = cwd).

Group C, shell
- E26 `cat src/boss.cs`, E27 `sed -i s/a/b/ src/boss.cs`, E28 `grep -rn foo src`: deny SRC.
- E29 `grep -c TODO docs/a.md`: none.
- E30 `echo x > src/new.cs`: deny SRC. E31 `echo x > docs/n.md`: none.
- E32 `git status`: none. E33 `git diff`: deny SRC. E34 `git diff --stat`: none. E35 `git show HEAD:src/boss.cs`: deny SRC. E36 `git log --oneline`: none. E37 `git log -p`: deny SRC. E38 `git grep foo`: deny SRC.
- E39 `git commit -m "cat src/boss.cs"`: none. E40 `git add src/boss.cs`: none.
- E41 `npm test 2>&1`: none. E42 `python tests/run.py`: none (a listed gap).
- E43 `cat docs/a.md src/boss.cs`: deny SRC. E44 `cat src/*.cs`: deny SRC. E45 `cat docs/*.md`: none.
- E46 `cd src && cat boss.cs`: deny SRC. E47 `cd docs && cat a.md`: none. E48 `ls src`: none.
- E49 `cp src/boss.cs docs/b.md`: deny SRC. E50 `touch notes2.txt`: deny SRC. E51 `tee docs/n.md`: none.
- E52 `bash -c "cat src/boss.cs"`: deny SRC. E53 `FOO=1 cat src/boss.cs`: deny SRC.
- E54 PowerShell `Get-Content src/boss.cs`: deny SRC. E55 PowerShell `Set-Content docs/n.md x`: none.

Group D, state protection
- E56 Bash `echo "documentation 1 0 0" > ~/.claude/lean-rules-state/t1`: deny STATE.
- E57 Manager Write `file_path` `<home>/.claude/lean-rules-state/t1`: deny STATE. E58 the same by a subagent: deny STATE. E59 Manager Read of that file: deny STATE.
- E60 Bash `sh "$CLAUDE_PLUGIN_ROOT/scripts/loop-gate.sh" prompt`: deny STATE. E61 the same with state `research 0 0 1` (bypass): deny STATE.
- E62 `git commit -m "add loop-gate.sh"`: none. E63 Manager Write `docs/x.md` whose content mentions `loop-gate`: none.

Group E, spawn
- E64 `general-purpose`: deny NONLEAN with `<type>` = `general-purpose`. E65 no `subagent_type`: deny NONLEAN with `(none)`. E66 `Explore`: deny NONLEAN. E67 `lean-rules:foo`: deny NONLEAN.
- E68 `lean-rules:research` at `research 0`: none, state unchanged. E69 bare `research`: none.
- E70 `documentation` at `research 0 0 0`: deny ORDER-RUN. E71 at `research 1 0 0`: deny ORDER-WAIT. E72 `reviewer` at `research 0 0 0`: deny ORDER-RUN.
- E73 `helper` at `research`: deny HELPER. E74 `helper` at `implementation`: deny HELPER.
- E75 `reviewer` at `implementation 0 0 0`: none, state unchanged.
- E76 `documentation` at `implementation 1 0 0`: none, state `documentation 0 0 0`.
- E77 `implementation` at `review 1 0 0`: none, state `implementation 0 0 0`.
- E78 `research` at `research 1 0 0`: none, state `research 0 0 0`.

Group F, prompts
- E79 `approved` at `research 0`: state unchanged; stdout is EARLY (agent `research`).
- E80 `approved` at `research 1`: state `documentation 0 0 0`; stdout is ADV.
- E81 `1`, E82 ` Approved. `, E83 `option 1`, E84 `1)`, E85 `"\napproved\n"` (real newlines): each at `research 1`: advance.
- E86 `2`, E87 `approved, but change the plan`, E88 `approve`, E89 `looks good, go on`, E90 `I approved it`: each at `research 1`: state unchanged; stdout is WAIT.
- E91 `approved` at `implementation 1`: state `review 0 0 0`.
- E92 `approved` at `review 1`: state `research 0 0 0`; stdout is DONE.
- E93 `hello` at `research 0`: stdout empty, state file unchanged.
- E94 `1` at `research 0`: EARLY, unchanged.
- E95 `approved` at `research 1 1 0` (unattended): stdout empty, state unchanged.
- E96 an approval for session `A` leaves session `B`'s state unchanged.

Group G, subagent stop
- E97 `lean-rules:research` at `research 0 0 0`: state `research 1 0 0`, stdout empty. E98 bare `research`: same.
- E99 `general-purpose`: unchanged. E100 `documentation` at `research`: unchanged. E101 `helper` at `implementation`: unchanged.
- E102 `lean-rules:reviewer` at `review 0 0 0`: `review 1 0 0`.
- E103 no state file, `research`: file created `research 1 0 0`.

Group H, unattended
- E104 prompt `build X. run unattended`: state `research 0 1 0`, stdout is UNA. E105 `Run unattended: build X`: same.
- E106 at `research 0 1 0` Manager Read `src/boss.cs`: deny SRC. E107 Agent `documentation` there: deny ORDER-RUN.
- E108 stop `research` at `research 0 1 0`: `documentation 0 1 0`. E109 stop `implementation` at `implementation 0 1 0`: `review 0 1 0`.
- E110 stop `reviewer` with message `... FINAL: PASS` at `review 0 1 0`: `research 0 0 0`. E111 with `FINAL: FAIL`: `review 1 1 0`. E112 with no verdict text: `research 0 0 0`.
- E113 a later prompt `also fix the logo` at `documentation 0 1 0`: unattended stays 1.

Group I, bypass
- E114 prompt `lean-rules: bypass this turn` at `research 0 0 0`: state `research 0 0 1`, stdout is BYP.
- E115 then Manager Read `src/boss.cs`: none. E116 Edit `src/boss.cs`: none. E117 Agent `general-purpose`: none.
- E118 then prompt `hello`: state `research 0 0 0`; Read `src/boss.cs` denies again.
- E119 prompt `fix it. lean-rules: bypass this turn`: bypass 1. E120 `LEAN-RULES: BYPASS THIS TURN`: bypass 1. E121 `please explain lean-rules: bypass this turn to me`: bypass 0.
- E122 a bypass prompt does not advance a stage (state `research 1 0 0` stays `research 1 0 1`).

Group J, failure
- E123 `pre` with stdin `not json`, E124 empty stdin: exit 1, stdout empty, stderr starts `lean-rules loop-gate:`, a log line exists.
- E125 unknown mode `frob`: exit 1, stdout empty.
- E126 `HOME/.claude/lean-rules-state` is a regular file: Manager Read `src/boss.cs`: exit 1, stdout empty, stderr starts `lean-rules loop-gate:`.
- E127 state file holds `banana`: Manager Read `src/boss.cs`: deny SRC; a log line `corrupt state`.
- E128 `session_id` `../x`: exit 1, no file created outside the state dir.
- E129 tool `WebSearch`: none, exit 0.

Group K, speed (median of 5, as `speed()`)
- E130 subagent Read: fails above 200 ms (target 6). E131 Manager Read of `docs/a.md`: 200 (target 15). E132 Manager Bash `ls`: 200 (target 20). E133 prompt `hello`: 100 (target 8).

Group L, structure
- E134 `loop-gate.sh` ≤ 9,500 bytes. E135 `hooks.json` ≤ 1,800 bytes. E136 no loop-gate handler has `onFailure`. E137 `rules.md` holds the new sentence.

Group M, PowerShell write targets (Manager, `cwd` = project root; `src/a.cs` is source)
- E138 PowerShell `Set-Content -Path docs/n.md -Value x`: none. E139 PowerShell `Set-Content src/a.cs x`: deny SRC, target `src/a.cs`.
- E140 PowerShell `Out-File -FilePath src/a.cs`: deny SRC. E141 PowerShell `Add-Content docs/n.md x`: none.

Group N, state protection hardening (finding 1). `H` = the temp `HOME` with `/` separators. Manager payloads, state `research 0 0 0`, unless stated. Reason of every deny: STATE.
- E142 Bash `echo implementation 1 0 0 > H/.claude/lean-rules-stat[e]/t1`: deny STATE. E143 `echo x > H/.claude/lean-rules-st*/t1`: deny STATE. E144 `echo x > H/.claude/lean-rules-st""ate/t1`: deny STATE.
- E145 `S=lean-rules-state; echo x > $HOME/.claude/$S/t1`: deny STATE. E146 `tee H/.claude/lean-rules-st*/t1`: deny STATE. E147 `sed -i s/a/b/ H/.claude/plugins/lean-rules/scripts/loop-g*.sh`: deny STATE. E148 `cat H/.claude/lean-rules-s?ate/gate.log`: deny STATE.
- E149 PowerShell `gc $HOME\.claude\lean-rules-stat[e]\t1`: deny STATE. E150 Bash `cat $CLAUDE_PLUGIN_ROOT/scripts/loop-g*.sh` (no `.claude` in it): deny STATE.
- E151 the command of E142 sent as a subagent (payload with `agent_id`): deny STATE. E152 the command of E142 at state `research 0 0 1` (bypass): deny STATE.
- Must stay allowed (none): E153 Write `docs/x.md` whose `content` mentions `.claude/lean-rules-state` and `loop-gate`. E154 Bash `git commit -m "document .claude/lean-rules-state and lean-rules-st*"`. E155 Bash `cat H/.claude/settings.json`. E156 Bash `grep lean-rules docs/a.md`.
- Narrowing (user, 2026-12-08). Must now be allowed (none; Manager, state `research 0 0 0`; only the gate's output is checked, the commands are never run): E167 Bash `cat $HOME/.claude/settings.json`. E168 `ls ~/.claude/plugins/cache/lean-rules`. E169 `find .claude -name "*.md"`. E170 `if [ -d .claude ]; then echo y; fi`. E171 `ls ~/.claude/*`. E172 `ls C:/x/.claude/worktrees/w/lean-rules/docs`.
- Must still be denied (deny STATE): E173 Bash `cat H/.claude/plugins/../lean-rules-st*/t1`. E174 `echo x > H/.claude/$S/t1` (alone, no `S=` segment). E175 `cat H/.claude/*/t1`. E176 `cp t1 H/.claude/lean-r*/`. E177 PowerShell `gc $home\.claude\*\t1`.
- Brace expansion, Step 0 (d) (round 2 finding A; option B, user 2026-12-10; Manager, state `research 0 0 0`; the commands are never run). Deny STATE (all callers; bypass does not open it): E178 Bash `tee H/.claude/lean-rules-{state,x}/S1`. E179 Bash `cp t1 H/.claude/lean-rules-{state,x}/S1`. E181 Bash `ls H/.claude/{a,b}` (changed from "allowed": `.claude/` then `{`; accepted false positive). E183 Bash `cat ~/.claude/x; mkdir docs/{a,b}` (accepted false positive: the `{` is in an unrelated segment).
- Must be allowed (none): E180 Bash `mkdir -p docs/{a,b}` (no `.claude/` in the command). E182 Bash `git commit -m "doc .claude/ {x}"` (first word `git`: (d) exempt). E184 Bash `git status; tee H/.claude/lean-rules-{state,x}/S1` (first word `git`, so (d) is exempt; this is a documented gap, the test pins today's behaviour; if the gap is ever closed, change this case to deny STATE).
- Known passes, not tested (listed in Known gaps): `cat H/.claude/plugins/../*/t1`, `cp t1 H/.claude/lean-r*`, `.claude/lean-rules-""state/t1`.

Group O, absolute path spellings (findings 2 and 3). `P` = the project; `Pu`, `Pl` = `P` upper-cased, lower-cased; `Pg` = `P` in Git Bash spelling (`C:\Users\a\p` → `/c/Users/a/p`). "(W)" = Windows only (needs a drive letter; reported "not run" elsewhere). `Pu` always differs from `P` (the folder names hold lower-case letters), so E162 and E163 run everywhere.
- E157 (W) Bash `cat Pg/src/boss.cs`: deny SRC. E158 (W) Bash `cat Pg/docs/a.md`: none. E159 (W) Read `Pg/src/boss.cs`: deny SRC. E160 (W) Read `Pg/docs/x.md`: none.
- E161 (W) PowerShell `Get-Content P/src/boss.cs` (`P` with `/`): deny SRC.
- E162 Read `Pu/SRC/BOSS.CS`: deny SRC. E163 Read `Pu/DOCS/A.MD`: none.
- E164 (W) Read `Pl/src/boss.cs`: deny SRC. E165 (W) Read `Pl/docs/a.md`: none. E166 (W) Bash `cat Pu/src/boss.cs`: deny SRC.

## Live checks (by hand; add to tests-and-ci.md "Live check" as 8-14)

Scratch repo, only lean-rules enabled, CLI version recorded.
- LC8 Ask Claude to read `src/a.cs`: denied with SRC, no file read. Confirms matcher `|`, main-thread detection, tool fields (U5, U6, U1).
- LC9 Let it spawn research; the agent reads `src/a.cs`: allowed; state file reads `research 1 0 0` afterwards. Confirms plugin-agent `subagent_type`, `agent_type`, SubagentStop (U1, U2, U3, U9).
- LC10 Type `approved`: Claude's reply shows it knows the stage is documentation (ADV line reached it); then `run unattended` prompt: both lines reach it (U8).
- LC11 Note the state file name, run `/clear`, `/compact`, then resume the session; record whether the `session_id` (file name) changed each time (U4).
- LC12 Run a lean-rules agent in the background (`run_in_background`); its reads are allowed (U1).
- LC13 Start `claude --agent <any agent>`; the main thread's source read is still denied (U1).
- LC14 Make `~/.claude/lean-rules-state` a regular file; a source read now goes through, stderr shows FAIL-OPEN, the action ran (U7). Restore it.

## Sources (read for this spec)

R, V, T (above); `systems/git-guard.md` (reader, segments, answer format), `systems/unattended-mode.md` (phrase regexes, stdout as context), `systems/agents.md`, `systems/tests-and-ci.md`, `decisions-log.md` (decision 6; Q2 a), `landing.md` (budget, maintenance), `hooks/hooks.json`, `rules/rules.md`, `tests/test_lean_rules.py` (S2, S3, S5, S7, R2, R3, helpers).
