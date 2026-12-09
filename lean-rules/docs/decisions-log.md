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
