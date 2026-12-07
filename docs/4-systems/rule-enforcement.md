# Rule enforcement: checks for the unenforced rules, then a measured trim

Status: designed and approved (aj, 2026-12-06: "Design approved: plugin hardening rule enforcement and trim 1A 2A 3A"). Check 1 is built (#681): `_dependency_guard` in `scripts/house_rules/safe_git.py` refuses a `git commit` once per session (marker file named like `_asked_path`'s, suffix `-depnote`) for a new manifest name with no `decide` row in the feature ledger mentioning free, open source, paid or licence; with no feature or ledger it logs "could not tell" and allows; `rules/checks.json` maps the rule to `guard`; cases `dependency:` in `scripts/checks/safe_git.py`. Check 2 (first source edit follows a docs read) is built in `_docs_read_once` (`scripts/house_rules/delegation.py`, called first by `event_commitgate`, #682): once-memory is a per-session marker file `house-rules-docsread-<session>` in the temp folder (the `_outdated_marker_path` pattern); the whole transcript scan took 42 ms on a 47 MB transcript with no Read lines, and runs only on the first source edit of a session; subagent edits are skipped. Check 3 is built (#683): `prompted_by_check` in `scripts/house_rules/core.py`, called from the end-of-reply dispatcher, writes a hook-log line (never blocks); `rules/checks.json` maps the rule to `handover`; cases "a reply to a notification" and "a turn a person opened" in `scripts/checks/core.py`. Check 4 (a handed-over command has no placeholders) is built in `placeholder_check` (`scripts/house_rules/core.py`, called in `event_handover`, #684): it writes a hook-log line and never blocks; cases `#684` in `scripts/checks/core.py`. Checks 1 to 4 are built. Part of plugin hardening lane C (#676). The page aj answered is `docs/plans/2026-12-06-plugin-hardening-lane-c-enforce-and-trim.html`.

## What aj chose

- **1A:** four checks, one per rule below.
- **2A:** checks 1 and 2 block once and then let the next try through; checks 3 and 4 only record in the hook log.
- **3A:** the 11,000-character aim is retired; the trim loop brings the session-start text to about 12,400, with every rule kept.

## The four checks

| Check | Rule it enforces | Where it runs | Signal | Action |
|---|---|---|---|---|
| 1. New dependency needs a free-first note | Open source first; paid is the last resort | `git commit` in the guard (`scripts/house_rules/safe_git.py:992`, `event_guard`; staged diff read near `:2147`, `_added_link_hit`) | A new name in a package manifest: package.json, requirements.txt, pyproject.toml, Cargo.toml, go.mod, Gemfile, composer.json, a .csproj or Unity's Packages/manifest.json. Exact. Then a decide row in `docs/qa/<feature>/ledger.md` that mentions the free options weighed. Approximate. | Block once. No design-loop feature means no ledger, so record "could not tell". |
| 2. First source edit follows a docs read | Read the docs first, then check them against the code | Pre-tool Edit and Write (`hook.py:311` `PRE_CHECKS`; source files classified by `design_loop.py:196` `_is_source_path`) | In a repo with a `docs/` folder, an earlier Read-tool call of a file under `docs/` in this session's transcript. Exact about the Read tool; `cat` and grep do not count. | Block once, naming the docs entry point. |
| 3. A reply after a notification says what prompted it | I say what prompted me | End of reply (`scripts/house_rules/core.py`, turn reader `_read_turn` at `:3596`) | The last user record of any origin was not from a person (`_is_genuine_user_message` `:3533`, `_is_relayed_prompt` `:2087`), and the reply names no cause. Approximate; needs a new reader because `_read_turn` skips non-human records. | Record only. |
| 4. A handed-over command has no placeholders | Deliver a whole workflow, not a starting point | The handover check (`hook.py:125` `event_handover`; fence patterns near `core.py:3424`) | Text matching `<[a-z][a-z0-9_-]*>` inside a shell fence, outside heredocs. The plugin's own `AjsAgent/<topic>` wording is skipped. Approximate. | Record only. |

Left as text: **Build for a human working alone.** The rule means plain structure and readable output; an `input()` prompt does not break it, so no honest signal exists. The reason goes in `rules/checks.json` under `unenforced`.

Reclassified, no new code: **Every wait has a done-test and a deadline** is already watched by the wait guard and the end-of-reply note on unchecked background runs (`docs/4-systems/wait-and-visual-checks.md`). Its entry moves out of `unenforced` in `rules/checks.json`, gets handler names under `sections` and a line under `covers`; otherwise `checks/docs.py` fails.

## What each check must prove before it is built

Each check is built test-first, one issue each, with verify cases in the same change:

- A pre-tool case, a Stop case and a handover case already exist to copy: `scripts/checks/safe_git.py:961`, `scripts/checks/core.py:1143` and `:1151`.
- Each check needs a case that fires and a case that must stay quiet (a version bump for check 1; a repo with no `docs/` for check 2; a turn a person opened for check 3; a redirect and a heredoc for check 4).
- A recording check writes to the hook log and is registered under `silent_by_design` or `covers` in `rules/checks.json` so the "nothing fails silently" rule holds.

## Decisions made in the plan review (2026-12-06, ledger row K2)

- Check 1 matches fixed words in a decide row: free, open source, paid, licence. Check 3 matches the words notification, prompted or background task, or the task name.
- Each of checks 1 to 4 also moves its rule out of `unenforced` in `rules/checks.json` (handlers under `sections`, a `covers` line; recording checks are registered too). A new verify case fails when a rule has handlers and is still listed as unenforced.
- Check 2 extends `commitgate` (`scripts/house_rules/delegation.py:1753`) and uses `_is_source_path`; its tests live in the `delegation` verify part.
- The trim's optional fifth cut (shrinking Open source first and Read the docs first) waits for checks 1 and 2; the other four cuts wait for nothing. Measure with `python tools/measure_footprint.py --repo`, because without `--repo` it measures the installed copy.
- The wait rule's handlers are `["guard", "handover"]` (`_wait_check`, `safe_git.py:931`; `handover_unchecked_waits`, `safe_git.py:2690`). The citations in `wait-and-visual-checks.md` are fixed in step 1.

## Open questions the build must settle, and how

1. Check 1 has no once-per-session refusal memory to reuse. The nearest are `core.py:2873` `_once_path` (one-message marker) and `safe_git.py:1904` `_asked_path`. The build picks one and says which.
2. Check 2 needs the whole transcript, not the 1 MiB tail `_read_turn` reads. Cost is checked against `docs/4-systems/hook-speed.md` before it ships.
3. Whether a subagent's edit sees the parent session's transcript is unconfirmed; the check skips subagent edits until a test shows otherwise.

## The trim loop

Sizes measured on 2026-12-06 with `tools/measure_footprint.py --repo` and by running the hooks: inject 8,884, showrule 3,892, standards 1,507, 14,283 in all. The loop makes one cut per step and re-measures with the same commands:

1. Show, don't tell, about 600 (estimate).
2. Write it so nothing is left to guess, about 500.
3. The standards copy, about 400.
4. Evidence and Commit, about 300.

Measured after cuts 1 to 4 (2026-12-07, same commands, from a baseline of 14,325: inject 8,926, showrule 3,892, standards 1,507): Show, don't tell saved 198 (estimate 600), Write it so nothing is left to guess 154 (500), the standards copy 333 (400), Evidence and Commit 48 (300). Final size **13,592** (inject 8,878, showrule 3,540, standards 1,174), 733 saved against the estimate of 1,800. The estimates were too high because each rule's wording was already tight and its meaning is pinned.

Estimated total about 1,800, landing near 12,400. After checks 1 and 2 exist, Open source first and Read the docs first (445 characters with headings) may shrink to a directive; the saving is counted per rule before it is quoted. Rules that only record keep their text, because no refusal message carries their detail. Pinned text stays: rule headings, the six handover items, `#### The card`, the stage phrases, deviate and park, and the `[HARD STOP]` list.

## Done when

Four check issues are closed with passing verify cases, `rules/checks.json` shows no rule as unenforced except Build for a human working alone, `verify.py` and `tools/verify_tools.py` pass, and the measured session-start size is reported after every trim.
