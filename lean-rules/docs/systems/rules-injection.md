# rules-injection (F1)

Status: specified, 0%.

## Plain summary

At every session start Claude Code prints the rules file into Claude's context ("context" = the text Claude sees while working). No CLAUDE.md needs copying into projects.

## Files

- `lean-rules/plugins/lean-rules/rules/rules.md` — the approved text from [../spec-rules-text.md](../spec-rules-text.md), byte for byte. ≤ 3,000 bytes.
- `hooks/hooks.json` — entry below.

## hooks.json

```json
"SessionStart": [
  {"matcher": "startup|resume|clear|compact",
   "hooks": [{"type": "command", "command": "cat \"${CLAUDE_PLUGIN_ROOT}/rules/rules.md\"", "timeout": 5}]}
]
```

`fork` is omitted: a fork already holds the rules (proposal D-DOC-3).

## Behaviour

- `cat` ignores stdin; prints the file; exit 0. Plain stdout from SessionStart is added to Claude's context. The user sees nothing.
- Hook output is capped at 10,000 characters (then saved to a file with a 2,000-character preview); the file is far below.
- Subagents never receive SessionStart output, so each agent file carries its own rules ([agents.md](agents.md)).
- The docs advise factual wording, as imperative system-style text can trip prompt-injection defences. Fallback if that happens: open question Q6.

## Edge cases

- `rules.md` missing: `cat` exits 1 = non-blocking error; session starts without rules; transcript shows a hook error.
- Another plugin that also injects rules or runs its own approval loop: the two clash. Run one at a time.

## Tests

- R1: run the `command` string via `sh -c` with `CLAUDE_PLUGIN_ROOT` set and `{}` on stdin → output equals `rules/rules.md`; exit 0.
- R2: `rules.md` ≤ 3,000 bytes.
- R3: contains every "Test phrase" in [../spec-rules-text.md](../spec-rules-text.md); the words `issue`, `machine`, `local path` are absent.
- R4: does not contain `CLAUDE_PLUGIN_ROOT` or the marketplace owner's name (check S8).
- R5: median of 5 runs ≤ 50 ms (target 4 ms).

## Budget

~750 tokens once per session; ~4 ms.

## Sources (fetched 2026-12-08)

https://code.claude.com/docs/en/hooks — SessionStart matchers; "Exit code 0" (plain stdout becomes context for SessionStart/UserPromptSubmit); 10,000-char cap; factual-wording advice.
