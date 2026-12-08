# coding-standards-skill (F7)

Status: specified, 0%.

## Plain summary

Rules for how code is written, for all code plus two kinds of project: C#/Unity and web (HTML, CSS, JS, TS, Node). One skill, loaded only when Claude writes or reviews code. The rules text adds: "A file's existing style wins" (match the file even where the standard differs).

## Files

`lean-rules/plugins/lean-rules/skills/coding-standards/SKILL.md` — ≤ 10,200 bytes. One file keeps the plugin at 14 files.

## SKILL.md (exact)

Copy the text between the fence lines byte for byte (it ends with one newline).

`````markdown
---
name: coding-standards
description: Coding standards for all code, plus C#/Unity and web (HTML, CSS, JS, TS, Node) specifics. Use before writing, changing or reviewing code. A file's existing style wins.
---

# Coding standards

Read "All code" first, then only the section for the language you are touching. A file's existing style wins over this text. A value a person may want to change goes in a setting, never hard-coded, unless it was measured.

## All code

### Core principles

- **Clarity over cleverness.** If a one-liner needs a comment to parse, rewrite it plainly.
- **Explicit over implicit.** Name things and pass values; avoid hidden state and "magic".
- **Small, reversible changes.** A sequence of small diffs beats one large one.
- **Delete before you add.** Before a new abstraction, dependency or file, check whether an existing one does the job.

### Error handling

- Fail loudly in development (throw/assert); in production paths a user can hit, fail with a clear message; never silently.
- Never swallow an exception silently; at minimum log it with context.
- Validate at boundaries (user input, network responses, file reads); trust internal code past them.

### Testing

- Write a test when fixing a bug (regression test first), writing logic with more than one branch, or writing something costly to re-verify by hand.
- Skip tests for throwaway prototypes, one-off scripts and pure UI layout.
- A failing test should say *what* broke without a debugger.

## C# and Unity

### C# style

- **Naming**: `PascalCase` for classes, methods, properties, public fields. `camelCase` for
  local variables and parameters. Private fields: `_camelCase` (leading underscore) so
  they're visually distinct from parameters/locals at a glance.
- **Braces**: Allman style (opening brace on its own line) — matches Unity defaults.
- Enable **nullable reference types** (`<Nullable>enable</Nullable>`) on new projects; on
  existing ones, opt in file-by-file rather than a big-bang migration.
- Prefer `var` when the type is obvious from the right-hand side; use the explicit type when
  it isn't (e.g. return values from a method call with a non-obvious name).
- LINQ is fine in setup/editor/non-hot-path code. Avoid it in anything called every frame —
  see Performance in the detail file.
- One class per file, filename matches class name (Unity expects this).
- **Input**: the new Input System via the project's input actions; never `UnityEngine.Input`.

### Unity work starts with the Unity plugin and the Unity CLI

Before any Unity task, check for the `unity:*` skills and the `unity` CLI, then use them
unprompted — never wait to be told. Missing or unreachable → say so, then fall back.

### Project & folder structure

```
Assets/
  _Project/            # your code + content, kept separate from imported packages
    Scripts/
      Runtime/
      Editor/
    ScriptableObjects/
    Prefabs/
    Scenes/
  Plugins/              # third-party assets
