# Production profile: running house rules quietly on a long job

Written by plugin hardening lane C (#676). It lists the switches that exist in the code today, so a person who wants fewer prompts and no model calls on every reply knows what to set. Each name was found in `claude-house-rules/plugins/house-rules/scripts/house_rules/`.

## What it is for

A production or unattended run wants the safety guards on and the day-to-day cost down. The review (`docs/qa/review-ajsclaudecodetools-2026-12-06/report.md`, Reviewer 4) found that "house rules off" leaves the roadblock judge, the goal check, the attribution check, the version check and the foreground wait cap running.

## Switches that exist today

Set each in the environment of the Claude Code process. Every one is read as "off" when set to `off`.

| Switch | Turns off | Keep on in production? |
|---|---|---|
| `HOUSE_RULES_ROADBLOCKS` | The end-of-reply roadblock check, which starts a model call on every reply | Off: saves about 3.3 seconds per reply |
| `HOUSE_RULES_GOALCHECK` | The goal check | Off |
| `HOUSE_RULES_LOOP` | The design loop and its edit lock | Off in a repo that is not using the loop |
| `HOUSE_RULES_DELEGATION` | Subagent announcements, verdicts and the subagent rules note | Off if you do not use helpers |
| `HOUSE_RULES_ATTRIBUTION` | The "credit Edens Agent" commit check | Off outside aj's repos |
| `HOUSE_RULES_WAITS` | The long-wait timeout rule | Off only if background commands are unchecked on purpose |
| `HOUSE_RULES_ISSUES` | The issue workflow: the parent-and-children issue check before code, and the closing-word guard on pull request text | Keep on in aj's repos; off elsewhere |
| `HOUSE_RULES_TRACE` | The decision traces in the hook log | Off to keep the log short |
| `HOUSE_RULES_HANDOFF` | The end-of-turn handoff-note check | Off outside aj's repos |

The safety guards (main-branch, force-push and delete checks) have no single switch and should stay on.

## Extra branch names the agent may commit to

Commits and pushes are refused on any branch whose name does not start with `AjsAgent/`, `claude/`, `ccr-` or `agent/`. Add more prefixes, comma-separated, with `HOUSE_RULES_OWNED_BRANCHES`, for example `HOUSE_RULES_OWNED_BRANCHES=work/,wip-`. The extras are added to the defaults and never replace them (`core.py:2313-2316`). This is a setting, not a code change.

## Not built yet

The plan gives lane B (#675) a single switch, `HOUSE_RULES_PROFILE=lite`, and a "house rules off" that also covers the judge, the goal check and the version check. Neither exists in the code yet (`HOUSE_RULES_PROFILE` appears in no script). When lane B merges, this page should be updated to name them.

## Unverified

The "Keep on in production?" column is my reading of what each switch does, from the code and the review. I did not run a real session with all of them set together; the review notes the same gap.
