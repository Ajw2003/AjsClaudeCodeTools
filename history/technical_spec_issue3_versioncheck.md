# Technical Specification & Implementation Plan: Issue #3
# Three-Way Version Check & Outdated Warning Gate (`versioncheck`)

- **Document Version:** 1.0.0
- **Status:** Approved for Implementation
- **Target Repository:** `Ajw2003/AjsAgyTools` ([`plugins/agy-house-rules/scripts/hook.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py))
- **Workspace Root:** `C:\Users\aj\.gemini\antigravity\worktrees\AjsClaudeCodeTools\add_mattpocock_skills`
- **Output Artifact Location:** [`history/technical_spec_issue3_versioncheck.md`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsClaudeCodeTools/add_mattpocock_skills/history/technical_spec_issue3_versioncheck.md)
- **Author:** Documentation Agent (under Project Manager Agent)
- **Date:** September 20, 2026

---

## 1. Layman Summary

### 1.1 The Stale Plugin Hazard in Autonomous Agent Workflows
In modern AI agent environments, plugins provide vital guardrails: they auto-approve safe, routine inspection commands, gate destructive operations (such as force pushes or recursive file deletions), inject coding and architectural standards, and capture inline TODO comments. 

However, plugins suffer from a silent and dangerous failure mode: **silent staleness**.
1. **The Stale Marketplace Clone:** Many CLI and agent harnesses clone a plugin repository into a local cache (e.g., `~/.gemini/config/plugins/agy-house-rules`). If upstream repository changes occur, the local cache does not automatically update unless explicitly synced.
2. **The Stale Runtime Install:** An engineer may update the local cache or repository, but the active runtime installation (`plugin.json` in the active plugin directory) remains at the old version because an install/update command was not executed.
3. **The Two-Way Trap:** If the engine only compares the installed version against GitHub, it cannot tell whether the user needs to update the plugin or if their marketplace cache itself is desynchronized. If it only compares installed against the local marketplace clone, both can be silently outdated together while GitHub is far ahead.

### 1.2 The Three-Way Triangulation Remedy
To resolve this ambiguity, the `versioncheck` engine performs **three-way triangulation**, checking three distinct version declarations simultaneously:
1. **$V_{\text{installed}}$ (Installed Plugin):** The version currently running in active memory from the plugin's local manifest.
2. **$V_{\text{market}}$ (Local Marketplace Cache):** The version in the local machine's cache directory.
3. **$V_{\text{github}}$ (Remote Upstream):** The version declared on GitHub's `main` branch.

By cross-referencing all three data points, the hook precisely identifies the exact failure mode and outputs the exact command required to fix it:
- If $V_{\text{installed}} \neq V_{\text{market}}$: The local cache has a newer version; the user simply needs to update the installed plugin (`git pull origin main`).
- If $V_{\text{market}} \neq V_{\text{github}}$: The local cache is behind upstream; the user needs to sync the cache and then update the plugin.
- If $V_{\text{market}}$ does not exist and $V_{\text{installed}} \neq V_{\text{github}}$: The installed version directly lags GitHub.

### 1.3 The Dual-Signal Alerting Strategy
In agent workflows, a text banner alone is often ignored or lost in long conversational contexts. Conversely, pausing on every single shell command to perform a slow network check would make the CLI unusable.

The architecture solves this with a **Dual-Signal System**:
- **Signal 1 (Informational Banner on Invocation Start):** In [`handle_pre_invocation()`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py#L191-L208), the hook checks the versions. If outdated, it prepends a high-visibility warning banner into `ephemeralMessage`, instructing the AI model to notify the user immediately and request permission to update.
- **Signal 2 (Harness-Enforced Single-Use Gate on First Command):** When [`handle_pre_invocation()`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py#L191-L208) detects an outdated state, it writes an atomic, session-scoped marker file to the system temp directory. On the session's **first tool execution** (via [`handle_pre_tool_use()`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py#L113-L152)), the hook reads the marker and **immediately deletes it**. It overrides normal auto-approval, converting what would have been an automatic execution into an interactive prompt (`{"decision": "ask"}`). Once approved or rejected by the user, the marker is gone, ensuring subsequent commands run smoothly without nagging.

---

## 2. Technical Architecture & Component Specifications

```mermaid
flowchart TD
    subgraph PreInvocation ["1. PreInvocation Hook (Turn Start)"]
        PI_Start["Start Invocation"] --> CheckToggle{"HOUSE_RULES_VERSION_CHECK<br/>enabled?"}
        CheckToggle -- No --> PI_Default["Inject Standard House Rules Message"]
        CheckToggle -- Yes --> ReadVersions["Extract V_installed, V_market, V_github"]
        ReadVersions --> Triangulate{"Any Mismatch?"}
        Triangulate -- Clean / Offline --> PI_Default
        Triangulate -- Mismatch Detected --> WriteMarker["Write Session Marker<br/>tempfile/agy-house-rules-outdated-{id}.json"]
        WriteMarker --> InjectBanner["Prepend OUT OF DATE Banner<br/>into ephemeralMessage"]
    end

    subgraph PreToolUse ["2. PreToolUse Hook (run_command)"]
        PTU_Start["Tool Call: run_command"] --> ReadMarker["Read & Unlink Session Marker<br/>_read_and_clear_outdated_marker()"]
        ReadMarker --> MarkerFound{"Marker Present?"}
        MarkerFound -- Yes (First Call Only) --> ForceAsk["Force Gate: decision = 'ask'<br/>Inject Outdated Reasons into Reason Text"]
        MarkerFound -- No (Subsequent Calls) --> EvalPatterns["Standard Rule Evaluation:<br/>Destructive Patterns -> 'ask'<br/>ReadOnly Patterns -> 'allow'"]
    end
```

### 2.1 File Location & Constants

Target File: [`plugins/agy-house-rules/scripts/hook.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py)

```python
# ==============================================================================
# Version Check Configuration & Constants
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

### 2.2 Function Specifications

#### 2.2.1 `_version_check_enabled() -> bool`
- **Purpose:** Determines whether version checking is active.
- **Environment Variables:**
  - Primary: `AGY_HOUSE_RULES_VERSION_CHECK`
  - Fallback / Compatibility: `HOUSE_RULES_VERSION_CHECK` (default: `"on"`)
- **Algorithm:**
  ```python
  def _version_check_enabled() -> bool:
      val = os.environ.get("AGY_HOUSE_RULES_VERSION_CHECK")
      if val is None:
          val = os.environ.get("HOUSE_RULES_VERSION_CHECK", "on")
      return val.strip().lower() not in _TRACE_OFF
  ```

#### 2.2.2 `_installed_version(problems: list = None) -> str`
- **Purpose:** Resolves and parses the plugin's local `plugin.json` relative to `hook.py`.
- **Path Resolution:**
  `os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin.json"))`
- **Algorithm:**
  ```python
  def _installed_version(problems: list = None) -> str:
      here = os.path.dirname(os.path.abspath(__file__))
      path = os.path.normpath(os.path.join(here, "..", "plugin.json"))
      version = ""
      try:
          if os.path.isfile(path):
              with open(path, "r", encoding="utf-8") as f:
                  data = json.load(f)
                  version = data.get("version", "") or ""
      except Exception as exc:
          if problems is not None:
              problems.append(f"could not read installed plugin.json ({type(exc).__name__})")
      return version
  ```

#### 2.2.3 `_marketplace_version(problems: list = None) -> str`
- **Purpose:** Resolves and parses the local marketplace/config cache `plugin.json`.
- **Test Seams:**
  - `AGY_HOUSE_RULES_VC_MARKETPLACE` or `HOUSE_RULES_VC_MARKETPLACE` (overrides filesystem lookup).
- **Candidate Paths (in order of priority):**
  1. `~/.gemini/config/plugins/agy-house-rules/plugin.json`
  2. `~/.gemini/antigravity/plugins/agy-house-rules/plugin.json`
- **Algorithm:**
  ```python
  def _marketplace_version(problems: list = None) -> str:
      override = os.environ.get("AGY_HOUSE_RULES_VC_MARKETPLACE") or os.environ.get("HOUSE_RULES_VC_MARKETPLACE")
      if override is not None:
          return override
      home = os.path.expanduser("~")
      candidate_paths = [
          os.path.join(home, ".gemini", "config", "plugins", "agy-house-rules", "plugin.json"),
          os.path.join(home, ".gemini", "antigravity", "plugins", "agy-house-rules", "plugin.json"),
      ]
      for path in candidate_paths:
          if os.path.isfile(path):
              try:
                  with open(path, "r", encoding="utf-8") as f:
                      data = json.load(f)
                      ver = data.get("version", "")
                      if ver:
                          return ver
              except Exception as exc:
                  if problems is not None:
                      problems.append(f"could not read marketplace plugin.json at {path} ({type(exc).__name__})")
      return ""
  ```

#### 2.2.4 `_github_version(problems: list = None) -> str`
- **Purpose:** Fetches the upstream `plugin.json` from GitHub over HTTPS using standard library `urllib.request`.
- **Test Seams:**
  - `AGY_HOUSE_RULES_VC_GITHUB` or `HOUSE_RULES_VC_GITHUB` (overrides HTTP request).
  - `AGY_HOUSE_RULES_VC_GITHUB_URL` or `HOUSE_RULES_VC_GITHUB_URL` (overrides target URL).
- **Resilience & Timeout:**
  - Strict 3.0s timeout (`_GITHUB_FETCH_TIMEOUT = 3.0`).
  - Standard headers: `{"User-Agent": "agy-house-rules-versioncheck"}`.
  - Never raises: Catches `Exception`, logs to `problems`, and returns `""` (fails open).
- **Algorithm:**
  ```python
  def _github_version(problems: list = None) -> str:
      override = os.environ.get("AGY_HOUSE_RULES_VC_GITHUB") or os.environ.get("HOUSE_RULES_VC_GITHUB")
      if override is not None:
          return override
      url = (
          os.environ.get("AGY_HOUSE_RULES_VC_GITHUB_URL")
          or os.environ.get("HOUSE_RULES_VC_GITHUB_URL")
          or _GITHUB_PLUGIN_JSON_URL
      )
      try:
          import urllib.request
          req = urllib.request.Request(url, headers={"User-Agent": "agy-house-rules-versioncheck"})
          with urllib.request.urlopen(req, timeout=_GITHUB_FETCH_TIMEOUT) as resp:
              data = json.loads(resp.read().decode("utf-8", "replace"))
          return data.get("version", "") or ""
      except Exception as exc:
          if problems is not None:
              problems.append(f"could not reach remote version endpoint ({type(exc).__name__})")
          return ""
  ```

#### 2.2.5 `_resolve_session_id(payload: dict) -> str`
- **Purpose:** Extracts a unique session/conversation identifier from incoming hook payloads.
- **Keys Evaluated:** `conversationId`, `sessionId`, `session_id`.
- **Algorithm:**
  ```python
  def _resolve_session_id(payload: dict) -> str:
      if not isinstance(payload, dict):
          return ""
      sid = payload.get("conversationId") or payload.get("sessionId") or payload.get("session_id") or ""
      return str(sid).strip()
  ```

#### 2.2.6 `_outdated_marker_path(session_id: str) -> str`
- **Purpose:** Constructs an isolated, sanitized temporary marker file path.
- **Sanitization:** Replaces characters not in `[0-9A-Za-z_-]` with `_`, truncates to 100 characters.
- **Algorithm:**
  ```python
  def _outdated_marker_path(session_id: str) -> str:
      if not session_id:
          return ""
      safe = re.sub(r"[^0-9A-Za-z_-]", "_", session_id)[:100]
      return os.path.join(tempfile.gettempdir(), f"agy-house-rules-outdated-{safe}.json")
  ```

#### 2.2.7 `_write_outdated_marker(session_id: str, reasons: list) -> None`
- **Purpose:** Writes the JSON dictionary `{"reasons": reasons}` to the marker file path.
- **Fault Tolerance:** Traps `OSError`, logs to `sys.stderr`, does not raise.
- **Algorithm:**
  ```python
  def _write_outdated_marker(session_id: str, reasons: list) -> None:
      path = _outdated_marker_path(session_id)
      if not path:
          return
      try:
          with open(path, "w", encoding="utf-8") as f:
              json.dump({"reasons": reasons}, f)
      except OSError as exc:
          sys.stderr.write(f"house-rules versioncheck: could not write session marker: {exc}\n")
  ```

#### 2.2.8 `_read_and_clear_outdated_marker(session_id: str) -> dict | None`
- **Purpose:** Implements the **single-use consumption guarantee**. Reads the marker data if present and immediately unlinks the file.
- **Algorithm:**
  ```python
  def _read_and_clear_outdated_marker(session_id: str) -> dict | None:
      path = _outdated_marker_path(session_id)
      if not path or not os.path.isfile(path):
          return None
      data = None
      try:
          with open(path, "r", encoding="utf-8") as f:
              data = json.load(f)
      except Exception:
          data = None
      try:
          os.remove(path)
      except OSError as exc:
          sys.stderr.write(f"house-rules guard: could not remove marker {path}: {exc}\n")
      return data
  ```

---

### 2.3 Exact Triangulation Logic

The triangulation logic compares `installed`, `market_version`, and `github_version`:

```python
problems = []
installed = _installed_version(problems)
market_version = _marketplace_version(problems)
github_version = _github_version(problems)

reasons = []

# Case 1: Installed lags local marketplace cache
if installed and market_version and installed != market_version:
    reasons.append(
        f"installed copy is {installed} but the local marketplace clone has {market_version} - run `{_VC_UPDATE_CMD}`."
    )

# Case 2: Local marketplace cache lags GitHub
if market_version and github_version and market_version != github_version:
    reasons.append(
        f"the local marketplace clone is {market_version} but GitHub's default branch has {github_version} - "
        f"the marketplace clone itself has not synced. Run `{_VC_MARKETPLACE_CMD}`, then `{_VC_UPDATE_CMD}`."
    )

# Case 3: No local marketplace cache, installed directly lags GitHub
elif not market_version and installed and github_version and installed != github_version:
    reasons.append(
        f"installed copy is {installed} but GitHub's default branch has {github_version} "
        f"(the local marketplace clone could not be checked). Run `{_VC_MARKETPLACE_CMD}`, then `{_VC_UPDATE_CMD}`."
    )
```

> [!NOTE]
> **Fail-Open Guarantees:**
> - If `github_version == ""` (network timeout, offline, proxy error), GitHub comparisons are skipped.
> - A mismatch is only flagged when GitHub is reachable or when a local marketplace cache difference is confirmed.

---

### 2.4 Hook Integration Specifications

#### 2.4.1 `handle_pre_invocation(payload: dict) -> dict`
Update `handle_pre_invocation` to perform version checking when enabled:

```python
def handle_pre_invocation(payload: dict) -> dict:
    """
    Evaluates PreInvocation before turn starts.
    Runs three-way version check and injects house rules / update banner.
    """
    reasons = []
    if _version_check_enabled():
        problems = []
        installed = _installed_version(problems)
        market_version = _marketplace_version(problems)
        github_version = _github_version(problems)

        if installed and market_version and installed != market_version:
            reasons.append(
                f"installed copy is {installed} but the local marketplace clone has {market_version} - run `{_VC_UPDATE_CMD}`."
            )
        if market_version and github_version and market_version != github_version:
            reasons.append(
                f"the local marketplace clone is {market_version} but GitHub's default branch has {github_version} - "
                f"the marketplace clone itself has not synced. Run `{_VC_MARKETPLACE_CMD}`, then `{_VC_UPDATE_CMD}`."
            )
        elif not market_version and installed and github_version and installed != github_version:
            reasons.append(
                f"installed copy is {installed} but GitHub's default branch has {github_version} "
                f"(the local marketplace clone could not be checked). Run `{_VC_MARKETPLACE_CMD}`, then `{_VC_UPDATE_CMD}`."
            )

    base_house_rules = (
        "[House Rules Active]: Strict TDD enforced. "
        "Read-only inspection auto-approved. Destructive commands gated. "
        "Artifacts must be verified."
    )

    if reasons:
        session_id = _resolve_session_id(payload)
        if session_id:
            _write_outdated_marker(session_id, reasons)

        banner_lines = [
            "=" * 70,
            "AGY-HOUSE-RULES PLUGIN IS OUT OF DATE",
            "=" * 70,
            "",
            "Before doing any other work this session: tell the user plainly that this",
            "session is running an out-of-date copy of the agy-house-rules plugin, and ask",
            "for permission to update it yourself, right now, on this machine.",
            "Then stop and wait for the user's answer. Reporting the problem and continuing",
            "into unrelated work in the same turn is not permitted.",
            "",
            "If they say yes: run the update command(s) below in order:",
        ]
        for r in reasons:
            banner_lines.append(f"  - {r}")
        banner_lines.extend([
            "",
            "As a second, harness-enforced signal in case this context is missed, the",
            "first shell command run this session will also carry a permission prompt",
            "repeating this notice, once.",
            "=" * 70,
            "",
            base_house_rules
        ])
        ephemeral_message = "\n".join(banner_lines)
    else:
        ephemeral_message = base_house_rules

    return {
        "injectSteps": [
            {
                "ephemeralMessage": ephemeral_message
            }
        ]
    }
```

#### 2.4.2 `handle_pre_tool_use(payload: dict) -> dict`
Update `handle_pre_tool_use` to inspect and clear the outdated marker before auto-approving safe commands:

```python
def handle_pre_tool_use(payload: dict) -> dict:
    tool_call = payload.get("toolCall", {})
    name = tool_call.get("name", "")
    args = tool_call.get("args", {})

    if name != "run_command":
        return {"decision": "allow"}

    cmd = args.get("CommandLine", "").strip()
    if not cmd:
        return {"decision": "allow"}

    # Consume-once outdated marker check
    session_id = _resolve_session_id(payload)
    outdated = _read_and_clear_outdated_marker(session_id)
    if outdated and outdated.get("reasons"):
        lines = [
            "house-rules: AGY-HOUSE-RULES PLUGIN IS OUT OF DATE",
            "",
            "  Notice detected at invocation start (found at session start, not by this command):"
        ]
        for r in outdated["reasons"]:
            lines.append(f"    - {r}")
        lines.extend([
            "",
            f"  Pending command: '{cmd}'",
            "",
            "Approve to execute the pending command anyway, or reject to update the plugin first."
        ])
        return {
            "decision": "ask",
            "reason": "\n".join(lines)
        }

    unwrapped = _unwrap_command(cmd)

    # Priority 1: Check Destructive / Risky Patterns
    for pattern, description in DESTRUCTIVE_COMMAND_PATTERNS:
        if re.search(pattern, cmd, re.IGNORECASE) or re.search(pattern, unwrapped, re.IGNORECASE):
            return {
                "decision": "ask",
                "reason": f"house-rules: gated risky/destructive command ({description}): '{cmd}'"
            }

    # Priority 2: Check Safe Read-Only Patterns
    for pattern in READONLY_COMMAND_PATTERNS:
        if re.match(pattern, cmd, re.IGNORECASE) or re.match(pattern, unwrapped, re.IGNORECASE):
            return {"decision": "allow"}

    # Fallback: Safe gating requiring confirmation
    return {
        "decision": "ask",
        "reason": f"house-rules: command requires user confirmation: '{cmd}'"
    }
```

---

## 3. Test Seams & Environment Variable Controls

To allow hermetic, zero-network unit testing and user configuration, the implementation supports the following environment variables:

| Variable | Scope | Default | Description |
| :--- | :--- | :--- | :--- |
| `HOUSE_RULES_VERSION_CHECK` / `AGY_HOUSE_RULES_VERSION_CHECK` | Global Toggle | `"on"` | When set to `"off"`, `"0"`, `"false"`, or `"no"`, skips version check completely. |
| `HOUSE_RULES_VC_MARKETPLACE` / `AGY_HOUSE_RULES_VC_MARKETPLACE` | Test Seam | `None` | Overrides the detected local marketplace version string (e.g. `"1.2.0"`). |
| `HOUSE_RULES_VC_GITHUB` / `AGY_HOUSE_RULES_VC_GITHUB` | Test Seam | `None` | Overrides the remote GitHub version string (e.g. `"1.2.0"`). Skips HTTP fetch. |
| `HOUSE_RULES_VC_GITHUB_URL` / `AGY_HOUSE_RULES_VC_GITHUB_URL` | Test Seam | URL | Overrides target raw manifest URL. |

---

## 4. Automated Test Suite Specification

A dedicated unit test file [`tests/test_versioncheck.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/tests/test_versioncheck.py) must be created in `AjsAgyTools`.

### 4.1 Test Cases Definition

```python
import os
import tempfile
import unittest
import json
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "plugins", "agy-house-rules", "scripts")))
import hook

