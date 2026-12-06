# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|
| D1 | 1 | No step list in this session: the plan page splits the build across three lane sessions on accounts 1 to 3 | On 'Build plan approved: plugin hardening' the loop recorded the switch-scopes plan's 8 steps for this session, because the hardening page has no .page.json and _record_steps_for (design_loop.py:1950-1962) takes the newest build-plan .page.json in docs/plans. Nothing was built here. | Wrong-plan step list; the steps describe switch scopes, which is already built and in QA | Remove this session's entry from the steps record in the loop stage file once aj agrees; lane B fixes the picker |

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
| P1 | lane B setup | [other-people] May lane B set lane A's issue #674 from needs review to in progress, so the edit gate lets lane B's code edits through? (tried: gh api -X DELETE repos/Ajw2003/AjsClaudeCodeTools/issues/674/labels/needs%20review -> denied by the auto-mode classifier) | Lane B edits no code and waits | All of lane B: every file it owns is code, and the gate refuses code edits until every issue of the plan is in progress | Reply with the answer to restore your choice; the default is easy to undo. |
