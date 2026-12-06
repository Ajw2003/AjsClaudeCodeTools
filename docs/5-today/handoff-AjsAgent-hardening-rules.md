# Handoff: AjsAgent/hardening-rules (plugin hardening, lane C)

## What the work is for
Lane C of plugin hardening (issue #676, parent #673): make the rule text match the code and cut the session-start text from 18,581 to 11,000 characters or fewer.

## Where it stands
Measured the baseline (main rules 9,140, show and clear writing 5,680, standards 3,761). Published the keep, change and drop list at `docs/plans/2026-12-06-plugin-hardening-lane-c-rules-cut-list.html`, source `docs/plans/lane-c/rules-cut-list.json`. No rule text is cut. Six choices are logged in `docs/qa/plugin-hardening/ledger.md`.

## The next step
aj replies "Design approved: plugin hardening rules cut list" and picks A, B or C for the coding standards. Then steps 1 to 4: rewrite the rule text, fix the `checks.json` map, move the output-style history, quiet the six-tier and changelog notes outside aj's repos, document the production profile. Push and stop; aj sends the sync prompt.

## What is unverified
The proposed sizes (about 10,400) are targets, not measured results. `verify.py` has not been run on rewritten text. Whether shortening the detail pointers passes `verify.py` is untested.

## Issue numbers
#676 (lane C), #673 (parent), #674 (lane A), #675 (lane B).
