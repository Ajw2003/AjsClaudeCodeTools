# Handoff: lean plugin rewrite, Documentation step waiting on approval

## What the work is for
Replace the slow house-rules plugin with a new, much smaller plugin built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
The plugin is built to the approved docs (commit `51ccb18`): 14 files, 36,148 bytes, `RESULT: PASS (134 cases)` re-run by the Manager, hooks 2-15 ms. Live checks 1-6 pass; live check 7 fails: Claude Code's `if` filter does not start git-guard for a plain `>` redirect. The user is asked to pick a fix (a: run git-guard on every Bash call, suggested; b: add echo/printf/cat filters; c: leave the gap) and to approve three spec departures.

## The next step
Apply the user's choice for live check 7 (Documentation agent updates the spec, Implementation agent builds it), re-test, then the Reviewer gives the final pass or fail.

## What is unverified
No CI run (runs only on a pull request). No clean-machine install. Not tested on Windows. Timings are from the cloud sandbox.

## The issue numbers
None yet. Issues are created once the build plan is approved.
