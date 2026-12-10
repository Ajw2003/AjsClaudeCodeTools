# Research: how the lean-rules Iteration Loop is (not) enforced - 2026-12-08

Scope (course correction, same day): lean-rules only. The house-rules plugin was started on and then dropped by the Manager's instruction. Nothing under `claude-house-rules/` is cited here, and no house-rules code was used for any finding.

## 1. Question

1. Where does the lean-rules plugin live, and do the repo copy and the installed copy match?
2. What does each file say, quoting the Standard mode and Iteration Loop text?
3. What enforcement exists today, hook by hook, and what is advice only?
4. What can Claude Code hooks do (official docs)? Can a hook tell that the Manager (main thread) itself reads or edits project files?
5. Which enforcement designs can be built inside lean-rules, what would each catch from the reported failure, and what would each wrongly block?
6. Which tests exist, and what do they prove?

The reported failure, in short: asked to tune a boss fight, the Manager read the boss code itself, skipped the Research agent, and did not check the rules first. Only a user stop made it spawn the research agent.

## 2. How I searched

- `Glob`/`Grep` for "lean-rules" across `/home/user/AjsClaudeCodeTools` (36 files matched).
- `find` under `/root/.claude/plugins/` for lean-rules paths.
- `diff -rq` between the repo copy, the marketplace copy and the synced copy.
- `git log`, `git status`, `git -C .../marketplaces/aj-house-rules rev-parse HEAD`.
- Read every shipped file in full (`cat -n`).
- Ran the lean-rules test suite: `timeout 60 python3 lean-rules/tests/test_lean_rules.py` (output saved to `/tmp/claude-0/s/546642580150/scratchpad/lean_tests.txt`, scratch only).
- WebFetch of `https://code.claude.com/docs/en/hooks` in three slices (offsets 0, 100000, 200000). The saved text is in `/root/.claude/projects/-home-user-AjsClaudeCodeTools/2ffce565-8015-5455-b4c7-1b8d8633af15/tool-results/toolu_011gR5yw9hHjSoYUuDjQSq8o.txt`.

Read-only throughout. No project file, git state or setting was changed.

## 3. Findings

### 3.1 Where the plugin lives, and whether the copies match

| Copy | Path | Evidence |
|---|---|---|
| Source (repo) | `/home/user/AjsClaudeCodeTools/lean-rules/plugins/lean-rules/` | `lean-rules/plugins/lean-rules/.claude-plugin/plugin.json:1-5` (name `lean-rules`, version `0.1.0`) |
| Marketplace entry | `/home/user/AjsClaudeCodeTools/.claude-plugin/marketplace.json`, plugin `lean-rules`, source `./lean-rules/plugins/lean-rules` | `.claude-plugin/marketplace.json` (the `lean-rules` entry, last of four plugins) |
| Marketplace clone | `/root/.claude/plugins/marketplaces/aj-house-rules/lean-rules/plugins/lean-rules/` | `diff -rq` against the repo copy printed nothing (identical). Clone HEAD `5fa8cf1`, same as repo HEAD `5fa8cf1` |
| Synced (what runs) | `/root/.claude/plugins/synced/960cc781-.../lean-rules/` (folder `synced/960cc781-9d6e-430f-a035-ce7515463b45_c470cc28-8570-43f4-9f2e-932125090c3e/lean-rules`) | `diff -rq` against the repo copy: identical except one extra file `.in_use/130` (a process marker, content `{"pid":130,"procStart":"41"}`) |
| Sync metadata | `/root/.claude/plugins/synced/lean-rules.meta.json` | Content: `{"server_plugin_id":"plugin_0143eAQrFXhkx4LcWskfF17i","marketplace_name":"AjsClaudeCodeTools","installation_preference":"available","marketplace_kind":"account_marketplace"}` |
| Local data | `/root/.claude/plugins/data/lean-rules-synced/` | Directory exists, empty |

Answer to question 1: the repo copy and the installed (synced) copy have the same files and bytes. Not checked: the exact sync mechanism. `installed_plugins.json` lists only `house-rules@aj-house-rules` (`/root/.claude/plugins/installed_plugins.json`), not lean-rules, so lean-rules is not in that file.

Open mismatch: `known_marketplaces.json` names the marketplace `aj-house-rules` (repo `Ajw2003/AjsClaudeCodeTools`), but the sync metadata says `marketplace_name: AjsClaudeCodeTools`. Which name is live was not confirmed.

