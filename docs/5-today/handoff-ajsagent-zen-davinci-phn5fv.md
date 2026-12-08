# Handoff: lean plugin rewrite, final checks and Reviewer pass remain

## What the work is for
Replace the slow house-rules plugin with a much smaller plugin (`lean-rules`) built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
The plugin is built and matches its docs. git-guard now runs on every Bash and PowerShell call (no `if`). `python lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS (135 cases)`. Live check 7 passes (headless run: the guard fired on `echo x > notes.txt`, the command was refused, `notes.txt` unchanged). System-doc status lines now copy the roadmap percentages. Pull request 689 is open and watched; its first CI run failed only at the version-bump step (changes under `docs/` need a house-rules plugin bump), fixed by bumping to 2.97.1.

## Reviewer verdict
Round 1 Fail (three silent gaps; aj chose option A). Round 2 Fail (my change-folder fix left later commands silent in subshells, after `||`, with `popd`, into quoted or `~` folders). Round 3 Fail (on Sonnet): commands after `if`, `then`, `do` and `else` were never checked, a gap from the start, and an absolute-path delete asked after an unfollowable folder change. All three rounds' findings are fixed and were reproduced first. `git-guard.sh` is 8,503 bytes (limit 8,600); `python lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS (156 cases)`; CI was green on `63416d5`. Known gaps still open (in the spec): `env -C dir cmd` and `sudo -u root cmd`, a folder change inside a quoted `bash -c` string, a backslash-escaped space, `>&file`. Each round found something deeper because the guard reads commands as text; the spec calls it a safety net, not a sandbox. Details: `lean-rules/docs/decisions-log.md`.

Model change (aj): the lean-rules reviewer agent defaults to `sonnet` (Opus on request or when the Manager judges the review needs it). The older `house-rules:reviewer` is still `opus`; I pass `model: "sonnet"` when spawning it. Changing that plugin's own default waits on aj.

## The next step
(Waiting on aj: merge pull request 689 once CI is green, or say "merge it".) aj accepted the guard as a safety net (decisions-log, "Accept the guard as a safety net"). To finish: (1) aj merges pull request 689 once CI on the head is green; (2) on aj's machine: update the marketplace, install `lean-rules@aj-house-rules`, uninstall `house-rules@aj-house-rules`, restart Claude Code; (3) re-run live check 3 and an install from GitHub; (4) optional later: Reviewer round 4 on the open gaps.

## Readme
`lean-rules/README.md` is written and pushed (769edf9): three slash commands (all skills, read from a real session), five agents, two trigger phrases, hooks, modes, git-guard, install steps, status. It sits outside the plugin folder because test S7 pins the plugin to 14 files.

## What is unverified
The decision page was not run through the page reviewer (aj turned house rules off for the session). Live check 3 after the change; the interactive pop-up label (`-p` mode denies an ask, so only the refusal is seen); a green CI run on the bumped head; a clean-machine install; Windows. Timings are from the cloud sandbox.

## The issue numbers
None yet. Issues are created once the build plan is approved.
