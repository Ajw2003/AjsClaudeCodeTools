# handoff-reminder (F4)

Status: specified, 0%.

`docs/handoff.md` lets a new session or another account resume after a usage limit. When a reply ends, a small check asks whether files changed since the handoff was last updated; if so, Claude is reminded to update it, otherwise silence. At most once per reply.

## Files

- `lean-rules/plugins/lean-rules/scripts/handoff-reminder.sh`: POSIX `sh`; ≤ 1,800 bytes.
- `hooks/hooks.json` (Stop runs when the main agent finishes a reply, not for subagents or interrupts):

```json
"Stop": [
  {"hooks": [{"type": "command", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/handoff-reminder.sh\"", "timeout": 5}]}
]
```

## Logic

1. Stdin matches `"stop_hook_active"[[:space:]]*:[[:space:]]*true` → exit silently.
2. Read `cwd` with git-guard's JSON reader; `cd` fails → silent.
3. `top=$(git rev-parse --show-toplevel 2>/dev/null)` fails → silent. `cd "$top"`; `H=docs/handoff.md`.
4. Changed paths = `git ls-files -m -o --exclude-standard` + `git diff --cached --name-only`, minus `docs/handoff.md`, only paths that exist (a deletion never causes a permanent reminder).
5. `H` missing: list non-empty → CREATE; else silent.
6. `H` out of date if (a) any listed path is newer (`[ "$p" -nt "$H" ]`, stop at first), or (b) `git diff --quiet HEAD -- "$H"` succeeds and `last=$(git log -1 --format=%H -- "$H")` is non-empty and `git rev-list --count "$last"..HEAD` > 0.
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

`additionalContext` is non-error feedback (the transcript shows `Stop hook says: ...`); chosen over `"decision":"block"` (D-DOC-6).

## No loop, no nag

- The follow-up Stop in the same reply has `stop_hook_active: true` → silent; Claude Code also caps 8 continued stops.
- Once updated, the handoff is newer than all changes → silent until something changes.
- Unverified: `stop_hook_active` is true after an `additionalContext` continuation. Fallback: output `{"decision":"block","reason":"<same text>"}`.

## Edge cases

Silent: not a git repo; clean repo with no handoff; handoff newer than every change; handoff and code committed together with nothing since; only a deletion. CREATE: changes, no handoff. UPDATE: code changed after handoff; a later commit touching only code; commits pulled from others. Monorepo subfolder docs: uses top-level `docs/handoff.md` (accepted limit). Past 5 s: timeout, reply ends normally.

## Tests

Fresh temp repo; input `{"cwd":"<repo>","stop_hook_active":false}` unless stated; times set with `os.utime`.

- H1 non-git folder: empty. H2 clean repo, no handoff: empty. H3 new `a.txt`, no handoff: CREATE (exact).
- H4 handoff committed, `a.txt` changed later: UPDATE (exact). H5 `a.txt` changed, handoff touched later: empty.
- H6 H4 with `stop_hook_active:true`: empty. H7 handoff committed, then a commit changing only `a.txt`, clean tree: UPDATE.
- H8 handoff and `a.txt` committed together: empty. H9 only a tracked file deleted: empty.
- H10 output parses as JSON, `hookEventName` `Stop`. H11 median of 5 runs ≤ 200 ms (target ≤ 30 ms).

Budget: ≤ 1,800 bytes; ≤ 30 ms per reply; ~70 tokens when firing, else 0.

Sources: https://code.claude.com/docs/en/hooks ("Stop", "Stop input", "Stop decision control", fetched 2026-12-08); decisions 8, 8b.
