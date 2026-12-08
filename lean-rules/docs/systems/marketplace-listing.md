# marketplace-listing (F10)

Status: specified, 0%.

## Plain summary

A marketplace is a list of plugins Claude Code can install from. This repo has one at `.claude-plugin/marketplace.json`. lean-rules is added to it, and gets its own manifest.

## Folder shape

`lean-rules/plugins/lean-rules/`, with `.claude-plugin/plugin.json`, `hooks/`, `rules/`, `scripts/`, `agents/`, `skills/` inside, the same shape the repo's other plugins use.

## marketplace.json change (exact)

Append to the end of the `plugins` array:

```json
    {
      "name": "lean-rules",
      "source": "./lean-rules/plugins/lean-rules",
      "description": "STATUS: v0.1. Small and fast: the rules at every session start, standard and unattended modes, a git-safety check, living docs and five helper agents."
    }
```

Nothing else in the file changes. No `renames` (user decision 3a).

## plugin.json (exact)

```json
{
  "name": "lean-rules",
  "description": "Small and fast: the user's rules at every session start, standard and unattended modes, a git-safety check, living docs and five helper agents.",
  "version": "0.1.0"
}
```

No `author` (the plugin is for anyone; proposal D-DOC-9). Only `name` is required. `claude plugin update` compares versions, so **every change to a shipped file bumps `version`** (patch = fix, minor = new behaviour). The repo's version-bump checker does not cover lean-rules, so this is a written rule (landing).

Name check: not starting `claude-`/`anthropic-` (error), no whole word `claude` (warning).

## Tests

- M1 marketplace parses; exactly one entry `name` `lean-rules`, `source` `./lean-rules/plugins/lean-rules`.
- M2 that folder has `.claude-plugin/plugin.json` with `name` `lean-rules`.
- M3 all `plugins[].name` unique.

## Sources (fetched 2026-12-08)

- https://code.claude.com/docs/en/plugins-reference — manifest location, `name` only required, files at plugin root, naming rules, `bin/` and plugin `CLAUDE.md` limits.
- https://code.claude.com/docs/en/plugins/marketplace-reference — entries need `name`, `source`; `Duplicate plugin name` is an error.
- User decisions 1, 2, 3a.
