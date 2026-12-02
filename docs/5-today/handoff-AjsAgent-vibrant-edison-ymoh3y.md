# Handoff: autosave cloud only, and no silent test waits

## What the work is for
Make autosave default to on only in cloud sessions, where lost work stays lost, and skip a mid-turn save when a commit landed in the last 5 minutes. The end-of-turn save always runs.

No silent test waits: stop a session hiding a test run behind `| tail`, `| head` or a sleeping wait loop. Today the guard's wait-loop refusal tells the agent to move the loop into the background, and a test piped through `tail` passes with no check.

## Where it stands
Built, accepted (6 of 6, stamped in `docs/qa/autosave-cloud-only/`) and in QA. #652 to #655 say `needs review`. The QA page is `docs/plans/qa.html`.

No silent test waits: design approved (1A, refuse); plan in `docs/4-systems/wait-and-visual-checks.md`; build plan `docs/plans/2026-12-02-no-silent-waits-build-plan.html` (reviewed, 7 findings applied) waits on aj. No code has changed.

## The next step
Wait for aj's "QA passed: autosave cloud only", then open a pull request that says `Refs #652`.

No silent test waits: wait for "Build plan approved: no silent waits". Then change `_wait_check` in `scripts/house_rules/safe_git.py`, update its cases in `scripts/checks/safe_git.py`, and correct `rules/detail/waits.md`.

## What is unverified
The reviewer did not run StopFailure. The make_page verify part did not finish inside 60 seconds. The design_loop runner timed out after printing 562 passes. Nothing has been tried on a real local machine; `tools/overnight.sh` runs need `HOUSE_RULES_AUTOSAVE=on` to autosave.

No silent test waits: nothing is built, so nothing is tested yet.

## Issue numbers
Autosave: parent #652; children #653, #654, #655. No silent test waits: parent #664; children #665, #666, #667.
