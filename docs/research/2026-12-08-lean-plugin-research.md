# Research log: a lean replacement for the house-rules plugin

Date: 2026-12-08. Branch: `ajsagent/zen-davinci-phn5fv`. Author: the research agent (research only:
no existing file was edited, nothing was built, nothing was committed).

## 1. Summary in plain English

The house-rules plugin today ships 113 files and 2.3 MB (2.6 MB on disk). About 2.0 MB of that is
Python, and about 1.0 MB of the Python is the plugin's own test suite, which every install
downloads but never runs. Every hook starts a fresh Python process that loads about 0.9 MB of code
before it does anything, so each hook costs 65 to 90 ms even when it has nothing to say. 27 hook
commands are wired up. Starting a session runs 10 of them (about 0.7 s of wall time in this sandbox
when run side by side) and puts about 16,500 characters (about 4,100 tokens) of rules into the
context, plus a 3,400-character forced output style. Each Bash or Write call costs about 150 ms of
hook time, and each reply ending costs about 150 ms. The hook's end-of-reply check can also start a
`claude -p` model call (up to 30 s). Very little of this serves the user's four goals. The parts
that do are: the six-tier docs skill (goal 1), the scout, builder and reviewer helpers (goal 2), the
clear-writing rule text (goal 3), and the destructive-command and git guards (goal 4). These can be
carried over as plain text, four agent files, one skill that loads only when used, and at most two
tiny hooks. A prototype of that shape measured 3 to 4 ms for the session-start hook and the
per-prompt hook, and 19 to 21 ms for a Python Bash guard. My recommendation is Option 1 in section D.

## A. The existing plugin, measured

### A.1 Size per folder

Source: `find`/`wc` run on `claude-house-rules/plugins/house-rules/` (see Commands run, C1).

| Folder | Files | Bytes | What it holds |
|---|---|---|---|
| `scripts/` | 41 | 2,041,759 | `hook.py` (543 lines) + `house_rules/` package (~870 KB, 15,940 lines) + `checks/` test suite (~1,006 KB, 17,790 lines) + 20 helper scripts |
| `rules/` | 42 | 145,957 | `house-rules.md` (8,583 B), `show-dont-tell.md`, `clear-writing.md`, 32 `detail/*.md`, 4 coding standards, 3 JSON configs |
| `templates/` | 11 | 58,708 | `handover-page.html` (36,190 B), `step-card.html`, page starters |
| `skills/` | 3 | 27,589 | `project-docs`, `plain-docs`, `visual-loop` |
| `commands/` | 8 | 21,002 | docref, doctor, harvest-scan, hook-log, labels, mode, plain-docs, review |
| `agents/` | 5 | 14,745 | archivist, builder, editor, reviewer, scout |
| `hooks/` | 1 | 6,451 | `hooks.json` (236 lines) |
| `output-styles/` | 1 | 3,391 | `handover-cards.md` (forced) |
| `.claude-plugin/` | 1 | 621 | `plugin.json`, version 2.97.0 |
| **Total** | **113** | **2,320,223** | `du -sh` = 2.6M |

Largest single files: `scripts/checks/design_loop.py` 321,515 B (5,000 lines),
`scripts/house_rules/design_loop.py` 221,990 B (4,266 lines), `scripts/house_rules/core.py`
204,773 B (4,408 lines).

`scripts/checks/` is the test suite: `checks/core.py:3-4` says "Run it alone ... It prints its own
numbered results and a RESULT line". Nothing in the hook path imports it (grep, C5). It still
ships inside the plugin folder, so every install downloads it.

The code reads 69 distinct `HOUSE_RULES_*` environment switches (grep, C17).

### A.2 Every hook

Source: `hooks/hooks.json` (parsed, C2). Every command is `sh "${CLAUDE_PLUGIN_ROOT}/scripts/run.sh" <name>`.
`run.sh` finds a Python and `exec`s `hook.py <name>` (`scripts/run.sh:178`). `hook.py` imports all
seven `house_rules` modules on every call, whatever the event (`scripts/hook.py:52-60`).

Timings: median of 5 runs, each hook run on its own, in a throwaway git repo with an isolated HOME,
4-core Linux sandbox (C6-C9). "Ctx" is the `additionalContext` that goes into Claude's context.
"Msg" is the `systemMessage`, which is shown to the user and not to Claude (hooks docs, see C.3).

