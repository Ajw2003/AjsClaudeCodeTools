# loop-enforcement (F11)

Status: specified, 0% (roadmap.md). Nothing is built. Open questions at the end need the user's answer before the Implementation step.

## In plain words

Today the Iteration Loop (Research, approval, Documentation, approval, Implementation, approval, Final Pass/Fail) is only written advice (`rules/rules.md:18-20`). The decision "Approval stops ... are written instructions only" (`decisions-log.md:12`) is reversed by the user on 2026-12-08 (decisions-log.md, entry "Loop enforcement"). Reported failure: asked to tune a boss fight, the Manager read the code itself and skipped Research.

This feature adds a hook gate. Terms:
- **Manager** = the main Claude (`rules.md:3`). A tool call is the Manager's when its hook input has no `agent_id` key. Live test, Claude Code 2.1.339: main-thread Read, Agent and Bash payloads had no `agent_id` and no `agent_type`; subagent payloads had both (`docs/research/lean-rules-agent-id-live-test-2026-12-08.md`, "Conclusion"). The gate tests `agent_id`, never `agent_type`, because `agent_type` also appears on the main thread under `--agent` (docs: hooks "Common input fields", `agent_type`).
- **Stage** = where the loop is: `research`, `documentation`, `implementation`, `review`, `done`.
- **Phase** = `work` (the stage's agent may run) or `wait` (the agent returned; the user has not approved yet).
- **Source code** = any file inside the project that is not "open" (defined below).
- **State** = a small text file per session holding stage and phase.

What the gate does:
1. The Manager may not read, search, or change source code, and may not run shell commands outside a short harmless list. It must spawn the right `lean-rules:` agent. The refusal says which.
2. The Manager may not spawn a non-lean-rules agent (for example `general-purpose`), nor a lean-rules agent that is ahead of the stage.
3. The stage moves forward only when an agent of that stage has returned AND the user then approves with a numbered pick or exactly `approved`.
4. Subagents are never blocked by this gate. Docs (`.md` files and `docs/`) stay open to the Manager.
5. The user can type an override phrase to let one turn through. If the gate script itself breaks, it lets the call through and says so (fail-open).
6. "Run unattended" skips the approval wait but still needs the agents.

## Files

- New: `lean-rules/plugins/lean-rules/scripts/loop-gate.sh`: POSIX `sh`, no Python, no `jq`, no `eval`, never sources the state file. Budget ≤ 7,500 bytes. One script, four modes chosen by its first argument: `gate`, `prompt`, `stop`, `substop`. Unknown mode: exit 0, log an error.
- Changed: `hooks/hooks.json` (below), ≤ 1,900 bytes (was ≤ 1,200, `landing.md:45`).
- Changed: `plugin.json` `version` 0.1.0 to 0.2.0 (rule: `landing.md:62`).
- Unchanged: `rules/rules.md` (2,995 of 3,000 bytes, test R2 at `test_lean_rules.py:158`; no room). The refusal messages teach the Manager.
- Plugin total: 15 files (test S5 allows 15, `test_lean_rules.py:119`), total cap 38,900 bytes (was 30,626, `landing.md:56`; S5 hard limit 40,960 is unchanged).

### hooks.json (exact; replaces `hooks/hooks.json`)

Existing entries are kept byte for byte (`hooks.json:1`). Added: a second `UserPromptSubmit` handler, a third `PreToolUse` group, a `SubagentStop` event, a second `Stop` handler. Every new handler has `"onFailure": "continue"` (fail-open, see "When the script breaks"; values documented under hooks "Block the action when a hook fails").

```json
{"hooks":{
"SessionStart":[{"matcher":"startup|resume|clear|compact","hooks":[{"type":"command","command":"cat \"${CLAUDE_PLUGIN_ROOT}/rules/rules.md\"","timeout":5}]}],
"UserPromptSubmit":[{"hooks":[
 {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/unattended.sh\"","timeout":5},
 {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh\" prompt","timeout":5,"onFailure":"continue"}]}],
"PreToolUse":[
 {"matcher":"Bash","hooks":[{"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh\"","timeout":10,"onFailure":"block"}]},
 {"matcher":"PowerShell","hooks":[{"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/git-guard.sh\"","timeout":10,"onFailure":"block"}]},
 {"matcher":"Read|Write|Edit|NotebookEdit|Grep|Glob|Bash|PowerShell|Agent","hooks":[{"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh\" gate","timeout":5,"onFailure":"continue"}]}],
"SubagentStop":[{"matcher":"^lean-rules:","hooks":[{"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh\" substop","timeout":5,"onFailure":"continue"}]}],
"Stop":[{"hooks":[
 {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/handoff-reminder.sh\"","timeout":5},
 {"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/scripts/loop-gate.sh\" stop","timeout":5,"onFailure":"continue"}]}]}}
```

The file may be written on one line (as now) or several; the test parses JSON. Why these hooks work (docs, https://code.claude.com/docs/en/hooks):
- Matcher with only letters and `|` is an exact list of tool names ("Matcher patterns"). Tool name `Agent` is as seen live (payload line 3 of the live test).
- A matcher containing `^` or `:` is a regular expression, unanchored. Plugin subagents have `agent_type` `my-plugin:name`, so `^lean-rules:` matches only lean-rules agents (SubagentStart section).
- PreToolUse `deny` makes Claude see the reason; deny beats ask and allow when several hooks answer ("PreToolUse decision control"). So the gate and git-guard (which run side by side on Bash) combine safely.
- Stop and SubagentStop carry `last_assistant_message`; use it, not the transcript, which "isn't guaranteed to include the final message at Stop time" (Stop input).
- `onFailure` has no effect on Stop and SubagentStop (they never block here anyway).

## State

- Folder: `${CLAUDE_PLUGIN_DATA}/loop/` (the plugin's data folder, which "survives plugin updates", hooks docs "Reference scripts by path"; it is per device, outside every project, so never in git). If `CLAUDE_PLUGIN_DATA` is empty: `${TMPDIR:-/tmp}/lean-rules-loop/`.
- File: `<session_id>`, keeping only characters `A-Za-z0-9_-`. Any other character in `session_id`: fail-open case (log it).
- Format: plain `key=value` lines, read with `grep`/`sed`, never executed:

| Key | Values | Meaning |
|---|---|---|
| `stage` | research, documentation, implementation, review, done | Where the loop is |
| `phase` | work, wait | `wait` = stage agent returned, approval pending |
| `asked` | 0, or a number n ≥ 2 | n = highest option number in the Manager's last approval question; 0 = none asked |
| `unattended` | 0, 1 | Run unattended is on |
| `override` | 0, 1 | The user's override covers this turn |
| `warned` | 0, 1 | The user was already told about a gate error this session |

- No file = fresh session = `stage=research phase=work asked=0 unattended=0 override=0 warned=0`. This is not an error.
- Writes: build the whole file in `<file>.tmp.$$`, then `mv` it over (one writer wins; parallel hooks cannot half-write).
- Cleanup: when a fresh state file is created, delete files in the folder older than 7 days (`find <dir> -type f -mtime +7 -delete`).
- Protected: any tool call, from the Manager or a subagent, whose raw input holds the folder path is denied with message M-STATE (check: `grep -F` of the folder path on the raw input). The loop cannot be advanced by writing the file. This check runs first, even under override.
- Survives compaction (same `session_id`). `/clear` and resume: whether `session_id` changes is not stated in the docs (hooks, SessionStart input) and was not tested. Design: a new `session_id` starts at `research`; the same one continues. Live check 10 settles which happens. See Q4.

## Mode `prompt` (UserPromptSubmit)

Input: `prompt`, `session_id`. Read `prompt` from raw JSON like `unattended.sh` (`tr '\n' ' '`, lower-case, regex over `"prompt":"..."`, `unattended.sh:3-5`). Order of steps, first to last:

1. Clear `override` to 0 (a new prompt ends the old override).
2. Override phrase (Q1, suggested `override loop gate`): the prompt starts or ends with it (same rule as `run unattended`: `unattended.sh:5`, ignoring case, trailing `.` or `!`). Set `override=1`, print P-OVERRIDE.
3. Unattended phrase: the same regex as `unattended.sh:5`. Set `unattended=1`. If `stage=done`: set `stage=research`. If `phase=wait`: do step 6 as if approved. (Printing the ON message stays `unattended.sh`'s job; this script prints nothing for it.)
4. Approval shape. After trimming whitespace and lower-casing, the whole prompt is one of:
   - exactly `approved`; or
   - a numbered pick: 1 or 2 digits, then at most one letter, then at most one `.` or `)`. Regex (whole prompt): `[0-9]{1,2}[a-z]?[.)]?`. Examples that count: `1`, `2.`, `3)`, `1a`. Examples that do not: `approved.`, `approved please`, `yes`, `option 1`, `1 and 2`, `10 files`, an empty prompt.
5. If the prompt has approval shape:
   - `phase=work`: do nothing, print nothing (a bare `1` in ordinary chat is not an approval).
   - `phase=wait` and `asked=0`: not counted. Print P-NOTCOUNTED with reason R1.
   - `phase=wait` and a numbered pick whose number is greater than `asked`: not counted. Print P-NOTCOUNTED with reason R2.
   - `phase=wait`, `asked` ≥ 2, and `approved` or a pick 1..`asked`: counted: go to step 6.
   - `stage=done` (phase is always `work` there): a counted-shape prompt leaves `done` as it is; nothing is printed.
6. Advance: `research`→`documentation`→`implementation`→`review`; set `phase=work asked=0`. Print P-APPROVED. (`review` has no approval; it ends when the reviewer returns, see `substop`.)
7. Prompt without approval shape (free text):
   - `phase=wait`: set `phase=work asked=0` at the same stage (the user gave feedback, so the stage agent may run again).
   - `stage=done`: set `stage=research phase=work asked=0 unattended=0` (a new task starts a new loop). Q5.
8. Error warning: if the error log (below) holds a line for this session and `warned=0`, set `warned=1` and print P-ERROR.
9. Fresh state file: also do the cleanup above.

A numbered pick advances whatever the number means (the user's decision 3). So a pick of an option such as "2. revise" also advances. See Q6.

## Mode `substop` (SubagentStop)

Input: `agent_type`, `session_id`. Matcher already limits to `lean-rules:*`.

| `agent_type` | When | Effect |
|---|---|---|
| `lean-rules:research` | `stage=research` | stage agent returned |
| `lean-rules:documentation` | `stage=documentation` | stage agent returned |
| `lean-rules:implementation` | `stage=implementation` | stage agent returned |
| `lean-rules:reviewer` | `stage=review` | `stage=done phase=work asked=0 unattended=0` (the final Pass/Fail is the end of "that prompt's goal", `rules.md:23`; this also ends unattended mode) |
| anything else | any | no change (a helper, or an agent out of its stage, never moves the loop) |

"Stage agent returned": if `unattended=1`, move straight to the next stage with `phase=work`; else set `phase=wait asked=0`. Repeated SubagentStop for the same stage while `phase=wait` changes nothing. A subagent that crashed also fires SubagentStop; it counts as returned (the user's approval still decides what happens next). SubagentStop also fires for Claude Code's internal agents with an empty or `--agent` type (hooks, SubagentStop section); they do not match `^lean-rules:` and are ignored.

## Mode `stop` (Stop, end of the Manager's turn)

Input: `last_assistant_message`, `session_id`, `stop_hook_active`.

1. Clear `override` to 0 (the override lasts one turn).
2. If `phase=wait`: find the option lines of `last_assistant_message`. Un-escape `\n` to a real newline, then a line is an option line when, after optional spaces and any of `*`, `-`, `>`, it starts with 1 or 2 digits followed by `.` or `)`. Let n be the highest number on an option line. If the message has option lines numbered 1 and 2, and n is greater than the current `asked`, set `asked=n`. Otherwise change nothing.
3. `stop` only ever raises `asked`; it never clears it. So the second Stop that the handoff reminder can cause (`handoff-reminder.sh:4`, `stop_hook_active`) cannot erase a question.

This is how the hook knows the last Manager message was an approval question: an agent of the stage has returned (`phase=wait`) AND the Manager's final message held a numbered list with at least options 1 and 2. A pick is valid only up to the highest listed number.

## Mode `gate` (PreToolUse, the main job)

Input: `tool_name`, `tool_input`, `cwd`, `session_id`, `agent_id` (maybe absent). Project root `R` = `$CLAUDE_PROJECT_DIR` ("the project root where the session started", hooks docs), else the payload `cwd`. Relative paths are resolved against the payload `cwd`. Field reading: same `sed` pattern and un-escaping as git-guard (`git-guard.md:29-33`), applied to `file_path`, `notebook_path`, `path`, `pattern`, `command`, `subagent_type`, `session_id`, `cwd`.

Steps, first match wins. "Allow" = print nothing, exit 0. "Deny" = print the JSON in "Answer", exit 0.

1. State folder path in the raw input: deny M-STATE (any caller).
2. `agent_id` key present: allow. (Subagents are free; so are nested ones if they carry `agent_id`, see "Untested".)
3. `override=1`: allow.
4. `phase=wait` and the call is covered below as a Read/Search/Change/Bash/Agent call that the stage would otherwise refuse: deny M-WAIT. In `wait`, covered calls that are allowed in `work` for any stage are still refused only if they are source, Bash outside the list, or an Agent call; open paths stay open.
5. By tool:

| Tool | Rule |
|---|---|
| Read | Path = `file_path`. Source: deny M-SRC. Open: allow. |
| Grep | Path = `path`, or `R` when absent. Source: deny M-SRC. Open: allow. |
| Glob | Allow when `path` is open, or `pattern` ends `.md` or starts `docs/`. Else deny M-SRC. (Absent `path` = `R`.) |
| Write, Edit | Path = `file_path`. Source: deny M-EDIT. Open: allow. |
| NotebookEdit | Path = `notebook_path`. Source or unreadable: deny M-EDIT. (The field name is not in the hooks docs; if it is wrong the call is denied, which is the safe side. Live check 11.) |
| Bash | Allowlist rule below. Not allowed: deny M-BASH. |
| PowerShell | Same rule, lower-cased, with the PowerShell word list below. |
| Agent | `subagent_type` must start `lean-rules:`; else deny M-TYPE (a missing type counts as "no type"). Then the agent must be allowed by the stage table; else deny M-EARLY. Else allow. |

6. A Read, Write, Edit or NotebookEdit with no readable path: deny M-SRC or M-EDIT.

### Open or source (exact)

1. Make the path absolute (prefix payload `cwd` + `/` if it does not start `/` or a drive letter); change `\` to `/`; remove `/./`.
2. A `..` segment anywhere: source.
3. Not equal to `R` and not under `R/`: open (outside the project, for example a scratch folder).
4. Else strip `R/`. Open when the rest ends `.md` (any case) or starts `docs/`. Everything else, including the project root itself, `.json`, `.sh`, `.py`, `.yml`, `.txt`, `.claude/` and `agents/*.md`-style non-`.md` files, is source. (`agents/*.md` and `rules/rules.md` end in `.md`, so they are open.)

### Bash and PowerShell allowlist (the answer to the reviewer's `cat`/`sed -i` bypass)

Default is deny. The Manager's shell command is allowed only if all of these hold:
1. The command holds none of: `>`, `<`, a backtick, `$(`, `(`.
2. Split on `&&`, `||`, `;`, `|`, `&` (`git-guard.md:38`). Every segment's first word (folder path and `.exe` stripped, `git-guard.md:40`) is in the list: Bash `ls pwd date whoami echo mkdir true false`; PowerShell `ls dir pwd get-location get-date echo write-output mkdir md`; or is `git` with subcommand (skip `-C <dir>`, `-c <x>`, other `-word`, as `git-guard.md:51`) in `status log branch switch tag remote rev-parse fetch pull add commit push`.
3. No segment of a `git log` holds `-p` or `--patch`.

So `cat`, `head`, `sed`, `awk`, `grep`, `find`, `python`, `node`, `git diff`, `git show`, `git checkout` and every redirect are denied. The Manager reads docs with the Read tool. This is a safety net, not a sandbox: an agent-free route through a shell word the list allows is not known, but a quoting trick the parser misreads could exist, as `git-guard.md:11` says of itself. git-guard still runs on every Bash call beside this gate.

### Which agent in which stage (Agent tool, `phase=work`)

| Stage | Agents the Manager may spawn |
|---|---|
| research | research |
| documentation | research, documentation, reviewer (reviews the plan, `reviewer.md` description) |
| implementation | research, documentation, implementation, reviewer, helper |
| review | all five |
| done | all five |

Refused when `phase=wait` (M-WAIT). The agent named in messages as `<AGENT>`: research→`research`, documentation→`documentation`, implementation→`implementation`, review→`reviewer`, done→`research`. `<Stage>` shows `Research`, `Documentation`, `Implementation`, `Review`, `Done`. A requested type that is `lean-rules:<unknown name>` is M-EARLY.

### What the Manager may still do itself

Reply and ask the user; spawn the agents above; Read, Grep, Glob, Write, Edit on open paths (docs, `.md`); the harmless shell commands above; tools the gate does not cover (WebFetch, WebSearch, task lists, MCP tools, `SubagentHandback`).

### Answer

One JSON line, exit 0 always: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"<message>"}}`. Escape `\` and `"` in the message (as `git-guard.md:121`). Allow = no output. Exit 2 is never used. In `permission_mode` `bypassPermissions` a hook deny still applies (`git-guard.md:120` relies on hooks being the one layer that holds; not re-tested here).

## Messages (exact; `<OVERRIDE>` = the phrase from Q1; `<cmd>` = the command cut to 80 characters + `...`)

| Key | Text |
|---|---|
| M-SRC | `lean-rules loop gate: as the Manager you may not read or search source code yourself. The loop is at <Stage>. Spawn lean-rules:<AGENT> and let it do this. You may still read and write docs (.md files and the docs/ folder), talk to the user, and spawn the right agent. If this is a mistake, the user can start a message with "<OVERRIDE>".` |
| M-EDIT | `lean-rules loop gate: as the Manager you may not change source code yourself. Source is changed only by lean-rules:implementation, which the loop reaches after Research and Documentation are approved. The loop is at <Stage>. Spawn lean-rules:<AGENT>. You may still write docs (.md files and the docs/ folder). If this is a mistake, the user can start a message with "<OVERRIDE>".` |
| M-BASH | `lean-rules loop gate: as the Manager you may run only harmless commands (ls, pwd, date, echo, mkdir, and git status, log, branch, switch, tag, remote, rev-parse, fetch, pull, add, commit, push), with no redirects. "<cmd>" is not one of them. The loop is at <Stage>. Spawn lean-rules:<AGENT> to run it, or read docs with the Read tool. If this is a mistake, the user can start a message with "<OVERRIDE>".` |
| M-TYPE | `lean-rules loop gate: the Manager may start only lean-rules agents. "<type>" is not one. The loop is at <Stage>. Spawn lean-rules:<AGENT>. If this is a mistake, the user can start a message with "<OVERRIDE>".` (`<type>` = the `subagent_type`, or `no type`) |
| M-EARLY | `lean-rules loop gate: lean-rules:<requested> comes later in the loop. The loop is at <Stage>. Spawn lean-rules:<AGENT> first. If this is a mistake, the user can start a message with "<OVERRIDE>".` |
| M-WAIT | `lean-rules loop gate: the <Stage> agent has returned and the user has not approved it yet. Ask the user now: a short plain summary, then numbered options. Spawn no agent and touch no source until they answer with a number or "approved". If this is a mistake, the user can start a message with "<OVERRIDE>".` |
| M-STATE | `lean-rules loop gate: that path is the loop's stage record. Only the hooks change it. The stage moves when the user approves.` |
| P-APPROVED | `lean-rules: the user's approval was counted. The loop is now at <Stage>. Next: spawn lean-rules:<AGENT>.` |
| P-NOTCOUNTED | `lean-rules: "<prompt>" was not counted as an approval: <reason>. The loop stays at <Stage>, waiting.` R1 = `your last message was not a numbered question (options 1 and 2 at least)`; R2 = `the number is higher than the options you offered (<asked>)`. `<prompt>` cut to 40 characters. |
| P-OVERRIDE | `lean-rules: loop gate override is ON for this turn only. The Manager may read and change source and spawn any agent until the turn ends.` |
| P-ERROR | `lean-rules: the loop gate hit an error and let a call through (fail-open). Details: <error log path>.` |

P-* go to stdout as plain text, which becomes Claude's context beside the prompt (`unattended-mode.md:35`; hooks docs, UserPromptSubmit).

## Run unattended

Skips the approval wait only: at `substop` the stage moves on with no `wait`. The agent rules stay: the Manager still cannot read or change source, and still spawns each stage's agent in order (`rules.md:18, 23`: "Skip the three approval stops", the agents are not skipped; `unattended-mode.md:39`: "Agents run in the normal order"). It ends when the reviewer returns, or the session ends (Q2 gate answer a: later prompts without the phrase do not end it, `decisions-log.md:48`). Gap: if the Manager never runs the reviewer, the flag stays on until a reviewer returns or the session ends.

## When the script breaks (fail-open, Q2)

A break = a crash, timeout, unreadable input, an unknown mode, an unsafe `session_id`, an unwritable state folder, or a state file whose `stage`/`phase` is not in the table. Result: allow the call (no output, exit 0), append one line to `<state folder>/errors.log`: `<date> <session_id> <mode> <reason>`, and the next `prompt` run prints P-ERROR once per session. A hard crash or timeout is also allowed by the hook default (`"onFailure": "continue"`). The git-guard keeps `"onFailure": "block"` (`git-guard.md:16`); it is the safety check, this gate is a discipline check, and a bug here must not lock the Manager out of the project. Every script path must end in `exit 0`.

## Edge cases and untested cases

- Live test (2.1.339, one run) covered a one-level `general-purpose` subagent only (`...live-test...md`, "What could not be checked"). Not tested: nested subagents, background subagents, other agent types, `--agent` sessions. Design behaviour if they differ: if a subagent call arrives without `agent_id`, the gate treats it as the Manager, so a lean-rules agent could be refused on source. The user sees the refusal, can type the override, and live check 9 must run before release; if it fails, the spec is reopened (not patched silently). Under `--agent X` the main thread still has no `agent_id` and is treated as the Manager.
- `session_id` on `/clear` and resume: untested (live check 10), design handles both outcomes.
- Parallel subagents: each fires SubagentStop; `mv` writes make the last one win; the result is the same state.
- Plan mode, worktrees: not handled specially. Worktree: `R` is `CLAUDE_PROJECT_DIR`, which stays at the original root (hooks docs).
- A Manager `Write` to an open `.md` that is really source (for example `skills/*/SKILL.md`, `agents/*.md`) is allowed (user decision 2).
- The user's `approved` typed while an agent is still running: `phase=work`, ignored.
- Symlinks and case-insensitive file systems are not resolved.

## How it is tested

Cases are added to `lean-rules/tests/test_lean_rules.py` after the H cases, in a block named `LG`. Run order becomes S, R, U, G, H, LG, A, L, C, V, M (`tests-and-ci.md:15`). Each case runs `sh loop-gate.sh <mode>` with JSON on stdin and env `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA=<fresh temp dir>`, `CLAUDE_PROJECT_DIR=<temp project>`. A helper `lg(mode, payload, sid="s1")` returns stdout and exit code; a helper `state(sid)` returns the key/value pairs. "Deny" = the JSON line parses, `permissionDecision` is `deny`, the reason starts `lean-rules loop gate:`, and it contains the quoted agent. "None" = empty stdout, exit 0. The 156 existing cases must still pass, with S2, S3, S5, S7 changed as below. New cases (all exit 0):

Structure (change existing):
- S2 events exactly SessionStart, UserPromptSubmit, PreToolUse, SubagentStop, Stop. S3 PreToolUse = the three groups above, exactly. S3b UserPromptSubmit has two handlers, Stop has two, SubagentStop one; every new handler has `onFailure` `continue`. S7 list adds `scripts/loop-gate.sh`. S5 still ≤ 15 files and ≤ 40,960 bytes.
- LG1 script ≤ 7,500 bytes. LG2 `hooks.json` ≤ 1,900 bytes. LG3 plugin total ≤ 38,900 bytes. LG4 `plugin.json` version is 0.2.0. LG5 script holds no `eval` and no `. ` source command on the state file (grep). LG6 R1 to R4 still pass (rules.md unchanged).

Gate, Manager reads and edits (fresh session, stage research):
- LG7 Read `<R>/src/a.py` deny M-SRC naming `lean-rules:research`. LG8 relative `src/a.py` deny. LG9 `docs/a.md` none. LG10 `README.md` none. LG11 `src/notes.md` none. LG12 `docs/x.py` none. LG13 `/tmp/other/x.py` (outside R) none. LG14 `<R>/docs/../src/a.py` deny. LG15 `<R>/config.json` deny. LG16 `<R>/.claude/settings.json` deny.
- LG17 Grep without `path` deny. LG18 Grep `path` `<R>/docs` none. LG19 Glob `**/*.py` deny. LG20 Glob `docs/**` none. LG21 Glob `**/*.md` none.
- LG22 Write `src/a.py` deny M-EDIT, text holds `lean-rules:implementation`. LG23 Edit `src/a.py` deny. LG24 Edit `docs/a.md` none. LG25 NotebookEdit `notebook_path` `src/n.ipynb` deny. LG26 Read with no `file_path` deny.
- LG27 to LG29 LG7, LG22, LG17 each with `agent_id` set (and `agent_type` `lean-rules:research`) none. LG30 LG7 with `agent_type` set but no `agent_id` deny (the gate tests `agent_id` only).

Gate, Agent tool:
- LG31 `general-purpose` deny M-TYPE. LG32 no `subagent_type` deny, text holds `no type`. LG33 `Explore` deny. LG34 `lean-rules:research` at research none. LG35 `lean-rules:documentation` at research deny M-EARLY naming `lean-rules:research`. LG36 `lean-rules:reviewer` at research deny. LG37 `lean-rules:bogus` deny M-EARLY. LG38 Agent with `agent_id` (nested) none.
- LG39 table test: for each of the five stages and five agents, allow or deny exactly as the stage table says (25 sub-checks, one case).

Gate, shell:
- LG40 Bash `ls -la`, `pwd`, `date`, `echo hi`, `mkdir docs/x`, `git status`, `git log --oneline`, `git add docs/a.md`, `git commit -m x`, `git -C . status`, `ls && git status`: none (11 sub-checks, one case). LG41 `cat src/a.py` deny M-BASH. LG42 `sed -i s/a/b/ src/a.py` deny. LG43 `echo x > src/a.py` deny. LG44 `ls && cat src/a.py` deny. LG45 `git diff` deny. LG46 `git show HEAD` deny. LG47 `git log -p` deny. LG48 `echo $(cat src/a.py)` deny. LG49 `python tools/x.py` deny. LG50 `cat docs/a.md` deny (use Read). LG51 PowerShell `Get-Content src/a.py` deny. LG52 PowerShell `ls` none. LG53 Bash `cat src/a.py` with `agent_id` none. LG54 Bash with a 200-character command: the message cuts it to 80 characters + `...`.

State record:
- LG55 Read of `<CLAUDE_PLUGIN_DATA>/loop/s1` deny M-STATE. LG56 Write of that path with `agent_id` set deny. LG57 Bash `echo x` followed by the folder path deny. LG58 M-STATE also under `override=1`.

Loop (state checked with `state()`):
- LG59 `substop` `lean-rules:research` at fresh session: stage research, phase wait, asked 0. LG60 then Agent `lean-rules:research` deny M-WAIT; Read `src/a.py` deny M-WAIT; Read `docs/a.md` none. LG61 `substop` `lean-rules:documentation` at research: no change. LG62 `substop` `general-purpose` and empty `agent_type`: no change. LG63 `substop` `lean-rules:helper` at implementation: no change. LG64 `substop` twice: same state.
- LG65 `stop` with message `Summary\n1. Approve\n2. Revise` in `wait`: asked 2. LG66 `stop` with one option only (`1. Approve`): asked 0. LG67 `stop` with options `1.` `2.` `3)` and bold `**1.**` style: asked 3 / 2. LG68 `stop` with no options: asked 0. LG69 `stop` with `stop_hook_active` true and no options after asked 2: asked stays 2. LG70 `stop` in `phase=work`: asked stays 0.
- LG71 `prompt` `approved` after LG65: stage documentation, phase work, asked 0, stdout is P-APPROVED naming `lean-rules:documentation`. LG72 `  Approved  ` (spaces, capital) advances. LG73 `1`, `2.`, `3)`, `1a` each advance (separate sessions; `3)` after options up to 3). LG74 `approved.`, `approved please`, `yes`, `option 1`, `1 and 2`, `10 files`, empty: stage research, phase wait, no advance, silent or P-NOTCOUNTED where approval-shaped. LG75 pick `3` with asked 2: no advance, P-NOTCOUNTED reason R2. LG76 `approved` with `wait` but asked 0: no advance, reason R1. LG77 `approved` in `phase=work`: no change, no output. LG78 free text in `wait`: phase work, same stage, asked 0.
- LG79 full loop: research, approve, documentation, approve, implementation, approve, review: each step needs `substop` then `stop` with options then `approved`; at the end `substop` `lean-rules:reviewer`: stage done, unattended 0. LG80 at done all five agents allowed; `approved` and `1` leave done; free text sets research/work.
- LG81 two sessions `s1`, `s2` do not affect each other. LG82 prompt `ls` is free text and changes nothing at work.

Unattended:
- LG83 `prompt` `Run unattended: build X`: unattended 1, stdout empty. LG84 then `substop` research: stage documentation, phase work. LG85 then Read `src/a.py` still deny. LG86 `substop` reviewer at review: done, unattended 0. LG87 `run unattended` at `wait`: advances. LG88 `run unattended` at done: research, unattended 1. LG89 phrase in the middle (`please run unattended and build X`): unattended stays 0.

Override:
- LG90 `prompt` `<OVERRIDE>: look at the code`: override 1, stdout P-OVERRIDE. LG91 then Read `src/a.py`, Agent `general-purpose`, Bash `cat src/a.py`: none. LG92 `stop`: override 0, then Read `src/a.py` deny. LG93 next `prompt` without phrase clears it. LG94 `<OVERRIDE>` at the end of the prompt works.

Fail-open:
- LG95 gate with stdin `not json`: none, exit 0, `errors.log` has a line. LG96 state file with `stage=bogus`: none, log line. LG97 `session_id` `../x`: none, log line, no file written outside the folder. LG98 unknown mode: exit 0, log line. LG99 after LG95, `prompt` prints P-ERROR once and not twice. LG100 `CLAUDE_PLUGIN_DATA` empty: state is kept under `$TMPDIR/lean-rules-loop` and LG7 still denies. LG101 a state file 8 days old (via `os.utime`) is deleted when a fresh session starts.

Output form:
- LG102 every deny line parses as JSON with `hookEventName` `PreToolUse`.

Speed (median of 5, as `tests-and-ci.md:33`): LG103 gate Manager deny ≤ 200 ms (target 15), gate with `agent_id` ≤ 50 ms (target 5), `prompt` ≤ 50 ms (target 5), `stop` ≤ 50 ms (target 5).

Not provable by the script (as `tests-and-ci.md:44`): that Claude Code sends no `agent_id` on the main thread for every tool and version, and that a hook deny stops a real call. Live checks (by hand, new, numbered after the existing 1 to 7 in `tests-and-ci.md:46-55`):
- 8. In a scratch repo with the plugin: ask the Manager to read a `.py` file: the call is refused with M-SRC and the Manager spawns `lean-rules:research`; the Research agent itself reads the file without a refusal; a docs `.md` read passes.
- 9. Nested and background subagents: a lean-rules agent that spawns a subagent, and one started with `run_in_background`; each reads source; check from a recorded payload that `agent_id` is present, and that no refusal appears.
- 10. After `/clear` and after a resume, record `session_id` before and after; check which stage the gate reports.
- 11. The `NotebookEdit` field name (`notebook_path`) and `Glob`/`Grep` default path, from recorded payloads.
- 12. Type the override phrase: one source read passes; the next turn is refused again. Type `approved` after an agent returns: the next stage's agent spawns.

## Known gaps

- Safety net, not a sandbox. The Manager can still run `WebFetch`/`WebSearch` and MCP tools itself; the Bash list is parsed as text (see `git-guard.md:11`); `.md` files that are really prompts or rules are open; symlinks are not followed; a source folder named `docs/` is open.
- A numbered pick advances even when it means "revise" (Q6).
- A user who approves in other words ("looks good, go on") is not counted and the gate stays shut; the Manager is told why (P-NOTCOUNTED only when the prompt had approval shape; otherwise the prompt is free text and returns the stage to `work`, so the agent can run again, but the next stage stays closed). The user must type `approved` or a number.
- A project whose session starts in a sub-folder uses `CLAUDE_PROJECT_DIR` as the root; where that is unset the payload `cwd` is used and can be a sub-folder.
- Unattended can outlast its goal if no reviewer runs (above).
- No new agent reaches the Manager's tools: plugin agents cannot carry hooks (`agents.md:17`), so all gating is in plugin-level hooks.

Budget: script ≤ 7,500 bytes; one extra process start (~5 to 15 ms) on each covered tool call and prompt; 0 tokens unless it prints; ~40 to 90 tokens per refusal. Sources (fetched 2026-12-08): https://code.claude.com/docs/en/hooks ("Common input fields", "Matcher patterns", "PreToolUse input", "PreToolUse decision control", "Stop input", "SubagentStart", "SubagentStop input", "Reference scripts by path", "Block the action when a hook fails"); the live test and the review under `docs/research/lean-rules-*-2026-12-08*.md`.

## Open questions for the user (each has a suggested answer; proposals are also in decisions-log.md)

1. **Q1 Override phrase.** A) `override loop gate`, at the start or end of the prompt, any case (suggested: matches how `run unattended` works). B) `gate off this turn`. C) `loop override`.
2. **Q2 When the script breaks.** A) Fail-open: let the call through, log it, tell the user once (suggested: a bug must not lock the Manager out). B) Fail-closed: refuse everything covered until fixed (git-guard style, `git-guard.md:16`).
3. **Q3 Manager shell commands.** A) Allowlist: only the harmless list, everything else refused (suggested: closes `cat`/`sed -i`). B) A refuse-list of reader and editor commands (weaker, leaks). C) Refuse every Manager shell command.
4. **Q4 `/clear` and resume.** A) A new `session_id` starts again at Research (suggested; the override is the way out). B) A new session in the same project inherits the latest stage within 24 hours (friendlier, but two parallel sessions can mix).
5. **Q5 After Final Pass/Fail.** A) A free-text prompt starts a new loop at Research; a number or `approved` leaves everything open at `done`, so a "send back to Implementation" pick works (suggested). B) Stay at `done`, all agents open, until the user types a reset phrase.
6. **Q6 A number that means "revise".** A) Accept: any listed number advances (suggested; as decided). B) Only option 1 advances; any other number is feedback and returns the stage to `work`.
7. **Q7 What is "source".** A) Open = any `.md` file and the `docs/` folder; everything else is source (suggested). B) Also open `.claude/` and `.github/`. C) Also open `.txt`.
8. **Q8 Which agents the Manager may spawn.** A) Only `lean-rules:*`; `Explore`, `Plan`, `general-purpose` and the rest are refused (suggested). B) Refuse only `general-purpose`.
9. **Q9 Reviewer and helper timing.** A) Reviewer from Documentation on (plan review), helper from Implementation on, as in the stage table (suggested). B) Reviewer only at Review; helper at any stage.
10. **Q10 Limits and version.** A) Approve: script ≤ 7,500 bytes, `hooks.json` ≤ 1,900, plugin ≤ 38,900 (was 30,626), version 0.2.0 (suggested). B) Tighter caps, which may force dropping messages.
11. **Q11 Untested subagents.** A) Run live check 9 (nested and background) before the Implementation step (suggested). B) Build first and run it as part of the live checks.
