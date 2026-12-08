# System: tests-and-ci

Status: specified, not built (0%). Roadmap row: F9.

## In plain words

One test script proves the plugin does what these docs say. It lives outside the plugin folder, so it
is never installed on anyone's machine. GitHub runs it automatically ("CI", continuous integration)
using the repo's existing workflow file.

## Files

| File | Purpose |
|---|---|
| `lean-rules/tests/test_lean_rules.py` | The test script. Python 3 standard library only. Not shipped |
| `.github/workflows/verify.yml` | Existing workflow; one step added (below) |

## How the script works (exact)

- Run from the repo root: `python lean-rules/tests/test_lean_rules.py`.
- Finds the plugin at `lean-rules/plugins/lean-rules/` relative to the repo root (the script's own
  folder's parent's parent).
- Runs every case listed in the system docs, in this order: structure (S), rules-injection (R),
  unattended-mode (U), git-guard (G), handoff-reminder (H), agents (A), living-docs (L),
  coding-standards (C), visual-check (V), marketplace (M).
- Prints one line per case: `PASS <id> <short name>` or `FAIL <id> <short name>: <what was expected> /
  <what happened>`.
- Prints the measured speeds: `SPEED <hook> median <n> ms (limit <m> ms)`.
- Last line: `RESULT: PASS (<n> cases)` or `RESULT: FAIL (<k> of <n> failed)`. Exit code 0 on PASS, 1 on
  FAIL. Never silent.
- Hooks are run as `sh <script>` with the JSON piped on standard input and `CLAUDE_PLUGIN_ROOT` set to
  the plugin folder.
- Temporary git repos are made under Python's `tempfile.mkdtemp()` and removed at the end with
  `shutil.rmtree`. Each repo sets `user.name` `test` and `user.email` `test@example.com` locally, and
  creates its first branch with `git init -b main` (or `-b feature` as the case needs).
- File modification times are set with `os.utime` where a case depends on "newer than".

## Structure cases (S)

- S1: `.claude-plugin/plugin.json` parses as JSON; `name` is `lean-rules`; `version` matches
  `^\d+\.\d+\.\d+$`; `description` present.
- S2: `hooks/hooks.json` parses; top-level key `hooks`; events exactly `SessionStart`,
  `UserPromptSubmit`, `PreToolUse`, `Stop`.
- S3: every `PreToolUse` handler has an `if` value, `"onFailure": "block"` and `"timeout": 10`; the
  set of `if` values equals the lists in [git-guard.md](git-guard.md).
- S4: every script path named in a `command` exists.
- S5: the plugin folder holds ≤ 15 files and ≤ 40,960 bytes in total (`os.walk`, sum of file sizes).
  Print both numbers.
- S6: no `CLAUDE.md` and no `bin/` folder inside the plugin folder (a plugin `CLAUDE.md` is not loaded;
  a `bin/` folder blocks install on claude.ai, research log C.1).
- S7: every file listed in the Budget table of [../landing.md](../landing.md) exists, and no other file.
- S8: no file in the plugin folder contains `HOUSE_RULES`, `house-rules`, or the marketplace owner's
  name (read from `owner.name` in `.claude-plugin/marketplace.json`, matched as a whole word, any case).
  The plugin is for anyone, so no one person is named.
- S9: every `.sh` file passes `sh -n` (syntax check).

## Marketplace cases (M)

See [marketplace-listing.md](marketplace-listing.md): M1 to M3.

## Speed cases

Each hook's speed is the median of 5 runs. Limits are loose because CI machines vary; the targets in
each system doc are what the landing doc reports.

| Hook | Test fails above | Target |
|---|---|---|
| SessionStart `cat` | 50 ms | 4 ms |
| unattended.sh | 50 ms | 4 ms |
| git-guard.sh (one risky command) | 200 ms | 20 ms |
| handoff-reminder.sh (small repo) | 200 ms | 30 ms |

## What the tests cannot prove (say so)

- They do not run Claude Code itself. They cannot prove Claude Code honours the `if` filter, shows the
  "ask" pop-up, or adds stdout to context. Those facts come from the docs (cited in each system doc)
  and are checked once by hand in the "Live check" below.
- Only Linux (the CI runner) is tested automatically. Windows with Git Bash is checked by hand.

## Live check (by hand, once per release)

Done by the Manager in a real session with house-rules switched off. Each result goes in the
reviewer's report:

1. New session: ask "what are your rules?" — Claude quotes the lean-rules text.
2. Prompt "say hi. run unattended" — Claude says unattended mode is on.
3. Ask Claude to run `git push --force` in a scratch repo — the pop-up appears, labelled
   `[plugin:lean-rules]`.
4. On `main` in a scratch repo, ask Claude to commit — blocked with the MAIN message.
5. Change a file, let Claude finish a reply — Claude then updates `docs/handoff.md`.
6. Ask for the reviewer with "use sonnet for the reviewer" — the agent runs on Sonnet (check
   `/agents` or the transcript).

## CI addition (exact)

Append this step at the end of the `steps:` list of the `verify` job in
`.github/workflows/verify.yml`, after the step named `Run the agent-router test suite`, with the same
6-space indentation as the other steps:

```yaml
      # lean-rules keeps its tests outside the shipped plugin folder, so installs never download them
      # (lean-rules/docs/systems/tests-and-ci.md).
      - name: Run the lean-rules test suite
        run: python lean-rules/tests/test_lean_rules.py
```

The runner (`ubuntu-latest`, Python 3.12 from the existing `setup-python` step) already has `git` and
`sh`. No other change to the workflow.

Note: the workflow runs on pull requests and on pushes to `main` only, not on pushes to other
branches. The user asked for "run on every push". Changing the trigger affects the other test suites
too, so it is open question Q4.

## Size and speed budget

- Not shipped, so no install cost. Whole run target ≤ 30 seconds on the CI runner.

## Sources

- `.github/workflows/verify.yml` (read in this session: triggers `push: branches: [main]`,
  `pull_request`, `workflow_dispatch`; last step `Run the agent-router test suite`).
- The user's decision 15a (research log F).
