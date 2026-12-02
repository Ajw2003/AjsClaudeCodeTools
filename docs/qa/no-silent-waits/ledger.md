# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|
| D1 | guard code | Refuse sleeping wait loops everywhere and test runs piped into tail or head | Also drop quoted strings and heredoc bodies before matching the loop pattern | The loop pattern refused two harmless commands this session (a grep and a doc write) because their quoted text mentioned a loop | Remove the quote-stripping line in _wait_check |

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
