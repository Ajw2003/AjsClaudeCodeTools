# lean-rules: how typed phrases are read (2026-12-14)

## Question

For the lean-rules plugin in this repo (not house-rules), how does the code read what the user types for:
(a) bypass, (b) unattended mode on/off, (c) approval of a stage.

Terms used below:
- **Hook**: a script Claude Code runs at a set event (for example when the user sends a prompt).
- **UserPromptSubmit**: the hook event that runs when a prompt is sent. It also fires for some non-typed input (see 3).
- **State file**: `$HOME/.claude/lean-rules-state/<session_id>`, one line with four fields `<stage> <done> <unattended> <bypass>` (spec `lean-rules/docs/systems/loop-enforcement.md:95-104`).
- **Gate**: `lean-rules/plugins/lean-rules/scripts/loop-gate.sh`.
- **Typed-phrase hook**: `lean-rules/plugins/lean-rules/scripts/unattended.sh`.

## Important limit: the gate code was not read

`loop-gate.sh` could not be read. Reading it with Bash returned:
`PreToolUse:Bash hook error: lean-rules loop: the loop state and its hook script belong to the user. The Manager may not read, write or run them.`
The same block fired when I tried to read the settings files. I did not try other tools or paths to get around it.

For `loop-gate.sh`, the evidence is therefore:
- the spec `lean-rules/docs/systems/loop-enforcement.md` (called "spec" below), and
- the test file `lean-rules/tests/test_lean_rules.py`, which compares exact output and exact state for each case. I ran it (section 4), so its PASS results are measured behaviour of the code, even though I did not read the code.

Code-level claims about `loop-gate.sh` are labelled "spec" or "measured by test".

## How I searched

- `git ls-files` for lean-rules files; read `hooks/hooks.json`, `.claude-plugin/plugin.json`, `scripts/unattended.sh`, `rules/rules.md`, `README.md`, all of `tests/test_lean_rules.py`.
- Grep across `lean-rules/` for bypass, unattended and approval words, and for the exact phrase `bypass this turn`.
- Read `docs/systems/loop-enforcement.md` (prompt mode, state, messages, known gaps, unverified list), `docs/systems/unattended-mode.md`, `docs/systems/duet-envelope.md`, `docs/decisions-log.md`, `docs/CHANGELOG.md`.
- Probes of `unattended.sh` with synthetic payloads (section 1b). These were read-only: piped to `sh`, output observed.
- Ran `python lean-rules/tests/test_lean_rules.py` from the repo root. Output saved to `C:/Users/aj/AppData/Local/Temp/claude/s/116584677909/scratchpad/lean-tests.txt`.
- `claude plugin list` and a listing of `~/.claude/plugins/cache/`.

## Findings

### 1a. Bypass (`lean-rules: bypass this turn`)

**Matching code.** Per the spec, the gate's `prompt` mode, step 3 (`loop-enforcement.md:259`): the phrase `lean-rules: bypass this turn` at the start or end of the prompt, using the same regex shape as `unattended.sh:5`, trailing `.` or `!` allowed, case-insensitive (`loop-enforcement.md:256`). A phrase in the middle does nothing (test E121). Code not read.

**Hook event.** UserPromptSubmit. `hooks/hooks.json:1` runs two commands on that event: `unattended.sh`, then `loop-gate.sh prompt`.

**Measured.** E114 (phrase at start), E119 (at end), E120 (upper case) show `BYP` and bypass=1. E121 (phrase in middle) changes nothing. E122 (bypass does not advance a stage). All pass.

### 2a. Bypass: state, clearing, and readers

**Set.** Step 3 sets the `bypass` field to 1 and prints the `BYP` message (`loop-enforcement.md:259`).

**Cleared.** Step 2 of prompt mode sets `bypass` = 0 on every UserPromptSubmit (`loop-enforcement.md:258`). So the bypass lasts until the next UserPromptSubmit of any origin, not only the user's next typed message. Measured: E118 (`hello` after bypass clears it and Read of source is denied again).

**Mismatch to note.** The decision D-LOOP-4 says the bypass "lasts until the user's next message" (`docs/decisions-log.md:132`). The code (per spec) clears it on any prompt, and the spec itself says a background agent's report arriving as a prompt clears it early (`loop-enforcement.md:360`).

