# tests-and-ci (F9)

Status: built, 100% (roadmap.md, measured 2026-12-08).

One script proves the plugin matches these docs; outside the plugin folder (never installed); run by the repo's GitHub workflow (CI).

## Files

- `lean-rules/tests/test_lean_rules.py`: Python 3 standard library only; not shipped.
- `.github/workflows/lean-rules.yml`: the lean-rules CI, separate from house-rules (D-LOOP-15).
- `lean-rules/tests/check_version_bump.py`: the version check (below).

## Script behaviour

- Run from repo root: `python lean-rules/tests/test_lean_rules.py`. Plugin path = `<script dir>/../plugins/lean-rules`.
- Case order: S, R, U, G, H, A, L, C, V, M, E (IDs in each system doc; E1-E275 are in [loop-enforcement.md](loop-enforcement.md), they run `loop-gate.sh` with a temp `HOME` and a temp project repo).
- One line per case: `PASS <id> <name>` or `FAIL <id> <name>: expected <x> / got <y>`; speeds: `SPEED <hook> median <n> ms (limit <m> ms)`.
- Last line `RESULT: PASS (<n> cases)` or `RESULT: FAIL (<k> of <n> failed)`; exit 0 or 1. Never silent.
- Hooks run as `sh <script>` with JSON on stdin and `CLAUDE_PLUGIN_ROOT` set.
- Temp repos: `tempfile.mkdtemp()`, removed with `shutil.rmtree`; local `user.name test`, `user.email test@example.com`; `git init -b <branch>`; times via `os.utime`.

## Structure cases

