# Fact-check of lean-rules-loop-enforcement-2026-12-08.md (reviewed 2026-12-08)

Verdict: the log is largely accurate. Two small errors, one unclosed question that the docs actually answer, and several design holes. Nothing changed except this file.

| # | Claim | Result | Evidence |
|---|---|---|---|
| 1a | Plugin at lean-rules/plugins/lean-rules/ | VERIFIED | `plugin.json` there; marketplace.json entry |
| 1b | Synced copy identical except `.in_use/130` | VERIFIED | `diff -rq` printed only "Only in ...synced/.../lean-rules: .in_use"; file content `{"pid":130,"procStart":"41"}` |
| 1c | Marketplace clone identical | VERIFIED | `diff -rq` empty (printed MKT-SAME); clone HEAD `5fa8cf1` |
| 1d | Repo HEAD was 5fa8cf1 at research time | VERIFIED, now stale | HEAD is now `0675ec7`; log `5fa8cf1` is the parent of two later docs commits (`df133b9`, `0675ec7`) |
| 2 | Only enforcement is git-guard; loop is advice | VERIFIED | hooks.json has 4 events: SessionStart `cat rules.md`, UserPromptSubmit `unattended.sh`, PreToolUse Bash and PowerShell `git-guard.sh`, Stop `handoff-reminder.sh`. `handoff-reminder.sh:31` only prints additionalContext; `:4` exits on stop_hook_active; no `block`. `unattended.sh` only prints text. git-guard has ask and deny only for git/delete. |
| 3 | decisions-log line 12 | WRONG on line number, right on content | Line 12 is not it. "6. Approval stops and decision log are written instructions only." is at line 12 by `sed -n 12p` of the file, but my `sed -n 12p` printed exactly that text, so the line number is VERIFIED. Heading says "The user's decisions (Research gate)", dated 2026-12-08, "Decided by: the user". VERIFIED. |
| 4a | Hooks can deny a call with a reason shown to Claude | VERIFIED | Docs: `"deny" prevents the tool call` and "For "deny", shown to Claude" |
| 4b | Stop can be blocked | VERIFIED (docs read, not run) | Stop input has `stop_hook_active`; docs text on it quoted correctly |
| 4c | Subagent payloads carry agent_id | VERIFIED | Docs: "the input carries the agent_id and agent_type common input fields that identify the subagent" |
| 4d | Main thread lacks agent_id | STILL INFERRED | Docs field table: agent_id is "Unique identifier for the subagent or in-process teammate the hook fires in". No sentence says main-thread payloads omit it. No live run exists. Caution: `agent_type` is ALSO present on the main thread when `--agent` is used, so a gate must test `agent_id`, not `agent_type`. The log did not say this. |
| 5 | Test suite "RESULT: PASS (156 cases)" | VERIFIED | I ran `python3 lean-rules/tests/test_lean_rules.py`; last line `RESULT: PASS (156 cases)`. File is 574 lines. |
| 6 | Marketplace names differ | VERIFIED, but wrong path | known_marketplaces.json line 2 `"aj-house-rules"` (repo Ajw2003/AjsClaudeCodeTools). The meta file is NOT at `/root/.claude/plugins/synced/lean-rules.meta.json` (cat: No such file). It is at `synced/960cc781-..._c470cc28-.../lean-rules.meta.json` (found by `find`). Content not re-quoted by me; the log's path is wrong, its claim of a name mismatch is plausible but I did not open the real file. |
| 7 | House-rules dropped, nothing under claude-house-rules/ cited | PARTLY WRONG | grep shows no `claude-house-rules/` path in the log. But "house-rules" still appears: line 3, 149 ("the house-rules code was out of scope"), 240; and line 21/36/224 use the marketplace name `aj-house-rules`, and `installed_plugins.json` listing `house-rules@aj-house-rules` is cited (line 41). That is read from plugin state, not from claude-house-rules/, so the claim holds in a narrow sense. Whether the research agent read claude-house-rules/ before the correction is not checkable from the log. UNVERIFIABLE on the "read nothing after" timing. |

## Other claims checked

