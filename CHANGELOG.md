# Changelog

What changed in this repo, newest first. Plain words first, exact detail after.

## Unreleased

video-launch (new plugin, version 0.1.0): a `launch-shorts-plan` skill that picks a clip for every day of a launch from a project's git history and builds an autism/ADHD-friendly plan page from one shared template, plus a tracker Sheet. The Plunderspell + Rock Skipping plan from 2026-12-19 is kept as the reference example. Detail: `video-launch/README.md`.

lean-rules loop enforcement (build plan reviewed): the reviewer's findings are applied (a step 4 card, stricter done-tests, how the live checks run) and the page is published for aj. Detail: `docs/plans/lean-rules-loop-enforcement-build.page.json`.

lean-rules loop enforcement (build plan written): a four-step build plan, one step per issue #691 to #694, waits on aj's approval. Detail: `docs/plans/lean-rules-loop-enforcement-build.html`.

lean-rules loop enforcement (design approved, not built): aj approved the spec with the `helper` agent refused at every stage; work tracked in issue #690. Detail: `lean-rules/docs/decisions-log.md`, `docs/6-decisions/Decisions.md`.

lean-rules loop enforcement (spec written, not built): the design for a hook gate that stops the main agent reading or editing code itself is written and waits on aj's answers. Detail: `lean-rules/docs/systems/loop-enforcement.md`, proposals D-LOOP-1 to D-LOOP-10 in `lean-rules/docs/decisions-log.md`, questions Q1 to Q7 in `lean-rules/docs/open-questions.md`, approval page `docs/plans/lean-rules-loop-enforcement.html`.

lean-rules loop enforcement (research only, no code yet): research, a reviewer fact-check and a live test show a hook can tell the main agent from a helper agent (`docs/research/lean-rules-*-2026-12-08*.md`); aj's five design decisions and the next steps are in `docs/5-today/handoff-ajsagent-bold-allen-ofz02k.md`.

lean-rules (pull request 689): added `lean-rules/README.md` listing every slash command (three, all skills), the five agents, the trigger phrases and how to use each.

lean-rules (pull request 689): aj accepted git-guard as a safety net with its listed gaps and asked for lean-rules to replace house-rules on their machine; decision logged in `lean-rules/docs/decisions-log.md`. No code changed.

lean-rules (pull request 689): git-guard now checks commands after `if`, `then`, `do` and `else` (a force-push inside a loop used to run silently); 156 tests pass.

lean-rules (pull request 689): git-guard follows `cd` only when it is sure of the folder and asks otherwise (a subshell, `||`, `popd`, a quoted or `~` folder no longer leaves later deletes silent); 149 tests pass.

lean-rules (pull request 689): the reviewer agent now defaults to Sonnet instead of Opus to cut cost; Opus on request or when the review needs it (decision 13 reversed in `lean-rules/docs/decisions-log.md`).

lean-rules (pull request 689): git-guard now asks about a quoted filename with a space, follows a leading `cd` (so a commit on `main` after `cd` is blocked) and reads the last command in a quoted `sh -c` string; script 8,110 bytes, 140 tests pass.

lean-rules (pull request 689): the Reviewer failed git-guard on three silent gaps (quoted filename with a space, leading `cd`, two commands in `sh -c`), recorded in `lean-rules/docs/learnings.md`; a decision page for aj is `docs/plans/2026-12-08-git-guard-gaps-decision.html`. No plugin code changed.

Plugin version 2.97.1 (pull request 689): the lean-rules pull request changes files under `docs/`, which CI counts as plugin-relevant, so the house-rules plugin gets a patch bump. No house-rules behaviour changed.

