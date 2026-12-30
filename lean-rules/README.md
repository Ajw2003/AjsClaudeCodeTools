# lean-rules

**A small Claude Code plugin that loads your rules at every session start, adds four slash commands and six helper agents, and blocks risky git and file commands, telling Claude a safe way instead.**

Version 0.4.1. Status and what is not yet checked are at the bottom.

## At a glance

```mermaid
flowchart LR
  S[Session starts] --> R[Rules text loaded]
  R --> P[You type your first prompt]
  P --> Q[Claude asks: here or away? loop or no loop?]
  Q --> M{Your answer}
  M -->|here, loop: the default| STD[Standard mode: you approve the design and the end]
  M -->|away, loop| UN[Unattended mode: no approval stops]
  M -->|no loop| NL[Claude works directly, no stages]
  NL --> G
  STD --> G[git-guard checks every shell command]
  UN --> G
  G --> E[Reply ends: handoff reminder]
```

| You want to | Use |
|---|---|
| Read the coding standards | `/lean-rules:coding-standards` |
| Write or update the project docs | `/lean-rules:living-docs` |
| Check how a page or screen looks | `/lean-rules:visual-check` |
| Brainstorm a design with Claude | `/lean-rules:brainstorming` (it also starts by itself after research) |
| Skip the approval stops, or the whole loop, for this session | answer the question Claude asks at the start; to change it later, just say so ("turn the loop off") |
| Use a bigger model for one agent | say `use Opus for the reviewer` |

## Slash commands

There are exactly three. Each one is a **skill**: a short instruction sheet that Claude only reads when it is needed, so it costs nothing until used. The list was read from a real Claude Code session with the plugin loaded (2026-12-08).

| Command | What it does | Cost when used |
|---|---|---|
| `/lean-rules:coding-standards` | Loads the coding rules for all code, plus C# and Unity, and web (HTML, CSS, JavaScript, TypeScript, Node). A file's existing style wins. | about 2,100 tokens |
| `/lean-rules:living-docs` | Loads the formats for the project docs: landing, roadmap, one system doc per feature, learnings, decisions log, changelog and handoff note. | about 910 tokens |
| `/lean-rules:visual-check` | Loads the screenshot check: write criteria first, take four screenshots (phone and desktop, light and dark), have the reviewer agent judge them. | about 480 tokens |

**How to use one:** type the command in the Claude Code prompt and press Enter. Claude then follows that sheet for the rest of the task.

Claude also loads a skill by itself when your task matches its description. You do not have to type the command.

Claude Code's own commands, such as `/agents` and `/plugin`, still work as usual. This plugin adds no others.

## Phrases that change behaviour

These are not slash commands. Type them inside a normal prompt. There are no mode phrases: Claude asks how the session should run (here or away, loop or no loop) on your first message, and you answer with a number or in your own words.

| Phrase | Where | What happens |
|---|---|---|
| `use Opus for the reviewer` | anywhere in the prompt | The reviewer agent runs on Opus instead of its default. Any agent and model work the same way. |

## The five agents

Claude, called the **Manager** here, starts them. In standard mode the Manager stops for your approval between steps. You can also ask for one by name, for example "use the research agent to find the options".

| Agent | Job | Default model |
|---|---|---|
| `lean-rules:research` | Finds things out. Cites every source and writes a full log to a file. | haiku |
| `lean-rules:documentation` | Writes precise specs and living docs from the approved research. | sonnet |
| `lean-rules:implementation` | Builds exactly what the approved docs say. Makes no design decisions. | sonnet |
| `lean-rules:reviewer` | Checks a plan or build against your prompt and the docs. Gives Final Pass or Fail. | sonnet |
| `lean-rules:helper` | Does repetitive bulk work the Manager has fully specified. | haiku |

The reviewer was Opus at first. It is Sonnet now to cut cost. Ask for Opus when a review needs more compute.

## Modes

**Standard mode** is the default. Work runs through five steps, and you approve twice: the design, and the finished build.

```mermaid
flowchart LR
  A[Research] --> H[Brainstorming with you]
  H --> I{You approve the design}
  I --> C[Documentation]
  C --> E[Implementation]
  E --> G[Reviewer: Pass or Fail]
  G -->|Fail, up to 3 rounds| E
  G -->|Pass| F{You approve once}
```

