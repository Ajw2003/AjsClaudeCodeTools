# living-docs-skill (F6)

Status: specified, 0%.

## Plain summary

Every project using lean-rules keeps a small set of docs current as it grows. The rules text lists them; this skill holds their formats and loads only when Claude writes them. (A skill = a folder with `SKILL.md`; only its description sits in context until used.)

No second "plain" copy of any doc (user decision 10): the docs are written plainly.

## Files

`lean-rules/plugins/lean-rules/skills/living-docs/SKILL.md` — ≤ 3,000 bytes.

## SKILL.md (exact)

````markdown
---
name: living-docs
description: Formats for the project's living docs - landing, roadmap with done-criteria and percent complete, one system doc per feature, learnings, decisions log, changelog and handoff note. Use when creating or updating any of them.
---

# Living docs

All docs are plain English: short sentences, no jargon, every term defined before use, nothing left to guess, each thing said once. Cite sources as `path:line` or a full URL. Never keep a second "plain" copy. Edit in place; never delete history in the decisions log or changelog.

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
Rewritten in place, under 60 lines, these sections in order:
1. Last updated: date, time, and which step of the loop.
2. Goal: one or two lines.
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

Measured: 2,743 bytes.

## Paths used elsewhere

`docs/research/<YYYY-MM-DD>-<topic>.md` (research agent), `docs/reviews/<YYYY-MM-DD>-<topic>.md` (reviewer), `docs/visual/<feature>/` (visual-check). CHANGELOG rule (top-level, existing one reused) is proposal D-DOC-7.

## Edge cases

- Project already has other docs: keep them; link from `docs/landing.md`.
- Project has a different docs layout: standard mode asks before moving files; unattended links them from `docs/landing.md` and logs the decision.

## Tests

- L1 frontmatter `name: living-docs`, description ≤ 300 chars.
- L2 headings present: `## docs/landing.md`, `## docs/roadmap.md`, `## docs/systems/<feature>.md`, `## docs/learnings.md`, `## docs/decisions-log.md`, `## CHANGELOG.md`, `## docs/handoff.md`.
- L3 handoff section names, in order: `Last updated`, `Goal`, `Mode`, `Done`, `In progress`, `Next step`, `Waiting on the user`, `Where things are`, `Watch out`.
- L4 contains `÷ all criteria × 100, rounded down`.
- L5 ≤ 3,000 bytes.

## Budget

~250 chars of description in context; body on use; 0 ms.

## Sources

- https://code.claude.com/docs/en/skills — descriptions always loaded, body on use, keep under 500 lines (fetched 2026-12-08).
- User decisions 8, 8b, 10.
