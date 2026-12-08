# System: rules-injection

Status: specified, not built (0%). Roadmap row: F1.

## In plain words

At the start of every session, Claude Code reads the plugin's rules file and puts it into Claude's
context, as if the user had typed it. "Context" means the text Claude can see while it works. This is
how every rule reaches Claude without a CLAUDE.md file copied into each project.

## Files

| File | Purpose | Size budget |
|---|---|---|
| `lean-rules/plugins/lean-rules/rules/rules.md` | The rules text, exactly as in [../spec-rules-text.md](../spec-rules-text.md) once the user approves it | ≤ 3,000 bytes |
| `lean-rules/plugins/lean-rules/hooks/hooks.json` | The `SessionStart` entry below | shared file |

## hooks.json entry (exact)

```json
"SessionStart": [
  {
    "matcher": "startup|resume|clear|compact",
    "hooks": [
      {"type": "command", "command": "cat \"${CLAUDE_PLUGIN_ROOT}/rules/rules.md\"", "timeout": 5}
    ]
  }
]
```

- `startup`: a new session. `resume`: an old session reopened. `clear`: after `/clear`. `compact`:
  after the conversation was shortened. `fork` is left out because a forked conversation already holds
  the rules (Documentation agent proposal D-DOC-3).
- No script, no Python: just `cat`. On Windows the hook runs in Git Bash, which has `cat`.

## Input and output

- Input: Claude Code sends JSON on standard input. `cat` ignores it (it reads the file named).
- Output: the file's text on standard output, exit code 0. The hooks docs say plain standard output
  from `SessionStart` "is added as context that Claude can see" (hooks docs, "Exit code 0").
- The user sees nothing in the chat. That is expected.
- Claude Code caps one hook's output at 10,000 characters; past that it saves the text to a file and
  shows a 2,000-character preview (research log C.2). The rules file is under a third of that cap.

## What does not get the rules

- **Subagents** (the five agents) do not receive `SessionStart` output; this was tested in the old
  plugin (research log B.3, citing `docs/measuring-footprint.md`). So each agent file carries the rules
  it needs in its own text ([agents.md](agents.md)).

## Rules text writing style

The hooks docs advise writing hook context "as factual statements", because system-style commands
"can trigger Claude's prompt-injection defenses" (research log C.2). The rules text is written as a
short, numbered set of rules with a heading that names the plugin, so Claude can see where it came
from. If testing shows Claude treats it as suspicious, the fallback is to rephrase each rule as a
statement ("The user wants...") — see open question Q6.

## Edge cases

| Case | Result |
|---|---|
| `rules.md` missing (broken install) | `cat` exits 1. The hooks docs call that a non-blocking error; the session starts without rules and the transcript shows a hook error notice |
| Both house-rules and lean-rules switched on | Both rule sets load and clash. The landing doc says to switch house-rules off first |
| Very old Claude Code without plugin hooks | Out of scope |

## How it is tested

In `lean-rules/tests/test_lean_rules.py`:

- R1: run the exact `command` string from `hooks.json` through `sh -c`, with `CLAUDE_PLUGIN_ROOT` set
  to the plugin folder and `{}` on standard input. Output must equal the bytes of `rules/rules.md`;
  exit code 0.
- R2: `rules/rules.md` is ≤ 3,000 bytes.
- R3: `rules/rules.md` contains every phrase in the "Test phrase" column of the tables in
  [../spec-rules-text.md](../spec-rules-text.md), except the D7a "Drop" row, whose words `issue`,
  `machine` and `local path` must be absent.
- R4: `rules/rules.md` does not contain `CLAUDE_PLUGIN_ROOT`, `house-rules`, or the marketplace owner's name
  (same check as S8 in [tests-and-ci.md](tests-and-ci.md)).
- R5: speed, median of 5 runs ≤ 50 ms (target 4 ms; research prototype measured 3 to 4 ms, research
  log C18).

## Size and speed budget

- About 750 tokens added once per session (2,995 bytes ÷ 4).
- About 4 ms at session start.
