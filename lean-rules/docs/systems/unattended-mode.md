# System: unattended-mode

Status: specified, not built (0%). Roadmap row: F2.

## In plain words

Normally (standard mode) Claude stops three times and waits for the user to approve before moving on.
In unattended mode Claude does not stop. It makes every design decision itself, writes each one down,
keeps going until the goal is done, and then gives a plain summary of what it did and what it decided
alone.

The user switches it on by starting or ending a prompt with the words **run unattended** (any mix of
capital and small letters). Example: "Run unattended: add a dark mode to the settings page." or "Add
a dark mode to the settings page. Run unattended."

It lasts until that prompt's goal is done. It does not switch off Claude Code's own permission pop-ups
and it does not switch off git-guard.

## Parts

1. The rules text says what unattended mode means (section "Unattended mode" in
   [../spec-rules-text.md](../spec-rules-text.md)).
2. A tiny hook spots the trigger words and tells Claude, in that moment, that the mode is on. This
   makes the switch reliable even late in a long session.

## Files

| File | Purpose | Size budget |
|---|---|---|
| `lean-rules/plugins/lean-rules/scripts/unattended.sh` | Spots the trigger words. POSIX `sh` | ≤ 900 bytes |
| `lean-rules/plugins/lean-rules/hooks/hooks.json` | The `UserPromptSubmit` entry below | shared file |

## hooks.json entry (exact)

```json
"UserPromptSubmit": [
  {
    "hooks": [
      {"type": "command", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/unattended.sh\"", "timeout": 5}
    ]
  }
]
```

No matcher: `UserPromptSubmit` has no matcher support for filtering by text, so the script runs on
every prompt and must be fast.

## Input

JSON on standard input with a `prompt` field holding the text the user sent (hooks docs,
"UserPromptSubmit input"). The hook also fires when a background subagent reports back, when a
scheduled task fires, or when another session sends a message (same section). Those texts do not
start or end with the trigger words, so the hook stays silent for them.

## Logic (exact)

1. Read all of standard input. Replace real newlines with spaces. Lower-case it (`tr '[:upper:]' '[:lower:]'`).
2. The prompt **starts** with the trigger if the text matches (extended regex, `grep -E`):

   ```
   "prompt"[[:space:]]*:[[:space:]]*"([[:space:]]|\\n|\\t|\\r)*run unattended
   ```

3. The prompt **ends** with the trigger if the text matches:

   ```
   run unattended[.!]*([[:space:]]|\\n|\\t|\\r)*"[[:space:]]*[,}]
   ```

   (`\\n` here is the two characters backslash and `n`, which is how JSON writes a line break inside
   the prompt.)
4. If either matches, print the ON message below to standard output and exit 0. Otherwise print
   nothing and exit 0.
5. Never exit with any other code. Never print JSON.

The script does not extract the prompt field first. Matching on the raw JSON keeps it to one `tr` and
one `grep`, and avoids a slow pattern on very long pasted prompts.

## Output (exact ON message)

Plain standard output from `UserPromptSubmit` is added to Claude's context next to the prompt; the user
does not see it (hooks docs, "UserPromptSubmit decision control"). Text, on one line:

```
lean-rules: unattended mode is ON for this prompt's goal, because the prompt starts or ends with "run unattended". The three approval stops are skipped. Every design decision is made without asking the user and is logged in docs/decisions-log.md with "Mode: unattended". Work continues until the goal is done. The run ends with a plain summary of the work and of every decision made without the user. Claude Code permission prompts and the git-guard still apply.
```

## When the mode ends

- When the goal of the prompt that switched it on is done, Claude writes the final summary and the
  mode ends. The next prompt is standard mode unless it also carries the trigger words.
- What happens if the user sends a new prompt **without** the trigger words while an unattended run is
  still going is not decided by the user's answers. See open question Q2. Until it is answered, the
  rules text says only "until that prompt's goal is done".

## What Claude must do in unattended mode (carried by the rules text)

- Skip the approval stops between Research, Documentation, Implementation and the reviewer's Final
  Pass/Fail. The agents still run in that order and still return to the Manager.
- Log each decision in `docs/decisions-log.md` using the entry format in
  [living-docs-skill.md](living-docs-skill.md), with `Mode: unattended` and `Decided by: the Manager`.
- Update `CHANGELOG.md` and `docs/handoff.md` as in standard mode.
- Finish with a plain summary, in this order: (1) what was done, (2) every decision made alone, each
  with a one-line reason and a link to its log entry, (3) what was not checked and why, (4) what the
  user should look at first.

## Edge cases

| Prompt | Result |
|---|---|
| `Run unattended: build X` | ON |
| `build X. RUN UNATTENDED!` | ON |
| `build X\n\nrun unattended` (line breaks before) | ON |
| `please run unattended and build X` | silent (not at the start) |
| `build X, and run unattended tests later` | silent (not at the end) |
| `"run unattended" build X` (quoted at start) | silent (starts with a quote character). Accepted gap |
| `/some-skill run unattended` | ON (it ends with the phrase) |
| `unattended` alone | silent: the trigger is the two words |
| Very long pasted prompt | still one `tr` and one `grep`; no slow pattern |

## How it is tested

In `lean-rules/tests/test_lean_rules.py`. Each case builds `{"prompt": "<text>", ...}` with Python's
`json.dumps` (so line breaks and quotes are escaped the real way), pipes it to `sh unattended.sh`,
and checks output and exit code.

- U1 `Run unattended: build X` → ON message, exit 0.
- U2 `build X. RUN UNATTENDED!` → ON.
- U3 `build X\n\nrun unattended\n` → ON.
- U4 `  run unattended build X` (leading spaces) → ON.
- U5 `please run unattended and build X` → empty output.
- U6 `build X, and run unattended tests later` → empty output.
- U7 `hello` → empty output.
- U8 prompt of 200,000 characters ending in `run unattended` → ON, in under 1 second.
- U9 the JSON has `"prompt"` followed by another field (`"session_title":"x"`) and the prompt ends with
  the phrase → ON.
- U10 output of U1 equals the exact ON message above, byte for byte.
- U11 speed: median of 5 runs on a short prompt ≤ 50 ms (target 4 ms; prototype 3 to 4 ms, research
  log C18).

## Size and speed budget

- Script ≤ 900 bytes. About 4 ms per prompt. 0 context on ordinary prompts; about 120 tokens on a
  trigger prompt.

## Sources

- Hooks reference, https://code.claude.com/docs/en/hooks, sections "UserPromptSubmit",
  "UserPromptSubmit input", "UserPromptSubmit decision control" (plain stdout is added as context;
  neither channel produces a visible transcript entry; default timeout 30 s), fetched 2026-12-08.
- The user's decision 4 (research log section F; gate page question 4).
