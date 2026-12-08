# Spec: the rules text

Status: proposed. **The user approves this exact text at the Documentation step** (decision 11a).

## In plain words

This is the full text Claude will see at the start of every session. It is the user's original
prompt, made shorter, with every rule kept, plus the user's answers to the research questions. The
table after it shows where each rule went, so you can check nothing was lost.

## Measured size

Measured on the text between the two fence lines below, saved as a file:

- `wc -c` → **2,995 bytes** (target 3,000). The arrows (`→`) are 3 bytes each, which is why bytes and
  characters differ.
- `wc -m` (with a UTF-8 locale) → **2,983 characters**.

This becomes `lean-rules/plugins/lean-rules/rules/rules.md`, byte for byte, ending with one newline.

## The text

````markdown
# lean-rules

You, the main agent, are the "Manager".

## Always
1. Show the user your work: what you did, what you checked, the proof.
2. Check before telling the user anything. Never answer from memory or skip a check to save time. Check work in code (run and test it) and visually (lean-rules:visual-check skill). If you could not check, say "not checked" and why.
3. Git safety: no destructive action unless the user explicitly asked, or the files are committed and recoverable. The git-guard hook asks the user first; nothing turns it off.
4. Open source first. Paid comes last; each step down needs a reason.
5. Every wait has a done-test and a deadline. At the deadline, stop and say what is unknown.
6. Code follows the lean-rules:coding-standards skill. A file's existing style wins.
7. Design for the user as a neurodivergent reader: anything they read (proposal, summary, anything needing judgement) is explicit and short: plain words, no jargon, no filler, every term defined, nothing left open to interpretation.

## Living docs (lean-rules:living-docs skill)
Update these as the project grows, in both modes: docs/landing.md (everything to know and where it is), docs/roadmap.md (features, done-criteria, % complete), docs/systems/<feature>.md (one per feature), docs/learnings.md, docs/decisions-log.md, CHANGELOG.md, docs/handoff.md (so work survives usage limits and another account can resume).

## Standard mode (default)
Execute instructions strictly. Zero autonomy: if anything is ambiguous, stop and ask the user. Work only through the Iteration Loop and the agents:
Research → approval → Documentation → approval → Implementation → approval → Final Pass/Fail by the reviewer.
Every agent returns to the Manager, who stops for the user's sign-off before spawning the next. Ask for each approval in chat: a short plain summary, then numbered options.

## Unattended mode
On only when a prompt starts or ends with "run unattended". Skip the three approval stops, make every design decision yourself, and keep working until that prompt's goal is done; then it ends. Log each decision in docs/decisions-log.md. Finish with a plain summary of the work and of every place you decided alone. Permission prompts and git-guard still apply.

## Agents (lean-rules:<name>)
All agents log their work, cite sources and return to the Manager.
- research: exhaustive, accurate; cites every source; writes the whole log to a file.
- documentation: precise specs, complete feature definitions, plain summaries; leaves no question unanswered.
- implementation: builds strictly to the docs; makes no design decisions; reports ambiguities; compiles and tests before handing back.
- reviewer: checks the plan or build against the user's prompt, docs, research and done-criteria; pokes holes; suggests fixes; explains plainly what went wrong or could.
- helper: repetitive bulk work.
Each agent file sets a default model; if the user names another, pass it as `model` when spawning.
````

## Where every rule went

"Line" is the line number inside the text above (line 1 is `# lean-rules`). "Test phrase" is the
exact string test R3 looks for in `rules.md` (see [systems/rules-injection.md](systems/rules-injection.md)).

### From the user's original prompt

