# Handoff: per-task design loop off

## What the work is for
aj wants to switch the design loop off for one task only, by typing "design loop off" inside a task message, with the loop back on by default at the next message. Today the typed switch lasts for the whole repo until undone, and "skip design" covers only one code edit.

## Where it stands
Plan stage. aj approved the design on 2026-11-30 as "Design approved: per-task design loop off 1A 2A 3A": off for this message only with the refusal naming the phrase; keep the repo-wide line; phrase at the start or end of a line with task words. Written and committed: the design page `docs/plans/2026-11-30-per-task-design-loop.html` (one review round, 11 findings applied), the systems doc `docs/4-systems/per-task-design-loop.md`, and a five-step build plan page `docs/plans/2026-11-30-per-task-design-loop-plan.html`, published as a private artifact. A reviewer round on the plan was still running. No source code is changed.

A second change was asked for first: pages were unreadable in the desktop app (they showed as raw code or a download; the phone app was fine). The rule text (`rules/show-dont-tell.md` and its detail file), `Decisions.md`, `wait-and-visual-checks.md` and `CHANGELOG.md` now say that a cloud session publishes each page as a private artifact and links it. The per-task page is published that way.

## The next step
Apply the plan reviewer's findings, rebuild the plan page with a review stamp and republish it. Then aj sends "Build plan approved: per-task design loop off". Build the five steps in order, each closed by its check (`verify.py --parts design_loop --only "per-task <name>"`): marker, phrase reader, guard and notes, cleanup, docs and version bump.

## What is unverified
That the prompt hook's own clearing of the marker on the next message is enough to expire it, and that subagent tool calls carry the same session id. Neither has been tested. Also unverified: that the artifact link opens in the desktop app (aj has not confirmed), and the second full `verify.py` run, started after the `make_page.py` edit, had not finished when this note was written (the first run, after the rule-text change, passed 313 checks). The `make_page.py` build line now tells cloud sessions to publish an artifact (aj typed "skip design" for that one edit); the end-of-turn send reminder text in `design_loop.py` still says "file-send tool". Also untested: that the guard's file-name check can match a session-named marker (it needs a name pattern, not one fixed name), and that "turn design loop off" reads as per-message under the proposed phrase rule.

## Issue numbers
Parent #656 (Turn the design loop off for one message only). Steps: #657 marker, #658 phrase reader, #659 guard and notes, #660 cleanup, #661 docs and version. Also unverified: that `verify.py --only` fails when no case matches, so a step check cannot pass with no cases.
