# Research Log: Native Antigravity Architecture & `AjsAgyTools` Design

**Date:** 2026-09-20  
**Author:** Research Agent  
**Target Repository:** `Ajw2003/AjsAgyTools`  
**Current Workspace:** `C:\Users\aj\.gemini\antigravity\worktrees\AjsClaudeCodeTools\add_mattpocock_skills`  
**Status:** Completed  

---

## Executive Summary

This research establishes the complete architectural blueprint and migration strategy for creating a new, dedicated repository: **`AjsAgyTools`** (`Ajw2003/AjsAgyTools`). This repository will serve as the native home for Antigravity (AGY) tools, plugins, skills, and the ported `house-rules` system.

We conducted an exhaustive audit of:
1. **GitHub CLI Credentials & Status**: Validated authentication for user `Ajw2003`, confirming full permissions (`repo`, `workflow`, `gist`) to create and push `Ajw2003/AjsAgyTools`.
2. **Antigravity Customization Architecture**: Extracted authoritative specifications from local built-in Antigravity skills (`agy-customizations` and `antigravity_guide`) regarding directory structures, discovery rules, precedence, and plugins.
3. **Hook Lifecycle Mapping**: Analyzed the differences between Claude Code's hook engine and AGY's native hook lifecycle (`PreToolUse`, `PostToolUse`, `PreInvocation`, `PostInvocation`, `Stop`), providing exact payload transformations.
4. **Windows Native Execution**: Resolved shell incompatibilities (`sh` vs `cmd.exe`/PowerShell) to ensure hooks run reliably without POSIX dependencies.
5. **Skill Integration**: Verified CLI mechanics for adding community skills (including Matt Pocock's skills via `npx skills add --agent antigravity`) and native workspace discovery.

---

## 1. GitHub CLI Verification & Repository Strategy

### 1.1 Authentication & Status Check
- **Command Executed:** `gh auth status`
- **Output Result:**
  - Account: `Ajw2003` (keyring)
  - Active: `true`
  - Protocol: `https`
  - Token Scopes: `'gist'`, `'read:org'`, `'repo'`, `'workflow'`
- **Repository Listing:** `gh repo list Ajw2003 --limit 10` confirmed active repos including `Ajw2003/AjsClaudeCodeTools`, `Ajw2003/AjsSkills`, and `Ajw2003/Ajs_Agentic_Superpowers`.
- **Target Repository:** `Ajw2003/AjsAgyTools` is not yet taken and can be created cleanly via:
  ```powershell
  gh repo create Ajw2003/AjsAgyTools --public --description "Antigravity (AGY) tools, plugins, skills, and native house-rules"
  ```

---

## 2. Native Antigravity Customization Architecture

Based on built-in specifications from `C:\Users\aj\.gemini\antigravity\builtin\skills\agy-customizations\`:

### 2.1 Discovery Locations & Precedence
Antigravity discovers customizations by walking upward from the current working directory to the workspace/repository root:
1. **Workspace Root Customizations:** Located in `.agents/` (or `.agent/`, `_agents/`, `_agent/`).
2. **Directory-Level Rules:** `AGENTS.md` and `GEMINI.md` placed directly in directories (hierarchically discovered and applied to that directory and all subdirectories).
3. **Explicit Configurations:** Customizations declared in `.agents/skills.json` or `.agents/plugins.json`.
4. **Global Configurations:** Machine-local settings in `~/.gemini/config/`.
5. **Built-in Bundled Customizations:** Shipped with the AGY application.

### 2.2 Repository Directory Structure for `AjsAgyTools`
To function simultaneously as a standalone plugin/customization provider and an installable workspace root, the recommended layout is:

```text
AjsAgyTools/
├── .agents/
│   ├── rules/
│   │   └── house-rules.md          # Workspace rules auto-loaded when active
│   ├── skills/
│   │   ├── ask-matt/
│   │   ├── code-review/
│   │   └── ...                     # Workspace skills
│   ├── hooks.json                  # Root-level hooks (or delegating to plugins)
│   ├── skills.json                 # Explicit skill manifest / inheritance
│   └── plugins.json                # Plugin declarations
├── plugins/
│   └── agy-house-rules/            # Self-contained, distributable plugin
│       ├── plugin.json             # Manifest ("name": "agy-house-rules")
│       ├── hooks.json              # Plugin lifecycle hooks
│       ├── rules/                  # Rules bundled with the plugin
│       │   ├── house-rules.md
│       │   └── standards/
│       │       ├── coding-philosophy.md
│       │       ├── csharp-unity-standards.md
│       │       └── web-js-ts-node-standards.md
│       ├── scripts/
│       │   ├── hook.py             # Single stdlib Python hook handler
│       │   ├── run.cmd             # Windows cmd/batch launcher
│       │   └── run.sh              # Unix/POSIX shell launcher
│       ├── skills/                 # Skills bundled with the plugin
│       │   └── project-docs/
│       │       └── SKILL.md
│       └── templates/
│           └── step-card.html      # Handover & diagnostic templates
├── AGENTS.md                       # Root instructions for Antigravity agents
├── GEMINI.md                       # Compatibility symlink/copy of AGENTS.md
├── skills-lock.json                # Lockfile for tracked skills (Matt Pocock skills)
└── README.md                       # Project overview and setup instructions
```

### 2.3 Manifest Formats

#### Plugin Manifest (`plugins/agy-house-rules/plugin.json`)
```json
{
  "name": "agy-house-rules",
  "description": "Port of house-rules for Antigravity: safety guardrails, comment harvesting, coding standards, and handover generation.",
  "version": "1.0.0"
}
```

#### Skills Manifest (`.agents/skills.json`)
```json
{
  "entries": [
    { "path": "plugins/agy-house-rules/skills" },
    { "path": ".agents/skills" }
  ]
}
```

---

## 3. Hook Lifecycle Mapping: Claude Code vs. Antigravity

Claude Code and Antigravity handle lifecycle hooks differently. Claude Code organizes hooks under a single top-level `"hooks"` key mapped directly to event names. Antigravity structures `hooks.json` as a map of **named hooks**, where each named hook contains event triggers.

### 3.1 Structural Comparison

| Feature | Claude Code Hook Engine | Antigravity Hook Engine |
| :--- | :--- | :--- |
| **Config Location** | `hooks/hooks.json` in plugin | `.agents/hooks.json` or `plugins/<name>/hooks.json` |
| **Root JSON Structure** | `{"hooks": { "<Event>": [...] }}` | `{"<hook-name>": { "<Event>": [...] }}` |
| **Shell Invocation** | Unix `sh` default (`${CLAUDE_PLUGIN_ROOT}`) | `cmd /c` on Windows, `sh -c` on Unix |
| **Working Directory** | Root of project or plugin | Directory containing `hooks.json` |
| **Naming Convention** | camelCase or mixed | camelCase (`protojson` serialization) |
| **Tool Names** | `Bash`, `PowerShell`, `Write`, `Edit` | `run_command`, `write_to_file`, `replace_file_content`, etc. |

### 3.2 Event-by-Event Mapping Table

| Claude Code Event | Claude Code Purpose | Antigravity Target Event | Antigravity Implementation Mechanics |
| :--- | :--- | :--- | :--- |
| `SessionStart` (`inject`) | Injects initial environment & house rules | `PreInvocation` | Check `invocationNum == 1` or cache flag; emit `injectSteps: [{"ephemeralMessage": "..."}]` |
| `SessionStart` (`standards`) | Injects repo-specific coding standards | `PreInvocation` | Appended during initial invocation via `injectSteps` |
| `SessionStart` (`versioncheck`) | Validates branch/version | `PreInvocation` | Non-blocking system message in `injectSteps` |
| `UserPromptSubmit` (`scope`) | Reminds agent of scope boundaries | `PreInvocation` | Injected on every new user invocation turn via `injectSteps` |
| `PreToolUse` (`guard`) | Blocks destructive commands | `PreToolUse` (matcher: `run_command`) | Inspects `toolCall.args.CommandLine`. Returns `decision: "deny"\|"allow"\|"ask"`, `reason: "..."` |
| `PostToolUse` (`artifact`) | Verifies and tracks artifact writes | `PostToolUse` (matcher: `write_to_file\|replace_file_content`) | Checks write paths. Emits `{}` on stdout |
| `PostToolUse` (`harvest`) | Calibrates comment harvesting | `PostToolUse` (matcher: `write_to_file\|replace_file_content`) | Analyzes changes, writes diagnostic logs |
| `PostToolUse` (`delegate`) | Reminds on delegation steps | `PostInvocation` or `PreInvocation` | Injects follow-up reminders via `injectSteps` |
| `SubagentStart` (`announce`) | Logs subagent activation | `PreToolUse` (matcher: `send_message`) | Inspects message payloads to subagents |
| `SubagentStop` (`verdict`) | Verifies subagent output | `PostToolUse` (matcher: `send_message`) | Checks subagent completion status |
| `Stop` (`handover`) | Summarizes work, produces handover card | `Stop` | Receives `terminationReason`, `fullyIdle`. Generates handover card in `artifactDirectoryPath`. Can return `{"decision": "continue", "reason": "..."}` if required work is unfinished. |

### 3.3 Payload Contracts in Antigravity

#### `PreToolUse`
- **Input (stdin):**
  ```json
  {
    "toolCall": {
      "name": "run_command",
      "args": {
        "CommandLine": "git push --force"
      }
    },
    "stepIdx": 12,
    "conversationId": "ec33ebf9-...",
    "workspacePaths": ["C:\\path\\to\\project"],
    "transcriptPath": "...",
    "artifactDirectoryPath": "...",
    "modelName": "auto"
  }
  ```
- **Output (stdout):**
  ```json
  {
    "decision": "deny",
    "reason": "Force push violates house-rules safety policy."
  }
  ```

#### `PreInvocation`
- **Input (stdin):**
  ```json
  {
    "invocationNum": 1,
    "initialNumSteps": 0,
    "conversationId": "...",
    "workspacePaths": ["..."]
  }
  ```
- **Output (stdout):**
  ```json
  {
    "injectSteps": [
      {
        "ephemeralMessage": "[House Rules Loaded: strict TDD, verify artifacts, nothing fails silently]"
      }
    ]
  }
  ```

#### `Stop`
- **Input (stdin):**
  ```json
  {
    "executionNum": 1,
    "terminationReason": "model_stop",
    "fullyIdle": true,
    "conversationId": "...",
    "artifactDirectoryPath": "..."
  }
  ```
- **Output (stdout):**
  ```json
  {
    "decision": "allow"
  }
  ```
  *(Or `{"decision": "continue", "reason": "Handover artifact missing."}`)*

---

## 4. Windows Native Execution Strategy

### 4.1 Root Cause of Cross-Platform Friction in Claude Code
In Claude Code, hooks used:
```json
"command": "sh \"${CLAUDE_PLUGIN_ROOT}/scripts/run.sh\" guard"
```
On Windows:
1. `cmd.exe` does not expand `${CLAUDE_PLUGIN_ROOT}`.
2. `sh` is not a Windows native command (requires Git Bash, MSYS2, or WSL). If `sh.exe` is not on `PATH`, the command instantly fails.
3. Windows Store Python execution alias (`python.exe` / `python3.exe` stubs) exits 0 with an install nag prompt, bypassing naive checks.

### 4.2 Native Solution for Antigravity
1. **Working Directory Guarantee:** AGY automatically sets the working directory of the hook command to the directory containing `hooks.json`.
2. **Direct Python / Batch Execution:**
   - On Windows, AGY executes via `cmd /c`.
   - On Unix/macOS, AGY executes via `sh -c`.
3. **Multi-Platform Launcher Design:**
   We provide dual entry points:
   - `scripts/run.cmd` (Windows CMD batch script)
   - `scripts/run.sh` (POSIX shell script)
   - Or direct Python invocation:
     ```json
     {
       "command": "python ./scripts/hook.py guard"
     }
     ```
4. **Interpreter Probe:**
   `run.cmd` probes for `py -3`, `python`, and `%HOUSE_RULES_PYTHON%` using `python -c "import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)"` to eliminate the Windows Store stub failure mode.

---

## 5. Skills Management & Integration

### 5.1 Matt Pocock's Skills
Matt Pocock's skills repository (`https://github.com/mattpocock/skills`) contains 38 battle-tested skills for software engineering and agent productivity.

#### Target Skills for Antigravity:
- **Engineering Core:**
  - `tdd` (test-driven development)
  - `diagnosing-bugs` (root cause debugging)
  - `code-review` (code review best practices)
  - `codebase-design` (architectural consistency)
  - `domain-modeling` (domain-driven design)
  - `implement` (step-by-step implementation)
  - `improve-codebase-architecture` (refactoring)
  - `resolving-merge-conflicts`
  - `to-spec` & `to-tickets`
- **Productivity:**
  - `grill-me` / `grilling` (socratic interrogation of technical plans)
  - `handoff` (clean agent handoff)
  - `wait-what` (sanity checking assumptions)
  - `writing-for-agents` (writing instructions optimized for LLM agents)

### 5.2 Initialization Mechanics
In the new repository `AjsAgyTools`:
1. **Using `npx skills` CLI:**
   ```powershell
   npx skills add "https://github.com/mattpocock/skills" --agent antigravity --skill tdd diagnosing-bugs code-review codebase-design domain-modeling implement improve-codebase-architecture resolving-merge-conflicts to-spec to-tickets grill-me grilling handoff wait-what writing-for-agents ask-matt -y
   ```
2. **Tracked Lockfile (`skills-lock.json`):**
   `skills-lock.json` records SHA-256 hashes of each installed skill, enabling automated drift detection and reproducible updates.
3. **Workspace Discovery:**
   Skills reside in `.agents/skills/<skill-name>/SKILL.md` where Antigravity automatically detects them without manual configuration.

---

## 6. Citations & Sources

1. **Antigravity Customization System Guide:**
   - Source: `C:\Users\aj\.gemini\antigravity\builtin\skills\agy-customizations\SKILL.md`
2. **Antigravity Lifecycle Hooks Specification:**
   - Source: `C:\Users\aj\.gemini\antigravity\builtin\skills\agy-customizations\docs\hooks.md`
3. **Antigravity Plugins Architecture:**
   - Source: `C:\Users\aj\.gemini\antigravity\builtin\skills\agy-customizations\docs\plugins.md`
4. **Antigravity Rules & Workflows:**
   - Source: `C:\Users\aj\.gemini\antigravity\builtin\skills\agy-customizations\docs\rules.md`
5. **Antigravity Skills Reference:**
   - Source: `C:\Users\aj\.gemini\antigravity\builtin\skills\agy-customizations\docs\skills.md`
6. **Antigravity JSON Configurations (`skills.json`, `plugins.json`):**
   - Source: `C:\Users\aj\.gemini\antigravity\builtin\skills\agy-customizations\docs\json_configs.md`
7. **Google Antigravity Official Public Documentation:**
   - Main: `https://antigravity.google/docs`
   - Hooks: `https://antigravity.google/docs/hooks`
   - Plugins: `https://antigravity.google/docs/plugins`
   - Skills: `https://antigravity.google/docs/skills`
8. **Claude Code House-Rules Implementation (Reference Baseline):**
   - Source: `claude-house-rules/plugins/house-rules/hooks/hooks.json`
   - Source: `claude-house-rules/plugins/house-rules/scripts/hook.py`
   - Source: `claude-house-rules/plugins/house-rules/scripts/run.sh`
9. **Matt Pocock Skills Repository & Vercel Agent Skills Standard:**
   - Source: `https://github.com/mattpocock/skills`
   - Registry: `https://skills.sh`
