# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|
| K1 | review scope | four themed codebase-mode reviewers on sonnet, one at a time: rules 1-12 vs enforcement, rules 13-25 vs enforcement, guard bypass audit, day-to-day cost vs a plain session; docs/ (126 of 158 batches) read only where a reviewer needs it | aj's criteria are cross-file (a rule in one file, its enforcement in another), which six-file batches cannot see | the per-batch sweep is 158 batches, about 4.7M tokens by review_plan.py's own estimate, mostly history docs that hold no rule or enforcement | run the per-batch sweep from review_plan.py batches |
| K2 | reviewer 3 | drop the separate guard-bypass reviewer; go straight to reviewer 4 (day-to-day cost) | reviewer 2's 24 findings already cover main, force push, destructive, lock, attribution, close and GitHub routes with tests | a third pass over the same guards repeats tested ground at about 200k tokens | spawn a bypass reviewer on any guard reviewer 2 did not test |

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
