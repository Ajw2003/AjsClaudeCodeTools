# Coding Philosophy (Global)

## Core principles

- **Clarity over cleverness.** If a one-liner needs a comment to parse, rewrite it plainly.
- **Explicit over implicit.** Name things and pass values; avoid hidden state and "magic".
- **Small, reversible changes.** A sequence of small diffs beats one large one.
- **Delete before you add.** Before a new abstraction, dependency or file, check whether an existing one does the job.

## Error handling

- Fail loudly in development (throw/assert); in production paths a user can hit, fail with a clear message; never silently.
- Never swallow an exception silently; at minimum log it with context.
- Validate at boundaries (user input, network responses, file reads); trust internal code past them.

## Testing

- Write a test when fixing a bug (regression test first), writing logic with more than one branch, or writing something costly to re-verify by hand.
- Skip tests for throwaway prototypes, one-off scripts and pure UI layout.
- A failing test should say *what* broke without a debugger.
