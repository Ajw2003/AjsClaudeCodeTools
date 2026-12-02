# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|
| K1 | 2 | design loop on <scope> deletes the key; unattended on\|off <scope> saves its value; bare phrases, design loop on this turn and unattended this turn save nothing and the note lists the phrases | unattended on must save a value because deleting the key would not turn it on | keeps undo for the design loop per the approved 4B pick while unattended has no safe default to fall back to | change _scope_apply in core.py to delete the key for unattended on |
| K2 | 3 | _mode_where reads the scope from the stores in winning order (turn, session, folder, repo, everywhere) not only _SCOPE_SIGNAL | later hooks have no signal, so files are the only source that stays right | same answer as the saved entries, and works on every later prompt | revert _mode_where |
| K3 | 3 | kept the standing-note hint text unchanged; repo-file notes for old switches now say 'in this repo'/'for this repo' | longer hint broke the 9700 inject limit and a 'Design loop' quiet check | repo file is the repo scope now | edit the hint and _mode_apply wording |
| K4 | 3 | scope-word note covers this turn/session/folder/repo after pages, builders, issues, writing checks, autosave, waits; 'everywhere' keeps working as before | everywhere is already a real phrase for those switches | avoid a false 'not supported' note | edit _OTHER_SCOPE_RE |
| K5 | 4 | Docs describe the code: unattended 'on <scope>' saves the value (only the design loop's 'on' deletes the key); accept cases sit in checks/design_loop.py, docs cases in checks/docs.py | The code, not the design table, is the truth for docs | core.py _scope_apply only deletes the key for the design group | Change the speed-switches.md 'Design versus code' bullet if the code is changed |

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|
| D1 | 2 | design says 'on' with a scope deletes that group's key, for the design loop and for unattended | design loop on <scope> deletes the key; unattended on <scope> saves the value on, unattended off <scope> saves off (docs describe the code) | deleting the unattended key would not turn it on when a wider scope or the plugin setting says off | make _scope_apply in core.py delete the unattended key for on, then update the docs and the two unattended phrase cases |

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
