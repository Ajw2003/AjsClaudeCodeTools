# unattended-mode (F2)

Status: built (0.4.0, D-LOOP-18). The wider wordings below (D-PHRASE-1, 0.5.0) are specified, not built.

Standard mode stops for approval of the design and at the end. Unattended mode does not: Claude decides, logs each decision, works until the goal is done, then summarises the work and every decision it made alone. The user switches it on and off by typing a phrase; it lasts for the session. Permission pop-ups and git-guard still apply.

## Phrases (0.5.0)

- On: `unattended on`, `unattended mode on`, `turn on unattended mode`, `turn unattended mode on`.
- Off: `unattended off`, `unattended mode off`, `turn off unattended mode`, `turn unattended mode off`. Off wins if both are present.
- Any case. Only at the start or end of a message. Never from text the user did not type.
- Exact matching rules: [loop-enforcement.md](loop-enforcement.md), "Change set 2026-12-14", sections 2 and 3.
- 0.4.0, as built today: `unattended on` or `unattended off` anywhere in the message.

## Files

Under `lean-rules/plugins/lean-rules/`:
- `scripts/unattended.sh`: POSIX `sh`; prints the ON or OFF message. From 0.5.0 it sources `scripts/phrases-loop-gate.sh` and prints according to its second word (`on`, `off`; anything else, or `ignore`: nothing). Exit 0 always. Never JSON.
- `hooks/hooks.json`, event `UserPromptSubmit`, first command: `sh "${CLAUDE_PLUGIN_ROOT}/scripts/unattended.sh"`, timeout 5. It runs on every prompt, also for background-agent reports, scheduled tasks and cross-session messages (https://code.claude.com/docs/en/hooks, UserPromptSubmit, fetched 2026-12-14), so it must be fast.

The state itself is kept by `loop-gate.sh` (state field 3).

## Messages (exact, one line each; unchanged in 0.5.0)

ON:
```
lean-rules: unattended mode is ON for this session, until the user types "unattended off". The two approval stops (the design and the end of the loop) are skipped. Brainstorming runs with no questions to the user. Every decision made without the user is logged in docs/decisions-log.md with "Mode: unattended". Each goal ends with a plain summary of the work and of every decision made without the user. Claude Code permission prompts and the git-guard still apply.
```

OFF:
```
lean-rules: unattended mode is OFF for this session. The two approval stops are back: the user approves the design and the end of the loop.
```

UserPromptSubmit stdout goes into Claude's context beside the prompt; the user does not see it.

## Duties in the mode

- Agents run in the normal order and return to the Manager; no approval stops.
- Brainstorming runs with no questions to the user: the Manager picks the approach, logs every choice, and the gate moves on when the design doc is saved ([brainstorming](brainstorming.md)).
- Each decision goes to `docs/decisions-log.md` with `Mode: unattended`, `Decided by: the Manager`. CHANGELOG and handoff as in standard mode.
- Final summary, in order: what was done; each decision made alone with a one-line reason and link; what was not checked and why; what to look at first.
- The loop gate stays on: the Manager still may not read source or run project code; it spawns `lean-rules:tester` (D-LOOP-14).

## Tests

Cases U1-U14 in `lean-rules/tests/test_lean_rules.py`; the 0.5.0 changes are in loop-enforcement.md, "Change set 2026-12-14", section 9. Speed (U11): median of 5 runs within the limit of section 8 there.
