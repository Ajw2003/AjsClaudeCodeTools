# Handoff: AjsAgent/gifted-franklin-3r0xwh (plugin hardening, lanes A, B and C on one branch)

## What the work is for

Plugin hardening (parent issue #673). Lane A (#674) makes the guards act on what a command does, lane B (#675) hardens the end-of-reply checks and the edit lock, and lane C (#676) makes the rule text match the code and cuts the session-start text to 11,000 characters or fewer.

## Where it stands

This branch is `AjsAgent/hardening-rules` (lane C) with `AjsAgent/hardening-guards` (lanes A and B already merged) merged in. The one conflict was in `docs/qa/plugin-hardening/ledger.md`: both lanes numbered their choices K1 onward, so lane C's rows are now KC1 to KC13. At aj's request the foreground wait limit stays 60 seconds, so lane A's raise to 600 was reverted (`rules/waits.json`, `house_rules/waits.py`, the wait cases in `checks/safe_git.py`, three docs); that choice is row KC14 in the ledger. Lane A's other wait changes stay, including letting a foreground long runner with no timeout through.

## The next step

aj answers the three questions on the merged lane C page (`docs/plans/2026-12-06-plugin-hardening-lane-c-next-step.html`: the 21 review findings and the five trims of the second cut list; the two older pages it replaces are still in `docs/plans/`). Then lane C edits the rule text in place: cut it from 15,666 characters toward 11,000, name git's own hooks and `HOUSE_RULES_GITHOOKS`, run verify, re-measure and push. Open question for aj: should a foreground long runner with no timeout be refused again, now that the limit is back at 60 seconds?

## What is unverified

Run on this merged branch and passing: verify parts core, docs, writing and safe_git. Not confirmed: parts delegation, make_page and design_loop (the installed 60-second guard cut each run off), the full verify.py run, and `tools/verify_tools.py`. Run each part alone with `--parts`. Git's own hooks were only tested in fixture repos, and Windows was not tested.

## The issue numbers

#673 (parent), #674 (lane A), #675 (lane B), #676 (lane C).
