# Handoff: lean plugin rewrite, Documentation step waiting on approval

## What the work is for
Replace the slow house-rules plugin with a new, much smaller plugin built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
Research and Documentation are approved (gate answers Q1-Q6 a, Q7 b, recorded in `lean-rules/docs/decisions-log.md`, commit `62bb7b5`). The git-check spec now also asks before shell overwrites or moves onto uncommitted files (Q7b). One proposal is open: D-DOC-14, whether the check also covers the Write and Edit tools (suggested: no). Nothing is built.

## The next step
Record the user's D-DOC-14 answer, then start the Implementation agent on `lean-rules/plugins/lean-rules/` and `lean-rules/tests/` strictly from the docs.

## What is unverified
All timings come from the 4-core Linux cloud sandbox, not aj's machine. Token counts are characters divided by 4; no real token count was run. The new design's figures come from a throwaway prototype in the scratchpad, not a built plugin. The old plugin's autosave hook pushed an early draft of the research log as `7eefa31 wip: autosave`; the corrected version is `d7a77cc`.

## The issue numbers
None yet. Issues are created once the build plan is approved.