class TestVersionCheck(unittest.TestCase):

    def setUp(self):
        self.clean_env = os.environ.copy()
        self.session_id = "test-session-vc-1234"
        # Ensure test isolation
        marker = hook._outdated_marker_path(self.session_id)
        if os.path.isfile(marker):
            os.remove(marker)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.clean_env)
        marker = hook._outdated_marker_path(self.session_id)
        if os.path.isfile(marker):
            os.remove(marker)

    def test_01_clean_matching_versions_no_banner(self):
        """When installed, marketplace, and GitHub versions match, no banner or marker is created."""
        os.environ["HOUSE_RULES_VC_MARKETPLACE"] = "1.0.0"
        os.environ["HOUSE_RULES_VC_GITHUB"] = "1.0.0"
        
        payload = {"conversationId": self.session_id}
        res = hook.handle_pre_invocation(payload)
        
        self.assertNotIn("AGY-HOUSE-RULES PLUGIN IS OUT OF DATE", res["injectSteps"][0]["ephemeralMessage"])
        self.assertFalse(os.path.exists(hook._outdated_marker_path(self.session_id)))

    def test_02_installed_lagging_behind_marketplace(self):
        """When installed is 1.0.0 and marketplace is 1.1.0, banner and marker are created naming git pull."""
        os.environ["HOUSE_RULES_VC_MARKETPLACE"] = "1.1.0"
        os.environ["HOUSE_RULES_VC_GITHUB"] = "1.1.0"
        
        payload = {"conversationId": self.session_id}
        res = hook.handle_pre_invocation(payload)
        
        banner = res["injectSteps"][0]["ephemeralMessage"]
        self.assertIn("AGY-HOUSE-RULES PLUGIN IS OUT OF DATE", banner)
        self.assertIn("installed copy is 1.0.0 but the local marketplace clone has 1.1.0", banner)
        self.assertIn("git pull origin main", banner)
        self.assertTrue(os.path.exists(hook._outdated_marker_path(self.session_id)))

    def test_03_marketplace_lagging_behind_github(self):
        """When marketplace is 1.0.0 and GitHub is 1.2.0, banner warns that marketplace clone has not synced."""
        os.environ["HOUSE_RULES_VC_MARKETPLACE"] = "1.0.0"
        os.environ["HOUSE_RULES_VC_GITHUB"] = "1.2.0"
        
        payload = {"conversationId": self.session_id}
        res = hook.handle_pre_invocation(payload)
        
        banner = res["injectSteps"][0]["ephemeralMessage"]
        self.assertIn("AGY-HOUSE-RULES PLUGIN IS OUT OF DATE", banner)
        self.assertIn("the local marketplace clone is 1.0.0 but GitHub's default branch has 1.2.0", banner)
        self.assertIn("git -C ~/.gemini/config/plugins/agy-house-rules pull origin main", banner)

    def test_04_no_marketplace_installed_lags_github(self):
        """When marketplace is empty/missing, installed lags GitHub directly."""
        os.environ["HOUSE_RULES_VC_MARKETPLACE"] = ""
        os.environ["HOUSE_RULES_VC_GITHUB"] = "2.0.0"
        
        payload = {"conversationId": self.session_id}
        res = hook.handle_pre_invocation(payload)
        
        banner = res["injectSteps"][0]["ephemeralMessage"]
        self.assertIn("AGY-HOUSE-RULES PLUGIN IS OUT OF DATE", banner)
        self.assertIn("installed copy is 1.0.0 but GitHub's default branch has 2.0.0", banner)

    def test_05_network_failure_fails_open(self):
        """When GitHub is unreachable (empty string returned), fail open: no banner or marker if installed matches market."""
        os.environ["HOUSE_RULES_VC_MARKETPLACE"] = "1.0.0"
        os.environ["HOUSE_RULES_VC_GITHUB"] = ""  # Simulates network error / timeout
        
        payload = {"conversationId": self.session_id}
        res = hook.handle_pre_invocation(payload)
        
        self.assertNotIn("AGY-HOUSE-RULES PLUGIN IS OUT OF DATE", res["injectSteps"][0]["ephemeralMessage"])
        self.assertFalse(os.path.exists(hook._outdated_marker_path(self.session_id)))

    def test_06_toggle_disabled(self):
        """When HOUSE_RULES_VERSION_CHECK='off', version check is completely bypassed."""
        os.environ["HOUSE_RULES_VERSION_CHECK"] = "off"
        os.environ["HOUSE_RULES_VC_MARKETPLACE"] = "9.9.9"
        os.environ["HOUSE_RULES_VC_GITHUB"] = "9.9.9"
        
        payload = {"conversationId": self.session_id}
        res = hook.handle_pre_invocation(payload)
        
        self.assertNotIn("AGY-HOUSE-RULES PLUGIN IS OUT OF DATE", res["injectSteps"][0]["ephemeralMessage"])
        self.assertFalse(os.path.exists(hook._outdated_marker_path(self.session_id)))

    def test_07_marker_single_use_consumption_in_pre_tool_use(self):
        """Outdated marker forces decision: 'ask' on the first command, then disappears and auto-approves safe commands."""
        # 1. Simulate PreInvocation creating outdated marker
        os.environ["HOUSE_RULES_VC_MARKETPLACE"] = "1.1.0"
        hook.handle_pre_invocation({"conversationId": self.session_id})
        self.assertTrue(os.path.exists(hook._outdated_marker_path(self.session_id)))

        # 2. First tool call (normally safe 'dir')
        tool_payload = {
            "conversationId": self.session_id,
            "toolCall": {"name": "run_command", "args": {"CommandLine": "dir"}}
        }
        first_call = hook.handle_pre_tool_use(tool_payload)
        self.assertEqual(first_call.get("decision"), "ask")
        self.assertIn("AGY-HOUSE-RULES PLUGIN IS OUT OF DATE", first_call.get("reason", ""))
        self.assertIn("Pending command: 'dir'", first_call.get("reason", ""))

        # 3. Verify marker is deleted
        self.assertFalse(os.path.exists(hook._outdated_marker_path(self.session_id)))

        # 4. Second tool call with same command must be auto-approved
        second_call = hook.handle_pre_tool_use(tool_payload)
        self.assertEqual(second_call.get("decision"), "allow")

    def test_08_session_isolation(self):
        """Marker created for Session A does not affect Session B."""
        hook._write_outdated_marker("session-A", ["Reason A"])
        
        tool_payload_b = {
            "conversationId": "session-B",
            "toolCall": {"name": "run_command", "args": {"CommandLine": "dir"}}
        }
        res_b = hook.handle_pre_tool_use(tool_payload_b)
        self.assertEqual(res_b.get("decision"), "allow")
        
        # Cleanup
        hook._read_and_clear_outdated_marker("session-A")
