# Handoff: ccr-404737f2-ytdwt6 (plugin hardening lane C, enforce and trim)

## What the work is for

Plugin hardening lane C (#676, with #680 as the enforce-and-trim parent). Four new checks make unenforced rules observable, the wait rule is reclassified as watched, and the session-start rule text is trimmed in measured steps with every rule kept. The design is in `docs/4-systems/rule-enforcement.md`.

## Where it stands

This branch is `AjsAgent/gifted-franklin-3r0xwh` (lanes A, B and C) fast-forwarded, plus the new work. All six enforce-and-trim steps are built and merged: #685 (wait rule watched), #681 (new dependency needs a free-first note, blocks once), #682 (first source edit needs an earlier docs Read, blocks once), #683 (reply after a notification names what prompted it, record only), #684 (no placeholders in a handed-over command, record only) and #686 (the four trim cuts). `rules/checks.json` lists only Build for a human working alone as unenforced. The trim saved 733 characters, not the estimated 1,800: session start went from 14,325 to 13,592 (inject 8,878, showrule 3,540, standards 1,174), so the retired aim of about 12,400 is also missed by about 1,200. The full `verify.py` passes all seven parts (core 301, safe_git 404, docs, design_loop, writing, delegation, make_page) and `docs_drift.py` finds 0 drifted citations. Full verification found and fixed three regressions the builders missed: three handlers swallowed errors silently, the docs-read check answered when it could not tell and so skipped every later edit gate (22 design_loop failures), and the trim dropped the pinned word "only" from the evidence rule.

## The next step

The Finish steps remain: the before-and-after pictures, the QA page built with `make_page.py` in QA mode and stamped by an acceptance reviewer, then setting the issues to `needs review` and waiting on aj's "QA passed" or "QA failed". Two choices wait on aj: whether to make the optional fifth trim cut (shrink Open source first and Read the docs first to a directive now the checks exist, about 445 characters before the saving is counted), and whether to open a pull request. Pull request 687 is open. Its first CI run failed only at the version-bump step (plugin files changed with `plugin.json` still 2.96.0); the plugin is now 2.97.0, the two switch-scopes cases that pinned 2.96.0 accept 2.96.0 or later, and the version check, the docs and design_loop cases, and the prompt-workshop and agent-router suites pass locally. Earlier commit: the changelog lines for checks 1 and 4 (`9e4f5032`), pushed. `.claude/house-rules-loop.json` still lists steps 2 to 10 open and needs the step checks run against this tree.

## What is unverified

`tools/verify_tools.py` exits 0 on this tree. Check 1 was tested only for `package.json`; check 2 uses a hand-built transcript fixture and whether a subagent sees the parent transcript is unconfirmed; check 3's task-name match was never seen in a real notification; check 4 misses a `<<-` heredoc and non-bash fences and counts a `<tag>` inside a quoted string. The measured sizes come from `tools/measure_footprint.py --repo` plus running the showrule hook. Windows was not tested, and no CI run exists until a pull request opens.

## The issue numbers

#673 (parent), #676 (lane C), #680 (enforce and trim), #681, #682, #683, #684, #685, #686; #677 to #679 are the earlier rule-text steps.
