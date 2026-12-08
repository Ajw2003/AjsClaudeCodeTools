# Handoff: ajsagent/bold-allen-ofz02k

Updated 2026-12-08 because aj's account is near its usage limit; aj's other account picks this up.

## What the work is for
Make the lean-rules plugin (`lean-rules/plugins/lean-rules/`) enforce its Iteration Loop (Research, Documentation, Implementation, Review, each by its lean-rules agent, with aj's approval between) instead of relying on advice text the Manager can ignore. In a real session the Manager read game code itself instead of spawning the research agent.

## Where it stands
Research step done: `docs/research/lean-rules-loop-enforcement-2026-12-08.md`, fact-checked by the reviewer in `docs/research/lean-rules-loop-enforcement-2026-12-08-review.md` (5 of 7 claims verified, meta-file path wrong, 8 design holes, including the Manager reading or editing through Bash and writing the stage-state file itself). Only git-guard enforces anything today.

## The next step
Live test done (`docs/research/lean-rules-agent-id-live-test-2026-12-08.md`): main-thread hook payloads lack `agent_id`, subagent payloads carry it. aj answers the five design choices (reverse decision 6, gate scope, approval words, override phrase, block general-purpose spawns); then the lean-rules:documentation agent writes the spec.

## What is unverified
Nested and background subagents, other agent types, and `--agent` sessions were not live-tested. Why `--allowedTools "Read Agent"` let a read-only Bash call run. The marketplace name in the plugin meta file.

## Issue numbers
None yet.