```

---

## 5. Step-by-Step Implementation Procedure

### Step 1: Update Constants & Helper Functions in `hook.py`
1. Open [`plugins/agy-house-rules/scripts/hook.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/plugins/agy-house-rules/scripts/hook.py).
2. Ensure imports include:
   ```python
   import os
   import sys
   import json
   import re
   import pathlib
   import tempfile
   ```
3. Insert configuration constants, version extraction helpers, and marker lifecycle functions:
   - `_GITHUB_PLUGIN_JSON_URL`
   - `_GITHUB_FETCH_TIMEOUT`
   - `_TRACE_OFF`
   - `_VC_UPDATE_CMD`
   - `_VC_MARKETPLACE_CMD`
   - `_version_check_enabled()`
   - `_installed_version()`
   - `_marketplace_version()`
   - `_github_version()`
   - `_resolve_session_id()`
   - `_outdated_marker_path()`
   - `_write_outdated_marker()`
   - `_read_and_clear_outdated_marker()`

### Step 2: Integrate into `handle_pre_invocation`
1. Replace lines 191–208 of `hook.py` with the updated logic specified in Section 2.4.1.
2. Ensure that if `reasons` list is non-empty:
   - A marker is written via `_write_outdated_marker(session_id, reasons)`.
   - The loud formatted banner is prepended to `ephemeralMessage`.
   - The base house rules string is appended at the bottom.