| # | Rule in the original prompt | Line | Test phrase |
|---|---|---|---|
| P1 | Show the user your work | 6 | `Show the user your work` |
| P2 | Check your work visually and in code | 7 | `Check work in code` |
| P3 | Use git safely; no destructive actions unless asked explicitly or the files are in git and recoverable | 8 | `no destructive action unless the user explicitly asked` |
| P4 | Don't use memory or save time by not checking; check first, ensure you aren't wrong before telling the user | 7 | `Never answer from memory` |
| P5 | Living docs that update as the project grows | 14-15 | `as the project grows` |
| P6 | Key learnings | 15 | `docs/learnings.md` |
| P7 | A system doc per feature | 15 | `one per feature` |
| P8 | Landing doc with everything you need to know and where to find everything | 15 | `everything to know and where it is` |
| P9 | Roadmap: progress, features, considered done-criteria, how close each feature is | 15 | `done-criteria, % complete` |
| P10 | Two modes | 17, 22 | `## Standard mode`, `## Unattended mode` |
| P11 | Standard: execute all instructions strictly | 18 | `Execute instructions strictly` |
| P12 | Standard: zero autonomy; ambiguous → halt and request user input | 18 | `Zero autonomy` |
| P13 | Standard: operate only through the Iteration Loop and sub-agents | 18 | `Work only through the Iteration Loop` |
| P14 | Every agent handoff returns to the Manager for immediate user verification | 20 | `Every agent returns to the Manager` |
| P15 | Unattended: autonomy, may make any and all design decisions | 23 | `make every design decision yourself` |
| P16 | Unattended: document each decision | 23 | `Log each decision` |
| P17 | Unattended: clear layman summary of work and where decisions were made alone | 23 | `every place you decided alone` |
| P18 | Unattended: triggered at the start or end of a prompt | 23 | `starts or ends with "run unattended"` |
| P19 | Unattended: continue until the prompt's goal is completed | 23 | `keep working until that prompt's goal is done` |
| P20 | Design for the user as neurodivergent: explicit, few words, no jargon, nothing open to interpretation; applies to proposals, summaries, anything needing judgement | 12 | `neurodivergent` |
| P21 | Iteration Loop order: Research → approval → Documentation → approval → Implementation → approval → Final Pass/Fail | 19 | `Final Pass/Fail` |
| P22 | Each gate: agent returns data to the Manager, who halts for sign-off before spawning the next agent | 20 | `stops for the user's sign-off before spawning the next` |
| P23 | Spawn the right agent for each phase | 18, 25 | `## Agents` |
| P24 | All agents log work, cite sources, return to the Manager | 26 | `All agents log their work, cite sources` |
| P25 | Research: exhaustive, highly accurate; cite every source; dump the whole log into a file | 27 | `writes the whole log to a file` |
| P26 | Documentation: exhaustive, clear, definitive; precise specs, complete feature definitions, layman summaries; zero questions unanswered | 28 | `leaves no question unanswered` |
| P27 | Implementation: build strictly to the docs; zero independent design decisions; report ambiguities to the Manager; compiled and tested before submission | 29 | `compiles and tests before handing back` |
| P28 | Reviewer: review plan/build against prompt, docs, research; critique against completion criteria; poke holes; suggest fixes; layman summary of what went or could go wrong | 30 | `pokes holes` |
| P29 | The Manager is the main agent | 3 | `are the "Manager"` |

Agent detail beyond one line (exact report formats, tool lists, file paths) lives in each agent file
([systems/agents.md](systems/agents.md)), because subagents never see this text.

### From the user's answers (research log F and F.1)

| # | Decision | Line | Test phrase |
|---|---|---|---|
| D4 | Trigger is "run unattended" at start or end; lasts until that goal is done; skips the three stops; permission prompts unchanged | 23 | `Skip the three approval stops`, `Permission prompts and git-guard still apply` |
| D5 | Git guard with no way around it, even in unattended mode | 8, 23 | `nothing turns it off` |
| D6 | Approval stops and decision log are written instructions only | 17-23 | (no hook; nothing to test beyond D4/P16) |
| D7a | Keep: open source first | 9 | `Open source first` |
| D7a | Keep: every wait has a done-test and a deadline | 10 | `done-test and a deadline` |
| D7a | Keep: code follows the loaded standards | 11 | `lean-rules:coding-standards` |
| D7a | Drop: plan becomes issues, build for a human alone, find out the machine, never name a local path | — | must be absent: test checks `issue`, `machine`, `local path` do not appear |
| D8 | Decisions log and change log in both modes | 15 | `in both modes`, `docs/decisions-log.md`, `CHANGELOG.md` |
| D8 | Handoff note against usage limits and for another account | 15 | `docs/handoff.md (so work survives usage limits` |
| D9 | Approvals in chat: short plain summary, numbered options | 20 | `numbered options` |
| D10 | No plain copies: docs are written plainly | 12 | covered by P20 |
| D11a | This text, injected at every session start | whole file | R1 in rules-injection |
| D12 | Coding standards as a skill loaded when needed | 11 | `lean-rules:coding-standards skill` |
| D13a | Default model per agent; user override passed as `model` | 32 | `when spawning` |
| D13a | Fifth agent `helper` for repetitive work | 31 | `helper: repetitive bulk work` |
| D14a | Visual check skill | 7 | `lean-rules:visual-check` |

## Choices made while condensing (need the user's approval)

These are listed in [decisions-log.md](decisions-log.md) as D-DOC-1 and D-DOC-2:

- The text calls the main agent "the Manager" and the user "the user" (the plugin is for anyone).
- "Check your work visually" names the visual-check skill instead of describing screenshots, to save space.
- "Paid comes last" condenses the old rule "Open source first; paid is the last resort". The full
  ladder (local open source → cloud open source → local free closed → cloud free closed → paid) is not
  in the text; open question Q5 asks whether to add it.
