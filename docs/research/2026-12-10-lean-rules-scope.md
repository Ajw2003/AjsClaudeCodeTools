# lean-rules source locations and scope-line assertions

Question: where are the source files of the "lean-rules" Claude Code plugin (SessionStart text starting "# lean-rules / You, the main agent, are the Manager"), is the source editable in this git repo, and which test or verify script asserts on the exact strings?

Terms: "SessionStart hook" = a command Claude Code runs at session start whose stdout is injected as context. "Cache" = the installed copy Claude Code keeps under /root/.claude/plugins. "Tracked" = the file is in git's index.

## How I searched
- `grep -rl "You, the main agent, are the Manager"` over /home/user/AjsClaudeCodeTools and /root/.claude/plugins: no hits. The literal text is written with a quoted word: `You, the main agent, are the "Manager".` (see below), so the search was re-run on that form.
- `grep -rn -i "exhaustive"` and `grep -rn "main agent"` over the repo (excluding .git), and `grep -rln` over /root/.claude.
- `diff -q` of repo files against the cache copy.
- `git ls-files lean-rules/plugins/lean-rules` and `git remote -v`.
- `grep` of lean-rules/tests, tools/ and .github/workflows for the phrases.
- No web search. No files other than this log were written.

## Findings

1. SessionStart rules text
- Source: `/home/user/AjsClaudeCodeTools/lean-rules/plugins/lean-rules/rules/rules.md:1-3` reads `# lean-rules`, blank, `You, the main agent, are the "Manager".` The header is printed by `cat` through the hook.
- Hook wiring: `/home/user/AjsClaudeCodeTools/lean-rules/plugins/lean-rules/hooks/hooks.json:1` (`SessionStart` runs `cat "${CLAUDE_PLUGIN_ROOT}/rules/rules.md"`).
- Research scope line: `/home/user/AjsClaudeCodeTools/lean-rules/plugins/lean-rules/rules/rules.md:27` reads exactly `- research: exhaustive, accurate; cites every source; writes the whole log to a file.`
- Cache copy: `/root/.claude/plugins/synced/7ba539b1-d7b7-4d8c-89b4-f06a4ea57bb3_c0c71e35-4b27-46b8-be18-bc0b08b98f49/lean-rules/rules/rules.md`. `diff -q` reports it identical to the repo file.

2. Research agent definition
- Source: `/home/user/AjsClaudeCodeTools/lean-rules/plugins/lean-rules/agents/research.md`. Identical to the cache copy (`diff -q`: same).
- Line 3 (description): `description: Research step of the Iteration Loop. Exhaustive, accurate research, every source cited; writes the full log to a file, reports to the Manager.`
- Line 8: `You are the Research agent. You find things out; you do not build or decide.`
- Line 10: `- Be exhaustive and accurate. Check each fact against the thing itself (file, command output, primary web page). Never answer from memory; if you must, label it "from memory, not checked".`
- Line 12: `- Write the whole log to ...docs/research/<YYYY-MM-DD>-<topic>.md ... Write no other file.`
- Line 13: `- Run commands only to read or measure. Never change project files, git or settings.`
- Copies of the same wording exist in `/home/user/AjsClaudeCodeTools/lean-rules/docs/spec-rules-text.md:36` and `/home/user/AjsClaudeCodeTools/lean-rules/docs/systems/agents.md:29,36`. These are docs, not the shipped source.

3. Editable in this repo or cache only
- Editable in this repo. `git ls-files` lists `lean-rules/plugins/lean-rules/rules/rules.md`, `agents/research.md`, `hooks/hooks.json` and `.claude-plugin/plugin.json` as tracked. Remote: `origin https://github.com/Ajw2003/AjsClaudeCodeTools`.
- The cache is outside the repo. `git check-ignore` returns `fatal: ... is outside repository`. Edits belong in the repo file, not the cache.
- Version in the cache: `plugin.json` says `"version": "0.3.0"`; `/root/.claude/plugins/synced/.../manifest.json` says `"version": "0003"` for lean-rules.

4. Verify or test assertions on these strings
- `/home/user/AjsClaudeCodeTools/lean-rules/tests/test_lean_rules.py:158-159` (R1): SessionStart output must equal `rules.md`.
- `/home/user/AjsClaudeCodeTools/lean-rules/tests/test_lean_rules.py:160` (R2): `rules.md <= 3700 bytes`.
- `/home/user/AjsClaudeCodeTools/lean-rules/tests/test_lean_rules.py:164-173`, list `PHRASES`, asserts these substrings of rules.md: line 166 `"Every agent returns to the Manager"`; line 170 `"All agents log their work, cite sources"` and `"writes the whole log to a file"`; line 172 `'are the "Manager"'`. Line 181 (R3) fails if any is missing.
- `/home/user/AjsClaudeCodeTools/lean-rules/tests/test_lean_rules.py:127-129`: expected file list includes `rules/rules.md` and `agents/research.md`.
- `/home/user/AjsClaudeCodeTools/lean-rules/tests/test_lean_rules.py:498-501`: research model `haiku` and tools `Read, Grep, Glob, Bash, WebFetch, WebSearch, Write`. Line 528 (A7) checks the agent body contains "Manager".
- The exact phrase `exhaustive` is not asserted in any test (grep of lean-rules/tests found no match).
- `/home/user/AjsClaudeCodeTools/lean-rules/tests/check_version_bump.py` and `/home/user/AjsClaudeCodeTools/tools/check_plugin_version_bump.py` mention lean-rules; I did not read them for string assertions.
- `/home/user/AjsClaudeCodeTools/tools/verify_tools.py` asserts only on house-rules paths (lines 466-534), not lean-rules.

## Could not check
- I did not run the lean-rules test suite; the line numbers above are from reading, not running.
- I did not read `lean-rules/tests/check_version_bump.py` or `tools/check_plugin_version_bump.py` in full.
- The cache `lean-rules/` folder has no `tests/`, so the test runs only from the repo.
- Path note: the requested log path was /tmp/claude-0/s/212169956526/scratchpad/research-scope.md. This log is at the repo path above instead, because the research agent rules say to write the log to docs/research/ and to write no other file.

## Open questions
- A. Keep this log at docs/research/2026-12-10-lean-rules-scope.md (suggested), or also copy it to the scratchpad path you asked for?
- B. Should the lean-rules test suite be run to confirm the assertions still pass against the current rules.md?
