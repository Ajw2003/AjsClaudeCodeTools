# rules-injection (F1)

Status: built, 100% (roadmap.md, measured 2026-12-08).

At every session start Claude Code prints the rules file into Claude's context. No CLAUDE.md needs copying into projects.

## Files

- `lean-rules/plugins/lean-rules/rules/rules.md`: the approved text from [../spec-rules-text.md](../spec-rules-text.md), byte for byte; ≤ 3,700 bytes (D-LOOP-16; raised from 3,000 to 3,100 on 2026-12-08 for the git-guard "never ask" rule, then to 3,200 for the F11 sentence, then 3,600 for the D-LOOP-14 tester lines). After the merge with main the file is 3,249 bytes in git; about 3,600 is expected after the tester lines (hand count, to be measured). The 3,600 limit is a Documentation agent proposal - needs the user's approval.
- `hooks/hooks.json`:

```json
"SessionStart": [
  {"matcher": "startup|resume|clear|compact",
   "hooks": [{"type": "command", "command": "cat \"${CLAUDE_PLUGIN_ROOT}/rules/rules.md\"", "timeout": 5}]}
]
```

`fork` is omitted: a fork already holds the rules (D-DOC-3).

## Behaviour

- `cat` ignores stdin, prints the file, exits 0. Plain SessionStart stdout is added to Claude's context; the user sees nothing. Output cap 10,000 characters (then a 2,000-character preview); the file is far below.
- Subagents never get SessionStart output; each agent file carries its own rules ([agents.md](agents.md)).
- The docs advise factual wording (imperative text can trip prompt-injection defences). If seen in the live check, rewrite as factual statements (gate answer Q6 a).
- `rules.md` missing: `cat` exits 1 (non-blocking); session starts without rules; the transcript shows a hook error.
- Another plugin that injects rules or runs its own approval loop clashes; run one at a time.

## Tests

- R1 run the `command` via `sh -c` with `CLAUDE_PLUGIN_ROOT` set and `{}` on stdin: output equals `rules/rules.md`; exit 0.
- R2 `rules.md` ≤ 3,700 (D-LOOP-16) bytes (was 3,200).
- R3 contains every Test phrase in [../spec-rules-text.md](../spec-rules-text.md); `issue`, `machine`, `local path` absent. The list gained `Option 1 is always "Approve"` and `Hooks enforce the loop` (F11), then `tester: runs tests, builds and scripts` and `through lean-rules:tester` (D-LOOP-14).
- R4 no `CLAUDE_PLUGIN_ROOT` or marketplace owner's name (S8).
- R5 median of 5 runs ≤ 50 ms (target 4 ms).

Budget: ~750 tokens once per session. Source: https://code.claude.com/docs/en/hooks (SessionStart matchers; "Exit code 0"; 10,000-char cap; fetched 2026-12-08).
