# Changelog

## 2026-12-08 (loop enforcement approved)
- Changed: the user approved the loop-enforcement spec (Q1 to Q7); `helper` is refused at every stage (Q6). `systems/loop-enforcement.md` spawn rule 2, message HELPER and test E74 updated; `open-questions.md` has none open.

## 2026-12-08 (loop enforcement spec)
- Added: `systems/loop-enforcement.md` (F11): a hook gate that stops the Manager reading or editing source itself, enforces the loop order and the user's approvals, with a bypass phrase; roadmap F11 at 0%. Decision 6 reversed and proposals D-LOOP-1 to D-LOOP-10 in `decisions-log.md`; open questions in `open-questions.md`. Docs only; no code changed. `lean-rules/docs/`.

## 2026-12-08 (readme)
- Added: `lean-rules/README.md`: the three slash commands (`/lean-rules:coding-standards`, `/lean-rules:living-docs`, `/lean-rules:visual-check`), the five agents, the two trigger phrases, the hooks, modes, git-guard, install and status. Command list read from a real session; token costs from `claude plugin details`.

## 2026-12-08 (accepted as a safety net)
- Changed: the user accepted git-guard as a safety net with the listed gaps (Reviewer round 3 was Final Fail; findings fixed); install check from a local marketplace passes (0.1.0, 3 skills, 5 agents, 4 hooks). `lean-rules/docs/decisions-log.md`.

## 2026-12-08 (reviewer round 3)
- Fixed: a command after `if`, `then`, `do` or `else` is now checked (it ran silently before); an absolute-path delete after an unfollowable `cd` no longer asks. `git-guard.sh` 8,503 bytes (limit 8,600); tests G88 to G94; 156 cases pass. `lean-rules/plugins/lean-rules/scripts/git-guard.sh`, `lean-rules/docs/`.

## 2026-12-08 (reviewer round 2)
- Fixed: `cd` is followed only when its target is an existing folder and the line has no subshell, pipe or backtick; otherwise later relative deletes, overwrites and commits ask (CD-UNKNOWN). `git-guard.sh` 8,422 bytes (limit 8,600); tests G79 to G87; 149 cases pass. `lean-rules/plugins/lean-rules/scripts/git-guard.sh`, `lean-rules/docs/`.

## 2026-12-08 (reviewer model)
- Changed: the reviewer agent defaults to `sonnet` (was `opus`); Opus on request or when the Manager judges the review needs it; reviewer.md 1,170 bytes; decision 13 reversed in decisions-log.md. `lean-rules/plugins/lean-rules/agents/reviewer.md`, `lean-rules/docs/`.

## 2026-12-08 (reviewer round 1)
- Fixed: git-guard now asks for a quoted name with a space, follows a leading `cd`, and reads the last command in a quoted `sh -c` string; script 8,110 bytes (limit 8,400); tests G74 to G78, 140 cases pass. `lean-rules/plugins/lean-rules/scripts/git-guard.sh`, `lean-rules/docs/`.

## 2026-12-08 (review)
- Changed: F9 is 100 (CI green on 2df8bd2). Reviewer verdict Final Fail on git-guard gaps: quoted filename with a space, leading `cd`, `sh -c` with two commands; recorded in `learnings.md`. `lean-rules/docs/`.

## 2026-12-08 (live check 7 passes)
- Changed: live check 7 now passes; status lines in `systems/*.md` copy the roadmap; roadmap cites 135 cases. `lean-rules/docs/`.

## 2026-12-08 (live check 7)
- Changed: git-guard runs on every Bash/PowerShell call (no `if`; ~14 ms each) after live check 7 failed; departures 1–3 recorded; S3 now checks for no `if`; hooks.json budget 1,200 bytes, plugin budget 30,626. `lean-rules/docs/`.

## 2026-12-08 (build)
- Added: the lean-rules plugin (14 files, 36,148 bytes), `lean-rules/tests/test_lean_rules.py` (134 cases, all pass), the marketplace entry and the verify.yml step. Live check 7 failed (`Bash(*>*)` did not start git-guard for a plain redirect); not fixed, awaiting a decision. `lean-rules/plugins/lean-rules/`, `lean-rules/tests/`, `.claude-plugin/marketplace.json`, `.github/workflows/verify.yml`.

## 2026-12-08
- Added: full documentation for lean-rules before any build: landing, roadmap, ten system specs, rules text (2,995 bytes), learnings, decisions log, handoff, open questions. `lean-rules/docs/`.
- Changed: trimmed all docs for speed and token cost; shipped text of the agents and coding-standards skill tightened (rules kept). `lean-rules/docs/`.
- Changed: Documentation gate answers recorded (decisions-log.md); open questions cleared. git-guard now also asks before overwriting or moving onto an uncommitted file (redirects, `mv`, `cp`, `tee`, PowerShell writers), tests G49–G73, live check 7; budget 36,626 bytes. D-DOC-14 proposed. `lean-rules/docs/`.
