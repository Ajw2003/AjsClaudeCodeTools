# Handoff: per-task design loop off

## What the work is for
aj wants to switch the design loop off for one task only, by typing "design loop off" inside a task message, with the loop back on by default at the next message. Today the typed switch lasts for the whole repo until undone, and "skip design" covers only one code edit.

## Where it stands
Plan stage. aj approved the design on 2026-11-30 as "Design approved: per-task design loop off 1A 2A 3A": off for this message only with the refusal naming the phrase; keep the repo-wide line; phrase at the start or end of a line with task words. Written and committed: the design page `docs/plans/2026-11-30-per-task-design-loop.html` (one review round, 11 findings applied), the systems doc `docs/4-systems/per-task-design-loop.md`, and a five-step build plan page `docs/plans/2026-11-30-per-task-design-loop-plan.html`, published as a private artifact. The plan reviewer found 13 problems; all are applied to the plan page (republished, "open risks" stamp, one review round), the systems doc and issues #657 to #661. Key changes: clear the marker before `apply_switches` runs; `_mode_typed` takes the payload; one lock refusal string in `design_loop.py` is edited; every step check also re-runs the existing core and design_loop cases. No source code is changed.

A second change was asked for first: pages were unreadable in the desktop app (they showed as raw code or a download; the phone app was fine). The rule text (`rules/show-dont-tell.md` and its detail file), `Decisions.md`, `wait-and-visual-checks.md` and `CHANGELOG.md` now say that a cloud session publishes each page as a private artifact and links it. The per-task page is published that way.

## Update 2026-11-30 (build stage)
Build plan approved. Step 1 (#657, marker) is done: `_once_path`, `_once_read`, `once_clear` in `core.py`, `_mode_typed(raw)`, `hook.py` clears before `apply_switches`. `once_clear` fires only on a `UserPromptSubmit` event (a helper's task prompt in a tool call used to clear it; fixed). Five `per-task marker` cases now live in `checks/design_loop.py`; the step check passed (exit 0, core and design_loop 848 checks). The live check that a helper's calls carry the main session id could not be run; it is logged as K1 in `docs/qa/per-task-design-loop-off/ledger.md`.

## The next step
Build step 2 (phrase reader, #658; one helper, writes the marker from the phrase in `_scope_mode_link`/`_mode_apply`), then 3 to 5. The five steps are in order, each closed by its check (`verify.py --parts design_loop --only "per-task <name>"`): marker, phrase reader, guard and notes, cleanup, docs and version bump.

## What is unverified
That the prompt hook's own clearing of the marker on the next message is enough to expire it, and that subagent tool calls carry the same session id. Neither has been tested. Also unverified: that the artifact link opens in the desktop app (aj has not confirmed), and the second full `verify.py` run, started after the `make_page.py` edit, had not finished when this note was written (the first run, after the rule-text change, passed 313 checks). The `make_page.py` build line now tells cloud sessions to publish an artifact (aj typed "skip design" for that one edit); the end-of-turn send reminder text in `design_loop.py` still says "file-send tool". Also untested: that the guard's file-name check can match a session-named marker (it needs a name pattern, not one fixed name), and that "turn design loop off" reads as per-message under the proposed phrase rule.

## Issue numbers
Parent #656 (Turn the design loop off for one message only). Steps: #657 marker, #658 phrase reader, #659 guard and notes, #660 cleanup, #661 docs and version. `verify.py --only` with no matching case fails by the code (the reviewer read `verify.py` lines 359 to 363), but that was not seen in a run. Whether a helper's tool calls carry the session id is to be logged live in step 1.