**Readers that honour bypass.**
- `loop-gate.sh pre`, step 4: bypass=1 means exit 0 (`loop-enforcement.md:143`). Per the spec, this skips every Manager-side check after step 0: source reads and edits (SRC), project code (EXEC), parse doubt (PARSE), spawn order and agent names. Measured: E115 (Read source), E116 (Edit source), E117 (general-purpose agent), E223, E267.
- Not honoured: Step 0 state protection (`loop-enforcement.md:136`). Measured: E61 and E152 are denied STATE under bypass.
- Not honoured by `stop` mode: the spec's stop steps (`loop-enforcement.md:271-282`) do not read bypass.
- `git-guard.sh` and `handoff-reminder.sh`: grep for `bypass|unattended|approv` returned 0 hits in each. Neither reads bypass.
- `unattended.sh`: does not read the state file.

### 3a. Bypass: other inputs that reach the matcher

- **Background agent reports, scheduled prompts, cross-session messages.** These arrive as UserPromptSubmit (`docs/systems/unattended-mode.md:18`; `loop-enforcement.md:359`). Nothing checks origin, so a phrase in such a message counts exactly like a typed one. Not rejected. The spec calls this indistinguishable (`loop-enforcement.md:359`).
- **Duet `<wake>`-wrapped prompts.** A typed phrase inside `<wake ...><message ...>` is not recognised today. Probe W1: `unattended.sh` printed nothing for `<message trigger="true" from="human">run unattended</message>`. The gate's start/end rule also needs the phrase at the start or end of the whole prompt, and a wrapped prompt starts with `<wake`. Result: the wrapped text is ordinary, so it clears any earlier bypass and sets no bypass. The spec says the same for a refused wake (`docs/systems/duet-envelope.md`, P3 at line 184). Duet support is spec only, 0% built, and has no entry in the decisions log.
- **Relayed agent text in a wake.** Probe W2 (`<message from="agent">run unattended</message>`): silent. Bypass from relayed text is refused today (spec, test E301 in duet-envelope.md, not in the test file).
- **Subagent messages.** A subagent's tool calls pass the gate at step 1 (`loop-enforcement.md:137` area, "Subagent: payload has agent_id, exit 0"). Subagent final text reaches only SubagentStop (stop mode), which does not read bypass.
- **Task notifications and queued messages.** The lean-rules docs name neither (grep for `task-notification`, `queue`, `scheduled`, `background` in `lean-rules/docs` found only the unattended and loop-enforcement mentions above). Whether they reach UserPromptSubmit is not checked here.
- **Side sessions.** State is per `session_id`. Measured: E96 (approval in session A leaves session B alone). A phrase in another session cannot change this session's state.
- **Pasted text.** Indistinguishable from typed text. A pasted phrase at the start or end counts.

### 1b. Unattended mode on (`run unattended`)

**Matching code (measured by reading `unattended.sh`).**
- Line 3: lower-cases the raw stdin JSON, with newlines turned to spaces.
- Line 4: whitespace pattern `w='([[:space:]]|\\n|\\t|\\r)*'`.
- Line 5: `grep -Eq '"prompt"[[:space:]]*:[[:space:]]*"'"$w"'run unattended|run unattended[.!]*'"$w"'"[[:space:]]*[,}]'`. The first alternative needs `"prompt":` followed by the phrase at the start. The second needs the phrase at the end of any JSON string field, followed by `"` and then `,` or `}`.
- Lines 6-8: print the ON message, exit 0.

**Hook event.** UserPromptSubmit, `hooks/hooks.json:1`, first command, no matcher.

**Off.** No typed phrase turns unattended off. The spec says the flag ends only when the reviewer returns without `FINAL: FAIL` (`loop-enforcement.md:282`, decision D-LOOP-7 at `decisions-log.md:135`). A later prompt without the phrase does not end it (decision Q2 a, `decisions-log.md:48`).

**Measured probes of `unattended.sh`** (piped to `sh`):
- P1, typed `"prompt":"build X. run unattended"`: ON message, exit 0.
- P2, `"prompt":"hello","session_title":"fix run unattended"`: ON message, exit 0. **A non-prompt field that ends with the phrase turns the hook on.** The end rule does not check the field name.
- P3, prompt containing `<task-notification>done: run unattended</task-notification>`: silent (the phrase is not followed by `"`).
- P4, `say \"run unattended\"` (escaped quotes): silent.
- P5, phrase at the start of another field `"x":"run unattended now"`: silent.

