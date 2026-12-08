# Handoff: lean plugin rewrite, Documentation step running

## What the work is for
Replace the slow house-rules plugin with a new, much smaller plugin built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
Step 1 (Research) is approved. aj answered all 15 questions and the four follow-ups (7a 8b 11a 13a); all answers are recorded verbatim in sections F and F.1 of `docs/research/2026-12-08-lean-plugin-research.md`. Step 2 (Documentation) is running: a Documentation agent is writing the spec and the plugin's own living docs under `lean-rules/docs/`. Nothing is built.

## The next step
When the Documentation agent returns, check its files and numbers, commit them, then bring aj a plain summary and the full proposed rules text for approval. Implementation does not start before aj approves.

## What is unverified
All timings come from the 4-core Linux cloud sandbox, not aj's machine. Token counts are characters divided by 4; no real token count was run. The new design's figures come from a throwaway prototype in the scratchpad, not a built plugin. The old plugin's autosave hook pushed an early draft of the research log as `7eefa31 wip: autosave`; the corrected version is `d7a77cc`.

## The issue numbers
None yet. Issues are created once the build plan is approved.