Brainstorming has no agent. Claude runs it in chat with you (skill `lean-rules:brainstorming`): one question at a time, two or three approaches with a recommendation, then a design doc in `docs/design/`. A fresh reviewer reads the design first and lists what it would have to guess. After you approve the design, Claude decides unclear points itself, logs each one in `docs/decisions-log.md` and lists them at the final approval. It stops early only if a question would change the approved design or an action cannot be undone. If the review still fails after 3 fix rounds, Claude stops and shows you what is left.

**Unattended mode** skips both approval stops. Answer "away" (option 2 or 4) to the question Claude asks at the start; it lasts for the session, and you can change it any time by saying so. Until you answer, a session runs attended with the loop on. Claude brainstorms without questions, decides alone, logs every decision in `docs/decisions-log.md`, and ends each goal with a plain summary of what it decided without you. Permission prompts and the git-guard still apply.

## What runs by itself

| When | What | You see |
|---|---|---|
| Session start | The rules text (about 3,000 characters) is added to the session. | Claude follows the rules. |
| You send a prompt | The loop gate: on your first prompt it tells Claude to ask the mode question; your next short reply is recorded as the answer. Text from agent reports never counts. | The question, then one line saying what was recorded. |
| Before any Bash or PowerShell command | The git-guard reads the command. | Nothing for safe commands; a block with a safe alternative for risky ones. You are never asked to approve a command. |
| A reply ends | The handoff reminder. If files changed since `docs/handoff.md` was updated, Claude is told to update it. | Claude updates the handoff note. |

The always-on cost is about 513 tokens per session.

## Git safety: the git-guard

The git-guard never asks you to approve a command: a long command is not something you can judge at a glance. It blocks these, and its message tells Claude a safe way to do the same job (for example: push to a new branch, add a new commit, move a file to a backup folder, use the Write tool):
- a force-push, deleting a branch or tag, or rewriting history,
- throwing away uncommitted changes,
- deleting a file that is not committed,
- overwriting or moving onto a file that is not committed (`>`, `mv`, `cp`, `tee`, and PowerShell equivalents).

It **blocks** any commit while the current branch is `main`. Nothing turns it off, unattended mode included.

When it cannot follow a command, for example after a `cd` into a folder it cannot resolve, it blocks instead of staying quiet. Text inside a heredoc (`cat > f <<EOF ... EOF`) is data and is not checked, unless a shell reads it (`bash <<EOF`). Files in Claude Code's own scratchpad folder are free to overwrite. If you really want a blocked command run, run it yourself.

**It is a safety net, not a sandbox.** It reads commands as text, so some forms get past it. The open gaps are listed under "Known gaps" in [docs/systems/git-guard.md](docs/systems/git-guard.md). You accepted them on 2026-12-08 and may revisit them.

## Install and remove

Lean-rules lives in the `aj-house-rules` marketplace. These commands need lean-rules to be on the `main` branch.

```bash
claude plugin marketplace update aj-house-rules
claude plugin install lean-rules@aj-house-rules
```

To remove it:

```bash
claude plugin uninstall lean-rules@aj-house-rules
```

Restart Claude Code after installing or removing a plugin.

## Check that it works

From the repo root:

```bash
python lean-rules/tests/test_lean_rules.py
```

The last line should read `RESULT: PASS (156 cases)`. The suite does not start Claude Code.

## Where the docs are

| Question | File |
|---|---|
| What is built and how far along is it? | [docs/landing.md](docs/landing.md) and [docs/roadmap.md](docs/roadmap.md) |
| How does each part work? | [docs/systems/](docs/systems) |
| Why was something decided? | [docs/decisions-log.md](docs/decisions-log.md) |
| What did we learn? | [docs/learnings.md](docs/learnings.md) |
| Where did the last session stop? | [docs/handoff.md](docs/handoff.md) |

## Status

- Built and tested: 156 test cases pass, and CI was green on the pull request.
- Checked in a throwaway Claude Code config from a local copy: it installs (0.1.0, 3 skills, 5 agents, 4 hooks).
- **Not yet checked:** an install from GitHub on a clean machine, Windows, and live check 3 in a live session (a force-push is blocked and Claude takes the safe way without asking you).
- The last independent review (round 3) was Final Fail. Its findings were fixed. You accepted the remaining gaps as a safety net.