| Event | Hook | Matcher | Timeout (s) | Median ms | Ctx chars | Msg chars | What it does |
|---|---|---|---|---|---|---|---|
| SessionStart | inject | all | 10 | 76 | 8,819 | 237 | Injects `rules/house-rules.md` |
| SessionStart | showrule | all | 10 | 85 | 3,540 | 237 | Injects show-dont-tell + clear-writing |
| SessionStart | issuelist | all | 10 | 84 | 0 | 0 | Design-loop issue list (GitHub) |
| SessionStart | profile | all | 10 | 180 | 2,193 | 0 | Machine profile; runs `claude auth status` (`house_rules/core.py:354-358`) |
| SessionStart | standards | all | 10 | 65 | 1,174 | 0 | Coding standards for the detected language |
| SessionStart | docstiers | all | 10 | 64 | 780 (empty repo) / 0 (this repo) | 0 | Nags about missing doc tiers |
| SessionStart | diskreport | all | 10 | 74 | 0 | 0 | Big-file report |
| SessionStart | githooks | all | 10 | 76 | 0 | 0 | Writes git pre-commit/pre-push hooks in aj's repos (CHANGELOG.md:36) |
| SessionStart | versioncheck | all | 90 | 170 | 0 | 0 | Checks GitHub for a newer plugin and can run `claude plugin update` (docs/measuring-footprint.md, section 3) |
| SessionStart | pickup | all | 25 | 93 (sandbox, no remote) / 1,120 (installed, real repo, review report) | 0 | 91 | Autosave resume from GitHub |
| UserPromptSubmit | scope | all | 10 | 81 | 257 (short) / 908 (long) | 0 | Per-prompt reminder |
| UserPromptSubmit | userpromptaudit | all | 10 | 81 | 0 | 0 | Audits background subagent hand-backs |
| UserPromptSubmit | worktreesweep | all | 10 | 83 | 0 | 0 | Worktree cleanup |
| PreToolUse | pretool | Bash, PowerShell, Write, Edit, NotebookEdit, Agent, Task, AskUserQuestion, ExitPlanMode, Artifact, pause_goal, 13 GitHub MCP tools | 10 | 77 | 0 (allowed `ls -la`) | 0 | guard, guardwrite, design-loop edit lock, waits, agent cap, credit, GitHub guards |
| PreToolUse | sendcheck | SendUserFile | 300 | 70 | 0 | 0 | Visual check before sending a file |
| PostToolUse | posttool | Write, Edit, MultiEdit, NotebookEdit, Bash, PowerShell, WebFetch, WebSearch, ExitPlanMode, Agent, Task, **every `mcp__.*` tool** | 15 | 68 | 0 | 0 | artifact, runnable, harvest, delegate, audit, commit gate... |
| PostToolUseFailure | promptran | Bash, PowerShell, Write, Edit, MultiEdit, NotebookEdit, WebFetch, WebSearch, `mcp__.*` | 10 | 65 | 0 | 0 | Failure bookkeeping |
| PermissionRequest | prompttimer | all | 330 | 66 | 0 | 0 | Times permission prompts |
| Stop | handover | all | 10 | 90 | 0 (plain reply) / 2,226 (in my run) | 0 | Evidence, command-card and page checks |
| Stop | roadblocks | all | 30 | 68 | 0 | 0 | Stall check; can call `claude -p --model haiku` (`house_rules/core.py:4202-4213`) |
| Stop | autosavefinal | all | 10 | 68 | 0 | 0 | Autosave |
| StopFailure | autosavefinal | all | 10 | 85 | 0 | 0 | Autosave |
| StopFailure | stopfailure | all | 10 | 75 | 0 | 0 | Records the failure |
| SubagentStart | announce | all | 10 | 81 | 0 | 136 | Says which subagent started |
| SubagentStart | subagentrules | all | 10 | 68 | 3,858 | 182 | Injects the rules core into every subagent |
| SubagentStop | verdict | all | 10 | 84 | 0 | 214 | Checks the subagent's model |
| SubagentStop | subagentcommit | all | 10 | 85 | 0 | 0 | Subagent commit check |

That is 27 hook commands on 10 events. 25 of them run through the same Python start-up.

Note on `handover`: the repo's own tool (`tools/measure_footprint.py --repo`, C11) reports it
silent for a plain reply and 2,226 chars for an uncarded shell fence. My bench transcript (one user
line, one assistant line, "Fixed the typo in README.md.") also drew the 2,226-char text. I did not
find out why. Treat it as "sometimes fires on a plain reply". Not investigated further.

### A.3 Where the time goes

Measured in C10 and C12:

- Bare `python3 -c pass`: 11 to 15 ms.
- `sh run.sh <unknown event>` (does nothing, but does all the imports): 62 to 89 ms.
- `python3 -X importtime`: the `house_rules` modules alone add about 53 ms
  (`core` 23.0 ms, `design_loop` 17.5 ms, `safe_git` 7.7 ms, `delegation` 2.4 ms, `docs` 1.7 ms).
  This is with `.pyc` caches already written.

So about 50 to 75 ms of every hook call is fixed overhead: start Python, then import 0.9 MB of code.
The work each check actually does is small next to that. The repo's own speed work agrees: it cut
a Write from 649 ms (18 processes) to 145 ms (4 processes), and judged that "load less per event" is
"worth at most about 40 ms per process" (`docs/qa/speed-first/results.md:7,22`).

### A.4 Cost per session, per prompt, per tool call

