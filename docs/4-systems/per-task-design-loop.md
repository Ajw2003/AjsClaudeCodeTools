# Per-task design loop off

**Owns:** turning the design loop off for one message only, by typing "design loop off" inside a task
message. Status: design approved 2026-11-30 as "Design approved: per-task design loop off 1A 2A 3A" (see
`docs/6-decisions/Decisions.md`); not built yet. Issue #656, steps #657 to #661. Design page:
`docs/plans/2026-11-30-per-task-design-loop.html`. Sits beside the repo-wide switch described in
[speed-switches.md](speed-switches.md).

## What it does

| You type | What happens |
|---|---|
| `Fix the typo in the README, design loop off` | The loop is off for this message only; your next message turns it back on. |
| `design loop off: fix the typo` | The same. |
| `design loop off` as a whole sentence or line | The repo-wide switch, saved in the folder's typed switch file, exactly as today. |
| A question, a quoted line, a pasted or relayed message, or a cancelling word before the phrase (don't, not, never, no) | Nothing. |

Per-message works for off only; there is no per-message "on". "skip design" is unchanged (one code edit).

## How it works

- **One more switch layer.** `core.py` already sets the design group's two values (the loop and issue switches) before
  each hook call from the typed files (`_mode_typed`, `apply_switches`). The marker is read there as a layer
  above the folder file: this message, then this folder, then everywhere, then settings, then on. No check in
  `design_loop.py`, `writing.py` or `delegation.py` is edited.
- **The marker.** One small file in the Claude config folder (`house-rules-once-<session id>.json`), written by the
  prompt hook from aj's own words. Any later prompt that passes the relayed-message test as aj's own clears it first,
  then writes a new one if that prompt holds the phrase. A pasted or relayed message does not clear it.
- **Protection.** The file-write guard (`switch_file_refusal`) refuses tool writes to any file matching
  `house-rules-once-*`, in its Write and shell branches. Session start deletes markers older than a day. A resumed
  session keeps its id, so its marker still applies.
- **The note and the refusal.** `_mode_where` gains a "for this message" case so the standing note says where the off came
  from. The design-loop lock's refusal names the exact phrase to type.

## Known limits

- A fix that takes two messages needs the phrase twice (pick 1A). A "for this session" form was offered and not chosen.
- The prompt hook's payload has no model or message count, so expiry rests on the next prompt clearing the marker, not on
  a transcript count. Whether a helper's tool calls carry the same session id is tested in step 1 (#657).
