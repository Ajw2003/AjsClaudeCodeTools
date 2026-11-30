# Handoff: autosave cloud only

## What the work is for
Make autosave default to on only in cloud sessions, where lost work stays lost, and skip a mid-turn save when a commit landed in the last 5 minutes.

## Where it stands
A proposal page is written and sent: `docs/plans/2026-11-30-autosave-cloud-only/proposal.html`. No source file has been changed, because the design loop locks code edits until aj approves.

## The next step
When aj types "Design approved: autosave cloud only" with answers to the two choices, edit `_autosave_enabled`, `_cloud_autosave`, `event_autosave` and `_head_age_seconds` in `claude-house-rules/plugins/house-rules/scripts/house_rules/delegation.py`, then update the tests in `scripts/checks/delegation.py`.

## What is unverified
Nothing has been run. The test fixtures assume autosave is on by default and that the base commit is fresh, so they will need updating.

## Issue numbers
None yet; the change is small enough that it may not need issues.