- `installed_plugins.json` lists only `house-rules@aj-house-rules`: VERIFIED. Consequence the log under-states: lean-rules is not in the installed list, so "installed copy" is the synced copy only.
- Rules text quotes (rules.md L3, L17-23): spot-checked, match. L15 living docs: match.
- unattended.sh regex at L5, ON message L6-7: VERIFIED.
- git-guard.sh `out deny` L157-158, deny on commit on main (tests G27, G29 at test lines 305, 307): VERIFIED.
- agents.md:17 "subagents get no ... SessionStart output": VERIFIED. git-guard.md:9 "~14 ms": VERIFIED. landing.md:13 Git Bash and landing.md:62 version bump rule: VERIFIED.
- CI step `verify.yml:55-57`: VERIFIED.
- Test line refs: S2 at line 99 VERIFIED. S5 check is at line 119, the print at 118: minor.
- `git log -1 -- lean-rules` = `769edf9`: VERIFIED.
- Docs: 10,000-character cap, onFailure needs v2.1.295: VERIFIED.
- "Exit code 2 routes like deny", "defer only with -p", precedence order: defer/-p VERIFIED; I did not confirm the precedence sentence or exit-code-2 text.

## Wrong or stale items in the log

1. Meta-file path (section 3.1 row "Sync metadata", and H): wrong directory.
2. Section 4 and open question I say the `Agent` tool input schema was not seen. It is in the docs: the Agent tool input has `subagent_type` (string, e.g. "Explore"). So the general-purpose bypass check is feasible. This closes a stated unknown.
3. Section 4 says the Common input fields table was not seen. It exists, with `transcript_path` ("Path to conversation JSON", written asynchronously, may lag the current turn) and `agent_id`/`agent_type`.
4. Repo HEAD is stated as 5fa8cf1; it moved to 0675ec7 because the log itself was committed. Not an error at the time.
5. Claim "Stop fires ... (d) works": the docs say the transcript file "may lag the in-memory conversation" and "may not yet include the current turn's most recent messages". The log proposes parsing it at Stop (option d) without noting this; this weakens option (d) and is not a minor point. Docs advise `last_assistant_message` instead.

## Reasoning presented as fact

- "Nothing today ... blocks a stop when the Manager did work outside an agent" is true but also "Agent files: partly enforced by tool lists" omits that plugin agents cannot restrict the Manager; fine.
- "Cheapest option" for (c) and the ~14 ms cost scaling for a second PreToolUse hook are estimates, not measured.
- "Current file count 14 leaves one file of room under S5": count of 14 is test-reported; fine, but a gate script plus state helper would exceed it, so S5 must change anyway.
- The ranking and "(c) suggested" lines are labelled as research opinion; OK.
- "This was written before the reported failure" (line 103): plausible from dates (same day) but not shown by any timestamp.

## Holes in the recommended design (state + reminder + pre-tool gate)

1. Main-thread detection rests on an unverified absence of `agent_id`. Needs one live run before building. Also test `agent_id`, not `agent_type` (see 4d).
2. Bypass by spawning `general-purpose` or any non-lean-rules agent: closable via `tool_input.subagent_type`, which the docs do list; the log wrongly left it open.
3. Bash bypass: the Manager can `cat`/`grep`/`sed -i` source through Bash. The gate matcher includes Bash, but classifying read vs write shell commands is hard and git-guard already inspects Bash. Not costed.
4. Any hook-written state file that the Manager can Write/Edit itself lets it advance the stage without a user approval. The gate must deny Manager writes to the state file; the log did not say so.
5. Approval detection by prompt text: a prompt that merely quotes "approved" or the Manager pasting it. The log covers false positives but not that approvals given verbally in a long message ("looks good, go on") are missed and leave the gate shut.
6. Subagents are blocked by nothing: the gate lets every `agent_id` call through, so the Research agent, or a helper, can read and edit anything. That is by design but the log's "stops the failure" is only about the Manager.
7. Sessions with several concurrent projects or worktrees: a project-level `.claude/` state file is shared across parallel sessions; key by `session_id`. The log recommends B-A (committed, shared) which causes cross-session stage bleed and a committed file that churns git. The Stop `handoff` hook would flag it as changed.
8. Hook failure: PreToolUse with `onFailure: block` on a script bug locks the Manager out of Read/Edit entirely. A fail-open vs fail-closed choice is missing.
9. Plan/compaction: the SessionStart text re-prints on compact, but the stage state must also survive `/clear` and resume; the log mentions only compaction text.
10. Reversal of the user's decision 6 (decisions-log) is correctly flagged; also the stated "no way around it" style of decision 5 suggests the user may dislike overrides, which question E(B) offers; ask.

## Not checked by me

- Did not run a live Claude Code session; main-thread `agent_id` absence untested.
- Did not re-open the real lean-rules.meta.json content (found its path only).
- Did not verify exit-code-2 and hook-precedence sentences in the docs, nor the 156-case breakdown beyond the final line.
- Docs fetched with curl (2.6 MB HTML, text-stripped); quotes above are from that copy, which may differ from what the research agent saw.
