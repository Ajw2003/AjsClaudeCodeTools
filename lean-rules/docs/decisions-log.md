# Decisions log

Append only. Source: `docs/research/2026-12-08-lean-plugin-research.md` (F, F.1) and the coordinator's instructions.

## 2026-12-08 - The user's decisions (Research gate)
- Mode: standard. Decided by: the user. Can be undone: yes.
1. Name `lean-rules`.
2. Folder `lean-rules/plugins/lean-rules/`.
3. Listed in this repo's marketplace (3a: no `renames`).
4. Unattended only when a prompt starts or ends with "run unattended"; lasts until that goal is done; skips the three approval stops; leaves permission prompts alone.
5. Git check asks before force-push, branch delete, history rewrite, deleting uncommitted files; blocks commits on `main`; no way around it.
6. Approval stops and decision log are written instructions only.
7. Keep "open source first", "every wait has a done-test and a deadline", "code follows the loaded standards". Drop "a plan over three steps becomes issues", "build for a human working alone", "find out what machine you are on", "never name a local path".
8. Docs: landing, roadmap (done-criteria, % per feature), one system doc per feature, learnings; decision log and change log in both modes; a handoff that survives usage limits. 8b: an end-of-reply hook reminds Claude to update it.
9. Standard-mode approvals in chat: short plain summary, numbered options.
10. No plain-English copies of docs.
11. Rules file = the original prompt condensed, every rule kept, target 3,000 characters, injected every session start; the user approves the exact text at the Documentation gate.
12. Coding standards as an on-demand skill.
13. Agents: research (Haiku), documentation (Sonnet), implementation (Sonnet), reviewer (Opus), `helper` (Haiku); files set defaults; the user overrides in chat and the Manager passes `model`.
14. Visual check: smaller skill; phone and desktop, light and dark; reviewer judges; no automatic fix loop.
15. Test script outside the plugin folder, run in CI.

## 2026-12-08 - Plugin is for anyone, built in isolation
- Mode: standard. Decided by: the user (via the coordinator). Can be undone: yes.
- Decision: no personal names or user-specific details under `lean-rules/`; say "the user". No mention of any other plugin. Docs are terse. Landing says only "run one rules plugin at a time".

## Documentation agent proposals (need the user's approval)

Mode: standard. Can be undone: yes.

- D-DOC-1 Rules wording: "the Manager", "the user", gates read "approval". Why: for anyone; fits 3,000 bytes.
- D-DOC-2 "Check visually" points to the visual-check skill; "open source first" keeps only "paid comes last; each step down needs a reason" (ladder: Q5). Why: size.
- D-DOC-3 SessionStart matcher `startup|resume|clear|compact`; `fork` omitted (already holds the rules). Alternative: no matcher.
- D-DOC-4 git-guard command list exactly as in systems/git-guard.md; excludes soft/mixed `reset` and overwrites (`>`, `mv`). Why: no asking on routine commands.
- D-DOC-5 "Not committed" rule, "main" = exactly `main`, blocked commands, ask-to-deny in `bypassPermissions`/`dontAsk`: as in systems/git-guard.md.
- D-DOC-6 Handoff reminder fires as in systems/handoff-reminder.md; uses `additionalContext`, not `decision: block`.
- D-DOC-7 Doc paths: `docs/landing.md`, `docs/roadmap.md`, `docs/systems/<feature>.md`, `docs/learnings.md`, `docs/decisions-log.md`, `docs/handoff.md`, `docs/research/`, `docs/reviews/`, `docs/visual/`; `CHANGELOG.md` at the top folder (existing one reused).
- D-DOC-8 Coding standards merged into one skill; an editor-specific tooling section removed as personal preference.
- D-DOC-9 plugin.json has no `author`.
- D-DOC-10 Agent tools, output paths, report formats and branch `lean/<feature>` as in systems/agents.md.
- D-DOC-11 Visual sizes: phone 390 x 844, desktop 1440 x 900; Playwright for web.
- D-DOC-12 Hook timeouts: 5 s for session start, prompt and stop; 10 s plus `onFailure: block` for git-guard.
- D-DOC-13 git-guard also covers the PowerShell tool.

## 2026-12-08 - Documentation gate
- Mode: standard. Decided by: the user. Can be undone: yes.
- Q1 a: agent defaults stay research haiku, documentation sonnet, implementation sonnet, reviewer opus, helper haiku.
- Q2 a: a new prompt without "run unattended" during a run is extra instructions; unattended continues until the original goal is done.
- Q3 a: git-guard blocks commits only on a branch named exactly `main`.
- Q4 a: CI triggers unchanged; lean-rules tests run on every pull request and push to `main`.
- Q5 a: "open source first" stays short.
- Q6 a: rules text unchanged unless the live check shows Claude treating it as suspicious.
- Q7 b: git-guard also asks before overwriting or moving onto a file that is not committed. Supersedes the "excludes overwrites" part of D-DOC-4. Spec: systems/git-guard.md, checks D to G.
- Rules text in spec-rules-text.md and D-DOC-1 to D-DOC-13: approved.

## 2026-12-08 - D-DOC-14 Write/Edit tools not guarded (approved by the user: option a)
- Mode: standard. Can be undone: yes.
- Decision: no PreToolUse matcher on Write/Edit. The overwrite check covers shell commands only.
- Why: the main agent's Write/Edit changes are tracked by Claude Code checkpoints and undone with `/rewind` (https://code.claude.com/docs/en/checkpointing); shell overwrites are not. Nearly every Write/Edit during normal work targets an uncommitted file, so a matcher would ask on most edits and add a process start (~5–20 ms) to every Write/Edit.
- Gap left: subagent Write/Edit changes are usually not restored by `/rewind`; listed under git-guard "Not caught".
- Options considered: (a) no matcher (chosen); (b) `Write` only, ask when the target exists and is not committed, ~5–20 ms per Write; (c) `Write|Edit`, same check, asks on almost every edit.

## 2026-12-08 - Live check 7
- Mode: standard. Decided by: the user. Can be undone: yes.
- Result: FAILED. The `if` field did not start git-guard for a plain redirect (`echo x > notes.txt`); it did when the command also had a git part.
- Decision (a): git-guard runs on every Bash and PowerShell call; the `if` filters are dropped. Measured cost ~14 ms per shell command.
- Implementation departures approved: (1) any word containing `>` is a redirect, the text after it the target (G56); (2) `bash -c "cd x && git reset --hard"` is not caught (listed under Not caught); (3) PowerShell commands are lower-cased whole, paths included.

