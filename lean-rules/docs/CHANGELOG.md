# Changelog

## 2026-12-30 (mode question, review round 1 fixes, still 0.5.0 on this branch)

- Fixed (reviewer FINAL: FAIL, docs/reviews/2026-12-30-lean-rules-mode-question.md): negated replies were read backwards ("no, I'm not away" set unattended; "turn off the loop" kept it on); numbers inside a reply ("option 4") were missed; messages starting with `<` (webhooks, wake-ups) could answer; the Manager could schedule its own answer (scheduling tools now denied while the question waits); any line starting "lean-rules mode:" re-opened the question (now only the full question line, bold/quote/indent allowed); resumed sessions were not asked (new `start` mode on SessionStart); runs with nobody there stopped at the question (the Manager now ends its reply with the question and works with the default meanwhile). Unclear replies are reported as unclear. Stale docs fixed: landing, spec-rules-text, unattended-mode. Tests E430-E460. Caps: gate 15,000, S5 57,344 bytes. Suite: RESULT: PASS (565 cases).

## 2026-12-30 (session mode question, D-MODE-1, version 0.5.0)

- Added: the mode question. On the first prompt of a session the loop gate tells the Manager to ask "lean-rules mode: how should this session run?" (1 here + loop, 2 away + loop, 3 here + no loop, 4 away + no loop, or own words). A new `end` mode of `scripts/loop-gate.sh` on the Stop event sees the question (a line starting "lean-rules mode:", from `last_assistant_message` or the transcript) and marks the answer pending; the next user prompt under 300 characters that is not an agent hand-back or notification sets the mode. Mid-session change: the Manager asks again; only the named half changes. Mode file `<session>.m` beside the state file (0 not asked, 1 first answer pending, 2 answered, 3 change pending). Tests E400-E426.
- Changed: state field 4 is now "loop off" for the session (was the per-turn bypass); loop off lifts every gate check except the state-file protection. SRC and EXEC messages say to ask about the loop instead of naming a phrase. Approvals with the loop off do nothing. `rules/rules.md` new "Session mode" section; approval wording now "1 or a reply starting approve". Caps: gate 12,600 to 13,700 (13,662), R2 4,700 to 5,200 (5,180), S5 16 files / 56,320 bytes. Suite: RESULT: PASS (534 cases).
- Removed: `scripts/unattended.sh`; the phrases `unattended on`, `unattended off` and `lean-rules: bypass this turn`. Old state files without a mode file reset to attended + loop on and the question is asked.
- Why: the user should not have to remember phrases, and on 2026-12-18 a subagent report quoting "unattended off" switched unattended mode off.

## 2026-12-17 (never credit Claude, version 0.4.1)

- Added: `rules/rules.md` rule 9 (credit only the git user who commits; never Claude). `scripts/git-guard.sh` blocks a `git commit` or `gh` command whose text credits Claude (Co-Authored-By Claude, noreply@anthropic.com, "Generated with Claude Code", a claude.ai session link) and a new, renamed or pushed branch named `claude/...`. Not checked: a message read from a file (`git commit -F file`). Tests G101-G116; R2 cap 4,400 to 4,700. `plugin.json` 0.4.1. Suite: RESULT: PASS (522 cases).

