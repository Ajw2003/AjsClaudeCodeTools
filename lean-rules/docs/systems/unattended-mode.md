# unattended-mode (F2)

Status: specified, 0%.

## Plain summary

Standard mode stops three times for the user's approval. Unattended mode does not stop: Claude makes every design decision itself, logs each one, works until the goal is done, then gives a plain summary of the work and of every decision it made alone.

Switch on: start or end a prompt with **run unattended** (any case). Examples: `Run unattended: add dark mode.` / `Add dark mode. Run unattended.` It lasts until that prompt's goal is done. Permission pop-ups and git-guard still apply.

Two parts: the rules text defines the mode; a tiny hook confirms the switch at the moment it happens.

## Files

- `lean-rules/plugins/lean-rules/scripts/unattended.sh` — POSIX `sh`. ≤ 900 bytes.
- `hooks/hooks.json`:

```json
"UserPromptSubmit": [
  {"hooks": [{"type": "command", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/unattended.sh\"", "timeout": 5}]}
]
```

Runs on every prompt (no text matcher exists), so it must be fast. It also fires for background-subagent reports, scheduled tasks and cross-session messages; those do not carry the phrase.

## Logic

1. Read stdin; `tr '\n' ' '`; `tr '[:upper:]' '[:lower:]'`.
2. Starts with trigger if `grep -E` matches:
   `"prompt"[[:space:]]*:[[:space:]]*"([[:space:]]|\\n|\\t|\\r)*run unattended`
3. Ends with trigger if it matches:
   `run unattended[.!]*([[:space:]]|\\n|\\t|\\r)*"[[:space:]]*[,}]`
   (`\\n` = backslash + `n`, JSON's line break.)
4. Match → print the ON message; else print nothing. Exit 0 always. Never JSON.

Raw-JSON matching (no field extraction) keeps it to one `tr` pair and one `grep`, with no slow pattern on huge pastes.

## ON message (exact, one line)

```
lean-rules: unattended mode is ON for this prompt's goal, because the prompt starts or ends with "run unattended". The three approval stops are skipped. Every design decision is made without asking the user and is logged in docs/decisions-log.md with "Mode: unattended". Work continues until the goal is done. The run ends with a plain summary of the work and of every decision made without the user. Claude Code permission prompts and the git-guard still apply.
```

Plain stdout from UserPromptSubmit goes into Claude's context next to the prompt; the user does not see it.

## Duties in the mode (from the rules text)

- Agents run in the normal order and still return to the Manager; no approval stops.
- Each decision → `docs/decisions-log.md`, `Mode: unattended`, `Decided by: the Manager` ([living-docs-skill.md](living-docs-skill.md)).
- CHANGELOG and handoff kept as in standard mode.
- Final summary, in order: what was done; each decision made alone with a one-line reason and link; what was not checked and why; what to look at first.
- A new prompt without the phrase during a run: undecided, open question Q2.

## Edge cases

| Prompt | Result |
|---|---|
| `please run unattended and build X` | silent (not at start) |
| `build X, and run unattended tests later` | silent (not at end) |
| `"run unattended" build X` | silent (starts with a quote); accepted |
| `/skill-name run unattended` | ON |
| `unattended` | silent |

## Tests

Input built with `json.dumps` so escapes are real.

- U1 `Run unattended: build X` → ON. U2 `build X. RUN UNATTENDED!` → ON. U3 `build X\n\nrun unattended\n` → ON. U4 `  run unattended build X` → ON.
- U5 `please run unattended and build X` → empty. U6 `build X, and run unattended tests later` → empty. U7 `hello` → empty.
- U8 200,000-char prompt ending in the phrase → ON in < 1 s.
- U9 `"prompt"` followed by `"session_title":"x"`, prompt ends with phrase → ON.
- U10 U1 output equals the ON message byte for byte. All exits 0.
- U11 median of 5 runs ≤ 50 ms (target 4 ms).

## Budget

≤ 900 bytes; ~4 ms per prompt; 0 tokens normally, ~120 on a trigger prompt.

## Sources

- https://code.claude.com/docs/en/hooks — "UserPromptSubmit", "UserPromptSubmit input", "UserPromptSubmit decision control" (fetched 2026-12-08).
- User decision 4 ([../decisions-log.md](../decisions-log.md)).
