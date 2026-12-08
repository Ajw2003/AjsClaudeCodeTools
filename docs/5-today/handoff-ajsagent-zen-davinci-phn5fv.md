# Handoff: lean plugin rewrite, research answered, four follow-ups open

## What the work is for
Replace the slow house-rules plugin with a new, much smaller plugin built around four goals: living documentation, two modes (standard with an approval-gated Iteration Loop and four sub-agents; unattended with logged decisions), plain neurodivergent-friendly output, and safe, checked work.

## Where it stands
Step 1 of 4 (Research) is done. The research log is `docs/research/2026-12-08-lean-plugin-research.md`; the approval page is `docs/plans/2026-12-08-lean-plugin-research-gate.html`. It recommends Option 1 (one rules file, two tiny hooks, four agents, one docs skill). aj answered all 15 questions; the answers are recorded verbatim in section F of the research log. Answers 7, 8, 11 and 13 left open points, asked in chat as four lettered questions (old rules to keep, how often the handoff note updates, exact or condensed rules text, how model overrides work and whether a fifth Haiku helper agent exists). Nothing is built.

## The next step
Wait for aj's letters on the four follow-up questions (7, 8, 11, 13) and record them in section F. Then spawn the Documentation agent to write the specs and the four living docs, and stop again for approval.

## What is unverified
All timings come from the 4-core Linux cloud sandbox, not aj's machine. Token counts are characters divided by 4; no real token count was run. The new design's figures come from a throwaway prototype in the scratchpad, not a built plugin. The old plugin's autosave hook pushed an early draft of the research log as `7eefa31 wip: autosave`; the corrected version is `d7a77cc`.

## The issue numbers
None yet. Issues are created once the build plan is approved.
