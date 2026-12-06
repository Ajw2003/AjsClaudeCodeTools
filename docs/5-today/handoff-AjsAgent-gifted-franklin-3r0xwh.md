# Handoff: AjsAgent/gifted-franklin-3r0xwh (plugin hardening, lanes A, B and C on one branch)

## What the work is for

Plugin hardening (parent issue #673). Lane A (#674) makes the guards act on what a command does, lane B (#675) hardens the end-of-reply checks and the edit lock, and lane C (#676) makes the rule text match the code and cuts the session-start text to 11,000 characters or fewer.

## Where it stands

This branch is `AjsAgent/hardening-rules` (lane C) with `AjsAgent/hardening-guards` (lanes A and B) merged in; the ledger's lane C rows are KC1 to KC16. The foreground wait limit stays 60 seconds at aj's request (row KC14). aj answered the merged lane C page with 1A, 2A and 3A: apply all 21 review findings, publish the page and also send the file, and make the five trims with every rule kept (about 11,600 characters against the aim of 11,000). Planning is done: the systems section is in `docs/4-systems/plugin-hardening.md` and issues #677, #678 and #679 sit under #676. No rule text is edited yet.

## The next step

aj types "Build plan approved: plugin hardening lane C rule text" (the plan is issues #677 to #679 and the approved page). Then: apply the findings (#677), the trims (#678), and update `checks/core.py` pins and `rules/checks.json` together with the text (#679), run each `verify.py` part and `tools/verify_tools.py`, re-measure with `tools/measure_footprint.py`, and push. Decision to keep: NEEDS YOU stays as the roadblock record's label because the check requires it.

## What is unverified

Run on this merged branch and passing: verify parts core, docs, writing and safe_git. Not confirmed: parts delegation, make_page and design_loop (the installed 60-second guard cut each run off), the full verify.py run, and `tools/verify_tools.py`. Run each part alone with `--parts`. Git's own hooks were only tested in fixture repos, and Windows was not tested.

## The issue numbers

#673 (parent), #674 (lane A), #675 (lane B), #676 (lane C).
