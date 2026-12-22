# Add a CHANGELOG.md

Status: **planned** — not implemented.
Date: 2026-08-31
Branch: `claude/changelog-planning-7a4c3f`

## Why

`plugin.json` carries a version (`1.2.1` today, bumped four times across 34 commits) and
nothing anywhere says what changed between those versions. The plugin is installed on other
devices with `claude plugin install` and force-updated with `tools/force-update.ps1`, so the
question "my copy says 1.1.0, what do I get by updating?" has no answer that isn't
`git log --oneline` plus guesswork.

It is also the one class of documentation this repo doesn't have. `CLAUDE.md` explains the
architecture as it stands now, the plugin README explains the hooks as they stand now, and
`docs/plans/` explains individual pieces of work. Nothing is a running record keyed to the
version number that users actually see.

## Settled decisions

| # | Decision |
|---|---|
| Q1 | **One `CHANGELOG.md` at the repo root**, not one per plugin. The marketplace manifest lives at the root, this is where a reader arriving from GitHub looks, and the repo ships exactly one plugin so a per-plugin file would just be the same content one directory deeper. If a second plugin is ever added, the sections gain a plugin prefix — no new file. |
| Q2 | **Keep a Changelog format, semver headings matching `plugin.json` exactly.** `## [1.2.1] — 2026-09-01` and so on, newest first, with `### Added / Changed / Fixed / Removed` under each. The version string is the contract with the reader, so it has to be the same string `plugin.json` publishes. |
| Q3 | **Backfill all four released versions** from git history rather than starting at "Unreleased" and leaving the past blank. The history is 34 commits with legible subjects; backfilling is a one-time hour and makes the file useful immediately instead of in six months. |
| Q4 | **An `## [Unreleased]` section at the top**, because there is already unreleased work — `a161d4b` (delegate-to-executor on `ExitPlanMode`) shipped after the 1.2.1 bump and is not in any released version. |
| Q5 | **Enforce it in `verify.sh`**, in the same change. This repo's rule is that a doc nobody checks goes stale — the architecture table already did, once. The check is narrow and mechanical (below). |
| Q6 | **No git tags.** The repo has zero tags today; adding a tagging convention is a separate decision about release process, not part of writing a changelog. Section headings stay unlinked — no `[1.2.1]: https://...compare` link block, since there is nothing to compare against. |
| Q7 | **Entries describe behaviour, not commits.** One line per user-visible change, not one line per commit. Several commits in the 1.1.0 window (`541b5c7`/`2b9a1d4`, the two "Split planning and execution across models") collapse to a single entry. Pure-docs and plan-file commits are omitted unless they changed what the plugin does. |

## The version windows, from history

Boundaries are the commits that bumped `version` in
`claude-house-rules/plugins/house-rules/.claude-plugin/plugin.json`:

| Version | Bumped at | Date | Commits in window |
|---|---|---|---|
| 1.0.0 | `b2b9bd0` | 2026-08-25 | 12 — the POSIX `sh` rewrite of guard/inject, the machine profile, `clean-install-test.ps1`, `install.ps1` verbose setting |
| 1.1.0 | `d4a3132` | 2026-08-26 | 12 — absorbing scope-guard, the hooks architecture rework (stateless `runnable.sh`, `guard.sh` field extraction, git verbs split), `force-update.ps1`, the `Stop` handover hook, `opusplan` model split |
| 1.2.0 | `fca2360` | 2026-08-27 | 3 — commit rule softened so one agreement covers the push |
| 1.2.1 | `05b5914` | 2026-09-01 | — handover check silenced when the reply is already correct |
| Unreleased | — | — | 1 — `a161d4b`, `delegate.sh` on `ExitPlanMode`, routing implementation to `@house-rules:executor` |

Note the 1.2.0 window contains `541b5c7` "Split planning and execution across models", a
duplicate subject of `2b9a1d4` in the 1.1.0 window. Read both diffs before writing that entry;
one of them is likely a re-land and only the effective one belongs in the file.

## The verify.sh check

One new step, in the same style as the existing CLAUDE.md-drift check at the end of the file.
It asserts three things and reports a single PASS/FAIL, accumulating reasons into one variable
the way `MODELDRIFT` and `DOCDRIFT` already do:

1. `CHANGELOG.md` exists at `$ROOT`.
2. The version string in `plugin.json` appears as a section heading in `CHANGELOG.md`.
   Extract it the way every other script here extracts a field — `grep -o '"version": *"[^"]*"'`
   then `sed` — and then `grep -q "^## \[$VERSION\]"`. This is the whole point: bumping the
   version without writing an entry fails the suite.
3. `CHANGELOG.md` does not contain an `## [Unreleased]` section with no content under it. An
   empty Unreleased heading is the shape a stale changelog takes first.

Constraints this check has to respect, all of them already load-bearing here:

- **`sh`, `grep`, `sed`, `awk` only.** No jq for reading `plugin.json`, same as everywhere else.
- **No hardcoded step number** in any doc — `verify.sh` computes `STEP` at runtime and the
  existing CLAUDE.md check *fails* if a check count is written down.
- The check goes in `verify.sh` only. It is not a hook: nothing about a changelog belongs in a
  `PreToolUse` guard, and there is no shell signature to match on.

## Docs that must change in the same commit

- **`CLAUDE.md` → "Where things live, and why"** gains a bullet for `CHANGELOG.md`: root-level,
  keyed to `plugin.json` versions, checked by `verify.sh`. Skipping this reproduces exactly the
  failure mode that section was written to prevent.
- **`claude-house-rules/README.md`** gets a one-line pointer to the changelog near the install
  instructions, so someone deciding whether to update can see what they'd get.

Both are pointers, not copies — same rule as the rules text itself.

## Steps, in order

1. Read the diffs for each version window (`git log -p b2b9bd0..d4a3132`, and so on) and draft
   the entries. Behaviour-level, not commit-level.
2. Write `CHANGELOG.md` at the repo root: Unreleased, 1.2.1, 1.2.0, 1.1.0, 1.0.0.
3. Add the check to `verify.sh`, immediately after the CLAUDE.md-drift check.
4. Update `CLAUDE.md` and the plugin README.
5. Run the suite. Then deliberately break it — temporarily bump `plugin.json` to `9.9.9` and
   confirm the new step reports FAIL, then revert. A check that has never failed has not been
   tested.
6. Mark this plan implemented.

## Ongoing rule this creates

From here on, a change that bumps `plugin.json` writes its `CHANGELOG.md` section in the same
commit. `verify.sh` enforces it, so the failure is loud rather than a habit that decays.

## Open question

**Does the version bump move to a release step, or stay ad-hoc?** Today versions are bumped by
hand, mid-branch, sometimes several commits before the work lands (`a161d4b` shipped after
1.2.1 was already stamped). The changelog makes that visible but doesn't fix it. Worth deciding
separately — and it's the same decision as Q6's tags.