### 2b. Unattended: state, clearing, readers

**Set.** Prompt mode step 4 sets field 3 (`unattended`) to 1 and prints UNA (`loop-enforcement.md:260`). The `unattended.sh` ON message stores nothing; it is printed for Claude only (`docs/systems/unattended-mode.md:35`).

**Cleared.** Stop mode step 4 (`loop-enforcement.md:275`): when the reviewer returns without `FINAL: FAIL` the loop completes and the state resets to `research 0 0 0`.

**Readers.** `loop-gate.sh pre` keeps the gate on in unattended mode (`loop-enforcement.md:280`). Measured: E106 (source still denied), E107 (order still denied), E269 (`python` denied as EXEC), E274 (tester allowed). Measured by test: E95 (approval ignored while unattended), E113 (a later prompt keeps unattended on).

### 3b. Unattended: other inputs

Same as 3a: any UserPromptSubmit payload is matched. Probe P2 shows a non-prompt field can turn it on. Not rejected. Wrapped wake text (W1) is silent. Relayed agent text (W2) is silent. Subagent final text never reaches this hook.

### 1c. Approval of a stage (`approved` or `1`)

**Matching code (spec).** Prompt mode step 5 (`loop-enforcement.md:261`): the whole prompt, after trimming spaces and the JSON escapes `\n \t \r`, must match `^(approved|(option )?1)[.!)]*$`. Regex on raw JSON: `[{,][[:space:]]*"prompt"[[:space:]]*:[[:space:]]*"(ws)*(approved|(option )?1)[.!)]*(ws)*"[[:space:]]*[,}]`. Case-insensitive. Option 1 is always "Approve" (`loop-enforcement.md:268`, rules text `rules.md:20`).

**Hook event.** UserPromptSubmit, `loop-gate.sh prompt`.

**Measured.** Accepted: `approved` (E80), `1`, ` Approved. `, `option 1`, `1)`, a real-newline `approved` (E81-E85). Refused with WAIT: `2`, `approve`, `I approved it`, `looks good, go on`, `approved, but change the plan` (E86-E90). `1` or `approved` before the stage agent returned gives EARLY (E79, E94).

### 2c. Approval: state, clearing, readers

**Set.** Stop mode step 3 (`loop-enforcement.md:274`): when the stage's own agent returns, `done` = 1. Approval with `done` = 1 advances the stage and sets `done` = 0 (`loop-enforcement.md:262`). At review, approval completes the loop: state `research 0 0 0`, DONE message (`loop-enforcement.md:262`, measured E92).

**Readers.** `loop-gate.sh pre`: while a stage waits for approval, a spawn of the next stage's agent is denied ORDER-WAIT (`loop-enforcement.md:291`, test E71).

### 3c. Approval: other inputs

- **Relayed approvals from another session or scheduled prompt.** Indistinguishable from the user's (`loop-enforcement.md:359`; known gap U11, `loop-enforcement.md:379`).
- **Duet wrapped approvals.** Refused today: the whole-prompt anchor fails for a `<wake` prompt, so the prompt is treated as not an approval (WAIT if `done` = 1). Duet spec E276-E305 is not in the test file (grep for `wake` and `E276` in the test file: 0 hits).
- **Subagent text.** Subagent final text reaches only stop mode. Stop mode searches it only for `FINAL: FAIL` in unattended mode (`loop-enforcement.md:275`). It cannot approve a stage.
- **Background agent reports arriving as a prompt.** If the report is exactly `1` or `approved`, it counts as an approval. Not rejected (`loop-enforcement.md:359`).
- **Pasted text.** A pasted whole-message `approved` is indistinguishable from typed.

### 4. Tests covering these phrases

File: `lean-rules/tests/test_lean_rules.py`.

Command (from the repo root): `python lean-rules/tests/test_lean_rules.py`. The same command runs in CI: `.github/workflows/lean-rules.yml` (test step). README "Check that it works" gives the same command (`lean-rules/README.md:130-131`).

Run for this log: exit 1, `RESULT: FAIL (9 of 438 failed)`. Output saved to `C:/Users/aj/AppData/Local/Temp/claude/s/116584677909/scratchpad/lean-tests.txt`.

