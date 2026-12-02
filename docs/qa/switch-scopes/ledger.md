# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|
| K1 | 2 | design loop on <scope> deletes the key; unattended on\|off <scope> saves its value; bare phrases, design loop on this turn and unattended this turn save nothing and the note lists the phrases | unattended on must save a value because deleting the key would not turn it on | keeps undo for the design loop per the approved 4B pick while unattended has no safe default to fall back to | change _scope_apply in core.py to delete the key for unattended on |

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
