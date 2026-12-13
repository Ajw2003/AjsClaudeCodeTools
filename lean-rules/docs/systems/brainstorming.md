# brainstorming (F12)

Status: built 2026-12-13 together with D-LOOP-18, which changes this spec: research needs no approval (the gate moves to `brainstorming` when research returns), BRAIN-EARLY is dropped (an early "1" is silent), and only the design and the end of the loop need approval. Where this doc and decisions-log D-LOOP-18 disagree, D-LOOP-18 wins. Was: specified 2026-12-13, not built. Decision: decisions-log.md D-BRAIN-1. Gate changes, tests, caps and the version: [loop-enforcement.md](loop-enforcement.md) section "Change set 2026-12-13". Done-criteria and percent: [roadmap.md](../roadmap.md) F12.

## In plain words

Today the loop jumps from approved research straight to writing specs, so the user's real wants are guessed. A new stage, `brainstorming`, sits between them. The Manager (the main Claude) talks with the user in chat, one question at a time, picks the approach with them, writes a design doc, has a fresh reader try to break it, and stops for the user's approval. Only then does documentation start.

The loop becomes: research → approval → brainstorming → approval → documentation → approval → implementation → approval → reviewer.

Idea source: the brainstorming skill in obra/superpowers (MIT licence, commit `522986dabe61efd8bee711a6ffe30df679cf6195`, https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195/skills/brainstorming). The framework here is our own wording; no text was copied (D-BRAIN-1 H1). Read for it: that skill's `SKILL.md` (355 lines), `builder-check-prompt.md`, `visual-companion.md` (research logs `docs/research/2026-12-13-lean-rules-brainstorm-e2-extras.md`).

Terms. Manager: the main Claude. Stage: where the gate says the loop is. Gate: `scripts/loop-gate.sh`. Design doc: the file `docs/design/YYYY-MM-DD-<topic>-design.md` in the project being worked on. Builder: whoever writes specs from the design (the documentation agent). Builder check: a fresh agent reads only the design and lists what it would still have to guess. Mockup: an HTML file the Manager writes and the user opens.

## Decisions this spec follows (the user's, final)

- A1 The Manager runs brainstorming in its own chat with the user (agents cannot talk to the user). No new agent.
- B1 The gate makes it a real stage with its own approval stop.
- C1 Design doc at `docs/design/YYYY-MM-DD-<topic>-design.md`.
- D2 Unattended: it still runs, with no questions to the user; the Manager picks and logs every choice.
- E2 Builder check kept (reusing `lean-rules:reviewer`). Visual companion rewritten smaller: no server, no live clicks, HTML files the user opens.
- F1 Caps raised (numbers in loop-enforcement.md "Limits and caps").
- G1 Changelog: `lean-rules/docs/CHANGELOG.md`. H1 Own wording, cite the source.

## Files

New, shipped: `lean-rules/plugins/lean-rules/skills/brainstorming/SKILL.md` (exact text below; limit 7,000 bytes). It is the only place the Manager reads the framework; this doc holds the same text once, below.

Changed, shipped: `rules/rules.md`, `scripts/loop-gate.sh`, `agents/reviewer.md`, `agents/documentation.md`, `scripts/unattended.sh` (one word), `.claude-plugin/plugin.json`. Exact edits: loop-enforcement.md "Change set 2026-12-13".

Written at run time, in the project being worked on, never shipped:
- `docs/design/YYYY-MM-DD-<topic>-design.md` (the design doc).
- `docs/design/mockups/YYYY-MM-DD-<topic>-<n>.html` (mockups, only when offered and accepted).
- Draft for the builder check, outside the project: `/tmp/brainstorm/<topic>-design.md` (any temp folder outside the project).
- Choices in `docs/decisions-log.md` (unattended mode).

## How the stage works

