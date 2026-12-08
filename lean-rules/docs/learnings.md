# Learnings

General Claude Code plugin facts behind this design. Figures: 4-core Linux sandbox (`docs/research/2026-12-08-lean-plugin-research.md`, A.3, C, D); doc facts cite the page.

## 2026-12-08 - Process start-up dominates hook cost
- A hook starting Python and importing ~0.9 MB costs 65-90 ms even idle; `python3 -c pass` 11-15 ms; a 10-line `python3 -I` guard 18-21 ms; `sh` with `cat` or one `grep` 3-4 ms.
- Changes: every hook is POSIX `sh`; no Python at runtime.

## 2026-12-08 - The `if` field avoids spawning
- A PreToolUse handler with `if` (one permission rule, e.g. `Bash(git *)`) never starts on a non-match; best-effort (unsplittable commands still start it). https://code.claude.com/docs/en/hooks
- Changes: git-guard costs 0 ms for ordinary commands.

## 2026-12-08 - Where hook output goes
- SessionStart and UserPromptSubmit plain stdout becomes Claude's context; `systemMessage` shows to the user only; over 10,000 chars is cut to a 2,000-char preview. Subagents get their own prompt plus CLAUDE.md, not the parent conversation or SessionStart output (sub-agents docs; research B.3). UserPromptSubmit output accumulates every prompt.
- Changes: rules at session start only; agent files carry their own rules; the prompt hook prints only on a trigger.

## 2026-12-08 - Stop hooks can loop
- A Stop hook that keeps Claude going must check `stop_hook_active`; 8 continued stops max. (hooks docs)
- Changes: handoff reminder silent when `stop_hook_active` is true.

## 2026-12-08 - Guards are strict and bypassable at once
- Pattern guards over shell text refuse too much yet miss `bash -c`, `/bin/rm`, other languages; permission-rule matching misses these too. (permissions docs)
- Changes: git-guard asks (except commits on `main`), unwraps common wrappers, lists its gaps.

## 2026-12-08 - What ships with a plugin
- The whole plugin folder downloads on install, tests included. `${CLAUDE_PLUGIN_ROOT}` changes on update (no state there); plugin `CLAUDE.md` is not loaded; `bin/` blocks claude.ai install; names may not start `claude-`. (plugins-reference)
- Changes: tests in `lean-rules/tests/`; no stored state.

## 2026-12-08 - Instructions are not enforcement
- Rules text and output styles guide; only hooks enforce. (output-styles, hooks docs)
- Changes: approval stops and the decision log are instructions (decision 6); only git safety is enforced.

## 2026-12-08 - Agent cost and models
- Skill and agent descriptions stay in context; bodies load on use; tool definitions add to each agent's start-up; per-start `model` overrides the file. (skills, sub-agents docs)
- Changes: descriptions ≤ 250 chars, minimal tool lists, model override by chat.

## 2026-12-08 - `if` does not see redirects
- A PreToolUse `Bash(*>*)` handler did not start for `echo x > notes.txt` in a real session (`claude -p`, versions 2.1.339); it did start for a command whose other part matched `Bash(git *)`. Redirects appear to be left out of the text `if` matches on.
- Measured in live check 7: the `if` field does not match plain redirects. Changes: git-guard runs on every Bash and PowerShell call, no `if` (~14 ms each).

## 2026-12-08 - POSIX `sh` code size
- A guard doing the full spec in `sh` needed one-space indentation, a per-argument `sub:arg` `case` and shared helpers to fit 8,000 bytes (first draft 9,035).
- Changes: dense style in `git-guard.sh`; any addition must cut elsewhere.
- Reviewer, 2026-12-08, reproduced with controls that fire: git-guard says nothing for `rm "my notes.txt"` (words split before quotes are stripped, git-guard.sh:123-124), for `cd ../r && git commit` on main from outside the repo (the folder used is always the hook's `cwd`, :67), and for `sh -c "git status; git reset --hard"` (closing quote stays on the last word, :81, :124). Not in Known gaps. A fix needs a spec change and bytes: the script is 7,997 of 8,000.