Failed (none is a phrase case except U11 and E133, which are speed):
- R1 SessionStart prints rules.md (cause not checked)
- U11 unattended speed: 140.4 ms, limit 50 (`test:220`)
- GS, GS2 git-guard speed; H11 handoff speed; A8 agent budget; C4 coding-standards size
- E133 prompt hello speed: 101.7 ms, limit 100 (`test:1016`)
- E224 Manager Bash with a quote speed: 213.7 ms, limit 200

Phrase cases, with results from this run:
- Unattended: U1-U10 PASS (`test:203-219`); U11 speed FAIL (`test:220`). E95 (`test:808`), E104-E113 (`test:827-837`), E106-E107 (`test:830-831`), E269 (`test:978`), E274 (`test:984`): all PASS.
- Approval: E79-E96 (`test:796-817`), 18 cases, all PASS.
- Bypass: E114-E122 (`test:838-865`), 9 cases, all PASS. E115-E117 (`test:840-842`), E118 (`test:845-861`), E151-E152 (`test:908-909`), E223 (`test:956`), E267-E268 (`test:976-977`): PASS.
- Message texts: `MSG` dict at `test:590-608`. Exact-text checks in E-cases compare against it, so the message strings in the code match the test (measured).
- Phrase list check R3 at `test:162-183` (rules.md phrases, including `Option 1 is always "Approve"` and `Hooks enforce the loop`).
- Structure: E136 (no loop-gate handler has onFailure, `test:1023-1025`), E137 (rules.md holds the approval sentence, `test:1026-1028`).

Test-count inconsistency: `lean-rules/README.md:134` and `:148` say `RESULT: PASS (156 cases)`. This run had 438 cases. `docs/roadmap.md:3` also says 156. Both are stale.

### 5. Where the phrases are shown to the user or the model

- `lean-rules/plugins/lean-rules/rules/rules.md`:
  - line 7-8: verify before telling the user; git-guard "nothing turns it off".
  - line 20: "Hooks enforce the loop ... the user approves with 1 or "approved"". This is the only approval wording the model sees.
  - line 23: unattended trigger "On only when a prompt starts or ends with "run unattended"".
  - rules.md does not mention the bypass phrase (grep count 0).
- `lean-rules/plugins/lean-rules/scripts/unattended.sh:6-8`: ON message (shown to Claude, not the user; `docs/systems/unattended-mode.md:35`).
- Gate messages (spec table, `loop-enforcement.md:290-303`; code not read, texts match test `MSG` dict):
  - SRC (`:290`) and EXEC (`:297`) say "If the user wants it done here, they type "lean-rules: bypass this turn"."
  - ORDER-WAIT (`:291`) and WAIT (`:300`) say "they answer 1 or "approved"".
  - BYP (`:302`) and UNA (`:303`) state their mode.
- `lean-rules/README.md`:
  - line 26 and 51: phrase table lists only `run unattended` (and an unrelated Opus phrase at line 52).
  - line 82: unattended mode description.
  - the README does not mention the bypass phrase, the approval words, or how unattended mode ends (grep: `bypass` count 0).
- `lean-rules/docs/landing.md:9-10` (standard mode asks; unattended trigger).
- `lean-rules/docs/systems/unattended-mode.md:5` (trigger examples, "any case"), `:45-47` (edge cases).
- `lean-rules/docs/systems/loop-enforcement.md:24-25` (approval words and bypass phrase), `:254-282` (prompt and stop logic).
- `lean-rules/docs/spec-rules-text.md:29` and `:32` (rules text source).
- Skills: no phrase text in the skills or agent files. `skills/living-docs/SKILL.md:37` and `:56` use the words "standard | unattended" as a document-format field only.

Prior decisions constraining the phrases (`lean-rules/docs/decisions-log.md`):
- Line 10: user's decision 4, the unattended trigger ("starts or ends with run unattended").
- Line 11: the rules text is the approved wording.
- Line 12 and line 114: decision 6 ("written instructions only") reversed by loop enforcement.
- Line 48: Q2 a, a later prompt without the phrase does not end unattended mode.
- Lines 118-120: approval is a numbered pick or exactly "approved"; the bypass lets one blocked turn through.
- Line 131: D-LOOP-3, approval = whole message `approved` or a bare `1` (`1.`, `1)`, `option 1`), only after the stage agent returned, Option 1 is "Approve".
- Line 132: D-LOOP-4, bypass at the start or end, any case, "lasts until the user's next message" (differs from the code per spec, see 2a), opens the gate but never state protection.
- Line 135: D-LOOP-7, unattended keeps the gate; stages advance on return; the flag ends when the reviewer returns without `FINAL: FAIL`.
- Line 211: P7, EXEC is opened by bypass but not by unattended.
- Lines 235-243: the user approved the loop-enforcement design with the phrases as above.
- Lines 221-224: D-LOOP-14 approved with limits (gate 11,000 bytes, plugin 16 files, 46,080 bytes).
- No decision exists for the duet wrapped-prompt design (`duet-envelope.md`, spec only; open items O1-O5 at lines 190-194 unanswered).

