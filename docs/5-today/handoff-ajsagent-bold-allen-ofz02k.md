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

Documentation step done (2026-12-08, second account): `lean-rules/docs/systems/loop-enforcement.md` (420 lines), decision-6 reversal and proposals D-LOOP-1 to D-LOOP-10 in `lean-rules/docs/decisions-log.md`, Q1-Q7 in `lean-rules/docs/open-questions.md`, roadmap F11, changelog line. An earlier 301-line draft from the first account is in git history at `7676649`; the newer file replaced it in the merge.

## The next step
Design approved 2026-12-08: 1A 2A 3A 4A 5A 7A; Q6 own answer, `helper` refused at every stage (recorded in `lean-rules/docs/decisions-log.md`; spec updated). Issues #690 (parent), #691 build, #692 tests, #693 live checks, #694 review.
1. aj approves the build plan page `docs/plans/lean-rules-loop-enforcement-build.html` (reviewed, 8 of 9 findings applied; published as a private artifact titled "lean-rules loop enforcement: build plan") by typing "Build plan approved: lean-rules loop enforcement".
2. Spawn `lean-rules:implementation` for #691 and #692, then live checks (#693), then `lean-rules:reviewer` Final Pass/Fail (#694).

## What is unverified
Whether a nested `claude -p` run can issue `/clear` and `/compact` (live check 11), and whether `--settings` with house-rules switched off really stops house-rules hooks in the nested run. Nested and background subagents, other agent types, and `--agent` sessions were not live-tested. Why `--allowedTools "Read Agent"` let a read-only Bash call run. The marketplace name in the plugin meta file. Two handoff notes exist (this one and `lean-rules/docs/handoff.md`) because each plugin demands its own; an unresolved clash.

## Issue numbers
#690 (parent), #691, #692, #693, #694.
