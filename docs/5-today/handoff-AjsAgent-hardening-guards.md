# Handoff: AjsAgent/hardening-guards (plugin hardening, lanes A and B merged)

## What the work is for

Lane A of plugin hardening (issue #674, parent #673): the guards act on what a command does, not on its
words. The plan is `docs/plans/2026-12-06-plugin-hardening-plan-v2.html`, lane A; the findings are in
`docs/qa/review-ajsclaudecodetools-2026-12-06/report.md`.

## Where it stands

Built and tested. Every route named in the done-criteria has a case in
`claude-house-rules/plugins/house-rules/scripts/checks/safe_git.py` (titles start "hardening:"), written
failing first (commit `f9a72d9`) and passing now. What changed is listed in `docs/4-systems/guards.md`,
section "Plugin hardening, lane A (#674)". Decisions K1 to K14 (lane A), KB1 to KB7 (lane B) and deviations D2 and D3 are in `docs/qa/plugin-hardening/ledger.md`. D3 touched
lane B's `checks/design_loop.py` in two marked lines; kept in the merge.
Old cases that asserted the replaced behaviour (the `allow` decision, the 60-second limit, a lone `&`
allowed, "untracked means mine") were updated to the new behaviour. The `noask` cases now run in a
fixture folder, so this repo's own Build stage no longer fails them.

## The next step

Lane B is merged here and its three requests are applied (GitHub-tool pull request bodies refuse closing
words; the test reply says "finished and pushed"). Full `verify.py` passed 1929 of 1929 and
`tools/verify_tools.py` 73 of 73. Lane C is next: `rules/detail/waits.md` still says the foreground limit
is 60 seconds and that a long runner with no timeout counts as over 60 seconds; the code now uses 600
seconds and refuses a long runner only in the background. The rule text should also name git's own hooks
and `HOUSE_RULES_GITHOOKS`. The plugin version is bumped once, in merge prompt 2.

## What is unverified

Git's own hooks were tested in fixture repos with `CLAUDECODE=1`, not yet in a live session after a
plugin install. Windows was not tested (no Windows machine here): the hooks are POSIX `sh`, which Git for
Windows runs, but that is not checked.

## The issue numbers

#673 (parent), #674 (this lane), #675 (lane B), #676 (lane C).
