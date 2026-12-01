# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|
| K1 | 1 | Step 1 ships without the live check that a helper's tool calls carry the main session id | a helper's hook payload has the same session_id as the main session, with agent_id added (docs/4-systems/rerun-limit.md says the subagent payload carries agent_id; same-session id is inferred, not seen) | no tool shows a helper's raw hook payload, and the hook log holds no session ids, so it cannot be observed from here | if a helper's id differs, the off does not reach helper edits: key the marker by the parent session or read agent payloads' parent id, and revisit the design |
| K2 | 3 | The marker guard refuses a shell write that names the file plainly, and does not catch a name split across quotes or built from a variable | this matches the existing guard on the repo-wide switch file, which has the same blind spot (the reviewer checked it); a marker forged that way carries no prompt id and is deleted at aj's very next message, so it can hold the loop off for one message only | closing it needs a different kind of guard (parsing shell), which is a larger change than this feature and applies to the existing switch file too | extend switch_file_refusal to refuse any shell write whose resolved target is in the config folder, for both files |

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
