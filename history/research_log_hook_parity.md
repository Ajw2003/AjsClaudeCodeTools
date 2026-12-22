# Phase 1 Research Log: Hook Lifecycle & Subcommand Depth Parity

**Source Repository:** `claude-house-rules/plugins/house-rules/scripts/hook.py` (96,919 bytes, 2,312 lines)  
**Target Repository:** `AjsAgyTools/plugins/agy-house-rules/scripts/hook.py` (8,489 bytes, 219 lines)  
**Date:** September 20, 2026  
**Author:** Research Agent (under Project Manager Agent)  
**Target Output Artifact:** `history/research_log_hook_parity.md`

---

## 1. Executive Summary

The primary objective of this research is to establish a rigorous, line-by-line parity blueprint between the mature Claude Code hook engine in `claude-house-rules/plugins/house-rules/scripts/hook.py` (96.9 KB, 2,312 lines) and the native Antigravity lifecycle hook engine in `AjsAgyTools/plugins/agy-house-rules/scripts/hook.py` (8.5 KB, 219 lines).

While `claude-house-rules` implements 12 distinct subcommands covering environment injection, multi-ecosystem coding standards, three-way version integrity, user prompt scope analysis, destructive command gating, artifact custody, runnable verification, planning delegation, subagent announce/verdict transcript probing, handover step-card enforcement, and comment essay harvesting, `AjsAgyTools` currently implements only basic regex gating for `run_command`, rudimentary comment harvesting, a static ephemeral message, and basic template copying on `Stop`.

