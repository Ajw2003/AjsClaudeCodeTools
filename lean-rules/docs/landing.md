# lean-rules

Status: built (commit 51ccb18); loop enforcement (F11, `scripts/loop-gate.sh`) built 2026-12-08 as version 0.2.0, live checks 8-14 and the Reviewer pending; four further changes (git gap, quote-aware cutting, project code run by the new `tester` agent, size limits; decisions-log D-LOOP-14, 2026-12-10) are specified and not built; per-feature percent in [roadmap.md](roadmap.md).

A small, fast Claude Code plugin: fixed rules at every session start; standard mode (two approval stops: the design and the end) and unattended mode; an unswitchable git-safety check; living project docs; a brainstorming step before specs; six helper agents. Manager = the main Claude; Iteration Loop = Research → Brainstorming → approval → Documentation → Implementation → Final Pass/Fail (up to 3 fix rounds) → approval (D-LOOP-18, 2026-12-13).

## Using it

- Standard mode (default): asks during brainstorming; stops for approval of the design and once at the end (short summary, numbered options); between them decides and logs ([brainstorming](systems/brainstorming.md)).
- Session mode: Claude asks on your first message: here or away (unattended), loop or no loop; answer with 1-4 or your own words; say so to change it later (D-MODE-1, 2026-12-18; [unattended-mode](systems/unattended-mode.md)).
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
| `scripts/loop-gate.sh` modes `prompt`, `end`, `start` (session mode question, D-MODE-1) | [unattended-mode](systems/unattended-mode.md), [loop-enforcement](systems/loop-enforcement.md) |
| `scripts/git-guard.sh` | [git-guard](systems/git-guard.md) |
| `scripts/handoff-reminder.sh` | [handoff-reminder](systems/handoff-reminder.md) |
| `scripts/loop-gate.sh` | [loop-enforcement](systems/loop-enforcement.md) |
| `agents/{research,documentation,implementation,reviewer,helper,tester}.md` (`tester.md` built 2026-12-10) | [agents](systems/agents.md) |
| `skills/living-docs/SKILL.md` | [living-docs-skill](systems/living-docs-skill.md) |
| `skills/coding-standards/SKILL.md` | [coding-standards-skill](systems/coding-standards-skill.md) |
| `skills/visual-check/SKILL.md` | [visual-check-skill](systems/visual-check-skill.md) |

Not shipped: `lean-rules/tests/test_lean_rules.py` ([tests-and-ci](systems/tests-and-ci.md)); a step in `.github/workflows/verify.yml`; an entry in `.claude-plugin/marketplace.json`.

Docs (`lean-rules/docs/`): [roadmap](roadmap.md), `systems/`, [spec-rules-text](spec-rules-text.md), [learnings](learnings.md), [decisions-log](decisions-log.md), [CHANGELOG](CHANGELOG.md), [handoff](handoff.md), [open-questions](open-questions.md).

## Budget

Hard limits (test S5): ≤ 16 files (user, D-LOOP-14; was 15), ≤ 46,080 bytes (user, approval of D-LOOP-14; was 40,960, which the new sizes below do not fit). Measured 2026-12-10 after the D-LOOP-14 build (bytes as stored in git, LF; this Windows disk shows more for the CRLF files).

| Shipped file | Bytes |
|---|---|
| `plugin.json` | 260 |
| `hooks/hooks.json` | ≤ 1,800 |
| `rules/rules.md` | 5,173 measured; limit ≤ 5,200 (D-MODE-1) |
| `scripts/git-guard.sh` | ≤ 8,600 |
| `scripts/handoff-reminder.sh` | ≤ 1,800 |
| `scripts/loop-gate.sh` | 14,870 measured; limit ≤ 15,000 (D-MODE-1) |
| `agents/research.md` | 1,070 |
| `agents/documentation.md` | 1,196 |
| `agents/implementation.md` | 1,201 |
| `agents/reviewer.md` | 1,170 |
| `agents/helper.md` | 586 |
| `agents/tester.md` | 1,493 measured; limit ≤ 1,550 |
| `skills/living-docs/SKILL.md` | 2,743 |
| `skills/coding-standards/SKILL.md` | 5,980 |
| `skills/visual-check/SKILL.md` | 1,527 |
| 16 files | 45,524 measured in git (45,729 on this Windows disk); was 40,425 for the 15 files before D-LOOP-14 |

Runtime: session start ~4 ms and ~750 tokens of rules plus ~1,750 chars of agent/skill descriptions; each prompt ~4 ms, 0 tokens unless triggered; every Bash/PowerShell call ~14 ms (git-guard); reply end ≤ 30 ms.

## Maintenance

Every change to a shipped file bumps `version` in `plugin.json`, keeps `python lean-rules/tests/test_lean_rules.py` passing, and updates the system doc, roadmap row and CHANGELOG.
