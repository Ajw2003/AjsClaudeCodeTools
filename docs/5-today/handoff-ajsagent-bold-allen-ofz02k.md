# Handoff: ajsagent/bold-allen-ofz02k

## What the work is for
Make the lean-rules plugin enforce its Iteration Loop (Research, Documentation, Implementation, Review, each by its agent, with aj's approval between) instead of relying on advice text the Manager can ignore.

## Where it stands
Research step done: `docs/research/lean-rules-loop-enforcement-2026-12-08.md`. Only git-guard enforces anything today. Recommended design: a per-project stage state, a stage reminder on every prompt, and a pre-tool gate refusing the Manager's own source-code reads and edits.

## The next step
aj answers five choices: reverse decision 6 (advice only), gate scope, approval words, override phrase, block general-purpose spawns. Then the lean-rules:documentation agent writes the spec.

## What is unverified
Whether main-thread hook payloads lack `agent_id` (from docs only, not a live run). The Agent tool input schema. The 156-case test pass was reported by the research agent, not re-run by the Manager.

## Issue numbers
None yet.