- Stage name `brainstorming`; it has no stage agent. Position: after `research`, before `documentation` (stage table in loop-enforcement.md).
- It starts when the user approves research: the gate prints BRAIN-ADV, the Manager loads the skill `lean-rules:brainstorming` and follows its steps.
- The gate knows it is done when the Manager saves a file matching `docs/design/<name>-design.md` (project root, no sub-folder) with the Write or Edit tool. That sets `done` = 1. The user's approval (`1` or a message starting `approve`) then moves the stage to `documentation`. Exact rule: loop-enforcement.md "pre step 5a".
- The Manager spawns `lean-rules:reviewer` (builder check) or `lean-rules:research` (a narrow look-up) at this stage; both are allowed and change no state. `lean-rules:tester` is allowed as at every stage.
- The Manager still may not read project source. A missing fact about the code is a narrow `lean-rules:research` run, not a read.

## How the Manager enters it

Normal: the user answers `1` or "approve" after research. The gate prints BRAIN-ADV. The Manager loads the skill and sends its first brainstorming message (step 1 of the skill, then the first question or the approaches).

When the user starts brainstorming before research (a fresh session, or any time the stage is `research`). Exactly:
1. The Manager does not run steps 3-5 of the skill, and it does not save a design doc. Chat is not gated, so nothing blocks it; the rule is the Manager's.
2. If the stage is `research 0` (research not done or not started): the Manager sends this one message, with the brackets filled in, then spawns `lean-rules:research` in the same turn: `The loop starts with research, then you approve, then we brainstorm. I am running a narrow research now on: [one line: what exists in the project and docs, constraints and prior art for your idea]. Your idea, as you said it: [their words].` The research brief holds the same two items and nothing else.
3. When research returns: the Manager gives the short summary and numbered options (1 Approve, 2 Ask research for something else). On `1` the gate moves to `brainstorming` and the Manager starts the skill. Its first message repeats the user's idea in one sentence, so nothing the user said is lost.
4. If the stage is `research 1` (research already returned, waiting): the Manager sends only `Research is done. Approve it (1) and we start brainstorming.` with the usual numbered options. It spawns nothing.
5. If the stage is already `brainstorming`: the user is in the right place; continue (or revise the doc; a saved doc stays `done` = 1).
6. If the stage is `documentation`, `implementation` or `review`, and the user wants to brainstorm something new or redo the design: the Manager says `The loop is at [stage]. Brainstorming again means research runs first and you approve it again.` with options 1 Yes, restart at research; 2 No, continue [stage]. Only on `1` does it spawn `lean-rules:research` (the gate moves back to `research 0 0 0`, a backward spawn, Spawn check step 6). Brainstorming cannot be re-entered directly; there is no stage-jump (loop-enforcement.md Edge cases).
7. Unattended: research runs, the gate advances to `brainstorming 0 1 0` when it returns, the Manager brainstorms with no questions (section "Unattended" in the skill text).

## SKILL.md (exact text, byte for byte)

File: `lean-rules/plugins/lean-rules/skills/brainstorming/SKILL.md`. Frontmatter has `name` and `description` only (as `skills/visual-check/SKILL.md:1-4`). The text below, from the first `---` to the last line, is the file. Hand count about 6,500 bytes (counted by eye, not measured); limit 7,000 (test B4).

````markdown
---
name: brainstorming
description: Brainstorming step of the Iteration Loop. The Manager runs it in chat with the user after research returns and before specs. Use when the stage is brainstorming or the user asks to brainstorm. Ends in a design doc the user approves.
---

# Brainstorming

You, the Manager, run this yourself, in chat with the user: no agent can talk to the user. The loop stage is `brainstorming`. It ends when the design doc is saved and the user approves it. Idea from obra/superpowers (MIT, commit 522986d); the wording is our own.

## Starting early
Only at stage `brainstorming`. If the user wants to brainstorm earlier: at stage research, send "The loop starts with research, then we brainstorm. I am running a narrow research now on: [what exists, constraints, prior art for the idea]. Your idea, as you said it: [their words]." and spawn lean-rules:research with just those two items; when it returns, the stage is brainstorming. At a later stage, say the loop is at [stage], that brainstorming again means research runs first, and offer 1 Yes, restart at research; 2 No, continue [stage]. Ask no brainstorming questions before the stage is `brainstorming`.

