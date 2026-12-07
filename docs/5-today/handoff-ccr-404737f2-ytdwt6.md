# Handoff: ccr-404737f2-ytdwt6 (plugin hardening lane C, enforce and trim)

## What the work is for

Plugin hardening lane C (#676, with #680 as the enforce-and-trim parent). Four new checks make unenforced rules observable, the wait rule is reclassified as watched, and the session-start rule text is trimmed in measured steps with every rule kept. The design is in `docs/4-systems/rule-enforcement.md`.

## Where it stands

This branch is `AjsAgent/gifted-franklin-3r0xwh` (lanes A, B and C) fast-forwarded, plus new work. Done and merged here: step 1 (#685, wait rule reclassified, new verify case), step 2 (#681, `_dependency_guard` in `house_rules/safe_git.py`) and step 3 (#682, `_docs_read_once` in `house_rules/delegation.py`). Steps 4 (#683, a reply after a notification says what prompted it, record only) and 5 (#684, no placeholders in a handed-over command, record only) are merged too, so all four checks exist and `rules/checks.json` lists only Build for a human working alone as unenforced. One builder is still running in a worktree and not yet merged: step 6 (#686, the four trim cuts). The recorded step list in `.claude/house-rules-loop.json` still shows steps 2 to 10 open.

## The next step

Merge the #686 builder branch (check for committed conflict markers with `git grep -n -E '^(<<<<<<<|>>>>>>>) '` at once; autosave can commit them, and the status line of `docs/4-systems/rule-enforcement.md` conflicts every time), run their cases, record the real measured size, then consider the optional fifth cut, then the Finish steps and the QA page. At most two builders at once.

## What is unverified

Passing on the merged tree, each run alone: the two `dependency:` cases (54.5 s, close to the 60 s limit), all six `commitgate:` cases, the two unenforced-list cases and the three check 3 cases (`a reply to a`) and the three check 4 cases (`#684`, 27.4 s) on the merged tree. Check 4 misses a `<<-` heredoc and non-bash fences, and counts a `<tag>` inside a quoted string. Not run: the full verify parts and `tools/verify_tools.py`. Check 1 was written before its cases and tested only for `package.json`. Check 2 uses a hand-built transcript fixture, not a captured one, and whether a subagent sees the parent transcript is unconfirmed. Windows was not tested.

## The issue numbers

#673 (parent), #676 (lane C), #680 (enforce and trim), #681, #682, #683, #684, #685, #686; #677 to #679 are the earlier rule-text steps.