## 2026-12-08 - Reviewer round 1 (git-guard gaps)
- Mode: standard. Decided by: the user (option A on the decision page `docs/plans/2026-12-08-git-guard-gaps-decision.html`). Can be undone: yes.
- Result: the Reviewer gave Final Fail. Three ordinary commands were silent: a quoted filename with a space, a leading `cd` (the folder used was always the hook's `cwd`), and the last command in a quoted `sh -c` string with two commands.
- Decision (A): fix all three. Budget for `git-guard.sh` raised from 8,000 to 8,400 bytes (now 8,110); tests G74 to G78; Known gaps rewritten; the plugin total stays under its 30,626 limit (29,851).
- Left as known gaps: `>&file`, `--` in `git restore --staged`. (Correction, round 2: `cd` to `~`, a variable or `-` is not a silent gap; see the next entry.)

## 2026-12-08 - Reviewer model
- Mode: standard. Decided by: the user ("the reviewer being opus is too expensive; pin it to sonnet unless overridden or the task necessitates the extra compute"). Can be undone: yes.
- Reverses: decision 13 (reviewer default `opus`, confirmed at the gate, Q1 a).
- Decision: the `lean-rules` reviewer defaults to `sonnet`. The Manager passes `model: "opus"` when the user asks, or when it judges the review needs the extra compute (a large, security-critical or already-failed-once review). The judgement is policy in `systems/agents.md`; no code enforces it.
- Not changed: the older `house-rules:reviewer` agent stays on `opus`; it belongs to another plugin.

## 2026-12-08 - Reviewer round 2 (the cd fix)
- Mode: standard. Decided by: me, inside the user's option A (fix all three). Can be undone: yes.
- Result: Final Fail. Following every `cd` made later commands silent when the `cd` ran in a subshell, after `||`, with `popd`, or named a quoted, `~` or variable folder, and `-Path` was never followed in PowerShell. The Reviewer ran the same inputs against the earlier script; each was silent now and had asked before.
- Decision: follow `cd` only when its target is an existing folder and the line holds no `(`, `|` or backtick; otherwise mark the folder unknown and ask (CD-UNKNOWN) for later relative deletes, overwrites and commits. A commit in the starting folder on `main` is still denied. Fail safe: an unknown folder asks, never stays silent.
- Cost: `git-guard.sh` 8,422 bytes; limit raised again from 8,400 to 8,600. Tests G79 to G87; 149 cases pass.
- Left as known gaps: a backslash-escaped space in a name (`my\ notes.txt`), `>&file`, `--` in `git restore --staged`. Asks that are false alarms: `npm test >"out.log"`, `mv "a b" dir/`.

## 2026-12-08 - Reviewer round 3 (shell keywords)
- Mode: standard. Decided by: me, inside the user's option A. Can be undone: yes.
- Result: Final Fail (Reviewer on Sonnet). The round-2 `cd` cases pass. It found a gap that was there from the start: a command after `if`, `then`, `do` or `else` was never checked, so a force-push or hard reset in a loop or an `if` ran silently. I reproduced it (7 silent cases). It also found a bug of mine: after an unfollowable `cd`, an absolute-path delete asked, because the command word was counted as a target.
- Decision: drop a leading `if|then|do|else|elif|while|until|!` like a leading `NAME=value`; mark the folder unknown after a `cd` on a line holding `then`, `else` or `do`; pass the delete helper only the words after the command. Tests G88 to G94; 156 cases pass; `git-guard.sh` 8,503 bytes (limit 8,600).
- Left as known gaps (in the spec): `env -C dir cmd` and `sudo -u root cmd` (the option's value is read as the command), a `cd` inside a quoted `bash -c` string, a backslash-escaped space in a name, `>&file`. Harmless asks are listed too.
- Note for aj: each review round has found something deeper, because a guard written in plain `sh` reads commands as text, not as a shell does. The spec calls it a safety net, not a sandbox.

## 2026-12-08 - Accept the guard as a safety net; install lean-rules, remove house-rules
- Mode: standard. Decided by: the user ("accept it as a safety net for now, we may revisit another day, but I want this installed and house rules uninstalled"). Can be undone: yes.
- Decision: no fourth Reviewer round. The Reviewer's last verdict was Final Fail (round 3); its findings are fixed and reproduced, and the gaps still open are listed in `systems/git-guard.md` under Known gaps. The user accepts them. This is an acceptance by the user, not a Pass: F3 stays at 75 until live check 3 is re-run.
- Revisit: the open gaps (`env -C dir cmd`, `sudo -u root cmd`, a `cd` inside a quoted `bash -c` string, a backslash-escaped space, `>&file`) and a Reviewer round 4.
- Install: lean-rules installs from the repo's marketplace (`aj-house-rules`): checked in a throwaway config folder from a local path, version 0.1.0, 3 skills, 5 agents, 4 hooks, about 513 tokens always on. Not yet checked: an install from GitHub (needs the pull request merged to `main`). house-rules is removed by the user, since a hook refuses an agent turning plugins off.

## 2026-12-08 - Never ask: block with a safe alternative
- Mode: unattended (the user: "work unattended till you change the behaviour"). Decided by: me, inside the user's goal. Can be undone: yes (revert the commit).
- Problem: a subagent's heredoc Python script set off an "overwrites /" pop-up: the guard read `s/ > / > /g` inside the heredoc as a redirect. The user cannot judge a command that long, so any pop-up is babysitting.
- Decision 1: every git-guard finding is a deny, in every permission mode; each message names a safe way to do the same job (new branch, new commit, stash, backup folder, Write/Edit tool, absolute paths). The `bypassPermissions`/`dontAsk` special case is gone. A user who really wants the command runs it themselves.
- Decision 2: a heredoc body is not checked, unless the opening line holds `sh|bash|zsh|dash|ksh|source|eval` as a word. Done in `awk` (already on every system with `sh`, Git Bash included).
- Decision 3: targets matching `*/claude*/scratchpad/*` are safe to overwrite or delete (Claude Code's per-session scratch folder).
- Decision 4: rule 3 now ends "git-guard blocks risky commands and says a safe way; nothing turns it off. Never make the user approve a command they cannot read at a glance." This covers Claude Code's own prompts too, which a hook cannot remove. To fit, the `rules.md` budget goes from 3,000 to 3,100 bytes (+~20 tokens a session) rather than cutting other approved wording.
- Decision 5: `git-guard.sh` budget 8,600 → 10,500 bytes (now 10,248). The script is never loaded into context, so this costs no tokens.
- Not checked: a live session on Windows; whether Claude always follows the alternative in the message (tests check the message, not Claude's next step).
- Live check 7 (new form), headless `claude -p` 2.1.339, `acceptEdits`, only lean-rules loaded, 2026-12-09: `echo new > notes.txt` on an untracked file was denied; Claude's next step was the Write tool; `notes.txt` ended as `new`; no question to the user.

## 2026-12-08 - Loop enforcement (reverses decision 6)
- Mode: standard. Decided by: the user (final design decisions, 2026-12-08). Can be undone: yes.
- Reverses: decision 6, "Approval stops and decision log are written instructions only". The approval stops and the loop order are now enforced by hooks. The decision log stays written instructions.
- Why: in a real session the Manager read game code itself and skipped the research agent; only a user stop made it spawn one. Written advice did not hold (research `docs/research/lean-rules-loop-enforcement-2026-12-08.md`, reviewer fact-check `...-review.md`, live test `docs/research/lean-rules-agent-id-live-test-2026-12-08.md`: main-thread PreToolUse payloads carry no `agent_id`, subagent payloads do).
- Decision:
  1. Reverse decision 6 (this entry).
  2. A hook blocks the Manager from reading and editing source itself; docs and `.md` files stay open.
  3. A stage advances on a numbered pick answering the Manager's approval question, or a message that is exactly "approved".
  4. A phrase the user types lets one blocked turn through.
  5. The Manager may not spawn a non-lean-rules subagent to do stage work.
- Spec: `systems/loop-enforcement.md` (roadmap F11). Not built yet.
- Options considered: advice only (failed); reminder only; stop-time check (works after the reads, and the transcript lags the turn, V:40); pre-tool gate (chosen, per the research ranking).

## Documentation agent proposals - loop enforcement (need the user's approval)

Mode: standard. Can be undone: yes. Each is a choice the user's five decisions left open; details in `systems/loop-enforcement.md`.

- D-LOOP-1 State: one line `<stage> <done> <unattended> <bypass>` in `$HOME/.claude/lean-rules-state/<session_id>`, outside every project and git; a session id that is not `[A-Za-z0-9_-]+` fails open. Why: keyed by session so parallel sessions and worktrees do not mix (V:58); no file in git. Alternative: a file under the project's `.claude/`.
- D-LOOP-2 "Source" = every file inside the project (nearest `.git` folder upward from `cwd`) except: any path part named `docs`, any `.md` file, `.claude/`, `.git/`. Files outside the project are open. Why: deny by default needs no language list; outside-project open keeps Claude Code's own saved tool-output files readable. Alternative: an extension list of source types.
- D-LOOP-3 Approval = the whole message is `approved` or a bare `1` (`1.`, `1)`, `option 1`, any case, trailing `.!` allowed), and only after the stage's agent returned. Option 1 of every approval question is "Approve" (one rules-text sentence). Anything else is not an approval; the Manager is told so. Alternative: a hidden marker in the Manager's question.
- D-LOOP-4 Bypass phrase `lean-rules: bypass this turn`, at the start or end of the prompt, any case; lasts until the user's next message; opens the gate (reads, edits, spawn order, non-lean-rules agents) but never the loop-state protection. Alternative wording `gate off this turn` (the research's example, R:208); it could occur in game talk.
- D-LOOP-5 Spawn rules: only the five lean-rules agents, in loop order; spawning an earlier stage's agent is allowed and moves the loop back; `helper` refused at every stage (changed by the user's Q6 answer); `reviewer` also in Implementation (the visual-check skill spawns it). A missing or other agent type is refused.
- D-LOOP-6 When the gate itself breaks (bad input, missing field, state directory unusable) it fails open and logs; a corrupt state file fails closed (treated as Research). No `onFailure: block`, because a script bug would lock the Manager out of Read and Edit (V:59).
- D-LOOP-7 Unattended: the gate stays on; stages advance when each agent returns; the flag ends when the reviewer returns without `FINAL: FAIL`; a later prompt without the phrase does not end it (keeps Q2 a of the Documentation gate).
- D-LOOP-8 One script `scripts/loop-gate.sh` with a mode argument (`pre`, `prompt`, `stop`), so the plugin stays at 15 files (test S5). Budget: script ≤ 9,000 bytes, hooks.json ≤ 1,800, rules.md ≤ 3,200. Test ids `E1`-`E137`; live checks 8-14. Plugin version 0.1.0 → 0.2.0.
- D-LOOP-9 Rules text: append 173 bytes to the Standard-mode paragraph (exact text in the spec); test R2 limit 3,000 → 3,200. Needs the user's approval of the exact text (decision 11).
- D-LOOP-10 Shell commands: the Manager's `cat`/`sed`/`grep`/`find`/`vim`-type commands and writes (`>`, `tee`, `cp`, `mv`, `touch`) naming a source path, and `git show|grep|blame|cat-file|diff|log -p`, are refused; running tests and builds is allowed (a known gap). Why: reading is what failed; blocking test runs would stop the Manager checking work (rules text 2).

## 2026-12-08 - The user's answers (Documentation gate, loop enforcement)
- Mode: standard. Decided by: the user. Can be undone: yes.
- Answers: Q1 A, Q2 A, Q3 A, Q4 A, Q5 A, Q7 A. Q6, the user's own answer: `helper` does not run in the loop yet; only the `implementation` agent implements. The gate refuses `helper` at every stage.
- Proposals D-LOOP-1 to D-LOOP-10 approved, with D-LOOP-5 changed by Q6 as above. The rules-text sentence (D-LOOP-9) is approved word for word.
- Spec updated: `systems/loop-enforcement.md` (Spawn rule 2, message HELPER, test E74).

## 2026-12-08 - The user chose option B for E55 (loop enforcement, Bash and PowerShell step 5)
- Mode: standard. Decided by: the user. Can be undone: yes.
- Problem: step 5 made every later word of a WRITE-set command a target, so `Set-Content docs/n.md x` denied on the content word `x`, against test E55.
- Chosen (option B): PowerShell writers (`set-content sc add-content out-file new-item`) take one target, chosen as git-guard check G (`-Path`/`-FilePath`/`-LiteralPath` value, else first non-option word). Other WRITE-set commands keep the old rule. Tests E138-E141 added.
- Documentation agent proposal - needs the user's approval: unlike check G, `-Append` and `-NoClobber` do not exempt the command, because appending to a source file is still a write (G skips them only because it guards overwrites). `-LiteralPath` is included because G has it, though the user's list named only `-Path` and `-FilePath`.

## 2026-12-08 - The user chose to fix the Reviewer's three HIGH findings (loop enforcement)
- Mode: standard. Decided by: the user. Can be undone: yes.
- Context: `loop-enforcement-review.md` gave FINAL: FAIL. The three HIGH findings: (1) the Manager can write the state file through a wildcard, quote or variable spelling; (2) Git Bash `/c/...` absolute paths pass; (3) PowerShell and lower-case absolute paths pass (case-sensitive compare).
- Chosen: fix all three. Spec: `systems/loop-enforcement.md` (Step 0, Path normalisation steps 4 and 6, tests E142-E166).
- Approved by the user 2026-12-08 (as narrowed in the next section): (a) the step 0 shell rule is the Reviewer's: deny a non-git shell segment with `.claude` plus `lean-rules`, or `.claude` plus one of `* ? [ $`, plus any `loop-g` name (the script name, shortened or globbed, without needing `.claude`). New false positives: `ls ~/.claude/*`, `cat $HOME/.claude/settings.json`, `if [ -d .claude ]`, any `.claude` ... `lean-rules` path in a shell command; they are denied with the STATE text, for subagents too, and bypass does not open them. The Read, Edit, Write, Grep and Glob tools are unaffected. (b) Drive mapping is `/c/x` to `c:/x` (letter kept as typed), done inside the one function that normalises paths, so cwd and path agree; on Linux a one-letter top folder is also rewritten (harmless to the compare, `[ -e ]` tests then fail, root falls back to cwd). (c) Case compare: as typed first, lower-cased with `tr` only when that fails, so the common case starts no extra process.
- Known gaps left in the spec: names that avoid `.claude` and `loop-g` (`$HOME/.cla*de`), a quote split inside `lean-rules`, and the `Glob` `pattern` / `Grep` `glob` fields.

## 2026-12-08 - The user's answers on the Reviewer-fix proposals (loop enforcement)
- Mode: standard. Decided by: the user. Can be undone: yes.
- D-LOOP-11 decided: option A, the `loop-gate.sh` limit is 9,400 bytes (supersedes the 9,000 in D-LOOP-8). Applied in `systems/loop-enforcement.md` (Files, Limits, Done-criterion 1, E134) and `landing.md` budget table.
- Approved: proposal (b) drive mapping `/c/x` to `c:/x`; proposal (c) lazy lower-casing (as typed first). Proposal (a) was changed by the user: "limit the false positives" of the step 0 shell rule (next paragraph).
- Step 0 shell rule narrowed. The first wording denied `cat $HOME/.claude/settings.json`, `ls ~/.claude/plugins/cache/lean-rules`, `find .claude -name "*.md"`, `if [ -d .claude ]`, `ls ~/.claude/*` and worktree paths. New rule: deny a non-git segment if (a) `lean-rules-state` or `loop-g`; (b) `.claude` with `lean-rules-s`; (c) one word holds `.claude/` and the component right after it holds `* ? [ $` and a `/` follows it. All six commands now pass (E167-E172); E142-E152 still deny; new deny cases E173-E177.
- Approved by the user 2026-12-08: (b) uses `lean-rules-s`, as the Manager suggested. The shorter `lean-rules-` would also deny any folder named `lean-rules-<anything>` under `.claude`, and would still miss a split before the dash; no gain, so not used. (c) requires a `/` after the glob component, so `ls ~/.claude/*` passes; the cost is that `cp t1 ~/.claude/lean-r*` (glob as the last component) is not seen. Also `\` is read as `/` in (c) so PowerShell paths are tested.
- New known gaps from the narrowing (in the spec's Known gaps): a quote split before the `s` (`lean-rules-""state`); a glob or `$` not right after `.claude/` (`.claude/plugins/../*/t1`); a glob or `$` as the last component (`cp t1 ~/.claude/lean-r*`); `.claude` and the glob in different segments. `.claude/plugins/../lean-rules-st*/t1` is still denied by (b) (E173).

## 2026-12-10 - The user's answers on Reviewer round 2 (loop enforcement)
- Mode: standard. Decided by: the user. Can be undone: yes.
- Fix: finding A (LOW), brace expansion beats Step 0: `tee ~/.claude/lean-rules-{state,x}/S1` and `cp` to that path were allowed (Manager reproduced). First wording: Step 0 (c) also tests `{`. That was wrong (see D-LOOP-12 below): the gate splits commands at `{` and `}` before (c) runs. Superseded by D-LOOP-12.
- Accepted as they are (not fixed): LC11 (`/clear` gives a new session id, so the loop restarts at research; the bypass phrase is the way through); the live checks not run (Edit, Write, NotebookEdit, Grep, Glob field names; nested subagents; the new path spellings on a real session; Linux; CI); the 7 older suite failures (R1, U11, GS, GS2, H11, A8, C4); the round-1 MEDIUM and LOW findings kept as documented gaps; round-2 finding C (Linux: a one-letter top folder is rewritten to a drive path) and finding D (thin speed margin on a slow machine).
- Consequence: `RESULT: PASS` is not reached while the 7 older failures stay; the Reviewer's FINAL: PASS rests on this acceptance.

## 2026-12-08 - D-LOOP-11 loop-gate.sh size limit (decided: option A, 9,400 bytes)
- Mode: standard. Decided by: the user. Can be undone: yes. Id: D-LOOP-11.
- The text below is the proposal as put to the user, kept as record.
- Problem: `loop-gate.sh` is 8,984 of its 9,000 bytes (test E134). The three fixes need about +200 bytes (estimate by counting the changed lines; not measured): the case-insensitive compare in `is` about +105, the step 0 shell rule about +50, the drive mapping about +45. Even one fix does not fit in 16 bytes. The spec says the Implementation agent stops and reports and does not raise a limit.
- Plugin budget: S5 hard cap is 15 files, 40,960 bytes. The plugin was 29,851 bytes at 14 files before loop enforcement; its share now is `loop-gate.sh` 8,984 + `hooks.json` +424 + `rules.md` +173, about 39,432 bytes (arithmetic from the figures in `systems/loop-enforcement.md` Limits; measure with S5 before relying on it). That leaves about 1,500 bytes under the cap.
- Option A (recommended): raise the limit to 9,400 bytes. Room for the fixes (about 9,180) plus about 200 bytes for later small fixes; plugin about 39,850 bytes, about 1,100 under the cap. Edit sites: loop-enforcement.md (Files, Limits, Done-criterion 1, E134), `landing.md` budget table, test E134.
- Option B: raise the limit to 9,200. Fits the estimate with almost no spare; any extra byte or a wrong estimate forces another round. Plugin about 39,650 bytes.
- Option C: keep 9,000. The Implementation agent frees about 200 bytes by compacting existing code (no behaviour change) and adds the fixes. Costs more work and risk of a regression in 141 passing tests; nothing in the spec says which lines to compact, so it is the implementer's call.
- Recommended: A, because the fixes are security fixes, the cap leaves room, and it avoids a second size round.

## 2026-12-10 - D-LOOP-12 brace expansion rule and loop-gate.sh limit 9,500 bytes
- Mode: standard. Decided by: the user (option B for the rule; the raise follows from it). Can be undone: yes. Id: D-LOOP-12.
- Problem: the first brace fix put `{` in Step 0 (c), but the segment builder splits commands on `{` and `}` (`scripts/loop-gate.sh` line 116), so (c) never sees a brace; E178 was not denied and E179 was denied only by luck (as a source write).
- Decided, option B: before splitting, test the whole command once. If it contains `.claude/` and later a `{`, deny STATE (all callers; bypass does not open it), unless the command's first word is `git` (leading spaces and tabs removed, the text is `git` or starts with `git` and a space or tab; `sudo git` and `FOO=1 git` are not exempt). `{` is removed from (c) (it could never match). Spec: `systems/loop-enforcement.md` Step 0 (d).
- Costs the user accepted by choosing B: it denies harmless commands such as `ls ~/.claude/{a,b}` (was allowed), `cat ~/.claude/x; mkdir docs/{a,b}`, `awk '{print $1}'` after a `.claude/` path, PowerShell scriptblocks. A chained command that starts with `git` (`git status; tee ~/.claude/lean-rules-{state,x}/S1`) still gets through (known gap, E184).
- Size: the implementer estimates about +30 bytes on 9,372 (not measured). Limit raised from 9,400 to 9,500 (user's choice of B implies the raise). Documentation agent proposal - needs the user's approval: the exact number 9,500 was set by the Manager as the smallest round number with room. Applied in `systems/loop-enforcement.md` (Files, Limits, Done-criterion 1, E134) and `landing.md` budget table; test E134 to be changed by the Implementation agent. Plugin about 40,550 bytes by the earlier arithmetic (S5 cap 40,960; measure before relying on it).
- Tests: E178, E179, E181, E183 deny STATE; E180, E182, E184 allowed; suite E1-E184. E181 changed from allowed to denied.
- Documentation agent proposal - needs the user's approval: git detection for (d) looks only at the whole command's first word, as the user said; the per-segment git exemption (which also skips `sudo git`) is not reused, to keep the extra code small. Alternative if the `git status; tee ...` gap matters: exempt only when no segment other than git ones holds `.claude/`; costs more bytes.

## 2026-12-10 - D-LOOP-13 tester agent model: Haiku, with exact commands
- Mode: standard. Decided by: the user. Can be undone: yes. Id: D-LOOP-13.
- Trial: the same 4 jobs (compile check, json.tool on hooks.json, tools/verify_tools.py, the lean-rules test suite) run by a sub-agent on each model; graded against the saved output files. Every run reported every exit code, the summary line and all 9 failures correctly.
- Agent cost per run (tokens from each agent transcript, prices from the claude-api skill table cached 2026-11-03): Haiku $0.0051 and $0.0068 (2 runs), Sonnet $0.0878, Opus $0.1661. Start-up (spawn) part: Haiku about $0.0014 uncached, Sonnet $0.027, Opus $0.055. The Manager's own turns (send job, read report) cost about $0.19 per run in a 340,000-token context, the same for every model. Wall time about 143 s for all.
- Rule slips: Haiku broke a run rule in both runs (ran two jobs at once; misplaced the output redirect and repeated it on retry); Sonnet one harmless blocked attempt, then redid it; Opus none.
- Decided: the tester agent runs on Haiku. Conditions: the Manager gives every command line in full, including the redirect, and checks reported exit codes against the `exit=` lines in the output files; a run that lists a rule break or fails that check is rerun on Sonnet.
- Comparison page (private): https://claude.ai/artifact/Khv5sT6uzwydvLUavf9rBN

## 2026-12-10 - D-LOOP-14 four loop-enforcement changes: git gap, quote-aware cutting, project code via the tester, size limits
- Mode: standard. Decided by: the user (the four changes); the choices inside them are Documentation agent proposals, listed below, needing the user's approval. Can be undone: yes. Id: D-LOOP-14.
- The four changes (user): (1) close the `git` gap in Step 0 (d): the git exemption applies only when no segment other than git segments names `.claude/`; E184 now denies. (2) Quote-aware cutting: separators inside `'...'` or `"..."` do not cut; fixes `sed -i 's/(a)/(b)/' src/a.cs` and `grep -n "a\|b" src/a.cs`, which were allowed for the Manager while the same commands without those characters were denied. (3) The Manager may not run programs that execute project code; a new agent `lean-rules:tester` (Haiku, tools Bash and Read) runs them; Manager-side rule per D-LOOP-13. (4) `loop-gate.sh` limit 9,500 to 10,000 bytes; plugin file cap 15 to 16 (S5).
- Spec: `systems/loop-enforcement.md` ("Change set 2026-12-10", Step 0 (d), "Quote-aware cutting", "Running project code: the tester", Spawn check 2a, Messages PARSE and EXEC, Limits "Byte arithmetic", groups P, Q, R, T = E184-E275, LC15-LC17, U12-U13); `systems/agents.md` (tester.md, A1-A9); `landing.md`, `roadmap.md` (F5 33, F11 16), `tests-and-ci.md`, `rules-injection.md`, `spec-rules-text.md`, `unattended-mode.md`, `CHANGELOG.md`, `handoff.md`. Gate, tests and agent file are not built yet.
- Documentation agent proposals - need the user's approval (each with its alternative):
  - P1 Git gap rule: keep "first word is `git`" and add "no segment other than a git segment names `.claude/`". Alternative: the segment condition alone (also exempts `sudo git ...`, `FOO=1 git ...` chains).
  - P2 Quote scan rules: backslash escapes the next character in Bash only (not PowerShell); inside single quotes everything is ordinary; inside double quotes `$(` and a backtick are not protected (they run commands) and quotes nest inside them; the only parse doubt is an unclosed `'`, `"`, `$(` or backtick; a protected separator becomes byte 0x01 and is not restored. Alternative: no nesting (a double-quoted string that holds `$(` or a backtick is left unprotected); smaller code, but `echo "$(cat "src/a.cs")"` would be misread and allowed.
  - P3 Parse doubt: the Manager is denied (PARSE) before any segment check; Step 0 uses the old cut and never denies for a doubt; subagents and bypass are not denied. Accepted false positive: a here-document body with an apostrophe (E218). Alternative: fail open for the Manager (old behaviour; the hole stays for commands with an unclosed quote).
  - P4 Quote scan method: one `awk` process, only when the command holds a quote (about +520 bytes, about 10-25 ms on Windows, estimates). Alternatives: a `sed` loop (no new tool, hard regular expression); a shell loop (no process, slow in Git Bash on long commands). Unverified U12, LC15.
  - P5 RUN set: `python python3 py node npm npx pnpm yarn pytest dotnet bash sh zsh pwsh powershell cmd make cargo go unity Unity iex invoke-expression start-process`, plus any first word that is a relative path (`./x`, `Tools/x.sh`, `.\x.ps1`); a version exemption (only `--version -V -v --help -h version` as arguments); `python -c` and `node -e` denied as well. Alternative: only the user's list, only "given a file". Not seen: absolute, `~`, `$` paths; upper-case Bash spellings other than `Unity`.
  - P6 `claude` stays allowed with any arguments (not in the RUN set); no exemption for the plugin's or the repo's own scripts (they are tester jobs). Alternative: add `claude` to the RUN set (blocks `claude plugin list`, `claude --version`).
  - P7 EXEC is opened by the bypass phrase and not by unattended mode, like SRC; a command that hits both says SRC. Alternative: EXEC not openable by bypass.
  - P8 Tester spawn allowed at every stage, in both modes, also while a stage waits for approval; no state change; `stop` mode ignores it. Alternative: only `implementation` and `review`.
  - P9 Job line form: `<command> > <FILE> 2>&1; echo "exit=$?" >> <FILE>`, `<FILE>` outside the project, one per job, because the Manager cannot Read project non-docs files and the shell tool shows only the status of the last command (the `echo`). Alternative: the tester writes the `exit=` line itself.
  - P10 Tester report: EXIT = the number on the last `exit=` line; RESULT = the last non-empty line before it (or "none printed"); FAILURES = every line containing `FAIL`. Alternative: the Manager names the summary line's first word per job.
  - P11 Tester file budget 1,550 bytes (hand count 1,493); `rules.md` limit 3,600 (hand count about 3,533); exact rules text in `systems/loop-enforcement.md` "Rules text change", Edit 2 (needs the user's approval of the exact text, as D-LOOP-9 did); `plugin.json` version 0.3.0; roadmap F11 16 and F5 33 (criteria changed and struck through).
  - P12 S5 byte cap 44,032 (see Q2).
- Open questions (with lettered options; the Documentation agent's report asks them too):
  - Q1 Gate size. The user set 10,000. The estimate of the finished script is about 10,830 (about +1,455 on 9,372; counted, not measured). A. Keep 10,000; the Implementation agent builds, measures, and stops if over; then the user decides again. B. (suggested) Raise the limit to 11,000 now (the S5 cap 44,032 still holds: 40,425 + 1,628 + 432 + 1,550 = 44,035 is 3 over, so the cap would need 45,056; see Q2). C. Keep 10,000 and cut scope: drop PowerShell names and `Unity` from the RUN set and use the no-nesting quote rule (P2 alternative); saves about 250-300 bytes, still likely over.
  - Q2 S5 byte cap. The old 40,960 cannot hold the new files: about 42,911 expected (43,035 at all three limits). A. 44,032 (43 KiB), if Q1 = A (this is what the spec says today). B. (suggested, paired with Q1 = B) 45,056 (44 KiB). C. Keep 40,960 and cut about 2,100 bytes elsewhere in the plugin (no file named for it).

## 2026-12-10 - D-LOOP-14 approved, with limits
- Mode: standard. Decided by: the user ("I approve the spec"). Can be undone: yes.
- Approved: the four changes as specified in `systems/loop-enforcement.md` and `systems/agents.md`, with every Documentation agent proposal P1-P12 as written, except the limits below.
- Limits (supersede the figures in P12, Q1 and Q2): `loop-gate.sh` <= 11,000 bytes (E134); plugin S5 <= 16 files and <= 46,080 bytes (the plugin measured 42,041 bytes, 15 files, in git after the merge with main, which grew git-guard); `rules.md` R2 <= 3,600 bytes.
- Also decided: pull request #696 merges to main only when its CI is green.

## 2026-12-10 - D-LOOP-15 lean-rules CI separate from house-rules
- Mode: standard. Decided by: the user ("lean rules needs a version bump and a separate ci test that isn't dependent on houserules"; plan approved). Can be undone: yes. Id: D-LOOP-15.
- Why: PR #696's CI failed at the house-rules step `tools/check_plugin_version_bump.py`, which counts every change under root `docs/` as house-rules-relevant; this branch changes 12 root docs files and bumps no house-rules version.
- Decided: (1) new `.github/workflows/lean-rules.yml` runs the lean-rules test suite and, on pull requests, a lean-rules version check (any change under `lean-rules/plugins/lean-rules/` needs a higher `version` in its `plugin.json`); the lean-rules step leaves `verify.yml`. (2) `tools/check_plugin_version_bump.py` no longer counts `docs/` files whose name contains `lean-rules`, nor `docs/handoff.md`. (3) The lean-rules lines that earlier sessions added to `docs/5-today/Today.md`, `docs/6-decisions/Decisions.md` and `docs/5-today/handoff-ajsagent-bold-allen-ofz02k.md` move into lean-rules' own docs; those three files return to main's content.
- Rejected: moving the plan pages and research notes into `lean-rules/docs/` (breaks links already published and in issues).

(moved from docs/6-decisions/Decisions.md, D-LOOP-15)

## 2026-12-08 - Approved: lean-rules loop enforcement design (1A 2A 3A 4A 5A, 6 own answer, 7A)

**Context.** aj typed "Design approved: lean-rules loop enforcement" on the page `docs/plans/lean-rules-loop-enforcement.html`, with answers 1A 2A 3A 4A 5A 7A and, for question 6, their own answer: the lean-rules `helper` agent does not run in the loop yet; only the `implementation` agent implements.

**Decision.** Build the gate exactly as `lean-rules/docs/systems/loop-enforcement.md` specifies, with proposals D-LOOP-1 to D-LOOP-10 approved and D-LOOP-5 changed so the gate refuses `helper` at every stage. This reverses lean-rules decision 6 ("written instructions only"), recorded in `lean-rules/docs/decisions-log.md`.

**Why.** Written advice did not hold: in a real session the main agent read game code itself instead of spawning the research agent.

**Status.** Planning, issue #690 with sub-issues #691 (build), #692 (tests), #693 (live checks) and #694 (review). Detail: `docs/4-systems/lean-rules-loop-enforcement.md`.

## 2026-12-10 - D-LOOP-16 rules.md limit 3,700; E204 expects deny
- Mode: standard. Decided by: the user ("Yes, recommended"). Can be undone: yes. Id: D-LOOP-16.
- R2: the approved rules text is 3,614 bytes in git, 14 over 3,600 (the spec's hand count was low). Limit raised to 3,700; the approved wording is unchanged.
- E204: `echo a\;cat src/boss.cs` (an escaped `;`, no quote) is now expected to be denied. The quote scan runs only when a command holds a quote, so this command is cut at the `;` and `cat src/boss.cs` is denied: the safe side, rare in practice, and the gate keeps its 3 spare bytes. Rejected: scanning on a backslash too (+2 bytes, an extra awk process for many PowerShell paths).
- CI on Linux (run 48641569385): only R2 and E204 failed, `RESULT: FAIL (2 of 430 failed)`.

## 2026-12-10 - D-SCOPE-1 research briefs stay narrow (three text edits)
- Mode: standard. Decided by: the user (approved fixing over-scoped briefs). Can be undone: yes. Source: `docs/research/2026-12-10-lean-rules-scope.md`.
- Edit 1, `rules/rules.md` line 27 becomes: `- research: answers only the question it is given; thorough inside that question, never wider; cites every source; writes the whole log to a file.`
- Edit 2, `agents/research.md`: line 3 (description) becomes `Research step of the Iteration Loop. Answers only the question in the brief; thorough inside it, never wider; every source cited; writes the full log to a file, reports to the Manager.` Line 10 becomes `- Answer only the question in the brief. Be thorough and accurate inside it, never wider; add no questions of your own. Check each fact against the thing itself (file, command output, primary web page). Never answer from memory; if you must, label it "from memory, not checked".`
- Edit 3, `rules/rules.md` "Always" list, new item 8 after item 7: `8. Briefs are narrow: the user's one question, nothing added "to be thorough". After a failure, the next brief covers only what failed; never make it bigger.`
- Size: hand count from the file as read: 3,614 (D-LOOP-16) + 61 (edit 1) + 158 (edit 3) = about 3,833 bytes, 133 over the R2 limit 3,700. The new text cannot be cut by 133 bytes without changing approved wording.
- Documentation agent proposal - needs the user's approval: raise R2 (`tests/test_lean_rules.py` line 160) from 3,700 to 3,850. Alternative: keep 3,700 and the user names 133 bytes of existing rules text to cut.
- Option A (raise R2 to 3,850) approved by the user, 2026-12-10. Applied.
- Version: plugin.json 0.3.0 to 0.3.1 (`tests/check_version_bump.py` fails a PR that changes plugin files without a higher version; no marketplace version is checked).

- Review fix approved by the user, 2026-12-11: research budget (A8, `tests/test_lean_rules.py` line 498) 1,070 to 1,210; item 8 says "the user's question(s)".

## 2026-12-11 - D-LOOP-17 four loop-gate fixes: approve, FAIL then fix, bypass wording, git commit block
- Mode: standard. Decided by: the user (the four fixes, 2026-12-11); the choices inside them are Documentation agent proposals, needing the user's approval. Can be undone: yes. Id: D-LOOP-17. Research: `docs/research/2026-12-11-lean-rules-gate-four-problems.md`. Spec: `systems/loop-enforcement.md` section "Change set 2026-12-11".
- The four fixes (user): (1) a message starting with "approve" (any case) counts as approval, as well as "1". (2) After a reviewer FAIL in standard mode, approval sends the loop back to implementation; after PASS it closes the loop. (3) The Manager never offers the bypass as a numbered option; it tells the user the phrase in plain text (rules text only). (4) The Manager's git add/commit/push was refused with the SRC message; reproduce first, fix only the confirmed cause, stop and report if it differs.
- Documentation agent proposals - need the user's approval (each with its alternative):
  - P1 Approval rule: the trimmed, lower-cased prompt starts with `approve` or `approved` and the next character is not a letter; the rest is ignored. `1` stays exact. Does not match `don't approve`, `not approved`, `I approved it`, `disapprove`, `approval`, `approver`. Cost: `approve, but don't do X` approves. Alternative: also require the rest to be empty or punctuation (that is today's rule; refuses the user's example "approve raise the cap").
  - P2 FAIL memory: `done` = 2 means "reviewer returned FAIL" (standard mode), found by the same `FINAL: FAIL` text test the gate already uses in unattended mode; approval at `review 2` goes to `implementation 0 0 0` and prints a new message FIX. Alternative: a fifth state field (more parsing, old state files invalid).
  - P3 Rules sentence (Fix 3), exact: ` Bypass is never an option: tell the user to type "lean-rules: bypass this turn".` (about 81 bytes, appended to rules.md line 21). Alternative: a shorter sentence without the phrase (the Manager would not know the phrase except from a deny message).
  - P4 Fix 4 cause rule: if confirmed, a `>` or `<` inside a quoted string no longer counts as a redirect (the quote scan protects it); `>` outside quotes still does, in git segments too. This reverses the earlier accepted gap ("`>` inside quotes still counts"). Alternative: skip Step 6 for git segments (rejected: `git log > src/out.txt` would write source unseen).
  - P5 Gate size limit: `loop-gate.sh` 11,000 to 11,400 bytes (it is 10,997 now, so no fix fits; estimate +255, about 11,252). Alternative: keep 11,000 and drop Fix 2's FIX message (reuse DONE/ADV text); still about 40 bytes over.
  - P6 rules.md cap (R2): 3,850 to 3,950 (3,832 now plus 81 is about 3,913; hand counts have been low before, D-LOOP-16). Alternative: keep 3,850 and the user names about 65 bytes of rules text to cut.
  - P7 Version: `plugin.json` 0.3.1 to 0.3.2.
- Old tests changed: E87 and E88 (WAIT to advance), E134 limit, R2 limit, R3 phrase. New: E276-E300.

- D-LOOP-17 approved by the user, 2026-12-11: Q1 A (gate limit 11,400, R2 3,950), Q2 A (prefix approve), Q3 A (quoted > and < do not redirect).
- D-LOOP-17 built 2026-12-11 by the Manager under the user's bypass and the user's explicit permission to get past gate Step 0 for this fix (the implementation agent refused a relayed permission). Fix 4 cause confirmed before the change: the exact blocked commit and `git commit -m "a > src/x.cs"` were denied, `git commit -m "plain"` passed. FIX message shortened (dropped " to build what the reviewer asked for") because the suite bans the word "ask" in gate output. Sizes: gate 11,282 (limit 11,400), rules.md 3,913 (cap 3,950). Suite: 1 of 455 fail, S5 plugin 46,240 bytes over the 46,080 cap; waiting on the user.
- S5 plugin cap raised 46,080 to 46,592 bytes (user, 2026-12-11, after D-LOOP-17 measured 46,240).

## 2026-12-13 - D-BRAIN-1 brainstorming stage between research and documentation
- Mode: standard. Decided by: the user (decisions A1-H1 below, 2026-12-13); the choices inside them are Documentation agent proposals P1-P13, needing the user's approval. Can be undone: yes. Id: D-BRAIN-1. Research: `docs/research/2026-12-13-lean-rules-brainstorm-e2-extras.md` and the 2026-12-13 research log on the loop and the superpowers skill. Spec: `systems/brainstorming.md` and `systems/loop-enforcement.md` section "Change set 2026-12-13". Roadmap: F12.
- The user's decisions (final):
  - A1 Brainstorming runs in the Manager's own chat with the user (agents cannot talk to the user).
  - B1 The gate enforces it as a stage with its own approval: research, approval, brainstorming, approval, documentation, approval, implementation, approval, reviewer.
  - C1 Design doc at `docs/design/YYYY-MM-DD-<topic>-design.md` in the project being worked on.
  - D2 Unattended: brainstorming still runs, no questions to the user; the Manager picks the approach and logs every choice here.
  - E2 Builder check kept (reuse `lean-rules:reviewer`; small changes skip it). Visual companion rewritten smaller: no server, no live clicks; the Manager writes HTML mockups the user opens; offered only when a visual helps.
  - F1 Raise the caps this needs: files (S5), bytes (S5), `rules.md` (R2), `loop-gate.sh` (E134).
  - G1 Changelog entry in `lean-rules/docs/CHANGELOG.md`.
  - H1 Own wording modelled on obra/superpowers (MIT, commit 522986d): one question at a time; ask only when the answer changes what gets built; 2-3 approaches with trade-offs and a recommendation; design shown in short chunks for confirmation; a written design doc; nothing goes to specs until the user approves the design. No text copied.
- Documentation agent proposals - need the user's approval (each with its alternative):
  - P1 Sizes in the skill: chunks of about 200 words (superpowers uses 200-300); a design is small when it fits in 150 words and touches one feature. Alternative: user names other numbers.
  - P2 "Brainstorming is done" signal: the Manager's Write or Edit of `docs/design/?*-design.md` at the project root (no sub-folder, case ignored) sets `done` = 1 (and advances at once in unattended mode). Alternatives: (a) no signal, the user's approval alone advances (then BRAIN-EARLY never fires and the gate cannot tell that nothing was saved); (b) the reviewer's stop (the reviewer is not a stage agent; it also runs in other stages).
  - P3 The builder check reads a draft in a temp folder outside the project; the final design doc is saved under `docs/design/` only after the check. Why: the first save under `docs/design/` is the gate's "done" signal, so saving earlier would let a premature `1` advance. Alternative: save to `docs/design/` first and accept that.
  - P4 At stage `brainstorming` the gate allows spawning `lean-rules:reviewer` (builder check) and `lean-rules:research` (narrow look-up, since the Manager may not read source) with no state change. Alternative: research is a backward spawn (would reset the stage and need approvals again).
  - P5 Mockups: one self-contained HTML file each (inline CSS, no scripts, no network) at `docs/design/mockups/YYYY-MM-DD-<topic>-<n>.html`; offered once; never in unattended mode; text boxes if the user cannot open files. Alternative: another folder or format.
  - P6 Version `plugin.json` 0.3.2 to 0.4.0 (new behaviour, minor). Alternative 0.3.3 (rejected: it reads as a fix; in-flight sessions change behaviour).
  - P7 Caps: S5 files 16 to 17; S5 bytes 46,592 to 55,296 (54 KiB); R2 3,950 to 4,100; E134 11,400 to 12,000; new skill limit 7,000; reviewer 1,170 to 1,400; documentation 1,196 to 1,260. Reasons and arithmetic: loop-enforcement.md "Limits and caps". Alternative: keep the bytes caps and cut the skill text (about 6,500 bytes) to fit about 46,592; the framework would lose its template or its unattended section.
  - P8 Three new gate messages, BRAIN-RUN, BRAIN-ADV, BRAIN-EARLY, exact text in loop-enforcement.md section 6. Alternative: reuse ORDER-RUN, ADV, EARLY (they name an agent, and brainstorming has none).
  - P9 Starting to brainstorm before research: research runs first (narrow, on the user's idea), the user approves it, then brainstorming starts; at a later stage the Manager offers to restart at research. Exact words in the skill and brainstorming.md "How the Manager enters it". Alternative: allow brainstorming at any stage, with the doc saved before research (rejected: B1 makes the stage order the gate's rule).
  - P10 Wording: one bullet in `agents/reviewer.md` for the builder check, the exact reviewer brief in the skill, `agents/documentation.md` line 10 reads the design doc. Alternative: no reviewer.md change, rely on the Manager's brief (the reviewer's own text says to write a report and a FINAL verdict, so it may ignore the brief).
  - P11 "four approval stops" in rules.md, `unattended.sh`, their docs and tests; plugin and marketplace descriptions also fixed from "five" to "six helper agents" and name the brainstorming step.
  - P12 No stage jump: the only way back to brainstorming is a research spawn, which resets the stage to research and needs approvals again. Alternative: a gate rule that lets the Manager move back one stage (more gate bytes, new message).
  - P13 The framework lives in a new skill file `skills/brainstorming/SKILL.md` (loaded on demand), not in rules.md; the design-doc template has seven sections (short designs use 1, 4, 5). Alternative: put the steps in rules.md (every session pays for about 4,000 more bytes; R2 would be about 8,000).
- Source of the idea: obra/superpowers `skills/brainstorming` at commit 522986dabe61efd8bee711a6ffe30df679cf6195, MIT, Copyright (c) 2025 Jesse Vincent. No file or text is copied, so the licence needs no notice in this repo; the credit line stays in the skill (H1).

## 2026-12-13 - D-LOOP-18 two approval stops, no zero autonomy, unattended per session (built with D-BRAIN-1)
- Mode: standard. Decided by: the user, in a brainstorm (design: `docs/design/2026-12-13-lean-rules-two-approval-loop-design.md`). Can be undone: yes. Id: D-LOOP-18. Built together with D-BRAIN-1 (user chose one combined change, so the gate is edited once).
- The user's decisions: (1) one combined change with D-BRAIN-1; (2) between the approvals decide and log, stop only if the answer changes the approved design or cannot be undone; (3) reviewer FAIL goes back to implementation automatically, up to 3 rounds, then stop; the final approval comes after a PASS; (4) `unattended on` / `unattended off`, per session, anywhere in a message; `run unattended` retired. The "Zero autonomy" rule is removed.
- Loop: Research → Brainstorming → approval → Documentation → Implementation → Final Pass/Fail → approval. Research, documentation and implementation advance on their agent's stop, in both modes.
- The user approved D-BRAIN-1 P1-P13 on 2026-12-13 ("1"). Changes to them by D-LOOP-18: research is no longer approved, so BRAIN-ADV fires only for old state files at `research 1`; BRAIN-EARLY and EARLY are dropped (Manager's call: an early "1" is usually an answer to a numbered question, so it is silent); "four approval stops" became "two".
- Manager's calls (built, need no new approval unless the user objects): fail rounds are an optional 5th state field (1-3), written only when not 0, so 4-field state files stay valid; at `review 2` every spawn except the tester is denied (ORDER-WAIT) so the Manager cannot start a 4th round without the user; the final approval keeps unattended mode on (it is per session).
- Caps measured after the build, above the D-BRAIN-1 P7 numbers because the combined change adds more text (F1 approved raising them): `rules.md` 4,374 bytes, R2 limit 4,400 (was 4,100 proposed); `loop-gate.sh` 12,490 bytes, E134 limit 12,600 (was 12,000 proposed). S5 17 files, 53,664 bytes (limit 55,296), skill 5,225 (limit 7,000), reviewer 1,377 (1,400), documentation 1,239 (1,260).
- Built by the Manager directly: the lean-rules plugin was disabled in this session (its agents unavailable, its hooks not running), which is also why the gate script could be read. No bypass phrase was used. Gap: the builder check for this design was skipped (no reviewer agent); live checks LC18-LC21 not run.
- Review 2026-12-13 (independent reviewer, FINAL: PASS, 4 findings). Manager's calls: fixed (1) the reviewer verdict is the last `FINAL:` in the stop payload, so a PASS report quoting "FINAL: FAIL" no longer starts a fix round (E364); (2) NONLEAN names `lean-rules:research` at brainstorming (E365); (3) at `review 2` a research spawn is allowed and restarts the loop, so the user can drop the work (E366). Not fixed, known gap (4): any Write or Edit of a root `docs/design/*-design.md` at brainstorming counts as done, even an older topic's doc or a Write the user then refuses. Gate 12,546 bytes. Suite: RESULT: PASS (516 cases).

## 2026-12-18 - D-MODE-1 session mode question replaces the typed phrases (design)
Mode: unattended (user typed "unattended on"). Decided by: the Manager. Design: docs/design/2026-12-18-lean-rules-session-mode-question-design.md.
- Ask in chat, hook reads the reply (approach A). Rejected: AskUserQuestion buttons (missing in cloud, `-p`, SDK, VS Code panel), keeping the phrases.
- Question on the first user prompt of each session; 4 numbered rows (here/away x loop/no loop) or own words; marker line "lean-rules mode:".
- Answer = next user prompt under 300 characters that does not look like an agent hand-back or notification. Defaults until answered: attended, loop on.
- Mid-session change: the user asks in any words, the Manager asks the question again; only the named half changes.
- Loop off lifts every gate check except state-file protection; git-guard stays on.
- Removed: "unattended on", "unattended off", "lean-rules: bypass this turn". Approvals unchanged. house-rules untouched.
- Old 4-field state files reset to defaults with the question pending.
- Why: the user asked not to remember phrases; and on 2026-12-18 a subagent report quoting "unattended off" switched unattended mode off (the hook read agent text as a user prompt).
- 2026-12-18: the user approved the design (answered 1).
- Built 2026-12-30 (version 0.5.0). Builder's calls (design section 6), by the Manager: mode in a separate file `<session>.m` so the 4/5-field state line and its 500 tests stay as they are; field 4 reused as "loop off"; all mode logic in loop-gate.sh (hooks of one event run in parallel, so one writer); Stop hook reads `last_assistant_message`, else the transcript's last assistant line; a prompt that answers the mode is not also an approval; with the loop off, approvals and WAIT are skipped. Caps raised: gate 13,700 (13,662), R2 5,200 (5,180: the question must be in the rules so the Manager can re-ask after a compact), S5 56,320. The test check "output holds ask" now looks for an ask permission decision, because the new messages say "ask the user".
- Built by the Manager directly: the resumed session had no lean-rules agents or hooks, so the loop could not run. No documentation, implementation or reviewer agent saw this change.
- Cap reasons (the reviewer asked): gate 12,600 to 13,700 because the mode logic (parser, mode file, end mode, two messages) added about 1,100 bytes and moving it out of loop-gate.sh would give two scripts writing one state file; S5 to 56,320 because of that growth (unattended.sh, 1,028 bytes, was removed).

## 2026-12-30 - D-MODE-1 review round 1 (reviewer FINAL: FAIL, report docs/reviews/2026-12-30-lean-rules-mode-question.md)
Mode: the user chose option 1 ("fix the findings, use defaults when nobody answers"). Decided by: the user (fix all; defaults when nobody answers), the Manager (how).
- Manager's calls: one number 1-4 found among a short reply's digits decides; fixed phrase lists with negations checked first (not a grammar; a reply nothing matches is reported as unclear, defaults kept); prompts starting with `<` ignored; scheduling tools denied until the mode is answered; full question line required for the marker; SessionStart resets the mode on startup, resume and clear (design 5.1), not on compact.
- Manager's call, from the user's "use defaults when nobody answers": the Manager ends its reply with the question and does the request meanwhile with the default (attended, loop on) instead of waiting. This changes design 5.1 ("then wait"): waiting would stop `claude -p` and scheduled runs forever; working under the default is today's safe behaviour, so starting early loses nothing.
- Caps: gate 13,700 to 15,000 (14,870; the round-1 parser, scheduling gate and start mode); S5 to 57,344 for the same growth. rules.md stays under 5,200 (5,173).
- Known gap kept: the Manager could schedule a prompt while the mode is answered, then ask again; the rules forbid it ("Never schedule a prompt while it waits"); closing it in the gate would block every schedule.