### 6. Version and changelog

- Version file: `lean-rules/plugins/lean-rules/.claude-plugin/plugin.json:4`: `"version": "0.3.0"`. This is the only version the plugin reads. Test S1 checks it is semver (`test:94`).
- Stale versions elsewhere:
  - `lean-rules/README.md:5`: "Version 0.2.0".
  - `.claude-plugin/marketplace.json:27` (repo root, marketplace entry): description starts "STATUS: v0.1". The marketplace entry has no version field.
  - `lean-rules/docs/systems/marketplace-listing.md:25`: `"version": "0.1.0"`.
- Changelog: `lean-rules/docs/CHANGELOG.md`. Newest entry at line 3: "## 2026-12-10 (loop enforcement, D-LOOP-14 built)". Entries are headed by date, not version; some lines name a version (line 44: "Changed (0.2.0)").
- Repo-root `CHANGELOG.md` lines 7-15 also log lean-rules work; it is not the plugin changelog.
- CI guard: `lean-rules/tests/check_version_bump.py` fails a PR that changes plugin files without a version bump (`.github/workflows/lean-rules.yml`).

### Is the installed plugin the repo copy or a cache copy?

Not resolved.
- `claude plugin list` (run from the repo root) lists nine plugins plus `house-rules@synced`. **No lean-rules entry.**
- `~/.claude/plugins/cache/` contains `aj-house-rules/` (marketplace name, per `.claude-plugin/marketplace.json:2`), and that folder holds only `house-rules`. No lean-rules cache folder.
- Yet a lean-rules hook ran live in this session: the first Bash call returned `PreToolUse:Bash hook error: lean-rules loop: ...`. So a lean-rules loop hook is active from some source that `claude plugin list` does not show. Its location was not identified, because the settings lookup was blocked.
- `docs/systems/duet-envelope.md:190` (O1) says "the installed plugin is 0.3.2 and differs, including the gate". I did not verify that, and no 0.3.2 exists in this repo (`plugin.json` is 0.3.0).

## What I could not check, and why

- `loop-gate.sh` code: blocked by the lean-rules hook (section "Important limit"). Gate behaviour is from the spec and from passing tests only.
- The source of the live lean-rules hook and whether the installed copy is the repo copy: settings lookup blocked; `claude plugin list` shows no lean-rules.
- Live behaviour of task notifications and queued messages: not named in the lean-rules docs, not probed.
- R1 test failure cause: not investigated (possibly line endings; not verified).
- Speed results (U11, E133, E224 and others) depend on this machine's load; not re-run on a quiet machine.
- `docs/decisions-log.md` at the repo root does not exist; the decisions log is `lean-rules/docs/decisions-log.md`. That is the file used here.
- The test run created `lean-rules/tests/__pycache__/`. It is gitignored (`.gitignore:1`), so no tracked file changed. I left it in place.

## Open questions

A. How to read `loop-gate.sh` for the Research agent:
   a) The user lifts the hook block for one read (suggested).
   b) Rely on the spec and passing tests only.

B. Scope of the unattended trigger:
   a) Anchor the end-of-string rule to the `prompt` field only, which stops probe P2 (suggested).
   b) Keep matching any field.

C. Bypass lifetime:
   a) Keep the code as the spec describes (cleared by any next prompt) and correct D-LOOP-4's wording to match (suggested). Origin cannot be told apart today.
   b) Change the code to clear only on a user-typed prompt; this needs an origin check that does not exist.

D. Duet wrapped prompts (spec only, O4 open):
   a) Capture one real Duet payload before building (suggested).
   b) Build from the current spec now.

