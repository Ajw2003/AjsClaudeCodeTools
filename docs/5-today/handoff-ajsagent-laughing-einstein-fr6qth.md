# Handoff: per-task design loop off

## What the work is for
aj wants to switch the design loop off for one task only, by typing "design loop off" inside a task message, with the loop back on by default at the next message. Today the typed switch lasts for the whole repo until undone, and "skip design" covers only one code edit.

## Where it stands
Design stage. The proposal page at `docs/plans/2026-11-30-per-task-design-loop.html` is built, sent to aj, committed and pushed (content in the `.page.json` beside it, pictures in the `-pics` folder). No code is changed. The editor pass and one reviewer round (11 findings) are applied; there was no second review round, so the page carries an "open risks" stamp.

A second change was asked for first: pages were unreadable in the desktop app (they showed as raw code or a download; the phone app was fine). The rule text (`rules/show-dont-tell.md` and its detail file), `Decisions.md`, `wait-and-visual-checks.md` and `CHANGELOG.md` now say that a cloud session publishes each page as a private artifact and links it. The per-task page is published that way.

## The next step
aj answers the page's three choices and sends the approval line "Design approved: per-task design loop off" with picks. Then a build plan follows: five steps in `core.py` (marker layer, phrase reader, file-write guard, tests in `checks/design_loop.py`, docs), the first proving a marker survives between hooks within one turn.

## What is unverified
That the prompt hook's own clearing of the marker on the next message is enough to expire it, and that subagent tool calls carry the same session id. Neither has been tested. Also unverified: that the artifact link opens in the desktop app (aj has not confirmed), and the second full `verify.py` run, started after the `make_page.py` edit, had not finished when this note was written (the first run, after the rule-text change, passed 313 checks). The `make_page.py` build line now tells cloud sessions to publish an artifact (aj typed "skip design" for that one edit); the end-of-turn send reminder text in `design_loop.py` still says "file-send tool". Also untested: that the guard's file-name check can match a session-named marker (it needs a name pattern, not one fixed name), and that "turn design loop off" reads as per-message under the proposed phrase rule.

## Issue numbers
None yet. The build plan has more than three steps, so issues are created after approval.