Last change to lean-rules in git: commit `769edf9` (`git log -1 -- lean-rules`). `git status --short` was empty at start.

### 3.2 Every shipped file (14 files, 30,246 bytes)

Measured by test S5 (`lean-rules/tests/test_lean_rules.py:118`). Files:

- `plugins/lean-rules/.claude-plugin/plugin.json`
- `plugins/lean-rules/hooks/hooks.json` (one line, `hooks/hooks.json:1`)
- `plugins/lean-rules/rules/rules.md` (the SessionStart text)
- `plugins/lean-rules/scripts/git-guard.sh`, `handoff-reminder.sh`, `unattended.sh`
- `plugins/lean-rules/agents/research.md`, `documentation.md`, `implementation.md`, `reviewer.md`, `helper.md`
- `plugins/lean-rules/skills/living-docs/SKILL.md`, `coding-standards/SKILL.md`, `visual-check/SKILL.md`

The SessionStart text, `rules/rules.md` (line numbers as shown by `cat -n`):

- L3: `You, the main agent, are the "Manager".`
- L7: `Check before telling the user anything ... Check work in code (run and test it) and visually ... If you could not check, say "not checked" and why.`
- L8: `Git safety: no destructive action unless the user explicitly asked ... The git-guard hook asks the user first; nothing turns it off.`
- L15: `Living docs ... Update these as the project grows, in both modes: docs/landing.md ... CHANGELOG.md, docs/handoff.md`. This means the Manager itself is told to write living docs.
- L17-20, Standard mode (quoted exactly): `## Standard mode (default)` / `Execute instructions strictly. Zero autonomy: if anything is ambiguous, stop and ask the user. Work only through the Iteration Loop and the agents:` / `Research → approval → Documentation → approval → Implementation → approval → Final Pass/Fail by the reviewer.` / `Every agent returns to the Manager, who stops for the user's sign-off before spawning the next. Ask for each approval in chat: a short plain summary, then numbered options.`
- L22-23, Unattended mode: `On only when a prompt starts or ends with "run unattended". Skip the three approval stops, make every design decision yourself, and keep working until that prompt's goal is done; then it ends. Log each decision in docs/decisions-log.md. ... Permission prompts and git-guard still apply.`
- L25-31, Agents: research, documentation, implementation, reviewer, helper, each with a one-line job.

Note: the rules text never says what the Manager may or may not read or edit itself. "Work only through the Iteration Loop and the agents" (L18) is the only sentence that covers it, and it is advice.

Agents (`plugins/lean-rules/agents/`), all with frontmatter `name`, `model`, `tools`:

| File | Model | Tools | Key rule text |
|---|---|---|---|
| research.md:1-6 | haiku | Read, Grep, Glob, Bash, WebFetch, WebSearch, Write | L10 "Never answer from memory"; L12 writes `docs/research/<YYYY-MM-DD>-<topic>.md`, "Write no other file"; L13 "Run commands only to read or measure" |
| documentation.md:1-6 | sonnet | Read, Grep, Glob, Write, Edit, WebFetch | L14 "Write only under docs/ and CHANGELOG.md. Never edit code." |
| implementation.md:1-6 | sonnet | Read, Grep, Glob, Edit, Write, Bash | L14 "Never commit on main" |
| reviewer.md:1-6 | sonnet | Read, Grep, Glob, Bash, Write | L14 writes only `docs/reviews/<date>-<topic>.md` |
| helper.md:1-6 | haiku | Read, Grep, Glob, Edit, Write, Bash | L10 "Make no decisions" |

Agent frontmatter has no `hooks`, `permissionMode` or `mcpServers` keys (test A5).

Skills: `living-docs/SKILL.md` (formats for docs and the handoff note; L64 "Starting docs in a project that has none"); `coding-standards/SKILL.md` (on demand, language sections); `visual-check/SKILL.md` (L8 criteria file first; L14 spawns `lean-rules:reviewer`; L16 "Do not loop to fix automatically").

Hook scripts:

