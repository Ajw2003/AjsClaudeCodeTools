# Handoff

Format: the nine sections in [systems/living-docs-skill.md](systems/living-docs-skill.md).

0. NEWER WORK (2026-12-08, branch `ajsagent/bold-allen-ofz02k`): loop enforcement. Spec approved (helper refused at every stage); build plan waits on the user; issues #690 to #694. Full pickup note: `docs/5-today/handoff-ajsagent-bold-allen-ofz02k.md` (decisions 1-5, next steps, what is unverified). Items 1-9 below describe the earlier build.
1. Last updated: 2026-12-08, build matches docs; live check 7 passes; 156 tests pass.
2. Goal: build `lean-rules` exactly to these docs.
3. Mode: standard. Awaiting approval of the Implementation step.
4. Done: plugin built under `lean-rules/plugins/lean-rules/` (14 files, 29,851 bytes); `lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS (156 cases)`; marketplace entry and verify.yml step added; live checks 1-6 pass.
5. In progress: nothing.
6. Next step: re-run live check 3 in a scratch repo with only lean-rules loaded; then the reviewer gives Final Pass/Fail.
7. Waiting on the user: nothing (live check 7: option a chosen; departures 1-3 approved; see decisions-log.md).
8. Where things are: docs `lean-rules/docs/`; plugin `lean-rules/plugins/lean-rules/`; tests `lean-rules/tests/test_lean_rules.py`; CI `.github/workflows/verify.yml`; marketplace `.claude-plugin/marketplace.json`. Test command: `python lean-rules/tests/test_lean_rules.py`.
9. Watch out: not run: a green CI run; install from a clean machine; the interactive pop-up label (`-p` mode denies an ask); Windows. git-guard.sh is 8,503 of 8,600 bytes. `bash -c "cd x && git reset --hard"` is not caught (the closing quote stays on the last word).