## 2026-12-13 (brainstorming stage and two approval stops, D-BRAIN-1 + D-LOOP-18, built, version 0.4.0)
- Added: `skills/brainstorming/SKILL.md` (the Manager brainstorms with the user in chat; design doc in `docs/design/`; builder check by the reviewer; HTML mockups, no server). Tests B1-B6, A10, E302-E363, U12, U13.
- Changed: `scripts/loop-gate.sh` (stage `brainstorming`; saving `docs/design/<name>-design.md` ends it; research, documentation and implementation advance on their agent's stop; reviewer FAIL goes back to implementation up to 3 times, then waits for the user; only the design and the end need approval; `unattended on`/`unattended off` per session; EARLY dropped). `scripts/unattended.sh` (new phrases), `rules/rules.md` (new loop, "Zero autonomy" removed, unattended per session), `agents/reviewer.md`, `agents/documentation.md`, `plugin.json` 0.4.0, marketplace description, README, landing, unattended-mode. Suite: RESULT: PASS (513 cases).
- Removed: the `run unattended` trigger; approval stops after research and after documentation.

## 2026-12-13 (brainstorming stage, D-BRAIN-1, specified)
- Added: `systems/brainstorming.md` (new stage `brainstorming` between research and documentation: the Manager brainstorms with the user in chat, one question at a time, 2-3 approaches with a recommendation, design in short chunks, a design doc in `docs/design/` the user approves; a fresh `lean-rules:reviewer` reads the draft as the builder check; HTML mockups the user opens, no server; unattended mode brainstorms with no questions and logs every choice; the exact text of the new skill `skills/brainstorming/SKILL.md`). Idea from obra/superpowers (MIT, commit 522986d), own wording.
- Changed: `systems/loop-enforcement.md` section "Change set 2026-12-13" (stage table and state regex with `brainstorming`; the gate sets `done` when the Manager saves `docs/design/<name>-design.md`; reviewer and research spawns allowed at the stage; messages BRAIN-RUN, BRAIN-ADV, BRAIN-EARLY; rules.md lines 20, 21, 24; reviewer and documentation agent wording; caps S5 17 files and 55,296 bytes, R2 4,100, E134 12,000; tests E301-E346, B1-B6, A10, LC18-LC21; version 0.4.0). `roadmap.md` F12 (0%), `decisions-log.md` D-BRAIN-1 (proposals P1-P13 await the user's approval). The gate, tests, skill and agent files are not built or changed yet. `lean-rules/docs/`.

## 2026-12-11 (loop-gate fixes, D-LOOP-17 built)
- Changed: approval accepts a reply starting with "approve"/"approved"; after a reviewer FAIL, approval goes back to implementation (new FIX message, done=2); quoted `>` and `<` no longer count as redirects (git commit messages with an email address were refused); rules.md says bypass is never a numbered option. Limits: gate 11,400, R2 3,950. Tests E87, E88 changed; E276-E300 added. `plugin.json` 0.3.2. `lean-rules/`.

## 2026-12-10 (research briefs stay narrow, D-SCOPE-1, specified)
- Changed: research briefs stay narrow (D-SCOPE-1). `rules.md` research line and new Always item 8; `agents/research.md` lines 3 and 10; R2 limit 3,850; research budget (A8) 1,210; `plugin.json` 0.3.1. `lean-rules/`.

## 2026-12-10 (loop enforcement, D-LOOP-14 built)
- Added: `agents/tester.md` (Haiku; Read, Bash; 1,493 bytes); gate Step 0 (d) git-segment rule, quote-aware cutting (one `awk`, PARSE deny), project-code rule (RUN set, relative paths, version exemption, EXEC deny), tester spawn at every stage. `rules.md` gets the tester lines (3,614 bytes; the limit is 3,600). `plugin.json` 0.3.0.
- Changed: limits (gate 11,000 bytes, plugin 16 files and 46,080 bytes). Tests: E41 and E42 deny EXEC, E181 and E183 deny, E185-E275 and A9 added, S5, S7, R2, R3, A1, A3, A4, A8, E134 changed. `lean-rules/`.

## 2026-12-10 (loop enforcement, four approved changes specified: D-LOOP-14)
- Changed: `systems/loop-enforcement.md`: (1) Step 0 (d) git exemption now needs no non-git segment naming `.claude/` (E184 denies; E185-E192); (2) new section "Quote-aware cutting" (separators inside quotes do not cut; backslash, `$(` and backtick, unclosed-quote doubt, PARSE deny for the Manager; E193-E224); (3) new section "Running project code: the tester" (RUN set, relative-path rule, version exemption, EXEC deny, the Manager's job-line and exit-check procedure, Sonnet rerun; E41 and E42 now deny; E225-E275; tester allowed at every stage); (4) limits: gate 10,000 bytes, plugin 16 files, byte arithmetic (estimates; S5 byte cap 44,032 proposed). Tests E1-E275 (were E1-E184); live checks LC15-LC17; Unverified U12, U13.
- Added: `agents.md` section tester.md (exact text, Haiku, tools Read and Bash, budget 1,550 bytes proposed, A9); rules text lines for the tester in `spec-rules-text.md` (about 3,533 bytes, limit 3,600). Updated `landing.md` budget table, `roadmap.md` (F5 33, F11 16), `tests-and-ci.md`, `rules-injection.md`, `unattended-mode.md`, `handoff.md`, `decisions-log.md` (D-LOOP-14 with proposals P1-P12 and questions Q1-Q2). The gate script, tests and `agents/tester.md` are not built or changed yet. `lean-rules/docs/`.

## 2026-12-10 (loop enforcement, brace rule corrected, option B)
- Changed: `systems/loop-enforcement.md` Step 0: new check (d), run on the whole Bash/PowerShell command before it is split: `.claude/` followed later by `{` is a STATE hit unless the command's first word is `git`; `{` removed from (c) (the segment split at `{`/`}` made it dead). The sentence claiming (c) catches braces is gone. Tests: E181 now denies, E183 (false positive) and E182, E184 (git, allowed) added, so E1-E184 (also `roadmap.md`, `tests-and-ci.md`). Script limit 9,400 to 9,500 bytes (D-LOOP-12) in the spec (Files, Limits, criterion 1, E134) and `landing.md`. Known gaps and false positives updated. The gate script and tests are not changed yet. `lean-rules/docs/`.

## 2026-12-10 (loop enforcement, reviewer round 2 decisions)
- Changed: `systems/loop-enforcement.md` Step 0 (c) also tests `{` (brace expansion, round 2 finding A); tests E178-E181 added, so E1-E177 became E1-E181 in the spec, `roadmap.md` F11 and `tests-and-ci.md`. Fixed the duplicated `Glob pattern` sentence in Known gaps and the speed table in `tests-and-ci.md`. The user accepted LC11, the unrun live checks, the 7 older suite failures, round-1 MEDIUM/LOW findings and round-2 findings C and D (`decisions-log.md`). The gate script and tests are not changed yet. `lean-rules/docs/`.

## 2026-12-08 (loop enforcement, reviewer round 1 fixes built)
- Changed: `scripts/loop-gate.sh` (9,372 bytes, limit 9,400) follows the approved spec: Step 0 also runs on `.claude` and `loop-g`, shell conditions (a)/(b)/(c) as narrowed; path normalising maps `/c/x` to `c:/x` and compares case-insensitively (lower-case only when the typed compare fails). `tests/test_lean_rules.py`: E134 limit 9,400; E142-E177 added (Windows-only cases print `NOT RUN` elsewhere). Plugin 15 files, 40,425 bytes. Suite: only the 7 known failures (R1, U11, GS, GS2, H11, A8, C4) plus E133 speed, which sits at the 100 ms limit and passes on some runs. Proposals marked approved in `decisions-log.md`. Reviewer round 2 not run.

## 2026-12-08 (loop enforcement, step 0 narrowed, size limit decided)
- Changed: `systems/loop-enforcement.md` Step 0 shell rule is narrower (user: fewer false positives): (b) is now `.claude` with `lean-rules-s`; (c) is one word with `.claude/` whose next path component holds `* ? [ $` and is followed by `/`. Six commands (`cat $HOME/.claude/settings.json`, `ls ~/.claude/*`, `find .claude -name "*.md"`, ...) now pass; added tests E167-E177 (pass E167-E172, deny E173-E177); new known gaps listed. Size limit of `loop-gate.sh` raised 9,000 to 9,400 (D-LOOP-11, option A) in the spec and `landing.md`. Drive mapping and lazy lower-casing approved. Roadmap and tests-and-ci say E1-E177. Logged in `decisions-log.md`. The gate script is not changed yet.

## 2026-12-08 (loop enforcement, reviewer round 1 fixes specified)
- Changed: `systems/loop-enforcement.md` fixes the Reviewer's three HIGH findings (user chose to fix them): step 0 now also denies shell commands with `.claude` plus `lean-rules`, a glob character or `$`, and any `loop-g` name; path normalising maps `/c/...` to `C:/...` and compares paths and the project root case-insensitively. Added tests E142-E166 (groups N, O). The gate script is not changed yet; the fixes need about +200 bytes, so the size limit waits for the user's answer to D-LOOP-11 (`decisions-log.md`). Roadmap and tests-and-ci now say E1-E166.

## 2026-12-08 (loop enforcement, live checks 8-14)
- Checked: live checks LC8-LC14 run (Windows, CLI 2.1.337, `claude -p --plugin-dir`, other plugins off). LC8-LC10 and LC12-LC14 pass; LC11 found `/clear` gives a new session id, so the loop restarts at research. U1-U9 marked in `systems/loop-enforcement.md`; results in `systems/tests-and-ci.md`.

## 2026-12-08 (loop enforcement, step 5 built)
- Changed: `scripts/loop-gate.sh` now follows Bash/PowerShell step 5: `set-content sc add-content out-file new-item` take one target (word after `-path`/`-filepath`/`-literalpath`, else first non-option word; `-append`/`-noclobber` do not exempt). 8,984 bytes (was 8,979; trimmed spaces after `;` outside quotes, `[ "$s" ] || continue`, the five PowerShell writers from the WRITE list, shorter internal function names and `$mode` to `$md`; no behaviour change). Tests: E138-E141 added; E55 passes. `python lean-rules/tests/test_lean_rules.py`: 7 failures (R1, U11, GS, GS2, H11, A8, C4), all known and outside the gate.

## 2026-12-08 (loop enforcement, E55 resolved)
- Changed: `systems/loop-enforcement.md` Bash and PowerShell step 5: PowerShell writers take one write target as git-guard check G does (user chose option B). Added tests E138-E141; removed the open-contradiction note. Logged in `decisions-log.md`.

## 2026-12-08 (loop enforcement built, steps 1-2)
- Added: `scripts/loop-gate.sh` (8,979 bytes; modes `pre`, `prompt`, `stop`; POSIX `sh`, no `jq`, no Python), its `hooks.json` entries (UserPromptSubmit second handler, a third PreToolUse group, SubagentStop; 1,149 bytes, no `onFailure`), one sentence in `rules/rules.md` (3,168 bytes), plugin version 0.1.0 to 0.2.0. Tests: S2, S3, S5, S7, R2, R3 updated; E1 to E137 added to `tests/test_lean_rules.py`: 136 of 137 pass, E55 contradicts step 5 of the spec and is reported, not changed. Live checks 8-14 and the Reviewer not done. Docs updated: loop-enforcement, roadmap F11 (40%), tests-and-ci, landing, unattended-mode, spec-rules-text, rules-injection, handoff.

## 2026-12-08 (loop enforcement approved)
- Changed: the user approved the loop-enforcement spec (Q1 to Q7); `helper` is refused at every stage (Q6). `systems/loop-enforcement.md` spawn rule 2, message HELPER and test E74 updated; `open-questions.md` has none open.

## 2026-12-08 (loop enforcement spec)
- Added: `systems/loop-enforcement.md` (F11): a hook gate that stops the Manager reading or editing source itself, enforces the loop order and the user's approvals, with a bypass phrase; roadmap F11 at 0%. Decision 6 reversed and proposals D-LOOP-1 to D-LOOP-10 in `decisions-log.md`; open questions in `open-questions.md`. Docs only; no code changed. `lean-rules/docs/`.
## 2026-12-08 (never ask)
- Changed (0.2.0): git-guard never asks the user; every risky command is denied, in every mode, and the message names a safe way to do the job. Heredoc bodies are data (unless a shell reads them); Claude's scratchpad folder is free to overwrite. Rule 3 says never make the user approve a command they cannot read at a glance. `rules.md` budget 3,100 bytes; `git-guard.sh` 10,248 bytes (budget 10,500). Tests G95 to G100; 162 cases pass. `lean-rules/plugins/lean-rules/`, `lean-rules/docs/`.

## 2026-12-08 (readme)
- Added: `lean-rules/README.md`: the three slash commands (`/lean-rules:coding-standards`, `/lean-rules:living-docs`, `/lean-rules:visual-check`), the five agents, the two trigger phrases, the hooks, modes, git-guard, install and status. Command list read from a real session; token costs from `claude plugin details`.

## 2026-12-08 (accepted as a safety net)
- Changed: the user accepted git-guard as a safety net with the listed gaps (Reviewer round 3 was Final Fail; findings fixed); install check from a local marketplace passes (0.1.0, 3 skills, 5 agents, 4 hooks). `lean-rules/docs/decisions-log.md`.

## 2026-12-08 (reviewer round 3)
- Fixed: a command after `if`, `then`, `do` or `else` is now checked (it ran silently before); an absolute-path delete after an unfollowable `cd` no longer asks. `git-guard.sh` 8,503 bytes (limit 8,600); tests G88 to G94; 156 cases pass. `lean-rules/plugins/lean-rules/scripts/git-guard.sh`, `lean-rules/docs/`.

## 2026-12-08 (reviewer round 2)
- Fixed: `cd` is followed only when its target is an existing folder and the line has no subshell, pipe or backtick; otherwise later relative deletes, overwrites and commits ask (CD-UNKNOWN). `git-guard.sh` 8,422 bytes (limit 8,600); tests G79 to G87; 149 cases pass. `lean-rules/plugins/lean-rules/scripts/git-guard.sh`, `lean-rules/docs/`.

## 2026-12-08 (reviewer model)
- Changed: the reviewer agent defaults to `sonnet` (was `opus`); Opus on request or when the Manager judges the review needs it; reviewer.md 1,170 bytes; decision 13 reversed in decisions-log.md. `lean-rules/plugins/lean-rules/agents/reviewer.md`, `lean-rules/docs/`.

## 2026-12-08 (reviewer round 1)
- Fixed: git-guard now asks for a quoted name with a space, follows a leading `cd`, and reads the last command in a quoted `sh -c` string; script 8,110 bytes (limit 8,400); tests G74 to G78, 140 cases pass. `lean-rules/plugins/lean-rules/scripts/git-guard.sh`, `lean-rules/docs/`.

## 2026-12-08 (review)
- Changed: F9 is 100 (CI green on 2df8bd2). Reviewer verdict Final Fail on git-guard gaps: quoted filename with a space, leading `cd`, `sh -c` with two commands; recorded in `learnings.md`. `lean-rules/docs/`.

## 2026-12-08 (live check 7 passes)
- Changed: live check 7 now passes; status lines in `systems/*.md` copy the roadmap; roadmap cites 135 cases. `lean-rules/docs/`.

## 2026-12-08 (live check 7)
- Changed: git-guard runs on every Bash/PowerShell call (no `if`; ~14 ms each) after live check 7 failed; departures 1–3 recorded; S3 now checks for no `if`; hooks.json budget 1,200 bytes, plugin budget 30,626. `lean-rules/docs/`.

## 2026-12-08 (build)
- Added: the lean-rules plugin (14 files, 36,148 bytes), `lean-rules/tests/test_lean_rules.py` (134 cases, all pass), the marketplace entry and the verify.yml step. Live check 7 failed (`Bash(*>*)` did not start git-guard for a plain redirect); not fixed, awaiting a decision. `lean-rules/plugins/lean-rules/`, `lean-rules/tests/`, `.claude-plugin/marketplace.json`, `.github/workflows/verify.yml`.

## 2026-12-08
- Added: full documentation for lean-rules before any build: landing, roadmap, ten system specs, rules text (2,995 bytes), learnings, decisions log, handoff, open questions. `lean-rules/docs/`.
- Changed: trimmed all docs for speed and token cost; shipped text of the agents and coding-standards skill tightened (rules kept). `lean-rules/docs/`.
- Changed: Documentation gate answers recorded (decisions-log.md); open questions cleared. git-guard now also asks before overwriting or moving onto an uncommitted file (redirects, `mv`, `cp`, `tee`, PowerShell writers), tests G49–G73, live check 7; budget 36,626 bytes. D-DOC-14 proposed. `lean-rules/docs/`.

## 2026-12-08 (moved from docs/5-today/Today.md, D-LOOP-15)
- 2026-12-08 (lean-rules loop enforcement, build plan reviewed): reviewer found 9 problems, 8 applied (the 9th, lean-rules agents unavailable, is out of date since the session restart); page `docs/plans/lean-rules-loop-enforcement-build.html` published; waiting on "Build plan approved: lean-rules loop enforcement".
- 2026-12-08 (lean-rules loop enforcement, design approved): aj answered 1A 2A 3A 4A 5A 7A and, for 6, refused the `helper` agent at every stage; spec and lean-rules decisions log updated; issues #690 to #694 opened; build plan page waits on aj.
- 2026-12-08 (lean-rules loop enforcement, documentation step): spec `lean-rules/docs/systems/loop-enforcement.md` written and pushed on `ajsagent/bold-allen-ofz02k`, with proposals D-LOOP-1 to D-LOOP-10 and open questions Q1 to Q7; an earlier 301-line draft from the first account was replaced in a merge (kept in history at `7676649`). Waiting on aj's answers on `docs/plans/lean-rules-loop-enforcement.html`.
- 2026-12-08: lean-rules loop enforcement: aj chose 1a 2a 4a 5a and, for 3, a numbered pick or a bare "approved"; the documentation agent was started; the handoff is rewritten for aj's other account because this account is near its usage limit.
- 2026-12-08: lean-rules loop enforcement: live test CONFIRMED for one run (`docs/research/lean-rules-agent-id-live-test-2026-12-08.md`): main-thread PreToolUse payloads carry no `agent_id`, the subagent's carry `agent_id` and `agent_type`; `--allowedTools "Read Agent"` did not stop a read-only Bash call in the nested run; waiting on aj's five design choices.
- 2026-12-08: lean-rules loop enforcement: the reviewer fact-checked the research (`docs/research/lean-rules-loop-enforcement-2026-12-08-review.md`): 5 of 7 claims verified, 1 partly wrong (meta-file path), main-thread `agent_id` still unproven, 8 design holes listed; the live test was refused by the session's safety check; waiting on aj's choice of how to test.
- 2026-12-08: lean-rules loop enforcement: Research step done (`docs/research/lean-rules-loop-enforcement-2026-12-08.md`); today nothing enforces the Iteration Loop, only advice text (decision 6 in `lean-rules/docs/decisions-log.md`); waiting on aj's answers to five numbered choices before the Documentation step.
