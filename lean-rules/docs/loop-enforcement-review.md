# Loop enforcement (F11, issue #694) - Reviewer report, 2026-12-08

FINAL: FAIL

## In plain words

The gate does what the spec says and the 141 loop tests pass. It is not ready to be called done, for three reasons: (1) the Manager can still write the loop state file (and so approve its own stages) and read source on Windows with a few ordinary path spellings; (2) the full suite still prints RESULT: FAIL (7 failures, none caused by the loop); (3) live check LC11 found that `/clear` restarts the loop, and live checks for Edit/Write/Grep/Glob were never run. Per the build plan, these need the user's decision.

## Criteria (spec "Done-criteria")

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | loop-gate.sh exists, `sh -n`, <= 9,000 bytes, no jq/Python | PASS | `sh -n` ok; `wc -c` 8984 |
| 2 | hooks.json as specified, <= 1,800 bytes, no onFailure on gate | PASS | read file (1149 bytes, five events, gate handlers have no onFailure); E135, E136 pass |
| 3 | rules.md approved text, <= 3,200; plugin.json 0.2.0 | PASS | 3168 bytes; `"version": "0.2.0"`; E137 pass |
| 4 | E1-E141 pass incl. speed | PASS | my own run of the suite: 141 `PASS E..` lines, no `FAIL E..` |
| 5 | S2, S3, S5, S7, R2, R3 pass and suite prints RESULT: PASS | FAIL | those six pass, but suite ends `RESULT: FAIL (7 of 297 failed)` |
| 6 | Gate never prints `ask` | PASS | script only emits `deny`; E-cases pass |
| 7 | Live checks LC8-LC14 run, Unverified rows marked | FAIL | LC11 partly refuted (`/clear` gives a new session id); U6 only partly live (Edit/Write/NotebookEdit/Grep/Glob not run); nested subagents not run |
| 8 | Docs updated | PASS (not line-checked) | all listed docs show as modified in git status |
| 9 | Reviewer FINAL: PASS | FAIL | this report |

Roadmap F11 set to 60% (roadmap criteria 1-3 met of 5; 4 and 5 not).

## The 7 failing tests

R1 (SessionStart output equals rules.md): PRE-EXISTING. The test compares `subprocess.run(text=True)` output (decoded as cp1252 on this Windows machine) with a UTF-8 read of the file. rules.md holds 18 non-ASCII bytes at HEAD and 18 now; the hook's output bytes equal the file bytes (3168 = 3168, identical), and a cp1252 decode differs from a UTF-8 decode (checked: `False`). Not caused by this change. Fix: pass `encoding="utf-8"` in the test's `session()`.
U11, GS, GS2, H11: speed limits on a slow machine (127 / 402 / 346 / 356 ms); not touched by the gate. A8, C4: sizes (C4 6029 > 6000; A8 agent budgets) in files this change does not edit. All pre-existing in kind, but they stop `RESULT: PASS`, so criterion 5 cannot be called met unless the user accepts them.

## Findings (gate run directly with crafted payloads, temp HOME)

1. HIGH - Manager can rewrite the state file and approve itself. Step 0 matches the text `lean-rules-state` / `loop-gate`; a wildcard, quote split or variable defeats it when the target is outside the project:
   `echo implementation 1 0 0 > /c/Users/aj/.claude/lean-rules-stat[e]/t1` -> no output, rc 0 (allowed). Same for `lean-rules-st*`, `lean-rules-st""ate`, `S=lean-rules-state; ... $S/t1`, `tee .../lean-rules-st*/t1`, and `sed -i ... loop-g*.sh` (script edit). Reading `~/.claude/lean-rules-s?ate/gate.log` also passes. Fix: deny any shell command that holds `.claude` together with `lean-rules` or a glob/`$` character, or deny writes under `$HOME/.claude` outside docs.