Wall time is for hooks launched side by side, the way Claude Code runs them ("its matching hooks run
in parallel", hooks docs). Measured with `par.py`, 5 runs, inside a clone of this repo (C13).

| When | Hooks | Wall time (median) | Context added (chars, about 4 chars = 1 token) |
|---|---|---|---|
| Session start | 10 | 688 ms (range 588-801) | 16,506 in this sandbox = 8,819 + 3,540 + 2,193 + 1,174 + 780. The installed 2.96.0 measured 22,800 in the real repo (review report, `docs/qa/review-ajsclaudecodetools-2026-12-06/report.md:34-35`). Plus the forced output style, 3,391 chars, sent with every request |
| Each prompt | 3 | 113 ms | 257 to 908 |
| Each Bash call | pretool + posttool | 147 ms (repo tool, C14) | 0 normally; up to 460 on some calls |
| Each Write call | pretool + posttool | 160 ms (repo tool, C14) | 0 normally |
| Each Read / Grep / Glob | none matched | 0 | 0 |
| Each MCP tool call | posttool (`mcp__.*`) | about 68 ms | 0 normally |
| Each reply end | 3 Stop hooks | 146 ms, plus a possible `claude -p` haiku judge call (30 s timeout) | 0 to 2,226 |
| Each subagent spawn | 2 + 2 at stop | 131 ms at start | 3,858 into the subagent; it also gets CLAUDE.md (docs/architecture.md:23-29) |

Other context costs:

- Agent, skill and command descriptions: about 3,500 chars in total (C16). Claude Code keeps these in
  context so it knows what exists (skills and sub-agents docs).
- This repo's `CLAUDE.md`: 3,848 bytes. It reaches the main session and most subagents.
- The SessionStart `inject` output is 8,819 chars. Claude Code caps one hook string at 10,000
  characters. Past that, it saves the text to a file and shows only a 2,000-char preview (hooks docs).
  `inject` is 1,181 chars under that cap.

Tokens are estimated at 4 characters per token, the same ratio the repo's own
`tools/measure_footprint.py` uses. I could not count real tokens: the token-counting API needs a
key, and none is available here.

### A.5 Friction seen in this research session

The installed plugin (2.97.0) was live in this session. It refused 6 of my own commands. None of
them was harmful:

1. `git commit --allow-empty` in a throwaway repo under the scratchpad: refused as "writes history".
2. to 4. A benchmark with a 600 s, then 900 s, then no timeout: refused by the 60-second wait rule,
   even with `run_in_background`.
5. A loop that used `&`: refused.
6. `git -C <scratch clone> config --get core.hooksPath`, which only reads: refused as
   "switches off git's own hooks". The message also said `ajsagent/zen-davinci-phn5fv` "is the
   default branch". Branch names starting `AjsAgent/` are meant to be the agent's own
   (`rules/house-rules.md`, "Commit constantly"), so the lower-case `ajsagent/` prefix seems not to
   be recognised. That is my inference; I did not test it.

The repo's own review lists the same kind of false positive. For example, `echo pytest is great` was
denied by the wait guard (`docs/qa/review-ajsclaudecodetools-2026-12-06/report.md:15`). The same
review lists many guard bypasses (force push with `-fu`, `os.remove`, `echo > file`; report lines 49-51).
So the guards are both too strict and easy to get around.

## B. Old features mapped to the four goals

The goals: **G1** living docs, **G2** two modes and the Iteration Loop with sub-agents, **G3**
neurodivergent-friendly plain output, **G4** show work, check visually and in code, safe git, check
before claiming.

### B.1 Keep / merge / drop

| Old feature | Serves | Verdict | Reason |
|---|---|---|---|
| `skills/project-docs` (six-tier spec and templates, 13,451 B) | G1 | **Keep, trim** | Already the living-docs system. It loads only when used. Cut it to landing, roadmap (done criteria + % per feature), one system doc per feature, learnings/decisions |
| `docstiers` hook (missing-tier nudge) | G1 | **Merge** | Becomes one `sh` test inside the new session-start hook (does `docs/` have a landing page?) |
| `agents/archivist.md` (moves long comments into system docs) | G1 | **Merge** into Documentation agent | Same job: write the learning into the system doc |
| `harvest` check + `harvest-scan` / `docref` commands | G1 (weakly) | **Drop** | Heavy machinery for one habit; the Documentation agent covers it |
| `skills/plain-docs` + `plain_docs_check.py` (plain copies under `docs/plain/`) | G3 | **Ask user** | A second copy of every doc. G3 may be met by writing the main docs plainly |
| `agents/scout.md` (haiku, read-only) | G2 | **Reuse** as the Research agent | Tool list already read-only (Read, Grep, Glob) |
| `agents/builder.md` (sonnet) | G2 | **Reuse** as the Implementation agent | Same role |
| `agents/reviewer.md` (opus, modes) | G2, G4 | **Reuse** as the Reviewer agent (Final Pass/Fail) | Same role; drop the page modes |
| `agents/editor.md` (plain English rewrite) | G3 | **Merge** into Documentation agent, or drop | G3 rules go in the core text that every agent sees |
| Design loop (`design_loop.py`, 4,266 lines + 5,000-line tests, HTML pages, labels, GitHub gates, edit lock) | G2 | **Drop the code, keep the idea** | It is the old Iteration Loop. It is also the largest source of size, latency (GitHub label reads, 591 ms, `docs/qa/speed-first/results.md:10`) and friction. Review: unlock phrases did not match, shell writes slip past the lock (report lines 47-48) |
| Quiet unattended mode, `/mode`, switch scopes (5 scope files, typed phrases) | G2 | **Replace** | The new trigger is simpler: the prompt starts or ends with "unattended". One `sh` hook can detect it |
| Decision log in unattended mode | G2 | **Keep the idea** | The new unattended mode must log every decision; one markdown file is enough |
| `rules/clear-writing.md` + detail (10 KB) | G3 | **Keep, condense** | The heart of G3. Condense it to about 1,000 chars of rules in the core text |
| `rules/show-dont-tell.md` | G2, G3 | **Merge** | "The user designs, Claude shows" = standard mode's approval gates |
| Forced output style `handover-cards.md` (step cards for commands) | G3 partly | **Ask user** | Sent with every request and overrides the user's own style choice. A small plain-language style could replace it |
| `inject` rules core (`house-rules.md`, 8,819 chars) | G3, G4 partly | **Rewrite** to about 3,000 chars | Most of its 22 sections are not in the four goals (see B.2) |
| guard: destructive commands, force push, commit on `main` | G4 | **Keep, small** | Directly G4. Re-implement in about 30 lines, or keep git's own hooks (`githooks`). Review shows the current version is both strict and bypassable |
| `githooks` (git pre-commit / pre-push written into aj's repos) | G4 | **Ask user** | Real enforcement, not prose. But it changes files in every repo |
| guardwrite (full-rewrite refusal) | G4 | **Drop or ask** | Overlaps with "files in git are recoverable" |
| Evidence check at Stop (`handover`) | G4 | **Drop the hook, keep the rule** | Review finding 3: it "accepts any proof" (report line 17). A rule plus the Reviewer agent does it better |
| `visual-loop` skill / `visualcheck.py` / `sendcheck` | G4 | **Keep the skill only** | "Check work visually" is G4. The skill loads only when used. The 300 s `sendcheck` hook goes |
| `roadblocks` (model judge at Stop) | none directly | **Drop** | It blocked a test session "12 times in a row" (Decisions.md:71). It costs a model call |
| `profile`, `versioncheck`, `diskreport`, `pickup`, autosave, `worktreesweep`, `issuelist`, `labels` | none | **Drop** | Not in any goal. `pickup` alone took 1.12 s (review report lines 34-35) |
| `standards` (C#/Unity, web coding standards) | none | **Drop or move to a skill** | Not one of the four goals; ask user |
| Subagent hooks: `announce`, `subagentrules`, `verdict`, `subagentcommit`, `audit`, agent cap | G2 (weakly) | **Drop** | New agents carry their own short rules in their own file. Subagents already get CLAUDE.md (docs/architecture.md:23) |
| `prompttimer`, `promptran`, `runnable`, `artifact`, `delegate`, commit gate, credit checks, GitHub guards | none | **Drop** | Not in the goals |
| `scripts/checks/` test suite inside the plugin folder (1.0 MB) | none at runtime | **Move out** | Tests belong outside the shipped folder |
| `templates/` HTML pages (58 KB) | G2 (old loop) | **Drop** | Standard mode asks in chat. Ask the user if they still want HTML approval pages |
| `commands/review.md` | G4 | **Optional** | Could become `/<plugin>:review` calling the Reviewer agent |
| `commands/doctor.md`, `hook-log.md` | none | **Drop** | Only needed because the hook stack is complex |

### B.2 The 22 rule sections in `house-rules.md`

Headings from `rules/house-rules.md` (grep, C15). Mapping:

- G1: "Documentation goes in tiers", "Read the docs first", "Long-form reasoning goes in a document",
  "Every artifact lives in the project directory".
- G2: "Once the approach is decided, delegate the execution", "The user's hands are for decisions,
  not labour", "Deliver a whole workflow".
- G3: none in this file. They live in `clear-writing.md` and `show-dont-tell.md`.
- G4: "Evidence before claims", "I say what prompted me, and I check the record", "Nothing fails
  silently", "A green test suite is not proof", "Never hand over a command I have not run",
  "Commit constantly on my own branches", "Never take a destructive action without checking",
  "Edit in place".
- None of the four: "Find out what machine you are on", "Open source first", "Build for a human
  working alone", "Every wait has a done-test and a deadline", "Code follows the standards",
  "Never name a local path in an issue", "A plan over three steps becomes issues".

### B.3 Past lessons from the docs

- Speed: one process per tool phase took a Write from 649 ms to 145 ms
  (`docs/qa/speed-first/results.md:7`). Only "about 40 ms per process" was left to win by loading
  less (same file, line 22).
- The roadblock model judge blocked a test session 12 times in a row (`docs/6-decisions/Decisions.md:71`).
- The old executor agent was "too slow (a build ran 32 minutes), too costly (about 54k tokens just
  to start)". Spawn cost is mostly tool definitions, so a short tool allow-list is the main lever
  (`docs/6-decisions/Decisions.md:2305-2307`).
- SessionStart output never reaches a subagent. It was tested directly (`docs/measuring-footprint.md`,
  "Why this needed its own tool"). CLAUDE.md does reach most subagents (`docs/architecture.md:23-29`).
- UserPromptSubmit output piles up: it "lands at the tail, on every prompt, and accumulates". It is
  "the cost that compounds" (`docs/measuring-footprint.md`, same section).
- The 2026-12-06 review found 21 serious problems. Many are guards that are too strict and also
  easy to bypass (`docs/qa/review-ajsclaudecodetools-2026-12-06/report.md`).
- `Decisions.md` has 213 headings and runs to 3,987 lines. The plugin has had 53 commits since
  2026-11-25 (C17). The weight comes from patch on patch, and each patch adds a switch or a check.

## C. Claude Code plugin mechanics (from primary sources)

All fetched 2026-12-08.

### C.1 Manifest and marketplace

- `plugin.json` lives at `.claude-plugin/plugin.json`. `name` is the only required key. Other keys
  include `version`, `description`, `author`, `skills`, `commands`, `agents`, `hooks`, `mcpServers`,
  `outputStyles` and `userConfig`. The manifest itself is optional: "Without it, Claude Code loads
  the components it finds in the standard layout." (https://code.claude.com/docs/en/plugins-reference)
- Naming: a name that "Starts with `claude-`, `anthropic-` ..." is an **error**. A whole-word
  `claude` anywhere else is a warning. (same page)
- "A `CLAUDE.md` at the plugin root isn't loaded as context ... put them in a skill." (same page)
- `${CLAUDE_PLUGIN_ROOT}` changes on every update, so "don't write state there".
  `${CLAUDE_PLUGIN_DATA}` (`~/.claude/plugins/data/<id>/`) is kept across updates and is the place
  for state. (same page)
- A `bin/` folder blocks install on claude.ai and Cowork. (same page)
- `marketplace.json` needs `name`, `owner` and `plugins`. Each entry needs `name` and `source`.
  `"source": "./path"` is a relative path. `renames` maps an old plugin name to a new one, or to
  `null` for a removed plugin. Two entries with the same `name` are an error.
  (https://code.claude.com/docs/en/plugins/marketplace-reference)

### C.2 Hooks

Source: https://code.claude.com/docs/en/hooks

- "When an event fires, its matching hooks run in parallel."
- Default timeouts: command 600 s; prompt hook 30 s; agent hook 60 s; UserPromptSubmit lowered to 30 s.
- SessionStart matchers: `startup`, `resume`, `clear`, `compact` (and `fork`).
- Plain stdout from SessionStart and UserPromptSubmit "is added as context that Claude can see".
  So a hook can be just `cat file.md`. No JSON and no Python are needed.
- `additionalContext` is wrapped "in a system reminder and inserted ... at the point where the hook
  fired". SessionStart's goes "at the start of the conversation". UserPromptSubmit's goes "alongside
  the submitted prompt".
- `systemMessage` is a "Warning message shown to the user". Claude does not see it.
- Cap: hook strings "are capped at 10,000 characters". Over the cap, only a 2,000-char preview is shown.
- Advice: write context "as factual statements". Imperative, system-style wording "can trigger
  Claude's prompt-injection defenses".
- PreToolUse decisions: `permissionDecision` allow / deny / ask / defer. Exit 2 blocks the call.
  "A timed-out PreToolUse command hook doesn't block the call unless `onFailure` is `"block"`."
- The `if` field: a hook with `Bash(rm *)` "would never run, avoiding the process spawn overhead".
  This is the main documented speed lever. A guard can be filtered so it spawns only for
  dangerous-looking commands.
- `async: true` runs a hook in the background. `asyncRewake` wakes Claude on exit 2.
- `PostToolBatch` fires once per batch of tool calls, not once per tool.
- Prompt hooks (`type: "prompt"`) ask a model for one decision. Agent hooks are "experimental".
- SubagentStart can add `additionalContext`, but it cannot block.
- Not checked: I did not read the full Stop-decision and exec-form sections. The page is about
  300,000 characters and my two reads covered characters 0 to 200,000.

### C.3 Subagents

Source: https://code.claude.com/docs/en/sub-agents

- Frontmatter fields: `name` and `description` (required), `tools`, `disallowedTools`, `model`,
  `permissionMode`, `maxTurns`, `skills`, `mcpServers`, `hooks`, `memory`, `background`,
  `omitClaudeMd`, `effort`, `isolation`, `color`, `initialPrompt`.
- "plugin subagents don't support the `hooks`, `mcpServers`, or `permissionMode` frontmatter
  fields." So a plugin agent cannot set its own permission mode.
- A subagent gets its own system prompt plus environment details, and CLAUDE.md ("except Explore,
  Plan, web-fetch"). It does not get the parent conversation, and output styles do not apply to it.
- `AskUserQuestion` is removed from subagents. A subagent cannot ask the user. It must return its
  questions to the main agent. This fits the user's "every handoff returns to the Manager".
- Subagents can spawn subagents up to three levels deep by default.
- Delegation is driven by `description`; "use proactively" encourages it. Descriptions cost context.
  There is a startup warning past 15,000 tokens.

### C.4 Skills

Source: https://code.claude.com/docs/en/skills

- Loaded lazily: "skill descriptions are loaded into context ... full skill content only loads when
  invoked". A body "costs almost nothing until you need it".
- The listing cuts each description at 1,536 chars. Keep `SKILL.md` under 500 lines. Supporting
  files load on demand when `SKILL.md` links to them.
- Commands "have been merged into skills". `disable-model-invocation: true` makes a skill manual-only.
- Plugin skills are named `/plugin-name:skill-name`.

### C.5 Output styles

Source: https://code.claude.com/docs/en/output-styles

- "Claude Code sends the active style's instructions with every request". Prompt caching lowers the
  cost after the first request.
- A custom style drops Claude Code's built-in coding instructions unless `keep-coding-instructions: true`.
- `force-for-plugin: true` "Overrides the user's `outputStyle` setting. If multiple enabled plugins
  set this, Claude Code uses the first one loaded." Old and new plugins both forcing a style would
  clash.
- Styles do not reach subagents, except forks.
- "An output style gives Claude instructions to follow. It doesn't guarantee". Hooks are the tool for
  anything that must always happen.

### C.6 What I could not verify

- Real token counts. Every token figure here is characters / 4.
- Whether UserPromptSubmit output reaches subagents. Neither the docs nor the repo says
  (`docs/measuring-footprint.md` says it is untested).
- Timings on aj's own machines. All my numbers are from a 4-core Linux sandbox. The repo notes that
  Windows probing costs more (`scripts/run.sh:54-55`: about 65 ms per probe for the Store stub).
- The exact syntax of the `if` field. The docs gave one example, `Bash(rm *)`, but the section that
  defines it fell outside the parts I read.

## D. Lean design options

What the estimates rest on, measured in a scratch prototype (C18):

- A SessionStart hook that is just `cat` of a 4,000-char file: 3-4 ms.
- A UserPromptSubmit `sh` script that pattern-matches "unattended": 3-4 ms.
- A Python Bash guard of about 10 lines (`python3 -I`): 18-21 ms.
- Context: chars / 4 = tokens.

### Option 1: text first, two tiny hooks (RECOMMENDED)

- `rules/core.md` (about 3,000 chars): the four goals as plain rules. Standard mode is the default:
  Iteration Loop with stops for user approval. It also holds the G3 writing rules and the G4 git and
  evidence rules.
- **SessionStart** (`startup|clear|compact`): `cat "${CLAUDE_PLUGIN_ROOT}/rules/core.md"`. If the
  project has no `docs/` landing page, it adds one line saying so.
- **UserPromptSubmit**: an `sh` script that says nothing unless the prompt starts or ends with the
  unattended instruction. Then it prints about 300 chars: unattended mode is on, decide, log to
  `docs/decisions-log.md`, keep going, finish with a plain summary.
- **PreToolUse on Bash only**, with `if` filters, so a process starts only for dangerous-looking
  commands (`rm`, `git push`, `git reset`, `git clean`, `git branch -D`, `git checkout --`). It asks
  for confirmation unless the files are committed. Or skip this hook and use git's own hooks
  (question E5).
- **4 agents**, each 1-2 KB with a short tool list: `research` (read-only), `documentation`
  (Read, Edit, Write limited to docs), `implementation` (Read, Edit, Write, Bash), `reviewer`
  (opus, read + Bash, returns Pass/Fail with evidence). Each ends by returning to the Manager.
- **1 skill** `living-docs`: templates for landing, roadmap (features, done criteria, % complete),
  system doc, learnings. Only its description sits in context.
- Optional: a small plain-language output style, not forced.

Estimates:

- About 10-15 files, under 40 KB.
- Context per session: about 750 tokens for core text, plus about 300 tokens of descriptions. The
  old plugin uses about 4,100 + 850 (style) + 875 (descriptions).
- Latency: about 4 ms at session start, 4 ms per prompt, 0 ms for most Bash calls (the `if` filter),
  about 20 ms for a flagged one, 0 at reply end.
- The old plugin: about 690 ms, 113 ms, 147 ms and 146 ms for the same four moments.

Trade-off: the Iteration Loop gates are instructions. Nothing in code stops Claude from editing
before approval. This depends on the model obeying, and Claude Code's docs say the same about
output styles and rules.

### Option 2: Option 1 plus a light edit lock

Option 1, plus one Python file of about 200 lines:

- In standard mode, PreToolUse on `Write|Edit` denies a source-file edit until the user's latest
  message holds an approval word for the Implementation stage. State lives in
  `${CLAUDE_PLUGIN_DATA}`.
- In unattended mode, a Stop hook blocks ending while `docs/decisions-log.md` has no summary for
  this task.

Estimates:

- About 20 files, under 60 KB.
- Same context as Option 1.
- About 20 ms per Write or Edit, and about 20 ms at reply end.

Trade-off: real enforcement of the gate. But it is a small copy of the old design-loop lock, the
part that grew to 4,266 lines and drew most of the review's bypass and false-positive findings
(report lines 47-48). Shell writes still get past it.

### Option 3: fork house-rules and delete modules

Keep `run.sh`, `hook.py` and `verify.py` and delete the unneeded modules.

Estimates:

- Still about 65-80 ms per hook, because of Python start-up and the dispatcher design (A.3).
- It carries the 69 switches and the test-suite habits unless those are removed by hand too.
- Not recommended: it keeps the shape that caused the weight.

**Recommendation: Option 1.** Add Option 2's edit lock later only if real sessions show the gates
being skipped. Measure that first.

## E. Open questions for the user

1. **Name.** What should the new plugin be called? It cannot start with `claude-` (an error in Claude
   Code). Options: (a) `lean-rules`, (b) `house-rules-lite`, (c) a name you choose.
2. **Where it lives.** (a) a new folder `lean-rules/plugins/lean-rules/` next to the others,
   (b) inside `claude-house-rules/plugins/`, (c) somewhere else?
3. **Marketplace.** (a) add it beside house-rules in `.claude-plugin/marketplace.json` and leave
   both installable, (b) later replace house-rules using the `renames` field? Note: if both are
   enabled at once, both inject rules, and the two loops will clash. Should the new plugin's docs
   say "disable house-rules first"?
4. **Unattended trigger.** What exact words count? For example "unattended", "run unattended",
   "/unattended". Does it last (a) for that one prompt's task only, or (b) until you say "attended"?
   Should it auto-approve Claude Code permission prompts? Today a plugin agent cannot set
   `permissionMode` (C.3). A PermissionRequest hook could auto-allow, but that removes a safety net.
5. **Git safety.** Keep the destructive-command blocker? Options: (a) a small Bash guard that asks
   first, (b) git's own pre-commit/pre-push hooks written into repos (as `githooks` does now),
   (c) both, (d) neither, rules text only.
6. **Enforcement of the Iteration Loop.** Should standard mode be (a) instructions only (Option 1), or
   (b) enforced by an edit lock (Option 2)?
7. **Which old rules carry over?** The seven sections in B.2 that fit none of the goals: drop them
   all, or keep some (for example "Every wait has a done-test and a deadline", "Never name a local
   path in an issue", "A plan over three steps becomes issues")?
8. **Docs shape (goal 1).** Keep all six tiers (landing, roadmap, state, systems, today, decisions),
   or cut to four (landing, roadmap with % and done criteria, one system doc per feature,
   learnings)? Is the decisions log the same as "key learnings"?
9. **Approval format.** In standard mode, are approvals (a) chat questions with numbered options, or
   (b) HTML pages as in the old design loop?
10. **Plain copies.** Keep the `docs/plain/` second copy of docs, or write the main docs plainly
    and drop the copies?
11. **Output style.** (a) no output style, (b) a small plain-language style you can pick, (c) forced
    for everyone (this overrides your own style choice and clashes if house-rules also forces one)?
12. **Coding standards** (C#/Unity, web): drop, or keep as a skill that loads on demand?
13. **Models for the four agents.** Suggested: research haiku or sonnet, documentation sonnet,
    implementation sonnet, reviewer opus. Change any?
14. **Visual checks** (goal 4): carry over the `visual-loop` skill as is, or write a smaller one?
15. **Tests.** Should the new plugin have a test script, and where should it live (outside the
    shipped folder, for example `tools/`)?

## Sources

- `claude-house-rules/plugins/house-rules/hooks/hooks.json` (all 27 hook entries)
- `claude-house-rules/plugins/house-rules/scripts/run.sh:54-55,178`
- `claude-house-rules/plugins/house-rules/scripts/hook.py:52-60, 448-492`
- `claude-house-rules/plugins/house-rules/scripts/house_rules/core.py:354-358, 4202-4213`
- `claude-house-rules/plugins/house-rules/scripts/checks/core.py:3-4`
- `claude-house-rules/plugins/house-rules/rules/house-rules.md` (section headings), `rules/checks.json`
- `claude-house-rules/plugins/house-rules/output-styles/handover-cards.md:1-5` (`force-for-plugin: true`)
- `claude-house-rules/plugins/house-rules/agents/*.md`, `skills/*/SKILL.md`, `commands/*.md` (frontmatter)
- `docs/1-landing/README.md`, `docs/architecture.md:23-29`, `docs/measuring-footprint.md`
- `docs/4-systems/hook-speed.md`, `design-loop.md`, `quiet-unattended-mode.md`, `clear-writing.md`, `speed-switches.md`
- `docs/qa/speed-first/results.md:7-22`
- `docs/qa/review-ajsclaudecodetools-2026-12-06/report.md:15-17, 34-35, 47-51`
- `docs/6-decisions/Decisions.md:10-14, 20-30, 66-75, 2303-2315`
- `CHANGELOG.md:36, 151-167`
- https://code.claude.com/docs/en/hooks
- https://code.claude.com/docs/en/plugins-reference
- https://code.claude.com/docs/en/plugins/marketplace-reference
- https://code.claude.com/docs/en/sub-agents
- https://code.claude.com/docs/en/skills
- https://code.claude.com/docs/en/output-styles

## Commands run (outputs trimmed)

Sandbox: `S=/tmp/claude-0/s/160890292457/scratchpad`. Hooks ran against a copy of the plugin
(`$S/plugin`), an isolated `HOME=$S/home`, a new empty git repo (`$S/proj`) and a `git clone` of this
repo (`$S/repo`). This kept hook side effects out of the real repo and home.

- **C1** `find . -type f | wc -l; du -sb .; du -sh .` in the plugin folder → `TOTAL: 113 files,
  2320223 bytes, du -sh 2.6M`. Per-folder figures are in table A.1.
- **C2** Parsed `hooks.json` with Python → 27 rows, as in A.2. Top-level keys besides `hooks`: `{}`.
- **C3** `sed -n 1,180p scripts/run.sh` → the probe, the cache and `exec "$@" "$HERE/hook.py" "$EVENT"`.
- **C4** `sed -n 1,140p scripts/hook.py` → `from house_rules import core, docs, safe_git, design_loop, delegation, writing, bigfiles`.
- **C5** `grep -rn "from checks|import checks"` outside `checks/` → no import from the hook path.
- **C6** `git init -q -b ajsagent/test $S/proj; cp -r <plugin> $S/plugin`. An earlier attempt that
  also ran `git commit --allow-empty` was refused by the live guard.
- **C7** `python3 bench.py $S/plugin 1 SessionStart` (cold) → inject 258 ms, profile 212 ms,
  versioncheck 373 ms, others 64-91 ms.
- **C8** `python3 bench.py $S/plugin 5 <events>`, three batches → the medians in A.2. Example lines:
  `SessionStart inject med=76.3ms out=9349B ctx=8819ch`,
  `PreToolUse pretool med=77.0ms out=0B`, `Stop handover med=89.5ms ctx=2226ch`,
  `SubagentStart subagentrules med=68.0ms ctx=3858ch`.
- **C9** `BENCH_PROJ=$S/repo python3 bench2.py $S/plugin 3 SessionStart,UserPromptSubmit` (in the
  repo clone) → inject 78 ms (8,819 ch), showrule 77 ms (3,540), profile 222 ms (2,193), standards
  83 ms (1,174), docstiers 75 ms (0), pickup 141 ms, scope 94 ms (257).
- **C10** Timed `python3 -c pass` → `12ms 11ms 11ms 13ms 15ms`. `sh -c true` → `2-10ms`.
  `sh run.sh nosuchevent` → `89ms 80ms 73ms 87ms 62ms`.
- **C11** `python3 tools/measure_footprint.py --repo` → `inject: 8,841 chars (~2,210 tokens)`,
  `profile: 2,178`, `standards: 1,174`, `subagentrules ... 3,890 ch (~972 tok)`,
  `handover ... uncarded shell fence 2,226 ch`, `RESULT: PASS`.
- **C12** `python3 -X importtime hook.py nosuchevent` → `house_rules.core 22972 us cumulative`,
  `design_loop 17485`, `safe_git 7725`, `delegation 2398`, `docs 1727`, `bigfiles 424`, `githooks 165`.
- **C13** `python3 par.py $S/repo` (hooks per event launched side by side, 5 runs) →
  `SessionStart(10) 688 ms (min 588, max 801)`, `UserPromptSubmit(3) 113 ms`, `Stop(3) 146 ms`,
  `SubagentStart(2) 131 ms`.
- **C14** `python3 tools/time_hooks.py --quick` → `Write call: 160.4 ms total, 4 processes`,
  `Bash call: 146.7 ms total, 4 processes`.
- **C15** `grep -n "^## " rules/house-rules.md ...` → 22 sections in `house-rules.md`, plus 1 each in
  `show-dont-tell.md` and `clear-writing.md`.
- **C16** Summed frontmatter `description` lengths → agents 1,668, skills 1,157, commands 670;
  total 3,495 chars.
- **C17** `git log --oneline | wc -l` → 1025. Plugin-folder commits → 53, earliest 2026-11-25.
  `grep -c "^## " Decisions.md` → 213. Distinct `HOUSE_RULES_*` names in `house_rules/` → 69.
  `ls docs/plans | wc -l` → 363. `du -sh docs` → 18M.
- **C18** Prototype in `$S/proto` (scratch only, not in the repo): `cat` of a 4,000-char file →
  `4ms 4ms 4ms 3ms 3ms`. `sh ups.sh` unattended match → `3ms 3ms 4ms 4ms 4ms`, and it printed
  the mode line. `python3 -I guard.py` → `20ms 19ms 19ms 18ms 21ms`; it returned
  `permissionDecision: "ask"` for `git push --force` and nothing for `ls`.
- **C19** Refused by the live plugin during this session: the commit in C6; 3 timeout variants; one
  `&` loop; `git -C $S/repo config --get core.hooksPath` (read-only), refused as "skips or switches
  off git's own hooks".
- **C20** WebFetch of the six code.claude.com pages listed in Sources.

Side effects: running the repo's own tools (C11, C14) left `scripts/.python-cache` and
`scripts/house_rules/__pycache__/` in the real plugin folder. Both are git-ignored, and
`git status` stays clean. I left them in place.

## F. aj's answers (2026-12-08, verbatim)

> 1. A 2. A 3. A. 4. A 5. A. but no way around it even in unattended mode 6. a 7. keep all but plan
> over three steps, build for human working alone, find out machine you are on and never name a
> local path 8. A but decisions log and change log for both runs. as well as the handoff document
> that gets updated periodically to guard against usage limits losing work and to allow multiple
> account setups to work. 9. A 10. A 11. at the start of every session like I typed this one for
> you. 12. B 13. B by default but each with an override so we can test each agent and determine
> which makes sense. normally I want to run opus as an orchestrator and sonnet for the rest with
> haiku doing the repetitive tasks that would eat tokens on the others. 14. a 15. a

Questions numbered as on `docs/plans/2026-12-08-lean-plugin-research-gate.html`. Answers 7, 8, 11
and 13 leave open points; the follow-up questions and answers are recorded below once given.

### F.1 Follow-up answers (2026-12-08)

aj: "7. a 8. b 11. A 13. a". Meaning, as the questions were put in chat:

- 7a: drop "a plan over three steps becomes issues", "build for a human working alone", "find out
  what machine you are on", "never name a local path"; keep "open source first", "every wait has a
  done-test and a deadline", "code follows the loaded standards".
- 8b: a small hook reminds Claude at the end of every reply to update the handoff note.
- 11a: the rules file is aj's prompt condensed, every rule kept, target 3,000 characters; aj
  approves the exact text at the Documentation step.
- 13a: each agent file sets a default model; aj overrides in chat ("use Opus for the reviewer") and
  the main agent passes that model when it spawns the agent; a fifth agent, `helper`, runs on Haiku
  for repetitive bulk work.