E. Installed copy:
   a) Find the source of the live lean-rules hook (`claude plugin list` shows none) (suggested).
   b) Assume the repo copy and move on.

F. Stale version and count text (README 0.2.0 and 156 cases, marketplace "v0.1", roadmap 156):
   a) Fix now in one change (suggested).
   b) Leave until the next release.

G. Speed-test failures on this machine (U11, E133, E224):
   a) Re-run on a quiet machine before deciding (suggested).
   b) Raise the limits.

Summary for the Manager (5 lines):
1. Bypass lasts until the next prompt of any origin (code per spec, not read); D-LOOP-4 wording says "user's next message", so the two differ.
2. Unattended trigger matches any JSON field ending in "run unattended" (probe P2), not just the prompt; a typed phrase inside `<wake>` is ignored today.
3. Approval words are `approved`, `1`, `option 1` (whole prompt only); 56 phrase-related test cases pass; full suite: 438 cases, 9 fail (speed and size).
4. `loop-gate.sh` could not be read (hook block); the live lean-rules hook's source and whether the installed copy is the repo copy are unresolved.
5. Versions: plugin.json 0.3.0 (the real one); README says 0.2.0 and 156 cases; marketplace says v0.1.

## Follow-up (2026-12-14): newer lean-rules on other refs

Read-only checks only (git fetch --dry-run, git show, git diff, git merge-base, git ls-tree). Nothing checked out, merged or edited.

### 1. Versions and ancestry

| Ref | Commit | plugin.json version |
|---|---|---|
| HEAD (this checkout) | 5ef0cf73 | 0.3.0 |
| origin/main | 639c8977 | 0.4.0 |
| origin/AjsAgent/bold-allen-ofz02k (local tracking ref) | 78151526 | 0.1.0 |
| origin/agent/charming-mayer-7co1ok | a8ca6347 | 0.4.0 |

- The dry run shows the remote branch AjsAgent/bold-allen-ofz02k at 5ef0cf73 (HEAD). The local tracking ref still points at 78151526. So the tracking ref is stale and the remote is at HEAD.
- origin/agent/charming-mayer-7co1ok is an ancestor of origin/main. Its 12 commits past the merge base 5e4f1ceb are all in main. Main has 8 commits charming lacks, and charming has none that main lacks. The branch is already merged into main.
- HEAD is an ancestor of neither origin/main nor charming. Counts for HEAD...charming: HEAD has 1 commit charming lacks (5ef0cf73), charming has 12 commits HEAD lacks.
- The coordinator's note that charming is two commits past HEAD does not match git. Charming is 12 commits past the merge base; the two named commits 2463af01 and 2c73f4cc are among them.

### 2. Newest rules (origin/main; charming has the same content)

Sources are origin/main:<path>.

Unattended on/off (changed from 0.3.0):
- lean-rules/plugins/lean-rules/scripts/unattended.sh:4 takes the value of the "prompt" field only, using sed. The 0.3.0 script also matched the phrase in other JSON fields (probe P2 in section 1b); the 0.4.0 text no longer does that.
- unattended.sh:6-8 is the OFF message; :10-12 the ON message. A match is the phrase "unattended on" or "unattended off" followed by end of text or a non-letter (pattern *'unattended on'[!a-z]*). So "unattended onion" does not match. The phrase may appear anywhere in the prompt.
- Rules text rules/rules.md:24: "On for the rest of the session when the user types "unattended on"; off again with "unattended off"."
- Duration changed: unattended now lasts for the session until the user types "unattended off" (rules.md:24; ON message at unattended.sh:11). In 0.3.0 it lasted for one prompt's goal.
- Test file origin/main tests/test_lean_rules.py: U1-U4 match the "unattended on" forms; U5 "build X. run unattended" and U6 "fix the unattended one" are silent; U7 "hello"; line 223 checks that the phrase in cwd does not match.
- Inconsistency: the spec lean-rules/docs/systems/loop-enforcement.md:477 (origin/main) still says the trigger is "run unattended" (prompt step 4). The rules text, script and tests say "unattended on".