- `scripts/unattended.sh` (4 lines of logic): reads the UserPromptSubmit JSON from stdin, lowercases it, matches `run unattended` at the start or end of the `prompt` field (L5). If it matches, prints the ON message (L6-7). Otherwise prints nothing and exits 0. It never prints JSON, so its output goes into Claude's context as plain text (documented in `lean-rules/docs/systems/unattended-mode.md`, "UserPromptSubmit stdout goes into Claude's context").
- `scripts/handoff-reminder.sh`: on Stop, checks whether changed files are newer than `docs/handoff.md` and, if so, prints a JSON `hookSpecificOutput.additionalContext` (L31). It exits 0 on a repeat Stop (`stop_hook_active`, L4) and never blocks.
- `scripts/git-guard.sh`: PreToolUse for Bash and PowerShell. Returns `permissionDecision` `ask` (L11-22 messages, L158 output) for risky git and delete/overwrite commands, and `deny` for a commit on `main` (L98). It does not look at the Manager versus the subagent, and it does not look at stages.

### 3.3 Enforcement today, hook by hook

`hooks/hooks.json:1` registers: `SessionStart` (cat rules.md), `UserPromptSubmit` (unattended.sh), `PreToolUse` Bash and PowerShell (git-guard.sh, `onFailure: block`), `Stop` (handoff-reminder.sh).

| Hook | What it does | Enforces? |
|---|---|---|
| SessionStart `cat rules.md` | Puts the rules text into context once per session | Advice only. Nothing checks the Manager follows it. Subagents do not get it (`docs/systems/agents.md:17`) |
| UserPromptSubmit `unattended.sh` | Adds the ON message only when the prompt has the phrase. Silent in Standard mode | Advice only. No per-prompt reminder of the stage exists in Standard mode |
| PreToolUse git-guard (Bash, PowerShell) | Asks before risky git and delete/overwrite. Denies commits on `main` | Enforces, but only git and file-deletion safety. Not the loop, not reads, not edits by the Manager |
| Stop `handoff-reminder.sh` | Asks Claude to update the handoff note | Advice only (additionalContext, no block) |
| Agent files | Tool lists and job descriptions | Partly enforced by tool lists (a subagent cannot get tools it is not given), but the Manager's own tool list is not restricted |
| Test suite | Checks the files and the hook outputs | Test only, not runtime |

Confirmed by `docs/decisions-log.md:12`: "6. Approval stops and decision log are written instructions only." (decided by the user, 2026-12-08, "The user's decisions (Research gate)"). So the approval stops were a deliberate choice not to build hook enforcement. This was written before the reported failure. Reversing it is a user decision.

Also: `docs/systems/unattended-mode.md` and `docs/systems/git-guard.md` both say the mode/guard is documented as text plus a hook, and "Nothing turns it off."

Nothing today: knows the current stage; refuses a Read, Grep, Glob, Edit or Write from the Manager; knows whether an approval was given; blocks a stop when the Manager did work outside an agent.

### 3.4 Claude Code hook capabilities (official docs)

Source: `https://code.claude.com/docs/en/hooks` (fetched 2026-12-08; WebFetch slices). Quotes are from the fetched text.

- Hooks for tool calls inside a subagent: "When a subagent calls a tool, tool events such as `PreToolUse` and `PostToolUse` fire the same configured hooks as in the main conversation, and the input carries the `agent_id` and `agent_type` common input fields that identify the subagent." (Configuration section.)
- `agent_id` / `agent_type` are documented as identifying "the subagent ... the hook fires in", and `agent_type` is "Present when the session uses `--agent` or the hook fires inside a subagent." The docs do not state the value on the main thread in the text I read. **Inference, not verified:** a PreToolUse call with no `agent_id` comes from the main thread. This is the key fact for the Manager-versus-agent test and needs a live check (see section 5).
- PreToolUse `permissionDecision`: `"allow"` (skips prompt; deny and ask rules still apply), `"deny"` (prevents the call; reason shown to Claude), `"ask"` (prompts the user; reason shown to the user), `"defer"` (only with `-p`). Multiple hooks: "precedence is `deny` > `defer` > `ask` > `allow`." Exit code 2 routes like `deny`. (PreToolUse decision control section.)
- Stop: `decision: "block"` with `reason` prevents stopping; `hookSpecificOutput.additionalContext` continues the conversation with non-error feedback. Stop input includes `stop_hook_active`: "true when Claude Code is already continuing as a result of a stop hook. Check this value ... to avoid blocking on a condition that will never resolve." (Stop hook input and Stop decision control.)
- SubagentStart input includes `agent_id` and `agent_type` (text: "SubagentStart hooks receive `agent_id` ... and `agent_type` with the agent name that the matcher filters on"). SubagentStart can return `additionalContext`, which is added to the subagent's context.
- SubagentStop: `stop_hook_active`, `agent_id`, `agent_type`, `agent_transcript_path`, `last_assistant_message`; `transcript_path` is "the main session's transcript".
- UserPromptSubmit: may add `additionalContext` "alongside the submitted prompt"; exit code 2 blocks the prompt. Each `additionalContext` string is capped at 10,000 characters.
- `onFailure` on a handler: `"continue"` or `"block"`, Claude Code v2.1.295 or later. Without it, most hook failures let the action go ahead. It has no effect on Stop, SubagentStop, TaskCompleted, TeammateIdle or async hooks. (Block the action when a hook fails.)
- Stop and UserPromptSubmit fields for the transcript: the Stop input includes `transcript_path` (common field). Its format was not read in the docs text I could see.
- PostToolUse fires once per tool call, concurrently for parallel calls.

