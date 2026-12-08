# System: coding-standards-skill

Status: specified, not built (0%). Roadmap row: F7.

## In plain words

The coding standards are rules for how code is written (naming, error handling, tests, and so on) for
two kinds of project: C# / Unity games, and web projects (HTML, CSS, JavaScript, TypeScript, Node).
They live in one skill that Claude loads only when it writes or reviews code. Until then only a
one-line description costs context.

The rules text says: "Code follows the lean-rules:coding-standards skill. A file's existing style
wins." "Existing style wins" means: if a file already does something one way, match the file, even if
the standard says otherwise.

## Files

| File | Size budget |
|---|---|
| `lean-rules/plugins/lean-rules/skills/coding-standards/SKILL.md` | ≤ 10,200 bytes |

One file only, to keep the plugin at 14 files (budget 10 to 15).

## How SKILL.md is built (exact)

Source folder: `claude-house-rules/plugins/house-rules/rules/standards/`. Build the file in this
order:

1. Frontmatter:

   ```
   ---
   name: coding-standards
   description: Coding standards for all code, plus C#/Unity and web (HTML, CSS, JS, TS, Node) specifics. Use before writing, changing or reviewing code. A file's existing style wins.
   ---
   ```

2. This paragraph:

   ```
   # Coding standards

   Read "All code" first, then only the section for the language you are touching. A file's existing style wins over this text. A value a person may want to change goes in a setting, never hard-coded, unless it was measured.
   ```

3. `## All code` followed by the body of `coding-philosophy.md` from its line 3 to the end, with
   every heading level pushed down one (`##` becomes `###`).
4. `## C# and Unity` followed by `csharp-unity-standards.md` from its line 7 to the end, headings
   pushed down one, with these removals:
   - remove the whole section `## Read the detail file before Unity C#` (the detail now follows in the
     same file);
   - in the section about the Unity plugin and CLI, delete the sentence that starts
     ``See `${CLAUDE_PLUGIN_ROOT}``.
5. Then `csharp-unity-detail.md` from its line 7 to the end, headings pushed down one, with these
   changes:
   - remove the whole section `## Tooling (Rider)` (an editor choice is a personal preference, not a
     standard; Documentation agent proposal D-DOC-8);
   - replace the text `— see "A shim that compiles is not proof the real code does" in the global
     rules` with `— see rule 2 of the lean-rules rules`;
   - replace `and I cannot install them myself` with `and they cannot be installed here`;
   - replace `(see "Unity work starts with the Unity plugin and the Unity CLI" in the core Unity
     standards)` with `(see above)`.
6. `## Web, JS, TS and Node` followed by `web-js-ts-node-standards.md` from its line 7 to the end,
   headings pushed down one, unchanged otherwise.
7. Search the result for `CLAUDE_PLUGIN_ROOT`, `house-rules`, `HOUSE_RULES` and the marketplace owner's name. There
   must be none. If any remain, report them to the Manager; do not invent a rewrite.

If the result is over 10,200 bytes, stop and report the size to the Manager (do not trim on your own).
Estimated size from the source files: about 9,900 bytes.

## Edge cases

| Case | Result |
|---|---|
| A project in another language (Python, Go...) | Only "All code" applies. Existing style wins |
| A file breaks the standard already | Match the file; mention it in the report if it causes a bug |
| Project has its own standards doc | The project's doc wins; link it from `docs/landing.md` |

## How it is tested

In `lean-rules/tests/test_lean_rules.py`:

- C1: the file exists with `name: coding-standards` and a description ≤ 300 characters.
- C2: it contains the headings `## All code`, `## C# and Unity`, `## Web, JS, TS and Node`.
- C3: it does not contain `CLAUDE_PLUGIN_ROOT`, `house-rules`, `HOUSE_RULES` or `Rider`.
- C4: size ≤ 10,200 bytes.

## Size and speed budget

- About 200 characters of description always in context. Body (about 2,500 tokens) loads only when
  code is written. 0 ms hook time.

## Sources

- The user's decisions 7a (keep "code follows the loaded standards") and 12 (keep standards as a skill
  that loads only when needed), research log F, F.1.
- Source files measured with `wc -c` in this session: `coding-philosophy.md` 1,046 B,
  `csharp-unity-standards.md` 1,824 B, `csharp-unity-detail.md` 5,099 B, `web-js-ts-node-standards.md`
  3,299 B.
