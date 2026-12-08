# Handoff: lean plugin rewrite, final checks and Reviewer pass remain

## What the work is for
Replace the slow house-rules plugin with a much smaller plugin (`lean-rules`) built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
The plugin is built and matches its docs. git-guard now runs on every Bash and PowerShell call (no `if`). `python lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS (135 cases)`. Live check 7 passes (headless run: the guard fired on `echo x > notes.txt`, the command was refused, `notes.txt` unchanged). System-doc status lines now copy the roadmap percentages.

## The next step
1. Re-run live check 3 (force-push asks first) in a scratch repo with only lean-rules loaded: `claude -p --setting-sources project --plugin-dir <plugin> ...` from the scratch repo. It was not run this session because the house-rules destructive guard refuses any command that contains a force-push.
2. Spawn the Reviewer for the final Pass or Fail.
3. Ask aj whether to open a pull request so CI runs.

## What is unverified
Live check 3 after the change; the interactive pop-up label (`-p` mode denies an ask, so only the refusal is seen); a green CI run (runs only on a pull request); a clean-machine install; Windows. Timings are from the cloud sandbox.

## The issue numbers
None yet. Issues are created once the build plan is approved.
