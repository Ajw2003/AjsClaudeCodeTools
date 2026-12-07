# Handoff: AjsAgent/jolly-gates-779fo3 (2026-12-06, proposal waiting; enforcement review running)

## What the work is for

Two pieces of work. First, aj asked that I stop acting on guesses (for example, guessing the wording a gate reads instead of reading the gate) and check real evidence for everything. The proposal is `docs/plans/2026-12-06-no-guessing-proposal.html`. Second, aj ran `/house-rules:review` on the whole codebase: rules without enforcement, enforcement that lets forbidden actions through, and day-to-day cost against a plain session, ending in a build plan of fixes.

## Where it stands

- The proposal page is written, reviewed by `house-rules:reviewer` (round 1: 11 findings, round 2: 1 finding, all applied; stamped open-risks, 2 rounds), and published as a private artifact. Nothing is built.
- Three options: 1 extends "Evidence before claims" to actions; 2 adds a named check source to every refusal; 3 (suggested) adds a lock that refuses a third refusal from the same check in one turn until that check's file has been read.
- The design loop is in Build on "switch scopes"; approving this design starts a new feature and keeps "switch scopes" with its issues (`design_loop.py:1708-1713`).

- Enforcement review: scope decision K1 in `docs/qa/enforcement-review/ledger.md` (four themed reviewers instead of 158 batches). Reviewer 1 of 4 (rules 1 to 12) is done: 14 findings, the three high ones re-run and confirmed (wait deny matches any word, `nohup ... &` escapes the timeout, the evidence check accepts unrelated or fake proof); saved in `docs/qa/review-ajsclaudecodetools-2026-12-06/report.md`. Reviewer 2 (rules 13 to 25, guard bypasses) is done: 24 findings, 11 high; re-run confirmed force push with `-fu` or `+branch`, commit on main through a git alias or Python, `os.remove` and `echo >` deletes. Root cause: guards match command text; git's own hooks are unused. Reviewer 3 dropped (K2). Reviewer 4 (day-to-day cost) is done: 18 findings; re-run confirmed the roadblock judge costs about 3.3 s and a model call on every reply, and blocks "pytest is installed". The build plan `docs/plans/2026-12-06-plugin-hardening-plan-v2.html` (v1 parked under `_to_delete/plugin-hardening-plan-v1/` after 18 review findings) splits the fixes into three lanes (A guards, B reply checks and edit lock, C rules and cost), one per account, each owning its own files; it passed two review rounds (18 then 10 findings, all applied), is stamped open risks and is published. Measured: hooks add about 0.1 s per tool call (`pickup` 1.1 s at session start); session start injects 22,800 characters, about 5,700 tokens.

## The next step

Wait for aj's reply. The accepted phrases are exactly "Design approved: no-guessing option 1", "... option 2" or "... option 3", each tested against `_LOOP_DESIGN_RE`. Then: build plan page, parent issue plus one child per step, build. For the hardening plan: aj's first "Build plan approved: plugin hardening" was ignored, because the loop refuses a build-plan approval while another feature is in Build (`design_loop.py:1662-1664`). Simulated on a copy of the state: "Design approved: plugin hardening" then, in a separate message, "Build plan approved: plugin hardening" reaches Build; both in one message stops at Plan. aj sent both approvals; issues #673 to #676 are open and recorded, and the Build stage is committed and pushed (`f4dc08f`), so lane branches cut from this branch start with edits open. aj pastes the three start prompts from the plan page into new cloud sessions on accounts 1, 2 and 3; this session builds nothing for the hardening plan. The approval wrongly recorded the switch-scopes plan's eight steps as this session's step list (D1 in `docs/qa/plugin-hardening/ledger.md`, cause `design_loop.py:1950-1962`); with aj's "remove it yes" that entry was removed (`df8044f`) and its outside copy renamed `.removed`.

## What is unverified

- The two incidents in aj's screenshot are not in the repo record (`docs/` searched); their sessions are unknown.
- Whether every refusal site can pass in its own check location cheaply is not measured; the reviewer counted 159 `emit()` callers and six stderr/exit-2 refusals.

- Stop-block frequency across sessions is unmeasured: only this session's transcript is on this machine.

## Issue numbers

Plugin hardening: #673 (parent), #674 (lane A, guards), #675 (lane B, end-of-reply checks and the edit lock), #676 (lane C, rule text and cost). The no-guessing proposal has no issues yet; issues are opened after a design is approved. Related: #668 to #672 (switch scopes, in QA).
