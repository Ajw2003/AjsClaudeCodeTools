# lean-rules

Status: built (commit 51ccb18); loop enforcement (F11, `scripts/loop-gate.sh`) built 2026-12-08 as version 0.2.0, live checks 8-14 and the Reviewer pending; four further changes (git gap, quote-aware cutting, project code run by the new `tester` agent, size limits; decisions-log D-LOOP-14, 2026-12-10) are specified and not built; per-feature percent in [roadmap.md](roadmap.md).

A small, fast Claude Code plugin: fixed rules at every session start; standard mode (three approval stops) and unattended mode; an unswitchable git-safety check; living project docs; six helper agents. Manager = the main Claude; Iteration Loop = Research → approval → Documentation → approval → Implementation → approval → Final Pass/Fail.

## Using it

- Standard mode (default): asks when unclear; stops for approval after Research, Documentation and Implementation (short summary, numbered options).
- Unattended: start or end a prompt with `run unattended` ([unattended-mode](systems/unattended-mode.md)).
- Agent model: say `use Opus for the reviewer` ([agents](systems/agents.md)).
- Git safety: risky git, delete or overwrite commands are blocked with a safe alternative named (never a pop-up); commits on `main` are blocked ([git-guard](systems/git-guard.md)).
- Install: `claude plugin marketplace add <owner>/<repo>`, then `claude plugin install lean-rules@<marketplace>` (`name` in `.claude-plugin/marketplace.json`). Run one rules plugin at a time. Windows needs Git Bash (hooks run in `sh`). Check: ask "what are your rules?".

## Files

Shipped, under `lean-rules/plugins/lean-rules/`:

| File | System doc |
|---|---|
| `.claude-plugin/plugin.json` | [marketplace-listing](systems/marketplace-listing.md) |
| `hooks/hooks.json` | each hook's doc |
| `rules/rules.md` | [rules-injection](systems/rules-injection.md) |
| `scripts/unattended.sh` | [unattended-mode](systems/unattended-mode.md) |
| `scripts/git-guard.sh` | [git-guard](systems/git-guard.md) |
| `scripts/handoff-reminder.sh` | [handoff-reminder](systems/handoff-reminder.md) |
| `scripts/loop-gate.sh` | [loop-enforcement](systems/loop-enforcement.md) |
| `agents/{research,documentation,implementation,reviewer,helper,tester}.md` (`tester.md` specified, not built) | [agents](systems/agents.md) |
| `skills/living-docs/SKILL.md` | [living-docs-skill](systems/living-docs-skill.md) |
| `skills/coding-standards/SKILL.md` | [coding-standards-skill](systems/coding-standards-skill.md) |
| `skills/visual-check/SKILL.md` | [visual-check-skill](systems/visual-check-skill.md) |

Not shipped: `lean-rules/tests/test_lean_rules.py` ([tests-and-ci](systems/tests-and-ci.md)); a step in `.github/workflows/verify.yml`; an entry in `.claude-plugin/marketplace.json`.

Docs (`lean-rules/docs/`): [roadmap](roadmap.md), `systems/`, [spec-rules-text](spec-rules-text.md), [learnings](learnings.md), [decisions-log](decisions-log.md), [CHANGELOG](CHANGELOG.md), [handoff](handoff.md), [open-questions](open-questions.md).

## Budget

Hard limits (test S5): ≤ 16 files (user, D-LOOP-14; was 15), ≤ 44,032 bytes (proposal, D-LOOP-14, needs the user's approval; was 40,960, which the new sizes below do not fit). Texts are measured; scripts, hooks.json and the three files marked "new limit" are caps. The "new limit" sizes are estimates until the Implementation agent measures them.

| Shipped file | Bytes |
|---|---|
| `plugin.json` | 260 |
| `hooks/hooks.json` | ≤ 1,800 |
| `rules/rules.md` | 3,168 now; new limit ≤ 3,600 (about 3,533 expected) |
| `scripts/unattended.sh` | ≤ 900 |
| `scripts/git-guard.sh` | ≤ 8,600 |
| `scripts/handoff-reminder.sh` | ≤ 1,800 |
| `scripts/loop-gate.sh` | 9,372 now; new limit ≤ 10,000 (estimate of the finished script: about 10,830, see loop-enforcement.md "Byte arithmetic") |
| `agents/research.md` | 1,070 |
| `agents/documentation.md` | 1,196 |
| `agents/implementation.md` | 1,201 |
| `agents/reviewer.md` | 1,170 |
| `agents/helper.md` | 586 |
| `agents/tester.md` | new limit ≤ 1,550 (about 1,493 expected) |
| `skills/living-docs/SKILL.md` | 2,743 |
| `skills/coding-standards/SKILL.md` | 5,980 |
| `skills/visual-check/SKILL.md` | 1,527 |
| 16 files | about 42,911 expected with the gate at 10,000 (43,035 with all three new limits reached); measured 40,425 for the 15 files before D-LOOP-14. The old line "≤ 40,399" was stale |

Runtime: session start ~4 ms and ~750 tokens of rules plus ~1,750 chars of agent/skill descriptions; each prompt ~4 ms, 0 tokens unless triggered; every Bash/PowerShell call ~14 ms (git-guard); reply end ≤ 30 ms.

## Maintenance

Every change to a shipped file bumps `version` in `plugin.json`, keeps `python lean-rules/tests/test_lean_rules.py` passing, and updates the system doc, roadmap row and CHANGELOG.
