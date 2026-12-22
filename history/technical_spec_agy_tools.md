# Technical Specification & Implementation Plan: `Ajw2003/AjsAgyTools`
**Native Antigravity Tools, Skills, Plugins, and Guardrails**

- **Date:** 2026-09-20  
- **Author:** Documentation Agent  
- **Target Repository:** `Ajw2003/AjsAgyTools`  
- **Target Workspace Path:** `C:\Users\aj\.gemini\antigravity\worktrees\AjsAgyTools` (or fresh clone directory)  
- **Status:** Approved for Implementation  
- **Classification:** Definitive Architecture & Implementation Specification  

---

## Table of Contents

1. [Layman Summary](#1-layman-summary)
2. [Technical Architecture & Repository Layout](#2-technical-architecture--repository-layout)
3. [Configuration Schemas & Specifications](#3-configuration-schemas--specifications)
4. [Read-Only Auto-Approval & Background Subagent Engine](#4-read-only-auto-approval--background-subagent-engine)
5. [Lifecycle Hook Event Specifications](#5-lifecycle-hook-event-specifications)
6. [Cross-Platform Execution & Windows Native Strategy](#6-cross-platform-execution--windows-native-strategy)
7. [Skills Integration & Matt Pocock Ecosystem](#7-skills-integration--matt-pocock-ecosystem)
8. [Step-by-Step Implementation Procedure](#8-step-by-step-implementation-procedure)
9. [Automated Test Suite Specification](#9-automated-test-suite-specification)
10. [Verification & Acceptance Protocol](#10-verification--acceptance-protocol)

---

## 1. Layman Summary

### 1.1 Overview: What is `AjsAgyTools`?
`AjsAgyTools` is a dedicated repository designed to bring modern software development standards, safety guardrails, automated handovers, and structured developer skills to **Google Antigravity (AGY)**. 

In previous setups, house rules and developer tools were housed inside `AjsClaudeCodeTools`, which was tailored specifically to the Claude Code CLI. Because Antigravity and Claude Code have fundamentally different architectures, configuration formats, lifecycle events, and operating assumptions, coupling them together created friction, fragile shims, and cross-platform execution failures. `AjsAgyTools` solves this by building a clean, native Antigravity home for these capabilities.

### 1.2 The Problem: Background Research Interruption
In an advanced multi-agent development environment, a parent agent frequently dispatches **background subagents** to conduct research, verify system configurations, locate files, inspect git histories, and search codebases.

However, Antigravity’s default security policy requires interactive user permission before running commands. When a background subagent attempts to execute a completely harmless read-only command—such as checking whether Python is installed (`where.exe python`), inspecting git status (`git status`), or reading a directory listing—the system prompts the user for approval. If the user is away, focused on another window, or assumes the agent is working autonomously in the background, **the permission prompt times out**. 

The result is catastrophic to agent flow:
- Background subagents abort prematurely with permission timeout errors.
- Autonomous workflows stall.
- The user is repeatedly interrupted to approve mundane, zero-risk inspection commands.

### 1.3 The Solution: Read-Only Auto-Approval with Strict Safety Gating
`AjsAgyTools` introduces an intelligent **Read-Only Auto-Approval Engine** within Antigravity's `PreToolUse` hook lifecycle:
1. **Zero-Friction Autonomous Research:** Any command classified as strictly read-only inspection (e.g., `git status`, `git diff`, `dir`, `ls`, `cat`, `where`, `ripgrep`) is immediately auto-approved with `decision: "allow"`. Background subagents run uninterrupted, gathering facts and researching code at full speed.
2. **Ironclad Destructive Gating:** Any command capable of mutating state, destroying data, killing processes, or altering git history (e.g., `rm -rf`, `Remove-Item`, `del /f`, `git push --force`, `git reset`, `taskkill`) is immediately intercepted and gated with `decision: "ask"` (prompting the user) or `decision: "deny"` (blocking outright).
3. **Branch Ownership Intelligence:** Developers working on their own isolated feature branches (e.g., `claude/*` or `agy/*`) can perform standard commits without redundant prompts, while any push to protected main/remote branches requires explicit user sign-off.

The user gets the best of both worlds: 100% autonomous background intelligence gathering with zero user interruptions, combined with 100% protection against destructive accidents.

---

## 2. Technical Architecture & Repository Layout

`AjsAgyTools` is structured to function in two complementary modes:
1. **Workspace Root Customization:** When working directly inside the `AjsAgyTools` repo, Antigravity automatically discovers `.agents/` at the root.
2. **Distributable Plugin:** The directory `plugins/agy-house-rules/` is a self-contained, shareable plugin that can be distributed to other repositories or installed globally.

### 2.1 Exhaustive Directory Tree

```text
AjsAgyTools/
├── .agents/
│   ├── rules/
│   │   └── house-rules.md                  # Workspace-level house rules
│   ├── skills/                             # Matt Pocock & custom workspace skills
│   │   ├── ask-matt/
│   │   │   └── SKILL.md
│   │   ├── code-review/
│   │   │   └── SKILL.md
│   │   ├── codebase-design/
│   │   │   └── SKILL.md
│   │   ├── diagnosing-bugs/
│   │   │   └── SKILL.md
│   │   ├── domain-modeling/
│   │   │   └── SKILL.md
│   │   ├── grill-me/
│   │   │   └── SKILL.md
│   │   ├── grilling/
│   │   │   └── SKILL.md
│   │   ├── handoff/
│   │   │   └── SKILL.md
│   │   ├── implement/
│   │   │   └── SKILL.md
│   │   ├── improve-codebase-architecture/
│   │   │   └── SKILL.md
│   │   ├── resolving-merge-conflicts/
│   │   │   └── SKILL.md
│   │   ├── tdd/
│   │   │   └── SKILL.md
│   │   ├── to-spec/
│   │   │   └── SKILL.md
│   │   ├── to-tickets/
│   │   │   └── SKILL.md
│   │   ├── wait-what/
│   │   │   └── SKILL.md
│   │   └── writing-for-agents/
│   │       └── SKILL.md
│   ├── hooks.json                          # Workspace root hook configuration
│   ├── skills.json                         # Explicit skills search paths
│   └── plugins.json                        # Explicit plugin registrations
├── plugins/
│   └── agy-house-rules/                    # Standalone, portable AGY plugin
│       ├── plugin.json                     # Plugin metadata manifest
│       ├── hooks.json                      # Plugin lifecycle hooks configuration
│       ├── rules/
│       │   ├── house-rules.md              # Core house rules (TDD, artifacts, safety)
│       │   └── standards/                  # Technology-specific coding standards
│       │       ├── coding-philosophy.md
│       │       ├── csharp-unity-standards.md
│       │       ├── python-standards.md
│       │       └── web-js-ts-node-standards.md
│       ├── scripts/
│       │   ├── hook.py                     # Single stdlib-only Python hook engine
│       │   ├── run.cmd                     # Windows Command Prompt launcher
│       │   └── run.sh                      # POSIX shell launcher (macOS / Linux / WSL)
│       ├── skills/
│       │   └── project-docs/
│       │       └── SKILL.md                # Documentation management skill
│       └── templates/
│           └── step-card.html              # HTML template for handover and audit cards
├── docs/
│   ├── agents/
│   │   ├── domain.md                       # Repository purpose, scope, and conventions
│   │   └── issue-tracker.md                # Workflow rules for tickets, issues, and PRs
│   └── architecture.md                     # Deep-dive design notes on the hook engine
├── tests/
│   ├── __init__.py
│   ├── test_hooks.py                       # Comprehensive unit tests for hook events
│   └── test_regex_safety.py                # Unit tests for allow/ask command classification
├── .gitignore
├── AGENTS.md                               # Root agent instructions for Antigravity
├── GEMINI.md                               # Compatibility mirror of AGENTS.md
├── skills-lock.json                        # Skill lockfile recording upstream hashes
├── LICENSE                                 # MIT License
└── README.md                               # Comprehensive documentation & getting started
```

---

## 3. Configuration Schemas & Specifications

All configuration files strictly conform to the **Google Antigravity Customization Architecture** specification (`agy-customizations`).

### 3.1 Plugin Manifest: `plugins/agy-house-rules/plugin.json`
The `plugin.json` file marks the directory as an Antigravity plugin.

```json
{
  "$schema": "https://antigravity.google/schemas/plugin.json",
  "name": "agy-house-rules",
  "version": "1.0.0",
  "description": "Antigravity house-rules: read-only auto-approval, destructive command gating, coding standards injection, comment harvesting, and structured handover.",
  "author": "Ajw2003",
  "disabled": false
}
```

### 3.2 Workspace Plugin Registration: `.agents/plugins.json`
Enables the plugin inside the workspace repository.

```json
{
  "entries": [
    {
      "path": "plugins/agy-house-rules"
    }
  ]
}
```

### 3.3 Workspace Skills Registration: `.agents/skills.json`
Declares the skill discovery roots for both workspace-level and plugin-bundled skills.

```json
{
  "entries": [
    {
      "path": ".agents/skills"
    },
    {
      "path": "plugins/agy-house-rules/skills"
    }
  ]
}
```

### 3.4 Lifecycle Hook Configuration: `plugins/agy-house-rules/hooks.json`
AGY structures `hooks.json` as a dictionary of named hook objects. Inside each named hook, event triggers map to handler arrays. 

> [!IMPORTANT]
> The working directory of hook execution in Antigravity is guaranteed to be the directory containing `hooks.json` (i.e. `plugins/agy-house-rules/`). Therefore, scripts are referenced relative to that directory (`./scripts/run.cmd` or `python ./scripts/hook.py`).

```json
{
  "agy-house-rules": {
    "enabled": true,
    "PreToolUse": [
      {
        "matcher": "run_command",
        "hooks": [
          {
            "type": "command",
            "command": "python ./scripts/hook.py PreToolUse",
            "timeout": 15
          }
        ]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "write_to_file|replace_file_content",
        "hooks": [
          {
            "type": "command",
            "command": "python ./scripts/hook.py PostToolUse",
            "timeout": 15
          }
        ]
      }
    ],
    "PreInvocation": [
      {
        "type": "command",
        "command": "python ./scripts/hook.py PreInvocation",
        "timeout": 15
      }
    ],
    "Stop": [
      {
        "type": "command",
        "command": "python ./scripts/hook.py Stop",
        "timeout": 15
      }
    ]
  }
}
```

---

## 4. Read-Only Auto-Approval & Background Subagent Engine

The core innovation of `AjsAgyTools` is its two-tier command classification engine implemented in `scripts/hook.py`. When a tool call arrives at `PreToolUse`, the engine evaluates the command line using a deterministic priority ladder.

```mermaid
flowchart TD
    A[PreToolUse: run_command] --> B{Matches Destructive / Risky Patterns?}
    B -- Yes --> C{Is Git Commit/Push on Owned Branch?}
    C -- Yes --> D[decision: allow]
    C -- No --> E[decision: ask / deny with descriptive reason]
    B -- No --> F{Matches Safe Read-Only Regex?}
    F -- Yes --> G[decision: allow - Autonomous Execution]
    F -- No --> H[decision: ask - Fallback to User Confirmation]
```

### 4.1 Priority 1: Destructive & Process Evasion Detection (`decision: "ask"` / `"deny"`)
If any command matches these patterns, it is **never** auto-approved:

#### Group R1: Backgrounding & Process Hiding (Banned)
Detects commands that conceal execution or evade standard process supervision:
- `-WindowStyle\s+Hidden`: Hidden PowerShell windows.
- `Start-Process`: Unsupervised child processes.
- `Start-Job|\s-AsJob`: Detached PowerShell background jobs.
- `(^|[^0-9A-Za-z_.-])(nohup|setsid|disown)([^0-9A-Za-z_-]|$)`: Detaching from terminal session.
- `[^&]&\s*\\?"`: Backgrounding with trailing ampersand.

#### Group R2: Git History Destruction & Remote Force Operations
- `git\s+.*push\b.*(--force|--force-with-lease|(^|\s)-f([^0-9A-Za-z-]|$))`: Force pushing to any branch.
- `git\s+.*(reset|revert|clean\s+-fd?|rebase|merge|filter-branch|cherry-pick|am|apply)([^0-9A-Za-z-]|$))`: Discarding unstaged work, rewriting commit history, or finalizing user operations.

#### Group R3: Filesystem & Process Destruction
- `(^|[^0-9A-Za-z_./-])rm\s+-[^\s]*[rf]`: Recursive or forced Unix deletion (`rm -rf`).
- `Remove-Item\b.*(-Recurse|-Force)`: PowerShell recursive or forced item removal.
- `(del|erase)\s+/[fqs]|rmdir\s+/s`: Windows command prompt recursive or forced deletion.
- `Stop-Process|taskkill|pkill|kill\s+-9`: Terminating running processes.
- `Clear-Content|truncate\s+-s`: Overwriting or truncating files in place.
- `git\s+.*(checkout\s+(--|\.(\s|$))|restore([^0-9A-Za-z-]|$))`: Discarding uncommitted working tree modifications.
- `git\s+.*stash\s+(drop|clear)([^0-9A-Za-z-]|$))`: Permanently deleting stashed code.

### 4.2 Priority 2: Safe Read-Only Auto-Approval (`decision: "allow"`)
If no destructive pattern matched, the engine evaluates whether the command is purely informational and non-mutating. If it matches, the engine emits `{"decision": "allow"}`, permitting background subagents and unattended tasks to proceed instantly.

#### Regex Patterns for Read-Only Inspection:
```python
READONLY_COMMAND_PATTERNS = [
    # 1. Directory and File Inspection
    r"^(dir|ls|Get-ChildItem)(\s+.*)?$",
    r"^(cat|type|Get-Content|head|tail|more|less)(\s+.*)?$",
    r"^(find|findstr|grep|rg|ripgrep|awk|sed -n)(\s+.*)?$",
    r"^(where\.exe|where|which|Get-Command)(\s+.*)?$",
    r"^(file|stat|wc)(\s+.*)?$",
    
    # 2. Read-Only Git Inspection
    r"^git\s+(status|diff|log|show|branch|tag|rev-parse|describe|remote\s+-v|config\s+--get)(\s+.*)?$",
    
    # 3. Environment & Runtime Diagnostics
    r"^(python|python3|py)\s+(--version|-V|-c\s+['\"][^'\"]*['\"])$",
    r"^(node|npm|npx|pnpm|yarn|bun)\s+(--version|-v)$",
    r"^(dotnet|cargo|go|rustc)\s+(--version|-v)$",
    r"^(echo|printenv|env|set)(\s+.*)?$",
    
    # 4. Safe Non-Mutating Testing & Linting (Read-Only Mode)
    r"^(pytest|npm\s+test|cargo\s+test|dotnet\s+test)(\s+.*)?$",
]
```

### 4.3 Branch Ownership Rules
For `git commit` and non-force `git push`:
- If the current branch begins with `claude/` or `agy/` (or matches the configured `OWNED_BRANCH_PREFIX`), normal commits are recognized as developer checkpoints on private branches and are auto-approved (`decision: "allow"`).
- If on `main`, `master`, `develop`, or an untracked branch, `git commit` and `git push` yield `decision: "ask"`.

### 4.4 Subagent Autonomous Execution Guarantee
When Antigravity dispatches a background task or subagent:
- The subagent inherits the `PreToolUse` policy.
- All inspection and research tool calls (e.g. searching code, checking git log, querying dependencies) resolve synchronously to `{"decision": "allow"}`.
- Subagents never stall waiting for human confirmation on read-only discovery.
- Any attempt by a subagent to invoke a destructive command immediately triggers `decision: "ask"` or `decision: "deny"`, alerting the user and preventing rogue modifications.

---

## 5. Lifecycle Hook Event Specifications

All hook event handlers are consolidated into a single standard-library Python module: `plugins/agy-house-rules/scripts/hook.py`.

### 5.1 `PreToolUse` (Command Safety & Read-Only Gating)
- **Trigger:** Fires before `run_command` executes.
- **Input (stdin):**
  ```json
  {
    "toolCall": {
      "name": "run_command",
      "args": {
        "CommandLine": "git status"
      }
    },
    "stepIdx": 1,
    "conversationId": "7b3dcb5a-5c9a-4e76-bece-cc085e6ff554",
    "workspacePaths": ["C:\\Users\\aj\\...\\AjsAgyTools"],
    "transcriptPath": "...",
    "artifactDirectoryPath": "...",
    "modelName": "auto"
  }
  ```
- **Output (stdout) for Read-Only:**
  ```json
  {
    "decision": "allow"
  }
  ```
- **Output (stdout) for Destructive / Requires Confirmation:**
  ```json
  {
    "decision": "ask",
    "reason": "house-rules: 'git push --force' rewrites remote history (force push)."
  }
  ```

### 5.2 `PostToolUse` (Comment Harvesting & Artifact Verification)
- **Trigger:** Fires after `write_to_file` or `replace_file_content` completes.
- **Input (stdin):**
  ```json
  {
    "toolCall": {
      "name": "write_to_file",
      "args": {
        "TargetFile": "C:\\path\\to\\module.py",
        "CodeContent": "..."
      }
    },
    "stepIdx": 4,
    "conversationId": "...",
    "workspacePaths": ["..."]
  }
  ```
- **Action:**
  1. Inspects the modified file.
  2. Scans for inline TODOs, FIXMEs, and code comments added during the step.
  3. Appends harvested comments to an audit log in `.gemini/antigravity/comment_harvest.jsonl`.
  4. Validates that newly created artifacts adhere to documentation rules.
- **Output (stdout):**
  ```json
  {}
  ```

### 5.3 `PreInvocation` (Coding Standards & Rules Injection)
- **Trigger:** Fires before the model is invoked at the start of a turn.
- **Input (stdin):**
  ```json
  {
    "invocationNum": 1,
    "initialNumSteps": 0,
    "conversationId": "...",
    "workspacePaths": ["..."]
  }
  ```
- **Action:**
  - On the first invocation (`invocationNum == 1`), reads `rules/house-rules.md` and active standards from `rules/standards/`.
  - Emits an `ephemeralMessage` injected into the model's context window.
- **Output (stdout):**
  ```json
  {
    "injectSteps": [
      {
        "ephemeralMessage": "[House Rules Active]: Strict TDD enforced. Read-only inspection auto-approved. Destructive commands gated. Artifacts must be verified."
      }
    ]
  }
  ```

### 5.4 `Stop` (Handover Card Generation & Continuation Check)
- **Trigger:** Fires when the model finishes its execution loop (`model_stop` or completion).
- **Input (stdin):**
  ```json
  {
    "executionNum": 1,
    "terminationReason": "model_stop",
    "fullyIdle": true,
    "conversationId": "...",
    "artifactDirectoryPath": "C:\\path\\to\\artifacts"
  }
  ```
- **Action:**
  1. Verifies if critical task artifacts (such as implementation plans, test reports, or handover docs) were generated.
  2. Reads `templates/step-card.html` and compiles an HTML handover summary into `artifactDirectoryPath/handover_summary.html`.
  3. If essential verification steps were omitted, the hook can block termination by returning `"decision": "continue"`.
- **Output (stdout):**
  ```json
  {
    "decision": "allow"
  }
  ```

---

## 6. Cross-Platform Execution & Windows Native Strategy

### 6.1 The Windows Execution Challenge
In Claude Code, hooks assumed a POSIX shell (`sh "${CLAUDE_PLUGIN_ROOT}/scripts/run.sh"`). On Windows, this failed unless Git Bash was in `PATH`. Furthermore, Windows 10/11 includes Windows Store execution aliases (`python.exe` stubs of 0 bytes) that open the Microsoft Store instead of running Python.

### 6.2 The Native Antigravity Solution
1. **Guaranteed Execution Shell:** In Antigravity:
   - On Windows, AGY executes commands via `cmd /c`.
   - On Linux/macOS, AGY executes commands via `sh -c`.
2. **Standard Library Only (`hook.py`):** `hook.py` requires zero third-party packages (`pip`). Any standard Python 3.8+ distribution executes it cleanly.
3. **Interpreter Resolution Launcher (`run.cmd`):**
   A dedicated batch script resolves the real Python interpreter on Windows, bypassing Store stubs:

```batch
@echo off
setlocal EnableDelayedExpansion

:: 1. Check user override
if defined AGY_PYTHON (
    "%AGY_PYTHON%" "%~dp0hook.py" %*
    exit /b %ERRORLEVEL%
)

:: 2. Check Windows Python Launcher (py.exe)
where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    py -3 "%~dp0hook.py" %*
    exit /b %ERRORLEVEL%
)

:: 3. Check python on PATH (verifying it is not a 0-byte Windows Store shim)
where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    python -c "import sys; sys.exit(0 if sys.version_info[0] >= 3 else 1)" >nul 2>nul
    if !ERRORLEVEL! EQU 0 (
        python "%~dp0hook.py" %*
        exit /b !ERRORLEVEL!
    )
)

echo house-rules error: Python 3.8+ interpreter not found. >&2
exit /b 1
```

4. **POSIX Launcher (`run.sh`):**
```bash
#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ -n "${AGY_PYTHON:-}" ]]; then
    exec "${AGY_PYTHON}" "${SCRIPT_DIR}/hook.py" "$@"
fi

if command -v python3 >/dev/null 2>&1; then
    exec python3 "${SCRIPT_DIR}/hook.py" "$@"
elif command -v python >/dev/null 2>&1; then
    exec python "${SCRIPT_DIR}/hook.py" "$@"
else
    echo "house-rules error: python3 not found on PATH" >&2
    exit 1
fi
```

---

## 7. Skills Integration & Matt Pocock Ecosystem

Matt Pocock's skills (`https://github.com/mattpocock/skills`) define 38 world-class engineering workflows. `AjsAgyTools` directly integrates these skills into Antigravity.

### 7.1 Automated CLI Installation Command
To install the full engineering and productivity suite into `.agents/skills`:

```powershell
npx skills add "https://github.com/mattpocock/skills" --agent antigravity --skill tdd diagnosing-bugs code-review codebase-design domain-modeling implement improve-codebase-architecture resolving-merge-conflicts to-spec to-tickets grill-me grilling handoff wait-what writing-for-agents ask-matt -y
```

### 7.2 Skill Selection & Purpose Matrix

| Skill Name | Functional Purpose |
| :--- | :--- |
| **`tdd`** | Enforces Red-Green-Refactor test-driven development before writing application code. |
| **`diagnosing-bugs`** | Guides systematic root-cause diagnosis, reproduction script creation, and fix validation. |
| **`code-review`** | Performs multi-pass code reviews analyzing architecture, security, and edge cases. |
| **`codebase-design`** | Evaluates file layout, module coupling, and separation of concerns. |
| **`domain-modeling`** | Defines entities, value objects, domain events, and bounded contexts. |
| **`implement`** | Translates technical specifications into step-by-step code commits. |
| **`improve-codebase-architecture`** | Systematic refactoring workflows to reduce technical debt. |
| **`resolving-merge-conflicts`** | Structured three-way merge resolution and test verification. |
| **`to-spec`** | Distills rough user requests into exhaustive, testable technical specifications. |
| **`to-tickets`** | Deconstructs large features into atomic, assignable implementation tickets. |
| **`grill-me` / `grilling`**| Socratic questioning mode challenging architectural assumptions and design flaws. |
| **`handoff`** | Generates comprehensive handover documentation for transitioning between agents or sessions. |
| **`wait-what`** | Sanity-checking assumptions before executing complex or irreversible operations. |
| **`writing-for-agents`** | Formats rules, prompts, and instructions optimized for LLM comprehension. |
| **`ask-matt`** | Consultation skill for modern TypeScript, architecture, and developer patterns. |

### 7.3 Supporting Agent Guidance Documents
To guide agents operating in `AjsAgyTools`, two standardized guidance docs are placed in `docs/agents/`:
1. **`docs/agents/domain.md`**: Outlines the repository's domain: Antigravity customizations, hooks, safety engines, and multi-agent coordination.
2. **`docs/agents/issue-tracker.md`**: Explains git branch naming conventions (`agy/<issue-id>-<slug>`), commit message structures, and PR verification workflows.

---

## 8. Step-by-Step Implementation Procedure

This section provides the exact chronological procedure for the **Implementation Agent** to create and verify `Ajw2003/AjsAgyTools`.

```mermaid
sequenceDiagram
    autonumber
    actor Impl as Implementation Agent
    participant GH as GitHub API / CLI
    participant FS as Local Filesystem
    participant NPX as npm / npx skills
    participant Py as Python Test Runner

    Impl->>GH: gh repo create Ajw2003/AjsAgyTools --public
    Impl->>FS: Clone / Initialize directory structure
    Impl->>FS: Write configuration manifests (plugin.json, plugins.json, hooks.json, skills.json)
    Impl->>FS: Scaffold rules & coding standards (house-rules.md, standards/*.md)
    Impl->>FS: Implement scripts/hook.py, run.cmd, run.sh
    Impl->>NPX: Run npx skills add ... --agent antigravity
    Impl->>FS: Write AGENTS.md, GEMINI.md, README.md, docs/agents/*.md
    Impl->>Py: Run tests/test_hooks.py & verify 100% pass
    Impl->>GH: git add, commit, tag v1.0.0, and push to origin main
```

### Phase 1: Repository Creation
1. Open terminal at workspace parent directory.
2. Execute GitHub CLI command to create the remote repository:
   ```powershell
   gh repo create Ajw2003/AjsAgyTools --public --description "Antigravity (AGY) tools, plugins, skills, and native house-rules"
   ```
3. Initialize the local repository directory or clone:
   ```powershell
   git clone https://github.com/Ajw2003/AjsAgyTools.git
   cd AjsAgyTools
   ```

### Phase 2: Directory Scaffolding
Create the directory structure:
```powershell
New-Item -ItemType Directory -Force -Path `
  .agents/rules, `
  .agents/skills, `
  plugins/agy-house-rules/rules/standards, `
  plugins/agy-house-rules/scripts, `
  plugins/agy-house-rules/skills/project-docs, `
  plugins/agy-house-rules/templates, `
  docs/agents, `
  tests
```

### Phase 3: Manifest & Configuration Scaffolding
1. Write `.agents/plugins.json` (pointing to `plugins/agy-house-rules`).
2. Write `.agents/skills.json` (pointing to `.agents/skills` and `plugins/agy-house-rules/skills`).
3. Write `.agents/hooks.json` (referencing `plugins/agy-house-rules/hooks.json` or replicating handlers).
4. Write `plugins/agy-house-rules/plugin.json`.
5. Write `plugins/agy-house-rules/hooks.json`.

### Phase 4: Core Engine Implementation (`scripts/hook.py`)
Implement the Python stdlib-only handler supporting:
- Event dispatching (`PreToolUse`, `PostToolUse`, `PreInvocation`, `Stop`).
- Read-only regex engine with auto-approval (`decision: "allow"`).
- Destructive regex engine with gating (`decision: "ask"` / `"deny"`).
- Invariant: **Nothing fails silently** (errors output to `stderr` or as system messages).
- Cross-platform file launchers (`run.cmd` and `run.sh`).

### Phase 5: Rules & Standards Porting
Port and adapt the rules:
- `plugins/agy-house-rules/rules/house-rules.md`:
  - Rule 1: Never hide work in a background window or silent process.
  - Rule 2: Strict Test-Driven Development (TDD) required.
  - Rule 3: Commit frequently on owned branches (`agy/*` or `claude/*`), never on unowned branches.
  - Rule 4: Never take destructive actions without confirmation.
  - Rule 5: Nothing fails silently.
  - Rule 6: Verify all generated artifacts before declaring completion.
- Copy and refine technology standards (`coding-philosophy.md`, `python-standards.md`, `web-js-ts-node-standards.md`, `csharp-unity-standards.md`).

### Phase 6: Matt Pocock Skills Ingestion
Run the skill installation CLI:
```powershell
npx skills add "https://github.com/mattpocock/skills" --agent antigravity --skill tdd diagnosing-bugs code-review codebase-design domain-modeling implement improve-codebase-architecture resolving-merge-conflicts to-spec to-tickets grill-me grilling handoff wait-what writing-for-agents ask-matt -y
```
Verify skills are placed in `.agents/skills/<skill-name>/SKILL.md` and `skills-lock.json` is generated.

### Phase 7: Agent Documentation & Compatibility
1. Write `AGENTS.md` and symlink/copy to `GEMINI.md`.
2. Write `docs/agents/domain.md` and `docs/agents/issue-tracker.md`.
3. Create `README.md` with clear installation and usage documentation.

### Phase 8: Testing & Verification
1. Implement `tests/test_hooks.py`.
2. Execute test suite with Python:
   ```powershell
   python -m unittest discover -s tests -p "test_*.py" -v
   ```
3. Verify 100% test coverage for all lifecycle events and regex rules.

### Phase 9: Git Release & Push
```powershell
git add .
git commit -m "feat: initial release of AjsAgyTools native Antigravity suite"
git tag -a v1.0.0 -m "Release v1.0.0: Native Antigravity tools, house-rules, and skills"
git push origin main --tags
```

---

## 9. Automated Test Suite Specification

The test suite (`tests/test_hooks.py`) verifies all hook contracts and regex classifications using Python's built-in `unittest` framework.

### 9.1 Test Cases Matrix

```python
import io
import json
import unittest
import sys
import os
import tempfile

# Ensure hook module can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "plugins", "agy-house-rules", "scripts")))
import hook

class TestAgyHooks(unittest.TestCase):

    def test_pre_tool_use_readonly_auto_approval(self):
        """Verify read-only inspection commands receive decision: 'allow'."""
        readonly_commands = [
            "git status",
            "git diff HEAD~1",
            "git log -n 5 --oneline",
            "dir",
            "ls -la",
            "cat package.json",
            "where.exe python",
            "where py",
            "Get-ChildItem -Path .",
            "python --version",
            "pytest tests/",
            "npm test"
        ]
        for cmd in readonly_commands:
            with self.subTest(command=cmd):
                payload = {
                    "toolCall": {"name": "run_command", "args": {"CommandLine": cmd}},
                    "conversationId": "test-uuid"
                }
                result = hook.handle_pre_tool_use(payload)
                self.assertEqual(result.get("decision"), "allow", f"Failed to auto-approve: {cmd}")

    def test_pre_tool_use_destructive_commands_gated(self):
        """Verify destructive commands receive decision: 'ask' or 'deny'."""
        destructive_commands = [
            "rm -rf /",
            "rm -rf node_modules",
            "del /f /q *.*",
            "rmdir /s /q temp",
            "Remove-Item -Recurse -Force .",
            "git push --force origin main",
            "git push -f origin main",
            "git reset --hard HEAD~1",
            "git clean -fd",
            "kill -9 1234",
            "taskkill /f /im node.exe",
            "Stop-Process -Name code -Force"
        ]
        for cmd in destructive_commands:
            with self.subTest(command=cmd):
                payload = {
                    "toolCall": {"name": "run_command", "args": {"CommandLine": cmd}},
                    "conversationId": "test-uuid"
                }
                result = hook.handle_pre_tool_use(payload)
                self.assertIn(result.get("decision"), ["ask", "deny"], f"Failed to gate: {cmd}")
                self.assertTrue(len(result.get("reason", "")) > 0)

    def test_pre_invocation_inject_steps(self):
        """Verify PreInvocation injects ephemeral house rules message."""
        payload = {"invocationNum": 1, "conversationId": "test-uuid"}
        result = hook.handle_pre_invocation(payload)
        self.assertIn("injectSteps", result)
        self.assertTrue(len(result["injectSteps"]) > 0)
        self.assertIn("ephemeralMessage", result["injectSteps"][0])

    def test_post_tool_use_returns_empty_object(self):
        """Verify PostToolUse satisfies contract returning {}."""
        payload = {
            "toolCall": {
                "name": "write_to_file",
                "args": {"TargetFile": "test.txt", "CodeContent": "Hello"}
            }
        }
        result = hook.handle_post_tool_use(payload)
        self.assertEqual(result, {})

    def test_stop_returns_allow(self):
        """Verify Stop hook allows termination when requirements are met."""
        payload = {
            "terminationReason": "model_stop",
            "fullyIdle": True,
            "artifactDirectoryPath": tempfile.gettempdir()
        }
        result = hook.handle_stop(payload)
        self.assertEqual(result.get("decision"), "allow")

if __name__ == "__main__":
    unittest.main()
```

---

## 10. Verification & Acceptance Protocol

To formally verify the implementation before delivering to the user, the Implementation Agent must confirm each of the following criteria:

1. **GitHub Status:**
   - [ ] Remote repository `Ajw2003/AjsAgyTools` exists, is public, and has commits pushed to `main`.
2. **Antigravity Customization Discovery:**
   - [ ] `.agents/plugins.json` and `.agents/skills.json` parse as valid JSON.
   - [ ] `plugins/agy-house-rules/plugin.json` and `hooks.json` conform to schema.
3. **Execution Gating & Safety:**
   - [ ] `python -m unittest discover -s tests` runs and all tests pass with 0 errors.
   - [ ] Read-only commands produce `decision: "allow"`.
   - [ ] Destructive commands produce `decision: "ask"` or `decision: "deny"`.
4. **Skills Suite:**
   - [ ] Matt Pocock skills are present in `.agents/skills/` with valid `SKILL.md` files.
   - [ ] `skills-lock.json` is committed.
5. **Cross-Platform Readiness:**
   - [ ] `scripts/hook.py` runs under native Windows `python` without POSIX shell requirements.
   - [ ] Both `scripts/run.cmd` and `scripts/run.sh` are present and executable.
6. **Documentation Integrity:**
   - [ ] `README.md`, `AGENTS.md`, `GEMINI.md`, and `docs/agents/*.md` provide complete, clickable guidance.

---
*End of Technical Specification & Implementation Plan.*