### Step 3: Integrate into `handle_pre_tool_use`
1. In `handle_pre_tool_use`, immediately after validating that `name == "run_command"` and `cmd` is non-empty:
   - Extract `session_id = _resolve_session_id(payload)`.
   - Call `outdated = _read_and_clear_outdated_marker(session_id)`.
   - If `outdated` contains reasons, return `{"decision": "ask", "reason": ...}` immediately.

### Step 4: Create Test Suite `tests/test_versioncheck.py`
1. Write [`tests/test_versioncheck.py`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/tests/test_versioncheck.py) containing all 8 unit test cases defined in Section 4.1.
2. Verify test discovery:
   Run `python -m unittest discover tests` from repository root `C:\Users\aj\.gemini\antigravity\worktrees\AjsAgyTools`.

### Step 5: Regression Testing & Architecture Documentation
1. Run existing tests: `python -m unittest tests/test_hooks.py`.
2. Update [`docs/architecture.md`](file:///C:/Users/aj/.gemini/antigravity/worktrees/AjsAgyTools/docs/architecture.md) in `AjsAgyTools` to document the three-way version check mechanism, test seams, and marker lifecycle.

---

## 6. Acceptance & Verification Protocol

### 6.1 Automated Verification Commands
Execute in `C:\Users\aj\.gemini\antigravity\worktrees\AjsAgyTools`:

```powershell
# 1. Run all unit tests including new test_versioncheck.py
python -m unittest discover tests -v

# 2. Specifically verify version check suite
python -m unittest tests/test_versioncheck.py -v

# 3. Ensure legacy hook tests continue passing with zero regressions
python -m unittest tests/test_hooks.py -v
```

### 6.2 Acceptance Criteria
1. **100% Pass Rate:** All unit tests in `tests/` pass with zero failures and zero errors.
2. **Standard Library Only:** Zero external dependencies introduced (`urllib.request` and `json` only).
3. **Hermetic Test Isolation:** Tests using environment seams leave zero temp files or persistent state behind.
4. **Single-Use Enforcement:** The guard gate triggers exactly once per session when outdated; subsequent commands return `decision: "allow"`.
5. **Fail-Open Network Resilience:** Network timeout or connection errors never abort sessions or generate false positive outdated warnings.
