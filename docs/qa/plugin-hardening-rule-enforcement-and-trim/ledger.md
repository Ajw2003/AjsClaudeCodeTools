# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|
| D1 | Finish: acceptance criterion C7 (session-start size) | C7 required the three session-start hooks to emit 13,592 characters or fewer, the figure the trim builder measured in its own worktree | C7 now requires the total to be at least 700 characters under the same three hooks run from the pre-trim commit 7708b46e in the same run (728 measured) | The first driver run measured 13,803 here: the inject text carries a machine-profile section that differs per environment (pre-trim 14,545 here), so a fixed number does not reproduce; the trim itself saved 728 to 742 in this environment, close to the 733 claimed | Restore the fixed 13,592 limit in docs/qa/plugin-hardening-rule-enforcement-and-trim/drive.py and criteria.md |

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
