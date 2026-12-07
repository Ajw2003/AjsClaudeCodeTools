# Handoff: ccr-404737f2-ytdwt6 (plugin hardening lane C, enforce and trim)

## What the work is for

Plugin hardening lane C (#676, with #680 as the enforce-and-trim parent). Four new checks make unenforced rules observable, the wait rule is reclassified as watched, and the session-start rule text is trimmed in measured steps with every rule kept. The design is in `docs/4-systems/rule-enforcement.md`.

## Where it stands

Pull request 687 (plugin hardening lanes A, B and C, plugin 2.97.0) is merged into `main` (aj asked for the merge; CI `verify` was green on the final head). All six enforce-and-trim steps (#681 to #686) are in. aj chose to skip the optional fifth trim cut. This branch is level with `main` and now carries only the QA material for the feature "plugin hardening rule enforcement and trim": a builder is writing the acceptance criteria and driver under `docs/qa/plugin-hardening-rule-enforcement-and-trim/` (untracked until it commits). Issues #680 to #686 still say `in progress`.

## The next step

1. Read the builder's report and the driver output (`evidence/run-1.txt`); a driver claim that fails because the product is wrong stays a failure.
2. Start an independent acceptance reviewer to run the driver and write `round-1.md`; then `python claude-house-rules/plugins/house-rules/scripts/acceptance.py stamp docs/qa/plugin-hardening-rule-enforcement-and-trim`.
3. Build the QA page with `make_page.py` in QA mode, publish it as an artifact, set issues #680 to #686 to `needs review`, and open a docs-only pull request for the QA material.
4. aj said to pass QA once it is done and tested; the loop's phrase is "QA passed: plugin hardening rule enforcement and trim", which only aj's own message can carry, so ask aj to confirm it or to say that it may be treated as given.

## What is unverified

`tools/verify_tools.py` exits 0 on this tree. Check 1 was tested only for `package.json`; check 2 uses a hand-built transcript fixture and whether a subagent sees the parent transcript is unconfirmed; check 3's task-name match was never seen in a real notification; check 4 misses a `<<-` heredoc and non-bash fences and counts a `<tag>` inside a quoted string. The measured sizes come from `tools/measure_footprint.py --repo` plus running the showrule hook. Windows was not tested, and no CI run exists until a pull request opens.

## The issue numbers

#673 (parent), #676 (lane C), #680 (enforce and trim), #681, #682, #683, #684, #685, #686; #677 to #679 are the earlier rule-text steps.