## Steps, in order
1. Read first. Read the approved research and docs/. Never ask what they already answer, and never reopen what the user decided. If a fact about the code is missing, spawn lean-rules:research with one narrow question.
2. Size it. Small = the whole design fits in 150 words and touches one feature. Otherwise full. A small design skips steps 7 and 8.
3. Ask one question at a time, and only when the answer changes what gets built and neither the request nor the project answers it. Plain words. Cover as needed: what it is, why now and what success looks like, goals, non-goals, anti-goals (what would make it worse even if it works), prior art, how it works today, details the user cares about. When there are choices, give lettered options with your pick marked.
4. Approaches. In a message of their own, give 2-3 real alternatives (drop the weak ones): what each is, what it gains, what it costs. Recommend one and say why. Ask which.
5. Show the design in chunks of about 200 words. After each chunk ask what is wrong or missing, and fix it before the next chunk.
6. Mockups, only if how it looks or lays out is the user's call. Offer once, in a message of their own: "Want mockups? I will save HTML files for you to open." If no, do not offer again unless the user raises it. If yes: write each mockup as one self-contained file (inline CSS, no scripts, no network) at docs/design/mockups/YYYY-MM-DD-<topic>-<n>.html, give the user its path, and take their answer in chat. Never start a server. If the user cannot open files (cloud session), draw the layout as text boxes instead.
7. Draft (full designs). Write the design with the template below to a temp folder outside the project, for example /tmp/brainstorm/<topic>-design.md. Do not save it under docs/ yet: the gate reads that save as "done".
8. Builder check (full designs). Spawn lean-rules:reviewer with exactly: "Builder check. Read only <draft path>. You must write specs from it and cannot talk to its author. Reply with only the questions you still need answered: places where a wrong guess would change what gets built. One line each, with why. Most important first. Skip what the doc leaves to the builder, and wording. If none, reply exactly: nothing important left." Sort each question into a pile. Answered: the chat or project already answers it; put the answer in the draft. Minor: a sensible builder could decide it; decide it and mark it "(Manager's call)". Theirs: only the user can answer and it changes what gets built; ask all of these in one message, most important first. That is the only question round of the check. Put the answers in the draft and the result in section 7.
9. Save. Write the design doc to docs/design/YYYY-MM-DD-<topic>-design.md (<topic>: lowercase letters, digits, hyphens). For a small design this is the first write.
10. Hand over. Give a short plain summary, the doc path and numbered options: 1 Approve, 2 Change the design. Spawn nothing and start no specs until the user answers 1 or "approve".

## Design doc template
Small design: sections 1, 4 and 5 only, one or two lines each.
```
# Design: <topic>
Date: YYYY-MM-DD. Mode: standard | unattended. Size: short | full.
## 1 Intent
What it is, why now, what success looks like.
## 2 Goals, non-goals, anti-goals
## 3 Constraints
From research, docs and decisions; cite path:line.
## 4 Approaches
Each: what, gains, costs. Then "Recommended: <name>, because ...".
## 5 Decided
The chosen approach and every detail settled. Tag each (user) or (Manager's call).
## 6 Left to the builder
What the documentation agent may decide.
## 7 Builder check
"nothing important left", or each question with its answer and its pile.
```

## Unattended
Ask the user nothing. Do steps 1 and 2, then decide steps 3 to 5 yourself: pick the approach and write down every choice in docs/decisions-log.md (Mode: unattended, Decided by: the Manager). Skip step 6. Do steps 7 to 9; settle the Theirs pile yourself and log it. Skip step 10: the gate moves on when the doc is saved.
````

Why the draft sits outside the project (step 7): the gate sets `done` = 1 at the first save under `docs/design/`. Saving the final doc only after the check keeps `done` = 1 meaning "ready for the user".

Why these choices (each is a D-BRAIN-1 proposal): chunk size 200 words; small = 150 words and one feature; draft in a temp folder; mockups in `docs/design/mockups/`; section list of the template; the exact brief to the reviewer.

## Mockups (the rule, once)

