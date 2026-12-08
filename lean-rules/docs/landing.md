# lean-rules

Status: documented, not built. Every feature 0% ([roadmap.md](roadmap.md)).

## What it is

A small, fast Claude Code plugin. It gives Claude a fixed set of working rules at every session start; two ways of working (standard, with three approval stops, and unattended); a git-safety check that cannot be switched off; living project docs; and five helper agents. It is written for a user who wants explicit, plain answers with nothing left to guess.

## Terms

- **Hook**: a command Claude Code runs by itself at a fixed moment (session start, each prompt, before a tool, end of a reply).
- **Skill**: instructions Claude loads only when needed.
- **Agent**: a separate Claude worker started for one job. The main Claude is the **Manager**.
- **Iteration Loop**: Research → approval → Documentation → approval → Implementation → approval → Final Pass/Fail.

## Using it

- **Standard mode** (default): Claude follows instructions strictly, asks when anything is unclear, and stops for approval after Research, Documentation and Implementation. Each approval request is a short plain summary in chat with numbered options; reply with the number.
- **Unattended mode**: start or end the prompt with `run unattended` (any case), e.g. `Run unattended: add dark mode.` Claude skips the approval stops, decides alone, logs every decision in `docs/decisions-log.md`, works until the goal is done, then summarises the work and its own decisions. Claude Code permission pop-ups and git-guard still apply.
- **Change an agent's model**: say it in chat, e.g. `use Opus for the reviewer`. Defaults: research haiku, documentation sonnet, implementation sonnet, reviewer opus, helper haiku.
- **Git safety**: risky git or delete commands show a permission pop-up with the reason; commits on `main` are blocked. No switch turns this off.

## Install

1. Add the marketplace (this GitHub repo): `claude plugin marketplace add <owner>/<repo>`.
2. Install: `claude plugin install lean-rules@<marketplace>`, where `<marketplace>` is the `name` in `.claude-plugin/marketplace.json`.
3. Run only one rules plugin at a time; disable any other with `claude plugin disable <name>`.
4. Windows: Git for Windows (Git Bash) is required; the hooks run in `sh`.
5. Start a new session. Check: ask "what are your rules?".

## Files

Plugin (shipped), `lean-rules/plugins/lean-rules/`:

| File | Purpose | System doc |
|---|---|---|
| `.claude-plugin/plugin.json` | Manifest | [marketplace-listing](systems/marketplace-listing.md) |
| `hooks/hooks.json` | All hook entries | each hook's doc |
| `rules/rules.md` | Rules text, injected at session start | [rules-injection](systems/rules-injection.md) |
| `scripts/unattended.sh` | Spots `run unattended` | [unattended-mode](systems/unattended-mode.md) |
| `scripts/git-guard.sh` | Git and delete safety | [git-guard](systems/git-guard.md) |
| `scripts/handoff-reminder.sh` | End-of-reply handoff nudge | [handoff-reminder](systems/handoff-reminder.md) |
| `agents/{research,documentation,implementation,reviewer,helper}.md` | The five agents | [agents](systems/agents.md) |
| `skills/living-docs/SKILL.md` | Doc formats | [living-docs-skill](systems/living-docs-skill.md) |
| `skills/coding-standards/SKILL.md` | Coding standards | [coding-standards-skill](systems/coding-standards-skill.md) |
| `skills/visual-check/SKILL.md` | Screenshot check | [visual-check-skill](systems/visual-check-skill.md) |

Not shipped: `lean-rules/tests/test_lean_rules.py` ([tests-and-ci](systems/tests-and-ci.md)); one step in `.github/workflows/verify.yml`; one entry in `.claude-plugin/marketplace.json`.

Docs, `lean-rules/docs/`: this file; [roadmap.md](roadmap.md); `systems/` (one per feature); [spec-rules-text.md](spec-rules-text.md) (rules text for approval); [learnings.md](learnings.md); [decisions-log.md](decisions-log.md); [CHANGELOG.md](CHANGELOG.md); [handoff.md](handoff.md); [open-questions.md](open-questions.md).

## Budget

Hard limits (checked by test S5): ≤ 15 files, ≤ 40,960 bytes. Exact texts are measured; scripts and hooks.json are caps.

| Shipped file | Planned bytes |
|---|---|
| `.claude-plugin/plugin.json` | 260 |
| `hooks/hooks.json` | ≤ 4,200 |
| `rules/rules.md` | 2,995 |
| `scripts/unattended.sh` | ≤ 900 |
| `scripts/git-guard.sh` | ≤ 5,500 |
| `scripts/handoff-reminder.sh` | ≤ 1,800 |
| `agents/research.md` | 1,204 |
| `agents/documentation.md` | 1,343 |
| `agents/implementation.md` | 1,307 |
| `agents/reviewer.md` | 1,271 |
| `agents/helper.md` | 695 |
| `skills/living-docs/SKILL.md` | 2,743 |
| `skills/coding-standards/SKILL.md` | 10,123 |
| `skills/visual-check/SKILL.md` | 1,527 |
| **14 files** | **≤ 35,868** |

Runtime targets: session start ~4 ms and ~750 tokens of rules plus ~1,750 chars of agent/skill descriptions; each prompt ~4 ms, 0 tokens unless triggered; non-risky Bash 0 ms; risky Bash ≤ 20 ms; reply end ≤ 30 ms.

## Maintenance rules

- Every change to a shipped file bumps `version` in `plugin.json`.
- Every change keeps `python lean-rules/tests/test_lean_rules.py` passing and updates the matching system doc, roadmap row and CHANGELOG.
