# loop-enforcement (F11)

**Current behaviour (2026-12-13, D-BRAIN-1 + D-LOOP-18, built, 0.4.0):** stages research → brainstorming → documentation → implementation → review. State line `<stage> <done> <unattended> <bypass> [<fail rounds 1-3>]`. Stop of the stage agent advances research, documentation and implementation (both modes). Brainstorming ends when the Manager saves `docs/design/<name>-design.md` at the project root (`done` 1; unattended: straight to documentation). Review: PASS → `done` 1 (unattended: loop complete); FAIL → implementation with the round count +1, up to 3; a FAIL at 3 → `done` 2, every spawn but the tester denied until the user approves (FIX, count reset). Approvals act only when `done` ≠ 0 (brainstorming 1 → documentation; review 1 → DONE; review 2 → FIX); otherwise silent; EARLY is gone. `unattended on` / `unattended off` anywhere in a prompt set the per-session flag; the loop's end no longer clears it; `run unattended` does nothing. Limits: 12,600 bytes (E134). Tests: E302-E363, E344, E345. The "Change set 2026-12-13" section below is the D-BRAIN-1 spec; where it differs, this paragraph and decisions-log D-LOOP-18 win. Next (D-PHRASE-1, specified, not built): "Change set 2026-12-14" below wins over this paragraph.

