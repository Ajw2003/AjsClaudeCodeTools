# coding-standards-skill (F7)

Status: specified, 0%.

Rules for how code is written: all code, plus C#/Unity and web (HTML, CSS, JS, TS, Node). One skill, loaded only when Claude writes or reviews code. Shipped text was tightened from the first draft; every rule kept.

File: `lean-rules/plugins/lean-rules/skills/coding-standards/SKILL.md`. Copy the text between the fences byte for byte (ends with one newline).

`````markdown
---
name: coding-standards
description: Coding standards for all code, plus C#/Unity and web (HTML, CSS, JS, TS, Node) specifics. Use before writing, changing or reviewing code. A file's existing style wins.
---

# Coding standards

Read "All code" first, then only the section for the language you are touching. A file's existing style wins. A value a person may want to change goes in a setting, never hard-coded, unless measured.

## All code

- Clarity over cleverness: if a one-liner needs a comment to parse, rewrite it plainly.
- Explicit over implicit: name things and pass values; no hidden state or "magic".
- Small, reversible changes: many small diffs beat one large one.
- Delete before you add: before a new abstraction, dependency or file, check whether an existing one does the job.
- Fail loudly in development (throw/assert); on paths a user can hit, fail with a clear message. Never swallow an exception silently; at minimum log it with context.
- Validate at boundaries (user input, network, file reads); trust internal code past them.
- Write a test when fixing a bug (regression test first), writing logic with more than one branch, or writing something costly to re-verify by hand. Skip tests for throwaway prototypes, one-off scripts and pure UI layout. A failing test must say what broke without a debugger.

## C# and Unity

### Style
- `PascalCase` for classes, methods, properties, public fields; `camelCase` for locals and parameters; private fields `_camelCase`.
- Allman braces (Unity default).
- New projects: enable nullable reference types (`<Nullable>enable</Nullable>`); existing ones: opt in file by file.
- `var` when the type is obvious from the right-hand side, else the explicit type.
- LINQ is fine in setup/editor/non-hot-path code; never in per-frame code.
- One class per file; filename matches class name.
- Input: the new Input System via the project's input actions; never `UnityEngine.Input`.

### Unity tools first
Before any Unity task, check for the `unity:*` skills and the `unity` CLI and use them unprompted. Missing or unreachable: say so, then fall back.

### Structure
```
Assets/
  _Project/            # your code + content, apart from imported packages
    Scripts/Runtime/
    Scripts/Editor/
    ScriptableObjects/
    Prefabs/
    Scenes/
  Plugins/              # third-party assets
```
- One assembly definition (`.asmdef`) per major module (e.g. `Combat`, `UI`) once a project outgrows a handful of scripts.
- Editor-only scripts go under `Editor/` (or an Editor-only asmdef).

### Patterns
- Cache component references in `Awake()`/`Start()`; never call `GetComponent<T>()`, `Find` or `FindObjectOfType` in `Update()`, `FixedUpdate()` or any per-frame callback.
- Null-check `UnityEngine.Object`s with Unity's `==` (`if (target != null)`), never `?.`, which skips the destroyed-object check.
- `ScriptableObject`s for shared data/config (item definitions, tunable values), not hardcoded or duplicated across prefabs.
- Coroutines for frame-loop or `WaitForSeconds`-style timing; `async`/`await` for I/O. Do not mix both for one task.
- Between unrelated systems, prefer a C# event, `UnityEvent` or ScriptableObject event channel over direct references.
- `[SerializeField]` on private fields for the Inspector; do not make fields public just to expose them.

### Performance
- No allocations in per-frame code (`Update`, `OnGUI`): no `new` lists/arrays, no LINQ, no string concatenation in hot loops. Reuse buffers.
- Pool frequently created/destroyed objects (bullets, particles, enemies) instead of `Instantiate`/`Destroy` in a loop.
- Profile with the Unity Profiler before optimizing.

### Testing
- Unity Test Framework (NUnit): EditMode tests for pure logic; PlayMode tests only when behaviour needs the runtime or a scene.
- Keep gameplay logic in plain C# classes, not `MonoBehaviour`s, so it tests without a scene.

### Verifying compilation
Never say "compiles" from reading code (rules text, rule 2). Verify against the real toolchain, in this order:
1. The `unity` CLI and the Unity plugin: compile and read errors through the real Editor, including one already open.
2. Only if 1 is absent and cannot be installed (say so first): `Unity -batchmode -quit -projectPath <path> -logFile <logPath>` (`Unity.exe` on Windows), then search `<logPath>` for `error CS`. Unity can exit 0 with compile errors, so the exit code is not enough. Batch mode cannot open a project the Editor already has open.
3. Last: `dotnet build`/`msbuild` on the project's own generated `.csproj`/`.sln`, which references the real Unity DLLs.
- Never a fake `UnityEngine` namespace, reimplemented `MonoBehaviour` or any hand-rolled engine stand-in: it proves only the stand-in compiles. Report no result from it.
- Nothing available: say so and label the code `UNTESTED:`.

## Web, JS, TS and Node

### Format and lint
- Prettier, default config. ESLint with a standard base (`eslint:recommended` plus the TypeScript equivalent). Fix a warning or disable the rule inline with a reason; never leave one unexplained.
- Let the tools decide semicolons and quotes.

### TypeScript
- TS over plain JS for anything you will touch again in a week; plain JS only for one-off scripts.
- `strict: true` in new `tsconfig.json`. Avoid `any`: use `unknown` and narrow it, or a minimal interface.
- `interface` for extendable object shapes; `type` for unions, tuples and the rest.
- Infer return types of simple functions; annotate once a function has more than one exit path or the inferred type misleads.

### Naming
- `camelCase` variables/functions; `PascalCase` classes/types/interfaces/React components; `SCREAMING_SNAKE_CASE` true constants.
- Files: `kebab-case.ts` for modules, `PascalCase.tsx` for React components.
- Named exports, not default exports.

### Structure
```
src/
  index.ts / index.html
  components/        # if UI framework
  lib/                # shared utilities
  server/             # if Node backend
.env.example          # committed; real .env is gitignored
```
- Do not over-architect a prototype: a flat `src/` is fine until it outgrows it.
- Never commit `.env`; commit `.env.example` with names and placeholder values.

### Async and errors
- `async`/`await`, not `.then()` chains or raw callbacks.
- Every `await` that can reject has a `try`/`catch` (or a caller that does).
- On a Node server, handle errors in one central middleware/handler.

### Node
- Config from environment variables (`.env` plus a loader like `dotenv`); never hardcode secrets or URLs.
- Pin dependency versions (commit the lockfile).

### Vibe coding
- If you skip a convention for speed, leave a one-line comment saying so (`// TODO: no error handling yet, prototyping the happy path`).
- Before a prototype is shared, deployed or revisited after a long gap, do one pass applying these rules.
`````

Measured: 6,844 bytes.

Other languages: only "All code" applies. A project's own standards doc wins; link it from `docs/landing.md`.

## Tests

- C1 `name: coding-standards`, description ≤ 300 chars.
- C2 headings `## All code`, `## C# and Unity`, `## Web, JS, TS and Node`.
- C3 does not contain `CLAUDE_PLUGIN_ROOT`.
- C4 ≤ 7,000 bytes.

Budget: body (~1,500 tokens) on use; 0 ms. Sources: decisions 7a, 12; an editor-specific tooling section was removed as personal preference (D-DOC-8).