Not in the text I could read: the full `Common input fields` table (I did not see whether `transcript_path` or `agent_id` is listed there for every event), the exact input schema of the `Agent` tool (in particular whether `subagent_type` is in `tool_input`), and the transcript file format. These are open (section 5).

### 3.5 Design options built inside lean-rules

Each option lists the mechanism, what it catches in the reported failure, what it wrongly blocks, and the cost. Cost numbers come from the test file and `docs/landing.md`.

**(a) PreToolUse gate on main-thread reads and edits.** Matcher on `Read|Grep|Glob|Edit|Write|Bash|PowerShell` (or a subset). A new script reads the payload. If there is no `agent_id` (inferred main thread) and the stage file says Standard mode with no stage agent spawned for the current stage, return `deny` with a reason that names the agent to spawn (for example "spawn lean-rules:research first"). Subagent calls (with `agent_id`) pass.
- Catches: the exact reported case (Read of boss code before any research agent).
- Wrongly blocks: the Manager reading `docs/` or `rules/` to answer a question; `git status` and other read-only Bash; the Manager writing living docs (rules.md:15 tells it to), so an exemption for `docs/`, `CHANGELOG.md` and `.claude/` is needed; a user's question that a file read answers; any Bash command the script cannot classify.
- Cost: a state-file read per guarded call (git-guard already costs about 14 ms per Bash call, `docs/systems/git-guard.md` line 9, so adding a second PreToolUse Bash hook adds cost). Tests S2, S3 (exact groups), S5 (≤15 files) and S7 (exact file list) must change. Current file count 14 leaves one file of room under S5.
- Unknown: whether a Read in a subagent is what the Manager wanted (it is allowed by design). A Manager can bypass the gate by spawning a `general-purpose` agent, since the gate only checks `agent_id` unless it also checks the spawn type (needs the `Agent` tool input check).

**(b) Per-session stage state, advanced by approval phrases.** A `UserPromptSubmit` script matches an approval line from the user and writes the stage into a state file. The approach mirrors `unattended.sh` (same raw-JSON regex method, tests U1-U11). The stage moves Research → Documentation → Implementation → Final, with an approval needed between stages. Advance from an agent finishing is a separate question (see (d)).
- Catches: makes (a) and (c) possible. Without it nothing knows the stage.
- Wrongly: phrase false positives ("approved" in a quoted message; `unattended.sh` already accepts quotes and tags as edge cases in `docs/systems/unattended-mode.md`). A phrase grammar must be written and tested. A user who types an approval in the wrong words is stuck (needs a fallback phrase or a plain question to the user).
- Where to keep state: inside the project (for example `.claude/`, committed, shared by sessions) or in the user's home folder (per device, not per project). Both are open (section 6).
- Cost: a new script and file. Writing project files from a hook is a new behaviour for this plugin.

**(c) UserPromptSubmit reminder naming the stage and the agent.** `additionalContext` on each prompt: "Standard mode. Stage: Research. Next: spawn lean-rules:research. Do not read project files yourself." Needs the stage state from (b); with no state it can only say the default.
- Catches: makes the rule visible at the moment of each request, which the SessionStart text does not do after long sessions. Its effect is advice; it cannot stop a read.
- Wrongly: adds tokens on every prompt (documented 10,000-character cap; the cost scales with each prompt). Current unattended.sh costs 0 tokens unless the phrase matches; a reminder every prompt removes that.
- Cheapest option. Works on its own (fixed text) if (b) is not built yet.

