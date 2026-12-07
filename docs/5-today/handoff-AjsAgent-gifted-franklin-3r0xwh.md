# Handoff: AjsAgent/gifted-franklin-3r0xwh (plugin hardening, lanes A, B and C on one branch)

## What the work is for

Plugin hardening (parent issue #673). Lane A (#674) makes the guards act on what a command does, lane B (#675) hardens the end-of-reply checks and the edit lock, and lane C (#676) makes the rule text match the code and cuts the session-start text to 11,000 characters or fewer.

## Where it stands

This branch is `AjsAgent/hardening-rules` (lane C) with `AjsAgent/hardening-guards` (lanes A and B) merged in; the ledger's lane C rows are KC1 to KC16. The foreground wait limit stays 60 seconds at aj's request (row KC14). aj answered the merged lane C page with 1A, 2A and 3A: apply all 21 review findings, publish the page and also send the file, and make the five trims with every rule kept (about 11,600 characters against the aim of 11,000). Planning is done: the systems section is in `docs/4-systems/plugin-hardening.md` and issues #677, #678 and #679 sit under #676. The build plan is approved (aj, 2026-12-06) issue #677 (the 21 findings) is applied and committed, with a findings table at `docs/qa/plugin-hardening-lane-c-rule-text/findings-table.md`; issue #678 (the five trims) is applied. The measured session-start size is 14,093 characters (inject 8,694, showrule 3,892, standards 1,507), not the estimated 11,600, so the aim of 11,000 is missed by about 3,100.

## The next step

Update (2026-12-07): aj repeated the design approval after a resume; it is now in Decisions.md. Still waiting on "Build plan approved: plugin hardening rule enforcement and trim" before step 1 (#685).

Update (before that): the build plan page is reviewed (13 findings applied; stamped open-risks, 1 round), published and sent. It waits for aj's "Build plan approved: plugin hardening rule enforcement and trim". Then build step 1 (#685) in a worktree, test first, one builder at a time. Two plan choices were logged as ledger row K2 and are open to aj's override: checks 1 and 3 match fixed word lists, and the trim's fifth cut is optional and waits for steps 2 and 3.

Update (previous): the Plan stage is written. Systems doc `docs/4-systems/rule-enforcement.md`, issues #680 (parent) and #681 to #686 (four checks, the waits reclassification, the trim), and the build plan page `docs/plans/2026-12-06-plugin-hardening-lane-c-enforce-and-trim-build-plan.html` exist; a reviewer is checking the page. When it reports, apply its findings, rebuild with `--reviewed`, publish and send the page, and wait for "Build plan approved: plugin hardening rule enforcement and trim". Then build step 1 (#685) first, one builder at a time in a worktree, test first. The file:line references in the systems doc come from a scout's read and were spot-checked only by function name.

Update (earlier): aj approved the enforce-and-trim design with "Design approved: plugin hardening rule enforcement and trim 1A 2A 3A". Plan stage now: write `docs/4-systems/rule-enforcement.md` from the scout's map of the extension points, file a parent issue and one child per check (labelled `AjsAgent created this` and `in progress`, under #676), build the plan page, and wait for "Build plan approved: plugin hardening rule enforcement and trim". No check code before that. The rule-text QA page and acceptance stamp are done; the size is measured at 14,283, not the 14,177 shown on the pages. Earlier text follows.

aj said unenforced rules get enforced and the rest measured and trimmed. The proposal page `docs/plans/2026-12-06-plugin-hardening-lane-c-enforce-and-trim.html` (four checks, waits reclassified, build-alone left as text, three questions) is published and waits for "Design approved: plugin hardening rule enforcement and trim". Until then, finish the rule-text Finish steps: the acceptance reviewer writes `docs/qa/plugin-hardening-lane-c-rule-text/round-1.md` and stamps it, then build the QA page. The measured size is now 14,177 (inject 8,778, showrule 3,892, standards 1,507). Earlier next step, kept for the record: ask aj what to do about the 3,100-character gap (a further cut list needs aj's approval). #679 is mostly done: git's own hooks are named, and verify parts core, docs, writing, delegation and safe_git pass with `tools/verify_tools.py` and `docs_drift.py`. Still to read: the make_page and design_loop parts (run in the background, results in the scratchpad's part-status.txt), then (sync with lanes A and B, name git's own hooks and `HOUSE_RULES_GITHOOKS`, verify, re-measure with `tools/measure_footprint.py`, push). The checks for the seven unenforced rules are not in this build. Decision to keep: NEEDS YOU stays as the roadblock record's label because the check requires it.

## What is unverified

Passing on this branch, each run alone: verify parts core, docs, writing, delegation and safe_git; `tools/verify_tools.py` exits 0; `docs_drift.py` finds 0 drifted citations. Not yet read: verify parts make_page and design_loop (each runs more than 60 seconds; started in the background). The measured size of the showrule hook came from running the hook, not from `tools/measure_footprint.py`, which does not measure it. Git's own hooks were only tested in fixture repos, and Windows was not tested.

## The issue numbers

#673 (parent), #674 (lane A), #675 (lane B), #676 (lane C).
