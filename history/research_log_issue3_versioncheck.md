# Phase 1 Research Log: Three-Way Version Check & Outdated Warning Gate (`versioncheck`)

- **Issue:** Issue #3 — Three-Way Version Check & Outdated Warning Gate (`versioncheck` hook)
- **Source Reference:** [`claude-house-rules/plugins/house-rules/scripts/hook.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L500-L735) (Lines 500–735, 1028–1110, 1448–1458), [`claude-house-rules/plugins/house-rules/scripts/verify.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/verify.py#L2953-L3115) (Lines 2953–3115), and [`docs/architecture.md`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/docs/architecture.md#L435-L484) (Lines 435–484)
- **Target Repository:** `Ajw2003/AjsAgyTools` ([`plugins/agy-house-rules/scripts/hook.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py))
- **Date:** September 20, 2026
- **Author:** Research Agent (under Project Manager Agent)
- **Target Output Artifact:** [`history/research_log_issue3_versioncheck.md`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/history/research_log_issue3_versioncheck.md)

---

## 1. Executive Summary & Problem Space

### 1.1 The Silent Stale Plugin Hazard
In autonomous agent workflows, plugins and house rules govern security policies, coding standards, tool gating, and workflow discipline. However, plugin distributions suffer from an insidious failure mode:
1. **The Stale Marketplace Clone:** Package managers and marketplace tools often report that a plugin is "already on disk" or "already at the latest version" because their local cache/clone of the repository has not synced with the remote default branch.
2. **The Stale Installed Copy:** An operator or environment updates the repository or marketplace, but the active runtime install of the plugin was never updated (`plugin update` was never executed).
3. **The Silent Failure Trap:** Comparing only the installed copy against GitHub misses the state where the local marketplace clone is broken/desynchronized; comparing only installed against the local marketplace clone misses the state where both are equally stale together.

### 1.2 The Three-Way Triangulation Solution
To reliably diagnose and disambiguate stale plugin states, the engine must compare **three copies** of the version string simultaneously:
1. **Installed Plugin Version:** The version declared in the currently running plugin's manifest (`plugin.json`).
2. **Local Marketplace / Config Cache Version:** The version declared in the local machine's plugin cache (`~/.gemini/config/plugins/agy-house-rules/plugin.json`).
3. **Remote Upstream Version:** The version declared on GitHub's default branch (`https://raw.githubusercontent.com/Ajw2003/AjsAgyTools/main/plugins/agy-house-rules/plugin.json`).

Triangulating across these three points accurately distinguishes whether:
- The user needs to update the installed plugin (`git pull` / update command).
- The local marketplace cache itself needs to sync with upstream GitHub.
- The installed copy directly lags GitHub when no local marketplace cache exists.

### 1.3 The Dual-Signal Alerting Strategy
In agent harnesses, SessionStart / PreInvocation banners alone are insufficient:
- In long prompt sessions, ephemeral context can be diluted or ignored by the model as it rushes into execution.
- Gating tools on the hot path (`PreToolUse`) cannot perform network calls because a 3-second network freeze or timeout on every single command would cripple responsiveness and wedge the developer shell.

The architecture solves this via a **Dual-Signal System**:
1. **Signal 1 (Informational Banner):** Evaluated during [`PreInvocation`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py#L191-L208). If out of date, a prominent banner is injected into `ephemeralMessage` detailing the exact mismatch and commanding the agent to stop, alert the user, and ask for permission to update.
2. **Signal 2 (Harness-Enforced Guard Gate):** If out of date, [`PreInvocation`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py#L191-L208) writes an atomic, session-scoped marker file in `tempfile.gettempdir()`. On the session's **first tool execution** (e.g. `run_command`), [`PreToolUse`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py#L113-L152) reads and **immediately clears** the marker, converting what would otherwise be an auto-approved read-only command into an interactive prompt (`{"decision": "ask", "reason": "..."}`). Once approved or rejected, the marker is gone, and subsequent commands execute without interruption.

---

## 2. Forensic Analysis of `claude-house-rules` Reference Implementation

The reference implementation in [`claude-house-rules/plugins/house-rules/scripts/hook.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L500-L735) contains key components that establish this invariant:

### 2.1 Configuration & Toggles
- **Source Lines:** [`hook.py:505-520`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L505-L520)
- **Mechanics:**
  - `_GITHUB_PLUGIN_JSON_URL`: Points to GitHub raw content URL.
  - `_GITHUB_FETCH_TIMEOUT`: 4.0 seconds in Claude Code (adapted to 3.0s for AGY).
  - `_MARKETPLACE_PLUGIN_JSON_REL`: Relative path matching plugin structure.
  - `_version_check_enabled()`: Checks `os.environ.get("HOUSE_RULES_VERSION_CHECK", "on")`. If value matches `{"off", "0", "false", "no"}` (`_TRACE_OFF`), the check is skipped cleanly (exit 0).

### 2.2 Version Extraction Methods
- **Local Marketplace Inspection** ([`hook.py:522-555`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L522-L555)):
  - Scans `~/.claude/plugins/marketplaces/*` (non-recursively).
  - Checks if candidate `_MARKETPLACE_PLUGIN_JSON_REL` exists on disk.
  - Test seam: `HOUSE_RULES_VC_MARKETPLACE` env var allows overriding disk checks during unit testing.
- **Remote GitHub Inspection** ([`hook.py:557-573`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L557-L573)):
  - Uses `urllib.request.urlopen(url, timeout=_GITHUB_FETCH_TIMEOUT)` (standard library only).
  - Test seam: `HOUSE_RULES_VC_GITHUB` and `HOUSE_RULES_VC_GITHUB_URL`.
  - Resilience: Any exception (`URLError`, `HTTPError`, `TimeoutError`, socket errors) is trapped, logged to `problems` list, and returns `""`. It **never raises** and never crashes the hook.
- **Installed Plugin Version** ([`hook.py:1448-1458`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1448-L1458)):
  - Resolves `__file__` directory relative to plugin root, loads `plugin.json`, and extracts `"version"`.

### 2.3 Session-Scoped Marker Lifecycle
- **Source Lines:** [`hook.py:575-632`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L575-L632)
- **Path Resolution:**
  - `_vc_session_id(payload)`: Regex extracts `session_id` from input payload.
  - `_outdated_marker_path(session_id)`: Constructs `os.path.join(tempfile.gettempdir(), f"house-rules-outdated-{safe}.json")` where `safe` sanitizes the ID to `[0-9A-Za-z_-][:100]`.
- **Write Path (`_write_outdated_marker`)**:
  - Writes `{"reasons": reasons}` to the temp file.
  - Handled with `try/except OSError` to ensure write failures emit a stderr warning without breaking session startup.
- **Consume-Once Path (`_read_and_clear_outdated_marker`)**:
  - Reads JSON data from the marker file if present.
  - Immediately invokes `os.remove(path)`.
  - Crucial architecture guarantee: Consumed on first read so subsequent tool invocations in the session do not get nagged repeatedly.

### 2.4 Mismatch Triangulation & Banner Construction
- **Source Lines:** [`hook.py:646-722`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L646-L722)
- **Triangulation Matrix:**
  1. `installed != market_version`: Installed copy lagging local cache -> recommend plugin update.
  2. `market_version != github_version`: Local cache lagging remote branch -> recommend cache sync + plugin update.
  3. `not market_version and installed != github_version`: No local cache found, installed directly lags GitHub -> recommend cache sync + plugin update.
  4. Network down (`github_version == ""`): Fails open. Does **not** flag out of date unless local marketplace mismatch is confirmed.
- **Banner Content:**
  - Emits loud formatted banner (70 `=` delimiters).
  - Explicit directives:
    - Stop and ask user permission before continuing.
    - If user agrees: run the update commands immediately.
    - If user refuses or shell tool unavailable: emit instructions via step-card format marked `UNTESTED:`.
    - Announces that the first shell command will enforce a permission prompt.

### 2.5 Guard Gate Interception in `PreToolUse`
- **Source Lines:** [`hook.py:1028-1108`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/claude-house-rules/plugins/house-rules/scripts/hook.py#L1028-L1108)
- On the first tool invocation:
  - Calls `_read_and_clear_outdated_marker(session_id)`.
  - If outdated reasons exist:
    - Injects `PLUGIN OUT OF DATE (found at session start, not by this command)` block into prompt.
    - Overrides auto-approval: Forces `permissionDecision: "ask"`.
  - On the second tool invocation:
    - Marker file has already been unlinked (`os.remove`).
    - Tool invocation evaluates purely on command safety rules.

---

## 3. Adaptation Architecture for Native Antigravity (`Ajw2003/AjsAgyTools`)

To adapt this architecture from Claude Code CLI to Google Antigravity in `Ajw2003/AjsAgyTools`, specific contract, path, and lifecycle differences must be addressed:

### 3.1 Event Contract Differences

| Aspect | Claude Code CLI | Google Antigravity (`agy`) |
| :--- | :--- | :--- |
| **Session Start Hook** | `SessionStart` | `PreInvocation` |
| **Session Start Output** | `{"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "..."}}` | `{"injectSteps": [{"ephemeralMessage": "..."}]}` |
| **Tool Interception Hook**| `PreToolUse` (matcher: `Bash\|PowerShell`) | `PreToolUse` (matcher: `run_command`) |
| **Tool Gating Output** | `{"hookSpecificOutput": {"permissionDecision": "ask", "permissionDecisionReason": "..."}}` | `{"decision": "ask", "reason": "..."}` |
| **Auto-Approval Output** | `return 0` with no output | `{"decision": "allow"}` |
| **Session Identifier** | `payload.get("session_id")` | `payload.get("conversationId")` or `payload.get("sessionId")` |

### 3.2 Target Paths & Endpoints

1. **Remote Upstream Manifest URL:**
   `https://raw.githubusercontent.com/Ajw2003/AjsAgyTools/main/plugins/agy-house-rules/plugin.json`
2. **Local Installed Manifest:**
   Located relative to [`hook.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py):
   `os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "plugin.json"))`
3. **Local Antigravity Config / Marketplace Cache Paths:**
   - Primary: `~/.gemini/config/plugins/agy-house-rules/plugin.json`
   - Secondary / Global: `~/.gemini/antigravity/plugins/agy-house-rules/plugin.json`
4. **Temporary Marker Path:**
   `os.path.join(tempfile.gettempdir(), f"agy-house-rules-outdated-{safe_id}.json")`

### 3.3 Fast Timeout & Network Resilience Contract

1. **Strict 3.0-Second Fetch Timeout:**
   Model turns must never be blocked by slow DNS or hung network connections.
   `_GITHUB_FETCH_TIMEOUT = 3.0`
2. **Fail-Open Policy:**
   If GitHub cannot be reached (offline development, corporate proxies, firewall blocks, or GitHub API rate limits), the check records the issue internally but **never marks the plugin as outdated** unless an existing local marketplace/config copy is visibly newer.
3. **Standard-Library Only:**
   Uses `urllib.request` with explicit `User-Agent: agy-house-rules-versioncheck`. Zero third-party dependencies (`requests`, `httpx` strictly prohibited).

### 3.4 Marker File Security & Lifecycle

- **Keyed by Conversation ID:** Marker files are named using `conversationId` (e.g. `agy-house-rules-outdated-<uuid>.json`). A stale marker from an abandoned or crashed session cannot affect a new session.
- **Consume Once:** [`handle_pre_tool_use`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py#L113-L152) reads and unlinks the marker immediately. Even if the tool call is rejected by the user, subsequent commands in that same session will not be nagged again by the versioncheck gate.
- **Auto-Approval Interception:** Normally, safe commands (`dir`, `ls`, `git status`) receive `{"decision": "allow"}`. When an outdated marker is consumed, the gate elevates the decision to `{"decision": "ask"}`, displaying the update warning to the user.

---

## 4. Detailed Component Design & Specifications for `AjsAgyTools`

### 4.1 Constants & Test Seams

```python
# ==============================================================================
# Version Check Configuration & Test Seams
# ==============================================================================
_GITHUB_PLUGIN_JSON_URL = (
    "https://raw.githubusercontent.com/Ajw2003/AjsAgyTools/main/"
    "plugins/agy-house-rules/plugin.json"
)
_GITHUB_FETCH_TIMEOUT = 3.0
_TRACE_OFF = {"off", "0", "false", "no"}

_VC_UPDATE_CMD = "git pull origin main"
_VC_MARKETPLACE_CMD = "git -C ~/.gemini/config/plugins/agy-house-rules pull origin main"
```

Environment variable test seams:
- `AGY_HOUSE_RULES_VERSION_CHECK` (or `HOUSE_RULES_VERSION_CHECK`): `"on"` / `"off"`
- `AGY_HOUSE_RULES_VC_MARKETPLACE`: String override for local marketplace version (e.g. `"1.2.0"`)
- `AGY_HOUSE_RULES_VC_GITHUB`: String override for remote GitHub version (e.g. `"1.2.0"`)
- `AGY_HOUSE_RULES_VC_GITHUB_URL`: URL override for remote manifest check

### 4.2 Core Version Check Engine Functions

1. **`_version_check_enabled() -> bool`**:
   Evaluates `AGY_HOUSE_RULES_VERSION_CHECK` and `HOUSE_RULES_VERSION_CHECK`. Returns `False` if set to any value in `_TRACE_OFF`. Defaults to `True`.

2. **`_get_installed_version(problems: list) -> str`**:
   Reads `../plugin.json` relative to `hook.py`. Returns `"version"` string or empty string on error.

3. **`_get_marketplace_version(problems: list) -> str`**:
   Checks test seam `AGY_HOUSE_RULES_VC_MARKETPLACE`. If absent, inspects known Antigravity plugin paths:
   - `~/.gemini/config/plugins/agy-house-rules/plugin.json`
   - `~/.gemini/antigravity/plugins/agy-house-rules/plugin.json`
   Returns version string if found, else empty string.

4. **`_get_github_version(problems: list) -> str`**:
   Checks test seam `AGY_HOUSE_RULES_VC_GITHUB`. If absent, performs `urllib.request.urlopen(url, timeout=3.0)` with standard error trapping. Fails open on any network or JSON decoding error.

5. **`_resolve_session_id(payload: dict) -> str`**:
   Extracts `payload.get("conversationId") or payload.get("sessionId") or payload.get("session_id") or ""`.

6. **`_marker_path(session_id: str) -> str`**:
   Sanitizes `session_id` using `re.sub(r"[^0-9A-Za-z_-]", "_", session_id)[:100]` and returns path in `tempfile.gettempdir()`.

7. **`_write_outdated_marker(session_id: str, reasons: list) -> None`**:
   Writes `{"reasons": reasons}` to the marker file path.

8. **`_read_and_clear_outdated_marker(session_id: str) -> Optional[dict]`**:
   Reads JSON from the marker file if present, calls `os.remove()`, and returns the dictionary.

### 4.3 Modified `handle_pre_invocation` Integration

In `handle_pre_invocation(payload)`:
1. Run version check if `_version_check_enabled()` is True.
2. Compare installed, marketplace, and GitHub versions.
3. If mismatches exist:
   - Generate descriptive reason bullet points.
   - Extract `session_id = _resolve_session_id(payload)`.
   - Write marker via `_write_outdated_marker(session_id, reasons)`.
   - Prepend loud, formatted `AGY-HOUSE-RULES PLUGIN IS OUT OF DATE` warning banner to the standard house rules text in `ephemeralMessage`.
4. If versions match or network fails:
   - Inject standard house rules message only.

### 4.4 Modified `handle_pre_tool_use` Integration

In `handle_pre_tool_use(payload)`:
1. Extract `session_id = _resolve_session_id(payload)`.
2. Call `outdated = _read_and_clear_outdated_marker(session_id)`.
3. If `outdated` contains reasons:
   - Format permission prompt combining the outdated notice and the pending command details:
     ```text
     house-rules: AGY-HOUSE-RULES PLUGIN IS OUT OF DATE
     Notice detected at invocation start:
       - <reason 1>
       - <reason 2>

     Approve to execute the pending command, or reject to update the plugin first.
     ```
   - Return `{"decision": "ask", "reason": reason_text}` immediately, bypassing auto-approval for this first call.
4. If no marker exists:
   - Proceed with standard read-only auto-approval and destructive gating logic.

---

## 5. Verification & Test Suite Blueprint

Phase 2 will introduce automated unit tests in `tests/test_hooks.py` validating all versioncheck conditions:

```python
class TestVersionCheck(unittest.TestCase):
    # 1. Clean state: installed == marketplace == github -> no banner, no marker
    def test_versioncheck_clean_matching_versions(self): ...

    # 2. Installed lagging: installed="1.0.0", market="1.1.0", github="1.1.0"
    #    -> Banner in PreInvocation, marker created, names update command
    def test_versioncheck_flags_installed_lagging(self): ...

    # 3. Marketplace lagging: installed="1.0.0", market="1.0.0", github="1.1.0"
    #    -> Flags marketplace clone stale against GitHub
    def test_versioncheck_flags_marketplace_lagging(self): ...

    # 4. Toggle off: AGY_HOUSE_RULES_VERSION_CHECK="off" -> completely silent
    def test_versioncheck_disabled_toggle(self): ...

    # 5. Network failure resilience: GitHub unreachable / timeout -> fails open
    def test_versioncheck_network_failure_fails_open(self): ...

    # 6. Guard consume-once contract:
    #    First tool call returns decision: "ask" with OUT OF DATE warning
    #    Second tool call returns decision: "allow" and marker file is gone
    def test_pre_tool_use_consumes_outdated_marker_once(self): ...
```

---

## 6. Phase 2 Implementation Checklist

1. [ ] **Update [`plugins/agy-house-rules/scripts/hook.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py)**:
   - Add constants, test seam variables, and URL definitions.
   - Implement `_version_check_enabled()`, `_get_installed_version()`, `_get_marketplace_version()`, and `_get_github_version()`.
   - Implement marker lifecycle: `_marker_path()`, `_write_outdated_marker()`, `_read_and_clear_outdated_marker()`.
   - Update `handle_pre_invocation()` to perform three-way check, format banner, and write marker.
   - Update `handle_pre_tool_use()` to consume marker on first command and gate execution with `decision: "ask"`.
2. [ ] **Update [`tests/test_hooks.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/tests/test_hooks.py)**:
   - Add 6 comprehensive unit tests verifying the full lifecycle, mock seams, and consume-once behavior.
3. [ ] **Verify End-to-End**:
   - Run `python -m unittest tests/test_hooks.py` ensuring 100% pass rate.
4. [ ] **Documentation**:
   - Update [`docs/architecture.md`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/docs/architecture.md) in `AjsAgyTools` to document the three-way version check and marker gate.
