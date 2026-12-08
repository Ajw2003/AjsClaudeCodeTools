# tests-and-ci (F9)

Status: specified, 0%.

## Plain summary

One test script proves the plugin matches these docs. It sits outside the plugin folder, so it is never installed. GitHub runs it automatically via the repo's existing workflow ("CI").

## Files

- `lean-rules/tests/test_lean_rules.py` — Python 3 standard library only. Not shipped.
- `.github/workflows/verify.yml` — one step added (below).

## Script behaviour

- Run from repo root: `python lean-rules/tests/test_lean_rules.py`. Plugin path = `<script dir>/../plugins/lean-rules`.
- Case order: S, R, U, G, H, A, L, C, V, M (IDs defined in each system doc).
- One line per case: `PASS <id> <name>` or `FAIL <id> <name>: expected <x> / got <y>`. Speeds: `SPEED <hook> median <n> ms (limit <m> ms)`.
- Last line `RESULT: PASS (<n> cases)` or `RESULT: FAIL (<k> of <n> failed)`; exit 0 or 1. Never silent.
- Hooks run as `sh <script>` with JSON on stdin and `CLAUDE_PLUGIN_ROOT` set.
- Temp repos: `tempfile.mkdtemp()`, removed with `shutil.rmtree` at the end; local `user.name test`, `user.email test@example.com`; `git init -b <branch>`; modification times via `os.utime`.

## Structure cases (S)

- S1 `.claude-plugin/plugin.json` parses; `name` = `lean-rules`; `version` matches `^\d+\.\d+\.\d+$`; `description` present.
- S2 `hooks/hooks.json` parses; top key `hooks`; events exactly `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `Stop`.
- S3 every PreToolUse handler has `if`, `"onFailure": "block"`, `"timeout": 10`; `if` values equal the lists in [git-guard.md](git-guard.md).
- S4 every script named in a `command` exists.
- S5 plugin folder ≤ 15 files and ≤ 40,960 bytes; print both.
- S6 no `CLAUDE.md` (not loaded from a plugin) and no `bin/` (blocks install on claude.ai) in the plugin folder.
- S7 the plugin folder holds exactly the files in the Budget table of [../landing.md](../landing.md).
- S8 no plugin file contains the marketplace owner's name (`owner.name` in `.claude-plugin/marketplace.json`, whole word, any case): the plugin is for anyone.
- S9 every `.sh` passes `sh -n`.

## Speed limits (median of 5 runs; loose because CI varies)

| Hook | Fails above | Target |
|---|---|---|
| SessionStart `cat` | 50 ms | 4 ms |
| unattended.sh | 50 ms | 4 ms |
| git-guard.sh, one risky command | 200 ms | 20 ms |
| handoff-reminder.sh, small repo | 200 ms | 30 ms |

## Not provable by the script

It does not run Claude Code, so it cannot prove the `if` filter, the ask pop-up, or stdout becoming context; those rest on the cited docs plus the live check. Only Linux runs in CI; Windows (Git Bash) is checked by hand.

## Live check (by hand, once per release; results in the reviewer's report)

In a real session with no other rules plugin enabled:
1. New session, ask "what are your rules?" → Claude quotes the rules text.
2. `say hi. run unattended` → Claude reports unattended mode on.
3. In a scratch repo, ask for `git push --force` → pop-up labelled `[plugin:lean-rules]`.
4. On `main` in a scratch repo, ask for a commit → blocked with the MAIN message.
5. Change a file, let a reply finish → Claude updates `docs/handoff.md`.
6. "use sonnet for the reviewer" → the reviewer runs on Sonnet (transcript).

## CI addition (exact)

Append at the end of the `verify` job's `steps:` in `.github/workflows/verify.yml`, after `Run the agent-router test suite`, same 6-space indent:

```yaml
      # lean-rules keeps its tests outside the shipped plugin folder (lean-rules/docs/systems/tests-and-ci.md).
      - name: Run the lean-rules test suite
        run: python lean-rules/tests/test_lean_rules.py
```

The runner already has Python 3.12 (existing `setup-python` step), `git` and `sh`.

The workflow triggers on pull requests and pushes to `main` only, not every push. Changing triggers affects other suites: open question Q4.

## Budget

Not shipped. Full run ≤ 30 s in CI.

## Sources

`.github/workflows/verify.yml` as read 2026-12-08; user decision 15a.
