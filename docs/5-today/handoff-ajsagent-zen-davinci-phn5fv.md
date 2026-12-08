# Handoff: lean plugin rewrite, final checks and Reviewer pass remain

## What the work is for
Replace the slow house-rules plugin with a much smaller plugin (`lean-rules`) built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
The plugin is built and matches its docs. git-guard now runs on every Bash and PowerShell call (no `if`). `python lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS (135 cases)`. Live check 7 passes (headless run: the guard fired on `echo x > notes.txt`, the command was refused, `notes.txt` unchanged). System-doc status lines now copy the roadmap percentages. Pull request 689 is open and watched; its first CI run failed only at the version-bump step (changes under `docs/` need a house-rules plugin bump), fixed by bumping to 2.97.1.

## Reviewer verdict
Round 1: Final Fail on three silent git-guard gaps; aj chose option A (fix all three). Round 2: Final Fail again, on a regression my `cd` fix introduced (a `cd` in a subshell, after `||`, with `popd`, or into a quoted, `~` or variable folder left later commands silent). Fixed: `cd` is followed only when sure; otherwise later relative deletes, overwrites and commits ask (CD-UNKNOWN). `git-guard.sh` is 8,422 bytes (limit raised to 8,600); `python lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS (149 cases)`. Known gaps still open: a backslash-escaped space in a name, `>&file`, `--` in `git restore --staged`. Details: `lean-rules/docs/decisions-log.md`.

Model change (aj, this session): the lean-rules reviewer agent now defaults to `sonnet`; Opus on request or when the Manager judges the review needs it (decision 13 reversed). The older `house-rules:reviewer` is still `opus`; I pass `model: "sonnet"` when spawning it. Whether to change that plugin's own default waits on aj.

## The next step
1. Read the CI run on the pushed fix.
2. Run the Reviewer again (round 3, Sonnet) for Final Pass or Fail.
3. Re-run live check 3 (force-push asks first) in a scratch repo with only lean-rules loaded; the house-rules destructive guard refuses any command containing a force-push, so aj approves it or runs it by hand.

## What is unverified
The decision page was not run through the page reviewer (aj turned house rules off for the session). Live check 3 after the change; the interactive pop-up label (`-p` mode denies an ask, so only the refusal is seen); a green CI run on the bumped head; a clean-machine install; Windows. Timings are from the cloud sandbox.

## The issue numbers
None yet. Issues are created once the build plan is approved.