Plugin hardening lane C (#684): `handover` now writes a hook-log line when a shell fence holds a `<placeholder>` outside heredocs (`placeholder_check`; `AjsAgent/<topic>` skipped); record only. Plugin hardening lane C (#681): a `git commit` that adds a new name to a package manifest is refused once unless the feature ledger has a decide row naming the free options weighed (`_dependency_guard`). Both rules left `unenforced` in `rules/checks.json`.

Plugin hardening lane C (#680): full verification found three regressions in the new checks and fixed them: the docs-read check (#682) now logs and lets the other edit gates run when the payload has no session id or transcript (it had answered and skipped them, failing 22 design-loop cases), the error handlers of checks 1 to 3 now say so on stderr, and the evidence rule keeps its pinned word "only" (#686).

Plugin version 2.97.0 (pull request 687): plugin hardening lanes A, B and C change plugin files, and CI refuses a plugin-file change with no bump. The two switch-scopes cases that pinned 2.96.0 now require at least 2.96.0.

Plugin hardening lane C (#680): the handoff note and Today now record that all six build steps are merged and the full verification passes, with the Finish steps (QA page, acceptance stamp) and aj's two choices (fifth trim cut, pull request) still open.

Plugin hardening lane C (#686): four rule-text trims, every rule kept. Show, don't tell 198, Write it so nothing is left to guess 154, the standards copy 333, Evidence and Commit 48 characters; session start measured 14,325 to 13,592 (inject 8,878, showrule 3,540, standards 1,174). One pinned phrase in `checks/core.py` follows the text ("my suggestion marked").
Plugin hardening lane C (#682): `commitgate` now blocks the first source Edit or Write of a session once when the repo has a `docs/` folder and the whole transcript holds no Read-tool call of a docs file; it names `docs/1-landing/README.md`, skips subagent edits, and the rule moved out of `unenforced` in `rules/checks.json`. Two new `delegation` verify cases.
Plugin hardening lane C (#683): rule-enforcement check 3 is built: when a notification, hook or task result opened the turn and the reply names no cause (notification, prompted, background task, or the task name), the end-of-reply hook writes a line to the hook log; it never blocks and stays quiet on a turn a person opened. Registered in `rules/checks.json`; three `verify.py` core cases.

Plugin hardening lane C (#680): logged aj's design approval for rule enforcement and trim (1A 2A 3A) in `docs/6-decisions/Decisions.md`; the build plan still waits for aj's approval.

Plugin hardening lane C (#680): aj approved the enforce-and-trim design (1A 2A 3A), so the Plan stage now has its systems doc (`docs/4-systems/rule-enforcement.md`), issues #680 to #686 and a six-step build plan page (`docs/plans/2026-12-06-plugin-hardening-lane-c-enforce-and-trim-build-plan.html`). No check code is written until aj approves the plan.

Plugin hardening lane C (#676): published the proposal page for enforcing the unenforced rules (`docs/plans/2026-12-06-plugin-hardening-lane-c-enforce-and-trim.html`): four new checks, waits reclassified as watched, build-alone left as text, and a measured trim loop; the rule text now measures 14,177 characters as the hooks send it. Added the "unless it is a constant I measured" sentence to the standards rule (finding 18 of the review) and an acceptance driver at `docs/qa/plugin-hardening-lane-c-rule-text/drive.py`. Nothing for the checks is built until aj approves.

Plugin hardening lane C (#677, #678): applied the 21 rule-review findings and the five trims to the session-start rule text. The Shim and Reported update rules are now sentences in the Evidence rule; the credit, commit, destructive, issues, docs and delegation rules say what the code does; the standards copy lost Naming and Comments. Measured size: 14,093 characters (inject 8,694, showrule 3,892, standards 1,507), down from 15,666, so the aim of 11,000 is missed by about 3,100. `verify.py` parts core, docs, writing and delegation pass.

Plugin hardening lane C (#676): published a rule-by-rule review of the rule text (`docs/plans/2026-12-06-plugin-hardening-lane-c-rules-review.html`): 21 findings (7 contradictions, 9 ambiguous, 1 duplicate, 2 excess, 1 gap, 1 note). No rule text changed.

Plugin hardening lane C (#676): published the second cut list (`docs/plans/2026-12-06-plugin-hardening-lane-c-second-cut-list.html`): five trims, about 4,070 characters, reaching about 11,600. Nothing is cut until aj approves.

Plugin hardening lane C (#676): all seven `verify.py` parts pass on `AjsAgent/hardening-rules` (core, safe_git, design_loop, writing, delegation, docs, make_page); the handoff note records this.

Plugin hardening lane C (#676), aj approved the cut list with 1A: rule text now matches the code (approval phrases, report-once page rule, up to two subagents, writing check scope, silent-by-design checks); `rules/checks.json` maps every rule and drops its stale key; the output style's history moved to `docs/4-systems/handover-output-style.md`; the coding-philosophy copy lost three sections; `docstiers` is silent in repos owned by someone else; a stopped subagent frees its place even with helpers off; scout and editor get a short note; autosave is quiet when it saves nothing; new `docs/4-systems/production-profile.md`. Session-start rule text is 15,666 characters (measured), not the 10,400 proposed: see `docs/qa/plugin-hardening/lane-c-requests.md` and the Today entry.

Plugin hardening lane C (#676): published the keep, change and drop list for the session-start rule text (`docs/plans/2026-12-06-plugin-hardening-lane-c-rules-cut-list.html`, source `docs/plans/lane-c/rules-cut-list.json`). Measured 18,581 characters; proposed 10,400. No rule text is cut until aj approves the list.
Plugin hardening lane A (#674): the guards act on what a command does. git's own pre-commit and pre-push hooks are written at session start in aj's repos and refuse a commit on the default branch, a push to it, a force push and a branch delete on every route (alias, script, GUI), only for Claude Code (`CLAUDECODE`), letting autosave's `refs/house-rules/saves/` through. The guard refuses `--no-verify`, `core.hooksPath`, `commit-tree`/`update-ref` and `pull` without `--ff-only` on the default branch, `-fu`/`+` force pushes, `gh pr merge`, `gh repo delete`, `gh api` DELETE and ref writes to `main`, inline Python deletes, `xargs rm`, `shred`, `rsync --delete`, `dd`, `/dev/null` moves and copies, `reflog delete`, `gc --prune=now`, and a `>` redirect over a changed tracked file; it reads a tab, `\rm` and a quoted command word as the plain word, and returns no `allow`. Untracked build output may be removed. The full-rewrite guard trusts only files this session's Write created. Local paths in pull request and issue text are refused from `gh` and the GitHub tools, which now also guard `merge_pull_request` and `delete_file`. Claude credit is read from message files, `$(cat ...)`, `merge`/`tag` and `gh api .../git/commits`, only in aj's repos. Waits: the limit stays 60 seconds (the raise to 600 was reverted at aj's request), a lone `&` is refused, long runners match only as the command, and `HOUSE_RULES_WAITS=off` lifts the foreground checks too. The handoff check blocks only where `docs/5-today/` and a remote exist. Lane A is marked `needs review`: an issue close the issue guard approved keeps its `allow` (K14), and two `checks/design_loop.py` cases were updated to the new guard (D3); full `verify.py` passes 1905 of 1905.
- Plugin hardening, lane B (issue #675): the end-of-reply checks and the edit lock now act on what happened, not on words. The roadblock judge no longer runs on every reply; "tool X is installed" and "I couldn't reproduce it" pass; a success claim needs a command run after the last edit, or output that really appears in a tool result ("pass", "resolved" and "done" now count as claims); the edit lock is opt-in per repo; "skip design" lasts the turn; shell writes of source are refused; a closing word is refused on every `gh` writer; a `needs review` label the agent set itself does not allow a close; the changelog check needs an Unreleased heading. Detail: `core.py` (`_turn_has_proof`, `_judge_step`, `_ROADBLOCK_RE`, `_CLAIM_WORD_RE`) and `design_loop.py` (`_loop_gate`, `_script_write_targets`, `_GH_WRITER_RE`, `_close_by_labels`, `_has_unreleased`); choices KB1 to KB7 in `docs/qa/plugin-hardening/ledger.md` (renamed from K1 to K7 at the merge, which clashed with lane A's K1 to K14).
- Lane B is merged into lane A's branch `AjsAgent/hardening-guards` and its three requests are applied: the GitHub tools `create_pull_request` and `update_pull_request` refuse a closing word in the body (`_github_tool_refusal`, with a `verify.py` case), and the test reply in `checks/common.py` now says "finished and pushed" so the stand-in replacement in `checks/design_loop.py` is gone. `verify.py` and `tools/verify_tools.py` results are in `docs/5-today/Today.md`.

With aj's approval ("remove it yes"), this session's wrongly recorded step list (switch-scopes steps under "plugin hardening", D1) is removed from the loop stage file; its outside copy under `~/.claude/house-rules-steps/` is renamed `.removed`. Stage and feature are unchanged (Build, plugin hardening).

Noted for lane B (#675): approving a build plan records the steps of the newest build-plan `.page.json` in `docs/plans/`, whichever feature it belongs to (`_record_steps_for`, `design_loop.py:1950-1962`). The hand-written hardening page has no `.page.json`, so this session got the switch-scopes plan's eight steps under "plugin hardening", and the stop check blocks on them. Logged as D1 in `docs/qa/plugin-hardening/ledger.md`. Also seen: the loop-file guard refused a `ledger_note.py` call because its `--undo` text named the loop file.

Noted for lane B (#675): the end-of-reply changelog check counts only files changed with the Edit and Write tools (`_check_changelog`, `design_loop.py:3467-3482`), so a changelog line added from the shell is not seen and the reply is blocked anyway; this happened on the commit before this one.

Plugin hardening design approved ("Design approved: plugin hardening"): parent issue #673 and lane issues #674 (guards), #675 (end-of-reply checks and the edit lock) and #676 (rule text and cost); systems doc `docs/4-systems/plugin-hardening.md`; a dated Decisions entry; `.gitattributes` merges `CHANGELOG.md` and `docs/5-today/Today.md` with git's union driver so the three lane branches do not conflict there. The plan page now carries the issue numbers in its prompts. Waiting on "Build plan approved: plugin hardening".

Plugin hardening plan v2 passed its second review round (10 findings applied: autosave refs let through the new pre-push hook, a keep/change/drop list for aj before any rule text is cut, now-refused and now-allowed test cases per lane, full script paths in the prompts). Stamped open risks after 2 rounds and published; waiting on "Build plan approved: plugin hardening".

Enforcement review done, build plan drafted (nothing built): `docs/plans/2026-12-06-plugin-hardening-plan-v2.html` splits the fixes into three lanes for three accounts (v1 reviewed with 18 findings and parked). Reviewers 1, 2 and 4 found 56 problems across the plugin's rules and guards, the serious ones re-run and confirmed, in `docs/qa/review-ajsclaudecodetools-2026-12-06/report.md`. Most come from guards that match command text, so other spellings slip through (`git push -fu`, a git alias, Python `os.remove`) and harmless commands are refused; scope decisions K1 and K2 are in `docs/qa/enforcement-review/ledger.md`.

Proposal only (nothing built): `docs/plans/2026-12-06-no-guessing-proposal.html` proposes that the evidence rule cover what I do as well as what I say, that every refusal name the file and line of its check, and that a third refusal from the same check in one turn wait until that file is read. It waits on aj's pick of option 1, 2 or 3.
Open source first is now enforced at commit (#681, part of #680): the guard refuses a `git commit` once per session when the staged diff adds a new name to a package manifest and the feature ledger has no `decide` row mentioning free, open source, paid or licence; a version bump passes, and with no design-loop feature it logs "could not tell" and allows. The refusal says how to add the note with `ledger_note.py decide`. `rules/checks.json` maps the rule to `guard`.

Switch scopes is built (plugin stays 2.96.0, #668 to #672). The design loop and unattended mode now take one fixed phrase per scope: this turn, this session, this folder, this repo, everywhere; the narrowest saved scope wins. New saved files: a session file and a folder file; the write guard refuses both. A bare phrase saves nothing and lists the phrases, a scope word after the other switches gets a note, and the edit-lock refusal names `design loop off this turn`. One difference from the approved design: `unattended on <scope>` saves the value on instead of deleting the key (logged as deviation D1 in `docs/qa/switch-scopes/ledger.md`). Step checks passed; the full `verify.py` passed 1817 checks on the final docs tree. Docs: `speed-switches.md`, `design-loop.md`, `per-task-design-loop.md`, `commands/mode.md`.

Switch scopes, Plan stage finished: the build plan page `docs/plans/2026-12-02-switch-scopes-plan.html` (four steps, reviewed once, 15 findings applied, stamped open risks) is published as a private artifact, the parent issue #668 and steps #669 to #672 exist, and `docs/6-decisions/Decisions.md` records the approval and the reversal of the 2026-11-30 message-only choice. No source code is changed; waiting on "Build plan approved: switch scopes".

Switch scopes is approved (picks 1A 2A 3A 4B 5A 6A 7A): one fixed phrase per scope for the design loop and unattended mode. The approved design is `docs/4-systems/switch-scopes.md`; the plan, issues and build follow in a new session on this branch. Nothing is built yet.

The scopes proposal page was reviewed (19 findings) and rewritten as `docs/plans/2026-12-02-switch-scopes-v2.html`: it now states the reversal of the 2026-11-30 session choice, keeps the question and quote filters, defines folder and undo, and adds picks for unattended mode and the other switches (seven picks in all). The first draft is parked under `_to_delete/scopes-proposal-v1/`. Nothing is built.

Proposal only (nothing built): `docs/plans/2026-12-02-switch-scopes.html` proposes one fixed phrase per scope for turning the design loop off (this turn, this session, this folder, this repo, everywhere), so no two can be mixed up, with a bare "design loop off" that changes nothing and lists the phrases. It waits on aj's five picks.

Merged `main` into the per-task design loop off branch so pull request 663 can run CI: it conflicted in `CHANGELOG.md`, the plugin version and the stage file. Kept this branch's stage file and version 2.96.0 (main is 2.95.1), and re-added main's three autosave changelog lines. One sample link in `docs/qa/autosave-cloud-only/c6-verify-safe_git.txt` was replaced with words because the no-published-links check refuses a claude.ai artifact link in a commit.

Per-task design loop off is in QA: pull request 663 is open, issues #656 to #661 say `needs review`, and the QA page is `docs/plans/2026-12-01-per-task-design-loop-qa.html`. Waiting on aj's "QA passed" or "QA failed".

Per-task design loop off is built, accepted and ready for QA (plugin 2.96.0, #656 to #661). Adding "design loop off" inside a task message turns the loop off for that message only; the next real message turns it back on. Acceptance round 1 found that the other two prompt hooks of the same message deleted the marker; the marker now records its own prompt and the bug is fixed. The QA page is `docs/plans/2026-12-01-per-task-design-loop-qa.html`.

Per-task design loop off, step 5 of 5 (#661): docs, command text and the version bump; ships as plugin version 2.96.0.

Per-task design loop off, step 1 of 5 (#657): the one-message marker is built. A small file named for the session is read as one more switch layer (`_mode_typed` now takes the payload), and aj's next real prompt deletes it before the switches are applied, so the loop is on for that message. A helper's task prompt and a relayed message do not clear it. Five new `per-task marker` cases pass; core and design_loop together pass 848 checks. Not seen live: that a helper's tool calls carry the same session id (logged as K1 in the ledger).

Per-task design loop off, step 1 of 5 (#657): the hook can now remember a one-message off in a small file named for the session, and aj's next own prompt clears it before the switches are applied. Nothing writes the file yet (step 2). `core.py` `_once_path`, `_once_read`, `once_clear`; `_mode_typed` now takes the payload; `hook.py` calls `once_clear` before `apply_switches`; four `per-task marker` cases in `checks/core.py`.

Per-task design loop off is approved (picks 1A 2A 3A) and now has a systems doc, a five-step build plan page and issues #656 to #661; no code is changed yet. A review of the plan found 13 problems, all applied: the marker must be cleared before the switches are applied (or the loop stays off for the clearing message), one lock refusal string in `design_loop.py` is edited, and each step check also re-runs the existing core and design_loop cases. The plan waits on aj's "Build plan approved: per-task design loop off".

Pages now open in the desktop app: in a cloud session the rule says to publish each page as a private artifact and link it, instead of only sending the HTML file, which the desktop app showed as raw code or a download (aj's 2026-10-19 round 5 answer 1C, never applied until now). Rule text, docs and the line `make_page.py build` prints changed; the end-of-turn send reminder in `design_loop.py` still says "file-send tool".

Per-task design loop off, proposal only (nothing built): a page at `docs/plans/2026-11-30-per-task-design-loop.html` proposes turning the design loop off for one message by adding "design loop off" to a task message, with it back on at the next message. It reuses the existing switch layers in `core.py`; three picks wait on aj.

Quiet unattended mode, fifth fix (#634): in a fresh repo there is no stage file until a reviewer's verdict is stored, so the launcher read a run waiting on its first reviewer as finished. `ledger_note.py steps-status` now counts a feature as open (Design) when a QA ledger exists under `docs/qa/` even with no stage file. Tools suite 73 checks pass. Trial 4 was killed by a restart and is resumed by id.

Quiet unattended mode, fourth QA fix round (#634): the third trial got round the shell-write refusal with `cd controller && python3 - <<EOF`, because my own exemption for a `cd` let it through. The lock now follows a leading `cd DIR &&` (also after `export` lines), so the target path means what the shell means; a second `cd` still only reports. `tools/overnight.sh` takes `HOUSE_RULES_OVERNIGHT_RESUME=<session id>` to continue a run that a container restart killed. design_loop 562 and tools 72 checks pass. A fourth, clean trial is running.

Quiet unattended mode, third QA fix round (#634): `overnight.sh` keeps resuming a run whose feature is still in Design or Plan with no step list (`ledger_note.py steps-status` prints OPEN 2 or OPEN 1 there); `finish_checks.py` ignores plan-page pictures under `docs/plans/` and falls back to the local `main` when there is no `origin/main`; the shell-write refusal skips a command that does a `cd` or writes into `.git/`. Cases added to the design_loop and tools suites. A third trial is running.

Quiet unattended mode, second QA failure (#634): the second Canada trial showed the design loop was on yet never ran, because the agent wrote every source file from the shell and the design lock only reported shell writes (#309). With nobody present, a shell write of a source file the hook can name is now refused in Design and Plan, and the refusal (and the Edit refusal) tells the agent to run the loop itself: build a design page, have a reviewer judge it, and the hook moves the stage. Writes whose file cannot be named, and docs, stay open. Two cases added to the design_loop suite.

Quiet unattended mode, QA failed on the Canada trial (#634): a headless run on a copy of the Canada party controller built and reviewed the power meter but failed three finish checks. Cause 1: the shell carried HOUSE_RULES_LOOP=off, so the design loop never started and there was no stage file or step list; `tools/overnight.sh` now turns a leftover `off` back on and says so. Cause 2: the pictures check looked only in `docs/qa/<feature>/shots/` while the visual-loop skill writes `round-N/`; `finish_checks.py pictures` now accepts both. One case added to each suite (design_loop, tools 70); a second trial is running with the loop on.

Quiet unattended mode trial on a real project (#634): the Canada party repo is attached for the trial; a throwaway copy of its `controller/` folder (no remote, `gh` stubbed to fail) runs an unattended build of a throw-power meter through `tools/overnight.sh`; no plugin code changed.

Quiet unattended mode re-stamped after the CI fix (#634): the acceptance stamp was stale because the CI and wording fixes changed source after round 3, so the full suites were re-run (seven parts and the tools suite exit 0), the real `finish_checks.py qa` now exits 0, and the QA page was rebuilt with the shorter unverified list.

Quiet unattended mode, CI and the unverified list (#634): the failing CI checks (core 184 and 188) ran the stop hook inside this repo, whose committed loop state adds a QA-page block, so they now run in a clean fixture project; a bypass guard refusal no longer names the unattended switch and a subagent refusal no longer says Approve to let it run (new test); live runs 7 to 9 check a ninth consecutive stop block at cap 1000 (holds, about 18), that the cheap model logs its choices (it does), and the not-clean-verdict case of self-approval; the stop-failure payload was checked against the official documentation.

Quiet unattended mode QA page sent (#634): `docs/plans/2026-11-25-quiet-unattended-mode-qa.html`, built with `make_page.py` from `docs/plans/2026-11-25-quiet-unattended-mode-qa.page.json`; no plugin code changed.

Quiet unattended mode is in QA (#634): every issue from #634 to #649 is now `needs review` and pull request 650 is open with `Refs #634`; nothing in the plugin changed.

Quiet unattended mode is ready for QA (#634): the acceptance run is stamped (12 of 12, round 3), all seven verify parts and the tools suite pass on the final code, and the QA page is `docs/plans/2026-11-25-quiet-unattended-mode-qa.html`.

Quiet unattended mode: the final suite run is in progress on the last code change (#644); the live-run write-up now records the two things the round 3 reviewer found in run 6 (a double launch and the final pass reopening steps).

Quiet unattended mode passes acceptance round 3 with all twelve criteria (#644); the tree fingerprint now ignores `docs/page-style.json` (a live run showed the final pass reopening every step by writing it), with a delegation case, and the QA page content is drafted. The full suites are re-running on that last change before the stamp.

Quiet unattended mode acceptance round 3 is running (#644): a reviewer is re-judging all twelve criteria after the choices check and live run 6; nothing in the plugin changed since the last entry.

Live run 6 proved the choices check (#644): with a neutral prompt, a sonnet run was sent back once at the end and logged its header colour and wording as K1 and K2; the seven verify parts and the tools suite pass on the new code. Round 3 of acceptance is open.

Unattended and bypass runs now get one reminder to log their choices (#644): live run 5 showed a model picks a header colour and logs nothing, so a stop with every step closed and no logged choice is sent back once to run `ledger_note.py decide` or reply "No choices made.". Criterion C8 is back to its original wording and deviation D4 is reversed.

Quiet unattended mode acceptance round 2 result (#644): 11 of 12 criteria pass; C8 (the agent decides and logs a look choice) failed because the earlier live run's prompt said to decide and log. A fifth live run with a neutral prompt (a header colour of the agent's choice, no mention of deciding or logging) is running to settle it; the reviewer's evidence is in `docs/qa/quiet-unattended-mode/evidence/round2-*`.

Quiet unattended mode acceptance round 2 is open (#644): the full suites pass on the round-1 fixes (seven parts exit 0, tools 69 of 69 after two tests were updated for the new stuck-step message in `steps-status` and `tools/overnight.sh`), and a reviewer is re-judging all twelve criteria into `docs/qa/quiet-unattended-mode/round-2.md`.

Quiet unattended mode acceptance round 1 failed six of twelve criteria, and the fixes are in (#644): old wait-or-ask lines in three rule files are rewritten and guarded by a new check, a refusal with nobody present no longer carries the approve prompt or a waiting-list entry, `deviate --step-action replace` refuses a Finish step named by id, the overnight loop now says when steps are stuck or no list exists, one missing Decisions pointer is added, and criterion C8 is narrowed to a capable model (deviation D4). Tests added for each; round 2 follows the suites.

Quiet unattended mode acceptance started (#644): the twelve acceptance criteria and the live-run write-up are saved in `docs/qa/quiet-unattended-mode/`, and a reviewer is judging them; the QA page and pull request follow.

Quiet unattended mode live runs (#644): four real headless runs of `tools/overnight.sh` found and fixed three bugs the suites had missed (step results not recorded when the check is called through a shell variable, the stuck rule defeated by the autosave commit, and the agent having no path to `ledger_note.py decide`); evidence is saved in `docs/qa/quiet-unattended-mode/`.

Plugin version 2.95.0, quiet unattended mode (#634) steps 8 to 11 and 14 merged: a hook can approve a stage when nobody is present, only on a stored clean reviewer verdict and recorded apart from aj's approvals (#641); `tools/overnight.sh` resumes by session id, waits out rate limits through a new `stopfailure` hook, backs off after crashes, stops at 24 hours of work or 5 restarts with no step closed and runs one final QA pass (#642, #648, #649); twelve earlier decisions are reversed with dated entries and the systems docs are updated (#645).

Quiet unattended mode step 7 merged (#640): a stop check runs on every stop, even with no reply text, and blocks while a step in the guarded list is open, names the next step and its check commands, marks a step stuck after three blocks with no progress, lets a `QUESTION FOR YOU:` line through only when aj is present, and the judge blocks once per step set; NEEDS YOU text no longer exempts a session that has a step list.

Quiet unattended mode build status (#634): nine of fifteen steps are merged and verified (#638, #636, #637, #639, #646, #647, #643, #635 and the fixes the suites caught); builders for the stop check (#640) and self-approval (#641) are running.

Quiet unattended mode steps 6 and 13 merged (#647, #635): every step list ends with four required `Finish:` steps (docs, pictures, tests, QA page) checked by `finish_checks.py`, Build moves to QA from the step list when nobody is present and a pull request is denied while a step is open; the rule files now say to decide and log with `ledger_note.py decide` and ask only about look or function. The cap on `rules/show-dont-tell.md` is raised from 3307 to 3600 characters for that policy.

Quiet unattended mode build progress (#634): the QA decision count now says when it cannot read a ledger (fix after the suite caught a silent handler), and a suite re-run covering steps 3, 4, 5, 12 and 13 is in progress with step 6 (#647) still being built.

Quiet unattended mode steps 3, 4, 5, 12 and 13 merged (#637, #639, #646, #643, #635): unattended keeps the design loop and handover on and skips the holds nobody can clear; a guarded step list with a check per build-plan step; `ledger_note.py check --start/--poll` with results recorded by a hook and staleness by fingerprint; decisions and guard refusals go to the ledger, the QA reply counts the decisions, and credit lines in pull requests are denied; the rule lines that told the agent to ask or wait are rewritten.

Quiet unattended mode step 2 (#636) merged: one `nobody_present` test (unattended or bypass) replaces the separate ones, permission prompts are denied at once when nobody is present, a plan-exit prompt is allowed, the pause-goal tool is denied, and agent writes to the typed-switch file or HOUSE_RULES_ settings keys are refused; bypass now relaxes the whole-file write, credit and big-file refusals like unattended.

Quiet unattended mode step 1 (#638) merged: `ledger_note.py decide` records a choice, `park` now needs a hard-stop category and the command tried, choice rows come first on the QA page, and a branch name with a slash gives one ledger folder; its suites were still being run when this line was written.

Started building quiet unattended mode (#634): aj approved the build plan, the Decisions.md entry is added, and builders began on steps #638 and #636; no step is merged yet.

Sent the stamped fifteen-step build plan page for quiet unattended mode to aj for approval (`docs/plans/2026-11-25-quiet-unattended-mode-plan.html`, issues #634 to #649); no code changed.

Quiet unattended mode plan, second review round applied: checks run as start and poll calls so they obey the 60-second wait guard, the speed-first feature is kept under features, and the issues and build plan page were brought in line; no code changed (#634).

Quiet unattended mode planning notes refreshed: the fifteen-step build plan page is sent to aj for review; a second plan-mode review round is running, and no code has changed (#634).

Planned, not built: quiet unattended mode, where a run with nobody present decides for itself, logs every decision, works a guarded step list ending in tests, docs, pictures and a QA page, and cannot stop part-way. Added the systems doc `docs/4-systems/quiet-unattended-mode.md`, the approved design page, the build plan page `docs/plans/2026-11-25-quiet-unattended-mode-plan.html`, and issues #634 to #649 (fifteen steps, after a plan review reordered and split them).

Plugin version 2.94.7: the speed-first change touches hook files, so CI requires a version bump; installed copies pick up the faster one-process-per-phase hooks on their next plugin update (#633).

Fixed the `verify_tools.py` check for `time_hooks.py --quick`: after step 3 there are 4 timing lines (a pre and a post line for Write and Bash), not 6, so it now expects at least 4 (CI on #633 failed on this).

Speed first continued: merged the speed-first branch (step 3) into ccr-3849bb3b-c267ho, re-measured old against new in `docs/qa/speed-first/results.md`, and added the handoff note `docs/5-today/handoff-ccr-3849bb3b-c267ho.md`; steps 2 (#627) and 6 (#631) remain.

Speed step 5, append-only hook log (#630): `_log_line` appends one line and trims to the newest 500 lines only once the log passes 128 KB, so a log line costs 0.011 ms instead of 0.384 ms; measured results for steps 3, 4 and 5 are in `docs/qa/speed-first/results.md` (Write hooks 649 to 145 ms, Bash 458 to 163 ms).

Review models per mode: plan back on Opus, code now runs Opus then Sonnet and merges the findings, codebase, image and style stay on Sonnet; "override typed at spawn" now reads "model set at spawn"; Decisions entry and doc rows brought up to date (plugin 2.94.6).

Speed step 3, one hook process per tool phase (#628): new `pretool` and `posttool` events in `hook.py` run the checks that fit the tool in one process each, and `hooks.json` calls them once per phase, so a Write starts 4 processes instead of 18 and a Bash call 4 instead of 12. Measured with `tools/time_hooks.py --quick` on this PC: Write about 420 ms against 930 ms, Bash about 160 ms against 540 ms. A crash in `guard` or `guardwrite` still blocks; a crash in any other check is reported and the rest run. All seven verify parts pass. Refs #625.

Verify result recorded for the review Sonnet default: docs part green, 33 failures elsewhere not yet compared with main (no code change).

Review override check updated: a code review now expects `model: sonnet` by default (verify.py docs part).

Speed step 1, timing script (#626): `tools/time_hooks.py` replays the real Write and Bash hook calls in a throwaway repo and prints milliseconds per call (`--quick`, `--save`, `--compare`); the saved baseline in `docs/qa/speed-first/baseline.json` has a Write call at about 1,020 ms over 18 processes and a Bash call at about 880 ms over 12, and 7 label reads at about 1,100 ms. Five `verify.py` parts took over the 55 second limit and have no number yet. Check 56 in `tools/verify_tools.py` covers the script. Refs #625.

Handoff note for speed first updated with the review command Sonnet default (no code change).

Review command now runs plan, code, codebase, image and style reviews on Sonnet by default (page and diff stay on Opus; a typed `--model` still wins), finishing the reviewer model review's recommendation without a second agent file; plugin 2.94.5.

Speed first build plan, review round 2 (no code): five wording and picture fixes applied (step 4 titled profile-then-fix, step 6 runs last and bumps the version, acceptance counts four design choices); the page is stamped open-risks after two rounds. Refs #625.

Speed first build plan fixed after page review round 1 (no code): step 4 now says the 5 label reads already run in a thread pool (`design_loop.py:826`) and starts by profiling, step 3 names its failure rules and 10 second limit, steps 5 and 6 gained timing and check-list done-tests, and issue #629 matches. Refs #625.

Speed first design and build plan (no code yet): docs/4-systems/hook-speed.md, the proposal and build plan pages in docs/plans/, and issues #625 to #631 for six measured steps that cut hook time per tool call and speed up the test suite. Refs #625.

Verdict hook knows about overrides, plus reviewer findings 4 to 8, plugin 2.94.4: the model typed with `--model` is now stored on the launch's record by `agentcap`, shown by `announce` ("override typed at spawn"), and compared by `verdict`, so Opus on a Sonnet agent reads MATCH when Opus was asked for and MISMATCH when it was not; with nothing typed the agent file is compared as before. A record that cannot be read is said in the report, not swallowed. Also: `hook-engine.md` and `review-loop.md` now agree with `reviewer.md` on its tools and write folder; page mode's output line fits design findings; `reviewer.md` says Write is for acceptance only; `verify.py` pins every agent's effort; and a Decisions entry records that the reviewer's `effort: medium` stays, as judgement, until measured. Finding 9 (trim the copied mode text) is left on purpose: those bullets are the reviewer's only mode text when no `review-modes.md` path reaches it. 1,606 checks pass across all 7 parts; not run in a live session.

Review command model and effort override, plugin 2.94.3: `/house-rules:review` now accepts `--model opus|sonnet|haiku|fable` and `--effort low|medium|high|xhigh|max` anywhere in its text; with neither typed the reviewer keeps its own setting (`opus`, `medium`). `scripts/review_plan.py mode` reads them and prints `model:` and `effort:` (an unknown value exits 2), and the command passes them to the Agent tool only when set, for every reviewer in a sweep. The command also now hands the reviewer the real `review-modes.md` and `waitfor.py` paths, because the repo's own archivist text shows `${CLAUDE_PLUGIN_ROOT}` may stay unexpanded inside an agent file; this replaces the 2.94.2 approach. New verify check; all 7 parts pass (1,603 checks). Not run live: a real `/house-rules:review ... --model sonnet` spawn, because the sandbox has the older plugin installed; the `verdict` hook will report an override as a model MISMATCH (documented, not changed).

Reviewer fixes, plugin 2.94.2: `agents/reviewer.md` now names the full `${CLAUDE_PLUGIN_ROOT}/rules/detail/review-modes.md` path (before, nothing ever passed it, so the mode detail went unread), runs `${CLAUDE_PLUGIN_ROOT}/scripts/waitfor.py` instead of a relative path that resolved inside the user's project, and its description now lists the design-gate, acceptance and `/house-rules:review` uses. All 7 verify parts pass (1,602 checks). Not run: a live reviewer spawn to confirm the path variable expands inside an agent file (the archivist already relies on it).

Reviewer model review: the reviewer agent was reviewed in code mode and the report is saved in `docs/qa/review-reviewer-2026-11-24/report.md`. It keeps Opus for page and stuck-builder diff, suggests Sonnet for the other modes, and lists 9 findings (1 high: `agents/reviewer.md:9` reads a `review-modes.md` path that `commands/review.md` never passes). No plugin code changed.

Review command round 2 and pull request: acceptance tests 6 (full verify, 1,602 checks) and 7 (findings ranked high, medium, low on a seeded fixture) pass, and test 5 passes for style and for image mode (the image run was pointed at the repo's own rules file, because the sandbox's installed plugin is the older 2.93.0). Results are in `docs/qa/review-command/round-2/results.md`; the work is in pull request 623 (`Refs #617`).

Review command, plugin 2.94.1: `scripts/review_plan.py` now fixes the 2 high and 7 medium problems from acceptance test 3. It finds the design page for `-build-plan` and folder-style plans by exact name (several matches print `design: ambiguous` and a `candidate:` line each), names folder-style reports after their folder, treats `./` and the repo's absolute path as the whole repo, resolves the target against `--root`, exits 3 with a clean `error:` for a bad `--root` or missing git, and caps batches at 6 files. The sweep token estimate is now 10,000 per batch plus 3,400 per file (deviation D2). The new cases sit in one check, `review command: review_plan.py finds designs by exact name...`; the 8 low findings are left for aj at QA (deviation D3 in `docs/qa/review-command/ledger.md`).

Review command acceptance test 3 is saved (`docs/qa/review-review-plan-2026-11-24/report.md`): a real code-mode review of `scripts/review_plan.py` found 17 problems (2 high, 7 medium, 8 low); four were re-run and reproduce (a `-build-plan` page finds no design page, `./` is not treated as the whole repo, a missing `--root` prints a traceback, folder-style plans share one report name). The 2 high and 7 medium will be fixed after the token-estimate fix merges (deviation D3); the low ones are left for aj to decide.

Review command acceptance tests 1, 2 and 4 are saved in `docs/qa/review-command/round-1/`. The real 15-batch sweep (every batch `no findings`) took 89 seconds and 203,394 tokens, so the notice's token estimate (66,000) was 3.1 times too low while its time estimate held. A fix is with a builder (about 10,000 tokens per batch plus 3,400 per file, plugin 2.94.1), logged as deviation D2 in `docs/qa/review-command/ledger.md`.

Review command step 4 (#621) is merged: plugin 2.94.0, the eight reviewer modes in `review-loop.md`, `review-command.md` marked built, and the mode-list check now covers `review-loop.md`; all seven verify parts pass on it (docs 174, core 272, writing 24, safe_git 282, delegation 204, design_loop 529, make_page 116). The plan's acceptance tests have started: test 1 (mode choice, 9 cases) and test 2 (eight modes in three files) pass, and the 14-folder sweep fixture prints its notice; outputs are in `docs/qa/review-command/round-1/`.

Review command step 4 (#621) came back from its builder on `AjsAgent/review-command-step4` (commit 7771b57): the reviewer's eight modes are in `review-loop.md`, `review-command.md` says built, the plugin version is 2.94.0, and the mode-list check covers `review-loop.md`. My own `docref.py`, `docs_drift.py` and `plain_docs_check.py` runs pass on it; the seven-part verify run is in progress and it is not merged yet.

Review command step 3 (#620) is merged: seven new `verify.py` cases (checks/docs.py) keep the reviewer's eight modes, the command file and the sweep helper in step, and each was shown failing against a deliberately broken file. All seven verify parts pass on it (docs 174, core 272, writing 24, safe_git 282, delegation 204, design_loop 529, make_page 116). Step 4 (#621, docs and version 2.94.0) is with a builder.

Plugin 2.94.0: the `/house-rules:review` command and four new reviewer modes (code, codebase, image, style) are built and documented; the plugin version is now 2.94.0 (#621, part of #617). Design: `docs/4-systems/review-command.md`.

Review command step 3 (#620) final commit 1d979ba: the seven new `verify.py` cases now use made-up pages, clean up their temp folders, and each was shown failing against a deliberately broken file (the builder's docs run: 174 checks pass). My own run of all seven parts on it is in progress; not merged yet.

Review command step 3 (#620) came back from its builder with seven new `verify.py` cases; I read them and sent back three fixes (use made-up pages instead of two real ones in `docs/plans`, delete the temp folders, and show the other three cases failing against a broken file). Not merged or verified by me yet.

Review command step 2 (#619) is merged into the working branch after all seven verify parts passed on its final commit (core 272, docs 167, writing 24, safe_git 282, delegation 204, design_loop 529, make_page 116); a merge conflict in this file was resolved by keeping both sides. Step 3 (#620, verify.py cases for the modes and the helper script) is with a builder.

Review command step 3 (#620): seven new `verify.py` cases (docs part, titles start `review command:`) now fail if the eight review modes drift apart between the reviewer agent and its modes file, if `commands/review.md` loses its frontmatter, braced plugin root, notice-before-sweep or one-at-a-time rule, or if `scripts/review_plan.py` stops picking the right mode, counting folders, printing the notice above 12 folders, capping batches at 8 files or printing non-ASCII folder names plainly.

Review command step 2 is final on its branch (commit 4e94d17: the report folder name now uses the file name without its ending and leading date). Six of the seven verify parts pass on it (core 272, docs 167, writing 24, safe_git 282, design_loop 529, make_page 116); the delegation part is being re-read before the merge.

Review command step 2 fixes came back from the builder (design page lookup for dated names, extra words after the path, non-ASCII file names, closed pipe) and I re-ran the `mode` and `units` checks myself; a small fix to the report folder name is in progress and the full verify run waits for it. Open question for aj: a sweep of this repo is 9 folders but 96 batches (about 87 minutes by the measured figures), so aj's rule of a notice over 12 folders prints no notice for it; suggested: also notify when batches pass 12.

Review command step 2 is built on its own branch, not merged: I read the builder's first version and sent it back for four fixes (the design page lookup for dated names, extra words after the path, non-ASCII file names, and a closed-pipe traceback in `scripts/review_plan.py`). Nothing from it is verified yet.

Review command, measured sweep figures and a logged plan change: one 10-file markdown batch took 71.3 seconds and 43,991 tokens in the reviewer's `codebase` mode (about 7.1 seconds and 4,400 tokens per file), so a sweep batch is capped at 8 files to stay under the 60-second agent deadline (`docs/qa/review-command/batch-measurement.md`). Step 2 will also add a small helper, `scripts/review_plan.py`, that counts files and picks the mode; that is a change from the approved plan, recorded as D1 in `docs/qa/review-command/ledger.md`.

Review command step 2 (#619): added the `/house-rules:review` command (`commands/review.md`) and `scripts/review_plan.py`; the script is a small addition beyond the plan, it counts files and picks the mode so the sweep notice figures are counted, not guessed.

Review command step 1 (#618): the reviewer agent gained four modes, `code`, `codebase`, `image` and `style` (`agents/reviewer.md`, `rules/detail/review-modes.md`); `show-dont-tell.md` now says style mode reads a stated style or a project UI guide, not `docs/page-style.json`.

The review command plan passed two review rounds (15 and 13 findings, all applied) and is stamped open-risks; it now asks aj three questions (how a sweep handles the 60-second agent deadline, whether repo-root files are reviewed, where the mode lists live). The systems doc `docs/4-systems/review-command.md` now says the agent deadline is 60 seconds, not 900, and issue #622 records the same stale figure in `skills/visual-loop/SKILL.md`. Docs only; nothing is built.

Planned, not built: a `/house-rules:review` command that sends the reviewer at code, an image, a screen's style or a whole repo, with four new reviewer modes (`code`, `codebase`, `image`, `style`). aj approved the design as "Design approved: review command 1A 2A 3*" (3*: the whole-repo sweep has no folder cap, and over 12 folders the command first states the folder count, estimated time and usage). Only docs changed so far: the design page `docs/plans/2026-11-24-review-command.html`, the build plan page `docs/plans/review-command-plan.html`, and `docs/4-systems/review-command.md` (issues #617 to #621).

The judge branch now contains `main` (design review loop 2.92.0 and the Windows fixes) and the #610 segments and launch guard; `safe_git` passes 282 of 282 there. The installed plugin on aj's PC was switched to this branch with `tools/use_branch.py` (commit ea6ea6a) so the tuned judge loads in new sessions. Still open: #613 (docs, version, replay) and the 60-second flag in #611. The check `inject stays under the per-hook additionalContext limit` fails there (9721 chars against a 9700 margin; the hard limit is 10,000); it also failed on a clean `main` in a long-path worktree, so the path length may be the cause, which is not proven.

Plugin 2.93.0: roadblock judge tuning and one-minute segments, built except the 60-second flag in the modular-tests gate and audit (#605, steps #606 to #613; the flag is half of #611 and waits on #578 and #579). A replay of 12 identical flagged replies gives 2 blocks, then a warning that says what was unverified (core check #608); the blocked session's real transcript was not found, so the replay is synthetic: the end-of-reply judge stays but gets five written criteria, reads the real tool calls from the scripted Stop hook and shares one cap of two blocks; every wait-bound job runs as independent segments of at most 60 seconds, and the launch guard refuses a longer launch without an accepted Cannot split reason. Design: `docs/4-systems/roadblock-judge-and-segments.md`.

Follow-up to the Windows fixes (Refs #592): the `waitfor` test in `checks/delegation.py` now builds its flag path with forward slashes, because the check runs under `sh`. That one-line fix was in my working tree for the green runs reported on the first pull request but was never committed, so `main` still failed that check on a fresh Windows checkout and left stray `wf-flag.t` files.

Fixed every check that failed on Windows, so a full `verify.py` now passes on aj's PC (1574 of 1581 checks, 7 skipped) and `tools/verify_tools.py` passes 55 of 55 (Refs #592). The two causes that stopped the design review loop's round 2: the close-facts tests faked `gh` with a `#!/bin/sh` file Windows cannot run (the whole `design_loop` part crashed), and `page_criteria._stamp_hash` hashed CRLF and LF differently, so a plan page saved on Windows looked changed after review. The nine older failures, all present on a clean `main`: `waitfor.py` ran checks under `cmd.exe` and called `os.killpg` (now `sh` when present, `taskkill` to stop the tree); the guard refused a `cd "C:\..."` or `git -C "C:\..."` because its path patterns rejected any backslash inside double quotes, treated `/tmp/x` as not absolute, looked for `/tmp` under `C:\tmp`, and normalised the scratchpad path with `os.path` (now `posixpath`, with Git Bash's `/tmp` mapped to the Temp folder); `_extract_file_path` returned the file path JSON-escaped, which hid the page writing note; and two tests faked `node` and `claude` with shell scripts (now a recording stand-in and a `claude.cmd`). `tools/force_update.py` now runs the path `which` finds for `claude`, so a `claude.cmd` install is found on Windows. Not done: no plugin version bump for these hook fixes.

`run_acceptance.py` now prints a `still running` line every 20 seconds, a line before and after each run, and takes optional criterion ids (`C1 C5`) to run only those; aj's rule is that a handed-over test prints progress at least every minute. Tested here with `C1` (five progress lines, then PASS).

Acceptance runner test run passed here (all nine criteria, Linux); aj gave the clone path on their PC and was handed a three-step PowerShell card to run it there and push the outputs. The path is recorded in the gitignored `rules/handover-target.md`, not in the repo. A throwaway-folder install of the branch build (`CLAUDE_CONFIG_DIR`) worked: plugin 2.92.0 at commit 184dcf9 with a reviewer that has Write.

Note only, nothing changed: `docs/roadblock-judge-friction-2026-11-24.md` records three cases from one session where the roadblock judge looked over-zealous and may have wasted usage; the token cost was not measured.

Design review loop (#592): `docs/qa/design-review-loop/run_acceptance.py` runs each acceptance criterion C1 to C9 through `verify.py --only` and saves each one's own output under `docs/qa/design-review-loop/round-2/`, so aj can run it and the acceptance rounds can be recorded from real output (aj chose option A). A search text that matches no check counts as a failure.

Design review loop (#592): the build plan page now carries its Acceptance tests item, a page-mode review of it is saved (`docs/qa/design-review-loop/page-review-findings.md`, 12 findings, 10 applied, 2 left as open risks), and the self-test has a sample handover card (`templates/selftest/handover-card.md`) with a check. The acceptance stamp is not issued: the repeat run was not recorded as rounds.

The combined approval (#600) now refuses its plan half when the feature's `-plan.html` page has no current review stamp; the design half still applies, and a plan approval in its own message is unchanged. Chosen by aj as A2 after the acceptance run; `design_loop.py` `_plan_unreviewed`, four new test cases.

Design review loop acceptance run (#592): six of nine criteria pass, three fail (reviewer modes have no saved findings, the self-judging test's card format is unchecked, the combined approval does not refuse with no plan issues); report and screenshots in `docs/qa/design-review-loop/`. The no-permission-mode message in `core.py` now says what happens in Build.

Plugin 2.91.0: quieter hook messages (#583 to #586). The plugin's status messages (`trace()` and `trace_noop()`) now go to a log file you read with `/house-rules:hook-log` instead of repeating in chat, `HOUSE_RULES_TRACE=chat` brings them back, and overlapping autosaves no longer collide on one scratch file (`house-rules-autosave-<branch>.index.<pid>`); an autosave error prints one line once per session. Design approved as "Design approved: quieter hook messages 1* 2A", option A for choice 1. Detail: `docs/4-systems/hook-message-log.md`.

Modular tests, designed and planned, not built yet (#575 to #582): a rule that every test is a module that runs alone or chained, a write-time refusal of tests that are not, an audit list of old ones, and a skill and command to convert them. Design approved as "Design approved: modular tests 1A 2* 3A". Detail: `docs/4-systems/modular-tests.md`.

Plugin 2.92.0: the design review loop is built (parent #592, steps #593 to #601). Step 7 (#599, the deviations ledger): `scripts/ledger_note.py deviate` logs a departure from the build plan (what the plan said, what was done, why, how to undo it) in the same `docs/qa/<feature>/ledger.md` as parked questions, and with nobody present (unattended or bypass mode) a reply that says it departed from the plan, with no `ledger_note.py` call that turn, is sent back once (a phrase heuristic, not a proof; an unknown permission mode counts as attended). Step 9 (#601): the systems doc `docs/4-systems/review-loop.md` is rewritten as built, four dated reversal entries are in the decisions log, and the plugin moves from 2.91.0 to 2.92.0.

Step 6 of the design review loop (issue #598) is built: in Build with someone present, a plain question is refused and the agent parks it in the ledger; only a [HARD STOP] question is asked, and only a [HARD STOP] last paragraph holds code edits. The QA page parser also reads a pipe inside a ledger cell. My own runs: `verify.py` 1559 of 1559, `tools/verify_tools.py` exit 0, and the real hook fired in every stage and mode. A standalone-only test failure that also exists on `main` is noted in the ledger.

Step 6 of the design review loop (issue #598), second half: in Build, with someone present, a question that can be undone is denied and the agent is told to park it with `ledger_note.py park`; only a question marked [HARD STOP] still stops the work or holds code edits, and the `decided for you` row stays quiet when the reply names the ledger. The QA page parser now reads a `\|` in a ledger cell as a `|`. Other stages are unchanged.

Step 6 of the design review loop (issue #598), first half: `scripts/ledger_note.py park` writes a parked-decision row into `docs/qa/<feature>/ledger.md`, the rule text and the helper start note tell the agent to park a reversible question in Build and keep a [HARD STOP] for what cannot be undone; the hooks that stop asking are being built. My own runs: `verify.py` 1544 of 1544 and a real `park` run in a temp repo.

Step 4 of the design review loop (issue #596) is built: the QA page builder refuses without a current acceptance stamp, accepts an empty unverified list, opens with the deviations and parked decisions from `docs/qa/<feature>/ledger.md`, and shows a "Needs your machine" step with one command; multi-line details now keep their line breaks on every page. The stamp fingerprint also leaves out built pages, `docs/plans/*.page.json`, `docs/5-today/` and `CHANGELOG.md`, so writing the QA page after the run does not make the stamp stale (parked decisions P3 and P4). My own runs: `verify.py` 1538 of 1538, `tools/verify_tools.py` exit 0, and a real stamp-and-build of a QA page, looked at in light and dark at 375px.

The design review loop build is paused at step 4 (issue #596): the Build-stage hold on a reply that ends in a question (issue #506) refused the builder's edits, and nothing of step 4 was written. The incident, a parked decision about the stamp fingerprint (P3) and a deviation about command display (D9) are in `docs/qa/design-review-loop/ledger.md`.

Step 8 of the design review loop (issue #600) is built: one page and one reply can approve the design and the build plan together, as two lines in one message. The approval reader already handled that (no code change, one new test); the page builder now accepts and shows a two-line approval. My own `verify.py` run passed 1473 of 1473, and the copy button on a two-line page, clicked in a real browser, put both lines on the clipboard.

Step 8 of the design review loop (issue #600) is built: one reply can approve the design and the build plan together (two lines), and a page may offer both lines. The approval reader needed no change; the plan's issues are owed in the same turn by the existing rule. Detail: `docs/4-systems/design-loop.md`, "Combined approval".

Step 5 of the design review loop (issue #597) is built: a self-judging test template (`templates/selftest/selftest.py`) that prints one RESULT line and exits 0, 1 or 2, plus the instructions for when and how to hand it to aj (`rules/detail/selftest.md`). My own `verify.py` run passed 1469 of 1469, and I ran the template three ways (pass, one failing check, a missing library). Not tested on Windows or Python 3.8.

Step 3 of the design review loop (issue #595) is built: a whole feature can be run and judged through the existing visual loop, then stamped with `scripts/acceptance.py stamp`; the stamp goes stale when the source changes (reports under `docs/qa/` are left out of the fingerprint). Every build plan page now needs an "Acceptance tests" item. My own `verify.py` run passed 1465 of 1465; the stamp was refused in this repo where no passing ledger exists. Not tried: a live run with the reviewer in acceptance mode.

Step 2 of the design review loop (issue #594) is built: a design, plan or other page now needs a review stamp, and a reply linking a page with no stamp or a stale one is sent back. Review and QA pages are exempt. Detail: `make_page.py build --reviewed clean|open-risks --rounds 1|2`, `page_criteria.py`, `house_rules/writing.py`; my own `verify.py` run passed 1453 of 1453, and a real stamp on a copy of the plan page went stale after one edit. Detail: `docs/qa/design-review-loop/ledger.md` lists the deviations and parked decisions so far.

Step 1 of the design review loop (issue #593): the reviewer helper now has page, plan and acceptance modes as well as its old diff mode, and a real first run on the approved design page found seven things, which are logged in `docs/qa/design-review-loop/ledger.md`. Detail: `agents/reviewer.md`, `rules/detail/review-modes.md`, `scripts/checks/delegation.py`; verify.py passes 1444 of 1444.

The design loop's stage file now records the nine step issues (#593 to #601) of the design review loop plan, so "Build plan approved: design review loop" can be checked against them.

The design review loop was approved and planned (nothing built): parent issue #592, nine step issues #593 to #601, a build plan page, a systems doc and a decisions entry. Detail: `docs/plans/2026-11-24-design-review-loop-plan.html`, `docs/4-systems/review-loop.md`; steps 6 and 7 wait for version 2.90.0 to merge.

The design review loop proposal page now covers unattended mode: when the build plan must change, work keeps going and each deviation is logged for aj at the end. Detail: a new "Unattended mode" item, a deviations picture and an eighth choice in `docs/plans/2026-11-24-design-review-loop.html`; still nothing built.

Proposal page for a design review loop (nothing built): a reviewer replaces the editor for design and plan pages, an acceptance run tests the finished feature before QA, and questions are parked and answered in one batch instead of halting work. Detail: `docs/plans/2026-11-24-design-review-loop.html`, awaiting aj's approval and eight picks.

The second run of the five live roadblock sessions (`live_roadblocks.py`, corrected prompts) was started on the branch build 2.90.0; its results are not recorded yet.

The live roadblock test script `live_roadblocks.py` was corrected after its first run: the unattended-stall prompt no longer says "create only a.txt" (which made the goal check rightly pass the reply), and the bypass test now sets `CLAUDE_CODE_ENABLE_ASK_USER_QUESTION_TOOL=1` because headless sessions otherwise have no question tool; the rerun result is on the next line.

Live headless result on the branch build 2.90.0 (2026-11-23): curly apostrophe PASS (blocked twice), `git ls-files` only PASS (blocked twice), three methods listed PASS (not blocked), unattended stall PASS (the goal check blocked the reply twice with a correct reason; the model then declined to carry on only because the test prompt told it not to). The bypass question cannot be tested headless: `claude -p` reports the question tool as disabled even with the environment variable, so that denial is covered by the fixture cases only.

The roadblock record check now counts a filtered search that finds nothing (for example `ls /usr/bin | grep tool`, which the tool reports as a success with no output) as a failed attempt; a real headless session showed it counted only two of three methods; two new `verify.py` cases cover it; the first run of the filtered-search case failed because its reply text named `find` while the command used `ls`, which is corrected, and the rerun passed all 13 `#589` cases; with the fix switched off the filtered-search case fails, with it on it passes.

A live test script for the roadblock fix, `docs/plans/2026-11-23-roadblock-unattended-hook/live_roadblocks.py`, starts five real headless sessions on the branch build (curly apostrophe, `git ls-files` only, three methods listed, unattended stall, bypass question); its first run was under way when this line was written, so no result is recorded yet.

Plugin 2.90.0: roadblock detection fix (#587, steps #588 to #591). A reply that says it cannot do something now passes only after three failed attempts by different methods, curly apostrophes and more wordings are caught, and a model judge plus a goal check stop a reply that ends with "Next step" while work can carry on; in unattended or bypass-permission mode a design question is chosen by the agent and recorded, never waited on (the `noask` hook now covers `bypassPermissions`), and a licence, login, purchase or destructive step blocks only its own part. `HOUSE_RULES_ROADBLOCKS=off` and `HOUSE_RULES_GOALCHECK=off` switch the parts off. Detail: `docs/4-systems/roadblocks.md`.

Plugin 2.89.0: clear roadblocks (#569 to #572). A reply that says "I can't", "is not installed", "not on your machine", "no access to" or "you need to install" with no probe (`which`, `ls`, `uname`, `hostname`, an install, `list_computer_folders`) that turn is blocked twice per user message, then goes out with a visible warning. State file in the temp directory; it fails open with a message; `HOUSE_RULES_ROADBLOCKS=off` switches it off. Detail: `docs/4-systems/roadblocks.md`.

GitHub's CI run passed on the CI-fix commit for pull request #573; it now waits for aj to merge.

Checked the two CI fixes in a copy at a GitHub-like path with a bare PATH: 1426 of 1432 checks pass, 6 skipped, none fail; the injected rules measure 9696 of 9700 there. GitHub's own run on the pushed commit is being read next.

Fixed the two failing CI checks on pull request #573: the clean-page send check now skips when there is no browser, and the injected rules are 33 characters shorter (9721 to 9688 on GitHub's path, limit 9700).

Diagnosed the two failing CI checks on pull request #573 (injected rules 9721 of 9700 characters on the runner; a make_page send check with no browser); not fixed yet, waiting on aj to reopen code edits.

aj passed QA on the wait clocks work; pull request #573 (plugin 2.88.0) is ready for review, waiting on aj's merge.

Recorded that the wait clocks work is pushed and waiting on aj's QA verdict (handoff note and Today updated; no code change).

Reworded the two new rows on the wait clocks QA page after the editor pass (page `docs/plans/2026-11-22-wait-and-visual-checks-qa.html`, rebuilt with `make_page.py build`).

Fixed the four known test-side issues on the wait clocks branch after aj's QA failed: three browser-dependent picture-repair tests now skip when no browser re-check ran, the handover stand-down check runs in a scratch folder, the unchecked-wait note ignores a launch the guard refused, and the foreground-wait pattern matches `timeout` only at command position. verify.py 1434 of 1434, also in a CI-like run without a browser.

Opened draft pull request #573 for the wait clocks, visual checks, page sending and pictures work (plugin 2.88.0, refs #555 to #568). It stays a draft until four known test-side checks are fixed, which needs aj's go-ahead. No code changed in this step.

Tested the wait clocks, visual checks, page sending and pictures work (#555) for a pull request: three more real sessions confirmed the never-sent page block, the guard refusal for a launch with no timeout, and the unchecked-wait note. A CI-like run (Python 3.12, no browser) found 4 failing test checks and two false alarms in the wait checks, recorded in `docs/plans/2026-11-22-wait-and-visual-checks-live-tests/live-qa-results.txt`; the fixes wait for aj's go-ahead. Pull request opened as a draft.

QA for the wait clocks, visual checks, page sending and pictures work (#555) is open again after the visual reminder fix: all 14 issues say `needs review` and aj has the final QA page. No code changed in this step.

Fixed the visual reminder noise from aj's QA of the wait clocks work (#555): pages that carry the page builder's mark or the handover-page meta tag no longer trigger the end-of-turn visual reminder; plain visual files are still checked. Proven by two real headless sessions on the fixed build (0 reminders, down from 1 and 2, repair still works) and a full `verify.py` 1428 of 1428.

QA failed on the wait clocks work (#555) with one item to fix: the end-of-turn visual reminder fired after ordinary pages in both real test sessions. It is being changed to skip pages that carry the page builder's mark or the handover-page meta tag; everything else visual is checked as before. Not released.

Reworded the QA page for the wait clocks, visual checks, page sending and pictures work after a final editor pass, and sent it to aj again (`docs/plans/2026-11-22-wait-and-visual-checks-qa.html`). No code changed.

Ran the Linux equivalent of the QA steps for wait clocks, visual checks, page sending and pictures (#555): the branch installs as 2.88.0, `waitfor.py` times out with exit 3, and two real headless sessions showed the send reminder, a re-send after an edit, and the send hook repairing an old page in place (results in `docs/plans/2026-11-22-wait-and-visual-checks-live-tests/live-qa-results.txt`). Found: the end-of-turn visual reminder fires after ordinary docs pages; the fix waits for aj's decision.

Plugin 2.88.0, ready for QA (#555, steps #556 to #568): wait clocks with a deadline and `waitfor.py`, a guard refusal for background launches with no timeout (switch group `waits`), pictures built into pages with a check and in-place repair before a page is sent, a turn-end check that a made or changed page was sent, `visualcheck.py`, `ledger.py` and the `visual-loop` skill, and an end-of-turn visual check that needs a real capture. Also fixed: the writing check no longer reads inline picture data as prose, and long commands in a page's numbered steps wrap on a phone. Full `verify.py` 1422 of 1422.

The visual loop is built and proven live (#555): `visualcheck.py` video, frame sheets and motion measures (#565), the `visual-loop` skill with `ledger.py` and a 4-round cap (#566), and an end-of-turn visual check that needs a real capture, a ledger check and an image read instead of a keyword (#567). The wait rule is folded into "Nothing fails silently" to keep the injected rules under their size limit. Full `verify.py` 1417 of 1417. Not released: no version bump until #568.

Wait clock rule text and agent prompts (#563) and the first part of the visual capture tool, `visualcheck.py` doctor and screenshots (#564), are built on `ajsagent/eloquent-mayer-0ayp82` (#555). Running the new page-send check on a real old page showed that repairing a page by rebuilding it from its source is wrong for QA pages; it is being changed to embed the pictures into the page in place. Not released.

Fixed a miss in the new picture check (#557): it reported no broken pictures for builder pages whose pictures only appear when a row is tapped, because nothing was rendered at page load. It now also scans the page for any picture source that is not built into the file, and `sendcheck` repairs such a page before it is sent. Found by running the check on a real old page. Full `verify.py` 1381 of 1381.

Phase 1 is built (#559 and #562 added on `ajsagent/eloquent-mayer-0ayp82`, #555): a made or changed page that was not sent is caught at turn end (blocks once), the new `sendcheck` hook repairs a page whose pictures are in a folder before it is sent, and the guard refuses a background launch with no timeout. Full `verify.py` 1377 of 1377. Not released: no version bump until #568.

Phase 1 and the start of the wait clock are built and merged on `ajsagent/eloquent-mayer-0ayp82` (#555): pictures are built into the page file (#556), a copy of the page opened alone is checked for broken pictures (#557), the send rule and the builder's send line exist (#558), the wait numbers live in `rules/waits.json` (#560), and `scripts/waitfor.py` gives every wait a clock and a deadline (#561). Full `verify.py` 1361 of 1361. Not yet released: no version bump until the docs step (#568).

Build started on the wait clocks, visual checks, page sending and pictures work (#555): aj approved the build plan with an early check after phase 1, and builders began #556 and #558. Nothing is merged yet.

Docs only: the wait clocks, visual checks, page sending and pictures design was approved (1A 2A 3B 4B 5A 6A). Added the systems doc `docs/4-systems/wait-and-visual-checks.md`, a decisions entry, parent issue #555 with 13 step issues (#556 to #568), and a build plan page waiting on aj. Nothing is built.

Docs only: measured why pictures on pages break. The page builder links each picture in a `<page>-pics/` folder that is not sent with the page, so a copy of the proposal page opened on its own showed 5 of 5 pictures broken, against 0 of 5 in the repo. Detail is in `docs/plans/2026-11-22-wait-and-visual-checks.html`, Fix 4.

Docs only: a proposal page for four workflow fixes: a one-minute clock and deadline for every wait, an unattended capture-critique-fix loop for visual work, and every made or changed page sent to aj at the end of the turn, and pictures built into each page so they always show. Nothing is built; it waits on aj's six choices. See `docs/plans/2026-11-22-wait-and-visual-checks.html`.

Plugin 2.87.0: unattended mode on one typed line. Type `unattended on` (or `unattended off`, add `everywhere` for all folders) at any point; it turns every other switch off except autosave, refuses questions and prompts, tells the agent to use its own judgment and push only to its own `AjsAgent/` branch, never `main`, and the art-pipeline plugin follows the same line. The switch file is not to be committed while it is on.

Plugin 2.86.0: unattended mode, stage 2. With `HOUSE_RULES_UNATTENDED=on`, a whole-file Write, a commit with a big file and a `Co-Authored-By: Claude` line are allowed with a note instead of refused, so an overnight run is not stopped on a question only aj can answer; attended they refuse as before. The guard's two allow paths now keep a note instead of dropping it. aj approved the relaxations on 2026-11-22.

Plugin 2.85.0: unattended mode, stage 1. The unattended session note now says the "hand it over, then wait" and ask-before rule text is overridden (report the command, take the conservative reversible option); versioncheck says one line and updates nothing when unattended; a guard ask is refused even with `HOUSE_RULES_PROMPT_TIMEOUT=off`.

Plugin 2.84.0: unattended mode. `HOUSE_RULES_UNATTENDED=on` turns every switch off except autosave, refuses guard prompts outright (listed under "Waiting on you"), and the new `noask` hook denies `AskUserQuestion` and `ExitPlanMode`; `tools/overnight.sh` starts a run with it and `ART_PIPELINE=unattended`.

Plugin 2.83.0: free issue closing (#548 to #552). The agent closes an issue on its own when it is labelled `needs review`, `in review` or completed by someone else and is in no GitHub milestone, then labels it `AjsAgent completed this`. Other issues, milestone issues and milestones need aj's "Close approved: #N" or "Close approved: milestone N". The sweep page is no longer required.

- The guard reads every open issue's labels and milestone in one GitHub call and reuses it for 60 seconds, so a mass close makes one call; a failed read refuses the close (#549).
- A completed label the agent added itself does not count (#550, aj's choice 2A).
- `gh api -X PATCH .../milestones/N` to closed is refused until approved (#551).
- 2026-11-20: the closing rule sentence in `rules/house-rules.md` was shortened by 68 characters; CI measured the injected rules at 9709 characters against a 9700 margin.

- 2026-11-19: verify.py no longer picks up switches typed in the repo it tests (#546). Its new check (g) handed the ignore list to the wrong environment copy and failed everywhere; fixed when merged.
- 2026-11-19: live test run 3 passed 3 of 3 on the branch code (`live_flexible_pages-result-3.txt`).
- 2026-11-19: the QA page now reports the three live runs instead of asking aj to test in the desktop app: `docs/qa/flexible-pages-qa.html`, two steps (read run 3's result, send the verdict). aj chose to skip a fourth run. Editor pass applied (plainer wording, issue numbers named).

Plugin 2.82.0: flexible pages (#542 to #545). A page can now take any format as long as it meets seven basics. aj's QA passed on 2026-11-19 (recorded in `.claude/house-rules-loop.json`, c6d2a42); pull request #547 to main opened.

- 2026-11-19: aj's QA failed because the desktop app loaded the claude.ai account's plugin copy (following main), not the branch build `use_branch.py` installs. QA now runs in the agent's own headless sessions on the branch code: `docs/plans/2026-11-19-flexible-pages-live-tests/live_flexible_pages.py`.
- 2026-11-19: the QA page is now hand-written at `docs/qa/flexible-pages-qa.html` (aj found the builder version's steps vague: tests hidden behind identical icons, commands buried, the next-step box showing my step). It sits outside `docs/plans/` because this session's 2.81.2 page check refuses hand-written pages there; aj chose that.
- 2026-11-19: picked up after a usage-limit cut-off; the QA page is `docs/plans/flexible-pages-qa.html` and issues #541 to #545 say `needs review`. verify.py 1294 of 1294, verify_tools 54 of 54.

- A page no longer has to come from the page builder: the page check reads it and, if a basic is missing, refuses once naming each one (#543). Pages with the builder's mark still pass unread.
- `scripts/page_criteria.py` is the checker for the seven basics (#542); its phone-width check is the optional `--visual` flag (first run 2026-11-19: light and dark, no overflow).
- `make_page.py start <type>` gives one optional starter per page type (proposal, build plan, QA, review, art) (#544). Known gaps: a builder `review` page cannot carry a `finding` marker, and `art` passes only because the template's hidden icon sprite counts as a picture.
- Rule text and `docs/4-systems/flexible-pages.md` now describe the basics and the types instead of "every page is built by make_page.py" (#545); plugin bumped to 2.82.0.
- The checker no longer stops at a missing page type; it names every other failed basic too (#542).

Plugin 2.81.2 (2.81.0 plus the desktop QA fixes): phase 3, pick up on any account (#495), and feature switches anywhere (#535). Waiting on aj's QA.

- Work is saved as it happens: on every edit (at most once a minute) and at once when a turn ends or a usage limit cuts it off. On a PC each folder saves under `refs/house-rules/saves/<branch>/<folder id>`, so no folder erases another's save; a cloud session, which cannot push that ref, commits `wip: autosave` on its own branch and pushes it (#527, #528, #529).
- A reply that changed files is sent back once when the branch is not pushed, the handoff note `docs/5-today/handoff-<branch>.md` is older than the newest commit, or `docs/5-today/Today.md` was not touched (#530).
- A new session opens with the handoff note, the newest save's facts and the files other folders' saves hold, each with a restore command it never runs itself (#531).
- `python tools/use_branch.py <branch>` switches the installed plugin to a branch build and `main` switches back, printing what is really installed (#532).
- Any feature group can be switched by typing one line, in any folder, git or not: design loop, pages, builders, issues, writing checks, autosave, house rules; add "everywhere" for the whole machine. The destructive-command guard, the main-branch guard and the credit check never switch off (#536, #537, #538).
- Saves now hold every new file git does not ignore, however it was made; a file over 50 MB is left out and named (aj, 2026-11-17, after a real-GitHub test showed a shell-made file was never saved).
- QA failed on aj's PC (the desktop app saved nothing, silently), so: the save now also runs after the PowerShell tool; every save and pickup decision prints one line saying what it did (`HOUSE_RULES_TRACE=off` hides them); versioncheck compares a branch build with its own branch on GitHub, not main; and a comma ends a feature name in loop lines.
- Desktop retest found the cause: the Claude desktop app runs the house-rules copy added to the claude.ai account (`AppData\Local\Claude-Data\...\rpm\...`, following main), never the copy `tools/use_branch.py` installs. With that account copy switched off, 2.81.1 saved and pushed from the desktop app. The version check's mistaken update request for that copy is filed as #539.
- 2.81.2 (tested: 1253 of 1253 checks, install from GitHub printed 2.81.2 at 8ab0039). At the end of a reply with nothing new to save, the line now says your work is saved, with the file count and save time, instead of only "nothing changed"; and the pickup note asks Claude to open its first reply with one line saying what it picked up, since the desktop app shows no session-start notices (aj, 2026-11-17).
- CI fix for #540: the session-start rules text is back under its 9,700-character limit (the added save-and-pickup sentence in `house-rules.md` was cut; `rules/detail/commit-branches.md` still holds it), and the committed loop state is `done` after aj's QA pass, so the handover checks no longer see an unfinished QA stage.
- QA steps for aj's PC as 13 step cards in `docs/plans/2026-11-17-phase-3-qa-steps.md`.
- Fixes: `verify.py --only <text>` (#44); agent frontmatter fields no longer forbidden (#46); no leading `&` in handed-over commands unless PowerShell-only (#137); a warning when Python is missing for two checks (#205); a merged phase pull request lets its step issues close (#520); the docs-tiers note offers instead of orders (#521); switching to a new owned branch and committing in one command is allowed (#522); the guard counts lowercase `ajsagent/` branches as the agent's (#528); a flaky approval check fixed.
- Flexible pages approved (aj, 2026-11-18, 1A 2A 3A): the systems doc `docs/4-systems/flexible-pages.md`, issues #541 to #545 and a build plan page `docs/plans/2026-11-18-flexible-pages-build-plan.html`; no code yet.
- A proposal page for flexible page formats (any format that meets seven basics, optional starters per page type): docs/plans/2026-11-18-flexible-pages-design.html (not built yet; waiting on approval).
- A proposal page for creating issues on repos you own without a permission prompt: docs/plans/issue-create-no-prompt.html (not built yet; waiting on approval).

Plugin 2.80.0: speed switches (#524, #525).

- Two switches aj types in chat: "design loop off" / "design loop on" and "builders off" / "builders on", saved for the repo in `.claude/house-rules-mode.json`; `/house-rules:mode` shows them. A switch that is off also leaves its rule text out of the session, so the model stops following it. A switch counts only when typed as its own sentence or line, never when quoted. Every model starts full; there is no Fable default, because hooks are not told the model at session start.
- aj's approvals always move the stage: missing issues, labels, a decisions-log entry or a slightly different feature name become a to-do for the agent in that turn, never a refusal. With the design loop off, closing an issue no longer asks for QA records the loop never kept (#515).
- A foreground command that waits in a sleep loop, or with `timeout` over 60 seconds, is refused and pointed at run_in_background.
- The rerun limit counts the same command on the same code: any code change, committed or not, allows two more runs, and a different command is counted on its own. Editing only the test script or docs does not reset it.
- Live tests in real headless sessions (`claude -p --plugin-dir`, installed plugin switched off for each run) passed 5 of 6; they found that a quoted "design loop off" flips the switch and that hooks cannot see the model at session start, so Fable starts full. Results in `docs/plans/2026-11-12-speed-switches-live-tests/`.
- A delete whose folder does not exist is refused on Linux instead of slipping past the guard: `_delete_refusal` now treats git failing to start there (`OSError`) like any other unanswerable check (CI case 81). The same case now expects a foreground wait loop (sub-case 7b) to be refused with the run_in_background hint.
- Fixed after phase 2 QA: the two-repo note works with Windows paths, and the drift check no longer counts history (dated log lines, deleted files) or shell variables (#517, #518). This repo's docs now have 0 out-of-date citations.

Plugin 2.79.0: roadmap phases 1 (#493) and 2 (#494). The session handoff (#406) is not included; it moves to phase 3.

- Two optional docs sit beside the decisions log: `Research.md` (what was researched, found, and cited) and `Vocabulary.md` (the project's terms); session start never asks for them (#513).
- Three old rules get checks: tunable values hardcoded as bare numbers are reported by harvest (#117), a turn that wrote in two repos is told to file an issue in the other (#301), and every house-rules.md section must map to a check in `rules/checks.json` or be named unenforced (#228; #512).
- Big files go into git only when aj asks: a commit with a file over 50 MB, or inside Library/Temp/obj/Builds/node_modules, is refused unless aj wrote "LFS approved: <path>" and the file fits the LFS allowance (one file at a time); session start names helper worktrees and regenerated folders over 5 GB (#511; `HOUSE_RULES_DISKREPORT=off` turns the report off).
- After a pull request merges, the local copy of its branch and any finished helper worktree are deleted when nothing unsaved goes with them, and the note says what was deleted or kept and why (#510; `HOUSE_RULES_CLEANUP=off` turns it off; nothing is deleted if GitHub cannot be read).
- Docs are named at the commit: a commit's guard message lists each living doc that cites a changed file, and any citation that has drifted (#508; `scripts/docs_drift.py` lists all drift, 27 found on first run).
- Every repo keeps a changelog: session start names a repo without one, a turn that edits files without touching it is sent back once, and a pull request that leaves it unchanged gets a reminder (#509).
- Aj's close line is offered after a merge: after "QA passed" and the merge, "Close as completed: #N ..." is put to aj; the wrong-labels line is said once per set (#507; plugin 2.78.0).
- Design points are only decided by aj: a reply that says "I went with ..." is sent back once, and a reply in Build ending on a question holds code edits until aj answers (#506).
- Design-loop gaps are closed: the old stage file in `.git` is no longer read, a new feature name starts a new feature, and an older branch holds code edits until "Continue from: <branch>" (#505).
- "QA failed: <feature> <what's wrong>" returns the feature to Build with its issues and build plan kept (#504).
- The build plan reads its issues from GitHub: "Build plan approved" lists the feature issue and every open issue saying "Part of #N", falling back to the recorded list with a note (#503).
- The page builder refuses a plan page whose copy-box line the loop would reject, and a bare "Approve" (the Approve button) is read as the one line offered (#502).
- Approvals work in either word order: "Phase 1 design approved 1A" counts as well as "Design approved: Phase 1 1A" (#501).
Autosave is now on by default only in cloud sessions and off on your computer (`HOUSE_RULES_AUTOSAVE=on` turns it on locally), and a mid-turn save waits until the newest commit is 5 minutes old; the end-of-turn save still always runs (#652, #653 to #655, plugin 2.95.1). The commit gate, worktree sweep and subagent save cleanup follow the same default. `delegation.py` gets `AUTOSAVE_QUIET_MINUTES` and `_committed_recently`; 4 new cases and 5 fixture updates in `checks/delegation.py`, 218 delegation checks pass.

Autosave build plan (#652): three steps (#653 code, #654 tests, #655 docs) and a systems doc `docs/4-systems/autosave.md`, waiting for aj's build approval; design choices 1A and 2A were approved.

Autosave proposal (no code yet): a page proposing autosave on by default only in cloud sessions and skipped within 5 minutes of a commit, waiting for aj's approval (`docs/plans/2026-11-30-autosave-cloud-only/`).

