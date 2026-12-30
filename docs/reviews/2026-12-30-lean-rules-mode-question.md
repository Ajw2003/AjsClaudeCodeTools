# Review: lean-rules 0.5.0 session mode question (commits 21fcfc7, db6a7b6), 2026-12-30

FINAL: FAIL

Words used here. **Manager**: the main Claude. **Mode**: attended or unattended (user away, approval stops skipped), and loop on or off. **Pending**: the question was asked, so the next short prompt is read as the answer. **Marker**: a line starting `lean-rules mode:`. **Gate**: the hook script `loop-gate.sh`. **Scheduled prompt**: a message Claude Code sends by itself on a timer.

Evidence: suite run by me, `exit=0`, `RESULT: PASS (534 cases)`. Attacks run by me: `loop-gate.sh` with a temporary HOME. No live interactive session was run.

## Criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Design sections 5 and 7 built as written | FAIL | 5.1 and 5.11 not met, see item table |
| 2 | Old phrases do nothing and are gone | FAIL | With the question pending, the reply `unattended off` records UNATTENDED (state `research 0 1 0`). Outside a pending question the phrases do nothing (E417). README, rules.md and hooks no longer tell the user to type them. `docs/landing.md:24,46` still lists `scripts/unattended.sh`; `unattended-mode.md` body still describes a phrase |
| 3 | Agents, notifications and the Manager cannot set the mode | FAIL | Findings 2 and 3 |
| 4 | Loop off keeps state-file protection and git-guard | PASS | With field 4 = 1: Write of `t1.m`, `echo 2 > .../t1.m` and a wildcard spelling were all denied. git-guard is a separate hook in `hooks.json`; the loop-off exit comes after the protection check |
| 5 | Old state files reset to defaults and ask | PASS | No `.m` file forces `qs=0 un=0 bp=0` (`loop-gate.sh`, `sg`); E422, E423 pass. Stage and fail count are kept, which the design allows |
| 6 | Suite passes; E400-E426 test what they say | PASS | 534 pass. I read them. Weak spots in finding 7 |
| 7 | Cap raises justified and recorded | FAIL | Recorded (`decisions-log.md:328`, CHANGELOG). A reason is given only for the rules cap (R2), none for the gate (12,600 to 13,700) or plugin size (55,296 and 17 files to 56,320 and 16) |
| 8 | Docs updated | FAIL | CHANGELOG, roadmap F2, change set, handoffs: updated. `unattended-mode.md` only got a banner: line 5 still says "Status: built, 100%" and "Current text: `scripts/unattended.sh`" (deleted file). Design item 11 also named `spec-rules-text.md:32`: unchanged |

### Design items (criterion 1)

| Item | Result | Note |
|---|---|---|
| 5.1 ask on first prompt (startup, resume, clear) | FAIL | A resumed session that already answered is not asked: state `.m` = 2, prompt `continue` printed nothing. Only a new session id asks |
| 5.2 question and marker | PASS | rules.md "Session mode" |
| 5.3 answer parsing | PASS as listed | but the listed word rule itself misreads (finding 1) |
| 5.4 mid-session change | PASS | but finding 4 |
| 5.5 defaults | PASS | |
| 5.6 agent text guard | PASS | built as "contains", design said "starts with" (stricter) |
| 5.7 loop off | PASS | E408, E421; `[ $bp = 1 ] && exit 0` |
| 5.8 unattended meaning | PASS | rules.md "Unattended mode" |
| 5.9 phrases removed, deny messages | PASS | see criterion 2 for the leftover effect |
| 5.10 state | PASS | `.m` file |
| 5.11 stale text | FAIL | `spec-rules-text.md:32` still says `run unattended`; unattended-mode.md |
| 5.12 minor version | PASS | 0.5.0 |
| 7.1-7.7 | PASS | E400, E401, E415, E414, E403, E418, E422 |

## Findings, worst first

**1. High. The reply reader gets plain English backwards.** It looks for word fragments and ignores "not". Real results:

| Reply | Recorded |
|---|---|
| `no, I'm not away` | UNATTENDED |
| `I'm not unattended, stay with me` | UNATTENDED |
| `unattended off` | UNATTENDED |
| `turn off the loop`, `I don't want the loop`, `stop the loop`, `without a loop`, `skip loop`, `no need for the loop` | loop ON |
| `don’t run the loop` (curly apostrophe, which phones type) | loop ON |
| `option 4`, `4 please`, `number 2`, `2, thanks` | attended, loop on |
| `here but skip it` | loop on |

The first three are the dangerous ones: a user who says they are present gets both approval stops skipped. Fix: turn `’` into `'`; a "not"/"no"/"off" before `away`/`unattended` must never give unattended; any "no/off/stop/skip/without/don't" near `loop` gives loop off; accept a lone digit 1-4 inside a short reply. If still unclear, choose attended, and say "I could not read that". Add each row above as a test.

**2. High. Scheduled prompts and other automatic messages set the mode.** Only hand-back and task-notification wordings are skipped. While pending, each of these recorded a mode: a bare `4` (what a scheduled prompt looks like), `<webhook-payload>unattended, no loop</webhook-payload>`, `<wake ...>` (pull request comment, so a stranger's text), `<child-session-event>`, `<system-reminder>`. The research log (section 3) says UserPromptSubmit also fires for scheduled tasks and `/loop`; the design did not cover that. Fix: ignore any prompt starting with `<`; see finding 3 for bare text.

**3. High. The Manager can set its own mode (a design anti-goal).** It can write the question (now pending), then schedule itself a prompt `4` with CronCreate, ScheduleWakeup or send_later. The gate does not look at these tools (all three: no output). I did not run this end to end in a live session. Fix: add those tools to the PreToolUse matcher and deny the Manager a scheduled message that is short or a bare digit. Write down what remains open.

**4. High. The Manager repeating the mode back re-opens the question.** A Manager message `lean-rules mode: attended, loop on. Starting your task.` made the mode pending again (`.m` = 3). The hook asks the Manager to say the mode back, so this is likely. The user's next normal message is then read as an answer: `the menu disappears when the mouse moves away, fix it` recorded UNATTENDED. Fix: detect the whole question line (`lean-rules mode: how should this session run`), and add a test.

**5. Medium. A bolded, indented or quoted question is not detected.** `**lean-rules mode:** ...`, two leading spaces, or `> ` left `.m` = 0. The user's answer is ignored and the question comes again. Fix: allow leading spaces, `*`, `>` before the marker.

**6. Medium. Runs with nobody there stop at the question.** `claude -p`, scheduled fresh sessions and CI get "ask, then wait" on their only prompt, so the task is never done. Before this change they worked. Not tested live. Fix: the user decides; for example, do the task with defaults when no answer can come.

**7. Low. Test gaps.** No test for negation, "loop on" after loop off, `<task-notification>` or `<agent-message` (E415 covers one wording), the Manager echo, or a bolded marker. E410 "keep the loop" passes even if the loop words are ignored, because loop on is the default.

**8. Low. Resume is not asked** (item 5.1). Fix: clear `.m` from a SessionStart hook on `resume`, or change the design to say "once per session id".

**Is the first task still done after the answer?** Only by instruction (rules.md "then do the user's first request", and the hook's "go on with their task"). No code holds the task, and no test or live run checked it: not verified. If the user replies to the question with a new short task instead, it is consumed as the answer and defaults are recorded.

**Also not verified:** that the real Stop payload has `last_assistant_message` (roadmap F2 criterion 2, the live check, is still open).
