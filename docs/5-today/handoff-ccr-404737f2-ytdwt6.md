# Handoff: ccr-404737f2-ytdwt6 (plugin hardening lane C, enforce and trim)

## What the work is for

Plugin hardening lane C (#676, with #680 as the enforce-and-trim parent). Four new checks make unenforced rules observable, the wait rule is reclassified as watched, and the session-start rule text is trimmed in measured steps with every rule kept. The design is in `docs/4-systems/rule-enforcement.md`.

## Where it stands

Pull request 687 (plugin hardening lanes A, B and C, plugin 2.97.0) is merged into `main`; aj skipped the optional fifth trim cut. This branch is `main` plus the QA material for the feature "plugin hardening rule enforcement and trim" under `docs/qa/plugin-hardening-rule-enforcement-and-trim/`: criteria C1 to C7, `drive.py`, an independent acceptance round 1 (all seven pass; its findings are in `round-1-findings.md`), deviation D1 in the ledger (C7 compares with the pre-trim commit 7708b46e instead of a fixed 13,592, because the inject size differs by environment: 13,803 now against 14,531 before, a saving of 728), and a stamped `acceptance-stamp.json`. The QA page is built at `docs/plans/2026-12-07-plugin-hardening-rule-enforcement-and-trim-qa.html` and recorded in `.claude/house-rules-loop.json`; an editor helper is checking its wording. Issues #680 to #686 still say `in progress`.

## The next step

1. Apply the editor's wording fixes to `docs/qa/plugin-hardening-rule-enforcement-and-trim/qa-page.json`, rebuild with `make_page.py build ... --out docs/plans/2026-12-07-plugin-hardening-rule-enforcement-and-trim-qa.html`, publish the page as a private artifact and link it.
2. Set issues #680 to #686 to `needs review` (this starts QA), then open a docs-only pull request for the QA material (`Refs #680`, never Closes).
3. aj answers "QA passed: plugin hardening rule enforcement and trim" or "QA failed: ..." in aj's own message; aj's earlier "pass the qa once it's done and tested" does not name the feature, so it was not treated as the phrase.

## What is unverified

`tools/verify_tools.py` exits 0 on this tree. Check 1 was tested only for `package.json`; check 2 uses a hand-built transcript fixture and whether a subagent sees the parent transcript is unconfirmed; check 3's task-name match was never seen in a real notification; check 4 misses a `<<-` heredoc and non-bash fences and counts a `<tag>` inside a quoted string. The measured sizes come from `tools/measure_footprint.py --repo` plus running the showrule hook. Windows was not tested, and no CI run exists until a pull request opens.

## The issue numbers

#673 (parent), #676 (lane C), #680 (enforce and trim), #681, #682, #683, #684, #685, #686; #677 to #679 are the earlier rule-text steps.
