# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|
| D1 | step list | The recorded 8-step list (where each scope is saved, reading the fixed phrase, notes and the lock refusal, docs and the mode command, and four finish checks) is this feature's plan | Not followed: that list is the switch-scopes plan carried over from the earlier feature name; lane C's plan is issues 677, 678 and 679 under 676 (apply 21 findings, apply five trims, sync verify measure) | The steps name scope saving and a mode command, which lane C does not touch; running their checks would prove nothing about the rule text | Replace the recorded step list for this feature with the three issues as steps |

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
