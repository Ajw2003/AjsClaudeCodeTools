# Handoff: lean plugin rewrite, research step done, waiting on aj

## What the work is for
Replace the slow house-rules plugin with a new, much smaller plugin built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
Step 1 of 4 (Research) is done. The research log is `docs/research/2026-12-08-lean-plugin-research.md`; the approval page is `docs/plans/2026-12-08-lean-plugin-research-gate.html`. It recommends Option 1 (one rules file, two tiny hooks, four agents, one docs skill) and asks aj 15 questions, each with a suggested answer. Nothing is built.

## The next step
Wait for aj to approve the research and answer the 15 questions. Then spawn the Documentation agent to write the specs and the four living docs, and stop again for approval.

## What is unverified
All timings come from the 4-core Linux cloud sandbox, not aj's machine. Token counts are characters divided by 4; no real token count was run. The new design's figures come from a throwaway prototype in the scratchpad, not a built plugin. The old plugin's autosave hook pushed an early draft of the research log as `7eefa31 wip: autosave`; the corrected version is `d7a77cc`.

## The issue numbers
None yet. Issues are created once the build plan is approved.
