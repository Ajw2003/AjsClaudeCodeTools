# System: living-docs-skill

Status: specified, not built (0%). Roadmap row: F6.

## In plain words

Every project that uses lean-rules keeps a small set of documents up to date as it grows. "Living"
means they are changed whenever the project changes, not written once and left. The rules text lists
the files. This skill holds the exact format of each file, and Claude loads it only when it is writing
or fixing those docs.

A "skill" is a folder with a `SKILL.md` file. Claude Code keeps only its short description in context
all the time; the full text loads only when it is used (skills docs, research log C.4).

## The documents (in the project that uses the plugin)

| File | Holds | Updated when |
|---|---|---|
| `docs/landing.md` | What the project is, and where everything is | The project's shape changes |
| `docs/roadmap.md` | Every feature: done-criteria, percent complete, depends on | A criterion is checked, or a feature is added |
| `docs/systems/<feature>.md` | One per feature: how it works | That feature changes |
| `docs/learnings.md` | Key things learned, with sources | Something is learned |
| `docs/decisions-log.md` | Every decision, both modes | A decision is made |
| `CHANGELOG.md` | What changed, by date | Anything is changed |
| `docs/handoff.md` | Where work stands and the exact next step | At the end of any reply that changed files (the reminder hook nudges) |
| `docs/research/<date>-<topic>.md` | Research logs | Each Research step |
| `docs/reviews/<date>-<topic>.md` | Reviewer reports | Each review |

`CHANGELOG.md` rule: if the project already has a `CHANGELOG.md` at its top folder, use that file.
Otherwise create `CHANGELOG.md` at the top folder. (Documentation agent proposal D-DOC-7.)

No second "plain English" copy of any doc (the user's decision 10): the docs themselves are written
plainly.

## Files

| File | Size budget |
|---|---|
| `lean-rules/plugins/lean-rules/skills/living-docs/SKILL.md` | ≤ 4,800 bytes |

## SKILL.md (exact text)

````markdown
---
name: living-docs
description: Formats for the project's living docs - landing, roadmap with done-criteria and percent complete, one system doc per feature, learnings, decisions log, changelog and handoff note. Use when creating or updating any of them.
---

# Living docs

All docs are plain English: short sentences, no jargon, every term defined before use, nothing left to guess. Cite sources as `path:line` or a full URL. Never keep a second "plain" copy. Edit in place; never delete history in the decisions log or changelog.

## docs/landing.md
1. What this is: one paragraph.
2. Status: one line per feature with its percent (copied from the roadmap).
3. Where everything is: a table of every doc and every main code folder, one line each.
4. How to run, test and build: exact commands.

## docs/roadmap.md
A table, one row per feature:
| # | Feature | Done-criteria | % complete | Depends on |
- Done-criteria: numbered, each testable by someone who was not there ("`npm test` passes", not "works well").
- % complete = criteria checked and passing ÷ all criteria × 100, rounded down. A criterion counts only once it was actually checked.
- If a criterion changes, keep the old wording struck through, with the date and the decision that changed it.

## docs/systems/<feature>.md
1. In plain words: what it does and why.
2. Spec: files, inputs, outputs, messages, limits.
3. Edge cases.
4. How it is tested.
5. Known gaps.

## docs/learnings.md
`## YYYY-MM-DD - <title>` then: what was learned, the source, what it changes.

## docs/decisions-log.md
Append only. One entry per decision, in both modes:
```
## YYYY-MM-DD - <title>
- Mode: standard | unattended
- Decided by: the user | the Manager | <agent> proposal, needs the user's approval
- Decision:
- Why:
- Options considered:
- Can be undone: yes | no
```

## CHANGELOG.md
Use the existing top-level CHANGELOG.md, else create one there. Newest first:
```
## YYYY-MM-DD
- Added | Changed | Removed | Fixed: <what>, <where>
```

## docs/handoff.md
Rewritten in place, kept under 60 lines, with these sections in this order:
1. Last updated: date, time, and which step of the loop.
2. Goal: the current goal in one or two lines.
3. Mode: standard or unattended; for standard, which approval is awaited.
4. Done: finished items, with links.
5. In progress: the exact file and step.
6. Next step: the exact first action for whoever picks this up.
7. Waiting on the user: questions, with lettered options.
8. Where things are: branch, key files, test command.
9. Watch out: anything surprising.

## Starting docs in a project that has none
Create all seven files above with their headings. An empty section says "None yet." Add every existing feature to the roadmap at its honest percent.
````

## Edge cases

| Case | Result |
|---|---|
| Project already has other docs (for example a README) | Keep them. Link them from `docs/landing.md` |
| Project has an older docs layout (for example numbered tiers) | Do not move files without the user's approval (standard mode). In unattended mode, link the old files from `docs/landing.md` and log the decision |
| Tiny project, one feature | All seven files still exist; each is short |

## How it is tested

In `lean-rules/tests/test_lean_rules.py`:

- L1: `skills/living-docs/SKILL.md` exists, has frontmatter with `name: living-docs` and a
  `description` of ≤ 300 characters.
- L2: it contains each of these headings: `## docs/landing.md`, `## docs/roadmap.md`,
  `## docs/systems/<feature>.md`, `## docs/learnings.md`, `## docs/decisions-log.md`, `## CHANGELOG.md`,
  `## docs/handoff.md`.
- L3: the handoff section names all nine sections in order (match the strings `Last updated`, `Goal`,
  `Mode`, `Done`, `In progress`, `Next step`, `Waiting on the user`, `Where things are`, `Watch out`).
- L4: it contains the percent formula text `÷ all criteria × 100, rounded down`.
- L5: size ≤ 4,800 bytes.

## Size and speed budget

- About 250 characters of description always in context. Body loads on use. 0 ms hook time.

## Sources

- Skills, https://code.claude.com/docs/en/skills (descriptions always loaded; body on use; keep under
  500 lines), fetched 2026-12-08; research log C.4.
- The user's decisions 8, 8b and 10 (research log F, F.1).
- Old skill reused for ideas: `claude-house-rules/plugins/house-rules/skills/project-docs/SKILL.md`
  (acceptance criteria must actually be checked; changed criteria stay visible).
