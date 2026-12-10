# Roadmap

% complete = criteria checked and passing ÷ all criteria × 100, rounded down. Test IDs are in the system docs. Measured 2026-12-08 from the real run: `python lean-rules/tests/test_lean_rules.py` printed `RESULT: PASS (156 cases)`; live checks 1-6 pass, live check 7 now passes (headless run, 2026-12-08: the guard fired on `echo x > notes.txt`, the command was refused, `notes.txt` unchanged); live check 3 not re-run since the `if` filters were dropped, so F3 stays at 75 (the destructive-command guard of the session's other plugin refuses any command containing a force-push); CI run green on 2df8bd2 (F9 criterion 3); clean-machine install not done (F10). F11 built 2026-12-08 (steps 1-2): criteria 1 and 3 met; criterion 2 is 136 of 137 (E55 contradicts step 5 of the spec, see systems/loop-enforcement.md); live checks 8-14 and the Reviewer not done. Round-1 Reviewer fixes built 2026-12-08: E142-E177 pass (gate 9,372 bytes); the suite shows the 7 known failures; E133 speed is borderline at its 100 ms limit; criterion 5 (Reviewer round 2) not done. Main merged 2026-12-10: git-guard never asks, it blocks and names a safe way (ac116993; main measured 162 cases before the merge).

| # | Feature | Done-criteria | % | Depends on |
|---|---|---|---|---|
| F1 | rules-injection | 1. `rules/rules.md` equals the approved text in spec-rules-text.md. 2. R1–R5 pass. 3. Live check 1 passes. | 100 | user approval of rules text |
| F2 | unattended-mode | 1. `scripts/unattended.sh` and its hooks.json entry exist as specified. 2. U1–U11 pass. 3. Live check 2 passes. | 100 | F1 |
| F3 | git-guard | 1. `scripts/git-guard.sh` and both PreToolUse groups exist as specified. 2. G1–G73 pass. 3. S3 passes (no `if`, one handler per group). 4. Live checks 3, 4 and 7 pass. | 75 | none |
| F4 | handoff-reminder | 1. `scripts/handoff-reminder.sh` and its Stop entry exist as specified. 2. H1–H11 pass. 3. Live check 5 passes. | 100 | F6 |
| F5 | agents | 1. Five agent files match agents.md byte for byte. 2. A1–A8 pass. 3. Live check 6 passes. | 100 | none |
| F6 | living-docs-skill | 1. `SKILL.md` matches the spec byte for byte. 2. L1–L5 pass. | 100 | none |
| F7 | coding-standards-skill | 1. `SKILL.md` matches the spec byte for byte. 2. C1–C4 pass. | 100 | none |
| F8 | visual-check-skill | 1. `SKILL.md` matches the spec byte for byte. 2. V1–V4 pass. | 100 | F5 |
| F9 | tests-and-ci | 1. `lean-rules/tests/test_lean_rules.py` runs every listed case and prints `RESULT:`. 2. S1–S9 pass. 3. The verify.yml step exists and a CI run is green. | 100 | F1–F8, F10 |
| F10 | marketplace-listing | 1. marketplace.json entry and plugin.json exist as specified. 2. M1–M3 pass. 3. `claude plugin install lean-rules@<marketplace>` succeeds on a clean machine. | 66 | none |
| F11 | loop-enforcement | 1. `scripts/loop-gate.sh` and its hooks.json entries (UserPromptSubmit, PreToolUse, SubagentStop) exist as specified in systems/loop-enforcement.md. 2. E1–E184 pass. 3. S2, S3, S5, S7, R2, R3 updated and pass. 4. Live checks 8–14 pass. 5. Reviewer gives FINAL: PASS. | 60 | F1, F2, F3, F5, F9; the user's approval of the spec and of the rules-text sentence |
