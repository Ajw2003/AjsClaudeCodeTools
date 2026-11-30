# Handoff: autosave cloud only

## What the work is for
Make autosave default to on only in cloud sessions, where lost work stays lost, and skip a mid-turn save when a commit landed in the last 5 minutes. The end-of-turn save always runs.

## Where it stands
Built and pushed (#653 code, #654 tests, #655 docs, plugin 2.95.1). Acceptance round 1 is running with a reviewer; criteria are in `docs/qa/autosave-cloud-only/criteria.md`, the verdict goes in `round-1.md`.

## The next step
Read `docs/qa/autosave-cloud-only/round-1.md`. If it says `STATUS: pass`, run `acceptance.py stamp docs/qa/autosave-cloud-only`, build `docs/plans/2026-11-30-autosave-cloud-only/qa.page.json` with `make_page.py build`, swap `in progress` for `needs review` on #652 to #655, and send the page. If it fails, fix and run `ledger.py new-round`.

## What is unverified
The make_page verify part did not finish inside 60 seconds. The design_loop runner timed out after printing 562 passes. Nothing has been tried on a real local machine; `tools/overnight.sh` runs need `HOUSE_RULES_AUTOSAVE=on` to autosave.

## Issue numbers
Parent #652; children #653, #654, #655.
