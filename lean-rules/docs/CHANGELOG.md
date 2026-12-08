# Changelog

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
