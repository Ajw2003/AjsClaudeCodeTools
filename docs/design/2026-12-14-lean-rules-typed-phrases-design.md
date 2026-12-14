# Design: lean-rules typed phrases
Date: 2026-12-14. Mode: unattended (switched off by accident at the builder check, so the user approves this design). Size: full.

A "phrase" here is a wording the user types that changes what lean-rules does.

## 1 Intent
lean-rules (0.4.0, to become 0.5.0) accepts more normal wordings for bypass, unattended on/off and approval, and a bypass can last a whole session.
Success: every wording in section 5 works when the user types it; ordinary sentences and agent reports do not.
User's words: "accept any normal usage of words like bypass this turn, or bypass this session"; "unattended mode on, unattended on, and off for the inverse of each"; "approved, approve, 1, I approve, changes approved, yes approved, move on to the next, and any other version of an apparent approval the user answering a yes or telling you to move on should count".

## 2 Goals, non-goals, anti-goals
Goals: wider phrases; a session bypass; a way to end it.
Non-goals: Duet `<wake>` wrapped prompts (lean-rules/docs/systems/duet-envelope.md); git-guard; updating the installed plugin on this PC.
Anti-goals: a mode or approval switched by text the user did not type; "don't bypass this turn" switching bypass on.

## 3 Constraints
- Docs: lean-rules/docs/systems/loop-enforcement.md and unattended-mode.md. Research: docs/research/2026-12-14-lean-rules-typed-phrases.md.
- Bypass never opens state protection (D-LOOP-4).
- Seen twice on 2026-12-14: an agent report that contained the off phrase switched unattended mode off.
- Scripts are POSIX sh, no python, no jq. Tests: lean-rules/tests/test_lean_rules.py.
- D-LOOP-17: a message starting with "approve" or "approved" is an approval. Stays.

## 4 Approaches
A. Fixed word lists matched by the hook. Gains: predictable, testable, the model cannot approve itself. Costs: a wording not on the list does not count.
B. The model judges whether a message is an approval. Gains: any wording. Costs: the model would approve its own stages.
Recommended: A, because B removes the protection.

## 5 Decided
All are the Manager's calls unless tagged (user).

Matching: any case; extra spaces allowed; trailing `.` or `!` allowed.

### Text the user did not type
A prompt that starts (after spaces) with one of these is ignored by both scripts: no approval, no mode change, no bypass set or cleared, nothing printed.
`Another Claude session sent a message`, `<agent-message`, `<task-notification`, `<cross-session-message`, `<side-sessions-event`, `<ci-monitor-event`, `<system-reminder`, `<scheduled-task`, `[SYSTEM NOTIFICATION`, `[Subagent hand-back]`, `[Cross-session`, `Stop hook feedback`.
The builder must capture a real agent-report payload and confirm it starts with a listed text.
Accepted risk: a scheduled or looped prompt written as plain text cannot be told apart from typing.

### Where bypass and unattended phrases count
Only at the START or the END of the whole message, never in the middle, so pasted text in the middle does nothing.
- At the start: only these words may come before it: please, ok, okay, yes, and, then, also, can you. After it: end of message, `. ! ; ,`, a new line, or the word please.
- At the end: before it is the start of the message, a new line, or `. ! ; : ,` (then the same filler words). After it: only `.`, `!`, or please.
- So `don't bypass this turn`, `what does "unattended on" do?` and a quoted phrase do nothing.
- Lines inside ``` fences and lines starting with `>` are not searched.

### Unattended (user)
`unattended on`, `unattended mode on`, `unattended off`, `unattended mode off`, `turn on unattended mode`, `turn off unattended mode`, `turn unattended mode on`, `turn unattended mode off`. If a message has both, off wins.

### Bypass (turn and session: user)
Optional `lean-rules` or `lean-rules:`, then `bypass`, then optional `the gate`, `the loop`, `the rules` or `lean-rules`, then optional `for`, then `this turn`, `this session` or `the session`. Also `session bypass on`. The bare word `bypass` does nothing (as today).
- Turn bypass: state field 4 = 1. Cleared by the next message the user types (not by an agent report).
- Session bypass: state field 4 = 2. Survives every message, stage change, loop completion and unattended switch. Ends with `bypass off`, `bypass session off` or `session bypass off` (optional lean-rules prefix), or with the session. `bypass off` clears both kinds.
- State is stored per session id, so /clear, compact and resume keep it only if the id stays the same (not verified). No reset at SessionStart.
- A turn phrase while session bypass is on leaves it at 2.
- Both kinds skip the same checks as today's bypass. State protection and git-guard stay.
- The hook says which kind is on, and for a session bypass how to end it.

### Approval
- Unchanged: `1`, `option 1`, `1.`, `1)`, and any message starting with approve or approved.
- New, only when the WHOLE message is made of one or more of these, separated by spaces, commas, periods, `!` or `and`: yes, yeah, yep, yup, sure, ok, okay, i approve, i approved, approve, approved, changes approved, design approved, plan approved, looks good, sounds good, lgtm, confirmed, agreed, go, go ahead, go for it, do it, proceed, continue, ship it, move on, move on to the next, move on to the next one, move on to the next step, move on to the next stage, next, next step, next stage. (user: "yes" and "move on" count)
- Words allowed beside at least one of those: please, thanks, thank you, lets, let's, you can, now, it, that.
- Anything else in the message means no approval: `yes but change X`, `no`, `not approved`, `ok?`.
- A mode phrase in the same message does not make it an approval; only the unchanged starts-with-approve rule does.
- Any of these counts while a stage is waiting, even if the user meant it for another question.
- The new forms print nothing when no approval is waiting.

### Other
Version 0.5.0. rules.md, README, specs, changelog, roadmap and decisions log updated; the README version and test count corrected. A size or speed limit may be raised by the smallest step needed, and logged.

## 6 Left to the builder
Where the shared matching code lives, message wording in the existing style, test case numbers.

## 7 Builder check
The reviewer asked 7 questions; all were Minor or Answered, and section 5 holds the answers: (1) mixed messages, (2) pasted text, (3) bare "bypass", (4) "yes" while waiting, (5) other non-typed sources, (6) the start-of-prompt rule, (7) /clear and resume.
