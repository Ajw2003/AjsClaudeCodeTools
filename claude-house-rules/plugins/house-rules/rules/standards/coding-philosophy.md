# Coding Philosophy (Global)

## Core principles

- **Clarity over cleverness.** If a teammate (or future me, or Claude) needs a comment to
  parse a one-liner, it's not actually clean — rewrite it plainly instead.
- **Explicit over implicit.** Prefer naming things, passing values explicitly, and avoiding
  hidden state/side effects over "magic" that saves a few keystrokes.
- **Small, reversible changes.** Prefer a sequence of small diffs over one large one. Easier
  to review, easier to revert, easier for an AI assistant to reason about.
- **Delete before you add.** Before introducing a new abstraction, dependency, or file, check
  whether an existing one already does the job.

## Naming

- Names describe *what*, not *how* (`GetActiveUsers()` not `LoopThroughUsersAndFilter()`).
- Booleans read as a yes/no question: `isReady`, `hasPermission`, `canRetry`.
- No abbreviations unless they're domain-standard (`id`, `url`, `http` are fine; `usrCfg` is not).
- Avoid noise words: `data`, `info`, `manager`, `helper` in a name are a signal to name the
  actual responsibility instead.

## Comments & documentation

- Comment *why*, not *what* — the code already says what it does.
- A comment that just restates the line above it should be deleted.
- Public-facing functions/classes get a short doc comment describing intent, inputs that
  aren't obvious, and any gotchas (e.g. "must be called after Init()").
- Don't leave commented-out code in commits. Delete it — git remembers it if it's needed.

## Error handling

- Fail loudly during development (throw/assert), fail with a clear message in production paths a user
  can hit, never silently.
- Never swallow an exception silently. At minimum, log it with enough context to debug later.
- Validate at boundaries (user input, network responses, file reads) — trust internal code
  once past that boundary.

## Testing

- Write a test when: fixing a bug (regression test first), writing logic with more than one
  branch, or writing something that's expensive to manually re-verify.
- Skip tests for: throwaway prototypes, one-off scripts, pure UI layout.
- A failing test should tell you *what* broke without needing to open a debugger.
