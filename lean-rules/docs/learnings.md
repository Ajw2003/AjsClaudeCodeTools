# Learnings

General facts about Claude Code plugins that shape this design. Measured figures are from a 4-core Linux sandbox (source: `docs/research/2026-12-08-lean-plugin-research.md`, sections A.3, C, D); doc facts cite the page.

## 2026-12-08 - Process start-up dominates hook cost
- A hook that starts Python and imports ~0.9 MB of code costs 65–90 ms per call, even when it does nothing. Bare `python3 -c pass` costs 11–15 ms; a 10-line `python3 -I` guard 18–21 ms; `sh` running `cat` or one `grep` 3–4 ms.
- Changes: every lean-rules hook is POSIX `sh`; no Python at runtime.

## 2026-12-08 - The `if` field avoids spawning at all
- A PreToolUse handler with `if` (one permission rule, e.g. `Bash(git *)`) never starts when the command does not match. Best-effort: unsplittable commands still start it. One rule per handler. (https://code.claude.com/docs/en/hooks)
- Changes: git-guard costs 0 ms for ordinary commands.

## 2026-12-08 - Where hook output goes
- SessionStart and UserPromptSubmit plain stdout becomes Claude's context; `systemMessage` is shown to the user only. Output over 10,000 chars is cut to a 2,000-char preview. (hooks docs)
- A subagent gets its own prompt plus CLAUDE.md (not the parent conversation); SessionStart output is not passed to it (sub-agents docs; reported as tested in the research log, section B.3).
- UserPromptSubmit output is added on every prompt and accumulates; keep it silent unless needed.
- Changes: rules at session start only; agent files carry their own rules; the prompt hook prints only on a trigger.

## 2026-12-08 - Stop hooks can loop
- A Stop hook that keeps Claude going must check `stop_hook_active`; Claude Code caps 8 continued stops in a row. (hooks docs)
- Changes: the handoff reminder is a file-time check, silent when `stop_hook_active` is true.

## 2026-12-08 - Guards: strict and bypassable at once
- Pattern guards over shell text tend to be both too strict (false refusals) and easy to bypass (`bash -c`, `/bin/rm`, other languages). Permission-rule matching does not look inside those either. (permissions docs)
- Changes: git-guard asks rather than refuses (except commits on `main`), unwraps common wrappers, and lists its gaps openly.

## 2026-12-08 - What ships with a plugin
- Everything in the plugin folder downloads on every install, tests included. `${CLAUDE_PLUGIN_ROOT}` changes on update (no state there); a plugin `CLAUDE.md` is not loaded; a `bin/` folder blocks claude.ai install; names may not start `claude-`. (plugins-reference)
- Changes: tests live in `lean-rules/tests/`; no state is stored.

## 2026-12-08 - Instructions are not enforcement
- Rules text and output styles guide Claude but do not guarantee behaviour; only hooks enforce. (output-styles and hooks docs)
- Changes: approval stops and the decision log are instructions (user decision 6); only git safety is enforced.

## 2026-12-08 - Agent cost and models
- Skill and agent descriptions sit in context permanently; bodies load on use. Tool definitions add to each agent's start-up context, so short tool lists keep agents cheap. Per-start `model` overrides the agent file. (skills, sub-agents docs)
- Changes: short descriptions (≤ 250 chars), minimal tool lists, model override by chat.
