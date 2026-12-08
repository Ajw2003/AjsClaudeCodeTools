# Handoff: lean plugin rewrite, Documentation step waiting on approval

## What the work is for
Replace the slow house-rules plugin with a new, much smaller plugin built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
The plugin is built (commit `51ccb18`). The user chose fix a for live check 7 (git-guard runs on every Bash and PowerShell call, no `if` filter) and approved three spec departures; the spec says so (commit `b9176e7`). The Implementation agent is building that change and re-running the tests and live checks 3 and 7.

## The next step
Re-run the tests after the Implementation agent returns, commit, then spawn the Reviewer for the final pass or fail.

## What is unverified
No CI run (runs only on a pull request). No clean-machine install. Not tested on Windows. Timings are from the cloud sandbox.

## The issue numbers
None yet. Issues are created once the build plan is approved.
