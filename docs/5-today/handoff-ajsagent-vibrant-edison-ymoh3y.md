# Handoff: autosave cloud only

## What the work is for
Make autosave default to on only in cloud sessions, where lost work stays lost, and skip a mid-turn save when a commit landed in the last 5 minutes. The end-of-turn save always runs.

## Where it stands
Built, accepted (6 of 6, stamped in `docs/qa/autosave-cloud-only/`) and in QA. #652 to #655 say `needs review`. The QA page is `docs/plans/qa.html`.

## The next step
Wait for aj's "QA passed: autosave cloud only", then open a pull request that says `Refs #652`.

## What is unverified
The reviewer did not run StopFailure. The make_page verify part did not finish inside 60 seconds. The design_loop runner timed out after printing 562 passes. Nothing has been tried on a real local machine; `tools/overnight.sh` runs need `HOUSE_RULES_AUTOSAVE=on` to autosave.

## Issue numbers
Parent #652; children #653, #654, #655.