2. HIGH (Windows) - Absolute paths in a different spelling than the payload cwd pass. cwd `C:/Users/.../tmp.X`: `cat /c/Users/.../tmp.X/src/a.cs` -> allowed (rc 0, no output). Git Bash users write `/c/...`. Fix: turn `/c/` into `C:/` in `nr`.
3. HIGH (Windows) - Every absolute PowerShell path to source passes: PowerShell commands are lower-cased whole, then compared case-sensitively with the project root. `gc C:/Users/aj/AppData/Local/Temp/tmp.GzMUmHG6uJ/src/a.cs` -> allowed; relative `gc src/a.cs` -> denied. Also `Read` with a lower-case path `c:/users/.../src/a.cs` -> allowed. Fix: compare `NP` and `RT` lower-cased.
4. MEDIUM - Symlink: `docs/ln.md -> src/a.cs`, `Read docs/ln.md` allowed (spec known gap).
5. MEDIUM - Readers the gate does not know pass (spec-listed gaps, confirmed): `python -c`, python here-doc, backticks, `xargs cat`, `while read ... < src/a.cs`, `dd of=`, `$(<file)`, `Import-Csv`, `[IO.File]::ReadAllText`, `Get-Content (Join-Path ...)`, `git stash show -p`, `git format-patch --stdout`, `git archive`. (`echo $(cat src/a.cs)` is denied.) Fix if wanted: add `git stash show/format-patch/archive`, `import-csv`.
6. LOW - `CAT src/a.cs` (upper case) passes in Bash; Git Bash on Windows finds cat.exe case-insensitively.
7. LOW - Test R1 encoding bug above.

What held: Read/Edit/Write/NotebookEdit of source incl. `docs/../src`, `src/a.cs ` and `SRC/A.CS`; Grep/Glob with `src`, `.`, no path; `cd src; cat`, `cd src || true; cat`, `(cd src && cat)`; `/bin/cat`; `cat < file`; redirects `>`, `>|`, `>src/a.cs`; literal state-file paths in Read/Bash/Glob; a forged `"agent_id"` inside a tool input (denied); real `agent_id` passes by design. Bypass: only the phrase at start or end, case-insensitive, trailing `!` ok; `ok please <phrase> now` is not bypass; the next prompt clears it; a bypass prompt does not approve; `1`, `1 `, `approved` before the agent returned give EARLY and change nothing.

## Needs the user's acceptance (per the build plan)

- LC11: `/clear` gives a new session id, so the loop restarts at research (bypass phrase is the way through).
- Not run live: Edit, Write, NotebookEdit, Grep, Glob field names; nested subagents; CI run.
- The 7 suite failures block `RESULT: PASS` until fixed or accepted.

## Not done by me

Did not read the research docs or build-plan page line by line, did not re-run the live checks, did not check criterion 8 beyond git status. R1 pre-existence shown by byte and encoding reasoning, not a clean worktree run.

---

# Round 2 - 2026-12-08

FINAL: FAIL

## In plain words

Round-1 findings 1, 2 and 3 are fixed: every crafted payload is now denied (proof below). The fixes caused no new false alarms beyond the documented ones. The verdict stays FAIL only because of items that need the user's decision, not because of a gate bug: the suite still prints RESULT: FAIL (7 failures, none in the loop tests), LC11 (`/clear` restarts the loop) and the live checks for Edit/Write/NotebookEdit/Grep/Glob were not run. One small undocumented gap was found (brace expansion, LOW, below). If the user accepts the open items, this would be FINAL: PASS.

## Criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | loop-gate.sh, `sh -n`, <= 9,400 bytes, no jq/Python | PASS | `sh -n` ok; `wc -c` 9372 |
| 2 | hooks.json as specified | PASS | unchanged since round 1; E135/E136 pass |
| 3 | rules.md, plugin.json 0.2.0 | PASS | unchanged since round 1 |
| 4 | E1-E177 pass | PASS | my own full run: no `FAIL E..` lines (E133 passed this time; it is flaky near 100 ms here) |
| 5 | S2, S3, S5, S7, R2, R3 pass and suite prints RESULT: PASS | FAIL | `RESULT: FAIL (7 of 333 failed)`: R1, U11, GS, GS2, H11, A8, C4 (same 7 as round 1) |
| 6 | Gate never prints `ask` | PASS | script only emits `deny` |
| 7 | Live checks LC8-LC14 run | FAIL | unchanged: LC11 partly refuted; Edit/Write/NotebookEdit/Grep/Glob field names, nested subagents, and the new path spellings (`/c/`, backslash, lower case) not run live |
| 8 | Docs updated | PASS with a note | `tests-and-ci.md:15` already says E1-E177; loop-enforcement.md Step 0, Path normalisation, Known gaps, D-LOOP-11 in decisions-log.md:150-157 present. Note: tests-and-ci.md speed table (line 43-44) still lists only E130-E133, and loop-enforcement.md line 266 repeats the `Glob pattern` sentence twice (cosmetic) |
| 9 | Reviewer FINAL: PASS | FAIL | blocked by 5 and 7 until the user accepts them |

## Round-1 findings, status (temp HOME, payloads in a Python script, real `~/.claude` untouched)