Bypass (phrase unchanged):
- Spec loop-enforcement.md:476 (prompt step 3): phrase at the start or end of the prompt; sets bypass=1; prints BYP.
- Cleared: loop-enforcement.md:475 (prompt step 2): bypass=0 on every new prompt. State field 4 (:314): "1 from a bypass prompt until the next prompt."
- Readers: loop-enforcement.md:358 (pre step 4): bypass=1 means exit 0. Step 0 is still not opened by bypass (:351).
- Rules text rules/rules.md:21 now adds: "Bypass is never an option: tell the user to type "lean-rules: bypass this turn"." In 0.3.0 the rules text did not mention it (grep count 0).
- The BYP message (spec :521) says "The gate is open until their next message", but the code, per spec, clears it on any next prompt. The earlier finding still holds.

Approval (changed):
- Spec loop-enforcement.md:195 (Fix 1, D-LOOP-17): a prompt is an approval if, after trimming and lower-casing, it (a) matches ^(option )?1[.!)]*$ or ^approved[.!)]*$, or (b) starts with "approve" or "approved" and the next character is not a letter. So "approve" and "approve raise the cap" count. This reverses the 0.3.0 result that "approve" is refused (test E88).
- Stage list now research, brainstorming, documentation, implementation, review (D-BRAIN-1, decisions-log.md:280). Approval of research moves to brainstorming (BRAIN-ADV message, spec :69).
- done can be 2 (after a reviewer FAIL in standard mode; spec :310). The state line is <stage> <done> <unattended> <bypass> plus an optional fifth field for fail rounds 1-3 (spec :3, :310).
- Spec :199: done=2 at review; approval sends the loop back to implementation (FIX message, :518).
- Rules text rules/rules.md:20: "Option 1 is always "Approve"" and "the user approves with 1 or "approved"". The rules text still names only 1 and "approved"; the "approve" prefix is in the spec only.

### What from the earlier log is no longer true at origin/main

1. The unattended trigger "run unattended" at start or end: replaced by "unattended on" and "unattended off" anywhere in the prompt field (unattended.sh:4-12). The probe results in section 1b describe the 0.3.0 script only.
2. Unattended lasts for one prompt's goal (sections 1b, 2b): now the session, until "unattended off".
3. Approval is only 1 or exact "approved": now also "approve" followed by a non-letter (Fix 1).
4. State is four fields: now four fields plus an optional fifth, and done can be 2.
5. The stage list had no brainstorming stage: now it sits between research and documentation.
6. Bypass was not in the rules text: now it is (rules.md:21).
7. plugin.json 0.3.0 is no longer the newest; origin/main is 0.4.0.
8. Still true: bypass is cleared by the next prompt (spec :475); bypass exits pre step 4 (spec :358); bypass does not open state protection (spec :351).

### Not verified in this follow-up

- The gate script at origin/main was not read. Reading it through git show is the same protected file, so I did not try. Approval and bypass rules above come from the spec at origin/main and the tests.
- I tried to probe the 0.4.0 unattended.sh by piping it to sh. That command was blocked by the lean-rules hook, and I did not try to get around it. The 0.4.0 script behaviour above comes from reading its text only.

### 3. Fast-forward and uncommitted conflicts

- Fast-forward: no. HEAD is not an ancestor of origin/main or charming. HEAD's one commit (5ef0cf73) is in neither, so a merge or rebase is needed.
- Uncommitted changes (git status): .claude/house-rules-loop.json (M), docs/handoff.md (M), docs/design/ (untracked), docs/research/2026-12-13-blender-hand-edit-commands.md (untracked), docs/research/2026-12-14-lean-rules-typed-phrases.md (untracked, this log).
- Overlap with origin/main (git diff --stat HEAD origin/main):
  - docs/handoff.md: changed on origin/main (2 lines) and modified locally. A merge will conflict unless the local edit is committed or stashed first.
  - .claude/house-rules-loop.json: not changed on origin/main, so no conflict from main's side. The local edit must still survive the merge.
  - docs/design/ and docs/research/: origin/main adds docs/design/2026-12-13-lean-rules-two-approval-loop-design.md and several docs/research/2026-12-1x files. No filename matches a local untracked file, so no name collision was found.

### Open questions (follow-up)

H. Which ref should this work build on?
   a) origin/main at 0.4.0, after committing or stashing the handoff edit (suggested).
   b) Stay on HEAD at 0.3.0.
   c) Rebase HEAD's one commit onto origin/main (needs the user's approval).
I. The spec at origin/main says "run unattended" (loop-enforcement.md:477), while the script, rules and tests say "unattended on":
   a) Fix the spec to match the code (suggested).
   b) Fix the code to match the spec.
