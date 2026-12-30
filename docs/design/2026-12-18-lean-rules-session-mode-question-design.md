# Design: session-mode-question
Date: 2026-12-18. Mode: unattended (user typed "unattended on"; the hook later switched it off by mistake, see 3c). Size: full. Decisions logged: lean-rules/docs/decisions-log.md D-MODE-1.

## 1 Intent
Replace lean-rules' typed magic phrases ("unattended on", "unattended off", "lean-rules: bypass this turn") with a question the Manager asks the user at the start of each session: (a) unattended or not? (b) run the Iteration Loop or not? The user answers in their own words or with a number. Why now: the user has to remember exact phrases, and the phrase matching misfires (2026-12-18: a subagent's report quoted "unattended off" and the hook switched unattended mode off; the user never typed it). Success: no lean-rules phrase needs remembering; a session's mode is set only by the user's own answer; text quoted in agent reports never changes the mode.

## 2 Goals, non-goals, anti-goals
Goals: one mode question per session, asked before any work; free-form or numbered answers; a way to change mode mid-session without a magic phrase; remove the bypass phrase and the unattended phrases.
Non-goals: approvals ("1" / "approve...") stay as they are. The house-rules plugin's own `unattended on|off` stays as it is. git-guard unchanged.
Anti-goals: the Manager able to set its own mode; an agent report or notification able to set the mode; nagging (asking more than once per session unless the user wants a change); a less safe default than today.

## 3 Constraints
a. Hooks cannot ask a question themselves; SessionStart cannot block (research log research-lean-rules-modes.md section 5).
b. AskUserQuestion is missing in cloud sessions, `-p`, Agent SDK, VS Code panel, GitHub Actions (research-askuserquestion-hook.md, item 2). So the question is asked in chat.
c. UserPromptSubmit fires for subagent hand-backs and messages from other sessions, not only typed prompts (research-askuserquestion-hook.md item 3). Seen live this session.
d. The Manager may not write the state file (loop-enforcement.md:346-352). Only hooks write state.
e. State file today: `<stage> <done> <unattended> <bypass>` per session (loop-enforcement.md:310-315).
f. Hook script and rules size caps exist (gate, R2, S5; decisions-log D-LOOP-17/18).

## 4 Approaches
A. Chat question, hook reads the reply. The first prompt of a session makes the UserPromptSubmit hook mark the question as pending and tell the Manager to ask it. The user's next prompt is read as the answer. Gains: works on every surface; no new Claude Code feature. Costs: parsing free text; agent hand-backs could arrive while pending (handled by 5.6).
B. AskUserQuestion buttons, a hook records the pick. Gains: clickable, no parsing. Costs: missing on cloud and `-p` (where this user often works); PostToolUse payload for it is unconfirmed.
C. Keep the phrases, add the question as a reminder. Gains: smallest. Costs: the user still has to remember phrases; the misfire stays. Fails the request.
Recommended: A, because it is the only one that works on every surface the user uses and removes the phrases.

## 5 Decided
1. When asked (Manager's call): on the first user prompt of a session (startup, resume, clear). The hook injects: "Before anything else, ask the lean-rules mode question, then wait." The Manager asks it, then does nothing else that turn. The first prompt's task is kept and done after the answer.
2. The question (Manager's call), shown in chat:
   "Before I start: how should this session run?
    1 I'm here, run the loop (default)
    2 I'm away (unattended), run the loop
    3 I'm here, no loop
    4 I'm away (unattended), no loop
    Or say it in your own words."
   Header line starts with the exact marker "lean-rules mode:" so the hook can tell the question was asked.
3. Answer parsing (Manager's call): only the first user prompt after the question was asked, and only if it is short (under 300 characters). A number 1-4 picks that row. Otherwise words: "away", "unattended", "not here", "leave it", "walk away" → unattended; "here", "attended", "watching" → attended. "no loop", "skip the loop", "without the loop", "loop off", "don't run the loop" → loop off; "loop", "run the loop", "loop on" → loop on. A missing half takes the default (attended / loop on). If nothing matches, defaults are recorded. Either way the hook tells the Manager what was recorded, and the Manager says it back in one line.
4. Mid-session change (Manager's call): the user asks in any words ("go unattended", "turn the loop off"). The rules tell the Manager: when the user asks to change how the session runs, ask the mode question again (with the marker). The Stop hook sees the marker in the Manager's last message and marks the question pending; the next short user prompt is the answer, as in 3. The Manager cannot answer for the user: only a user prompt sets the mode.
5. Defaults until answered (Manager's call): attended, loop on (today's safe behaviour).
6. Agent text guard (Manager's call): a pending answer is taken only from a prompt that is under 300 characters and does not start with the harness's hand-back or notification wording ("[Subagent hand-back]", "<task-notification>", "Another Claude session sent a message"). Mode words in any other prompt do nothing.
7. Loop off (Manager's call): the gate lets the Manager read, edit and run project code itself and spawn agents in any order, for the rest of the session (as a session-long bypass). State-file protection and git-guard stay on.
8. Unattended (Manager's call): same meaning as today (rules.md:25): skip both approval stops, decide alone, log decisions. With loop off it means: don't stop to ask, decide and log.
9. Removed (Manager's call): the phrases "unattended on", "unattended off", "lean-rules: bypass this turn"; unattended.sh's phrase matching; the bypass field's prompt trigger. Rules text no longer names them. Deny messages say "ask the user if they want the loop off" instead of naming the bypass phrase.
10. State (Manager's call): add the loop on/off and "question pending" to the per-session state; the builder picks the layout.
11. Stale text fixed in the same change (Manager's call): rules.md:22 approval wording ("1 or a reply starting approve"), unattended-mode.md, spec-rules-text.md:32.
12. Version: lean-rules minor bump (Manager's call).

## 6 Left to the builder
State file layout and migration from the 4-field file; which script holds the parser (rewrite unattended.sh or move into loop-gate.sh); exact hook messages; test case numbers; size cap adjustments (report any raise).

## 7 Builder check
Reviewer asked 7 questions; all Minor/Theirs settled by the Manager (unattended), logged in lean-rules/docs/decisions-log.md D-MODE-1.
1. First prompt as the answer? No. The first prompt never sets the mode; the question is always asked. Predictable, one rule. (Manager's call)
2. Manager never asks? The hook re-injects the "ask the mode question first" line on every user prompt until it sees the marker in a Manager message. Defaults hold meanwhile. (Manager's call)
3. Non-answer while pending? A prompt that looks like a hand-back or notification (5.6) is ignored and the question stays pending. A user prompt over 300 characters ends the pending question: defaults are recorded (first answer) or nothing changes (mid-session), and the hook tells the Manager to say so in one line. (Manager's call)
4. Marker match: a line that starts with "lean-rules mode:". A Manager quoting it in an unrelated message would only make the next short prompt count as an answer; accepted. (Manager's call)
5. Loop off lifts every gate check except state-file protection: source reads/edits, project-code runs, spawn order, approval stops. git-guard stays on. (Manager's call)
6. Mid-session change: only the half the user names changes; a number 1-4 sets both. Defaults fill a missing half only on the session's first answer. (Manager's call)
7. Old 4-field state files: reset to defaults with the question pending; old unattended and bypass values are dropped. (Manager's call)