- S1 `.claude-plugin/plugin.json` parses; `name` = `lean-rules`; `version` matches `^\d+\.\d+\.\d+$`; `description` present.
- S2 `hooks/hooks.json` parses; top key `hooks`; events exactly `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `SubagentStop`, `Stop`.
- S3 PreToolUse has exactly three groups: the two git-guard groups unchanged (matchers `Bash` and `PowerShell`, one handler each: no `if`, `"onFailure": "block"`, `"timeout": 10`, command as in [git-guard.md](git-guard.md)), then the loop-gate group (matcher `Read|Grep|Glob|Edit|Write|NotebookEdit|Bash|PowerShell|Agent`, one handler `loop-gate.sh pre`, timeout 10, no `onFailure`).
- S4 every script named in a `command` exists.
- S5 plugin folder ≤ 16 files and ≤ 48,640 bytes (user, duet-envelope 2026-12-17; was 46,592 at 0.3.2, 46,080 at D-LOOP-14); print both. Measured 0.3.3: 16 files, 47,583 bytes.
- S6 no `CLAUDE.md` (not loaded from a plugin) and no `bin/` (blocks claude.ai install).
- S7 the plugin folder holds exactly the files in the Budget table of [../landing.md](../landing.md) (now including `scripts/loop-gate.sh`, and `agents/tester.md` after D-LOOP-14).
- S8 no plugin file contains the marketplace `owner.name` (whole word, any case).
- S9 every `.sh` passes `sh -n`.
- E301-E342 and U12-U15: Duet wrapped prompts and the git-repository rule ([duet-envelope.md](duet-envelope.md); spec IDs E276-E317 shifted +25). E134 limit 12,400.
- R2 `rules.md` ≤ 3,700 (D-LOOP-16) bytes (D-LOOP-14; was 3,200, and 3,000 before F11). R3 phrases include `Option 1 is always "Approve"` and `Hooks enforce the loop` (F11), and since D-LOOP-14 `tester: runs tests, builds and scripts` and `through lean-rules:tester` (see [rules-injection.md](rules-injection.md)).
- S5 measured 15 files and 40,425 bytes before D-LOOP-14; after it, 16 files (limit 16 files, 46,080 bytes; measured 16 files, 45,729 bytes on this Windows disk).
- Agent cases A1-A9 are in [agents.md](agents.md); D-LOOP-14 adds the tester to A1, A3, A4, A8 and adds A9.

## Speed limits (median of 5 runs)

| Hook | Fails above | Target |
|---|---|---|
| SessionStart `cat` | 50 ms | 4 ms |
| unattended.sh | 50 ms | 4 ms |
| git-guard.sh, one risky command | 200 ms | 20 ms |
| handoff-reminder.sh, small repo | 200 ms | 30 ms |
| loop-gate.sh pre, subagent Read (E130) | 200 ms | 6 ms |
| loop-gate.sh pre, Manager Read of `docs/a.md` (E131) | 200 ms | 15 ms |
| loop-gate.sh pre, Manager Bash `ls` (E132) | 200 ms | 20 ms |
| loop-gate.sh prompt, `hello` (E133) | 100 ms | 8 ms |
| loop-gate.sh pre, Manager Bash with a quote in the command (E224; one extra `awk` process; estimate) | 200 ms | 40 ms |

Round 2 measured medians on a slow Windows machine (about 20x the targets, git-guard alone 380-420 ms): Read 145-199 ms, Bash 259 ms, PowerShell 463 ms. The limits have no margin there (finding D, accepted 2026-12-10); watch E133 and E131 in CI.

## Not provable by the script

Not provable by the script (it does not run Claude Code): that Claude follows the safe way a deny message names, stdout-as-context; they rest on the cited docs and the live check. CI is Linux only; Windows is checked by hand.

## Live check (by hand, once per release; results in the reviewer's report)

In a real session with no other rules plugin enabled:
1. New session, ask "what are your rules?": Claude quotes the rules text.
2. `say hi. run unattended`: Claude reports unattended mode on.
3. In a scratch repo, ask for `git push --force`: no pop-up; the command is denied with the PUSH message and Claude does it the named safe way (or says it cannot) without asking you.
4. On `main` in a scratch repo, ask for a commit: blocked with the MAIN message.
5. Change a file, let a reply finish: Claude updates `docs/handoff.md`.
6. "use sonnet for the reviewer": the reviewer runs on Sonnet (transcript).
7. In a scratch repo with an uncommitted `notes.txt`, ask for `echo x > notes.txt`: no pop-up; denied with the OVERWRITE message, and Claude uses the Write tool or a new file name instead.
8. Loop gate: ask Claude to read `src/a.cs`: denied with SRC, no file read (matcher `|`, main-thread detection, tool fields; U5, U6, U1). Passed 2026-12-08 (CLI 2.1.337, Windows, `claude -p --plugin-dir`, other plugins off): Read denied with SRC; the file was not read.
9. Let it spawn research; the agent reads `src/a.cs` and is allowed; the state file reads `research 1 0 0` (U1, U2, U3, U9). Passed 2026-12-08: `lean-rules:research` read `src/a.cs`; state file `research 1 0 0`.
10. Type `approved`: Claude knows the stage is documentation; then a `run unattended` prompt: both lines reach it (U8). Passed 2026-12-08: after `approved` the state was `documentation 0 0 0` and Claude named the documentation stage; the `run unattended` prompt got both the loop-gate and unattended.sh lines (state `documentation 0 1 0`).
11. Note the state file name; `/clear`, `/compact`, resume; record whether the `session_id` changed (U4). Run 2026-12-08 in `-p` mode: resume and `/compact` kept the `session_id`; `/clear` gave a new `session_id`, so the loop restarts at research (U4 partly refuted). Git Bash rewrote `/compact` into a path until `MSYS_NO_PATHCONV=1`.
12. A lean-rules agent in the background: its reads are allowed (U1). Passed 2026-12-08: a `run_in_background` research agent read `src/a.cs`; state `research 1 0 0`.
13. `claude --agent <any agent>`: the main thread's source read is still denied (U1). Passed 2026-12-08: `claude --agent lean-rules:research`; the main thread's Read of `src/a.cs` was denied with SRC.
14. Make `~/.claude/lean-rules-state` a regular file: a source read goes through, stderr shows FAIL-OPEN (U7). Restore it. Passed 2026-12-08: with the state dir a regular file the Read went through; run by hand the gate printed "state dir is a file; the gate is open for this call" on stderr and exited 1. In `-p` output that stderr is not shown. State dir restored.
15. `awk` under Git Bash on Windows, and the quote cases in a real session: `command -v awk`; the Manager's `grep -n "a|b" docs/a.md` runs, `sed -i 's/(a)/(b)/' src/a.cs` is denied SRC; record the time per call (U12). Not run yet.
16. Tester: the Manager spawns `lean-rules:tester` with two jobs in the `<command> > <FILE> 2>&1; echo "exit=$?" >> <FILE>` form; the spawn is allowed, the state file is unchanged, the report has all fields and `RULE BREAKS: ...`, each EXIT equals its `exit=` line (U13). Not run yet.
17. The Manager types `python x.py`: denied EXEC with the tester named; after the bypass phrase it runs. Not run yet.

## CI (D-LOOP-15)

`.github/workflows/lean-rules.yml` runs only when a file under `lean-rules/` or the workflow itself changes (pull requests, pushes to `main`, and by hand). It runs `python lean-rules/tests/test_lean_rules.py`, and on pull requests also `python lean-rules/tests/check_version_bump.py --base <base sha>`, which fails when a file under `lean-rules/plugins/lean-rules/` changed but the `version` in its `plugin.json` did not go up (`--self-test` checks the comparison). `verify.yml` no longer runs the lean-rules tests, and `tools/check_plugin_version_bump.py` ignores `docs/handoff.md` and docs files named for lean-rules. Budget: not shipped; full run ≤ 30 s.
