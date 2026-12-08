# System: marketplace-listing

Status: specified, not built (0%). Roadmap row: F10.

## In plain words

A "marketplace" is a list of plugins that Claude Code can install from. This repo already has one, in
`.claude-plugin/marketplace.json`, listing house-rules and two other plugins. lean-rules is added to
that list, next to house-rules. Both stay installable. Because both inject rules and both run their own
approval process, only one should be switched on at a time; the landing doc says to switch house-rules
off first.

## Files

| File | Change |
|---|---|
| `.claude-plugin/marketplace.json` (repo root) | Add one entry to `plugins`; update the top `description` |
| `lean-rules/plugins/lean-rules/.claude-plugin/plugin.json` | New: the plugin's own manifest |

## Folder shape (matches the other plugins)

The other plugins use `<name-folder>/plugins/<plugin-name>/` with `.claude-plugin/plugin.json`,
`hooks/hooks.json`, `rules/`, `scripts/`, `agents/` inside (seen in `claude-prompt-workshop/` and
`claude-agent-router/`). lean-rules uses `lean-rules/plugins/lean-rules/` with the same inner names.

## marketplace.json entry (exact)

Add as the second item of `plugins`, right after `house-rules`:

```json
    {
      "name": "lean-rules",
      "source": "./lean-rules/plugins/lean-rules",
      "description": "STATUS: v0.1. A small, fast replacement for house-rules: the rules at every session start, standard and unattended modes, a git-safety check, living docs and five helper agents. Switch house-rules off before switching this on."
    },
```

Change the top-level `description` by adding this sentence at its end:
` lean-rules is a small replacement for house-rules; switch one off before using the other.`

Nothing else in the file changes. The `renames` field is not used (the user chose option 3a, not 3b).

## plugin.json (exact)

```json
{
  "name": "lean-rules",
  "description": "A small, fast plugin: the user's rules at every session start, standard and unattended modes, a git-safety check, living docs and five helper agents.",
  "version": "0.1.0"
}
```

No `author` field (the plugin is for anyone; Documentation agent proposal D-DOC-9). Only `name` is
required (plugins reference). `version` matters: `claude plugin update` compares versions, so
**every change to a shipped file bumps `version`** (patch number for fixes, minor for new behaviour).
The repo's `tools/check_plugin_version_bump.py` checks only house-rules (`PLUGIN_ROOT` at its line 29),
so for lean-rules this is a written rule in the landing doc.

## Naming check

`lean-rules` does not start with `claude-` or `anthropic-` (an error) and does not contain the word
`claude` (a warning) — plugins reference, research log C.1.

## Edge cases

| Case | Result |
|---|---|
| Both plugins on | Two rule sets, two loops, two git guards. Not supported; the landing doc says switch house-rules off |
| Duplicate `name` in marketplace | An error per the marketplace reference; there is none |

## How it is tested

In `lean-rules/tests/test_lean_rules.py`:

- M1: `.claude-plugin/marketplace.json` parses; exactly one entry has `name` `lean-rules`, with
  `source` `./lean-rules/plugins/lean-rules`.
- M2: that `source` folder exists and holds `.claude-plugin/plugin.json` whose `name` is `lean-rules`.
- M3: all `name` values in `plugins` are unique.

## Sources

- Plugins reference, https://code.claude.com/docs/en/plugins-reference (manifest at
  `.claude-plugin/plugin.json`, only `name` required, other files at plugin root), fetched 2026-12-08.
- Marketplace reference (research log C.1: `name`, `owner`, `plugins` required; each entry `name` and
  `source`; duplicates are an error).
- `.claude-plugin/marketplace.json` as read in this session.
- The user's decisions 1, 2, 3 (research log F).
