# Handoff: AjsAgent/hardening-checks

## What the work is for
Lane B of plugin hardening: fix the end-of-reply checks (roadblock judge, evidence check, changelog check) and the edit lock, as written in docs/plans/2026-12-06-plugin-hardening-plan-v2.html.

## Where it stands
Built and tested: every case in lane B's "done when" list. The core part (295 checks) and the design_loop part (685 checks) pass; the other parts passed in the full run before the last small edit. Choices K1 to K7 are in docs/qa/plugin-hardening/ledger.md; requests for lane A's files are in docs/qa/plugin-hardening/lane-b-requests.md. The earlier block (P1) was lifted when aj typed "design loop off".

## The next step
Aj reviews issue #675. Then lane A merges this branch, per the plan's merge prompt 1.

## What is unverified
Not built from lane B's list: HOUSE_RULES_PROFILE=lite, "house rules off" covering the judge, goal check and version check, refusing agent writes that disable hooks in settings files, sending the version check to aj, cutting the machine profile to 800 characters. The GitHub tool's pull request writers still allow closing words until lane A applies request 1. Tests ran through the repo's verify runner, which ignores typed switches; running a part directly while "design loop off" is saved gives different output.

## Issue numbers
Parent #673; lane A #674; lane B #675; lane C #676.
