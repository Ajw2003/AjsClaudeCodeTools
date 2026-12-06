# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|
| K1 | Lane C setup | Attached Ajw2003/AjsClaudeCodeTools and cloned it, because this session started in claude-art-pipeline | The prompt's repo name is right and claude-art-pipeline is not the target | The branch AjsAgent/jolly-gates-779fo3 and issue #676 exist only in AjsClaudeCodeTools | Detach the repo and remove the clone folder |
| K2 | Lane C setup | Pushed the unchanged branch AjsAgent/hardening-rules before measuring | A push of an unchanged branch of mine is harmless | tools/use_branch.py installs the branch from GitHub and failed until it existed there | Ask aj to remove the branch from GitHub |
| K3 | Step 3 cut list | Counted the 18,581 as inject 9,140 + showrule 5,680 + standards 3,761, and set targets 5,100 + 3,000 + 2,300 = 10,400 | The plan's aim of 11,000 or fewer counts the same three parts | measure_footprint.py reports these three, and they sum to the plan's figure | Edit the targets on the cut-list page before approval |
| K4 | Step 3 cut list | Kept the deviate and park sentence in the always-loaded text, and kept the six handover items word for word | No detail file holds deviate or park, and verify.py compares the six items with the output style | A search of rules/detail found no deviate, and the output style says verify.py fails on drift | Move the sentence to rules/detail/show-dont-tell.md and update the deviation check text |
| K5 | Step 3 cut list | Proposed cutting the standards by skipping three sections in the vendored copy, and asked aj where the cut goes | rules/standards is overwritten by tools/sync_standards.py from Ajw2003/Coding-Standards, and the injection code (core.py) is lane B's file | Cutting in place reverts at the next sync; changing the selector is outside lane C | Choose option B or C on the cut-list page |
| K6 | Step 3 cut list | Stopped all rule edits, including the checks.json map, until aj approves the list | Section headings may be merged or renamed by the cut, so the map should follow them | The instruction says to stop before cutting; the map depends on the final headings | Do the map now against today's headings |

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|
| D1 | 1 | No step list in this session: the plan page splits the build across three lane sessions on accounts 1 to 3 | On 'Build plan approved: plugin hardening' the loop recorded the switch-scopes plan's 8 steps for this session, because the hardening page has no .page.json and _record_steps_for (design_loop.py:1950-1962) takes the newest build-plan .page.json in docs/plans. Nothing was built here. | Wrong-plan step list; the steps describe switch scopes, which is already built and in QA | Remove this session's entry from the steps record in the loop stage file once aj agrees; lane B fixes the picker |

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
