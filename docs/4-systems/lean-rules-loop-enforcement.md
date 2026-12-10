# lean-rules loop enforcement

**What it is.** A hook gate for the lean-rules plugin that stops the main agent (the "Manager") reading or editing project source itself, and makes it run the Iteration Loop (Research, Documentation, Implementation, Review) through the lean-rules agents, with the user's approval between stages.

**Where the spec lives.** The full spec is `lean-rules/docs/systems/loop-enforcement.md`, roadmap row F11 in `lean-rules/docs/roadmap.md`. It is not copied here: lean-rules keeps its own docs so the plugin stands alone (`lean-rules/docs/decisions-log.md`, "Plugin is for anyone").

**Status.** Design approved 2026-12-08 (`docs/6-decisions/Decisions.md`). Not built. Issues: #690, steps #691 to #694. The build adds `lean-rules/plugins/lean-rules/scripts/loop-gate.sh`, entries in `lean-rules/plugins/lean-rules/hooks/hooks.json`, one sentence in `lean-rules/plugins/lean-rules/rules/rules.md`, and tests E1 to E137 in `lean-rules/tests/test_lean_rules.py`.

**Evidence it rests on.** `docs/research/lean-rules-loop-enforcement-2026-12-08.md`, its review `docs/research/lean-rules-loop-enforcement-2026-12-08-review.md`, and the live test `docs/research/lean-rules-agent-id-live-test-2026-12-08.md` (one run: main-agent hook data carries no `agent_id`; helper-agent data does).