```

- Assembly definitions (`.asmdef`) per major module (e.g. `Combat`, `Inventory`, `UI`) once
  a project grows past a handful of scripts — keeps compile times sane and enforces
  boundaries.
- Editor-only scripts go under an `Editor/` folder (or an `Editor`-only asmdef).

### Unity-specific patterns

- **Cache component references** in `Awake()`/`Start()`; never call `GetComponent<T>()` or
  `Find`/`FindObjectOfType` inside `Update()`, `FixedUpdate()`, or any per-frame callback.
- **Null-checks on `UnityEngine.Object`** should use Unity's overloaded `==`, not `?.` —
  `?.` skips Unity's "fake null" check for destroyed objects. `if (target != null)`, not
  `target?.DoThing()`, when `target` is a `MonoBehaviour`/`GameObject`/etc.
- **`ScriptableObject`s for shared data/config** (item definitions, tunable values) rather
  than hardcoding or duplicating across prefabs.
- **Coroutines vs. `async`/`await`**: coroutines for anything tied to Unity's frame loop or
  `yield return new WaitForSeconds(...)`-style timing; `async`/`await` for I/O (web requests,
  file access) where you don't need frame-precise control. Don't mix both for the same task.
- **Events**: prefer a lightweight C# event/`UnityEvent` or a ScriptableObject-based event
  channel over direct references between unrelated systems — keeps things decoupled and
  testable.
- **Serialization**: use `[SerializeField]` on private fields you want visible in the
  Inspector, rather than making the field public just to expose it.

### Performance

- Avoid allocations in per-frame code (`Update`, `OnGUI`, etc.) — no `new` on lists/arrays,
  no LINQ, no string concatenation in a hot loop. Reuse buffers instead.
- Pool frequently instantiated/destroyed objects (bullets, particles, enemies) rather than
  `Instantiate`/`Destroy` in a loop.
- Profile before optimizing — use the Unity Profiler to confirm a bottleneck exists before
  restructuring code around it.

### Testing

- Unity Test Framework (NUnit-based): **EditMode tests** for pure logic (no scene needed),
  **PlayMode tests** only when behavior genuinely depends on the Unity runtime/scene.
- Keep gameplay logic in plain C# classes where possible (not `MonoBehaviour`s) so it's
  testable without a scene.

### Verifying compilation

"Compiles fine" is not a claim to make from reading the code — see rule 2 of the lean-rules rules. Before saying Unity/C# code builds, verify it
against the real toolchain, not a stand-in for Unity's own APIs.

- **First: the `unity` CLI and the Unity plugin, where they apply.** Check for the `unity`
  CLI on `PATH` and the `unity:*` skills (see above), and use them to compile and read errors through the real
  Editor, including one that is already open.
- **Fallback only: Unity itself, in batch mode.** Use this only when that check found no CLI
  and no plugin, and they cannot be installed here. Say so first, then run against the real
  project: `Unity -batchmode -quit -projectPath <path> -logFile <logPath>` (or the platform's
  Unity executable, e.g. `Unity.exe` on Windows), then check `<logPath>` for `error CS` — Unity
  can exit 0 with compile errors logged, so the exit code alone is not enough. Batch mode cannot
  open a project the Editor already has open.
- **Last fallback: `dotnet build`/`msbuild` against the project's own generated `.csproj`/`.sln`**
  (Unity generates one per assembly definition) when the Unity Editor itself isn't installed or
  reachable here. This still resolves against the real Unity DLLs referenced in that `.csproj`,
  so it remains a real check.
- **Never a substitute for any of these:** a fake `UnityEngine` namespace, a reimplemented
  `MonoBehaviour`, or any other hand-rolled stand-in for the engine, built so a file compiles
  standalone outside Unity. That proves the stand-in compiles, not the code — do not report a
  result from it.
- **Nothing available** — no Unity install, no matching SDK, no way to invoke either from this
  machine: say so explicitly and label the code `UNTESTED:` rather than asserting it compiles.

## Web, JS, TS and Node

### Formatting & linting

- **Prettier** for formatting, default config unless a project has a strong reason otherwise
  (don't bikeshed formatting rules per project).
- **ESLint** with a standard base config (`eslint:recommended` + the TypeScript equivalent
  when using TS). Fix or explicitly disable a rule inline with a reason — don't leave lint
  warnings unaddressed and unexplained.
- Let the tools decide semicolons/quotes/etc. — not worth a manual convention once Prettier
  is running.

### TypeScript

- Default to TS over plain JS for anything you'll touch again in a week; plain JS is fine for
  true one-off scripts.
- Turn on `strict: true` in `tsconfig.json` for new projects. Avoid `any` — use `unknown` and
  narrow it, or define a minimal interface, instead.
- Prefer `interface` for object shapes that might be extended; `type` for unions, tuples, and
  everything else.
- Let TypeScript infer return types for simple functions; annotate explicitly once a function
  has more than one exit path or the inferred type would be misleading.

### Naming & style

- `camelCase` for variables/functions, `PascalCase` for classes/types/interfaces/React
  components, `SCREAMING_SNAKE_CASE` for true constants (config values, env var names).
- File names: `kebab-case.ts` for modules/utilities, `PascalCase.tsx` for React components.
- Prefer named exports over default exports — easier to refactor and grep for.

### Project structure (small/prototype projects)

```
src/
  index.ts / index.html
  components/        # if UI-framework based
  lib/                # shared utilities
  server/             # if Node backend
.env.example          # committed; real .env is gitignored
```

- Don't over-architect a prototype — a flat `src/` with a handful of files is fine until the
  project actually grows past it.
- `.env` files are never committed. Commit an `.env.example` with the variable names and
  placeholder values.

### Async & error handling

- `async`/`await` over `.then()` chains or raw callbacks.
- Every `await` that can reject gets a `try`/`catch` (or a caller that has one) — no
  unhandled promise rejections.
- On a Node server: centralize error handling in one middleware/handler rather than
  try/catch-ing identically in every route.

### Node specifics

- Read config from environment variables (via `.env` + a loader like `dotenv`), never
  hardcoded secrets or URLs.
- Pin dependency versions (commit the lockfile) — vibe-coded projects are exactly the ones
  that silently break from an unpinned transitive update.

### "Vibe coding" ground rules

Since these projects move fast and standards are intentionally lighter:

- If you skip a convention above for speed, leave a one-line comment saying so (e.g.
  `// TODO: no error handling yet, prototyping the happy path`) so it's an intentional
  shortcut, not a forgotten one.
- Before a prototype becomes a "real" project (shared with others, deployed, or revisited
  after a long gap), do one pass applying the rules above properly.
`````

Measured: 10,123 bytes.

## Edge cases

- Other languages: only "All code" applies; existing style wins.
- Project has its own standards doc: it wins; link it from `docs/landing.md`.

## Tests

- C1 `name: coding-standards`, description ≤ 300 chars.
- C2 headings `## All code`, `## C# and Unity`, `## Web, JS, TS and Node`.
- C3 does not contain `CLAUDE_PLUGIN_ROOT`.
- C4 ≤ 10,200 bytes.

## Budget

~200 chars of description in context; body (~2,500 tokens) on use; 0 ms.

## Sources

User decisions 7a (keep "code follows the loaded standards"), 12 (standards as an on-demand skill). Removed from the source text as personal preference: an editor-specific tooling section (proposal D-DOC-8).