**(d) Stop check that flags work done outside an agent.** A Stop hook reads `transcript_path` and checks whether the Manager's own tool calls in this turn (no `agent_id`) were Read/Grep/Glob/Edit/Write on project files while the stage needed an agent. It returns `decision: "block"` with a reason (so Claude continues and must correct), or `additionalContext`. `stop_hook_active` stops the loop (docs quote above).
- Catches: the turn in which the Manager read code, even if (a) is not built. Works after the fact, so the reads happen before the block.
- Wrongly: the parsing of the transcript format is not verified (not read in the docs; the house-rules code was out of scope). A Manager that did legitimate reads (answering a question) is blocked unless the rule has an exemption.
- Cost: reading the transcript on every Stop. Test budget: a new Stop handler must be added to test S2 (event set) and the Stop tests.
- Existing precedent in lean-rules: `handoff-reminder.sh` is the Stop hook, and it uses `additionalContext` only (`handoff-reminder.sh:31`), not `block`.

**(e) Unattended mode.** `unattended.sh` already sees the phrase (`unattended.sh:5-7`). A gate can read an "unattended on" flag from the state file (b) and then: skip the approval stops (the stage advances when the agent finishes, not on an approval), but keep the agent-spawn requirement from (a). That means unattended changes only the approval step, which matches `rules.md:22-23` ("Skip the three approval stops ... Permission prompts and git-guard still apply"). Nothing in the rules text says the Manager may skip agents in unattended mode, so the gate's agent requirement is a reading of the rules that should be confirmed.
- Open: when the unattended flag ends. `rules.md:23` says "until that prompt's goal is done; then it ends". No hook can see "goal done" except the Manager's own final summary. Options in section 6.

**Advice-only status quo.** Keep the rules text as the only enforcement; add a clear line to rules.md ("Do not read or edit project files yourself in Standard mode") and a test. Cheapest, changes nothing at runtime, and by the reported failure it did not stop the Manager. Recorded as option 0 for comparison.

### 3.6 Tests and verification in lean-rules

- `lean-rules/tests/test_lean_rules.py` (574 lines, standard library only, not shipped). Run from repo root: `python lean-rules/tests/test_lean_rules.py` (`test_lean_rules.py:4`).
- Run on 2026-12-08 at repo HEAD `5fa8cf1`: **RESULT: PASS (156 cases)**, exit 0. Speeds (from the run): SessionStart 2.3 ms (limit 50), unattended.sh 4.4 ms (limit 50), git-guard 14.6 ms and 14.0 ms (limit 200), handoff-reminder 11.1 ms (limit 200). Output file: `/tmp/claude-0/s/546642580150/scratchpad/lean_tests.txt`.
- Structure checks: S2 event set exactly SessionStart, UserPromptSubmit, PreToolUse, Stop (line 99). S3 PreToolUse exactly two groups, Bash and PowerShell (lines 102-106). S5 ≤15 files and ≤40,960 bytes (lines 118-120). S7 exact file list (lines 125-131).
- Texts: R1 SessionStart prints rules.md byte for byte (line 156); R3 rules.md contains every phrase in the PHRASES list (lines 160-175).
- Agents: A1-A8 (lines 114-122), including model and tool lists.
- Git-guard: cases G1-G94 (some numbers unused), including a commit on `main` denied (G27, G29).
- Handoff reminder: H1-H11 (from line 395 on).
- Marketplace: M1-M3 (lines 164-170).
- CI: `.github/workflows/verify.yml` runs this file on every push and pull request (lines 55-57 in the workflow, the "Run the lean-rules test suite" step).
- Gaps in the test file: nothing tests a live Claude Code run. The file's own docs say so: `lean-rules/docs/systems/tests-and-ci.md`, "Not provable by the script ... the ask pop-up, stdout-as-context", plus a manual live check list (lines 46-55 of that doc). Nothing tests whether the Manager follows the rules text.

## 4. What I could not check, and why

- Live behaviour of PreToolUse on the Manager. Needs a Claude Code session in a scratch repo: check whether the Read/Grep/Glob/Edit/Write payload has no `agent_id` on the main thread and has it inside a subagent. Not run: no session was started by this research.
- The full text of the `Common input fields` table in the hooks docs (fetch cut before it).
- The `Agent` tool's input schema, in particular whether `subagent_type` appears in `tool_input` for a PreToolUse on the Agent tool. Needed for (a) and for closing the general-purpose bypass.
- The exact transcript file format (needed for (d)). Not read.
- Whether a SessionStart `cat` output survives context compaction or `/clear` (the matcher covers compact and clear, `hooks/hooks.json:1`; the effect was not tested).
- Windows PowerShell behaviour of the gate (lean-rules says Windows needs Git Bash, `docs/landing.md:13`); not tested here.
- Which marketplace name is live (section 3.1 mismatch).

