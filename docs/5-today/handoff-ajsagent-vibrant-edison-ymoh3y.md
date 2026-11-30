# Handoff: autosave cloud only

## What the work is for
Make autosave default to on only in cloud sessions, where lost work stays lost, and skip a mid-turn save when a commit landed in the last 5 minutes.

## Where it stands
Design approved (1A, 2A). Build plan page `docs/plans/2026-11-30-autosave-cloud-only/build-plan.html` and systems doc `docs/4-systems/autosave.md` are written. No source file has been changed; code edits open on "Build plan approved: autosave cloud only".

## The next step
When aj types the build approval, do #653, #654, #655 in order: edit `_autosave_enabled`, `_cloud_autosave`, `event_autosave` and `_head_age_seconds` in `claude-house-rules/plugins/house-rules/scripts/house_rules/delegation.py`, then update the tests in `scripts/checks/delegation.py`.

## What is unverified
Nothing has been run. The test fixtures assume autosave is on by default and that the base commit is fresh, so they will need updating.

## Issue numbers
Parent #652; children #653 (code), #654 (tests), #655 (docs).
