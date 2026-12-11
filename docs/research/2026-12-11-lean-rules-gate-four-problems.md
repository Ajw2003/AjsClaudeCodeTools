# Loop gate: four observed problems (research log, 2026-12-11)

## Question
For four observed problems in the lean-rules loop gate, find (1) the code lines that cause each one, (2) the spec lines that say what should happen, and (3) the test IDs in `lean-rules/tests/test_lean_rules.py` that assert the current behaviour. No fixes, no web search.

The four problems:
1. Only the exact prompt "1" or "approved" counts as approval; "approve raise the cap" was rejected.
2. After review, "approved" closes the loop ("The loop is complete. The next request starts at research"), even when the user was approving a fix. Does any path go back to implementation after a reviewer FAIL?
3. The bypass needs the literal phrase "lean-rules: bypass this turn"; replying "1" to the Manager's offered bypass option did nothing.
4. The Manager's `git add`, `git commit` and `git push` were blocked during loop stages with "the Manager may not read or edit project source itself". Which rule blocks them, and are commit and push meant to be allowed?

## Important limit: the gate script could not be read
- Path corrected: the gate script is `lean-rules/plugins/lean-rules/scripts/loop-gate.sh` (not `hooks/loop-gate.sh`).
- My Bash read of it was denied by the gate's own rule, Step 0 (a) in the spec, `loop-enforcement.md:131-136`. Output: `PreToolUse:Bash hook error: lean-rules loop: the loop state and its hook script belong to the user. The Manager may not read, write or run them.` (the STATE message, spec line 295).
- The Read tool would hit the path rule for `loop-gate.sh` (spec line 132). I did not try other routes (for example `git show` of the file), because the guard says the Manager may not read it.
- Result: I could not quote any line of `loop-gate.sh` verbatim. Code-level evidence below is limited to `hooks/hooks.json` (read), and to script line numbers that the spec itself cites (marked "spec cites, not checked").

## How I searched
- Read `lean-rules/docs/systems/loop-enforcement.md` (602 lines; lines 1-200 and 200-450 via the Read tool, rest not needed).
- Read `lean-rules/plugins/lean-rules/hooks/hooks.json` (one line, 1 file line).
- Read `lean-rules/plugins/lean-rules/rules/rules.md` (34 lines).
- Grep of `lean-rules/tests/test_lean_rules.py` for approval, bypass, git, FAIL, WAIT, DONE, ADV, EARLY, ORDER, PARSE, stop-mode and `>` in git commit text. Test cases read at lines 750-830.
- `git`-named Bash commands were run through the Grep tool, not Bash. A Bash grep whose text contained "git commit" after a `cd` was blocked by git-guard (see Problem 4).

## Findings