## 5. Open questions

A. Should the Standard-mode gate block main-thread reads of project files as well as edits?
- A) Block reads and edits of any project file (strictest; matches the reported failure exactly).
- B) Block edits only, plus Bash commands that read code (medium; leaves reads open).
- C) Block reads and edits of source-code paths only; allow `docs/`, `CHANGELOG.md`, `.claude/` and read-only git (suggested: matches the failure, keeps living-docs work; the Manager already writes living docs per `rules.md:15`).

B. Where does the stage state live?
- A) In the project, under `.claude/` (committed; shared by every session and by a fresh clone).
- B) In the user's home folder (per device; not shared; no project file written).
- C) In the project's `docs/handoff.md` only (no new file; the Stop hook and the Manager already maintain it; weakest signal).
- Suggested: A, because it survives a new session and a second account (the handoff rule, `rules.md:15`, has the same goal).

C. Which words count as an approval?
- A) Only a line that starts with the stage words, for example "Research approved" (strict; few false positives).
- B) Any "approved" in the prompt with no question mark (loose; more false positives).
- C) Numbered picks such as "1A" with the stage name (matches the numbered options the rules ask for, `rules.md:20`).
- Suggested: A, with a plain typed fallback message the hook answers, so an approval that is not recognised is said out loud and not silently dropped.

D. When does the unattended flag end?
- A) When the Manager's final summary is written (the Manager signals it; the hook cannot see "goal done").
- B) At the next user prompt that does not contain "run unattended".
- C) Never inside one session; only a new session clears it.
- Suggested: B, because `rules.md:23` ties it to one prompt's goal and the next prompt is the first point the hook can see.

E. What happens when the gate blocks the Manager by mistake?
- A) The deny reason names the exact agent to spawn; the Manager spawns it; no override exists (strict).
- B) The user can type an override phrase ("gate off this turn") that the hook honours for one turn.
- C) The gate only warns (advice) for the first N incidents, then blocks.
- Suggested: B, because a hard block with no way out can stop a turn the user wants, and the override is visible in the transcript.

F. Which design goes first?
- A) Option 0, advice only: a new rule line and a test (no runtime change; repeats the failure risk).
- B) (c) reminder only, fixed text (cheap; no state).
- C) (b)+(c)+(a) together, gate limited per A above (more work; covers the failure).
- D) (b)+(c)+(d): a Stop check and reminder, no pre-tool block (blocks after the reads, not before).
- Suggested: C, limited to source-code paths per question A, because it is the only option that stops the read before it happens.

G. Should this change the decision already logged in `docs/decisions-log.md:12` ("Approval stops and decision log are written instructions only")?
- A) Yes: reverse it, with a dated decisions-log entry and a version bump (`docs/landing.md:62`).
- B) No: keep it and only add advice (option 0).
- Suggested: A, but this is the user's call; it is a reversal of a user decision.

H. Which marketplace name is live: `aj-house-rules` (known_marketplaces.json) or `AjsClaudeCodeTools` (lean-rules.meta.json)?

I. Spawn-type bypass: should the gate also block a `general-purpose` or other non-lean-rules subagent spawn (needs the Agent tool's `subagent_type`, not yet checked)?

## 6. Recommendation (ranked)

1. Option C of 3.5 (state + reminder + pre-tool gate on source-code reads and edits, with the exemptions in open question A). Stops the reported failure before the read. Needs the live check in section 4 first.
2. Option D of 3.5 (Stop check) as a second layer, if the gate in 1 is too strict. Does not stop the read, but catches it.
3. Option B of 3.5 (reminder only). Cheap, advice only.
4. Option 0 (advice only). Already in place; did not stop the failure.

The recommendation is a research ranking, not a design decision. Decisions belong to the user.

## 7. Notes on this log

- Written by the Research step. No code changed. The only other file written is the scratch test output in `/tmp/claude-0/s/546642580150/scratchpad/lean_tests.txt`.
- House-rules material: none used. The Manager's course correction (same day) dropped it, and I did not read files under `claude-house-rules/` after that message.
