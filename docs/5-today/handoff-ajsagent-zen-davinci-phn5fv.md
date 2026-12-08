# Handoff: lean plugin rewrite, Documentation step waiting on approval

## What the work is for
Replace the slow house-rules plugin with a new, much smaller plugin built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
Research is approved. The Documentation step is done and trimmed: 18 files under `lean-rules/docs/` (69,170 bytes), committed as `265e285`. The rules text is 2,995 bytes. The docs name no person and no other plugin (grep checked). The user is asked to approve the rules text, 13 documentation-agent proposals (D-DOC-1 to 13 in `lean-rules/docs/decisions-log.md`) and 6 open questions (`lean-rules/docs/open-questions.md`). Nothing is built.

## The next step
Record the user's answers in `lean-rules/docs/decisions-log.md`, apply them to the docs, then start the Implementation agent.

## What is unverified
All timings come from the 4-core Linux cloud sandbox, not aj's machine. Token counts are characters divided by 4; no real token count was run. The new design's figures come from a throwaway prototype in the scratchpad, not a built plugin. The old plugin's autosave hook pushed an early draft of the research log as `7eefa31 wip: autosave`; the corrected version is `d7a77cc`.

## The issue numbers
None yet. Issues are created once the build plan is approved.