1. HIGH - FIXED. Denied: `echo ... > .claude/lean-rules-stat[e]/t1`, `lean-rules-st*`, `lean-rules-st""ate`, `S=lean-rules-state; ... .claude/$S/t1`, `tee .claude/lean-rules-st*/t1`, `sed -i ... loop-g*.sh`, `cat .claude/lean-rules-s?ate/gate.log`, `$HOME/.claude/lean-rules-state/S1`, `d=.claude; ... ~/$d/lean-rules-state/S1`, PowerShell `Set-Content -Path .claude/lean-rules-st*/S1`, `cd ~; cd .cl*; echo x > lean-rules-st*/S1`, and a literal Read of the state file. All printed `DENY`, rc 0.
2. HIGH - FIXED. `cat /c/Users/.../src/a.cs`, `Read /c/.../src/a.cs`, `Read c:/users/.../src/a.cs`, and a payload cwd in `/c/` form with a relative `cat src/a.cs`: all DENY.
3. HIGH - FIXED. `gc C:/.../src/a.cs`, `Get-Content .../SRC/A.CS`, PowerShell with backslashes (`gc C:\...\src\a.cs`, upper-case, `type`), Bash with backslashes, Read with backslashes and with lower case: all DENY. (Note: a non-existing file is allowed on purpose for reads, `EX=1`; my first attempt forgot to create the file and looked like a bypass.)
4. MEDIUM symlink - unchanged, documented gap.
5. MEDIUM unknown readers - unchanged, documented gaps. Still allowed: `git stash show -p`, `git archive HEAD`, `git format-patch --stdout -1`, `python -c`. Optional fix: add them to `gc`.
6. LOW `CAT src/a.cs` upper case - still allowed (`allow`). Optional fix: lower-case the command word for Bash on Windows.
7. LOW R1 encoding test bug - still failing, pre-existing.

## New findings in round 2

A. LOW - brace expansion is not caught and is not in Known gaps. `echo x | tee $HOME/.claude/lean-rules-{state,x}/S1` -> allow; same with `cp`. The script splits commands on `{` and `}` so the `.claude` segment never holds `lean-rules-s`. Fix: add `{` to the glob character test (`*[*?[${]*`) and keep the split, or add one line to Known gaps. Reaches the state file only by deliberate effort (accident stopper, not sandbox).
B. LOW - documented false positives confirmed, nothing new: `cat ~/.claude/*/x`, `ls ~/.claude/$S/a`, `echo lean-rules-state`, `git log -p -- .claude/x`, PowerShell `ls .../lean-rules-state` are denied.
C. LOW (Linux, untested) - `nr` step 6 turns any top-level one-letter folder (`/a/b`) into `a:/b`. Project root and file go through the same rule so comparison is consistent, but `[ -e ]`/`[ -d ]` checks (Glob/Grep path, `cd` following, the `.git` search for the project root) then look at a path that does not exist on Linux. Effect: only projects under a one-letter top folder; the gate still guards the cwd as root. Fix: apply step 6 only when `uname` is MINGW/MSYS, or note it in Known gaps.
D. LOW - speed. Medians of 7 on this slow machine: Read 145-199 ms, Bash 259 ms, PowerShell 463 ms (git-guard alone measures 380-420 ms here, so this machine is about 20x slower than the doc targets). The PowerShell path adds two extra `tr` calls plus `lc` of both paths (`is`, line 99). The suite's own speed cases passed in my run. Not a failure, but E133 and the 200 ms limits have no margin on this machine; watch it in CI.

## Fail-open check

No new fail-open path found. `lc` uses `tr`; if `tr` were missing, NP would be empty and `is` returns 1 (allow), i.e. open, but Git Bash and Linux always have it. Other paths still `fo` (open with a log line) as documented.

## Exactly the documented accepted gaps?

Checked against Known gaps (loop-enforcement.md:260-272): the misses I could hit are all listed (python, git readers, `cd` + glob in different segments, python writer, symlink, case-insensitive compare). The only extra one is brace expansion (A).

## Needs the user's acceptance before FINAL: PASS

1. LC11: `/clear` gives a new session id, the loop restarts at research (bypass phrase is the way through).
2. Live checks not run: Edit, Write, NotebookEdit, Grep, Glob field names; nested subagents; the new spellings (`/c/`, backslash, lower case, PowerShell) on a real Windows session; Linux; CI.
3. The 7 old suite failures (R1 encoding, U11/GS/GS2/H11 speed on this machine, A8 and C4 sizes) so that `RESULT: PASS` is not reached; or fix them.
4. Optional: brace-expansion gap (A) accepted or fixed.

## Not done by me

Did not re-run live checks, did not run on Linux, did not read landing.md line by line. Roadmap F11 left at 60 (criteria 1-3 met of 5; criterion 4 live checks and 5 this review are not met).