No server, no browser control, no clicks read back. The Manager writes plain HTML files (skill step 6); the user opens them in their own browser and answers in chat. Offered only when the look or layout is the user's decision, once, never in unattended mode. Saved under `docs/design/mockups/`; the gate does not treat them as the design doc (the design-doc test allows no sub-folder). The superpowers companion (6 files, 66,673 bytes: guide, `start-server.sh`, `stop-server.sh`, `server.cjs`, `frame-template.html`, `helper.js`; research log, E2 follow-up) is not copied.

## Builder check (the rule, once)

Runs for full designs only; a small design skips it. The reviewer is reused, not a new agent: `agents/reviewer.md` gains one line (exact text in loop-enforcement.md). The reviewer reads only the draft and returns ranked questions or exactly `nothing important left`. It has the `Write` tool and can read the project; "read only the draft" and "no report file, no FINAL line" are instructions, not enforced (Known gaps). The gate lets the Manager spawn the reviewer at stage `brainstorming` and changes no state. The Manager sorts the questions into Answered, Minor and Theirs (skill step 8); Theirs go to the user in one message, the only question round.

## Edge cases

- The user answers `1` before the design is saved (`brainstorming 0`): the gate prints BRAIN-EARLY and nothing advances.
- The user wants changes after the doc is saved (`brainstorming 1`): any prompt that is not an approval prints WAIT; the Manager edits the doc (stays `done` = 1) and hands over again.
- The Manager writes the doc to `docs/design/` too early (before the check): the gate cannot tell; the user approves only what the Manager hands over. Listed under Known gaps.
- A project with no `.git`: the root is the `cwd` (Path normalisation step 5); `docs/design/` is relative to it.
- A design doc already exists for the topic: the Manager overwrites it by Edit or Write; the date in the name stays the day brainstorming started.
- `docs/design/` does not exist: the Write tool creates it.
- The user brainstorms a second topic in the same session: the stage is `documentation` or later, so the entry rule 6 applies.

## How it is tested

Gate cases E301-E346 (group V), skill cases B1-B6, reviewer case A10, changed structure and old cases: all listed in loop-enforcement.md "Change set 2026-12-13", "Tests". Live checks LC18-LC21 in the same section.

## Known gaps

- The gate sees the save, not the quality: a design doc saved early or empty still sets `done` = 1. The user's approval is the only real check. The Manager is told (skill step 7) to save last.
- A save under bypass (`bypass` = 1) does not set `done`; the Manager saves again on the next turn.
- The builder check is not enforced: the gate cannot tell whether the Manager ran it. The skill says to.
- The reviewer can read the whole project and has `Write`; the "read only the draft" line is advice.
- Only `docs/design/` at the project root counts. In a project whose docs folder is nested (`lean-rules/docs/design/x-design.md`), the save is not seen; the Manager uses the root `docs/design/` (C1 says "in the project being worked on").
- Cloud sessions: a mockup file is on the sandbox disk; the user may not be able to open it. The skill's fallback is text boxes.
- The research logs for this feature could not read `scripts/loop-gate.sh` (the gate denies the Manager and the research agent). Every statement about the gate's present code comes from loop-enforcement.md; the Implementation agent, which may read it, checks each against the script and reports any difference before changing anything.

## Sources

- `docs/research/2026-12-13-lean-rules-brainstorm-e2-extras.md` (builder check and visual companion, commit 522986d).
- Research log of the same date, scratchpad copy `research-brainstorm.md` (superpowers `SKILL.md` steps, lines 19-60, 135-142, 190-201, 224-241, 264-321; lean-rules file map). Findings used: one question at a time (lines 135-142), approaches with a recommendation (190-201), playback in chunks of 200-300 words (224-241), design doc contents (264-285), builder check three piles (287-304), hard gate before building (306-321).
- `lean-rules/docs/systems/loop-enforcement.md` (stage table 140-147, spawn check 203-212, approval 292-300, state regex 128).
- `lean-rules/plugins/lean-rules/skills/visual-check/SKILL.md:1-4` (skill frontmatter form), `agents/reviewer.md` (report format), `agents/documentation.md:10`.
