# Handoff: lean plugin rewrite, Documentation step waiting on approval

## What the work is for
Replace the slow house-rules plugin with a new, much smaller plugin built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
Research and Documentation are approved, including D-DOC-14 option a (commit `cf691a8`). Step 3 (Implementation) is running: an Implementation agent (Sonnet) is building `lean-rules/plugins/lean-rules/` and `lean-rules/tests/` from the docs. Its files are not committed yet because they are unfinished.

## The next step
When the Implementation agent returns, re-run its tests and timings, commit, and bring the build to the user for approval; then the Reviewer gives the final pass or fail.

## What is unverified
All timings come from the 4-core Linux cloud sandbox, not aj's machine. Token counts are characters divided by 4; no real token count was run. The new design's figures come from a throwaway prototype in the scratchpad, not a built plugin. The old plugin's autosave hook pushed an early draft of the research log as `7eefa31 wip: autosave`; the corrected version is `d7a77cc`.

## The issue numbers
None yet. Issues are created once the build plan is approved.
