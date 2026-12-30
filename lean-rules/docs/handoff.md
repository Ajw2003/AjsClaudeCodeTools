# Handoff

Format: the nine sections in [systems/living-docs-skill.md](systems/living-docs-skill.md).

000. NEWEST (2026-12-30): review round 1 (FINAL: FAIL) fixed: parser negations and numbers, `<` messages ignored, scheduling gated, strict marker, resume asks, default work while waiting. Suite PASS (565). Next: reviewer round 2, live check, reinstall. Before: (2026-12-30, D-MODE-1 BUILT, 0.5.0, branch `ajsagent/inspiring-galileo-g8vb2k`): the session mode question replaces `unattended on/off` and the bypass phrase. Gate 13,662 bytes, rules 5,180, `unattended.sh` removed, Stop runs `loop-gate.sh end`. Suite RESULT: PASS (534); verify.py and verify_tools.py exit 0. Built by the Manager directly (the plugin was not loaded in the resumed session, so no agents). Not done: reviewer pass, live check in a real session, reinstall from this branch. Spec: systems/loop-enforcement.md "Change set 2026-12-30".
00. (2026-12-10, D-LOOP-14 BUILT): the gate (`loop-gate.sh` 10,997 bytes, limit 11,000), `agents/tester.md` (1,493 bytes), the rules text, `plugin.json` 0.3.0 and tests E185-E275 + A9 are built; limits approved: gate 11,000, plugin 16 files and 46,080 bytes, rules.md 3,600, tester.md 1,550. OPEN: the approved rules text (spec-rules-text.md) is 3,614 bytes in git, 14 over the 3,600 limit, so test R2 fails; the user must choose: raise R2 or shorten the text. No fallback for a missing `awk` is written in the spec; the gate leaves the command uncut-by-quote (old cut, as before D-LOOP-14) if `awk` fails for any reason except exit 3. Next: Reviewer round 3, live checks LC15-LC17. Not built here: nothing else.
00-old. (2026-12-10, D-LOOP-14, before the build): four approved changes to loop enforcement are specified, not built: git gap closed (E184 now denies), quote-aware cutting (fixes `sed -i 's/(a)/(b)/' src/a.cs` and `grep -n "a\|b" src/a.cs`), the Manager may not run project code and uses the new `lean-rules:tester` agent (Haiku; Read and Bash), size limits (gate 10,000 bytes, 16 files). Tests become E1-E275, live checks LC15-LC17. Waiting on the user (decisions-log.md D-LOOP-14): proposals P1-P12, Q1 (gate size: estimate about 10,830 vs the 10,000 limit) and Q2 (S5 byte cap 44,032 or 45,056). Next: the user answers; then the Implementation agent builds the gate, the tests (`lean-rules/tests/test_lean_rules.py`), `agents/tester.md` and the rules lines from `systems/loop-enforcement.md` and `systems/agents.md`, measures every size, then the Reviewer runs round 3. Not run by the Documentation agent: no shell was available, so no regular expression or `awk` text was tested.
0. NEWER WORK (2026-12-08, branch `ajsagent/bold-allen-ofz02k`): loop enforcement. Spec approved (helper refused at every stage); build plan approved; steps 1-2 (#691, #692) built: `scripts/loop-gate.sh` 8,984 bytes, hooks.json, rules sentence, version 0.2.0, tests E1-E141 (E55 and E138-E141 pass; step 5 built). Round-1 HIGH fixes built (gate 9,372 bytes; E142-E177 pass; E133 speed borderline). Next: Reviewer round 2 (#694); issues #690 to #694. Full pickup note: `docs/5-today/handoff-ajsagent-bold-allen-ofz02k.md` (decisions 1-5, next steps, what is unverified). Items 1-9 below describe the earlier build.
1. Last updated: 2026-12-08, build matches docs; live check 7 passes; 156 tests pass. Main merged in: git-guard never asks, it blocks and names a safe way (ac116993; main had 162 tests).
2. Goal: build `lean-rules` exactly to these docs.
3. Mode: standard. Awaiting approval of the Implementation step.
4. Done: plugin built under `lean-rules/plugins/lean-rules/` (14 files, 29,851 bytes); `lean-rules/tests/test_lean_rules.py` prints `RESULT: PASS (162 cases)`; marketplace entry and verify.yml step added; live checks 1-6 pass.
5. In progress: nothing.
6. Next step: re-run live check 3 in a scratch repo with only lean-rules loaded; then the reviewer gives Final Pass/Fail.
7. Waiting on the user: nothing (live check 7: option a chosen; departures 1-3 approved; see decisions-log.md).
8. Where things are: docs `lean-rules/docs/`; plugin `lean-rules/plugins/lean-rules/`; tests `lean-rules/tests/test_lean_rules.py`; CI `.github/workflows/verify.yml`; marketplace `.claude-plugin/marketplace.json`. Test command: `python lean-rules/tests/test_lean_rules.py`.
9. Watch out: not run: a green CI run; install from a clean machine; the interactive pop-up label (`-p` mode denies an ask); Windows. git-guard never asks now (every finding is a deny with a safe alternative); live check 3 expected a pop-up and must be rewritten to expect a deny. git-guard.sh is 10,248 of 10,500 bytes. `bash -c "cd x && git reset --hard"` is not caught (the closing quote stays on the last word).

## 2026-12-08 handoff (moved from docs/5-today/handoff-ajsagent-bold-allen-ofz02k.md, D-LOOP-15)

# Handoff: ajsagent/bold-allen-ofz02k

Updated 2026-12-08 because aj's account is near its usage limit; aj's other account picks this up.

## What the work is for
Make the lean-rules plugin (`lean-rules/plugins/lean-rules/`) enforce its Iteration Loop (Research, Documentation, Implementation, Review, each by its lean-rules agent, with aj's approval between) instead of relying on advice text the Manager can ignore. In a real session the Manager read game code itself instead of spawning the research agent.

## Where it stands
Research step done: `docs/research/lean-rules-loop-enforcement-2026-12-08.md`, fact-checked by the reviewer in `docs/research/lean-rules-loop-enforcement-2026-12-08-review.md` (5 of 7 claims verified, meta-file path wrong, 8 design holes, including the Manager reading or editing through Bash and writing the stage-state file itself). Only git-guard enforces anything today.

Live test done (`docs/research/lean-rules-agent-id-live-test-2026-12-08.md`, one run, CLI 2.1.339): main-thread PreToolUse payloads carry no `agent_id`, including Bash; subagent payloads carry `agent_id` and `agent_type`. Research is approved.

aj's design decisions (2026-12-08), final:
1. Reverse lean-rules decision 6 (`lean-rules/docs/decisions-log.md:12`, "written instructions only") with a dated entry.
2. The gate blocks the Manager from reading AND editing source code itself; docs and `.md` stay open.
3. A stage advances on a numbered pick answering the Manager's approval question, or a message that is exactly "approved".
4. A phrase aj types lets one blocked turn through (exact phrase not yet chosen).
5. The Manager may not spawn a general-purpose (non lean-rules) subagent to do stage work.

Documentation step done (2026-12-08, second account): `lean-rules/docs/systems/loop-enforcement.md` (420 lines), decision-6 reversal and proposals D-LOOP-1 to D-LOOP-10 in `lean-rules/docs/decisions-log.md`, Q1-Q7 in `lean-rules/docs/open-questions.md`, roadmap F11, changelog line. An earlier 301-line draft from the first account is in git history at `7676649`; the newer file replaced it in the merge.

## The next step
Design approved 2026-12-08: 1A 2A 3A 4A 5A 7A; Q6 own answer, `helper` refused at every stage (recorded in `lean-rules/docs/decisions-log.md`; spec updated). Issues #690 (parent), #691 build, #692 tests, #693 live checks, #694 review.
1. aj approves the build plan page `docs/plans/lean-rules-loop-enforcement-build.html` (reviewed, 8 of 9 findings applied; published as a private artifact titled "lean-rules loop enforcement: build plan") by typing "Build plan approved: lean-rules loop enforcement".
2. Spawn `lean-rules:implementation` for #691 and #692, then live checks (#693), then `lean-rules:reviewer` Final Pass/Fail (#694).

## What is unverified
Whether a nested `claude -p` run can issue `/clear` and `/compact` (live check 11), and whether `--settings` with house-rules switched off really stops house-rules hooks in the nested run. Nested and background subagents, other agent types, and `--agent` sessions were not live-tested. Why `--allowedTools "Read Agent"` let a read-only Bash call run. The marketplace name in the plugin meta file. Two handoff notes exist (this one and `lean-rules/docs/handoff.md`) because each plugin demands its own; an unresolved clash.

## Issue numbers
#690 (parent), #691, #692, #693, #694.
