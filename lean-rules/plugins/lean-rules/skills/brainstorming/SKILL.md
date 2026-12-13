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
