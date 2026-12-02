# Per-task design loop off

**Owns:** turning the design loop off for one message only, by typing "design loop off" inside a task
message. Status: design approved 2026-11-30 as "Design approved: per-task design loop off 1A 2A 3A" (see
`docs/6-decisions/Decisions.md`); built 2026-12-01. Issue #656, steps #657 to #661. Design page:
`docs/plans/2026-11-30-per-task-design-loop.html`. Sits beside the repo-wide switch described in
[speed-switches.md](speed-switches.md).

> **Partly superseded 2026-12-02:** the phrase shapes (start or end of a line) and the message-only choice are replaced by one fixed phrase per span; see [switch-scopes.md](switch-scopes.md) and the dated entry in `docs/6-decisions/Decisions.md`.
>
> What is retired: the position rules (`_ONCE_START_RE`, `_ONCE_END_RE`, "a sentence on its own is repo-wide") and the message-only choice.
> What is kept: the once marker `house-rules-once-<session id>.json`, `once_clear` before `apply_switches()`, the filters (question, quote, relayed message, cancelling word) and the lock sentence.
> The this-turn phrase is now exactly `design loop off this turn`. The other spans are `design loop off this session`, `this folder`, `this repo` and `everywhere`.
> A session is saved in `house-rules-session-<session id>.json`, a folder in `.claude/house-rules-mode-folder.json`.
> The narrowest scope wins, `design loop on <scope>` undoes it, and a bare `design loop off` saves nothing.
> Known limits: K1 (session id for helpers and resumed sessions is unproved) and K2 (a shell write that splits a file name is not caught).
> The table below describes the 2026-12-01 build, not today's phrases.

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
  `design_loop.py`, `writing.py` or `delegation.py` is edited. One exception, found in the plan review: the lock's
  refusal text for aj (`design_loop.py`, the attended refusal) gains the exact phrase to type, a one-string edit.
- **The marker.** One small file in the Claude config folder (`house-rules-once-<session id>.json`), written by the
  prompt hook from aj's own words. Any later prompt that passes the relayed-message test as aj's own clears it first,
  then writes a new one if that prompt holds the phrase. A pasted or relayed message does not clear it.
- **Clearing happens at hook start (plan review, 2026-11-30).** `hook.py` runs `apply_switches()` before any prompt hook,
  and that function never switches a group back on, so clearing the marker later would leave the loop off for the very
  message that should turn it on. The clear therefore runs before `apply_switches()`, only on a prompt that is aj's own.
- **One reader, three callers.** `_mode_typed` takes the payload (it has the session id), so `apply_switches`,
  `_mode_state` and the note builder all see the marker.
- **Protection.** The file-write guard (`switch_file_refusal`) refuses tool writes to any file matching
  `house-rules-once-*`, in its Write and shell branches. Session start deletes markers older than a day. A resumed
  session keeps its id, so its marker still applies.
- **As built (2026-12-01).** The clear is `once_clear` in `hook.py` main (line 495), before `apply_switches()`;
  `_once_sweep` runs first in `event_inject` at every SessionStart; the lock refusal sentence is in `_lock_text`.
  Not verified live: whether a helper's tool calls carry the same session id (ledger entry K1,
  `docs/qa/per-task-design-loop-off/ledger.md`).
- **The note and the refusal.** `_mode_where` gains a "for this message" case so the standing note says where the off came
  from. The design-loop lock's refusal names the exact phrase to type.

## Known limits

- A fix that takes two messages needs the phrase twice (pick 1A). A "for this session" form was offered and not chosen then; it was added on 2026-12-02 as `design loop off this session`.
- The prompt hook's payload has no model or message count, so expiry rests on the next prompt clearing the marker, not on
  a transcript count. Whether a helper's tool calls carry the same session id cannot be proved with made-up payloads; step 1
  (#657) logs it live in a real session. If the ids differ, the off does not reach helpers' edits and the design is revisited.
- A question is detected on the whole line before the message is split into sentences, so "Should I fix X, design loop off?"
  does nothing (the splitter would otherwise drop the question mark).
- Step 4's cleanup cases run under a temporary Claude config folder, never the real one.
