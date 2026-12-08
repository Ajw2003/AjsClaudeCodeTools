# handoff-reminder (F4)

Status: specified, 0%.

## Plain summary

`docs/handoff.md` says where work stands and the next step, so a new session or another account can resume after a usage limit. When Claude finishes a reply, a tiny check asks: did files change since the handoff was last updated? If yes, Claude is reminded to update it. If no, silence. At most once per reply, so it cannot loop.

## Files

- `lean-rules/plugins/lean-rules/scripts/handoff-reminder.sh` — POSIX `sh`. ≤ 1,800 bytes.
- `hooks/hooks.json`:

```json
"Stop": [
  {"hooks": [{"type": "command", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/handoff-reminder.sh\"", "timeout": 5}]}
]
```

Stop runs when the main agent finishes a reply; not for subagents, not on user interrupt.

## Logic

1. Stdin matches `"stop_hook_active"[[:space:]]*:[[:space:]]*true` → exit silently (loop guard).
2. Read `cwd` with git-guard's JSON reader; `cd` fails → exit silently.
3. `top=$(git rev-parse --show-toplevel 2>/dev/null)` fails → exit silently. `cd "$top"`; `H=docs/handoff.md`.
4. Changed paths = `git ls-files -m -o --exclude-standard` + `git diff --cached --name-only`, minus `docs/handoff.md`, keeping only paths that exist (a deletion never causes a permanent reminder).
5. `H` missing: list non-empty → CREATE; else silent.
6. `H` out of date if:
   (a) any listed path is newer (`[ "$p" -nt "$H" ]`, stop at first), or
   (b) `git diff --quiet HEAD -- "$H"` succeeds and `last=$(git log -1 --format=%H -- "$H")` is non-empty and `git rev-list --count "$last"..HEAD` > 0.
7. Out of date → UPDATE; else silent. Exit 0 always.

## Output (one JSON line)

UPDATE:
```json
{"hookSpecificOutput":{"hookEventName":"Stop","additionalContext":"lean-rules: files changed since docs/handoff.md was last updated. Update docs/handoff.md now, using the sections in the lean-rules:living-docs skill, so another session or account can resume. If nothing worth handing over changed, update only its Last updated line."}}
```
CREATE:
```json
{"hookSpecificOutput":{"hookEventName":"Stop","additionalContext":"lean-rules: this project has changed files but no docs/handoff.md. Create it now, using the sections in the lean-rules:living-docs skill, so another session or account can resume."}}
```

Stop `additionalContext` = non-error feedback; Claude continues and acts; the transcript shows `Stop hook says: …`. Chosen over `"decision":"block"` (error framing) — proposal D-DOC-6.

## No loop, no nag

- Same reply: the follow-up Stop has `stop_hook_active: true` → silent. Claude Code also caps 8 continued stops in a row.
- Later replies: once updated, the handoff is newer than all changes → silent until something changes.
- Unverified: that `stop_hook_active` is true after an `additionalContext` continuation (docs: true "when Claude Code is already continuing as a result of a stop hook"). Fallback: output `{"decision":"block","reason":"<same text>"}`.

## Edge cases

| Case | Result |
|---|---|
| not a git repo | silent |
| clean repo, no handoff | silent |
| changes, no handoff | CREATE |
| handoff newer than every change | silent |
| code changed after handoff | UPDATE |
| handoff + code committed together, nothing since | silent |
| later commit touches only code | UPDATE |
| commits pulled from others | UPDATE (handoff should mention them) |
| only a deletion | silent |
| project docs in a monorepo subfolder | uses top-level `docs/handoff.md`; accepted limit |
| slow repo past 5 s | timeout; reply ends normally |

## Tests

Fresh temp repo; input `{"cwd":"<repo>","stop_hook_active":false}` unless stated; times set with `os.utime`.

- H1 non-git folder → empty. H2 clean repo, no handoff → empty. H3 new `a.txt`, no handoff → CREATE (exact).
- H4 handoff committed, `a.txt` changed later → UPDATE (exact). H5 `a.txt` changed, handoff touched later → empty.
- H6 H4 with `stop_hook_active:true` → empty. H7 handoff committed, then a commit changing only `a.txt`, clean tree → UPDATE.
- H8 handoff and `a.txt` committed together → empty. H9 only a tracked file deleted → empty.
- H10 output parses as JSON, `hookEventName` `Stop`. H11 median of 5 runs ≤ 200 ms (target ≤ 30 ms).

## Budget

≤ 1,800 bytes; ≤ 30 ms per reply; 0 tokens when silent, ~70 when firing.

## Sources

- https://code.claude.com/docs/en/hooks — "Stop", "Stop input" (`stop_hook_active`, 8-continuation cap), "Stop decision control" (fetched 2026-12-08).
- User decisions 8, 8b.
