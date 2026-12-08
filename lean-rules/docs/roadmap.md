# Roadmap

% complete = criteria checked and passing ÷ all criteria × 100, rounded down. Test IDs refer to the system docs. Nothing is built: all 0%.

| # | Feature | Done-criteria | % | Depends on |
|---|---|---|---|---|
| F1 | rules-injection | 1. `rules/rules.md` equals the approved text in spec-rules-text.md. 2. Tests R1–R5 pass. 3. Live check 1 passes. | 0 | user approval of rules text |
| F2 | unattended-mode | 1. `scripts/unattended.sh` and its hooks.json entry exist as specified. 2. Tests U1–U11 pass. 3. Live check 2 passes. | 0 | F1 |
| F3 | git-guard | 1. `scripts/git-guard.sh` and both PreToolUse groups exist as specified. 2. Tests G1–G48 pass. 3. Test S3 passes. 4. Live checks 3 and 4 pass. | 0 | — |
| F4 | handoff-reminder | 1. `scripts/handoff-reminder.sh` and its Stop entry exist as specified. 2. Tests H1–H11 pass. 3. Live check 5 passes. | 0 | F6 |
| F5 | agents | 1. Five agent files match agents.md byte for byte. 2. Tests A1–A8 pass. 3. Live check 6 passes. | 0 | Q1 answered |
| F6 | living-docs-skill | 1. `SKILL.md` matches the spec byte for byte. 2. Tests L1–L5 pass. | 0 | — |
| F7 | coding-standards-skill | 1. `SKILL.md` matches the spec byte for byte. 2. Tests C1–C4 pass. | 0 | — |
| F8 | visual-check-skill | 1. `SKILL.md` matches the spec byte for byte. 2. Tests V1–V4 pass. | 0 | F5 |
| F9 | tests-and-ci | 1. `lean-rules/tests/test_lean_rules.py` runs every listed case and prints `RESULT:`. 2. Tests S1–S9 pass. 3. The verify.yml step exists and a CI run is green. | 0 | F1–F8, F10 |
| F10 | marketplace-listing | 1. marketplace.json entry and plugin.json exist as specified. 2. Tests M1–M3 pass. 3. `claude plugin install lean-rules@<marketplace>` succeeds on a clean machine. | 0 | — |
