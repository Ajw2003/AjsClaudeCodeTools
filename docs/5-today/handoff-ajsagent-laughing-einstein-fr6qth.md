# Handoff: per-task design loop off

## What the work is for
aj wants to switch the design loop off for one task only, by typing "design loop off" inside a task message, with the loop back on by default at the next message. Today the typed switch lasts for the whole repo until undone, and "skip design" covers only one code edit.

## Where it stands
Design stage. A proposal page exists at `docs/plans/2026-11-30-per-task-design-loop.html` (content in the `.page.json` beside it, pictures in the `-pics` folder). No code is changed. An editor pass and a reviewer round were started on the page.

## The next step
aj answers the page's three choices and sends the approval line "Design approved: per-task design loop off" with picks. Then a build plan follows: five steps in `core.py` (marker layer, phrase reader, file-write guard, tests in `checks/design_loop.py`, docs), the first proving a marker survives between hooks within one turn.

## What is unverified
That the prompt hook's own clearing of the marker on the next message is enough to expire it, and that subagent tool calls carry the same session id. Neither has been tested.

## Issue numbers
None yet. The build plan has more than three steps, so issues are created after approval.
