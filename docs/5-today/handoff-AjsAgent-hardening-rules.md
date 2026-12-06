# Handoff: AjsAgent/hardening-rules (plugin hardening, lane C)

## What the work is for
Lane C of plugin hardening (issue #676, parent #673): make the rule text match the code and cut the session-start text to 11,000 characters or fewer.

## Where it stands
aj approved the keep, change and drop list with option 1A. Steps 1 to 4 are built and pushed: rule text matches the code, `rules/checks.json` is mapped, the output-style history moved to `docs/4-systems/handover-output-style.md`, `docstiers` is silent in other owners' repos, a stopped subagent frees its place, scout and editor get a short note, autosave is quiet when it saves nothing, and `docs/4-systems/production-profile.md` exists. The text is about 15,200 characters, short of the 10,400 proposed.

## The next step
aj decides how to close the gap of about 4,200 characters: approve further drops (candidates in the Today entry), or accept the current size. Then aj sends the sync prompt after lanes A and B merge. Requests for other lanes are in `docs/qa/plugin-hardening/lane-c-requests.md`.

## What is unverified
Full `verify.py` has not finished on this branch: core, safe_git, design_loop, writing and docs passed; delegation and make_page were still running when this note was written. The "covers" notes in `rules/checks.json` come from reading handler names, not from running each check.

## Issue numbers
#676 (lane C), #673 (parent), #674 (lane A), #675 (lane B).
