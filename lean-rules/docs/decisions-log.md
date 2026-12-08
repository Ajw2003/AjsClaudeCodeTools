# Decisions log

Append only. Source of the user's decisions: `docs/research/2026-12-08-lean-plugin-research.md`, sections F and F.1, and the coordinator's relayed instructions.

## 2026-12-08 - The user's decisions (Research gate)
- Mode: standard. Decided by: the user. Can be undone: yes.
1. Name `lean-rules`.
2. Folder `lean-rules/plugins/lean-rules/`.
3. Listed in this repo's marketplace (3a; no `renames`).
4. Unattended mode only when a prompt starts or ends with "run unattended"; lasts until that prompt's goal is done; skips the three approval stops; does not touch Claude Code permission prompts.
5. Git check: asks before force-push, branch delete, history rewrite; asks before deleting uncommitted files; blocks commits on `main`. No way around it, even in unattended mode.
6. Approval stops and decision log are written instructions only (no edit lock).
7. Keep "open source first", "every wait has a done-test and a deadline", "code follows the loaded standards". Drop "a plan over three steps becomes issues", "build for a human working alone", "find out what machine you are on", "never name a local path".
8. Docs: landing, roadmap (done-criteria, % per feature), one system doc per feature, learnings; decision log and change log in both modes; a handoff document updated to survive usage limits and allow another account to resume. 8b: a small end-of-reply hook reminds Claude to update the handoff.
9. Standard-mode approvals in chat: short plain summary, numbered options.
10. No plain-English copies of docs.
11. Rules file = the user's original prompt condensed, every rule kept, target 3,000 characters, injected at every session start; the user approves the exact text at the Documentation gate.
12. Coding standards kept as an on-demand skill.
13. Agents: research (Haiku), documentation (Sonnet), implementation (Sonnet), reviewer (Opus), plus `helper` (Haiku); each file sets a default; the user overrides in chat and the Manager passes `model`.
14. Visual check: smaller skill; phone and desktop, light and dark; reviewer judges; no automatic fix loop.
15. Test script outside the plugin folder, run in CI.

## 2026-12-08 - Plugin is for anyone, built in isolation
- Mode: standard. Decided by: the user (relayed by the coordinator). Can be undone: yes.
- Decision: no personal names or user-specific details anywhere under `lean-rules/`; refer to "the user". No mention of any other plugin or of comparisons; learnings are general facts. Docs are terse.
- Effect: the "switch off another plugin first" setup line was dropped; the landing doc says only "run one rules plugin at a time".

## Documentation agent proposals - need the user's approval

Each: Mode standard; Decided by: documentation agent proposal, needs the user's approval; Can be undone: yes.

- **D-DOC-1 Wording of the rules text.** The main agent is "the Manager", the user is "the user"; the loop's gates read "approval". Why: plugin is for anyone; fits 3,000 bytes.
- **D-DOC-2 Condensed rules.** "Check visually" points to the visual-check skill; "open source first" keeps only "paid comes last; each step down needs a reason" (full ladder: Q5). Why: size.
- **D-DOC-3 SessionStart matcher `startup|resume|clear|compact`.** `fork` left out (a fork already holds the rules). Alternative: no matcher (all sources).
- **D-DOC-4 git-guard command list.** Exactly the table in systems/git-guard.md. Includes `commit --amend`, `rebase`, `tag -d`, `stash drop`, `clean`, `checkout -- <path>`, `restore`, `find -delete`, `git rm -f`. Excludes soft/mixed `reset` (recoverable) and overwrites (`>`, `mv`). Why: covers "force-push, branch delete, history rewrite, uncommitted deletes" without asking on routine commands.
- **D-DOC-5 "Not committed" rule.** A delete target is safe only if `git ls-files` lists it and `git status --porcelain --ignored --untracked-files=all` shows nothing for it; patterns/variables and non-git paths always ask; missing paths are skipped. "Main" means a branch named exactly `main`; blocked commands are `commit`, `merge`, `cherry-pick`, `revert`, `am`. In `bypassPermissions`/`dontAsk` modes an ask becomes a deny.
- **D-DOC-6 Handoff reminder fires** only when an existing changed file is newer than `docs/handoff.md`, or commits exist after its last commit while it is unchanged, or it is missing and changes exist; silent when `stop_hook_active`; uses `additionalContext`, not `decision: block`.
- **D-DOC-7 Project doc paths.** `docs/landing.md`, `docs/roadmap.md`, `docs/systems/<feature>.md`, `docs/learnings.md`, `docs/decisions-log.md`, `docs/handoff.md`, `docs/research/`, `docs/reviews/`, `docs/visual/`; `CHANGELOG.md` at the project's top folder (existing one reused).
- **D-DOC-8 Coding-standards text.** Merged into one skill file; an editor-specific tooling section removed as a personal preference; internal cross-references rewritten.
- **D-DOC-9 plugin.json** has no `author` field.
- **D-DOC-10 Agent details.** Tool lists, output paths, report formats and the implementation agent's branch name `lean/<feature>` as in systems/agents.md.
- **D-DOC-11 Visual sizes.** Phone 390 x 844, desktop 1440 x 900; Playwright for web pages.
- **D-DOC-12 Hook timeouts.** 5 s for session start, prompt and stop hooks; 10 s plus `onFailure: block` for git-guard.
- **D-DOC-13 PowerShell coverage.** git-guard also covers the PowerShell tool (git and delete commands), since Windows sessions may use it.
