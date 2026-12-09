# Handoff

Format: the nine sections in [systems/living-docs-skill.md](systems/living-docs-skill.md).

1. Last updated: 2026-12-08 (never ask), build matches docs; 162 tests pass.
2. Goal: build `lean-rules` exactly to these docs.
3. Mode: standard. Awaiting approval of the Implementation step.
4. Done: plugin built under `lean-rules/plugins/lean-rules/` (14 files, 29,851 bytes); `lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS (162 cases)`; marketplace entry and verify.yml step added; live checks 1-6 pass.
5. In progress: nothing.
6. Next step: re-run live check 3 in a scratch repo with only lean-rules loaded; then the reviewer gives Final Pass/Fail.
7. Waiting on the user: nothing (live check 7: option a chosen; departures 1-3 approved; see decisions-log.md).
8. Where things are: docs `lean-rules/docs/`; plugin `lean-rules/plugins/lean-rules/`; tests `lean-rules/tests/test_lean_rules.py`; CI `.github/workflows/verify.yml`; marketplace `.claude-plugin/marketplace.json`. Test command: `python lean-rules/tests/test_lean_rules.py`.
9. Watch out: not run: a green CI run; install from a clean machine; the interactive pop-up label (`-p` mode denies an ask); Windows. git-guard never asks now (every finding is a deny with a safe alternative); live check 3 expected a pop-up and must be rewritten to expect a deny. git-guard.sh is 10,248 of 10,500 bytes. `bash -c "cd x && git reset --hard"` is not caught (the closing quote stays on the last word).
