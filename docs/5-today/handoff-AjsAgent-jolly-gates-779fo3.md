# Handoff: AjsAgent/jolly-gates-779fo3 (2026-12-06, proposal only)

## What the work is for

aj asked that I stop acting on guesses (for example, guessing the wording a gate reads instead of reading the gate) and check real evidence for everything. The proposal is `docs/plans/2026-12-06-no-guessing-proposal.html`.

## Where it stands

- The proposal page is written, reviewed by `house-rules:reviewer` (round 1: 11 findings, all applied), and published as a private artifact. Nothing is built.
- Three options: 1 extends "Evidence before claims" to actions; 2 adds a named check source to every refusal; 3 (suggested) adds a lock that refuses a third refusal from the same check in one turn until that check's file has been read.
- The design loop is in Build on "switch scopes"; approving this design starts a new feature and keeps "switch scopes" with its issues (`design_loop.py:1708-1713`).

## The next step

Wait for aj's reply. The accepted phrases are exactly "Design approved: no-guessing option 1", "... option 2" or "... option 3", each tested against `_LOOP_DESIGN_RE`. Then: build plan page, parent issue plus one child per step, build.

## What is unverified

- The two incidents in aj's screenshot are not in the repo record (`docs/` searched); their sessions are unknown.
- Whether every refusal site can pass in its own check location cheaply is not measured; the reviewer counted 159 `emit()` callers and six stderr/exit-2 refusals.

## Issue numbers

None yet; issues are opened after a design is approved. Related: #668 to #672 (switch scopes, in QA).