### Problem 1: only "1" or "approved" counts
Code (verbatim, from the spec's description of the script; not checked against the script): spec `loop-enforcement.md:261` gives the rule as the regex `^(approved|(option )?1)[.!)]*$`, applied to the whole prompt after trimming spaces and the JSON escapes `\n` `\t` `\r`. The script line that implements it could not be read.
Spec says (intended): `loop-enforcement.md:24` ("The user approves with the number `1` or the single word `approved`. Nothing else counts."); `:261`; `:264` (non-approval with done=1 gives WAIT); `:268` ("A pick `2` or a reply such as `looks good, go on` is not an approval (hole e)"); `:324` (hole e, "Only a bare `1` or `approved`"); `:300` (WAIT text: "they answer 1 or \"approved\""); `:291` (ORDER-WAIT text, same).
Rules text the Manager sees: `plugins/lean-rules/rules/rules.md:21` ("the user approves with 1 or \"approved\"").
Verdict: this is the designed behaviour, not a regex bug. "approve raise the cap" gives WAIT by design.

### Problem 2: "approved" at review closes the loop
Code path (spec description, not checked against script): prompt mode step 5 (`loop-enforcement.md:262`): "At `review` instead: state becomes `research 0 0 0` (bypass 0), print DONE." DONE text: `:299`, "The loop is complete. The next request starts at research."
Why a FAIL is not remembered in standard mode: stop mode step 3 sets `done` = 1 (`:274`). Step 4 reads the `FINAL: FAIL` line only when `unattended` = 1 (`:275`). So in standard mode the gate never reads the reviewer's verdict; the state is `review 1 0 0` for PASS and for FAIL alike. Spec edge case `:387` says the stage "stays `review`, `done` = 1" after FAIL in standard mode. That is the only thing that keeps it at review.
Path back to implementation after FAIL:
- Yes, while the state is still `review 1 0 0`: Spawn check step 6 (`:181`): an earlier-stage spawn "is allowed; set stage = `n(S)`, `done` = 0 (redo, e.g. after a reviewer FAIL)". No user approval needed. Test E77 asserts it (state `review 1 0 0`, spawn implementation, after `implementation 0 0 0`).
- No, after the user has typed "approved": state is `research 0 0 0`, so a spawn of `implementation` is "later than" research with done=0 and gets ORDER-RUN (`:179`, text `:292`). The rework must then go research → documentation → implementation again.
- Spec also lists the FAIL redo path at `:387`.
Gap: the spec has no rule that a user "approved" typed after a FAIL means "fix it". That is the open question (Q2).

### Problem 3: bypass needs the literal phrase; "1" did nothing
Code path (spec description): prompt mode step 3 (`loop-enforcement.md:259`): bypass phrase `lean-rules: bypass this turn` at the start or end of the prompt sets `bypass` = 1 and prints BYP. Step 5 (`:261`) is the approval test, so a "1" with no phrase is read as approval. With done=0 the result is EARLY (`:263`, text `:301`: "Nothing advanced. Spawn it or wait for it."). That matches "did nothing". With done=1 it would advance the stage (ADV, `:262`).
Spec says the bypass is phrase-only: `:25` ("The user can type `lean-rules: bypass this turn`"); `:268` ("Option 1 is always 'Approve'"); `plugins/lean-rules/rules/rules.md:21` ("Option 1 is always \"Approve\""). The Manager's offered bypass text is in the deny messages `:290` and `:297`: "If the user wants it done here, they type \"lean-rules: bypass this turn\"". No spec line tells the Manager to offer "1" as the bypass choice. This conflict is the cause: the Manager's option list and the gate's rule disagree on what "1" means.
Bypass scope: `bypass` = 1 opens SRC and EXEC, Agent and order checks (`:143`, step 4), but never STATE (`:136`).

### Problem 4: git add, commit, push blocked
Which rule should block them: none of the spec's blocking rules names git add, commit or push.
- Pre step 3 (`:189`): "Any other git command: no further checks on that segment (`git add src/x` and `git commit -m \"cat src/x\"` pass; git-guard covers their safety)." Only `show`, `grep`, `blame`, `cat-file`, `diff`, `log -p` are denied.
- Git segments skip the read and write sets (`:129-133`, `:188`).
- Spec tests that assert the allowed behaviour: E32 `git status` none; E36 `git log --oneline` none; E39 `git commit -m "cat src/boss.cs"` none; E40 `git add src/boss.cs` none; E62 `git commit -m "add loop-gate.sh"` none; E154 `git commit -m "document .claude/lean-rules-state..."` none; E192 `git commit -m "fix; .claude/ {x}"` none; E212 `git commit -m "a; b (c) | d"` none. In the git-guard tests: G3 `git push` none, G28 `git commit -m x` none (`tests/test_lean_rules.py:290`, `:307`).
- Spec `:22` and rules `:8`: git-guard is the only git block; "nothing turns it off". Commit and push are meant to be allowed (git-guard blocks only risky forms such as `push --force`, G4-G10).

Likely cause (hypothesis, not confirmed, because the script was unreadable): spec step 6 (`:196`): "Redirects in any segment: ... every word that follows a lone `>` or `>>` is a write target; source → deny SRC." Spec `:362` says a `>` inside quotes still counts as a redirect. So a commit message such as `git commit -m "rename a -> src/b.cs"` would be seen as a write to `src/b.cs` and denied with the SRC text. No test covers this (no test has `>` inside a git commit message; grep of the test file found none). Other candidates with the same message: none found in the spec.
Separate blocker seen in this session (different message, git-guard, not the gate): `lean-rules git-guard: "git commit" comes after a folder change the guard cannot follow, so it cannot check it. Blocked...` This came from a Bash command with `cd` followed by text containing "git commit". Test G86 asserts this (`tests/test_lean_rules.py:353`).

### hooks.json (read; the gate's wiring)
`lean-rules/plugins/lean-rules/hooks/hooks.json:1` (verbatim excerpt): `"UserPromptSubmit":[{"hooks":[{"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/unattended.sh\"","timeout":5},{"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh\" prompt","timeout":5}]}]`
PreToolUse gate matcher (same line): `"matcher":"Read|Grep|Glob|Edit|Write|NotebookEdit|Bash|PowerShell|Agent"`, command `loop-gate.sh" pre`. SubagentStop: `loop-gate.sh" stop`.

## Test IDs that assert the current behaviour (`lean-rules/tests/test_lean_rules.py`)
- Problem 1: E79 (approved before agent returned, EARLY); E80, E91 (approved advances); E81-E85 (accepted forms "1", " Approved. ", "option 1", "1)", "\napproved\n"); E86-E90 (rejected forms "2", "approved, but change the plan", "approve", "looks good, go on", "I approved it" give WAIT; E88 is "approve", the same class as "approve raise the cap"); E95 (ignored while unattended). Also R3 at line 1027 checks rules text `Option 1 is always "Approve"` and `Hooks enforce the loop`.
- Problem 2: E92 (approved at review 1 gives DONE, state research 0 0 0) is the direct pin. Related: E77 (backward spawn of implementation from review 1 is allowed; a fix must keep it or change it on purpose); E111 (unattended FAIL keeps review); E110 and E112 (unattended PASS or no verdict ends the loop). No test covers standard-mode FAIL.
- Problem 3: E94 ("1" with done 0 gives EARLY); E81 (1 with done 1 gives ADV); E114 (phrase gives BYP); E119 (phrase at end); E121 (phrase in middle does nothing); E122 (bypass does not advance); E115-E117 (bypass opens Read, Edit, Agent); E61 (STATE not opened by bypass).
- Problem 4: no test asserts that git add or commit is blocked. Tests that a fix must keep passing: E32, E36, E39, E40, E62, E154, E192, E212 (git-guard: G3, G28). A redirect-in-quotes fix would need a new test; none exists.

## Not checked, and why
- `loop-gate.sh` itself (all line-level claims about the script): blocked by the gate's STATE rule, see top. The line numbers `loop-gate.sh:110`, `:116`, `:117`, `:160` appear only in the spec, as cited there; not checked.
- Live behaviour of the Manager's real git commands: not run; no live session was used.
- `git-guard.sh`: not read (the question concerns the gate); its messages are separate (`lean-rules git-guard:`).
- Windows behaviour: not relevant to these four problems.

## Open questions
Q1 (Problem 1: what counts as approval)
- A: Keep exact match "1" or "approved" (current; spec hole e, `loop-enforcement.md:324`).
- B: Accept a prompt that starts with "approve" or "approved" and leave the rest as text (the user's example "approve raise the cap" would then advance). Suggested: B, with the WAIT text still used when the prompt is not clearly an approval. Note: this reverses E86-E90.
- C: Keep exact match, and change the rules text so the Manager asks the user to type exactly "approved" or "1" (no code change).

Q2 (Problem 2: approval after a FAIL)
- A: Standard mode reads `FINAL: FAIL` like unattended mode does: approval after FAIL means "fix it", the stage goes back to implementation or the state stays review (suggested: A; matches the spec's own edge case `:387`).
- B: Keep DONE on any review approval; the Manager must start research again after FAIL.
- C: Keep current behaviour; document that "approved" at review always closes the loop.

Q3 (Problem 3: what "1" means in the Manager's bypass option)
- A: Remove bypass from the Manager's numbered options; offer only the phrase in plain text (suggested: A; keeps "1 = Approve" from rules.md:21).
- B: Let "1" open the bypass when the Manager offered it (conflicts with hole e and with the rules text).
- C: Keep as is; the Manager must type the phrase, and "1" stays Approve.

Q4 (Problem 4: which rule blocked git add, commit, push)
- A: The owner reads `loop-gate.sh` and checks Step 6 (redirects) and the segment cut; the cause is then confirmed or refuted (suggested: A; the Manager is blocked from reading it, so the user must do this).
- B: Re-run the blocked command in a scratch session with the same text to see which path fires (no code change).
- C: Accept the spec's statement (commit and push allowed) and treat the block as a bug to fix without a confirmed cause.
