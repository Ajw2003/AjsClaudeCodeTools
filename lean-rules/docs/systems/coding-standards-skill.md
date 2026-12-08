# coding-standards-skill (F7)

Status: built, 100% (roadmap.md, measured 2026-12-08).

Rules for how code is written: all code, plus C#/Unity and web (HTML, CSS, JS, TS, Node). One skill, loaded only when Claude writes or reviews code. Shipped text was tightened from the first draft; every rule kept.

File: `lean-rules/plugins/lean-rules/skills/coding-standards/SKILL.md`. Copy the text between the fences byte for byte (ends with one newline).

`````markdown
---
name: coding-standards
description: Coding standards for all code, plus C#/Unity and web (HTML, CSS, JS, TS, Node) specifics. Use before writing, changing or reviewing code. A file's existing style wins.
---

# Coding standards

Read "All code", then only the section for the language you touch. A file's existing style wins. A value a person may want to change goes in a setting, never hard-coded, unless measured.

## All code

- Clarity over cleverness: rewrite a one-liner that needs a comment to parse.
- Explicit over implicit: name things, pass values; no hidden state or "magic".
- Small, reversible changes; many small diffs beat one large one.
- Delete before you add: before a new abstraction, dependency or file, check an existing one.
- Fail loudly in development (throw/assert); on user-reachable paths fail with a clear message. Never swallow an exception silently; at least log it with context.
- Validate at boundaries (user input, network, files); trust internal code past them.
- Write a test when fixing a bug (regression test first), for logic with more than one branch, or for anything costly to re-verify by hand. Skip tests for throwaway prototypes, one-off scripts, pure UI layout. A failing test must say what broke without a debugger.

## C# and Unity

- Naming: `PascalCase` classes, methods, properties, public fields; `camelCase` locals and parameters; private fields `_camelCase`. Allman braces.
- New projects: nullable reference types (`<Nullable>enable</Nullable>`); existing: opt in file by file.
- `var` when the type is obvious from the right-hand side, else explicit.
- LINQ only outside per-frame code.
- One class per file, named like the file.
- Input: the new Input System via the project's input actions; never `UnityEngine.Input`.
- Before any Unity task, check for the `unity:*` skills and the `unity` CLI and use them unprompted. Missing or unreachable: say so, then fall back.
- Layout: `Assets/_Project/{Scripts/{Runtime,Editor},ScriptableObjects,Prefabs,Scenes}`; third-party assets in `Assets/Plugins/`. One `.asmdef` per major module (e.g. `Combat`, `UI`) once a project outgrows a handful of scripts. Editor-only scripts under `Editor/` (or an Editor-only asmdef).
- Cache component references in `Awake()`/`Start()`; never `GetComponent<T>()`, `Find` or `FindObjectOfType` in `Update()`, `FixedUpdate()` or any per-frame callback.
- Null-check `UnityEngine.Object`s with `==` (`if (target != null)`), never `?.`, which skips the destroyed-object check.
- `ScriptableObject`s for shared data/config, not hardcoded or duplicated across prefabs.
- Coroutines for frame-loop or `WaitForSeconds`-style timing; `async`/`await` for I/O; not both for one task.
- Between unrelated systems use a C# event, `UnityEvent` or ScriptableObject event channel, not direct references.
- `[SerializeField]` on private fields; do not make fields public just to expose them.
- No allocations in per-frame code (`Update`, `OnGUI`): no `new` lists/arrays, LINQ or string concatenation in hot loops; reuse buffers. Pool frequently created/destroyed objects (bullets, particles, enemies). Profile before optimizing.
- Tests: Unity Test Framework (NUnit); EditMode for pure logic, PlayMode only when behaviour needs the runtime or a scene. Keep gameplay logic in plain C# classes, not `MonoBehaviour`s.
- Never say "compiles" from reading code (rules text, rule 2). Verify in this order: (1) the `unity` CLI and Unity plugin, reading errors through the real Editor, including one already open; (2) only if 1 is absent and cannot be installed (say so first): `Unity -batchmode -quit -projectPath <path> -logFile <logPath>` (`Unity.exe` on Windows), then search `<logPath>` for `error CS` (exit 0 can hide compile errors; batch mode cannot open a project the Editor has open); (3) last: `dotnet build`/`msbuild` on the project's generated `.csproj`/`.sln`, which references the real Unity DLLs.
- Never use a fake `UnityEngine` namespace, reimplemented `MonoBehaviour` or other hand-rolled engine stand-in: it proves only the stand-in compiles; report no result from it. Nothing available: say so and label the code `UNTESTED:`.

## Web, JS, TS and Node

- Prettier, default config. ESLint with a standard base (`eslint:recommended` plus the TypeScript equivalent). Fix a warning or disable the rule inline with a reason; never leave one unexplained. Let the tools decide semicolons and quotes.
- TS over plain JS for anything you will touch again in a week; plain JS only for one-off scripts. `strict: true` in new `tsconfig.json`. Avoid `any`: use `unknown` and narrow it, or a minimal interface. `interface` for extendable object shapes, `type` for unions, tuples and the rest. Infer return types of simple functions; annotate once there is more than one exit path or the inferred type misleads.
- `camelCase` variables/functions; `PascalCase` classes/types/interfaces/React components; `SCREAMING_SNAKE_CASE` true constants. Files: `kebab-case.ts` modules, `PascalCase.tsx` React components. Named exports, not default.
- Prototype layout: `src/{index.ts or index.html, components/ (if UI framework), lib/ (shared utilities), server/ (if Node backend)}`, plus `.env.example` (committed). Do not over-architect: a flat `src/` is fine until it outgrows it. Never commit `.env`; commit `.env.example` with names and placeholder values.
- `async`/`await`, not `.then()` chains or raw callbacks. Every `await` that can reject has a `try`/`catch` (or a caller that does). On a Node server, handle errors in one central middleware/handler.
- Node: config from environment variables (`.env` plus a loader like `dotenv`); never hardcode secrets or URLs. Pin dependency versions (commit the lockfile).
- Vibe coding: if you skip a convention for speed, leave a one-line comment saying so (`// TODO: no error handling yet, prototyping the happy path`). Before a prototype is shared, deployed or revisited after a long gap, do one pass applying these rules.
`````

Measured: 5,980 bytes.

Other languages: only "All code" applies. A project's own standards doc wins; link it from `docs/landing.md`.

## Tests

- C1 `name: coding-standards`, description ≤ 300 chars.
- C2 headings `## All code`, `## C# and Unity`, `## Web, JS, TS and Node`.
- C3 does not contain `CLAUDE_PLUGIN_ROOT`.
- C4 ≤ 6,000 bytes.

Budget: body (~1,200 tokens) on use; 0 ms. Sources: decisions 7a, 12; an editor-specific tooling section was removed as personal preference (D-DOC-8).
