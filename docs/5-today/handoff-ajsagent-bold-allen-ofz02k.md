# Handoff: ajsagent/bold-allen-ofz02k

Updated 2026-12-08 because aj's account is near its usage limit; aj's other account picks this up.

## What the work is for
Make the lean-rules plugin (`lean-rules/plugins/lean-rules/`) enforce its Iteration Loop (Research, Documentation, Implementation, Review, each by its lean-rules agent, with aj's approval between) instead of relying on advice text the Manager can ignore. In a real session the Manager read game code itself instead of spawning the research agent.

## Where it stands
Research step done: `docs/research/lean-rules-loop-enforcement-2026-12-08.md`, fact-checked by the reviewer in `docs/research/lean-rules-loop-enforcement-2026-12-08-review.md` (5 of 7 claims verified, meta-file path wrong, 8 design holes, including the Manager reading or editing through Bash and writing the stage-state file itself). Only git-guard enforces anything today.

Live test done (`docs/research/lean-rules-agent-id-live-test-2026-12-08.md`, one run, CLI 2.1.339): main-thread PreToolUse payloads carry no `agent_id`, including Bash; subagent payloads carry `agent_id` and `agent_type`. Research is approved.

aj's design decisions (2026-12-08), final:
1. Reverse lean-rules decision 6 (`lean-rules/docs/decisions-log.md:12`, "written instructions only") with a dated entry.
2. The gate blocks the Manager from reading AND editing source code itself; docs and `.md` stay open.
3. A stage advances on a numbered pick answering the Manager's approval question, or a message that is exactly "approved".
4. A phrase aj types lets one blocked turn through (exact phrase not yet chosen).
5. The Manager may not spawn a general-purpose (non lean-rules) subagent to do stage work.

Documentation step: `lean-rules:documentation` was started just before this handoff to write `lean-rules/docs/systems/loop-enforcement.md`, a decisions-log entry, a roadmap line and a changelog line. It may not have finished.

## The next step
1. Run `git status` and check whether `lean-rules/docs/systems/loop-enforcement.md` exists and is complete.
2. If missing or partial, spawn `lean-rules:documentation` again with the three research files, decisions 1-5 above, and the reviewer's 8 holes (Bash bypass via `cat`/`sed -i`; Manager editing the stage-state file; state keyed by `session_id`, out of git, surviving `/clear`, resume and compaction; fail-open vs fail-closed; loose approvals; subagents pass freely; unattended mode skips stops but not agents). Unresolved points come back as numbered questions with a suggestion.
3. Give aj a short plain summary and numbered options; wait for approval. Then `lean-rules:implementation`, approval, then `lean-rules:reviewer` Final Pass/Fail.

## What is unverified
Nested and background subagents, other agent types, and `--agent` sessions were not live-tested. Why `--allowedTools "Read Agent"` let a read-only Bash call run. The marketplace name in the plugin meta file. Two handoff notes exist (this one and `lean-rules/docs/handoff.md`) because each plugin demands its own; an unresolved clash.

## Issue numbers
None yet.
