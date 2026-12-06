# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|
| K1 | lane A: waits | Foreground and background timeout limit raised to 600 seconds (one number, foreground_limit_seconds); a foreground command with no timeout is no longer refused | The Bash tool's own default foreground timeout (2 minutes) already stops a foreground command, and 600 seconds is the tool's maximum | R4 finding 6: a 300-second build was refused; a hung foreground command is already bounded by the tool | Set foreground_limit_seconds back to 60 in rules/waits.json and waits.py, and restore the no-timeout runner refusal in _wait_check |
| K2 | lane A: waits | A lone & anywhere in the command (outside quotes and heredocs) is refused with the run_in_background form; nohup or setsid without & stays allowed | A self-backgrounded process outlives the tool call, so no timeout reaches it | R1 finding 2: nohup ... & and setsid ... & escaped the wait limit | Remove the _self_backgrounds call from _wait_check |
| K3 | lane A: waits | Long runners match only as the command: the first words of a statement past prefixes, or the script or module an interpreter runs | A runner named as an argument (echo pytest, grep verify.py) never starts it | R1 finding 1: word matching refused harmless commands five times in one session | Restore the word-search body of _known_runner |

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|
| D1 | 1 | No step list in this session: the plan page splits the build across three lane sessions on accounts 1 to 3 | On 'Build plan approved: plugin hardening' the loop recorded the switch-scopes plan's 8 steps for this session, because the hardening page has no .page.json and _record_steps_for (design_loop.py:1950-1962) takes the newest build-plan .page.json in docs/plans. Nothing was built here. | Wrong-plan step list; the steps describe switch scopes, which is already built and in QA | Remove this session's entry from the steps record in the loop stage file once aj agrees; lane B fixes the picker |

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
