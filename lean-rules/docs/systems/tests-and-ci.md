# tests-and-ci (F9)

Status: built, 100% (roadmap.md, measured 2026-12-08).

One script proves the plugin matches these docs; outside the plugin folder (never installed); run by the repo's GitHub workflow (CI).

## Files

- `lean-rules/tests/test_lean_rules.py`: Python 3 standard library only; not shipped.
- `.github/workflows/verify.yml`: one step added (below).

## Script behaviour

- Run from repo root: `python lean-rules/tests/test_lean_rules.py`. Plugin path = `<script dir>/../plugins/lean-rules`.
- Case order: S, R, U, G, H, A, L, C, V, M (IDs in each system doc).
- One line per case: `PASS <id> <name>` or `FAIL <id> <name>: expected <x> / got <y>`; speeds: `SPEED <hook> median <n> ms (limit <m> ms)`.
- Last line `RESULT: PASS (<n> cases)` or `RESULT: FAIL (<k> of <n> failed)`; exit 0 or 1. Never silent.
- Hooks run as `sh <script>` with JSON on stdin and `CLAUDE_PLUGIN_ROOT` set.
- Temp repos: `tempfile.mkdtemp()`, removed with `shutil.rmtree`; local `user.name test`, `user.email test@example.com`; `git init -b <branch>`; times via `os.utime`.

## Structure cases

- S1 `.claude-plugin/plugin.json` parses; `name` = `lean-rules`; `version` matches `^\d+\.\d+\.\d+$`; `description` present.
- S2 `hooks/hooks.json` parses; top key `hooks`; events exactly `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `Stop`.
- S3 PreToolUse has exactly two groups, matchers `Bash` and `PowerShell`, each with one handler: no `if`, `"onFailure": "block"`, `"timeout": 10`, command as in [git-guard.md](git-guard.md).
- S4 every script named in a `command` exists.
- S5 plugin folder ≤ 15 files and ≤ 40,960 bytes; print both.
- S6 no `CLAUDE.md` (not loaded from a plugin) and no `bin/` (blocks claude.ai install).
- S7 the plugin folder holds exactly the files in the Budget table of [../landing.md](../landing.md).
- S8 no plugin file contains the marketplace `owner.name` (whole word, any case).
- S9 every `.sh` passes `sh -n`.

## Speed limits (median of 5 runs)

| Hook | Fails above | Target |
|---|---|---|
| SessionStart `cat` | 50 ms | 4 ms |
| unattended.sh | 50 ms | 4 ms |
| git-guard.sh, one risky command | 200 ms | 20 ms |
| handoff-reminder.sh, small repo | 200 ms | 30 ms |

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

## CI addition (exact)

Append at the end of the `verify` job's `steps:`, after `Run the agent-router test suite`, same 6-space indent:

```yaml
      # lean-rules keeps its tests outside the shipped plugin folder (lean-rules/docs/systems/tests-and-ci.md).
      - name: Run the lean-rules test suite
        run: python lean-rules/tests/test_lean_rules.py
```

The runner already has Python 3.12, `git` and `sh`. The workflow triggers on pull requests and pushes to `main` only; kept as is (gate answer Q4 a). Budget: not shipped; full run ≤ 30 s. Sources: `.github/workflows/verify.yml` (read 2026-12-08); decision 15a.
