# Handoff: AjsAgent/hardening-rules (plugin hardening, lane C)

## What the work is for
Lane C of plugin hardening (issue #676, parent #673): make the rule text match the code and cut the session-start text to 11,000 characters or fewer.

## Where it stands
aj approved the keep, change and drop list with option 1A. Steps 1 to 4 are built and pushed: rule text matches the code, `rules/checks.json` is mapped, the output-style history moved to `docs/4-systems/handover-output-style.md`, `docstiers` is silent in other owners' repos, a stopped subagent frees its place, scout and editor get a short note, autosave is quiet when it saves nothing, and `docs/4-systems/production-profile.md` exists. The text is 15,666 characters (measured: inject 8,925, showrule 4,440, standards 2,301), short of the 10,400 proposed.

## The next step
aj picks A, B or C on the second cut list (`docs/plans/2026-12-06-plugin-hardening-lane-c-second-cut-list.html`); then I edit in place, verify and re-measure. Then aj sends the sync prompt after lanes A and B merge. Requests for other lanes are in `docs/qa/plugin-hardening/lane-c-requests.md`.

## What is unverified
All seven `verify.py` parts passed on this branch (core, safe_git, design_loop, writing, delegation, docs, make_page). The "covers" notes in `rules/checks.json` come from reading handler names, not from running each check. The production-profile table is my reading of the switches; no real session ran them together.

## Issue numbers
#676 (lane C), #673 (parent), #674 (lane A), #675 (lane B).