This research document details:
1. Complete forensic analysis of all 12 subcommands in `claude-house-rules` with exact line citations.
2. Complete architectural mapping of Claude Code hook events (`SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `Stop`, `SubagentStart`, `SubagentStop`) to Google Antigravity lifecycle hooks (`PreInvocation`, `PreToolUse`, `PostToolUse`, `Stop`).
3. Cross-platform Windows engineering requirements (eliminating POSIX assumptions, handling Windows paths, PowerShell commands, and execution aliases).
4. Concrete technical specifications and testing requirements for implementation in Phase 2.

---

## 2. In-Depth Forensic Analysis of All 12 Subcommands in `hook.py`

### Global Engine Design Invariants
Before examining individual subcommands, `hook.py` enforces five global architecture invariants ([`hook-engine.md`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/docs/systems/hook-engine.md)):
1. **STDLIB ONLY** ([`hook.py:8-10`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L8-L10)): No third-party dependencies (`pip`, `npm`, etc.). Runs on any standard CPython 3.8+ interpreter.
2. **Nothing Fails Silently** ([`hook.py:16-22`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L16-L22)): Every failure, unparseable payload, or budget exhaustion must emit a `systemMessage` or write to `stderr`. No bare `except: pass` or silent suppression.
3. **Strict Failure Mode Contract** ([`hook.py:23-31`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L23-L31)):
   - `guard` (`PreToolUse`): Fails **closed** and loud (writes to `stderr`, exits non-zero / denies).
   - `inject` (`SessionStart` / `PreInvocation`): Fails **loud**, not closed (emits system warning, returns 0).
   - `scope` (`UserPromptSubmit` / `PreInvocation`): **Cannot fail** (never reads disk, never raises; falls back to short reminder).
   - `artifact`, `runnable`, `delegate`, `harvest` (`PostToolUse`): Never obstruct, never quiet (emits system diagnostic, returns 0).
   - `handover`, `announce`, `verdict` (`Stop`, `SubagentStart`, `SubagentStop`): Fail **open and loud** (never wedge agent completion or subagent loop).
4. **Decision Trace by Default** ([`hook.py:62-82`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L62-L82)): Emits diagnostic trace lines on paths that would otherwise be silent unless `HOUSE_RULES_TRACE=off`.
5. **No Subprocess in Guard** ([`hook.py:935-979`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L935-L979)): `guard` reads `.git/HEAD` directly from disk; it never forks `git rev-parse` or external processes that could hang the shell.

---

### Subcommand 1: `inject` (Session Initialization & Environment Discovery)
- **Source Location:** [`hook.py:175-274`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L175-L274)
- **Lifecycle Trigger:** `SessionStart` (Claude Code) -> Antigravity `PreInvocation`.
- **Purpose:** Injects standing house rules, machine profiles, preflight checks, and remote handover targets.
- **Detailed Mechanics:**
  - Reads `rules/house-rules.md` ([`hook.py:183`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L183)).
  - Applies voice toggle: `_apply_voice_toggle` ([`hook.py:159-173`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L159-L173)). If `HOUSE_RULES_VOICE=off`, strips `### The voice` section while preserving the plain-language rules above it.
  - Reads `rules/environment.md` ([`hook.py:204-217`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L204-L217)). If missing or empty (normal on fresh clones), dynamically detects machine profile via `_detect_environment()` ([`hook.py:99-118`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L99-L118)): OS, platform, Python version/path, and presence of tools (`git`, `sh`, `bash`, `pwsh`, `powershell`, `node`, `npm`).
  - Preflight warnings ([`hook.py:121-150`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L121-L150)): Warns if Python < 3.8, if `git` is missing on PATH, or on Windows if `sh.exe` (Git for Windows) is missing.
  - Handover target block ([`hook.py:234-262`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L234-L262)): When running in a remote container/sandbox (`CLAUDE_CODE_REMOTE`), instructs agent to discover and record the human's host environment in `rules/handover-target.md`.
- **Output:** Emits `additionalContext` containing preamble + house rules + environment profile + preflight warnings + handover target context.

---

### Subcommand 2: `standards` (Multi-Ecosystem Coding Standards Detection)
- **Source Location:** [`hook.py:369-496`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L369-L496)
- **Lifecycle Trigger:** `SessionStart` (Claude Code) -> Antigravity `PreInvocation`.
- **Purpose:** Discovers project tech stack markers and dynamically injects modular coding standards from `rules/standards/`.
- **Detection Algorithm:**
  - Fast shallow directory scan `_standards_scan_dirs(root)` ([`hook.py:290-310`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L290-L310)): Root + 1 level of subdirectories, strictly skipping heavy vendor folders: `node_modules`, `Library`, `Temp`, `obj`, `bin`, `.git`.
  - Manual override check: Reads `.claude/standards` (or `.agents/standards`). If file exists, loads exactly the standards named in it.
  - Universal baseline: `coding-philosophy.md` is always selected ("applies to all languages and stacks").
  - Unity / C# detection (`_has_unity_markers`, [`hook.py:312-327`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L312-L327)):
    - Looks for `ProjectSettings/ProjectVersion.txt`, an `Assets/` directory, or any `*.csproj` file.
    - Parent directory climbing (`_unity_markers_in_parent`, [`hook.py:336-360`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L336-L360)): If the project root itself is named `Assets`, ascends to parent directory to find the real project root and scan sibling services (e.g. backend Node relays).
    - Injects: `csharp-unity-standards.md`.
  - Node / JavaScript / TypeScript detection (`_has_node_markers`, [`hook.py:329-334`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L329-L334)):
    - Checks for `package.json`, `tsconfig.json`, `deno.json`.
    - Injects: `web-js-ts-node-standards.md`.
  - Python ecosystem detection (extension for Antigravity):
    - Checks for `pyproject.toml`, `requirements.txt`, `setup.py`, `Pipfile`, `tox.ini`, `*.py`.
    - Injects: `python-standards.md`.
- **Output:** Formats synthesized preamble stating which document governs which language and injects the markdown text.

---

### Subcommand 3: `versioncheck` (3-Way Version Integrity)
- **Source Location:** [`hook.py:638-731`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L638-L731)
- **Lifecycle Trigger:** `SessionStart` (Claude Code) -> Antigravity `PreInvocation`.
- **Purpose:** Prevents running stale plugins by executing a three-way comparison:
  1. Currently installed plugin version (`.claude-plugin/plugin.json` or `plugin.json`).
  2. Local marketplace clone version (`~/.claude/plugins/marketplaces/<market>/.../plugin.json`).
  3. Remote GitHub default branch version (`https://raw.githubusercontent.com/.../plugin.json` via HTTP GET with 4s timeout).
- **Outdated Marker Integration:**
  - If a version mismatch is detected, writes a temporary marker file (`_write_outdated_marker`, [`hook.py:592-605`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L592-L605)): `tempfile.gettempdir()/house-rules-outdated-<session_id>.json`.
  - Emits a high-visibility warning banner in `SessionStart` / `PreInvocation`.
  - Guard consumes the marker (`_read_and_clear_outdated_marker`, [`hook.py:607-632`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L607-L632)) on the session's first tool execution, gating the command and prompting the user once to update before proceeding.

---

### Subcommand 4: `scope` (User Prompt Scope & Intent Analysis)
- **Source Location:** [`hook.py:802-839`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L802-L839)
- **Lifecycle Trigger:** `UserPromptSubmit` (Claude Code) -> Antigravity `PreInvocation`.
- **Purpose:** Dynamically tailors house rules reminders based on prompt complexity and risk:
  - Default: `SCOPE_REMINDER_SHORT` ([`hook.py:760-764`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L760-L764)).
  - Command / Execution hint detection (`_SCOPE_COMMAND_HINT_RE`, [`hook.py:793-797`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L793-L797)): Prompts mentioning `run`, `install`, `build`, `deploy`, `shell`, `powershell`, `write`, `edit`, `git`, `test` trigger the full `SCOPE_REMINDER` ([`hook.py:737-758`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L737-L758)).
  - Go-Ahead detection (`_SCOPE_GOAHEAD_RE`, [`hook.py:782-787`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L782-L787)): Prompts matching `implement`, `execute`, `go ahead`, `build it`, `do it`, `proceed`, `ship it` trigger appending `SCOPE_DELEGATE_CLAUSE` ([`hook.py:770-776`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L770-L776)), directing delegation to the executor subagent.
- **Contract Invariant:** Cannot fail. Any parsing error recovers to emitting `SCOPE_REMINDER_SHORT` and returning 0 (a crash on prompt submit would erase the user's prompt).

---

### Subcommand 5: `guard` (Deterministic Command Gating & Branch Ownership)
- **Source Location:** [`hook.py:1012-1109`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1012-L1109)
- **Lifecycle Trigger:** `PreToolUse` on `run_command` (`Bash|PowerShell`).
- **Purpose:** Enforces security backstop, auto-approving safe read-only queries and gating destructive commands.
- **Git Branch Ownership Engine (`branch_ownership`, [`hook.py:955-979`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L955-L979)):
  - Reads `.git/HEAD` directly without subprocess execution.
  - Detached HEAD or invalid ref -> resolves to "not mine".
  - If branch starts with `claude/` (or `agent/` / `agy/`):
    - Plain `git commit` and plain `git push` are **exempted** and allowed without prompting!
    - Force-push (`push --force`, `push -f`), `reset`, `revert`, `clean -fd`, `rebase`, `merge` are **never exempted**.
    - Commands specifying `-C <dir>`, `--git-dir`, or `--work-tree` (`_OTHER_REPO_RE`, [`hook.py:932`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L932)) withhold branch exemptions because they target repositories other than the detected checkout.
- **Priority Gating Buckets:**
  - `GUARD_R1`: Hidden windows, backgrounding (`-WindowStyle Hidden`, `Start-Process`, `Start-Job`, `-AsJob`, `nohup`, `disown`, trailing `&`).
  - `GUARD_R3`: Git history modification & remote operations (`push --force`, `reset`, `revert`, `clean`, `rebase`, `merge`, `filter-branch`, `cherry-pick`).
  - `GUARD_R4`: Filesystem & process destruction (`rm -rf`, `Remove-Item`, `del /f`, `rmdir /s`, `Stop-Process`, `taskkill`, `pkill`, `kill -9`, `Clear-Content`, `truncate`, `git checkout --`, `git restore`, `git stash drop`).
- **Safe Read-Only Auto-Approval:**
  - Verified inspection commands (`git status`, `git diff`, `git log`, `dir`, `ls`, `cat`, `type`, `Get-ChildItem`, `Get-Content`, `where.exe`, `grep`, `pytest`, `npm test`) are auto-approved.

---

### Subcommand 6: `artifact` (Artifact Custody & Path Verification)
- **Source Location:** [`hook.py:1157-1200`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1157-L1200)
- **Lifecycle Trigger:** `PostToolUse` on file write/replace tools.
- **Purpose:** Enforces that documentation and deliverables reside in the project repository rather than temporary directories or ephemeral scratchpads.
- **Mechanics:**
  - Matches document extensions (`_ARTIFACT_EXT_RE`, [`hook.py:1140`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1140)): `.md`, `.txt`, `.html`, `.csv`, `.json`, `.svg`, `.pdf`.
  - Detects outside-project locations (`_OUTSIDE_PATTERNS`, [`hook.py:1118-1123`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1118-L1123)): `.claude/plans/`, `AppData/Local/Temp/`, `tmp/`, `temp/`, `scratchpad`.
  - Injects guidance (`ARTIFACT_NOTE`, [`hook.py:1148-1154`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1148-L1154)):
    - Generated/visual deliverables (`.html`, `.csv`, `.json`, `.svg`, `.pdf`) must be copied to `docs/generated/`.
    - Hand-authored documentation (`.md`, `.txt`) belongs in `docs/` or `docs/plans/`.

---

### Subcommand 7: `runnable` (Whole Workflows & Script/Compiled Verification)
- **Source Location:** [`hook.py:1240-1291`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1240-L1291)
- **Lifecycle Trigger:** `PostToolUse` on file write.
- **Purpose:** Enforces the "deliver a whole workflow" rule: newly created scripts or compiled source files must be tested before handover.
- **Mechanics:**
  - Script extensions (`_RUNNABLE_EXT_RE`, [`hook.py:1213-1215`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1213-L1215)): `.py`, `.js`, `.mjs`, `.cjs`, `.ts`, `.sh`, `.ps1`, `.bat`, `.cmd` or `Dockerfile`, `docker-compose.yml`.
    - Injects `RUNNABLE_NOTE` ([`hook.py:1202-1211`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1202-L1211)): Requires running the script twice against realistic input to verify clean exit and state persistence.
  - Compiled code extensions (`_COMPILED_EXT_RE`, [`hook.py:1225`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1225)): `.cs` (C# / Unity / .NET).
    - Injects `COMPILE_NOTE` ([`hook.py:1227-1237`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1227-L1237)): Warns that "should compile" is a guess; must be compiled with the real toolchain (`dotnet build` or Unity batch mode), or marked `UNTESTED:`.

---

### Subcommand 8: `delegate` (Planning Exit Interception)
- **Source Location:** [`hook.py:1323-1340`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1323-L1340)
- **Lifecycle Trigger:** `PostToolUse` on `ExitPlanMode`.
- **Purpose:** Enforces model tiering: once planning is complete, execution must be delegated to the executor subagent rather than burning context on the planning model.
- **Rules Injected (`DELEGATE_NOTE`, [`hook.py:1298-1320`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1298-L1320)):
  - Hands implementation to `@house-rules:executor` (pinned to Sonnet/Flash at low effort).
  - Passes real committed plan file path.
  - Multi-group plans require one delegation per group.
  - Exemption rule: only skipped if the task touches <= 1 file AND is <= 3 steps (must explicitly state the count in chat).
  - Multi-file tasks must pass `isolation: "worktree"`.

---

### Subcommand 9: `announce` (Subagent Start Verification)
- **Source Location:** [`hook.py:1460-1518`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1460-L1518)
- **Lifecycle Trigger:** `SubagentStart` (Claude Code) -> Antigravity `PreToolUse` on `invoke_subagent`.
- **Purpose:** Audits subagent spawns and reports declared vs runtime configuration.
- **Mechanics:**
  - Extracts `agent_type`, `agent_id`, `effort` ([`hook.py:1477-1479`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1477-L1479)).
  - Reads declared agent definition from `agents/<name>.md` (`_declared`, [`hook.py:1408-1446`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1408-L1446)) to extract declared model, effort, and calculate SHA256 digest.
  - Detects forced environment overrides (`CLAUDE_CODE_SUBAGENT_MODEL_FORCE`, `CLAUDE_CODE_SUBAGENT_MODEL`, [`hook.py:1501-1506`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1501-L1506)).
  - Emits diagnostic system message: `house-rules: subagent starting - <agent_type> | id <id> | declared model <m> effort <e> | digest <hash>`.

---

### Subcommand 10: `verdict` (Subagent Stop & Transcript Audit)
- **Source Location:** [`hook.py:1598-1717`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1598-L1717)
- **Lifecycle Trigger:** `SubagentStop` (Claude Code) -> Antigravity `PostToolUse` on `invoke_subagent`.
- **Purpose:** Verifies which model actually served the subagent by probing the transcript JSONL and catches suspicious completions.
- **Transcript Probing Logic (`_transcript_candidates`, [`hook.py:1520-1544`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1520-L1544)):
  - Checks direct `agent_transcript_path`.
  - Reconstructs candidate paths from `parent_transcript` and `agent_id` under `subagents/agent-<id>.jsonl`.
  - Extracts observed models, assistant turns, tool calls, and final text (`_observed_models`, [`hook.py:1558-1596`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1558-L1596)).
  - Model verification: Asserts whether observed models match declared model (`MATCH` vs `MISMATCH`).
  - Completion Sanity Checks ([`hook.py:1691-1706`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1691-L1706)):
    - Flags `SUSPICIOUS COMPLETION: 0 tool calls across N assistant turns`.
    - Detects deferral phrases (`_DEFERRAL_PHRASES`: "i'll report back", "i have launched", "i'm about to start", etc.), warning that the subagent stopped prematurely without delivering results.

---

### Subcommand 11: `handover` (Command Handover & Step-Card Verification)
- **Source Location:** [`hook.py:1783-1832`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1783-L1832)
- **Lifecycle Trigger:** `Stop` on model completion.
- **Purpose:** Enforces that commands handed over to the user satisfy all 6 mandatory step-card fields:
  1. Navigation: Absolute directory path + instruction to open terminal there.
  2. Shell: Named in prose and matching code fence tag (`powershell`, `bash`, `cmd`).
  3. Command: Exact copy-pasteable command, executable from anywhere.
  4. Expected output: Preceded by `You should see:`.
  5. Untested flag: `UNTESTED:` prefix on the first line above code fence if unverified.
  6. Numbering: `### Step N of M` heading per action.
- **Suppression Invariant (`_reply_needs_the_handover_check`, [`hook.py:1770-1780`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1770-L1780)):
  - If the reply contains code blocks (` ``` `) but already includes `---`, `###`, and `You should see:`, the check **stands down silently**. Compliant replies are never nagged.
  - Retries (`stop_hook_active: true`) stand down quietly to prevent duplicate nagging.

---

### Subcommand 12: `harvest` (Comment Essay & Inline TODO Harvesting)
- **Source Location:** [`hook.py:2113-2253`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L2113-L2253)
- **Lifecycle Trigger:** `PostToolUse` on file write/edit tools.
- **Purpose:** Scans written code for long-form comment blocks that represent architectural reasoning or design post-mortems and directs them to `docs/` via the archivist subagent. Also harvests inline `TODO`, `FIXME`, `HACK`, `BUG`, `NOTE` markers into `comment_harvest.jsonl`.
- **Parsing Mechanics:**
  - Source file restriction (`_HARVEST_EXT_RE`, [`hook.py:1862-1865`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1862-L1865)): `.cs`, `.py`, `.js`, `.ts`, `.go`, `.rs`, `.java`, `.cpp`, `.sh`, `.ps1`. Skips `.md` or `.json`.
  - Linear single-pass scanner (`_harvest_comment_runs`, [`hook.py:1900-1975`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1900-L1975)): Detects single-line (`//`, `#`, `--`) and multi-line (`/* */`, `<# #>`, `"""`, `'''`) comment runs.
  - Thresholds: Default 3 lines (`HARVEST_MIN_LINES`) and 150 characters (`HARVEST_MIN_CHARS`).
  - Budget ceiling: 3.0s wall-clock limit (`HARVEST_BUDGET_SECONDS`, [`hook.py:1875`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1875)). Abandoned scans report bytes and timeout loudly rather than hanging.
  - Prose filtering (`_harvest_is_prose`, [`hook.py:1977-2005`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1977-L2005)):
    - Rejects license headers (`copyright`, `spdx`, `licensed under`).
    - Rejects generated code markers (`<auto-generated`, `do not edit`).
    - Rejects commented-out code (lines ending with `;`, `{`, `}`, `,` or starting with keywords).
    - Requires at least 2 sentences of prose.
  - Header exemption: Top-level module docstrings, shebangs, and encoding preambles are preserved.
  - Injects guidance (`HARVEST_NOTE`, [`hook.py:1838-1857`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1838-L1857)): Tells agent to move reasoning to `docs/systems/*.md` or `docs/Decisions.md` and delegate the transfer to `@house-rules:archivist`.

---

## 3. Comprehensive Mapping to Antigravity Lifecycle Hooks

Antigravity operates on a 4-hook model (`PreInvocation`, `PreToolUse`, `PostToolUse`, `Stop`) defined in [`.agents/hooks.json`](file:///C:/Users/aj/.gemini/antigravity/builtin/skills/agy-customizations/docs/hooks.md). The table below specifies exactly how all 12 subcommands map to Antigravity's lifecycle:

| Subcommand | Claude Code Event | Antigravity Lifecycle Hook | Matcher / Target | Antigravity Output Contract |
|---|---|---|---|---|
| **`inject`** | `SessionStart` | **`PreInvocation`** | N/A (runs before turn) | `{"injectSteps": [{"ephemeralMessage": "..."}]}` |
| **`standards`** | `SessionStart` | **`PreInvocation`** | N/A (runs before turn) | Injected into `ephemeralMessage` alongside rules |
| **`versioncheck`** | `SessionStart` | **`PreInvocation`** | N/A (runs before turn) | Injected into `ephemeralMessage` + session marker |
| **`scope`** | `UserPromptSubmit` | **`PreInvocation`** | N/A (inspects user prompt) | Appended to `ephemeralMessage` |
| **`guard`** | `PreToolUse` | **`PreToolUse`** | `"matcher": "run_command"` | `{"decision": "allow" \| "ask" \| "deny", "reason": "..."}` |
| **`announce`** | `SubagentStart` | **`PreToolUse`** | `"matcher": "invoke_subagent\|send_message"` | `{"decision": "allow"}` + log/audit output |
| **`artifact`** | `PostToolUse` | **`PostToolUse`** | `"matcher": "write_to_file\|replace_file_content\|multi_replace_file_content"` | `{}` (and audit logs) |
| **`runnable`** | `PostToolUse` | **`PostToolUse`** | `"matcher": "write_to_file"` | `{}` (and audit logs) |
| **`harvest`** | `PostToolUse` | **`PostToolUse`** | `"matcher": "write_to_file\|replace_file_content\|multi_replace_file_content"` | `{}` + appends to `comment_harvest.jsonl` |
| **`delegate`** | `PostToolUse` | **`PostToolUse`** | `"matcher": "write_to_file"` (plan files) or planning exit | `{}` (and audit logs) |
| **`verdict`** | `SubagentStop` | **`PostToolUse`** | `"matcher": "invoke_subagent\|send_message"` | `{}` (and audit logs) |
| **`handover`** | `Stop` | **`Stop`** | N/A (turn completion) | `{"decision": "allow" \| "continue", "reason": "..."}` + step cards |

---

## 4. Cross-Platform Windows & Antigravity Compatibility Analysis

1. **Path Handling & Slashes**:
   - POSIX paths use `/` while Windows uses `\`. Antigravity payloads often supply Windows drive paths (`C:\Users\aj\...`).
   - All path normalizations must use `os.path.normpath` or `pathlib.Path`.
   - Regex matches for file paths must account for both separators: `[\\/]`.
   - File extension checks must always be case-insensitive (`re.IGNORECASE`), as NTFS is case-preserving but case-insensitive.

2. **No POSIX System Calls**:
   - `claude-house-rules` contains zero `os.chmod` or `posix` module calls in `hook.py`.
   - On Windows, file execution permissions do not rely on Unix permission bits `0o755`. Script execution is managed via file association or passing interpreters explicitly (`python`, `powershell`, `cmd`).

3. **Shell Execution & Interpreters**:
   - Windows cmd vs PowerShell: In Antigravity on Windows, commands run via PowerShell or `cmd.exe`.
   - Windows App Execution Aliases: Windows ships a stub `python3.exe` that opens the Microsoft Store if Python is not installed. `run.cmd` or direct `python` invocation must resolve the real CPython interpreter.
   - Guard patterns must continue to detect both PowerShell idioms (`Remove-Item -Recurse`, `Start-Process`, `Stop-Process`, `Clear-Content`, `-WindowStyle Hidden`) and cmd/bash idioms (`rm -rf`, `del /f`, `kill -9`).

4. **Temporary Directory & Session State**:
   - Temp directories must be obtained via `tempfile.gettempdir()`, avoiding hardcoded `/tmp` paths.
   - Marker files (`house-rules-outdated-<session_id>.json`) must sanitize session IDs using `re.sub(r"[^0-9A-Za-z_-]", "_", session_id)`.

---

## 5. Parity Gap Analysis: `claude-house-rules` vs `AjsAgyTools`

| Feature / Subcommand | `claude-house-rules/hook.py` | Current `AjsAgyTools/hook.py` | Parity Status | Required Action for Parity |
|---|---|---|---|---|
| **`inject`** | Full dynamic environment detection, voice toggle, preflight warnings, remote handover target | Static 3-line string in `handle_pre_invocation` | **Major Gap** | Port `_detect_environment`, `_preflight_warnings`, `_apply_voice_toggle`, and dynamic rule loading |
| **`standards`** | Fast shallow scanner, Unity root climbing, C# / Node / TS detection, overrides | None (static markdown files exist in repo but are never detected or injected) | **Major Gap** | Port `_standards_scan_dirs`, `_has_unity_markers`, `_has_node_markers`, Python marker checks, and preamble synthesizer |
| **`versioncheck`** | 3-way version check (installed vs marketplace vs GitHub), session marker file | None | **Missing** | Implement version checker and marker logic for Antigravity plugin version |
| **`scope`** | Regex prompt analysis, command hints, go-ahead triggers, risk scoring | None | **Missing** | Port prompt regexes (`_SCOPE_COMMAND_HINT_RE`, `_SCOPE_GOAHEAD_RE`) into `PreInvocation` |
| **`guard`** | 14 patterns across 3 buckets, `.git/HEAD` direct branch ownership, `claude/` branch commit/push exemptions | 15 patterns, no branch ownership checks, no commit exemptions | **Partial Gap** | Port `branch_ownership`, `_git_dir`, `_OTHER_REPO_RE`, and `owned-branch-exempt` logic |
| **`artifact`** | Matches 7 extensions, detects 4 outside patterns, distinguishes `docs/` vs `docs/generated/` | None | **Missing** | Implement file path inspection and destination guidance |
| **`runnable`** | Inspects 9 script extensions + 2 bare files + `.cs` compiled code; whole workflow rules | None | **Missing** | Port runnable and compiled code inspection |
| **`delegate`** | Intercepts plan exit, enforces executor subagent, <= 3 steps & 1 file exemption | None | **Missing** | Port plan delegation rules to `PostToolUse` / `PreToolUse` |
| **`announce`** | Extracts agent type, effort, inspects `agents/<name>.md`, SHA256 digest, model overrides | None | **Missing** | Add `PreToolUse` handler for `invoke_subagent` / `send_message` |
| **`verdict`** | Probes JSONL transcript, detects model MISMATCH, 0 tool calls, deferral phrases | None | **Missing** | Add `PostToolUse` handler for `invoke_subagent` / `send_message` |
| **`handover`** | Evaluates 6 step-card fields, silent suppression on compliant cards, retry suppression | Copies static `templates/step-card.html` to artifact dir | **Partial Gap** | Port reply inspection and step-card validation |
| **`harvest`** | Linear comment run scanner, budget-bounded (3s), prose filter, license/generated exclusion | Simple regex for `TODO\|FIXME` on content | **Major Gap** | Port `_harvest_comment_runs`, `_harvest_is_prose`, `_harvest_blocks`, and threshold config |

---

## 6. Implementation Architecture Plan for Phase 2

1. **Refactor `AjsAgyTools/plugins/agy-house-rules/scripts/hook.py`**:
   - Port all core utility functions (`read_payload`, `emit`, `trace`, `branch_ownership`, `_harvest_comment_runs`, etc.) as standard-library-only Python.
   - Maintain dual invocation support:
     - Direct CLI subcommand execution (`python hook.py guard`, `python hook.py standards`, etc.) for testability and parity.
     - Event-driven Antigravity dispatching (`python hook.py PreInvocation`, `PreToolUse`, `PostToolUse`, `Stop`) as configured in `hooks.json`.

2. **Update `AjsAgyTools/plugins/agy-house-rules/hooks.json`**:
   - Update matchers:
     - `PreInvocation`: runs `PreInvocation` handler (combining `inject`, `standards`, `versioncheck`, `scope`).
     - `PreToolUse`: matcher `run_command|invoke_subagent|send_message` (dispatching to `guard` or `announce`).
     - `PostToolUse`: matcher `write_to_file|replace_file_content|multi_replace_file_content|invoke_subagent|send_message` (dispatching to `artifact`, `runnable`, `harvest`, `delegate`, or `verdict`).
     - `Stop`: runs `Stop` handler (evaluating `handover` step cards and summary HTML).

3. **Expand `AjsAgyTools/tests/test_hooks.py`**:
   - Implement comprehensive unit test suites covering all 12 subcommands, branch ownership exemptions, comment harvesting thresholds, and Antigravity hook contracts.

---

*Phase 1 (Research) completed successfully. Full research log recorded in `history/research_log_hook_parity.md`.*
