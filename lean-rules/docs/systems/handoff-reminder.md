# System: handoff-reminder

Status: specified, not built (0%). Roadmap row: F4.

## In plain words

The handoff note (`docs/handoff.md`) is a short file that says where the work stands and what to do
next. If Claude hits a usage limit, or the user switches to another account, a new session reads it
and carries on.

At the end of each Claude reply, a tiny check looks at whether files changed since the handoff note
was last updated. If they did, it reminds Claude to update the note before stopping. If nothing
changed, it says nothing. It reminds at most once per reply, so it cannot loop.

## Terms

- **Stop hook**: a hook Claude Code runs when Claude finishes a reply (hooks docs, "Stop"). It does
  not run for subagents, and not when the user interrupts.
- **Project root**: the top folder of the git repository Claude is working in
  (`git rev-parse --show-toplevel`).

## Files

| File | Purpose | Size budget |
|---|---|---|
| `lean-rules/plugins/lean-rules/scripts/handoff-reminder.sh` | The check. POSIX `sh` | ≤ 1,800 bytes |
| `lean-rules/plugins/lean-rules/hooks/hooks.json` | The `Stop` entry below | shared file |

## hooks.json entry (exact)

```json
"Stop": [
  {
    "hooks": [
      {"type": "command", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/handoff-reminder.sh\"", "timeout": 5}
    ]
  }
]
```

## Input

JSON on standard input. Fields used: `stop_hook_active` (true when Claude is already continuing
because a Stop hook asked it to) and `cwd` (hooks docs, "Stop input").

## Logic (exact, in order)

1. Read standard input. If it matches `"stop_hook_active"[[:space:]]*:[[:space:]]*true`, exit 0 with
   no output. **This is the loop guard**: the reminder never fires twice in a row.
2. Read `cwd` with the same `sed -E` reader as git-guard (see [git-guard.md](git-guard.md), "Reading
   the JSON without jq"). `cd` into it; if that fails, exit 0 silently.
3. `top=$(git rev-parse --show-toplevel 2>/dev/null)`. If that fails (not a git repo), exit 0 silently.
   `cd "$top"`. Let `H=docs/handoff.md`.
4. Build the list of changed paths, one per line:
   `git ls-files -m -o --exclude-standard` (changed tracked files and new untracked files that are not
   ignored) plus `git diff --cached --name-only` (staged files). Remove the line `docs/handoff.md`.
   Keep only paths that exist on disk (deleted files are ignored, so a deletion cannot cause a reminder
   that never goes away).
5. If `H` does not exist: if the list is not empty, remind with the CREATE message. Else exit 0 silently.
6. If `H` exists, it is **out of date** when either is true:
   - (a) any path in the list is newer than `H` (`[ "$p" -nt "$H" ]`; stop at the first one found);
   - (b) `H` has no uncommitted changes (`git diff --quiet HEAD -- "$H"` succeeds) **and** commits exist
     after the last commit that touched it: `last=$(git log -1 --format=%H -- "$H")` is not empty and
     `git rev-list --count "$last"..HEAD` prints a number above 0.
7. If out of date, remind with the UPDATE message. Else exit 0 silently.
8. Every exit code is 0.

## Output (exact)

One line of JSON on standard output. `additionalContext` on a Stop hook is "non-error feedback for
Claude. The conversation continues so Claude can act on it", and the transcript shows
`Stop hook says: <text>` (hooks docs, "Stop decision control").

UPDATE:

```json
{"hookSpecificOutput":{"hookEventName":"Stop","additionalContext":"lean-rules: files changed since docs/handoff.md was last updated. Update docs/handoff.md now, using the sections in the lean-rules:living-docs skill, so another session or account can resume. If nothing worth handing over changed, update only its Last updated line."}}
```

CREATE:

```json
{"hookSpecificOutput":{"hookEventName":"Stop","additionalContext":"lean-rules: this project has changed files but no docs/handoff.md. Create it now, using the sections in the lean-rules:living-docs skill, so another session or account can resume."}}
```

Why `additionalContext` and not `"decision": "block"`: both make Claude continue (hooks docs), but
"block" frames it as an error. The reminder is routine, so it uses the non-error channel.
(Documentation agent proposal D-DOC-6.)

## Why it cannot loop or nag

- Within one reply: after the reminder, Claude continues, and the next Stop arrives with
  `stop_hook_active: true`, so step 1 exits silently. Claude Code also has its own cap of 8 continued
  stops in a row (hooks docs, "Stop input").
- Across replies: once Claude updates `docs/handoff.md`, it is newer than every changed file, so the
  check is silent until a file changes again.
- A reply that changes nothing (a question answered in chat) leaves the list unchanged, so it stays
  silent if the note was already up to date.
- Not verified: whether `stop_hook_active` is also `true` after an `additionalContext` continuation (the
  docs say it is true "when Claude Code is already continuing as a result of a stop hook", which should
  cover it). Fallback if a test session shows it is not: switch the output to
  `{"decision":"block","reason":"<same text>"}`, which the docs tie directly to `stop_hook_active`.

## Edge cases

| Case | Result |
|---|---|
| Not a git repo | silent |
| Git repo, no changes, no handoff | silent |
| Git repo, changes, no handoff | CREATE |
| Handoff edited after the last code change | silent |
| Code edited after the handoff | UPDATE |
| Handoff and code committed together, nothing since | silent |
| A later commit changed only code, handoff not touched | UPDATE |
| Commits arrived from `git pull` by someone else | UPDATE (accepted: the handoff should mention them) |
| Only a file was deleted | silent (deleted paths are ignored) |
| Monorepo where the project's docs are in a subfolder | The hook uses `docs/handoff.md` at the repository's top folder. Accepted limit |
| Huge repo, slow `git status` | timeout 5 s; on timeout Claude Code ends the turn normally, no reminder |

## How it is tested

In `lean-rules/tests/test_lean_rules.py`, each in a fresh temporary git repo, with input
`{"cwd":"<repo>","stop_hook_active":false}` unless stated:

- H1 not a git folder → empty output.
- H2 repo with one commit, clean, no handoff → empty.
- H3 repo, new file `a.txt`, no handoff → CREATE (exact JSON).
- H4 handoff committed, then `a.txt` changed with a newer modification time → UPDATE (exact JSON).
- H5 `a.txt` changed, then handoff touched later (newer time) → empty.
- H6 same as H4 but `"stop_hook_active":true` → empty.
- H7 handoff committed, then a new commit changing only `a.txt`, working tree clean → UPDATE.
- H8 handoff and `a.txt` committed together, clean → empty.
- H9 a tracked file deleted, nothing else, handoff older → empty.
- H10 output is valid JSON with `hookEventName` `Stop`.
- H11 speed: median of 5 runs in a small repo ≤ 200 ms (target ≤ 30 ms).

Tests set modification times explicitly with `os.utime` so "newer" does not depend on clock speed.

## Size and speed budget

- Script ≤ 1,800 bytes. Target ≤ 30 ms per reply in a normal repo (a few `git` calls). 0 context when
  silent; about 70 tokens when it fires.

## Sources

- Hooks reference, https://code.claude.com/docs/en/hooks, sections "Stop", "Stop input"
  (`stop_hook_active`, 8-continuation cap), "Stop decision control" (`decision`/`reason`,
  `additionalContext`), fetched 2026-12-08.
- The user's decision 8 and follow-up 8b (research log sections F and F.1).
