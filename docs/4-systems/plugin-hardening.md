# Plugin hardening: guards that act on what a command does, and a lighter daily cost

**Owns:** the three-lane fix of the 2026-12-06 enforcement review: which guard, check and rule text changes,
who builds it, and how the lanes merge.
Status: design approved 2026-12-06 as "Design approved: plugin hardening"; **not built yet** (Plan stage).
Plan page: `docs/plans/2026-12-06-plugin-hardening-plan-v2.html`. Findings, with a re-run result beside each
serious one: `docs/qa/review-ajsclaudecodetools-2026-12-06/report.md` (reviewers R1, R2 and R4).

## The problem

Most guards match words in the command text. Other spellings of a forbidden action slip through
(`git push -fu`, `git push origin +branch`, a git alias, a Python `subprocess` or `os.remove`), and harmless
commands that merely contain a listed word are refused (`grep foo scripts/verify.py`, `echo pytest`). The
end-of-reply checks add cost on ordinary replies: the roadblock judge starts a model call on every reply
(measured 3.3 s), and positive statements such as "pytest is installed" are blocked as roadblocks.

## The design

| Lane | Account | Owns | What changes |
|---|---|---|---|
| A, guards | 1 | `safe_git.py`, `waits.py`, `bigfiles.py`, new `githooks.py`, `rules/waits.json`, `hook.py`, `hooks.json`, `verify.py`, `checks/safe_git.py`, `checks/common.py` | git's own `pre-commit` and `pre-push` hooks in aj's repos (autosave refs under `refs/house-rules/saves/` let through); the routes those hooks miss; deletes and overwrites; the full-rewrite guard; GitHub routes and credit; matching a long runner only as the command; the handoff block only where `docs/5-today/` and a remote exist. Lane A also merges. |
| B, end-of-reply checks and the edit lock | 2 | `core.py`, `design_loop.py`, `writing.py`, `scripts/clarity.py`, `checks/core.py`, `checks/design_loop.py`, `checks/writing.py` | judge only after a phrase hit; negative phrases only; real proof for success claims; the edit lock opt-in per repo, refusing shell writes of source when on; issue guards on every route; quieter defaults; `HOUSE_RULES_PROFILE=lite`. |
| C, rules text and cost | 3 | `rules/`, `output-styles/`, `docs.py`, `delegation.py`, `checks/docs.py`, `checks/delegation.py` | rule text that matches the code; the `checks.json` map; a keep, change and drop list for aj before any rule text is cut (aim: 18,581 to 11,000 characters); quiet outside aj's repos; a documented production profile. |

Shared files: `CHANGELOG.md` and `docs/5-today/Today.md` merge with git's built-in union driver
(`.gitattributes`), tested in a scratch repo on 2026-12-06 (two branches' top lines merged, exit 0). Each merge
ends by removing paragraphs the union doubled. `.claude/house-rules-loop.json` conflicts on merge; lane A keeps
its own copy. Lanes B and C ask for changes to lane A's files in `docs/qa/plugin-hardening/lane-<x>-requests.md`.

Order: the three lanes build at once; when A and B are done, B merges into A; C merges the result and fixes rule
text against the merged code; C merges into A; A bumps the version once and opens one pull request.

## Lane C: what aj approved for the rule text (2026-12-06)

aj answered the merged lane C page (`docs/plans/2026-12-06-plugin-hardening-lane-c-next-step.html`) with 1A, 2A and 3A:

- **1A:** apply all 21 findings of the rule-by-rule review, in place. The six-handover-items finding and the plan-text note wait for the sync step. Findings that need code in lane A's or lane B's files go in `docs/qa/plugin-hardening/lane-c-requests.md`.
- **2A:** a cloud session delivers a page by publishing it as an artifact and also sending the file, which is what the end-of-reply check asks for today. No check changes.
- **3A:** the five trims of the second cut list, with every rule staying in the session-start text. The cut list estimated about 11,600 characters; the measured result is **14,093** (inject 8,694 from `tools/measure_footprint.py --repo`, showrule 3,892 from running the hook, standards 1,507), down from 15,666, so the aim of 11,000 is missed by about 3,100. The trims saved about 1,570 of the 4,070 estimated, because several cuts were pinned by checks or not held by a detail file. No rule moves to a detail file.

Rule text is edited in place, never rewritten whole. The vendored standards copy loses Naming and Comments, so the same cut is also needed in aj's `Ajw2003/Coding-Standards` repo before the next sync, or the sync undoes it. Each hook's injected text stays under Claude Code's 10,000-character per-hook limit (`house_rules/core.py:57`).

## Not in this design

R1 findings 5 to 10 and 12 to 14; R2 findings 13, 16, 18, 19, 20 and 22; R4 findings 9, 10, 17 and 18. The
"read it, don't guess it" proposal waits on aj's pick of option 1, 2 or 3.
