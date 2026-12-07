# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|
| K1 | #677 | Left the rule's 'Rewrite approved: <file>' wording in place although the guard does not accept that phrase yet, and kept the guard change as request 4 | aj's 1A approves the finding as written, and lanes A and B own the guard and lock code | The plan reviewer flagged that the rule now runs ahead of the guard; reversing an approved finding or editing lane A code was not asked for | Revert the 'Rewrite approved' wording in house-rules.md, or apply requests 4, 5 and 7 on this branch |
| K2 | 6 | Plan: step 6 gets an optional fifth cut (shrink Open source first and Read the docs first) that waits for steps 2 and 3; checks 1 and 4 match fixed word lists in code | aj wants no builder guessing and no new questions | reviewer findings 7 and 9, suggested options | edit the plan page and rebuild |

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|
| D1 | step list | The recorded 8-step list (where each scope is saved, reading the fixed phrase, notes and the lock refusal, docs and the mode command, and four finish checks) is this feature's plan | Not followed: that list is the switch-scopes plan carried over from the earlier feature name; lane C's plan is issues 677, 678 and 679 under 676 (apply 21 findings, apply five trims, sync verify measure) | The steps name scope saving and a mode command, which lane C does not touch; running their checks would prove nothing about the rule text | Replace the recorded step list for this feature with the three issues as steps |

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
