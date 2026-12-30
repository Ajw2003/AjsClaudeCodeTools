# unattended-mode (F2)

**Changed 2026-12-30 (D-MODE-1, 0.5.0, supersedes the trigger text below):** there is no phrase any more. On the first prompt of a session the loop gate tells the Manager to ask the mode question (here or away, loop or no loop); the user answers with 1-4 or their own words, and "away" turns unattended on for the session. The user changes it by saying so; the Manager asks again and only the named half changes. Agent hand-backs and notifications never set it. Until answered: attended. What unattended does is unchanged: both approval stops are skipped. Spec: [loop-enforcement.md](loop-enforcement.md), section "Change set 2026-12-30 (D-MODE-1)"; design: ../../../docs/design/2026-12-18-lean-rules-session-mode-question-design.md.

Status (2026-12-30): rebuilt as the session mode question, 33% (roadmap.md F2). History below: built, 100% (measured 2026-12-08), with `scripts/unattended.sh`, which D-MODE-1 removed. **Changed 2026-12-13 (D-LOOP-18):** the trigger is now `unattended on` anywhere in a message, it lasts for the session (state in loop-gate's per-session file), `unattended off` ends it, and `run unattended` does nothing. It skips the two remaining stops (design, end). Current text: `scripts/unattended.sh`, rules.md "Unattended mode", tests U1-U13, E104, E105, E358-E362. The trigger details below describe the old version.

Standard mode stops three times for approval. Unattended mode does not: Claude decides, logs each decision, works until the goal is done, then summarises the work and every decision it made alone. Switch on by starting or ending a prompt with `run unattended` (any case): `Run unattended: add dark mode.` / `Add dark mode. Run unattended.` It lasts until that prompt's goal is done. Permission pop-ups and git-guard still apply. The rules text defines the mode; a tiny hook confirms the switch.

## Files

- `lean-rules/plugins/lean-rules/scripts/unattended.sh`: POSIX `sh`; ≤ 900 bytes.
- `hooks/hooks.json`:

```json
"UserPromptSubmit": [
  {"hooks": [{"type": "command", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/unattended.sh\"", "timeout": 5}]}
]
```

It runs on every prompt (no text matcher exists), also for background-subagent reports, scheduled tasks and cross-session messages (those lack the phrase), so it must be fast.

## Logic

1. Read stdin; `tr '\n' ' '`; `tr '[:upper:]' '[:lower:]'`.
2. Starts with trigger if `grep -E` matches: `"prompt"[[:space:]]*:[[:space:]]*"([[:space:]]|\\n|\\t|\\r)*run unattended`
3. Ends with trigger if it matches: `run unattended[.!]*([[:space:]]|\\n|\\t|\\r)*"[[:space:]]*[,}]` (`\\n` = backslash + `n`, JSON's line break).
4. Match → print the ON message; else nothing. Exit 0 always. Never JSON.

Matching raw JSON (no field extraction) keeps it to one `tr` pair and one `grep`.

## ON message (exact, one line)

```
lean-rules: unattended mode is ON for this prompt's goal, because the prompt starts or ends with "run unattended". The three approval stops are skipped. Every design decision is made without asking the user and is logged in docs/decisions-log.md with "Mode: unattended". Work continues until the goal is done. The run ends with a plain summary of the work and of every decision made without the user. Claude Code permission prompts and the git-guard still apply.
```

UserPromptSubmit stdout goes into Claude's context beside the prompt; the user does not see it.

## Duties in the mode

- Agents run in the normal order and return to the Manager; no approval stops.
- Each decision goes to `docs/decisions-log.md` with `Mode: unattended`, `Decided by: the Manager`. CHANGELOG and handoff as in standard mode.
- Final summary, in order: what was done; each decision made alone with a one-line reason and link; what was not checked and why; what to look at first.
- Loop gate (F11, [loop-enforcement.md](loop-enforcement.md)): the gate stays on in this mode; stages advance when each agent returns, and the unattended flag ends when the reviewer returns without `FINAL: FAIL`. The Manager may spawn `lean-rules:tester` at every stage in this mode too, and the project-code rule (the Manager may not run scripts, tests or builds itself) stays on (D-LOOP-14).
- A new prompt without the phrase during a run is extra instructions; the mode continues until the original goal is done (gate answer Q2 a).

## Edge cases

Silent: `please run unattended and build X` (not at start); `build X, and run unattended tests later` (not at end); `"run unattended" build X` (starts with a quote; accepted); `unattended`. ON: `/skill-name run unattended`.

## Tests

Input built with `json.dumps` so escapes are real.

- U1 `Run unattended: build X`, U2 `build X. RUN UNATTENDED!`, U3 `build X\n\nrun unattended\n`, U4 `  run unattended build X`: ON.
- U5 `please run unattended and build X`, U6 `build X, and run unattended tests later`, U7 `hello`: empty.
- U8 200,000-char prompt ending in the phrase: ON in < 1 s.
- U9 `"prompt"` followed by `"session_title":"x"`, prompt ends with phrase: ON.
- U10 U1 output equals the ON message byte for byte. All exits 0.
- U11 median of 5 runs ≤ 50 ms (target 4 ms).

Budget: ≤ 900 bytes; ~4 ms per prompt; ~120 tokens on a trigger prompt, else 0. Sources: https://code.claude.com/docs/en/hooks ("UserPromptSubmit" input and decision control; fetched 2026-12-08); decision 4.
