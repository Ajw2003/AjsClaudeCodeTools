# Handoff: lean plugin rewrite, final checks and Reviewer pass remain

## What the work is for
Replace the slow house-rules plugin with a much smaller plugin (`lean-rules`) built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
The plugin is built and matches its docs. git-guard now runs on every Bash and PowerShell call (no `if`). `python lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS (135 cases)`. Live check 7 passes (headless run: the guard fired on `echo x > notes.txt`, the command was refused, `notes.txt` unchanged). System-doc status lines now copy the roadmap percentages. Pull request 689 is open and watched; its first CI run failed only at the version-bump step (changes under `docs/` need a house-rules plugin bump), fixed by bumping to 2.97.1.

## Reviewer verdict
Final Fail on safety. Reproduced with working controls: git-guard stays silent for `rm "my notes.txt"`, for `cd ../r && git commit` on main from outside the repo, and for `sh -c "git status; git reset --hard"`. Details and line numbers: `lean-rules/docs/learnings.md`. Everything else passed (9 files byte-for-byte, budgets, hooks.json, 135 tests, CI green on 2df8bd2).

## The next step
0. aj decides how to fix the three gaps (options A, B, C on `docs/plans/2026-12-08-git-guard-gaps-decision.html`, published as an artifact) (a spec change; git-guard.sh has 3 spare bytes of 8,000), or accepts them in Known gaps.
1. Push the bump and read the new CI run (it also runs `verify_tools.py` and the lean-rules tests for the first time).
2. Re-run live check 3 (force-push asks first) in a scratch repo with only lean-rules loaded: `claude -p --setting-sources project --plugin-dir <plugin> ...` from the scratch repo. It was not run this session because the house-rules destructive guard refuses any command that contains a force-push.
3. Spawn the Reviewer for the final Pass or Fail.

## What is unverified
The decision page was not run through the page reviewer (aj turned house rules off for the session). Live check 3 after the change; the interactive pop-up label (`-p` mode denies an ask, so only the refusal is seen); a green CI run on the bumped head; a clean-machine install; Windows. Timings are from the cloud sandbox.

## The issue numbers
None yet. Issues are created once the build plan is approved.