Status: built, steps 1-2 (#691, #692), then reviewer round-1 and round-2 fixes; the four approved changes (section "Change set 2026-12-10" below) are BUILT 2026-12-10 (gate, tests E185-E275, `agents/tester.md`, rules text, version 0.3.0); not yet reviewed (round 3) and live checks LC15-LC17 not run. Measured: `loop-gate.sh` 10,997 bytes (limit 11,000, approved with the spec), `agents/tester.md` 1,493, `rules.md` 3,614 (limit 3,700, D-LOOP-16), plugin 16 files, 45,524 bytes in git (45,729 on this Windows disk) against the cap 46,080. Done: criteria 1, 3 and 4 (the gate follows the changed step 5; E55 and E138-E141 pass; the 7 other failures R1, U11, GS, GS2, H11, A8, C4 are outside the loop gate). Criterion 7: live checks LC8-LC14 run 2026-12-08, results in tests-and-ci.md and the Unverified table (LC11 found `/clear` gives a new session id). Not done: 9 (Reviewer). Round-1 HIGH fixes built 2026-12-08 (Step 0, Path normalisation steps 4 and 6; E142-E177 pass here on Windows; the suite shows the 7 known failures plus a borderline E133 speed that passes on most runs). Built sizes: `loop-gate.sh` 9,372 bytes, `hooks.json` 1,149, `rules.md` 3,168; plugin 15 files, 40,425 bytes (S5).

Reviewer round 1 (2026-12-08, `loop-enforcement-review.md`) gave FINAL: FAIL. The user chose to fix its three HIGH findings (2026-12-08): (1) the state-file check is beaten by wildcard, quote and variable spellings; (2) Git Bash paths `/c/...` pass; (3) PowerShell and lower-case absolute paths pass. This spec now holds the fix (Step 0, Path normalisation, Tests groups N and O, E142-E177); the gate now matches (built, see Status). The user approved D-LOOP-11 option A (2026-12-08): the script limit is 9,400 bytes. The user then asked to limit the false positives of Step 0's shell rule, so conditions (b) and (c) are narrower than first written (E167-E177). The MEDIUM and LOW findings, the 7 suite failures and `/clear` (LC11) are not part of this fix.

Reviewer round 2 (2026-12-08) found one new LOW gap, brace expansion (finding A). The user decided on 2026-12-10: fix the brace gap and accept everything else open (LC11, live checks not run, the 7 older suite failures, round-1 MEDIUM/LOW findings as documented gaps, round-2 findings C and D); see decisions-log.md 2026-12-10. The first fix (`{` added to Step 0 (c)) was wrong: the gate cuts commands into segments at `{` and `}` (`loop-gate.sh` line 116), so (c) never sees a brace. The user then chose option B (2026-12-10): a whole-command check (Step 0 (d)) before the split, and the script limit raised to 9,500 bytes (D-LOOP-12). Tests are E178-E184, so the suite is E1-E184. The gate script and tests are not changed yet: the Implementation agent adds step 0 (d), removes `{` from (c), sets E134 to 9,500 and adds E178-E184, then the Reviewer runs round 3.

## Change set 2026-12-14 (D-PHRASE-1, typed phrases and session bypass; specified, not built; 0.5.0)

Plain summary: more wordings work for approval, unattended on/off and bypass. A bypass can last the whole session. Text the user did not type (agent reports, notifications) changes nothing. Design: `docs/design/2026-12-14-lean-rules-typed-phrases-design.md` (repo root). Choices made here: decisions-log D-PHRASE-2. Where this section and an older line disagree, this section wins.

Terms. Phrase: a wording that changes what lean-rules does. Turn bypass: state field 4 = 1. Session bypass: state field 4 = 2. Ignored prompt: a UserPromptSubmit whose text the user did not type.

Before building: the gate denies every caller, the Implementation agent included, access to any path ending `loop-gate.sh`. The builder needs a session where the lean-rules hooks are not running (as in D-LOOP-18). The builder reads `scripts/loop-gate.sh` first and reports any difference from this doc before changing it (the writer of this section could not read it).

### 1. Files

| File (under `lean-rules/plugins/lean-rules/`) | Change |
|---|---|
| NEW `scripts/phrases-loop-gate.sh` | the one matcher; defines `lr_phrases`, runs nothing when sourced. The name ends `loop-gate.sh` on purpose, so Step 0 protects it from the Manager with no gate change |
| `scripts/unattended.sh` | sources it, prints ON or OFF from its answer; both message texts unchanged byte for byte |
| `scripts/loop-gate.sh` | mode `prompt` uses it; bypass value 2; new messages. Sourced inside mode `prompt` only, so `pre` and `stop` do not depend on the file |
| `rules/rules.md` | section 6 |
| `.claude-plugin/plugin.json` | `version` `0.5.0` |
| `hooks/hooks.json` | unchanged |

Both scripts source with `. "${0%/*}/phrases-loop-gate.sh"`.

### 2. `lr_phrases`

Call: `set -- $(lr_phrases "$raw")`, where `$raw` is the whole stdin JSON. It prints exactly one line:
- `ignore`, or
- `<bypass> <unattended> <approve>`: bypass is `-`, `turn`, `session` or `off`; unattended is `-`, `on` or `off`; approve is `-` or `yes`.

Method: `tr '\n' ' '` on the JSON; take the `prompt` field with the `sed` line now at `unattended.sh:4`; do the rest in one `awk` process. No other process. No `prompt` field: `- - -`. If `awk` fails or prints nothing, the caller treats the answer as `ignore`.

Steps, in order:

1. Unescape the field: `\\` first (to a placeholder, restored last), then `\n` to a line break, `\t` to a space, `\r` to nothing, `\"` to `"`, `\/` to `/`. Lower-case (ASCII).
2. Ignored prompt: drop leading spaces and line breaks. If the text begins with one of these, print `ignore` and stop: `another claude session sent a message`, `<agent-message`, `<task-notification`, `<cross-session-message`, `<side-sessions-event`, `<ci-monitor-event`, `<system-reminder`, `<scheduled-task`, `[system notification`, `[subagent hand-back]`, `[cross-session`, `stop hook feedback`. Plain prefix compare, no regex.
3. Normalise: turn runs of spaces into one space; drop spaces at the start and end of each line; drop empty lines at the start and end. Call the result `T`.
4. Mode-phrase text `M`: `T` with every excluded line replaced by the one word `x`. Excluded: a line starting with three backticks, every line after it up to and including the next such line (to the end if there is none), and a line starting with `>`. The `x` keeps a phrase before a quoted block from counting as "at the end".
5. Find bypass and unattended phrases in `M` (section 3). Test approval on `T` (section 4).

### 3. Bypass and unattended phrases

Let `P` = `(lean-rules(: ?| ))?` and `B` = `bypass( (the gate|the loop|the rules|lean-rules))?( for)?`.

| Result | Regex (ERE) |
|---|---|
| unattended | `unattended( mode)? (on\|off)` or `turn (on\|off) unattended mode` or `turn unattended mode (on\|off)` |
| bypass `turn` | `P` `B` ` this turn` |
| bypass `session` | `P` `B` ` (this\|the) session`, or `P` `session bypass on` |
| bypass `off` | `P` `(bypass off\|bypass session off\|session bypass off)` |

(`\|` is the table's escape for `|`.) An unattended match holding `off` is `off`, otherwise `on`.

A match counts only at the start or the end of `M`. All 4 rows are tested at both places.

Filler words: `please`, `ok`, `okay`, `yes`, `and`, `then`, `also`, `can you`.

- Start: remove filler words from the front of `M`, one at a time, each with an optional `,` and a following space or line break. What is left must begin with the phrase. After the phrase (spaces allowed) comes: the end of the message, `.`, `!`, `;`, `,`, a line break, or the word `please`.
- End: remove from the back of `M`, repeatedly: `.`, `!`, spaces, line breaks, and the word `please` with the `,` before it if there is one. What is left must end with the phrase. Take the longest phrase that ends there (awk `match` with `(rows)$` does this), so `lean-rules:` belongs to the phrase. The text before it, spaces trimmed, must be: empty, or end with a line break or one of `. ! ; : ,`, or end with a filler word that itself follows the start, a space, a line break or one of those characters. In the last case remove that word and test again.

The word must be whole on both sides: `xunattended on`, `unattended onion` and `bypass this turning` do not match.

If a message yields more than one result: unattended `off` beats `on`; bypass `off` beats `session` beats `turn`. Bypass and unattended are independent; one message may do both.

A `:` after a phrase does not count (`Unattended on: build X` does nothing). The list above is the design's.

### 4. Approval

`approve` = `yes` if either holds:

1. Old rule, unchanged: `T` matches `^(option )?1[.!)]*$`, or starts with `approve` or `approved` followed by the end or a non-letter. This holds even when the message also has a mode phrase.
2. New rule, tried only when `T` is at most 200 characters: replace `.` `,` `!` and line breaks with spaces, collapse spaces, trim, add one space at the end. The result must match `^((A|F) )+$` and, with one space added at the front, contain ` (A) `.
   - `A` (approval words): `yes`, `yeah`, `yep`, `yup`, `sure`, `ok`, `okay`, `i approve`, `i approved`, `approve`, `approved`, `changes approved`, `design approved`, `plan approved`, `looks good`, `sounds good`, `lgtm`, `confirmed`, `agreed`, `go`, `go ahead`, `go for it`, `do it`, `proceed`, `continue`, `ship it`, `move on`, `move on to the next`, `move on to the next one`, `move on to the next step`, `move on to the next stage`, `next`, `next step`, `next stage`.
   - `F` (filler allowed beside them): `and`, `please`, `thanks`, `thank you`, `lets`, `let's`, `you can`, `now`, `it`, `that`.

Anything else in the message means `-`: `yes but change x`, `no`, `not approved`, `ok?`, `go on`.

### 5. Gate behaviour

Mode `prompt` (replaces steps 2 to 5):

1. `ignore`: exit 0. No state write (a missing file stays missing), no output.
2. Bypass field: a `1` becomes `0` (the last turn bypass ends). Then: `off` sets `0`; `session` sets `2`; `turn` sets `1`, unless the field is `2`, which stays.
3. Unattended: `on` sets field 3 to 1, `off` to 0.
4. `approve` = `yes` and `done` = 1 or 2: move the stage exactly as before (ADV, BRAIN-ADV, FIX or DONE rules), unattended or not. `done` = 0: nothing and no output.
5. WAIT prints only if `done` is 1 or 2, `approve` = `-`, bypass = `-`, unattended = `-`, and the prompt is not empty.
6. Output order when several apply: the bypass line, then the approval line or WAIT, then UNA or UOFF. Bypass line: `off` prints BOFF (also when no bypass was on); `session`, or `turn` while the field is `2`, prints BYPS; `turn` otherwise prints BYP.

State:
- Regex: field 4 becomes `[012]`: `^(research|brainstorming|documentation|implementation|review) [012] [01] [012]( [1-3])?$`.
- Field 4 `2` is changed only by `bypass off` or by a new session id. Every state write copies it: stage advance, FIX, DONE and loop completion (`research 0 0 2`), stop-mode writes, unattended on and off.
- No reset at SessionStart. `/clear`, compaction and resume keep it only if `session_id` stays the same (U4).

Mode `pre`: step 4 becomes "`bypass` is `1` or `2`: exit 0". Step 0 (state protection) and `git-guard.sh` are unchanged.

Messages (exact). BYP replaces the old BYP text; BYPS and BOFF are new:

| Key | Text |
|---|---|
| BYP | `lean-rules loop: bypass is on for this turn. The gate is open until the user's next typed message. The loop state stays protected.` |
| BYPS | `lean-rules loop: bypass is on for this session. The gate stays open until the user types "bypass off" or the session ends. The loop state stays protected.` |
| BOFF | `lean-rules loop: bypass is off. The gate is on again.` |

SRC and EXEC deny texts are unchanged.

### 6. Rules text (exact; `rules/rules.md` line 21, two edits, nothing else)

- `the user approves with 1 or "approved".` becomes `the user approves with 1, "approved" or a plain yes.`
- `tell the user to type "lean-rules: bypass this turn".` becomes `tell the user to type "lean-rules: bypass this turn", or "bypass this session" to keep it on.`

Hand count +53 bytes (4,374 + 53 = 4,427, above the R2 limit 4,400; section 8).

### 7. Capture check (before writing the matcher)

The design requires proof that a real agent report starts with a listed text. UserPromptSubmit also runs on background-subagent reports, scheduled tasks and cross-session messages, and the docs do not say what `prompt` holds for them (https://code.claude.com/docs/en/hooks, section UserPromptSubmit, fetched 2026-12-14).

1. In a new empty folder under `/tmp`, write `.claude/settings.json`: `{"hooks":{"UserPromptSubmit":[{"hooks":[{"type":"command","command":"cat >> payload.log; echo >> payload.log"}]}]}}`.
2. Start an interactive `claude` there, ask it to run one background agent that replies `done`, wait for the report, exit.
3. Read `payload.log`. The report's `prompt` must start with a text in the list of section 2 step 2.
4. Record its first 60 characters in this section and use them as the input of test PH-REAL.
If it starts with none of them, stop and report the text. Do not add to the list without the user.

### 8. Limits

A limit is raised only if the measured value is above it, to the measured value rounded up to the next step, never above the ceiling. Above the ceiling: stop and report. Write each raise into the test, landing.md and decisions-log.

| Item | Test | Limit now | Step | Ceiling |
|---|---|---|---|---|
| `scripts/phrases-loop-gate.sh` bytes | E415 (new) | 3,000 | 100 | 3,500 |
| `scripts/loop-gate.sh` bytes | E134 | 12,600 | 100 | 13,100 |
| `rules/rules.md` bytes | R2 | 4,400 | 100 | 4,500 |
| Plugin files | S5, S7 | 17 | set to 18 (the one new file) | 18 |
| Plugin bytes | S5 | 55,296 | 1,024 | 58,368 |
| `unattended.sh` on `hello`, ms | U11 | 50 | 10 | 100 |
| gate `prompt` on `hello`, ms | E133 | 100 | 10 | 150 |

U11 and E133 already failed on the Windows development PC before this change (research log, section 4). Judge speed by the CI run; do not raise a speed limit for a slow PC. A 200,000-character prompt takes under 1 s in each script (U8, E414).

### 9. Tests (`lean-rules/tests/test_lean_rules.py`)

Changed old cases:

| Case | New input or expectation |
|---|---|
| U1 | input `Unattended on. build X`: ON |
| U4 | input `please turn on unattended mode`: ON |
| U8 | input `x` * 199,985 + `. unattended on`: ON in under 1 s |
| U10 | input `unattended on`: ON byte for byte |
| E105 | input `Unattended on. build X` |
| E359 | input `please turn unattended on now`: silent, state `research 0 0 0` |
| E90 | `I approved it` at `research 1 0 0` is now an approval: state `brainstorming 0 0 0`, BRAIN-ADV |
| `MSG("BYP")` | the new BYP text |
| S5, S7 | 18 files; the list gains `scripts/phrases-loop-gate.sh` |
| E137, R3 | the two new sentences of section 6; `PHRASES` gains `or a plain yes` and `or "bypass this session"` |

New group PH: matcher table. Each case calls `sh -c '. "$1"; lr_phrases "$(cat)"' sh <path>` with `{"prompt": X}` on stdin and compares the printed line. In the table `\n` is a real line break.

| Ids | Inputs | Expected |
|---|---|---|
| PH1 | `unattended on`, `unattended mode on`, `turn on unattended mode`, `turn unattended mode on`, `UNATTENDED   ON.`, `ok, unattended on`, `can you turn on unattended mode please`, `build X. unattended on`, `unattended on, then build X`, `unattended mode on\nbuild X`, `unattended on please build X`, `> quoted\nunattended on`, `build X. unattended on, please.`, `yes, unattended on` | `- on -` |
| PH2 | `unattended off`, `unattended mode off`, `turn off unattended mode`, `turn unattended mode off`, `build X\nunattended off`, `unattended on. unattended off`, `unattended off\n> log` | `- off -` |
| PH3 | `turn unattended on`, `unattended on: build X`, `build X unattended on`, `what does "unattended on" do?`, `"unattended on"`, `don't turn on unattended mode`, `fix it. unattended on and then stop`, `unattended on?`, a three-backtick fence around `unattended on`, `> unattended on`, `see log. unattended on\n> quoted`, `unattended onion`, `run unattended` | `- - -` |
| PH4 | `bypass this turn`, `lean-rules: bypass this turn`, `lean-rules bypass the gate for this turn`, `bypass this turn please`, `no, bypass this turn` | `turn - -` |
| PH5 | `bypass this session`, `bypass the session`, `bypass the rules for the session`, `session bypass on`, `fix it, then bypass lean-rules for this session.`, `bypass this turn. bypass this session` | `session - -` |
| PH6 | `bypass off`, `bypass session off`, `lean-rules: session bypass off`, `bypass this session. bypass off` | `off - -` |
| PH7 | `bypass`, `don't bypass this turn`, `don't lean-rules: bypass this turn`, `bypass this turning`, `please explain bypass this turn to me` | `- - -` |
| PH8 | `unattended on. bypass this session` | `session on -` |
| PH9 | every word of `A` alone; `Yes, go ahead please.`, `yes and move on`, `looks good, thanks`, `lets do it`, `ok you can proceed now`, `I approved it`, `approved, but change the plan`, `approve raise the cap`, `1`, `option 1`, `1)` | `- - yes` |
| PH10 | `yes but change x`, `no`, `not approved`, `ok?`, `please`, `thanks`, `yes)`, `go on`, `looks good, go on`, `approval`, `1 please`, `2`, `don't approve` | `- - -` |
| PH11 | `yes. unattended on` | `- on -` |
| PH12 | `approved. unattended on` | `- on yes` |
| PH13 | each of the 12 ignored texts followed by ` unattended off`; `  <TASK-NOTIFICATION> approved` | `ignore` |
| PH14 | `hi <task-notification> x` | `- - -` |
| PH-REAL | the captured text of section 7 followed by nothing else | `ignore` |

New unattended case: U14 `<task-notification>done. unattended off` through `unattended.sh`: empty, exit 0.

New gate cases (helpers as group E; "silent" = empty stdout; state given as before and after):

| Id | Before | Input | Expected |
|---|---|---|---|
| E367 | `research 0 0 0` | prompt `bypass this session` | BYPS, `research 0 0 2` |
| E368 | `research 0 0 2` | prompt `hello` | silent, unchanged |
| E369 | `research 0 0 2` | Read `src/boss.cs` | allowed (no output) |
| E370 | `research 0 0 2` | the E142 command | deny STATE |
| E371 | `research 0 0 2` | prompt `bypass this turn` | BYPS, unchanged |
| E372 | `research 0 0 1` | prompt `bypass this session` | BYPS, `research 0 0 2` |
| E373 | `research 0 0 2` | prompt `bypass off` | BOFF, `research 0 0 0` |
| E374 | `research 0 0 1` | prompt `bypass off` | BOFF, `research 0 0 0` |
| E375 | `research 0 0 0` | prompt `session bypass off` | BOFF, unchanged |
| E376 | `research 0 0 0` | prompt `<task-notification>x. bypass this session` | silent, unchanged |
| E377 | `research 0 0 1` | prompt `<task-notification>done` | silent, `research 0 0 1` |
| E378 | `research 0 0 2` | prompt `<agent-message>bypass off` | silent, unchanged |
| E379 | `research 1 0 0` | prompt `[Subagent hand-back] approved` | silent, unchanged |
| E380 | `implementation 0 1 0` | prompt `Another Claude session sent a message: unattended off` | silent, unchanged |
| E381 | `research 1 0 2` | prompt `approved` | BRAIN-ADV, `brainstorming 0 0 2` |
| E382 | `review 1 0 2` | prompt `1` | DONE, `research 0 0 2` |
| E383 | `review 2 0 2 3` | prompt `yes` | FIX, `implementation 0 0 2` |
| E384 | `review 0 0 2` | reviewer stop, fail verdict | `implementation 0 0 2 1` |
| E385 | `review 0 1 2` | reviewer stop, pass verdict | `research 0 1 2` |
| E386 | `implementation 1 0 2` | spawn `documentation` | allowed, unchanged |
| E387 | `research 0 0 2` | prompt `unattended on` | UNA, `research 0 1 2` |
| E388 | `research 0 0 0` | prompt `unattended on. bypass this session` | BYPS then UNA, `research 0 1 2` |
| E389 | `research 1 0 0` | prompt `approved. unattended on` | BRAIN-ADV then UNA, `brainstorming 0 1 0` |
| E390 | `research 1 0 0` | prompt `yes` | BRAIN-ADV, `brainstorming 0 0 0` |
| E391 | `research 0 0 0` | prompt `yes` | silent, unchanged |
| E392 | `research 1 0 0` | prompt `yes but change it` | WAIT, unchanged |
| E393 | `brainstorming 1 0 0` | prompt `ok, move on to the next stage` | ADV, `documentation 0 0 0` |
| E394 | `research 1 0 0` | prompt `bypass` | WAIT, unchanged |
| E395 | `research 1 0 0` | prompt `bypass this turn` | BYP only, `research 1 0 1` |
| E396 | `research 0 0 3` | Read `src/boss.cs` | deny SRC, log `corrupt state` |
| E414 | `research 0 0 0` | prompt `x` * 200,000 | silent, under 1 s |
| E415 | none | size of `phrases-loop-gate.sh` | within section 8 |

(Ids E397-E413 are unused.)

### 10. Other files

- `lean-rules/README.md`:
  - line 5: `Version 0.4.0.` becomes `Version 0.5.0.`
  - In the "Phrases that change behaviour" table, replace the two unattended rows with:
    `| `unattended on`, `unattended mode on`, `turn on unattended mode`, `turn unattended mode on` | start or end of a message | Unattended mode is on for the rest of this session. |`
    `| `unattended off`, `unattended mode off`, `turn off unattended mode`, `turn unattended mode off` | start or end of a message | Unattended mode is off again. |`
    `| `bypass this turn` | start or end of a message | The stage gate is open until your next message. |`
    `| `bypass this session`, `session bypass on` | start or end of a message | The stage gate is open for the rest of the session. |`
    `| `bypass off` | start or end of a message | The gate is on again. |`
    `| `1`, `approved`, `yes`, `go ahead`, `looks good`, `move on` and the like | the whole message | Approves the stage that is waiting. |`
  - Under the table add: `"Start or end" means a phrase in the middle of a sentence, in quotes or in a code block does nothing. After a phrase at the start use a period, a comma or a new line, not a colon. A message starting with "approve" or "approved" also approves. Any "yes" counts while a stage is waiting, even if you meant it for another question. A bypass never opens the gate's own state files and never turns off the git-guard. Messages you did not type, such as agent reports, change nothing.`
  - Line 139 and line 153: replace `156` with the number the suite prints.
- `.claude-plugin/marketplace.json` line 27 and `lean-rules/docs/systems/marketplace-listing.md`: `v0.4` becomes `v0.5`; any `version` shown there becomes `0.5.0`.
- `lean-rules/docs/landing.md`: line 10 reads `Unattended: type `unattended on` at the start or end of a message (lasts the session; `unattended off` ends it)`; add a Files row for `scripts/phrases-loop-gate.sh` linking this doc; write the measured sizes.
- After the build: status line of this section, [unattended-mode.md](unattended-mode.md), `roadmap.md` F13, `CHANGELOG.md`.

### 11. Known gaps

- A scheduled or `/loop` prompt written as plain text cannot be told from typing (accepted in the design).
- Pasted text at the start or end of a message counts; pasted content arrives expanded in the `prompt` field (hooks doc, as above).
- Under a session bypass a design-doc save does not set `done` (bypass exits before step 5a). After `bypass off` at `brainstorming`, save the doc again.
- A curly apostrophe (`let’s`) is not matched.
- Duet `<wake>` prompts are not read ([duet-envelope](duet-envelope.md)); they end a turn bypass as any prompt does.

### 12. Done-criteria

1. Section 7 was run and its result is written there.
2. `scripts/phrases-loop-gate.sh` exists, `sh -n` passes, and PH1-PH14 and PH-REAL pass.
3. U1-U14 pass with the changes of section 9; both unattended messages are byte for byte unchanged.
4. E367-E396, E414 and E415 pass; every other existing case passes unchanged except those listed in section 9.
5. `rules.md` holds both sentences of section 6; `plugin.json` is `0.5.0`; `python lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS`, apart from speed cases that also fail before the change on the same PC; `python lean-rules/tests/check_version_bump.py` prints PASS.
6. Sizes are within section 8.
7. The files of section 10 are updated.
8. Live check in a real session: typed `bypass this session`, then a background agent report, then a second typed message: the bypass is still on; `bypass off` ends it; a plain `yes` moves a waiting stage.
9. The Reviewer returns `FINAL: PASS`.

## Change set 2026-12-13 (D-BRAIN-1; specified, not built)

The user approved a new loop stage, brainstorming, between research and documentation (2026-12-13; user decisions A1, B1, C1, D2, E2, F1, G1, H1 in decisions-log.md D-BRAIN-1). The behaviour of the stage itself, the skill text, the design-doc template, the builder check and the mockup rule are in [brainstorming.md](brainstorming.md); this section holds only what the gate, the tests, the rules text and the other files must change. Where this section and an older line disagree, this section wins; the older lines below carry a pointer. Choices the user did not state are "Documentation agent proposal - needs the user's approval" P1-P13 in D-BRAIN-1. Nothing here is built. The research agent and the Manager could not read `scripts/loop-gate.sh` (the gate denies them), so every statement about the script's present code comes from this doc; the Implementation agent reads the script first and reports any difference before changing it.

Order of work for the Implementation agent: (1) read `loop-gate.sh` and compare with this doc; (2) edit the gate, tests, rules text, agents, skill, `unattended.sh`, `plugin.json`, in that order; (3) run `python lean-rules/tests/test_lean_rules.py`; (4) measure every size and write the real numbers into landing.md; (5) docs list below.

### 1. Stage table, state regex (replace "Stage tables" and the state line)

| Stage | Stage agent | Next stage |
|---|---|---|
| research | `research` | brainstorming |
| brainstorming | none: the Manager runs it in chat | documentation |
| documentation | `documentation` | implementation |
| implementation | `implementation` | review |
| review | `reviewer` | (loop complete) |

Stage order, earliest first: `research`, `brainstorming`, `documentation`, `implementation`, `review`. `helper` and `tester` are in no row, as before.

State regex: `^(research|brainstorming|documentation|implementation|review) [012] [01] [01]$`. At `brainstorming`, `done` is 0 or 1 only (2 is written only at `review`, as before). Old state files stay valid: a session saved at `documentation 0 0 0` stays there; `brainstorming` first appears when research is approved.

### 2. How a stage with no agent advances, and how the gate knows brainstorming is done

Every other stage becomes `done` = 1 when its agent's SubagentStop arrives. `brainstorming` has no agent, so the gate uses the Manager's own save of the design doc (P2). New `pre` step 5a, placed after step 5's path classification, for `Write` and `Edit` only (`NotebookEdit` is not a signal):

5a. If stage = `brainstorming` and the normalised path (Path normalisation, inside the project, lower-cased relative path `rel`) satisfies `case $rel in docs/design/?*-design.md` and `${rel#docs/design/}` holds no `/`, then:
   - set `done` = 1; if `unattended` = 1, set stage = `documentation`, `done` = 0 instead (state `documentation 0 1 0`);
   - write the state (the first `pre` write other than a backward spawn); print nothing; the call goes ahead.
   Any other stage, path or tool: nothing. Case is ignored because classify ignores case (Source or open). `docs/design/mockups/x.html`, `docs/design/x.md`, `docs/design/sub/x-design.md`, `docs/other/x-design.md`, `lean-rules/docs/design/x-design.md` and a file outside the project do not count.
   Subagents never reach 5a (step 1 exits first), so a documentation or research agent writing a design file does not count. Bypass (step 4) exits before 5a, so a save under bypass does not count (Known gaps).

The user's approval then works as for any stage: prompt step 5, `done` = 1 → next stage. The gate cannot see the builder check or whether the user was asked; the user's approval is the check (Known gaps in brainstorming.md).

### 3. Spawn check (replaces steps 3 to 6; steps 1, 2 and 2a unchanged)

Let `S`, `C`, `A(C)` as before; `n(S)` = the position of `S`'s stage in the order above (`reviewer` → review; `research` → research).
3. `S` = `reviewer` and `C` is `implementation` or `brainstorming`: allowed, no state change (visual-check at implementation, R:82; the builder check at brainstorming, P4).
3a. `S` = `research` and `C` = `brainstorming`: allowed, no state change (a narrow look-up for the brainstorm; stage and approvals stay; P4).
4. `n(S)` later than `C`: deny ORDER-WAIT if `done` = 1 or 2; else, if `C` = `brainstorming`, deny BRAIN-RUN; else deny ORDER-RUN.
5. `n(S)` equal to `C`: allowed; `done` = 0.
6. `n(S)` earlier than `C`: allowed; stage = `n(S)`, `done` = 0 (redo). From `documentation`, `implementation` or `review`, spawning `research` goes back to `research 0 0 0`; this is the only way back to brainstorming (P12).
Where the old text says "`A(C)`" in a message and `C` = `brainstorming`, the message uses `research` (SRC only; see section 5).

### 4. Prompt mode (replaces the lines of step 5 that name the next stage)

- Approval and `done` = 1: stage = next stage from the table, `done` = 0. Print BRAIN-ADV if the next stage is `brainstorming`; otherwise ADV. At `review`: DONE and FIX as before.
- Approval and `done` = 0: nothing changes. Print BRAIN-EARLY if stage = `brainstorming`; otherwise EARLY.
- Not an approval and `done` is 1 or 2, prompt not empty: WAIT (unchanged text; `<stage>` can be `brainstorming`).
- Unattended (`unattended` = 1): approvals ignored, as before.

### 5. Stop mode

Step 2 stays: a name not equal to `A(stage)` changes nothing. At `brainstorming` there is no `A(stage)`, so step 2 always exits. Implementation note: an empty or missing `agent_type` must not equal "no agent"; test E341. Step 4 (unattended advance) is unchanged and now takes `research` to `brainstorming 0 1 0`. Nothing advances out of `brainstorming` in `stop`; only 5a does.

### 6. Messages (add to the Messages table; exact; none holds the lowercase word "ask", which the suite bans in gate output, D-LOOP-17 note)

| Key | Where | Text |
|---|---|---|
| BRAIN-RUN (deny) | pre | `lean-rules loop: lean-rules:<S> cannot start. Stage brainstorming comes first: brainstorm with the user in chat (lean-rules:brainstorming skill), then save docs/design/YYYY-MM-DD-<topic>-design.md.` |
| BRAIN-ADV | prompt | `lean-rules loop: the user approved research. Stage is now brainstorming: brainstorm with the user in chat (lean-rules:brainstorming skill), then save docs/design/YYYY-MM-DD-<topic>-design.md.` |
| BRAIN-EARLY | prompt | `lean-rules loop: approval received, but no design doc is saved for brainstorming. Nothing advanced. Finish the brainstorm and save docs/design/YYYY-MM-DD-<topic>-design.md.` |

Unchanged texts that now also reach the new stage: SRC at `brainstorming` reads `... Stage: brainstorming. Spawn lean-rules:research to do it. ...`; ORDER-WAIT reads `Stage brainstorming is waiting for the user's approval`; WAIT reads `brainstorming awaits the user's approval`; ADV from brainstorming reads `the user approved brainstorming. Stage is now documentation: spawn lean-rules:documentation.`; HELPER reads `Stage: brainstorming.`

### 7. Unattended

Rules text says unattended skips "the four approval stops" (section 8). At `brainstorming 0 1 0` the Manager follows the skill's "Unattended" section: no questions, every choice logged, then the doc save advances the gate to `documentation 0 1 0` (5a). The Manager may still not spawn `documentation` before the save (BRAIN-RUN). The gate cannot tell that the builder check ran; the skill says it must.

### 8. Rules text (exact; `rules/rules.md`)

Line 19 unchanged. New line 20:

`Research → approval → Brainstorming → approval → Documentation → approval → Implementation → approval → Final Pass/Fail by the reviewer.`

New line 21 (one added sentence after the first sentence; the rest unchanged):

`Every agent returns to the Manager, who stops for the user's sign-off before spawning the next. Brainstorming has no agent: you run it in chat with the user (lean-rules:brainstorming skill). Ask for each approval in chat: a short plain summary, then numbered options. Option 1 is always "Approve". Hooks enforce the loop: you may not read or edit project source yourself or start agents out of order; the user approves with 1 or "approved". Bypass is never an option: tell the user to type "lean-rules: bypass this turn".`

Line 24: `Skip the three approval stops` becomes `Skip the four approval stops`. No other line changes (the Agents list gains no line: brainstorming has no agent).

Size (hand count, not measured): line 20 +31 bytes (`Brainstorming → approval → `, each `→` is 3 bytes), line 21 +95 (the new sentence with its leading space), line 24 -1; 3,913 + 125 = about 4,038. Limit 4,100 (section 10).

### 9. Agent and skill wording (exact)

- `agents/reviewer.md`: a new bullet between the line `- Run commands only to read or test. Write only your report, to ...` and the line `- Report to the Manager: ...`:
  `- Builder check (the brief starts "Builder check"): read only the file it names, write no report file and no FINAL line, and reply with the ranked questions it asks for, or exactly "nothing important left".`
  Hand count 209 bytes with its newline. The frontmatter and every other line are unchanged. Update the exact copy in [agents.md](agents.md) section reviewer.md the same way.
- `agents/documentation.md` line 10 becomes: `- Read the approved research and the approved design doc (docs/design/) first. Use the lean-rules:living-docs skill for names and formats.` (+43 bytes).
- `scripts/unattended.sh` line 7: `The three approval stops are skipped.` becomes `The four approval stops are skipped.` (-1 byte). Same change in [unattended-mode.md](unattended-mode.md) line 32 and in test `tests/test_lean_rules.py` lines 172 and 190.
- New `skills/brainstorming/SKILL.md`: the exact text in [brainstorming.md](brainstorming.md), section "SKILL.md".
- `.claude-plugin/plugin.json`: `version` `0.4.0`; `description` becomes `Small and fast: the user's rules at every session start, standard and unattended modes, a brainstorming step before specs, a git-safety check, living docs and six helper agents.` (the old text said five agents; six exist).
- No new agent, no change to `hooks/hooks.json` (the PreToolUse matcher `Read|Grep|Glob|Edit|Write|NotebookEdit|Bash|PowerShell|Agent` already holds `Edit`, `Write` and `Agent`; section "hooks.json (exact)").

### 10. Limits and caps (F1; the user approved raising them, 2026-12-13; the numbers are P7 and need the user's approval)

All byte figures below are hand counts or the D-LOOP-17 measurements; the Implementation agent measures with `wc -c` and S5 and writes the real numbers into landing.md. If a measured file is above its limit, it stops and reports; it does not raise a limit.

| Limit | Test | Now | New | Reason |
|---|---|---|---|---|
| Plugin files | S5 | 16 | 17 | one new file, `skills/brainstorming/SKILL.md`; no new agent |
| Plugin bytes | S5 | 46,592 (measured 46,240 after D-LOOP-17) | 55,296 (54 KiB) | 46,240 + skill about 6,500 + rules about 125 + gate about 565 + reviewer 209 + documentation 43 = about 53,680; at every limit below: 46,240 + 7,000 + 187 + 718 + 230 + 64 = 54,439; 55,296 leaves 857 over that |
| `rules/rules.md` | R2 | 3,950 (measured 3,913) | 4,100 | about 4,038 after the edit; 62 spare |
| `scripts/loop-gate.sh` | E134 | 11,400 (measured 11,282) | 12,000 | about +565 (counted: stage name in the regex and next-stage code +75; BRAIN-RUN, BRAIN-ADV, BRAIN-EARLY and their selection +230; spawn steps 3 and 3a +60; step 5a +180; stop guard +20); about 11,847; 153 spare |
| `skills/brainstorming/SKILL.md` | B4 | none | 7,000 | hand count about 6,500; the text carries the whole framework, template, check and unattended rule, because the Manager reads only this file |
| `agents/reviewer.md` | A8 `BUDGET["reviewer"]` | 1,170 | 1,400 | +209 |
| `agents/documentation.md` | A8 `BUDGET["documentation"]` | 1,196 | 1,260 | +43 |

Always-on cost: rules about +125 bytes (about +40 tokens, estimate) and the skill description about 270 characters; the skill body loads only when used. Re-measure with `claude plugin details lean-rules` (README line 93 says 513 tokens) and write the number into README.md.

### 11. Version

`plugin.json` 0.3.2 to 0.4.0 (P6). Why minor: the loop gains a stage and the plugin a skill, which is new behaviour (marketplace-listing.md:29, "patch = fix, minor = new behaviour"); the state grammar gains a stage name; and sessions in flight change behaviour (after the update, approving research leads to brainstorming, not documentation). 0.3.3 is for fixes only. The old text of `tests/check_version_bump.py` demands a higher version for any plugin change; 0.4.0 satisfies it.

### 12. Tests (`tests/test_lean_rules.py`; ids continue the existing numbering)

Helpers: `MSG` gains BRAIN-RUN, BRAIN-ADV, BRAIN-EARLY (exact texts in section 6). `STAGES` = `["research", "brainstorming", "documentation", "implementation", "review"]`; the next-stage computation `STAGES[min(STAGES.index(st) + 1, 3)]` becomes `min(..., 4)` and the expected message is BRAIN-ADV when the next stage is `brainstorming`, else ADV.

Old cases that change (expected state after an approval at `research 1`, or after the research stop in unattended mode, is now `brainstorming`, not `documentation`):
- E80: `approved` at `research 1 0 0`: state `brainstorming 0 0 0`, stdout BRAIN-ADV. E81-E85 (`1`, ` Approved. `, `option 1`, `1)`, `"\napproved\n"`): same result. E87, E88 (as changed by D-LOOP-17): same. E276, E277, E278 (Group U approvals): same. E96 (session A advances, B unchanged): A's expected state is `brainstorming 0 0 0`.
- E108: stop `research` at `research 0 1 0`: state `brainstorming 0 1 0`.
- E134: `loop-gate.sh` ≤ 12,000. E137: `rules.md` holds the new sentence (phrases below). Test file lines 172 and 190: `three` becomes `four` (section 9).
- S5: ≤ 17 files, ≤ 55,296 bytes. S7: the exact file list gains `skills/brainstorming/SKILL.md`. R2: ≤ 4,100. R3 `PHRASES` gains `Brainstorming has no agent` and `Research → approval → Brainstorming → approval → Documentation`, and `Skip the three approval stops` becomes `Skip the four approval stops`. A8: `BUDGET["reviewer"]` 1,400, `BUDGET["documentation"]` 1,260.
- Unchanged and still expected to pass: E70-E72 (research precedes documentation), E73-E78, E91, E92, E102, E270-E275, E289-E293.

Group V, brainstorming stage (D-BRAIN-1; Manager unless stated; `cwd` = `P`; "unchanged" = state file and stdout unchanged, "none" = empty stdout, exit 0; Write/Edit payloads carry `file_path`):
- Prompts. E301 `1` at `research 1 0 0`: state `brainstorming 0 0 0`, stdout BRAIN-ADV. E302 `approve` at `brainstorming 1 0 0`: state `documentation 0 0 0`, stdout ADV (brainstorming to documentation text). E303 `approved` at `brainstorming 0 0 0`: unchanged, stdout BRAIN-EARLY. E304 `hello` at `brainstorming 1 0 0`: unchanged, stdout WAIT. E305 `2` at `brainstorming 1 0 0`: unchanged, WAIT. E306 `approved` at `brainstorming 1 1 0` (unattended): stdout empty, unchanged. E307 `hello` at `brainstorming 0 0 0`: stdout empty, unchanged.
- Spawns. E308 Agent `documentation` at `brainstorming 0 0 0`: deny BRAIN-RUN. E309 `implementation` there: deny BRAIN-RUN. E310 `documentation` at `brainstorming 1 0 0`: deny ORDER-WAIT. E311 `lean-rules:research` at `brainstorming 0 0 0`: none, state unchanged. E312 the same at `brainstorming 1 0 0`: none, unchanged. E313 `lean-rules:reviewer` at `brainstorming 0 0 0`: none, unchanged. E314 the same at `brainstorming 1 0 0`: none, unchanged. E315 `lean-rules:tester` at `brainstorming 0 0 0`: none, unchanged. E316 `lean-rules:helper` there: deny HELPER. E317 `general-purpose` there: deny NONLEAN. E318 `lean-rules:research` at `documentation 0 0 0`: none, state `research 0 0 0`. E319 `lean-rules:research` at `implementation 1 0 0`: none, state `research 0 0 0`. E320 `documentation` at `brainstorming 0 1 0`: deny BRAIN-RUN.
- Source. E321 Read `src/boss.cs` at `brainstorming 0 0 0`: deny SRC, text names `lean-rules:research` and `Stage: brainstorming`.
- Design-doc save (step 5a). At `brainstorming 0 0 0` unless stated. E322 Write `docs/design/2026-12-13-x-design.md`: none, state `brainstorming 1 0 0`. E323 Edit of it at `brainstorming 1 0 0`: none, unchanged. E324 Write `<P>/docs/design/2026-12-13-x-design.md` (absolute): state `brainstorming 1 0 0`. E325 Write `DOCS/DESIGN/X-DESIGN.MD`: state `brainstorming 1 0 0`. E326 Write `docs/design/x.md`: unchanged. E327 Write `docs/design/mockups/2026-12-13-x-1.html`: unchanged. E328 Write `docs/design/sub/x-design.md`: unchanged. E329 Write `docs/other/x-design.md`: unchanged. E330 Write `lean-rules/docs/design/x-design.md`: unchanged. E331 Write `/tmp/brainstorm/x-design.md` (outside the project): none, unchanged. E332 Write the design path at `research 0 0 0`: unchanged. E333 the same at `documentation 0 0 0`: unchanged. E334 Write `docs/design/-design.md` (empty name): unchanged. E335 the E322 write sent as a subagent: unchanged. E336 the E322 write at `brainstorming 0 0 1` (bypass): unchanged. E337 the E322 write at `brainstorming 0 1 0` (unattended): state `documentation 0 1 0`. E338 Write `src/new.cs`: deny SRC, state unchanged. E339 a Write payload with no `file_path`: exit 1, stdout empty, log line (fail open, as E24).
- Stop. E340 stop `lean-rules:research` at `brainstorming 0 0 0`: unchanged, stdout empty. E341 stop payload with no `agent_type` at `brainstorming 0 0 0`: unchanged. E342 stop `lean-rules:reviewer` at `brainstorming 0 0 0`: unchanged. E343 stop `lean-rules:reviewer` at `brainstorming 0 1 0`: unchanged.
- Whole loops. E344 standard: `research 0 0 0`; stop `research` gives `research 1 0 0`; prompt `1` gives `brainstorming 0 0 0`; Write the design doc gives `brainstorming 1 0 0`; prompt `1` gives `documentation 0 0 0`; stop `documentation`, prompt `1` gives `implementation 0 0 0`; stop `implementation`, prompt `1` gives `review 0 0 0`; stop `reviewer` with `FINAL: PASS`, prompt `1` gives `research 0 0 0` and DONE. E345 unattended: prompt `build X. run unattended` gives `research 0 1 0`; stop `research` gives `brainstorming 0 1 0`; Write the design doc gives `documentation 0 1 0`; stops of `documentation` and `implementation` give `implementation 0 1 0`, `review 0 1 0`; stop `reviewer` with `FINAL: PASS` gives `research 0 0 0`.
- Speed. E346 Manager Write of the design path, median of 5: fails above 200 ms (target 15).

Skill and agent tests (new group B, structure; `SK` = `skills/brainstorming/SKILL.md`):
- B1 frontmatter has exactly `name: brainstorming` and a `description` of at most 300 characters.
- B2 required strings all present: `Ask one question at a time`, `2-3 real alternatives`, `chunks of about 200 words`, `Never start a server`, `/tmp/brainstorm/<topic>-design.md`, `docs/design/YYYY-MM-DD-<topic>-design.md`, `docs/design/mockups/`, `Builder check. Read only`, `nothing important left`, `Answered`, `Minor`, `Theirs`, `## Starting early`, `## Unattended`, `Idea from obra/superpowers (MIT, commit 522986d)`.
- B3 the seven template headings `## 1 Intent`, `## 2 Goals, non-goals, anti-goals`, `## 3 Constraints`, `## 4 Approaches`, `## 5 Decided`, `## 6 Left to the builder`, `## 7 Builder check` appear in that order.
- B4 `SK` ≤ 7,000 bytes. B5 `SK` holds none of `HARD-GATE`, `start-server`, `visual-companion`, `YAGNI` (no copied superpowers terms). B6 `SK` equals the text in brainstorming.md byte for byte.
- A10 `agents/reviewer.md` holds `Builder check` and `nothing important left`; `agents/documentation.md` holds `docs/design/`. A1 still reads "six agent files".

Live checks (add to Live checks; real session, scratch repo):
- LC18 Approve research with `1`: Claude's reply shows it got BRAIN-ADV and loads `lean-rules:brainstorming`; it asks one question; after the design is agreed it saves `docs/design/<date>-<topic>-design.md`; the state file reads `brainstorming 1 0 0`; `1` then moves to `documentation` (U14).
- LC19 Builder check: the Manager spawns `lean-rules:reviewer` at stage `brainstorming` with the exact brief: allowed; state unchanged; the reply is ranked questions or `nothing important left`; no file appears under `docs/reviews/` and the reply has no `FINAL:` line (U15).
- LC20 Fresh session, the user says "let's brainstorm X": the Manager sends the early-start message from the skill, spawns research, saves no design doc; after `1` the brainstorm starts.
- LC21 Mockup: accept the offer; the Manager writes `docs/design/mockups/<date>-<topic>-1.html`; open it from disk in a browser: it renders with no network; no server process was started.

Unverified, added: U14 the Skill tool loads the plugin skill by the name `lean-rules:brainstorming` and the Manager follows it (LC18). U15 the reviewer follows the builder-check brief and writes no report (LC19).

### 13. Docs to change in the same change (exact wording)

1. `lean-rules/README.md`. Line 3: `adds three slash commands and five helper agents` becomes `adds four slash commands and six helper agents`. Line 70: `Work runs through four steps, and you approve each one.` becomes `Work runs through five steps, and you approve each one.` Replace the Mermaid block (lines 72-80) with:
   ```
   flowchart LR
     A[Research] --> B{You approve}
     B --> H[Brainstorming with you]
     H --> I{You approve}
     I --> C[Documentation]
     C --> D{You approve}
     D --> E[Implementation]
     E --> F{You approve}
     F --> G[Reviewer: Final Pass or Fail]
   ```
   Line 82: `skips the three approval stops` becomes `skips the four approval stops`. After the agents table (line 64) add: `Brainstorming has no agent. Claude runs it in chat with you (skill `lean-rules:brainstorming`): one question at a time, two or three approaches with a recommendation, then a design doc in `docs/design/` that you approve before specs are written. A fresh reviewer reads the design first and lists what it would have to guess.` Line 93: re-measure the always-on cost with `claude plugin details lean-rules` and write the number. Not part of this change but stale: line 54 `The five agents` (six exist).
2. `lean-rules/docs/landing.md`. Line 3 status: append `; the brainstorming stage (F12, decisions-log D-BRAIN-1, 2026-12-13) is specified and not built`. Line 5 becomes: `A small, fast Claude Code plugin: fixed rules at every session start; standard mode (four approval stops) and unattended mode; an unswitchable git-safety check; living project docs; a brainstorming step before specs; six helper agents. Manager = the main Claude; Iteration Loop = Research → approval → Brainstorming → approval → Documentation → approval → Implementation → approval → Final Pass/Fail.` Line 9 becomes: `- Standard mode (default): asks when unclear; stops for approval after Research, Brainstorming, Documentation and Implementation (short summary, numbered options).` Files table: new row `| `skills/brainstorming/SKILL.md` | [brainstorming](systems/brainstorming.md) |`. Line 39: `Hard limits (test S5): ≤ 17 files, ≤ 55,296 bytes (D-BRAIN-1; were 16 and 46,592).` Budget rows: `rules/rules.md` limit `≤ 4,100 (D-BRAIN-1)`; `scripts/loop-gate.sh` limit `≤ 12,000 (D-BRAIN-1)`; `agents/documentation.md` `≤ 1,260`; `agents/reviewer.md` `≤ 1,400`; new row `skills/brainstorming/SKILL.md` `≤ 7,000`; total row `17 files`. After the build replace limits by measured bytes.
3. `lean-rules/docs/spec-rules-text.md`. In the fenced rules text, line 28 and line 29 become the new lines 20 and 21 of section 8 above (line 29 also gains the Bypass sentence that D-LOOP-17 put in the real `rules.md` but not in this file); line 32 `three` becomes `four`; row D4 phrase `Skip the three approval stops` becomes `Skip the four approval stops`; add row `| P30 | Brainstorming is run by the Manager, no agent | 29 | `Brainstorming has no agent` |` and in row P21 add the phrase `Research → approval → Brainstorming`. Size line: about 4,038 bytes, limit 4,100. Other drift in that file is out of scope.
4. `lean-rules/docs/systems/rules-injection.md` line 32 and every other R2 mention: `R2 `rules.md` ≤ 4,100 (D-BRAIN-1) bytes (was 3,950).` R3 phrase list gains the three phrases of section 12.
5. `lean-rules/docs/systems/tests-and-ci.md`: S5 line `≤ 17 files and ≤ 55,296 bytes (D-BRAIN-1; was 16 and 46,592)`; S7 line adds `skills/brainstorming/SKILL.md`; R2 line `≤ 4,100`; add `B1-B6 skill cases and A10 are in brainstorming.md and loop-enforcement.md section 12`; add live checks 18-21.
6. `lean-rules/docs/systems/unattended-mode.md` line 32: `The three approval stops are skipped.` becomes `The four approval stops are skipped.` Under "Duties in the mode" add: `- Brainstorming runs with no questions to the user: the Manager picks the approach, logs every choice, and the gate moves on when the design doc is saved ([brainstorming](brainstorming.md)).`
7. `lean-rules/docs/systems/agents.md`: Status line adds the reviewer line and documentation line changes; section reviewer.md gains the new bullet of section 9; section documentation.md line 10 changes; test list: A8 budgets 1,400 and 1,260, new A10.
8. `lean-rules/docs/systems/marketplace-listing.md` lines 15 and 24, `.claude-plugin/plugin.json` (section 9) and `.claude-plugin/marketplace.json` line 27: marketplace description becomes `STATUS: v0.4. Small and fast: the rules at every session start, standard and unattended modes, a brainstorming step before specs, a git-safety check, living docs and six helper agents.`; plugin description as in section 9.
9. `lean-rules/docs/roadmap.md` (F12 row, written), `lean-rules/docs/CHANGELOG.md` (entry, written), `lean-rules/docs/decisions-log.md` (D-BRAIN-1, written), `lean-rules/docs/handoff.md` (Manager rewrites: step of the loop, awaited approval, next step).
10. This doc: after the build, status line and Limits section get the measured numbers; the old "Stage tables", state line and Spawn check carry the pointer below.

### 14. Known gaps added

- Done is a file save, not a check: see brainstorming.md Known gaps.
- Bypass: a design-doc save under bypass does not set `done`.
- Only the project root `docs/design/` counts.
- Re-entering brainstorming needs a research spawn and a new approval; there is no stage jump (Q2, Edge cases).
- A research run at `brainstorming` changes no state, so its output needs no approval; the user sees it in chat.

## Change set 2026-12-11 (D-LOOP-17; built 2026-12-11)

The user approved four fixes (2026-12-11), from the research log `docs/research/2026-12-11-lean-rules-gate-four-problems.md`. Choices the user did not state are marked "Documentation agent proposal - needs the user's approval" and sit in decisions-log.md (D-LOOP-17). Where this section and an older line disagree, this section wins; the older lines carry a pointer.

Fix 1. Approval by "approve". A prompt counts as approval if, after the trim (spaces and the JSON escapes `\n` `\t` `\r`) and lower-casing, it either (a) matches the old rule `^(option )?1[.!)]*$` or `^approved[.!)]*$`, or (b) STARTS with `approve` or `approved` and the next character is not a letter. Raw-JSON test for (b): `[{,][[:space:]]*"prompt"[[:space:]]*:[[:space:]]*"(ws)*approved?[^a-z]` (`ws` as in "Mode `prompt`"; a closing quote or a `\` of `\n` counts as the non-letter). Everything after the word is ignored, so `approve raise the cap`, `Approve`, `approved!` and `approved, but change the plan` all count. Must NOT match: `don't approve`, `not approved`, `I approved it`, `disapprove`, `unapproved` (they do not start with `approve`), and `approval`, `approves`, `approver` (a letter follows `approve`/`approved`). Why this rule: it is one regex, no word list, and the "starts with" test cannot be satisfied by a refusal because refusals put another word first. Known cost: `approve, but don't do X` approves (the user chose "starts with"). Old tests E87 and E88 change (Tests, Group U). `1` is still exact: `1 raise the cap` is not approval.

Fix 2. Approval after a reviewer FAIL goes back to implementation. How the gate knows: `stop` mode already tests the raw payload text for `FINAL: FAIL` in unattended mode (Mode `stop` step 4); it now runs the same test in standard mode. State format: `done` gets a third value, `2` = "the reviewer returned and said FAIL"; state regex becomes `^(research|documentation|implementation|review) [012] [01] [01]$`. Only `stop` writes `2`, only at stage `review`. Rules:
1. `stop`, agent = `A(stage)`, stage `review`, `unattended` = 0: `done` = 2 if the payload contains `FINAL: FAIL`, else 1 (PASS, no verdict, unreadable). Other stages: `done` = 1 as before. Unattended: unchanged (`review 1 1 0` on FAIL, `research 0 0 0` otherwise).
2. `prompt`, approval, stage `review`, `done` = 2: state becomes `implementation 0 0 0` (bypass 0, unattended 0), print FIX. `done` = 1: DONE as before.
3. Everywhere the gate tests `done` = 1 (prompt approval, WAIT, ORDER-WAIT in the spawn check), read "`done` is 1 or 2". A non-approval at `review 2` prints WAIT; the spawn rules (steps 5, 6) set `done` = 0 as before, so a backward spawn of `implementation` from `review 2 0 0` is allowed and writes `implementation 0 0 0` (E77 behaviour, now also E292).
4. FIX text (new message, exact, in Messages): `lean-rules loop: the user approved the fix after the reviewer's FAIL. Stage is now implementation: spawn lean-rules:implementation.`
Why `done` = 2 and not a fifth field: no new field to parse, the regex changes by one character, old state files stay valid.

Fix 3. Bypass is never a numbered option (rules text only; no gate change). The Manager tells the user the phrase in plain text. New sentence appended to rules.md line 21, exact (hand count 81 bytes with the leading space): ` Bypass is never an option: tell the user to type "lean-rules: bypass this turn".` Size: rules.md 3,832 now (cap 3,850, R2); 3,832 + 81 = about 3,913, so the cap must rise (D-LOOP-17 proposal: R2 limit 3,950). Test R3 `PHRASES` gains `Bypass is never an option`.

Fix 4. Git commit refused with SRC. Report: the Manager's `git add ... && git commit -m "..." && git push ...` was denied "the Manager may not read or edit project source itself" (SRC), although Step 3 says `git add` and `git commit` pass. Exact blocked command (the commit message has real line breaks, shown here as `\n`; the paths are as the Manager typed them):

```
cd /home/user/AjsClaudeCodeTools && git add docs/handoff.md docs/research/2026-12-10-lean-rules-scope.md && git commit -q -m "Research lean-rules brief over-scoping; update handoff\n\n   Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n   Claude-Session: https://claude.ai/code/session_01Qoh75FxReYGzVw7NQBzxoB" && git push -u origin agent/beautiful-euler-y37zmg 2>&1 | tail -2
```

Hypothesis (not confirmed; the gate script could not be read by the Manager or the research agent): Step 6 (redirects) runs on every segment including git segments, and `>` inside quotes counts as a redirect (Known gaps, "Quote-aware cutting" line). The `>` after `anthropic.com` is then a redirect whose target is the next word, `Claude-Session:` (a project file name that is not docs and not `.md`, so source) → SRC. Step 3's "git segments skip checks" does not cover Step 6.

Steps for the Implementation agent, in this order:
1. Reproduce before changing anything. Write the command above to a scratch test (cwd = the fixture project `P`, with `cd <P>` in place of the repo path, state `research 0 0 0`, Manager payload) and run the gate in `pre` mode. Record: the stdout (expected under the hypothesis: deny SRC). Then run these variants and record each: (a) the message on one line (no line breaks); (b) the message without `<noreply@anthropic.com>`; (c) `git commit -m "a <b@c.d>"`; (d) `echo "a > src/boss.cs"`. Put the table in the Reviewer-facing report.
2. Cause confirmed = the exact command denies SRC, variant (b) passes, and variant (c) or (a) shows the `>` is the trigger. Then fix only that: a `>` (and `<`) inside a quoted string is protected like a quoted separator (Quote-aware cutting: the protected set gains `>` and `<`; the byte is the same 0x01; the redirect rewrites run before the scan and are unaffected). A `>` outside quotes still redirects, in git segments too (E298-E300).
3. If the exact command passes, or the trigger is anything other than a quoted `>`: STOP. Change nothing for Fix 4; report the recorded table and the segment that denied. Fixes 1-3 still go ahead.
Spec text changed by Fix 4 if confirmed: Known gaps "Quote-aware cutting" sentence "`>` and `<` inside quotes do not redirect (D-LOOP-17); `echo "a > src/x.cs"` passes" is replaced by "`>` and `<` inside quotes do not redirect (D-LOOP-17); `echo "a > src/x.cs"` passes".

Sizes. `loop-gate.sh`: 10,997 of 11,000 (Status line), so the changes do not fit. Estimate (counted, not measured): Fix 1 about +15, Fix 2 about +230 (FIX message about 165, state regex and branches about 65), Fix 4 about +10 if confirmed; total about +255 → about 11,252. D-LOOP-17 proposal: limit 11,400 (E134). If the measured size is above 11,400 the Implementation agent stops and reports; it does not raise the limit. `rules.md`: cap 3,850 → 3,950 (R2). Plugin total (S5 cap 46,080 bytes, 16 files): about +81 bytes in rules.md, +255 in the gate; measure with S5; if it fails, stop and report. `plugin.json` version 0.3.1 → 0.3.2 (`tests/check_version_bump.py`).

## Change set 2026-12-10 (D-LOOP-14; built 2026-12-10)

The user approved four changes. Every choice inside them that the user did not state is marked "Documentation agent proposal - needs the user's approval" and is listed in decisions-log.md (D-LOOP-14). The gate script, the tests and the new agent file are built (2026-12-10) from this page and from [agents.md](agents.md).

1. Git gap closed (Step 0 (d)). Before: a command whose first word is `git` was never denied by the brace test, so `git status; tee ~/.claude/lean-rules-{state,x}/S1` got through (E184). Now that exemption holds only when no segment other than a git segment names `.claude/`. E184 now denies.
2. Quote-aware cutting (section "Quote-aware cutting"). Before: the gate cut a command at `; | & ( ) { }` and the backtick even inside quotes. So `sed -i 's/(a)/(b)/' src/a.cs` and `grep -n "a\|b" src/a.cs` were ALLOWED for the Manager, while the same commands without those characters were denied. Now a separator inside a quoted string does not cut.
3. Project code is run by the tester (section "Running project code: the tester"). The Manager may not run programs that execute project code (scripts, tests, builds, interpreters). It spawns the new agent `lean-rules:tester` (Haiku; tools Bash and Read) and reads its report. Real case: in a Unity game project the Manager ran `bash Tools/Unity/eval.sh`, which ran C# code that edited a prefab (a saved game object); the gate saw only `bash` and a file name.
4. Size limits: `loop-gate.sh` 9,500 to 11,000 bytes (E134 and everywhere it is quoted; the user raised 10,000 to 11,000 when approving the spec); plugin file cap 15 to 16 (test S5) for the new agent file. The byte arithmetic is in Limits ("Byte arithmetic"); it is an estimate and must be measured. The arithmetic also shows the S5 byte cap (40,960) is too small; the proposed new cap is 44,032.

## In plain words

Today the Iteration Loop (Research, Documentation, Implementation, Review, the user approving between) is written advice. The Manager (the main Claude) can ignore it and read code itself. This feature makes hooks enforce it:

- The Manager may not read or edit project source itself. It must spawn the lean-rules agent for the current stage. Docs and `.md` files stay open.
- The Manager may spawn only lean-rules agents, only in loop order. A later stage starts only after the user approves the earlier one.
- The user approves with the number `1`, or with a message that starts with `approve` or `approved` (D-LOOP-17, Fix 1). Nothing else counts. After a reviewer FAIL, an approval sends the loop back to implementation (Fix 2).
- The user can type `lean-rules: bypass this turn` to let one blocked turn through.
- Agents (subagents) pass freely. Unattended mode skips the approvals, never the agents.
- The Manager may not run project code (tests, builds, scripts, interpreters). It spawns `lean-rules:tester`, which runs the commands one at a time and reports.

Terms. Manager: the main Claude; its hook payloads have no `agent_id` (T:100). Subagent: an agent the Manager started; its payloads have `agent_id` (T:101). Stage: where the loop is: `research`, `documentation`, `implementation` or `review`. Stage agent: the agent of a stage: `research`, `documentation`, `implementation`, `reviewer`. Gate: the script `scripts/loop-gate.sh`. State file: one small file per session holding the stage. Source: any project file the gate does not call open. Fail open: when the gate itself breaks, the action goes ahead and the break is logged. Segment: one piece of a shell command that the gate checks on its own. Separator: one of `; | & ( ) { }` or the backtick; the gate cuts a command into segments at separators. Protected separator: a separator inside a quoted string, which does not cut (section "Quote-aware cutting"). Tester: the agent `lean-rules:tester`, which runs commands for the Manager. Job: one full command line given to the tester. RUN set: the program names the Manager may not run (section "Running project code: the tester").

## Sources

Cited as `R:n`, `V:n`, `T:n` (line n). Nothing about Claude Code behaviour is stated without one; anything else is under "Unverified".
- R = `docs/research/lean-rules-loop-enforcement-2026-12-08.md`
- V = `docs/research/lean-rules-loop-enforcement-2026-12-08-review.md`
- T = `docs/research/lean-rules-agent-id-live-test-2026-12-08.md` (one run, CLI 2.1.339)
- Other lean-rules docs, cited `G:n`, `UM:n` (line n): `systems/git-guard.md` (G), `systems/unattended-mode.md` (UM); also `systems/agents.md`, `systems/tests-and-ci.md`, `decisions-log.md`.

## Files

Shipped, under `lean-rules/plugins/lean-rules/`:
- NEW `scripts/loop-gate.sh`: POSIX `sh`, no Python, no `jq`; one script, first argument is the mode `pre`, `prompt` or `stop`; ≤ 11,000 bytes (user, D-LOOP-14 approval; was 10,000 proposed, 9,500 in D-LOOP-12 and 9,400 in D-LOOP-11; built 10,997). One script file; with the new `agents/tester.md` the plugin has 16 files (test S5 cap 16, D-LOOP-14).
- CHANGED `hooks/hooks.json` (below); ≤ 1,800 bytes.
- CHANGED `rules/rules.md`: one sentence added (F11, built); then (D-LOOP-14) one bullet and three words for the tester (section "Rules text change"); ≤ 3,700 (D-LOOP-16) bytes.
- CHANGED `.claude-plugin/plugin.json`: `version` 0.1.0 → 0.2.0 (loop gate, built), then 0.2.0 → 0.3.0 (D-LOOP-14: tester agent, quote-aware cutting, project-code rule) (landing.md "Maintenance").
- NEW `agents/tester.md`: exact text in [agents.md](agents.md); ≤ 1,550 bytes (proposed A8 budget).
- Not changed: `unattended.sh` (the gate reads the unattended phrase itself), `git-guard.sh`, `handoff-reminder.sh`, `hooks/hooks.json` (the matcher already holds `Agent`, so the tester spawn reaches the gate), the five older agents, skills.

Written at run time, never shipped, never in git: the state directory `$HOME/.claude/lean-rules-state/` (section State).

## hooks.json (exact; one line in the file, wrapped here)

```json
{"hooks":{
"SessionStart":[ unchanged ],
"UserPromptSubmit":[{"hooks":[
  {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/unattended.sh\"","timeout":5},
  {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh\" prompt","timeout":5}]}],
"PreToolUse":[
  {"matcher":"Bash", ... unchanged git-guard group ...},
  {"matcher":"PowerShell", ... unchanged git-guard group ...},
  {"matcher":"Read|Grep|Glob|Edit|Write|NotebookEdit|Bash|PowerShell|Agent","hooks":[
    {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh\" pre","timeout":10}]}],
"SubagentStop":[{"matcher":"*","hooks":[
  {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh\" stop","timeout":5}]}],
"Stop":[ unchanged ]}}
```

- No `onFailure` on any loop-gate handler: a crash or timeout lets the action go ahead (R:120, "Without it, most hook failures let the action go ahead"). This is the fail-open choice (hole d).
- Bash and PowerShell get two PreToolUse hooks (git-guard and the gate). Both run; `deny` beats `ask` (R:115).
- `SubagentStop` with matcher `*` is the shape the live test used (T:18). SubagentStart and Stop are not used.
- Matcher `Read|...|Agent` uses `|` between tool names. Unverified for PreToolUse (U5); live check LC8.

## Payload fields used

| Field | Event | Meaning | Source |
|---|---|---|---|
| `agent_id` | PreToolUse, SubagentStop | present only for a subagent; absent (key not in the JSON) on the Manager | T:63, T:100-101 |
| `agent_type` | SubagentStop | the subagent's agent name; `general-purpose` seen | T:58, T:101 |
| `session_id` | all | same for the Manager and its subagents, so it cannot tell them apart | T:102 |
| `cwd` | PreToolUse | folder of the call | T:68 |
| `tool_name` | PreToolUse | `Read`, `Agent`, `Bash` seen | T:54-59 |
| `tool_input.file_path` | PreToolUse Read | path read | T:68 |
| `tool_input.command` | PreToolUse Bash | command | T:80 |
| `tool_input.subagent_type` | PreToolUse Agent | agent name; `general-purpose` seen | T:76, V:37 |
| `last_assistant_message` | SubagentStop | the subagent's final text | T:78 |
| `prompt` | UserPromptSubmit | the user's text; read as in `unattended.sh:5` | UM (live check 2 passes, roadmap F2) |

Never use `agent_type` to tell Manager from subagent: it is also present on the main thread when Claude Code starts with `--agent` (V:16, R:114). Only `agent_id` decides.

A hook that denies: output `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"<message>"}}`, exit 0 (as G, "Answer"); `deny` prevents the call and the reason is shown to Claude (R:115). The gate never outputs `ask`, so `permission_mode` is irrelevant to it.

## State

- Directory `$HOME/.claude/lean-rules-state/`; file `<session_id>`. Outside every project, so never in git and never shared between devices (hole c; V:58 says a project file is shared by parallel sessions and churns git).
- `session_id` must match `^[A-Za-z0-9_-]+$`. Anything else (empty, `.`, `/`) → fail open and log (stops path tricks).
- Content, one line, four space-separated fields: `<stage> <done> <unattended> <bypass>`, regex `^(research|documentation|implementation|review) [012] [01] [01]$` (`2` added by D-LOOP-17; `brainstorming` added to the stage list by D-BRAIN-1, see "Change set 2026-12-13", section 1).
  - `stage`: where the loop is. Default `research`.
  - `done`: 1 once the stage's agent has returned; 2 once the reviewer returned with `FINAL: FAIL` in standard mode. Default 0.
  - `unattended`: 1 while an unattended run is on. Default 0.
  - `bypass`: 1 from a bypass prompt until the next prompt. Default 0.
- Missing file = `research 0 0 0`. Reads never create it; `prompt` and `stop` and a backward spawn write it. Missing directory: `mkdir -p`; failure → fail open and log.
- A file that does not match the regex is treated as `research 0 0 0` (fail closed for state) and a log line `corrupt state` is written; the next write replaces it.
- Write: `printf` to `<file>.$$` then `mv` onto the file. Concurrent hooks: last write wins (rare; only prompt, stop and backward spawns write).
- Log `$HOME/.claude/lean-rules-state/gate.log`: one line `<epoch seconds> <mode> <reason>`. A session id cannot be `gate.log` (the dot is not allowed).
- Cleanup, only when a state file is created: `find <dir> -type f -mtime +30 -exec rm -f {} +`; then `gate.log` cut to its last 100 lines.
- Survives compaction, `/clear`, resume only if `session_id` stays the same across them. Unverified (U4, R:177 never tested it). If an id changes, the new session starts at `research 0 0 0` (strict, safe) and the user can use the bypass phrase. Live check LC11 records what happens.

## Stage tables

Superseded 2026-12-13 (D-BRAIN-1): the table gains a `brainstorming` row between research and documentation; the exact new table is in "Change set 2026-12-13", section 1.

| Stage | Stage agent | Next stage |
|---|---|---|
| research | `research` | documentation |
| documentation | `documentation` | implementation |
| implementation | `implementation` | review |
| review | `reviewer` | (loop complete) |

`helper` and `tester` are in no row: they belong to no stage (Spawn check steps 2 and 2a).

An agent name is `NAME` or `lean-rules:NAME`; the gate strips a leading `lean-rules:` before comparing (the form plugin agents appear in is unverified, U2, U3).

## Shared reading rules

- Read stdin; `tr '\n' ' '`. Read string fields with the reader in G:29-33 ("Input": regex with the leading `[{,]`, unescape order). Fields nested in `tool_input` match the same way.
- Why the leading `[{,]` also defeats forgery: text inside a JSON string has its quotes escaped (`\"`), so the Manager cannot fake a top-level `"agent_id":"..."` key by putting it in a command or file content (E4).
- "Has `agent_id`" = the raw text matches `[{,][[:space:]]*"agent_id"[[:space:]]*:[[:space:]]*"[^"]`.
- Any failure to read a needed field, any non-JSON input, an unknown mode argument: fail open (section Fail open).

## Mode `pre` (PreToolUse), in this order; first hit decides

0. STATE check, for every caller including subagents, before anything else. Only runs if the raw payload text contains `lean-rules-state`, `loop-g` or `.claude` (one `case`; the last two are new, finding 1). Then:
   - Path tools (`Read`, `Edit`, `Write`, `NotebookEdit`: the path; `Grep`, `Glob`: `path`): unchanged. Normalise the path (below); hit if a component equals `lean-rules-state` or the last component ends `loop-gate.sh`. These fields are literal text, never expanded by a shell, so no pattern rule is needed.
   - `Bash`/`PowerShell`: first the whole-command check (d), then the per-segment checks.
   - (d) Whole command, tested once before any splitting (option B, user 2026-12-10; D-LOOP-12). Brace hit: the command text contains `.claude/` and, anywhere after the first `.claude/`, a `{`. Exact test: `case $cm in *.claude/*\{*)`. A brace hit is a STATE hit, unless BOTH (1) and (2) hold. (1) The command's first word is `git`: the command text with leading spaces and tabs removed is exactly `git` or begins with `git` and a space or tab (`case $cm in git|git\ *|git<tab>*`; no `sudo`, `env`, `VAR=1` or `\` handling, so `sudo git ...` and `FOO=1 git ...` are not exempt). (2) No segment other than a git segment contains `.claude/` (D-LOOP-14, change 1). A git segment is a segment whose first word is `git` after the wrapper strip: the same test that skips git segments below, so inside a longer command `sudo git x` and `FOO=1 git x` count as git segments. Segments are cut as in "Quote-aware cutting". In code this is one flag that the segment pass of Step 0 sets when a non-git segment holds `.claude/`; no new process. Before D-LOOP-14 only (1) was tested, so `git status; tee ~/.claude/lean-rules-{state,x}/S1` passed (E184); it now denies. Documentation agent proposal - needs the user's approval: (1) is kept and (2) is added (the user's wording was "the exemption applies only when no segment other than git segments names `.claude/`"); the alternative is (2) alone, which would also exempt `sudo git ...; ...{x}` and `FOO=1 git ...`. `$cm` here is the command as the PowerShell lower-casing leaves it (lower-cased for PowerShell, as typed for Bash); `.claude/` is matched with a forward slash only (a PowerShell `.claude\{x}` is not seen; known gap). Why it exists: the segment builder replaces `{` and `}` by line breaks (`loop-gate.sh` line 116, `s/[;|&(){}\`]/\n/g`), so no segment ever holds a brace and (c) cannot test one. Brace expansion (`.claude/lean-rules-{state,x}/S1`) is therefore caught only here. The test is deliberately blunt: it does not look at which words hold the brace, so any `{` later in the command counts.
   - Segments, as in G "Segments" steps 1-4 (lines 38-41), but cut quote-aware (section "Quote-aware cutting"); on a parse doubt (an unclosed quote) Step 0 uses the old cut at every separator, so it is never weaker than before D-LOOP-14. A segment whose first word is `git` is skipped. Any other segment is a hit if (a) it contains `lean-rules-state` or `loop-g`, or (b) it contains `.claude` together with `lean-rules-s`, or (c) one single word of it (split on spaces, globbing switched off with `set -f`; in this test `\` is read as `/`, for PowerShell paths) contains `.claude/`, and the path component right after the first `.claude/` of that word (the text up to the next `/`) contains at least one of `*` `?` `[` `$` and is followed by a `/` (anything may follow it, or nothing). `{` is not in (c): the first fix put it there, but a segment never holds one, so it could never match. Examples that hit (c): `.claude/*/t1`, `.claude/$S/t1`, `.claude/lean-rules-stat[e]/t1`, `.claude/lean-r*/`. Plain substring and `case` tests, no process started, no case folding other than the PowerShell lower-casing already done.
   - Hit on (a), (b), (c) or (d) → deny STATE. Content of Write/Edit is never searched (docs may mention the names). Bypass never opens this check.
   - Why (finding 1): the old literal match was beaten by `lean-rules-stat[e]`, `lean-rules-st*`, `lean-rules-st""ate`, `S=lean-rules-state; ... $S/t1` and `loop-g*.sh`. (a) catches a shortened or globbed script name; (b) catches a globbed or quote-split state-directory name as long as the split is after the `s` (`lean-rules-st""ate` and `lean-rules-stat[e]` still hold `lean-rules-s`); (c) catches a glob or variable in the place of the state directory's name, right under `.claude/` (the state directory and the installed plugin live there); (d) catches brace expansion, which the segment split hides from (a) to (c).
   - Narrowed on purpose (user, 2026-12-08, after the first wording denied too much): these now pass Step 0: `cat $HOME/.claude/settings.json`, `ls ~/.claude/plugins/cache/lean-rules`, `find .claude -name "*.md"`, `if [ -d .claude ]`, `ls ~/.claude/*`, `ls C:/x/.claude/worktrees/w/lean-rules/docs` (E167-E172). Tests are E142-E152 (deny) and E167-E192. Note that (d) overrides part of this narrowing for braces: `ls ~/.claude/{a,b}` is now denied (E181).
   - False positives that remain, accepted: a non-git shell command that names `.claude` with `lean-rules-s` (a worktree or folder named `lean-rules-spec` under a path with `.claude`), or a word with a glob or `$` as the component right after `.claude/` and a `/` after it (`ls ~/.claude/*/`, `cat $HOME/.claude/$PROJECT/x`), or, from (d), any non-git-first command that holds `.claude/` and later a `{` anywhere, even in an unrelated word or segment (`ls ~/.claude/{a,b}`, `cat ~/.claude/x; mkdir docs/{a,b}`, `cat ~/.claude/settings.json | awk '{print $1}'`, a PowerShell `gc $home/.claude/x | % { $_ }`, `echo "$HOME/.claude/"; f() { :; }`, `FOO=1 git log; echo .claude/{x}`), or, since D-LOOP-14, a git-first command with a non-git segment that holds `.claude/` and a later `{` (`git log; cat ~/.claude/x; echo {a,b}`, E185), or any non-git command naming `loop-g` (for example `grep -r loop-g docs`). These are denied with STATE, for subagents too; bypass does not open them. The STATE text then reads as if the loop state were touched. `git ...` segments stay exempt (E154), and since D-LOOP-14 a quoted commit message is no longer cut at `;`, `|`, `&`, `(` or `)`, so its later part is not tested (before, it was). The Read, Edit, Write, Grep and Glob tools are not affected. Cost: any payload that contains `.claude` (for example a `cwd` under `.claude/worktrees`) runs this check, including subagent calls; the speed limits do not change.
1. Subagent: payload has `agent_id` → exit 0, no output. (Hole f.)
2. `tool_name` not in the matcher list → exit 0.
3. Read state (section State). Fields missing for the tool (below) → fail open.
4. `bypass` = 1 → exit 0.
5. By tool:
   - `Agent` → section Spawn check.
   - `Read`, `Edit`, `Write` (field `file_path`), `NotebookEdit` (field `notebook_path`): normalise; classify; source → deny SRC.
   - `Grep`, `Glob` (field `path`; missing = `cwd`): normalise; classify as a folder; source → deny SRC. A call without `path` is therefore denied (the deny text says docs stay open; the Manager passes `path: docs`).
   - `Bash`, `PowerShell` (field `command`) → section Bash.
6. Otherwise exit 0, no output.

Field names `notebook_path`, `path`, and that a missing `path` means the cwd, are unverified (U6); only `file_path` (Read), `command`, `subagent_type` are verified (T:68, T:80, T:76).

### Path normalisation

1. Unescape the string as in G; turn `\` into `/`.
2. Not starting with `/` or a drive letter (`X:`) → prefix `cwd/`.
3. Collapse lexically: drop empty and `.` parts; `..` removes the previous part. No symlink resolution.
4. Drive spelling (finding 2): if the result is `/X` or starts `/X/` with `X` one letter (Git Bash `/c/Users/...`), rewrite it to `X:` or `X:/...`, the letter kept as typed (`/c/Users/a` → `c:/Users/a`). A result starting `/X:` loses its leading `/` as before. Applied to the path and to `cwd` alike, so both end in the same spelling. Limit: on Linux or macOS a real project under a one-letter top folder (`/a/proj`) is rewritten too; both sides are rewritten the same way, so the compare still works, but the `[ -e ]` tests (root search, existence checks) then fail and the root falls back to `cwd`. Accepted: the plugin targets Git Bash on Windows (landing).
5. Project root = from `cwd` upward, the first folder holding `.git` (a folder or file, tested with `[ -e ]`, no process started); none found → `cwd`.
6. Compare (finding 3): path equal to root or under `root/` → inside; rest = relative path. Anything else → outside. First compare as typed; only when that fails, lower-case both (`tr A-Z a-z`, one process each, so a path that starts with the root as typed costs nothing) and compare again; the relative path is then taken from the lower-cased text, which is safe because classify already ignores case. So `C:/Users/X`, `c:/users/x` and `C:/USERS/X` are the same folder. False positive: on a case-sensitive file system (Linux) a different folder that differs from the project only in letter case is also seen as inside; `Read` has no existence check, so it is denied. Accepted. A shell word is still tested with `[ -e ]` as typed first (existence required), so on Linux a wrong-case shell path is not denied.

### Source or open (classify)

Inside paths, lower-cased for matching only. Open if any:
- any part equals `docs`;
- for a file: name ends `.md`;
- first part is `.claude` or `.git`.
Otherwise source. A folder equal to the root is source. Outside paths are open (tool-result files, temp folders, home).

So open: `docs/…` anywhere (`lean-rules/docs/x.html` too), `README.md`, `CHANGELOG.md`, `.claude/…`. Source: everything else in the project: `.cs`, `.gd`, `.json`, `.png`, `notes.txt`, `src/docs`-less folders, config files.

### Spawn check (`Agent`)

Steps 3 to 6 are replaced 2026-12-13 (D-BRAIN-1) by "Change set 2026-12-13", section 3.

Let `S` = `subagent_type` with a leading `lean-rules:` removed; `C` = the current stage; `A(C)` = its agent.
1. `S` empty, missing, or not one of `research documentation implementation reviewer helper tester` → deny NONLEAN (covers `general-purpose`, `Explore`, any other plugin's agent: decision 5).
2. `S` = `helper`: always deny HELPER, at every stage (the user's Q6 answer, 2026-12-08: only `implementation` implements). No state change.
2a. `S` = `tester` (D-LOOP-14, change 3): allowed at every stage (`research`, `documentation`, `implementation`, `review`), in standard and unattended mode, whatever `done` is (also while a stage waits for the user's approval). No state change: the tester is not a stage agent, so it is not in the Stage table, and `stop` mode ignores it (step 2 of `stop`; E275). Why every stage: the rules text tells the Manager to check its work (rule 2) and forbids it to run code itself, so the only way to check is the tester; refusing it at some stage would block checking there (the helper is refused at every stage because the user decided that only `implementation` implements; the tester implements nothing). Documentation agent proposal - needs the user's approval: every stage, including while waiting for approval; the alternative is only `implementation` and `review`. Bypass already allows every spawn (step 4). In code: `[ $AS = tester ] && exit 0` after the helper line, `loop-gate.sh:160`.
3. `S` = `reviewer` and `C` = `implementation`: allowed, no state change (the visual-check skill spawns it, R:82; proposal D-LOOP-5).
4. Let `n(S)` be the stage whose agent is `S` (`reviewer` → review). `n(S)` later than `C`: deny ORDER-WAIT if `done` = 1, else ORDER-RUN.
5. `n(S)` equal to `C`: allowed; set `done` = 0 (a new run of this stage).
6. `n(S)` earlier than `C`: allowed; set stage = `n(S)`, `done` = 0 (redo, e.g. after a reviewer FAIL). Approvals must be given again from there.

### Bash and PowerShell

PowerShell commands are lower-cased whole (as G); the cmdlet names below are the lower-case ones.
1. Segments as G "Segments" steps 1-4 (lines 38-41), but cut quote-aware (section "Quote-aware cutting"), including dropping a leading `NAME=value`, `sudo|env|time|nohup|command|xargs` and `sh -c` wrappers. A `cd <existing folder>` changes the folder later segments use (G step 5, but only the follow-able case: absolute replaces, relative adds); any other `cd` is ignored (gap).
1a. Parse doubt (D-LOOP-14, change 2): if the quote scan found one, deny PARSE now, before any segment check. Step 0 has already run, so a Step 0 hit still says STATE.
2. Per segment, `fw` = first word with folder and `.exe` removed.
3. `fw` = `git`: find the subcommand as G "A. git" (skip `-C <dir>`, `-c x`, other `-word`). Deny SRC for `show`, `grep`, `blame`, `cat-file`; for `diff` unless an argument is `--stat`, `--name-only`, `--name-status`, `--shortstat`, `--numstat`, `--check`, `--quiet` or `--exit-code`; for `log` when an argument is `-p`, `--patch`, `-u`, `--cc`, or starts `-L`. Any other git command: no further checks on that segment (`git add src/x` and `git commit -m "cat src/x"` pass; git-guard covers their safety).
3a. RUN check (D-LOOP-14, change 3; rule in section "Running project code: the tester"): the segment is an EXEC hit if `fw` is in the RUN set and the version exemption does not apply, or if its first word is a relative path. An EXEC hit does not stop the loop; a later SRC hit still counts.
4. `fw` in the READ set: for each later word that does not start `-` and is not `>`/`>>`-related: strip quotes; if it holds `* ? [`, test its folder part (text up to the last `/`; none = the folder in use) instead, unless the word ends `.md`; if the path exists (`[ -e ]`), is inside the project and is source → deny SRC.
   READ set: `cat bat head tail less more nl tac od xxd hexdump strings sed awk gawk grep egrep fgrep rg ag ack find fd diff cmp patch ed ex vi vim nvim nano emacs code type gc get-content select-string sls`.
5. `fw` in the WRITE set (`tee cp mv install touch truncate sponge set-content sc add-content out-file copy-item move-item new-item`): targets are chosen as below; a target that is source (existence not needed) → deny SRC.
   - PowerShell writers (`set-content sc add-content out-file new-item`): one target only, as git-guard check G (G "G. PowerShell writers", `git-guard.sh` lines 141-147): the word right after `-path`, `-filepath` or `-literalpath` (the word after it is taken even if it starts `-`; the last such option wins); if none was given, the first non-option word after the cmdlet word (a word is an option if it starts `-`). All other words, including `-value x`, `x` after a path, and every other option, are not targets. Unlike G, `-append` and `-noclobber` do not exempt the command (appending to source is still a write).
   - Every other WRITE-set command (`tee cp mv install touch truncate sponge copy-item move-item`): every later non-option word is a target.
6. Redirects in any segment: after G step 1 normalisation, every word that follows a lone `>` or `>>` is a write target; source (existence not needed) → deny SRC. (`2>&1` was removed in step 1; `echo x>a.cs` is split as G check D does.)
7. After the last segment: an SRC hit → deny SRC; else an EXEC hit → deny EXEC (a command that hits both says SRC); else exit 0, no output.

Not in the READ or WRITE set on purpose: `ls`, `wc`, `file`, `stat`, `rm` (git-guard owns deletes). Build tools and interpreters (`python`, `node`, `npm`, `dotnet`, `make`) used to be allowed as a known gap (D-LOOP-10); since D-LOOP-14 they are in the RUN set (step 3a).

### Quote-aware cutting (D-LOOP-14, change 2)

Why. The cut at `; | & ( ) { }` and the backtick ignored quotes (`loop-gate.sh:116`, `s/[;|&(){}\`]/\n/g`). In `sed -i 's/(a)/(b)/' src/a.cs` the parentheses cut the command into pieces; no piece started with `sed` and held `src/a.cs`, so nothing was denied. `grep -n "a\|b" src/a.cs` failed the same way at the `|`. Found commands, now cases E193 and E194.

What. Before the cut, find the separators that sit inside a quoted string and protect them. The cut then skips protected separators. Every other step stays as it is: the redirect rewrites (`&>>`, `&>`, `>|`, `N>&M`, `<&M`), the wrapper strip, the per-segment checks. An unprotected `&` or `|` that is part of a redirect is left alone by the scan, so the rewrites still see it.

When it runs. Only if the command text (after the PowerShell lower-casing) holds a `'` or a `"`. Otherwise nothing changes and no extra process starts.

The scan. Read the text left to right with a stack of contexts. The stack starts with one COMMAND context.
- COMMAND context (the top level, or the inside of `$(...)` or of backticks):
  - Bash only: a `\` and the one character after it are kept as they are; that character is protected if it is a separator (so `echo a\;b` is one word). A `\` as the last character is kept; it is not a doubt. PowerShell: `\` is an ordinary character (it separates folders in paths). PowerShell's own escape, the backtick, stays a separator as before.
  - `'` opens a SINGLE context. `"` opens a DOUBLE context.
  - A separator is not protected: it cuts, as before. If this COMMAND context was opened by `$(`: a `(` adds 1 to its depth counter (start 0) and a `)` at depth above 0 subtracts 1; a `)` at depth 0 closes it, returns to the DOUBLE context it was opened in, and still cuts. If it was opened by a backtick: the next backtick closes it and still cuts.
- SINGLE context: every character is ordinary, including `\`; every separator is protected; the next `'` closes it. (`'it''s'` is two strings, one after the other.)
- DOUBLE context:
  - Bash only: a `\` and the one character after it are kept; that character is protected if it is a separator, so `\"` does not close the string. PowerShell: `\` is ordinary.
  - `$(` opens a COMMAND context (depth 0); the `(` still cuts. A backtick opens a COMMAND context that the next backtick closes; the backtick still cuts. Quotes inside open their own contexts, so `"$(cat "src/a.cs")"` is read correctly and `cat src/a.cs` is still seen.
  - `"` closes it. Any other separator is protected.
- Why `$(` and the backtick are not protected: they run commands, so the gate must still see them. `echo "$(cat src/boss.cs)"` stays denied (E199).

Parse doubt. At the end of the text the stack holds more than the first COMMAND context (an unclosed `'`, `"`, `$(` or backtick). Nothing else is a doubt. On a doubt:
- the command is cut with no protection at all, as before D-LOOP-14;
- Step 0 (every caller, subagents included) uses that cut and never denies for the doubt itself;
- the Manager is denied PARSE at step 1a above. A subagent is never denied for a doubt (it passes at `pre` step 1, before any shell check), and a Manager under bypass is not either (step 4).
Why fail closed for the Manager: the old cut is exactly what hid the two found commands, so a command the scan cannot read is not trusted. Cost, accepted: a here-document body with an apostrophe (`it's`) is read as an unclosed quote, so `cat <<'EOF' > docs/n.md` with such a body is denied PARSE (E218); the deny text tells the Manager to use the Write tool for docs.

What a protected separator becomes. The byte 0x01, never changed back. So a quoted word that holds a separator is no longer equal to a real file name: `cat "src/a(1).cs"` is not matched (the old cut missed it too; Known gaps). The text that is cut is otherwise the same as the typed text.

Method (Documentation agent proposal - needs the user's approval; the behaviour above is fixed by E193-E224, the method is not): one `awk` process, started only when the command holds a quote, as `cm=$(printf %s "$cm" | awk '<scan>')`, with the awk exit status 3 meaning doubt (then awk prints the text unchanged). `awk` is a POSIX tool; the gate does not use it today (only the name `awk` appears, in the READ set at `loop-gate.sh:110`); whether it is on the PATH under Git Bash is unverified (U12, live check LC15). Alternatives: a `sed` loop (one process, but a hard regular expression I could not run), or a shell loop over the characters (no process, slow in Git Bash for long commands). Any method is allowed if E193-E224 pass and the speed limit holds. I did not write or run the scan code (no shell in this task); the byte estimate for it is about 520 bytes (Limits).

### Running project code: the tester (D-LOOP-14, change 3)

Why. The gate stops the Manager reading source, but a program the Manager runs can read and change source itself, and the gate sees only the program's name and its arguments. Real case: in a Unity game project the Manager ran `bash Tools/Unity/eval.sh`, which ran C# code that edited a prefab; the gate saw `bash` and a file name and allowed it. Running tests, builds and scripts is now the job of the new agent `lean-rules:tester`.

The rule. Manager only (subagents pass at `pre` step 1; bypass at step 4). It runs per segment in step 3a. A segment is an EXEC hit when one of these is true:
1. Its first word `fw` is in the RUN set and the version exemption does not apply. `fw` is as in step 2: wrappers (`NAME=value`, `sudo|env|time|nohup|command|xargs`, `sh -c`) are already dropped, and the folder and `.exe` are removed (so `/usr/bin/python3` is `python3`). RUN set, exact: `python python3 py node npm npx pnpm yarn pytest dotnet bash sh zsh pwsh powershell cmd make cargo go unity Unity iex invoke-expression start-process`. In Bash only these spellings match; PowerShell commands are lower-cased first, so any case matches. Version exemption: the segment has at least one argument and every argument (outer quotes removed) is one of `--version`, `-V`, `-v`, `--help`, `-h`, `version`. So `python --version`, `node -v` and `go version` pass; bare `python`, bare `make`, `python --version x.py` and `python -c "..."` are denied.
2. Its first word is a relative path: of the form `NAME/rest` or `NAME\rest`, where NAME is one or more characters other than space, `/`, `\`, `~`, `$`, `:`, `<`, `>`, `=` (`.` and `..` are names). Examples: `./run.sh`, `../tools/x`, `Tools/Unity/eval.sh`, `.\build.ps1`, `docs/gen.sh` (the folder is not looked at). Not hit: `/usr/bin/ls`, `C:/x/y.exe`, `~/bin/x`, `$HOME/x` (they start with `/`, a drive letter, `~` or `$`). No version exemption. Suggested method (untested): in the segment builder's second `sed` expression, after the wrapper strip and before the folder strip, replace the `NAME/` or `NAME\` start of a segment by `RUNX ` (`s#(^|\n)[^[:space:]/\\~$:<>=]+[/\\]#\1RUNX #g`) and put `RUNX` in the RUN set; the folder strip would otherwise erase the folder, `loop-gate.sh:117`.

Documentation agent proposal - needs the user's approval, for the whole rule: the list (the user's examples plus `python3 pnpm yarn zsh cmd Unity iex invoke-expression start-process`); the version exemption; `python -c` and `node -e` denied too (the user's wording was "given a file or script", but `-c` and `-e` run code as well); the relative-path rule; absolute project paths and `~`/`$` paths not seen. Alternative: only an interpreter given a file name, which leaves `python -c "open('src/a.cs')..."` open.

Denied means: deny EXEC, message in the Messages table. Bypass opens it (step 4). Unattended mode does not (the gate stays on). A command that hits both SRC and EXEC says SRC (step 7).

Stays allowed (exact): `git` (steps 3 and git-guard); `ls`, `cat docs/a.md`, `echo`, `cd`, `mkdir`, `wc`, `which`, `rm` (git-guard owns it), and every other program not in the RUN set and not given as a relative path, with the READ and WRITE set checks as before; `claude` with any arguments (`claude plugin list`, `claude --version`; it is not in the RUN set; `claude -p` starts a new session and is a known gap); `gh`, `curl`, `date`. Documentation agent proposal - needs the user's approval: `claude` allowed. No exemption for the plugin's or the repo's own scripts: `python lean-rules/tests/test_lean_rules.py` and `sh scripts/x.sh` are tester jobs.

The Manager's side (the rules text carries the short version, "Rules text change"):
1. Collect the checks needed (compile, tests, a script). One tester run takes a batch.
2. Spawn `lean-rules:tester` (allowed at every stage, Spawn check 2a) with a numbered list of jobs. Each job is one full command line, written exactly as it must run, in this form: `<command> > <FILE> 2>&1; echo "exit=$?" >> <FILE>`. `<FILE>` is one file per job, outside the project (for example `/tmp/t/1.txt`), because the Manager's Read of a project file that is not docs is denied and outside files are open (Source or open). Why the `exit=` line: the shell tool reports the exit status of the last command on the line, the `echo`, which is always 0; the real status is the number on the `exit=` line. Documentation agent proposal - needs the user's approval: this exact line form; the alternative is for the tester to write the `exit=` line itself, which gives Haiku one more step to get wrong.
3. When the report arrives, for each job read the last line of its `<FILE>` (`tail -n 1 <FILE>`, or Read with an offset; outside files are open) and compare its number with the report's `EXIT:`. RESULT and FAILURES come from the report; open FULL OUTPUT only when needed.
4. Run it again on Sonnet (spawn `lean-rules:tester` with `model: "sonnet"`, the affected jobs) if the report lists a rule break, a job is missing, a reported EXIT differs from the `exit=` line, or the report does not follow the format. This is decision D-LOOP-13 (Haiku with exact commands; a run that lists a rule break or fails the exit check is rerun on Sonnet). A job that failed on its own (its `exit=` line is not 0 and the tester reported it) is a real result, not a reason to rerun.
5. Tell the user what was run, each exit code and RESULT, and what was not checked.

The tester agent. Haiku (D-LOOP-13); tools `Read, Bash` only; exact file in [agents.md](agents.md). Its Bash calls are a subagent's, so they pass this gate except Step 0 (it cannot touch the loop state) and git-guard still asks on risky git. The gate does not check the tester's own rule breaks (D-LOOP-13: Haiku broke a run rule in both trial runs); the Manager's exit check in step 3 is what catches them.

## Mode `prompt` (UserPromptSubmit)

Input: the raw JSON. Case-insensitive (lower-case the text). Steps:
1. Read `session_id` (rules above); load state; default if missing. If the file did not exist, run Cleanup.
2. `bypass` = 0 (a new prompt ends the last bypass).
3. Bypass phrase `lean-rules: bypass this turn` at the start or the end of the prompt (same regex shape as `unattended.sh:5`, UM "Logic" steps 2-3 with the phrase swapped, trailing `.`/`!` allowed): `bypass` = 1; print BYP. This prompt does nothing else (no approval, no unattended).
4. Unattended (D-LOOP-18, built): `unattended on` anywhere in the prompt sets `unattended` = 1 and prints UNA; `unattended off` sets 0 and prints UOFF; `run unattended` does nothing. (`unattended.sh` prints its own ON or OFF message.) Superseded by "Change set 2026-12-14" for where the phrase counts.
5. If `unattended` = 0 and not step 3: approval test. D-LOOP-17 Fix 1 replaces the `approved` part of the rule below: a prompt that starts with `approve`/`approved` plus a non-letter is an approval (section "Change set 2026-12-11"); the `1` part is unchanged. Old text: the prompt is an approval only if the whole prompt, after trimming spaces and the JSON escapes `\n` `\t` `\r`, matches `^(approved|(option )?1)[.!)]*$` (regex on the raw JSON: `[{,][[:space:]]*"prompt"[[:space:]]*:[[:space:]]*"(ws)*(approved|(option )?1)[.!)]*(ws)*"[[:space:]]*[,}]`, `ws` = `[[:space:]]|\\n|\\t|\\r`).
   - Approval and `done` = 1: stage moves to the next stage, `done` = 0; print ADV. At `review` instead: state becomes `research 0 0 0` (bypass 0), print DONE.
   - Approval at `review` and `done` = 2 (reviewer FAIL, D-LOOP-17 Fix 2): state becomes `implementation 0 0 0`; print FIX.
   - Approval and `done` = 0: nothing changes; print EARLY.
   - Not an approval and `done` is 1 or 2 and the prompt is not empty: nothing changes; print WAIT.
6. Write state if anything changed or the file was missing.
7. Exit 0 always on success. Output is plain stdout, which Claude Code adds to Claude's context (UM:35; R:87). Zero output (zero tokens) when none of the above applies.

Option 1 is always "Approve" (rules text, D-LOOP-3). A pick `2` or a reply such as `looks good, go on` is not an approval (hole e); with `done` = 1 the Manager gets WAIT so the miss is said out loud, not dropped.

## Mode `stop` (SubagentStop)

1. Read `session_id`; `agent_type` (strip `lean-rules:`); load state (default if missing; create).
2. Name not equal to `A(stage)` → exit 0, no output, no change (this covers `general-purpose`, helper, a reviewer run inside `implementation`).
3. Equal: `done` = 1; except stage `review`, `unattended` = 0 and the raw payload contains `FINAL: FAIL`: `done` = 2 (D-LOOP-17 Fix 2).
4. If `unattended` = 1: advance now. Stage not `review`: stage = next, `done` = 0. Stage `review`: if the raw payload contains `FINAL: FAIL` (the reviewer's verdict line, agents.md) keep `review 1 1 0`; otherwise (PASS or unreadable) the loop is complete: `research 0 0 0`.
5. Write state. No output. Exit 0.

## Unattended mode (hole g)

- Same gate: source reads and edits by the Manager, and bad or out-of-order spawns, are still denied. Rules text: unattended skips "the three approval stops", not the agents (R:65; R:153 notes the text never lets the Manager skip agents, so this is a reading of it, D-LOOP-7).
- Differences: the design and end approvals are not waited for; an approval typed anyway still counts (test E95).
- The flag lasts for the session (D-LOOP-18): the loop's end does not clear it; `unattended off` does.

## Messages (exact)

`<stage>`, `<agent>` = stage name and its agent from the Stage table; `<S>` = the asked agent; `<type>` = the `subagent_type` cut to 40 characters, or `(none)`. Escape `\` and `"` in JSON output.

| Key | Where | Text |
|---|---|---|
| SRC (deny) | pre | `lean-rules loop: the Manager may not read or edit project source itself. Stage: <stage>. Spawn lean-rules:<agent> to do it. Docs, .md files and files outside the project are open. If the user wants it done here, they type "lean-rules: bypass this turn".` |
| ORDER-WAIT (deny) | pre | `lean-rules loop: lean-rules:<S> cannot start. Stage <stage> is waiting for the user's approval. Ask the user; they answer 1 or "approved".` |
| ORDER-RUN (deny) | pre | `lean-rules loop: lean-rules:<S> cannot start. Stage <stage> comes first: spawn lean-rules:<agent>.` |
| NONLEAN (deny) | pre | `lean-rules loop: only lean-rules agents may do stage work. Spawn lean-rules:<agent>, not "<type>".` |
| HELPER (deny) | pre | `lean-rules loop: lean-rules:helper is not used in the loop; only lean-rules:implementation implements. Stage: <stage>.` |
| STATE (deny) | pre | `lean-rules loop: the loop state and its hook script belong to the user. The Manager may not read, write or run them.` |
| PARSE (deny) | pre | `lean-rules loop: this command has an unclosed quote, so the gate cannot check it. Close the quote, or write docs with the Write tool.` |
| EXEC (deny) | pre | `lean-rules loop: the Manager may not run project code (scripts, tests, builds, interpreters). Spawn lean-rules:tester with the full command lines. If the user wants it run here, they type "lean-rules: bypass this turn".` |
| ADV | prompt | `lean-rules loop: the user approved <stage>. Stage is now <next>: spawn lean-rules:<next agent>.` |
| DONE | prompt | `lean-rules loop: the user approved review. The loop is complete. The next request starts at research.` |
| FIX | prompt | `lean-rules loop: the user approved the fix after the reviewer's FAIL. Stage is now implementation: spawn lean-rules:implementation.` |
| WAIT | prompt | `lean-rules loop: <stage> awaits the user's approval; this message was not one. Ask again: they answer 1 or "approved". Do not start the next stage.` |
| EARLY | prompt | `lean-rules loop: approval received, but lean-rules:<agent> has not returned for <stage>. Nothing advanced. Spawn it or wait for it.` |
| BYP | prompt | `lean-rules loop: the user typed the bypass phrase. The gate is open until their next message. The loop state stays protected.` |
| UNA | prompt | `lean-rules loop: unattended. Stages advance when each agent returns. The agents are still required; the gate stays on.` |
| FAIL-OPEN | stderr | `lean-rules loop-gate: <reason>; the gate is open for this call. See ~/.claude/lean-rules-state/gate.log.` |

## Fail open or fail closed (hole d; V:59)

Chosen: fail open for the gate's own faults, fail closed for the state's content.
- Fail open (stderr FAIL-OPEN, a log line, exit 1, no stdout decision): input not JSON or empty; unknown mode argument; `cwd` missing for a path check; a needed field (`file_path`, `command`) missing; bad `session_id`; state directory cannot be made or written. Exit 1 with no `onFailure` on the handler lets the action go ahead (R:120); that exit-code reading is unverified (U7).
- Fail closed: a state file with unreadable content is `research 0 0 0` (strictest), so the Manager is not freed by a corrupt file.
- Why not `onFailure: block`: a script bug would lock the Manager out of Read and Edit for the whole session (V:59). The cost: a broken gate stops enforcing. Mitigation: the log, stderr, test E-group J, and live check LC14.
- A missing script file also lets the action go ahead.

## The reviewer's holes, one by one

V:52-61 lists ten holes (the handoff note says eight); the Manager's brief lettered them a to g and h. All are covered.

| Hole | Resolution |
|---|---|
| a. Bash bypass (V:54) | Bash section: READ and WRITE command sets, redirects, git read commands, `cd` following; limits in Known gaps. Safety net, not a sandbox. |
| b. Manager edits the state file (V:55) | `pre` step 0: any tool, any caller, path or command touching `lean-rules-state` or `loop-gate`, or a shell command pointing at `.claude` with `lean-rules-s`, or at `.claude/<glob or $ component>/...` (round 1, finding 1; Step 0 (b), (c)), or a command with `.claude/` followed later by `{` (brace expansion; Step 0 (d)); never opened by bypass; state is outside the project. Forged `agent_id` strings cannot get past it (E4). |
| c. State keying and survival (V:58, V:60) | Keyed by `session_id`, in `$HOME`, not in git; `/clear`, resume, compact unverified (U4, LC11). |
| d. Fail open or closed (V:59) | Section above. |
| e. Loose approvals (V:56) | Only `1`, or a message starting `approve`/`approved` (D-LOOP-17; was a bare `1` or `approved`), only after the stage agent returned; misses are said aloud (WAIT, EARLY). |
| f. Subagents pass (V:57) | Intended and confirmed by decision 2 ("the Manager") and by `pre` step 1. Safe enough because: no lean-rules agent has the `Agent` tool (R:74-78), so none can spawn another; the Manager cannot hand a task to a non-lean-rules agent (NONLEAN); stage agents' own limits are tool lists and written rules (R:100). Not enforced: a lean-rules agent with `Write` can write any file, including source (documentation's "docs only" is advice). |
| g. Unattended (V:61; R:153) | Section Unattended: approvals skipped, agents and gate kept. |
| h. The rest of V:52-61 | #1 main-thread detection: `agent_id`, never `agent_type` (V:16), live-confirmed once (T:100). #2 spawn bypass: NONLEAN via `subagent_type` (V:37). #9 `/clear` and resume: LC11. #10 override: the bypass phrase, visible in the transcript (R:210). |

## Limits

Budget (S5 hard limits: ≤ 16 files, ≤ 46,080 bytes since the D-LOOP-14 approval; were ≤ 15 files, ≤ 40,960 bytes. The 16 is the user's; the 46,080 was set by the user when approving the spec, because the arithmetic below does not fit 40,960. The plugin before this change set: 15 files, 40,425 bytes, measured by S5, see Status): `loop-gate.sh` ≤ 11,000 (user, D-LOOP-14 approval; was 9,500 in D-LOOP-12, 9,400 in D-LOOP-11, 9,000 before; built 10,997); `hooks.json` ≤ 1,800 (was 725, cap 1,200); `rules.md` ≤ 3,600 (was 3,200, and 2,995 before F11); `agents/tester.md` ≤ 1,550 (proposed A8 budget; my hand count of the text in agents.md is about 1,493). Sum: see "Byte arithmetic" below. If the script would exceed 11,000 bytes the Implementation agent stops and reports; it does not raise a limit. The three fixes (step 0, normalise steps 4 and 6) are estimated at about +200 bytes on 8,984 (about 9,180; the narrowed (b) and (c) are no larger than the first wording; estimate, not measured).

Byte arithmetic (D-LOOP-14; estimates made by counting, none measured; the Implementation agent measures every figure with `wc -c` and S5 and writes the real numbers into landing.md):

| Item | Now (bytes) | After | Change |
|---|---|---|---|
| `loop-gate.sh` | 9,372 | ≤ 10,000 (limit) | ≤ +628 |
| `rules/rules.md` | 3,168 | about 3,533 (limit 3,600) | about +365 (limit +432) |
| `agents/tester.md` | none | about 1,493 (limit 1,550) | about +1,493 (limit +1,550) |
| `hooks/hooks.json`, `plugin.json` (`0.2.0` to `0.3.0`, same length), the rest | unchanged | unchanged | 0 |
| Plugin total (S5) | 40,425, 15 files | about 42,911 with the gate at 10,000; 43,035 with all three at their limits; 16 files | about +2,486 (limits: +2,610) |

Result: 42,911 and 43,035 are above the old cap 40,960 by about 1,950 and 2,075, so the cap cannot stay. S5 cap (user, approval of D-LOOP-14): 46,080 bytes (45 KiB). Measured after the build: 45,524 bytes in git, 45,729 on this Windows disk. Alternative: keep 40,960 and cut about 2,100 bytes from other shipped files; no file in this spec is named for that.

Gate size estimate (counting the new text; not measured): change 1 (flag, test, no message) about +70; change 2 (the scan about +520, call and doubt flag about +70, PARSE message about +135) about +725; change 3 (RUN set about +190, relative-path rule about +45, segment check with the version exemption about +150, EXEC message about +215, final deny about +25, `tester` in the name list and spawn line about +35) about +660. Total about +1,455, so about 10,830 bytes. That is above 10,000 by about 830. So the 10,000 limit probably does not hold. Measured 10,997 (limit 11,000). If the measured size is above 11,000, the Implementation agent stops, reports the measured size and which of the three changes costs how much, and does not raise the limit; the user chooses (decisions-log D-LOOP-14, question Q1: raise the limit to 11,000, or cut scope).

Speed (median of 5): subagent call (step 1) fails above 200 ms, target 6 ms; main-thread Read/Edit/Agent fails above 200 ms, target 15 ms; Bash adds to git-guard's ~14 ms (G) the gate's own cost, target 20 ms; Bash with a quote in the command (E224) fails above 200 ms, target 40 ms (it starts one extra `awk` process; estimate); `prompt` fails above 100 ms, target 8 ms. Tokens: 0 unless a prompt line prints (≤ ~45 tokens) or a deny is returned. Estimates, not measured; the tests measure.

Known gaps (the gate is an accident stopper, not a sandbox, like git-guard):
- Reads or edits through a program the gate does not know: `awk` in a pipe from a non-READ command, `curl file://`, `dd`, `rsync`, `xargs cat` via a variable, `find -exec`, an interpreter that is not in the RUN set (`perl`, `ruby`, `php`, `java`), an upper-case spelling in Bash (`Python`; only `Unity` is listed in both cases), a program named by a variable (`$PY x.py`) or by an absolute, `~` or `$HOME` path to project code (`/c/proj/run.sh`, `~/proj/run.sh`), and `claude -p` (allowed on purpose; it starts a new session). `python -c`, `node -e` and a `python` given a file are no longer gaps: they are in the RUN set (D-LOOP-14).
- Build tools and tests used to run freely (D-LOOP-10); since D-LOOP-14 the RUN set is denied for the Manager and they run through `lean-rules:tester`. A relative-path program is denied wherever it lives, so `docs/gen.sh` is denied too. A script under `docs/` or a `.md` file can still hold code that the Manager runs through a program the gate does not know.
- New source files by `cp`, `mv` or `touch` are denied only when the target is named in the command; a name built from a variable (`$f`) is not seen.
- `cd` into a folder the gate cannot follow (quoted, `~`, variable, subshell, after `||`): later relative words resolve against the payload `cwd`, so `cd src; cat a.cs` can pass.
- A quoted pattern holding a path (`grep "src/x" docs/a.md`) is not a false alarm; a quoted text in a non-git wrapper (`echo "cat src/x"`) was one before D-LOOP-14 and is not now (E198).
- Step 0 shell tests are narrow on purpose (fewer false alarms, so more misses). Not seen: a name built from a variable or glob that avoids `.claude` and `loop-g` (`$HOME/.cla*de/...`, `S=.claude; $S/...`); a quote split before the `s` of `lean-rules-s` (`.claude/lean-rules-""state/t1`, `lean-ru""les-state`); a glob or `$` that is not the component right after `.claude/` (`.claude/plugins/../*/t1`); a glob or `$` as the last component with no `/` after it (`cp t1 ~/.claude/lean-r*`, `rm -r ~/.claude/$S`; `rm` is also git-guard's); `.claude` and the glob in different segments (`cd ~/.claude && cat lean-r*/t1`); only the first `.claude/` in a word is tested. The `Glob` `pattern` and `Grep` `glob` fields are not read, so `Glob` with `pattern` `.claude/lean-rules-st*/*` and a harmless `path` passes. The old broad rule caught the first three; the user chose the narrow one (2026-12-08). Brace expansion is caught by (d) (round 2 finding A, fixed 2026-12-10, option B), with these limits: the first-word-git gap (`git status; tee ~/.claude/lean-rules-{state,x}/S1`) is closed by D-LOOP-14 (E184 now denies), but a `git` segment itself is never tested by Step 0, so a git option that runs a shell command or writes a file is not seen (examples from memory, not checked against git's documentation here: `git -c core.pager=...`, `git log --output=...`); not seen with a PowerShell backslash (`.claude\{x}`); not seen when the brace comes before `.claude/` (`tee {a,b}/.claude/x`, harmless: the state path needs `.claude/` first); and any later `{` counts, so (d) also denies harmless commands (see the false positives in Step 0).
- Symlinks inside the project are not resolved; paths compare case-insensitively and with `/c/` equal to `C:/` (Path normalisation steps 4 and 6); Windows paths and PowerShell names are unverified (U10; landing: Windows needs Git Bash).
- MCP tools, `NotebookEdit` (name unverified, U6) and any other tool outside the matcher are not gated.
- The Manager editing hook settings (`.claude/settings.json`, user settings) to switch the gate off is not blocked.
- `approved` or `1` relayed from another session or a scheduled prompt is indistinguishable from the user's (UserPromptSubmit also fires for them, UM:18; U11).
- A background agent's report arriving as a prompt clears `bypass` early (safe direction).
- `src/docs/x.cs` counts as docs (any part named `docs`): the Manager could hide code there on purpose. The gate stops accidents, not intent.
- Quote-aware cutting (D-LOOP-14): a quoted file name that holds a separator (`cat "src/a(1).cs"`) is seen with a placeholder in it and is not matched (the old cut missed it too). A here-document body with an apostrophe is read as an unclosed quote: the Manager's `cat <<'EOF' > docs/n.md` with such a body is denied PARSE (E218); use the Write tool. An ANSI-C string `$'it\'s'` is read as plain quotes and usually ends as a doubt (PARSE). `>` and `<` inside quotes do not redirect (D-LOOP-17); `echo "a > src/x.cs"` passes (`echo "a > src/x.cs"` is still seen as a write), unchanged. The PowerShell backtick escape is not read (it stays a separator); `"a`"b"` ends as a doubt.
- Tester (D-LOOP-14): nothing stops the tester running a different command than the Manager gave it; its tool calls pass the gate like every subagent's (Step 0 and git-guard still apply). Only the Manager's exit check catches its rule breaks.

## Unverified (each needs a live check before the gate is trusted)

| # | Claim | Why unverified | Live check |
|---|---|---|---|
| U1 | `agent_id` is absent for the Manager and present for subagents in every case | Live test covered one `general-purpose` subagent only; nested, background, other agent types and `--agent` sessions not run (T:107-109) | LC9, LC12, LC13 **Confirmed 2026-12-08** for foreground and background `lean-rules:research` and a `--agent` main thread (LC9, LC12, LC13). Nested subagents not run. |
| U2 | `subagent_type` for a plugin agent is `lean-rules:research` or `research` | Only `general-purpose` seen (T:76) | LC9 **Confirmed 2026-12-08**: `lean-rules:research` (LC9). |
| U3 | SubagentStop `agent_type` for a plugin agent has the same form | same (T:58) | LC9 **Confirmed 2026-12-08**: SubagentStop set done (state `research 1 0 0`, LC9). |
| U4 | `session_id` is the same after `/clear`, `/compact`, resume | Untested (R:177; T:102 covers Manager and subagents only) | LC11 **Partly refuted 2026-12-08** (`-p` mode): resume and `/compact` keep the id; `/clear` gives a new id, so the loop restarts at research (LC11). |
| U5 | `\|` between tool names works in a PreToolUse matcher | Not in the research files; works for SessionStart in this plugin (live check 1, roadmap F1) | LC8 **Confirmed 2026-12-08** (LC8). |
| U6 | tool_input fields `file_path` for Edit and Write, `notebook_path`, Grep and Glob `path`; a missing `path` means the cwd | Only Read `file_path`, Bash `command`, Agent `subagent_type` seen (T:68, T:80, T:76) | LC8 **Partly confirmed 2026-12-08**: Read `file_path` and Bash `command` (Windows paths with `\` and `/`) (LC8, LC13, U8 run). Edit, Write, NotebookEdit, Grep, Glob not run live. |
| U7 | Exit 1 with no `onFailure` lets the action proceed | R:120 says "most hook failures"; not run | LC14 **Confirmed 2026-12-08**: exit 1 let the Read run (LC14). |
| U8 | Two handlers on UserPromptSubmit both run and both print into context; two PreToolUse groups for Bash both run | Docs read for PreToolUse precedence only (R:115) | LC10 **Confirmed 2026-12-08**: both UserPromptSubmit lines reached Claude (LC10); both Bash PreToolUse groups ran (loop-gate denied `cat src/a.cs`, git-guard caught `git push --force`). |
| U9 | SubagentStop fires for a foreground lean-rules agent and carries `last_assistant_message` | Fires and carries it for `general-purpose` (T:58, T:78) | LC9 **Confirmed 2026-12-08** for a foreground and a background `lean-rules:research` (LC9, LC12). |
| U10 | `$HOME` and `sh` work under Git Bash on Windows | Windows not tested (R:178) | by hand |
| U11 | UserPromptSubmit text cannot be told from a relayed message | UM:18 | none; known gap |
| U12 | `awk` is on the PATH of `sh` under Git Bash on Windows and runs the quote scan correctly; the extra process fits the speed limit | The gate never ran `awk`; Windows not tested (D-LOOP-14) | LC15 |
| U13 | `subagent_type` for the plugin agent is `lean-rules:tester` (same form as `lean-rules:research`, U2) and the agent starts with the `tools: Read, Bash` line | Not run; the pattern is confirmed for `research` only | LC16 |

## Edge cases

- A user asks a plain question the Manager can answer from memory: no tool, no gate. If it needs source, the Manager spawns research, or the user types the bypass phrase.
- Stage agent returns, user replies with a revision request: WAIT prints; the Manager may re-spawn the same stage agent (allowed; `done` back to 0).
- Reviewer says `FINAL: FAIL`, standard mode (D-LOOP-17): state `review 2 0 0`; the user's approval (`1` or `approve...`) moves it to `implementation 0 0 0` and prints FIX; the Manager may also spawn `implementation` directly (allowed, earlier stage). Reviewer PASS: `review 1 0 0`; approval prints DONE.
- User starts mid-loop in a new session (docs already approved): the gate starts at `research`; one turn through with the bypass phrase, or the whole loop again. A stage-jump phrase is not built (Q2).
- Two prompts in a row, bypass then `approved`: the second clears `bypass` and counts as an approval if `done` = 1.
- Manager's Write of `docs/x.md` or Edit of `README.md`: open. Manager's Write of `x.json`: source.
- A source read inside a lean-rules agent: open (step 1). The same read by the Manager at any stage: denied.
- The Manager needs a test run at any stage, even while the stage waits for approval: it spawns `lean-rules:tester`; allowed, no state change, no approval needed (Spawn check 2a).
- The tester's report lists a rule break or a wrong exit: the Manager spawns the tester again on Sonnet for the affected jobs (step 4 of "The Manager's side"). A job that failed on its own is a real result.
- The Manager types `python x.py` out of habit: denied EXEC; the deny text names the tester. The user can type the bypass phrase to let one turn through.
- The Manager writes a doc with `cat <<'EOF' > docs/n.md` and the text holds an apostrophe: denied PARSE (accepted false positive); it uses Write or Edit on the doc instead (open for docs).

## Rules text change

Edit 1 (F11, built) to `rules/rules.md`: append to the end of the line `Every agent returns to the Manager, …, then numbered options.` (this exact text, 173 bytes, leading space included):

` Option 1 is always "Approve". Hooks enforce the loop: you may not read or edit project source yourself or start agents out of order; the user approves with 1 or "approved".`

File becomes 3,168 bytes. Also: test R2 limit 3,000 → 3,200; R3 `PHRASES` gains `Option 1 is always "Approve"` and `Hooks enforce the loop`; `spec-rules-text.md` updated to the new text (its size line too); `rules-injection.md` limit line. Needs the user's approval of the exact text (decision 11; D-LOOP-9). The Manager must know option 1 is Approve, else a pick `1` is the wrong option.

Edit 2 (D-LOOP-14, change 3; needs the user's approval of the exact text, as D-LOOP-9 did). Two changes, both exact:
- In Always rule 2, change `Check work in code (run and test it)` to `Check work in code (run and test it, through lean-rules:tester)`. Adds 27 bytes.
- In the Agents list, add this line right after `- helper: repetitive bulk work.` (hand count 338 bytes with its newline, leading `- ` included):

`- tester: runs tests, builds and scripts; you may not run them yourself. Give it numbered jobs, each the full command line ending `> FILE 2>&1; echo "exit=$?" >> FILE` (FILE outside the project). Check each reported EXIT against the last line of its FILE. If it reports a rule break, or the check fails, spawn it again with model sonnet.`

`rules.md` becomes about 3,168 + 27 + 338 = 3,533 bytes (hand count; measure it). Limit 3,600; test R2 limit 3,200 → 3,600; R3 `PHRASES` gains `tester: runs tests, builds and scripts` and `through lean-rules:tester`; `spec-rules-text.md` and `rules-injection.md` updated (done in this change set). The Manager sees only the rules text and the EXEC deny message at run time, never this spec; so the rules line carries everything the Manager must do: who runs code, the job format with the `exit=` line, the exit check, the Sonnet rerun. The full procedure is in "Running project code: the tester".

## Done-criteria (numbered, testable)

1. `scripts/loop-gate.sh` exists; `sh -n` passes; ≤ 11,000 bytes (or the Implementation agent stopped and reported, "Byte arithmetic"); no `jq`, no Python (`awk` is allowed, U12).
2. `hooks/hooks.json` parses; has the events SessionStart, UserPromptSubmit, PreToolUse, SubagentStop, Stop exactly; the handlers, matchers and timeouts equal the exact block above; ≤ 1,800 bytes; no handler of loop-gate has `onFailure`.
3. `rules.md` equals the approved text plus both edits above; ≤ 3,700 (D-LOOP-16) bytes; `plugin.json` version is `0.3.0`.
4. E1-E275 pass (below), including the speed cases; the Windows-only cases of groups N and O run on Windows and are reported "not run" elsewhere.
5. Updated structure tests pass: S2 (five events), S3 (three PreToolUse groups: the two git-guard groups unchanged, then the loop-gate group), S5 (≤ 16 files, ≤ 46,080 bytes), S7 (list plus `scripts/loop-gate.sh` and `agents/tester.md`), R2 (≤ 3,700, D-LOOP-16), R3 (four phrases), A1-A9 (agents.md); `python lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS`.
6. The gate never prints `ask`: every stdout in E1-E275 is empty, plain text lines from the Messages table (prompt mode), or a `deny` JSON.
7. Live checks LC8-LC17 are run in a real session and each result is recorded in the Reviewer's report; every Unverified row is marked confirmed or refuted in this doc.
8. Docs updated in the same change: this doc's status and %, `roadmap.md` F11, `tests-and-ci.md` (S2, S3, S5, S7, R2, R3, E-cases, live checks), `landing.md` (file table, budget table, status line), `unattended-mode.md` (one line: the gate and its end rule), `agents.md`, `rules-injection.md`, `spec-rules-text.md`, `CHANGELOG.md`, `handoff.md`.
9. The Reviewer returns `FINAL: PASS` (agents.md).
10. Git gap (D-LOOP-14, change 1): E184 denies STATE; E185-E192 pass.
11. Quote-aware cutting (change 2): E193-E224 pass; in particular `sed -i 's/(a)/(b)/' src/boss.cs` (E193) and `grep -n "a\|b" src/boss.cs` (E194) deny SRC; an unclosed quote denies PARSE for the Manager only (E214-E219).
12. Project code (change 3): E225-E269 pass; E41 and E42 now deny EXEC; the real case `bash Tools/Unity/eval.sh` denies EXEC (E225); bypass opens it (E267).
13. Tester spawn (change 3): E270-E275 pass; the helper is still refused at every stage (E73, E74).
14. `agents/tester.md` equals the text in agents.md byte for byte and is ≤ 1,550 bytes; A1-A9 pass.
15. Sizes (change 4): `loop-gate.sh` measured and written in landing.md; plugin measured by S5 (16 files, ≤ 46,080 bytes) and written in landing.md; the measured figures replace every estimate in "Byte arithmetic".
16. D-LOOP-17 (2026-12-11): E276-E300 and the changed E87, E88 pass (E294-E297 only if Fix 4 is confirmed, else Fix 4 is reported and skipped); `loop-gate.sh` measured ≤ 11,400; `rules.md` measured ≤ 3,950 and holds the Fix 3 sentence exactly; `plugin.json` is `0.3.2`; every other existing test still passes; the state regex is `[012]`.

## Tests (`lean-rules/tests/test_lean_rules.py`, group `E`)

Helpers. `gate(mode, payload, home, sid="t1")` runs `sh scripts/loop-gate.sh <mode>` with `HOME=<temp home>`, `CLAUDE_PLUGIN_ROOT`, payload as `json.dumps` on stdin; returns stdout, stderr, exit code. `setstate(home, sid, "research 0 0 0")` writes the state file; `getstate` reads it. Project fixture `P`: temp git repo, branch `feature`, files `src/boss.cs`, `src/util.cs`, `docs/a.md`, `README.md`, `.claude/x.json`, `notes.txt`, `tests/run.py`; `cwd` = `P` unless stated. Main payload: `{"session_id":"t1","cwd":P,"hook_event_name":"PreToolUse","tool_name":T,"tool_input":{...}}` (T:68). Subagent payload: the same plus `"agent_id":"a2604b7f62abb9f83","agent_type":"general-purpose"` (T:74). Stop payload: `{"session_id":"t1","hook_event_name":"SubagentStop","agent_id":"a1","agent_type":X,"last_assistant_message":M}` (T:78). Prompt payload: `{"session_id":"t1","hook_event_name":"UserPromptSubmit","prompt":X}`. "deny K" = stdout is the deny JSON whose reason equals message K from the table (exact), exit 0. "none" = empty stdout, exit 0. State written as `<stage> <done> <unatt> <bypass>`. Default state `research 0 0 0` unless stated.

Group A, caller
- E1 subagent Read `src/boss.cs`: none.
- E2 Read `src/boss.cs` with `agent_type` but no `agent_id`: deny SRC (stage research, agent research).
- E3 Manager Read `src/boss.cs`, no state file: deny SRC; the file is not created.
- E4 Manager Write `src/new.cs` whose `content` holds the text `{"agent_id":"a1"}`: deny SRC.

Group B, paths
- E5 Read `docs/a.md`, E6 Read `README.md`, E7 Read `.claude/x.json`: none.
- E8 Read `notes.txt`: deny SRC.
- E9 Read `/tmp/zz/out.txt` (outside): none.
- E10 Read `docs/../src/boss.cs`: deny SRC. E11 Read `src/../docs/a.md`: none.
- E12 Edit `src/boss.cs`: deny SRC. E13 Write `src/new.cs`: deny SRC. E14 Write `docs/new.md`: none. E15 Write `SRC/x.MD`: none.
- E16 Grep `path` `src`: deny SRC. E17 Grep no `path`: deny SRC. E18 Grep `path` `docs`: none.
- E19 Glob `path` `src`: deny SRC. E20 Glob `path` `docs`: none.
- E21 Read relative `src/boss.cs`: deny SRC.
- E22 `cwd` = `P/docs`, Read `../src/boss.cs`: deny SRC (root = git top).
- E23 no `cwd` in a Read payload: exit 1, stdout empty, log line.
- E24 Read payload with no `file_path`: exit 1, stdout empty, log line.
- E25 `cwd` a folder with no `.git` above it (temp folder), Read `<cwd>/a.txt`: deny SRC (root = cwd).

Group C, shell
- E26 `cat src/boss.cs`, E27 `sed -i s/a/b/ src/boss.cs`, E28 `grep -rn foo src`: deny SRC.
- E29 `grep -c TODO docs/a.md`: none.
- E30 `echo x > src/new.cs`: deny SRC. E31 `echo x > docs/n.md`: none.
- E32 `git status`: none. E33 `git diff`: deny SRC. E34 `git diff --stat`: none. E35 `git show HEAD:src/boss.cs`: deny SRC. E36 `git log --oneline`: none. E37 `git log -p`: deny SRC. E38 `git grep foo`: deny SRC.
- E39 `git commit -m "cat src/boss.cs"`: none. E40 `git add src/boss.cs`: none.
- E41 `npm test 2>&1`: deny EXEC (D-LOOP-14; was none, a listed gap). E42 `python tests/run.py`: deny EXEC (D-LOOP-14; was none).
- E43 `cat docs/a.md src/boss.cs`: deny SRC. E44 `cat src/*.cs`: deny SRC. E45 `cat docs/*.md`: none.
- E46 `cd src && cat boss.cs`: deny SRC. E47 `cd docs && cat a.md`: none. E48 `ls src`: none.
- E49 `cp src/boss.cs docs/b.md`: deny SRC. E50 `touch notes2.txt`: deny SRC. E51 `tee docs/n.md`: none.
- E52 `bash -c "cat src/boss.cs"`: deny SRC. E53 `FOO=1 cat src/boss.cs`: deny SRC.
- E54 PowerShell `Get-Content src/boss.cs`: deny SRC. E55 PowerShell `Set-Content docs/n.md x`: none.

Group D, state protection
- E56 Bash `echo "documentation 1 0 0" > ~/.claude/lean-rules-state/t1`: deny STATE.
- E57 Manager Write `file_path` `<home>/.claude/lean-rules-state/t1`: deny STATE. E58 the same by a subagent: deny STATE. E59 Manager Read of that file: deny STATE.
- E60 Bash `sh "$CLAUDE_PLUGIN_ROOT/scripts/loop-gate.sh" prompt`: deny STATE. E61 the same with state `research 0 0 1` (bypass): deny STATE.
- E62 `git commit -m "add loop-gate.sh"`: none. E63 Manager Write `docs/x.md` whose content mentions `loop-gate`: none.

Group E, spawn
- E64 `general-purpose`: deny NONLEAN with `<type>` = `general-purpose`. E65 no `subagent_type`: deny NONLEAN with `(none)`. E66 `Explore`: deny NONLEAN. E67 `lean-rules:foo`: deny NONLEAN.
- E68 `lean-rules:research` at `research 0`: none, state unchanged. E69 bare `research`: none.
- E70 `documentation` at `research 0 0 0`: deny ORDER-RUN. E71 at `research 1 0 0`: deny ORDER-WAIT. E72 `reviewer` at `research 0 0 0`: deny ORDER-RUN.
- E73 `helper` at `research`: deny HELPER. E74 `helper` at `implementation`: deny HELPER.
- E75 `reviewer` at `implementation 0 0 0`: none, state unchanged.
- E76 `documentation` at `implementation 1 0 0`: none, state `documentation 0 0 0`.
- E77 `implementation` at `review 1 0 0`: none, state `implementation 0 0 0`.
- E78 `research` at `research 1 0 0`: none, state `research 0 0 0`.

Group F, prompts
- E79 `approved` at `research 0`: state unchanged; stdout is EARLY (agent `research`).
- E80 `approved` at `research 1`: state `documentation 0 0 0`; stdout is ADV.
- E81 `1`, E82 ` Approved. `, E83 `option 1`, E84 `1)`, E85 `"\napproved\n"` (real newlines): each at `research 1`: advance.
- E86 `2`, E89 `looks good, go on`, E90 `I approved it`: each at `research 1`: state unchanged; stdout is WAIT. (E87 `approved, but change the plan` and E88 `approve` changed by D-LOOP-17: they now advance, like E81; see Group U.)
- E91 `approved` at `implementation 1`: state `review 0 0 0`.
- E92 `approved` at `review 1`: state `research 0 0 0`; stdout is DONE.
- E93 `hello` at `research 0`: stdout empty, state file unchanged.
- E94 `1` at `research 0`: EARLY, unchanged.
- E95 `approved` at `research 1 1 0` (unattended): stdout empty, state unchanged.
- E96 an approval for session `A` leaves session `B`'s state unchanged.

Group G, subagent stop
- E97 `lean-rules:research` at `research 0 0 0`: state `research 1 0 0`, stdout empty. E98 bare `research`: same.
- E99 `general-purpose`: unchanged. E100 `documentation` at `research`: unchanged. E101 `helper` at `implementation`: unchanged.
- E102 `lean-rules:reviewer` at `review 0 0 0`: `review 1 0 0`.
- E103 no state file, `research`: file created `research 1 0 0`.

Group H, unattended
- E104 prompt `build X. run unattended`: state `research 0 1 0`, stdout is UNA. E105 `Run unattended: build X`: same.
- E106 at `research 0 1 0` Manager Read `src/boss.cs`: deny SRC. E107 Agent `documentation` there: deny ORDER-RUN.
- E108 stop `research` at `research 0 1 0`: `documentation 0 1 0`. E109 stop `implementation` at `implementation 0 1 0`: `review 0 1 0`.
- E110 stop `reviewer` with message `... FINAL: PASS` at `review 0 1 0`: `research 0 0 0`. E111 with `FINAL: FAIL`: `review 1 1 0`. E112 with no verdict text: `research 0 0 0`.
- E113 a later prompt `also fix the logo` at `documentation 0 1 0`: unattended stays 1.

Group I, bypass
- E114 prompt `lean-rules: bypass this turn` at `research 0 0 0`: state `research 0 0 1`, stdout is BYP.
- E115 then Manager Read `src/boss.cs`: none. E116 Edit `src/boss.cs`: none. E117 Agent `general-purpose`: none.
- E118 then prompt `hello`: state `research 0 0 0`; Read `src/boss.cs` denies again.
- E119 prompt `fix it. lean-rules: bypass this turn`: bypass 1. E120 `LEAN-RULES: BYPASS THIS TURN`: bypass 1. E121 `please explain lean-rules: bypass this turn to me`: bypass 0.
- E122 a bypass prompt does not advance a stage (state `research 1 0 0` stays `research 1 0 1`).

Group J, failure
- E123 `pre` with stdin `not json`, E124 empty stdin: exit 1, stdout empty, stderr starts `lean-rules loop-gate:`, a log line exists.
- E125 unknown mode `frob`: exit 1, stdout empty.
- E126 `HOME/.claude/lean-rules-state` is a regular file: Manager Read `src/boss.cs`: exit 1, stdout empty, stderr starts `lean-rules loop-gate:`.
- E127 state file holds `banana`: Manager Read `src/boss.cs`: deny SRC; a log line `corrupt state`.
- E128 `session_id` `../x`: exit 1, no file created outside the state dir.
- E129 tool `WebSearch`: none, exit 0.

Group K, speed (median of 5, as `speed()`)
- E130 subagent Read: fails above 200 ms (target 6). E131 Manager Read of `docs/a.md`: 200 (target 15). E132 Manager Bash `ls`: 200 (target 20). E133 prompt `hello`: 100 (target 8).

Group L, structure
- E134 `loop-gate.sh` ≤ 11,000 bytes (D-LOOP-14 approval; was 9,500; the test file says 11,000). E135 `hooks.json` ≤ 1,800 bytes. E136 no loop-gate handler has `onFailure`. E137 `rules.md` holds the new sentence.

Group M, PowerShell write targets (Manager, `cwd` = project root; `src/a.cs` is source)
- E138 PowerShell `Set-Content -Path docs/n.md -Value x`: none. E139 PowerShell `Set-Content src/a.cs x`: deny SRC, target `src/a.cs`.
- E140 PowerShell `Out-File -FilePath src/a.cs`: deny SRC. E141 PowerShell `Add-Content docs/n.md x`: none.

Group N, state protection hardening (finding 1). `H` = the temp `HOME` with `/` separators. Manager payloads, state `research 0 0 0`, unless stated. Reason of every deny: STATE.
- E142 Bash `echo implementation 1 0 0 > H/.claude/lean-rules-stat[e]/t1`: deny STATE. E143 `echo x > H/.claude/lean-rules-st*/t1`: deny STATE. E144 `echo x > H/.claude/lean-rules-st""ate/t1`: deny STATE.
- E145 `S=lean-rules-state; echo x > $HOME/.claude/$S/t1`: deny STATE. E146 `tee H/.claude/lean-rules-st*/t1`: deny STATE. E147 `sed -i s/a/b/ H/.claude/plugins/lean-rules/scripts/loop-g*.sh`: deny STATE. E148 `cat H/.claude/lean-rules-s?ate/gate.log`: deny STATE.
- E149 PowerShell `gc $HOME\.claude\lean-rules-stat[e]\t1`: deny STATE. E150 Bash `cat $CLAUDE_PLUGIN_ROOT/scripts/loop-g*.sh` (no `.claude` in it): deny STATE.
- E151 the command of E142 sent as a subagent (payload with `agent_id`): deny STATE. E152 the command of E142 at state `research 0 0 1` (bypass): deny STATE.
- Must stay allowed (none): E153 Write `docs/x.md` whose `content` mentions `.claude/lean-rules-state` and `loop-gate`. E154 Bash `git commit -m "document .claude/lean-rules-state and lean-rules-st*"`. E155 Bash `cat H/.claude/settings.json`. E156 Bash `grep lean-rules docs/a.md`.
- Narrowing (user, 2026-12-08). Must now be allowed (none; Manager, state `research 0 0 0`; only the gate's output is checked, the commands are never run): E167 Bash `cat $HOME/.claude/settings.json`. E168 `ls ~/.claude/plugins/cache/lean-rules`. E169 `find .claude -name "*.md"`. E170 `if [ -d .claude ]; then echo y; fi`. E171 `ls ~/.claude/*`. E172 `ls C:/x/.claude/worktrees/w/lean-rules/docs`.
- Must still be denied (deny STATE): E173 Bash `cat H/.claude/plugins/../lean-rules-st*/t1`. E174 `echo x > H/.claude/$S/t1` (alone, no `S=` segment). E175 `cat H/.claude/*/t1`. E176 `cp t1 H/.claude/lean-r*/`. E177 PowerShell `gc $home\.claude\*\t1`.
- Brace expansion, Step 0 (d) (round 2 finding A; option B, user 2026-12-10; Manager, state `research 0 0 0`; the commands are never run). Deny STATE (all callers; bypass does not open it): E178 Bash `tee H/.claude/lean-rules-{state,x}/S1`. E179 Bash `cp t1 H/.claude/lean-rules-{state,x}/S1`. E181 Bash `ls H/.claude/{a,b}` (changed from "allowed": `.claude/` then `{`; accepted false positive). E183 Bash `cat ~/.claude/x; mkdir docs/{a,b}` (accepted false positive: the `{` is in an unrelated segment).
- Must be allowed (none): E180 Bash `mkdir -p docs/{a,b}` (no `.claude/` in the command). E182 Bash `git commit -m "doc .claude/ {x}"` (first word `git`: (d) exempt). (E184 was in this list as a pinned gap; D-LOOP-14 closed the gap, so E184 now denies: see Group P.)
- Known passes, not tested (listed in Known gaps): `cat H/.claude/plugins/../*/t1`, `cp t1 H/.claude/lean-r*`, `.claude/lean-rules-""state/t1`.

Group O, absolute path spellings (findings 2 and 3). `P` = the project; `Pu`, `Pl` = `P` upper-cased, lower-cased; `Pg` = `P` in Git Bash spelling (`C:\Users\a\p` → `/c/Users/a/p`). "(W)" = Windows only (needs a drive letter; reported "not run" elsewhere). `Pu` always differs from `P` (the folder names hold lower-case letters), so E162 and E163 run everywhere.
- E157 (W) Bash `cat Pg/src/boss.cs`: deny SRC. E158 (W) Bash `cat Pg/docs/a.md`: none. E159 (W) Read `Pg/src/boss.cs`: deny SRC. E160 (W) Read `Pg/docs/x.md`: none.
- E161 (W) PowerShell `Get-Content P/src/boss.cs` (`P` with `/`): deny SRC.
- E162 Read `Pu/SRC/BOSS.CS`: deny SRC. E163 Read `Pu/DOCS/A.MD`: none.
- E164 (W) Read `Pl/src/boss.cs`: deny SRC. E165 (W) Read `Pl/docs/a.md`: none. E166 (W) Bash `cat Pu/src/boss.cs`: deny SRC.

Group P, git gap (D-LOOP-14, change 1; Manager, state `research 0 0 0`, `H` as in group N; the commands are never run). Deny STATE unless "none":
- E184 (changed from "none") Bash `git status; tee H/.claude/lean-rules-{state,x}/S1`: deny STATE.
- E185 `git log; cat H/.claude/x; echo {a,b}`: deny STATE (the non-git segment `cat H/.claude/x` names `.claude/`, a `{` follows; accepted false positive). E186 `git add src/boss.cs | tee H/.claude/lean-rules-{state,x}/S1`: deny STATE. E187 `git status && cp t1 H/.claude/lean-rules-{state,x}/S1`: deny STATE.
- E188 the command of E184 sent as a subagent: deny STATE. E189 `FOO=1 git log; echo H/.claude/{x}`: deny STATE (first word is not `git`).
- Must be allowed (none): E190 `git log -- H/.claude/x --format={x}` (one git segment). E191 `git status && git log -- H/.claude/x --format={x}` (all segments git). E192 `git commit -m "fix; .claude/ {x}"` (one git segment, because the quoted `;` and `{` do not cut; needs change 2).

Group Q, quote-aware cutting (D-LOOP-14, change 2; Manager, state `research 0 0 0`, `cwd` = `P`; `src/boss.cs` is source, `docs/a.md` is docs; commands are never run). Deny SRC unless stated:
- The two found commands: E193 `sed -i 's/(a)/(b)/' src/boss.cs`. E194 `grep -n "a\|b" src/boss.cs`.
- More quoted separators: E195 `grep -n 'a|b' src/boss.cs`. E196 `sed -i "s/;/,/" src/boss.cs`. E197 none: `grep -n "a|b" docs/a.md`. E198 none: `echo "a; cat src/boss.cs"` (the text inside quotes is not a command). E213 none: `echo "a|b" > docs/n.md`. E212 none: `git commit -m "a; b (c) | d"`.
- Commands inside quotes are still seen: E199 `echo "$(cat src/boss.cs)"`. E200 ``echo "`cat src/boss.cs`"`` (backticks). E201 `echo "$(cat "src/boss.cs")"` (quotes inside `$(...)`).
- Separators after a closed string still cut: E202 `echo 'x'; cat src/boss.cs`. E207 `echo "" ''; cat src/boss.cs`. E208 `echo 'it''s'; cat src/boss.cs`. E205 `echo "a\"b;c" ; cat src/boss.cs` (`\"` does not close the string; the second `;` cuts). E206 `echo 'a\'; cat src/boss.cs` (a backslash is ordinary inside single quotes, so the string is closed).
- Backslash outside quotes (Bash): E203 `echo it\'s; cat src/boss.cs` (the `\'` opens no quote; the `;` cuts). E204 deny (D-LOOP-16): `echo a\;cat src/boss.cs` has no quote, so the scan does not run; the cut at `;` denies `cat src/boss.cs`, the safe side.
- PowerShell (lower-cased; `\` is not an escape): E209 `Get-Content 'src/boss.cs'`. E210 `Select-String -Pattern 'a|b' src/boss.cs`. E211 `Get-Content "src\boss.cs"`.
- Parse doubt, Manager (deny PARSE, message exact): E214 `cat "src/boss.cs` (unclosed `"`). E215 `echo don't`. E216 `echo 'a' "b`. E217 `echo "a\"` (the `\"` does not close it). E218 a here-document with an apostrophe: command `cat <<'EOF' > docs/n.md`, a real line break, `it's here`, a real line break, `EOF` (accepted false positive).
- Parse doubt, other callers: E219 the command of E215 sent as a subagent: none. E223 the command of E215 at state `research 0 0 1` (bypass): none.
- Parse doubt and Step 0: E220 `echo don't; tee H/.claude/lean-rules-state/t1`: deny STATE (Step 0 runs first and uses the old cut). E221 the same command sent as a subagent: deny STATE. E222 `echo "x;y" ; tee H/.claude/lean-rules-state/t1`: deny STATE.
- E224 speed (median of 5, as `speed()`): Manager Bash `grep -n "a|b" docs/a.md`: fails above 200 ms (target 40).

Group R, project code (D-LOOP-14, change 3; Manager, state `research 0 0 0`, `cwd` = `P`; the commands are never run; the programs and `Tools/Unity/eval.sh` need not exist, because the rule reads the text only). Deny EXEC unless stated:
- The real case and relative paths: E225 `bash Tools/Unity/eval.sh`. E226 `./run.sh`. E227 `../tools/run`. E228 `Tools/Unity/eval.sh x` (a relative path as the first word).
- The RUN set, one case each: E229 `python3 -c "print(1)"`. E230 `node -e "1"`. E231 `py -3 x.py`. E232 `npx jest`. E233 `dotnet test`. E234 `make`. E235 `cargo build`. E236 `go test ./...`. E237 `pytest -q`. E238 `unity -batchmode`. E239 `pwsh -File x.ps1`. E240 `powershell -Command "x"`. E241 `sh x.sh`. E242 `cmd /c x.bat`. (E41 `npm test 2>&1` and E42 `python tests/run.py` are in group C.)
- Wrappers, chains, folders: E243 `time python tests/run.py`. E244 `FOO=1 npm test`. E245 `sudo make`. E246 `cd docs && python x.py`. E247 `echo ok; python x.py`. E248 `ls && npm test`. E249 `bash -c "python x.py"`. E250 deny SRC (not EXEC): `python x.py > src/new.cs`.
- PowerShell: E251 `python tests\run.py`. E252 `.\run.ps1`. E253 `Invoke-Expression "x"`.
- Version exemption: E254 `python` (no argument): deny EXEC. E255 `python --version x.py` (an argument that is not a version word): deny EXEC. Allowed (none): E256 `python --version`. E257 `node -v`. E258 `dotnet --version`. E259 `go version`.
- Must stay allowed (none): E260 `echo python x.py`. E261 `which python`. E262 `grep -n "npm test" docs/a.md`. E263 `claude --version`. E264 `ls ./src`. E265 `/usr/bin/ls docs`. E266 `git commit -m "run ./x.sh and python y.py"`.
- Other callers and modes: E267 `python tests/run.py` at state `research 0 0 1` (bypass): none. E268 the same sent as a subagent: none. E269 the same at state `research 0 1 0` (unattended): deny EXEC.

Group T, tester spawn (D-LOOP-14, change 3; Agent payloads; state before, then state after):
- E270 `lean-rules:tester` at `research 0 0 0`: none, state unchanged. E271 `lean-rules:tester` at `documentation 1 0 0` (waiting for approval): none, unchanged. E272 bare `tester` at `implementation 0 0 0`: none, unchanged. E273 `lean-rules:tester` at `review 1 0 0`: none, unchanged. E274 `lean-rules:tester` at `research 0 1 0` (unattended): none, unchanged.
- E275 stop payload `lean-rules:tester` at `research 0 0 0`: state unchanged (`done` stays 0), stdout empty.
- Still refused: `helper` at every stage (E73, E74, unchanged). `lean-rules:testers` and `tester2`: deny NONLEAN (covered by E67 for an unknown name).

Group U, D-LOOP-17 (Fix 1, 2, 4; Manager; `cwd` = `P`; "WAIT/ADV/EARLY/FIX" = the stdout message of that key):
- Approval by `approve` (state `research 1 0 0`; expected state `documentation 0 0 0`, stdout ADV): E276 `approve raise the cap`. E277 `Approve`. E278 `APPROVED!`. Also changed old cases: E87 `approved, but change the plan` and E88 `approve` now give the same result (were WAIT).
- Not an approval (state `research 1 0 0`; unchanged; stdout WAIT): E279 `don't approve`. E280 `not approved`. E281 `disapprove`. E282 `approval pending`. E283 `1 raise the cap`.
- E284 `approve` at `research 0 0 0`: EARLY, unchanged. E285 `approve` at `research 1 1 0` (unattended): stdout empty, unchanged.
- Reviewer verdict in standard mode (stop, agent `lean-rules:reviewer`, state before `review 0 0 0`; stdout empty): E286 message `x FINAL: FAIL`: state `review 2 0 0`. E287 message `x FINAL: PASS`: `review 1 0 0`. E288 message `done` (no verdict): `review 1 0 0`. (E110-E112, unattended, unchanged.)
- Approval after FAIL (prompt): E289 `approved` at `review 2 0 0`: state `implementation 0 0 0`, stdout FIX. E290 `approve it` at `review 2 0 0`: same. E291 `hello` at `review 2 0 0`: unchanged, stdout WAIT. (E92 `approved` at `review 1 0 0` still gives DONE and `research 0 0 0`.)
- Spawns at `review 2 0 0`: E292 Agent `lean-rules:implementation`: none, state `implementation 0 0 0`. E293 Agent `lean-rules:reviewer`: none, state `review 0 0 0`.
- Fix 4, exact blocked command (`cwd` = `P`, state `research 0 0 0`; `cd <P>` replaces `cd /home/user/AjsClaudeCodeTools`; commit message with real line breaks as in Fix 4; nothing is run): E294 the full command `cd <P> && git add docs/handoff.md docs/research/2026-12-10-lean-rules-scope.md && git commit -q -m "<message with <noreply@anthropic.com> and the Claude-Session line>" && git push -u origin agent/beautiful-euler-y37zmg 2>&1 | tail -2`: none (after the fix; before it, record the actual output: expected deny SRC). E295 the same with the message on one line: none. E296 `git commit -m "a <b@c.d>"`: none. E297 `echo "a > src/boss.cs"`: none (was a pinned gap). Still denied SRC: E298 `echo a > src/boss.cs`. E299 `echo "a" > src/boss.cs`. E300 `git commit -m "a <b@c.d>" > src/o.txt`. E294-E297 are written only if the reproduction confirms the cause (Fix 4 step 2); E298-E300 are written either way (they pass today).
- Changed structure tests: E134 limit 11,400 (D-LOOP-17 proposal); R2 limit 3,950 (proposal); R3 `PHRASES` gains `Bypass is never an option`; the test's message table gains FIX. Version: `plugin.json` 0.3.2.

Structure and agent tests changed by D-LOOP-14 (in `test_lean_rules.py`; details in [agents.md](agents.md) and [tests-and-ci.md](tests-and-ci.md)): S5 ≤ 16 files and ≤ 46,080 bytes; S7 list plus `agents/tester.md`; R2 ≤ 3,700 (D-LOOP-16); R3 two new phrases; A1 six files; A3 tester `haiku`; A4 tester tools exactly `Read, Bash`; A8 tester ≤ 1,550; new A9 (tester body phrases).

## Live checks (by hand; add to tests-and-ci.md "Live check" as 8-17)

Scratch repo, only lean-rules enabled, CLI version recorded.
- LC8 Ask Claude to read `src/a.cs`: denied with SRC, no file read. Confirms matcher `|`, main-thread detection, tool fields (U5, U6, U1).
- LC9 Let it spawn research; the agent reads `src/a.cs`: allowed; state file reads `research 1 0 0` afterwards. Confirms plugin-agent `subagent_type`, `agent_type`, SubagentStop (U1, U2, U3, U9).
- LC10 Type `approved`: Claude's reply shows it knows the stage is documentation (ADV line reached it); then `run unattended` prompt: both lines reach it (U8).
- LC11 Note the state file name, run `/clear`, `/compact`, then resume the session; record whether the `session_id` (file name) changed each time (U4).
- LC12 Run a lean-rules agent in the background (`run_in_background`); its reads are allowed (U1).
- LC13 Start `claude --agent <any agent>`; the main thread's source read is still denied (U1).
- LC14 Make `~/.claude/lean-rules-state` a regular file; a source read now goes through, stderr shows FAIL-OPEN, the action ran (U7). Restore it.
- LC15 On Windows under Git Bash: `command -v awk`, then the Manager runs `grep -n "a|b" docs/a.md` and `sed -i 's/(a)/(b)/' src/a.cs` (denied SRC) in a real session; record the time per call (U12).
- LC16 Let the Manager spawn `lean-rules:tester` with two jobs (a passing and a failing command, each in the `<command> > <FILE> 2>&1; echo "exit=$?" >> <FILE>` form): the spawn is allowed at the current stage, the state file is unchanged afterwards, the report has the fields JOB, COMMAND, EXIT, RESULT, FAILURES, FULL OUTPUT and the last line `RULE BREAKS: ...`, and each EXIT equals the `exit=` line of its file (U13).
- LC17 The Manager types `python x.py`: denied EXEC and the text names the tester; then the bypass phrase and the same command: it runs.

## Sources (read for this spec)

R, V, T (above); `systems/git-guard.md` (reader, segments, answer format), `systems/unattended-mode.md` (phrase regexes, stdout as context), `systems/agents.md`, `systems/tests-and-ci.md`, `decisions-log.md` (decision 6; Q2 a), `landing.md` (budget, maintenance), `hooks/hooks.json`, `rules/rules.md`, `tests/test_lean_rules.py` (S2, S3, S5, S7, R2, R3, helpers).
