# Enforcement review, 2026-12-06 (in progress)

Asked by aj through `/house-rules:review`: contradictions, rules with no enforcement, enforcement that lets
forbidden actions through, and day-to-day cost compared with a plain Claude session; grilled, then a build
plan of fixes. Scope decision K1 (`docs/qa/enforcement-review/ledger.md`): four themed reviewers in place of
158 six-file batches. Each finding below says who found it and whether the main session re-ran it.

## Reviewer 1: rules 1 to 12 (sonnet, codebase mode)

Re-run by the main session marks: **confirmed** (re-ran, same result), **challenged** (evidence against),
**not re-run**.

| # | Sev | Finding | Re-run |
|---|-----|---------|--------|
| 1 | high | The long-runner wait deny matches any word in a command: `echo pytest is great` and `grep -n foo scripts/verify.py` are denied, and the message calls a foreground command "background". | **confirmed**: both denied with `run_in_background` false; the guard also refused the main session's own test command for containing those words. |
| 2 | high | `nohup npm run build ... &` and `setsid npm run build &` escape the wait timeout; only the tool's `run_in_background` flag is checked. | **confirmed**: both ALLOWED in the foreground, denied with the flag. |
| 3 | high | The evidence check accepts any proof: an unrelated Read, a made-up fenced block, a bare "exit 0"; misses "pass" and "resolved"; a "not" earlier in the sentence switches it off. | **confirmed**: control "The bug is fixed." with no tool is flagged; all five dodges are not. |
| 4 | high | "A non-blocking check still announces it ran" contradicts harvest, docstiers and handover, which are silent by design (`docs.py:760-781`). | not re-run (code comment quoted by reviewer). |
| 5 | medium | `except Exception: pass` in shipped code (`bigfiles.py:407-408`, also 84, 231, 368); nothing checks the rule on the plugin's own code. | not re-run. |
| 6 | medium | Long-form comment harvest: misses MultiEdit and shell writes, exempts a top-of-file essay, never checks the move happened. | **challenged in part**: this session has no MultiEdit tool (Edit, Write, NotebookEdit only), so the MultiEdit half is low. The shell-write half stands. |
| 7 | medium | The visual check covers only after-screenshots, not before; skips `.cs`/`.ts` UI; misses shell writes. | shell-write half stands; MultiEdit half challenged as in 6. |
| 8 | medium | MultiEdit absent from the PreToolUse matcher. | **challenged**: no MultiEdit tool exists in this session; low. |
| 9 | medium | docstiers checks file existence only; "write to the tier that changed" and "a reversal gets a Decisions.md entry" are unenforced. | not re-run. |
| 10 | medium | The machine record lives in the versioned plugin cache (`rules/environment.md`), so every plugin update starts from nothing. | not re-run. |
| 11 | medium | `rules/checks.json` lists a section that no longer exists ("Roadblocks are mine to clear") as unenforced, though the roadblocks hook works. | not re-run. |
| 12 | low | The stale-memory scan has one pattern; the rule promises all house rules. | not re-run. |
| 13 | low | Six rules have no enforcement, as `checks.json` says; a "compiles" claim with no compiler run is checkable. | not re-run. |
| 14 | low | On a retried Stop, notes go only to aj, never to the model. | reviewer marked untested. |

## Main session measurements (day-to-day cost)

- Hook time per tool call, installed 2.96.0, median of 3: pretool 0.09 to 0.10 s, posttool 0.13 s, Stop
  handover 0.15 s, roadblocks 0.10 s, UserPromptSubmit scope 0.10 s.
- Session start: 22,800 characters injected (inject 9,140; showrule 5,680; standards 3,761; profile 2,178;
  pickup 2,041), about 5,700 tokens at 4 characters a token. `pickup` takes 1.12 s.
- End-of-reply blocks: 3 in this session's 117 replies. No other session record is on this machine, so the
  rate across sessions is not measured.

## Reviewer 2: rules 13 to 25, show-dont-tell, clear-writing, guard bypasses (sonnet, codebase mode)

Tested by piping hook payloads into `scripts/hook.py` in throwaway repos (r on `main`, r2 on `AjsAgent/y`,
r3 in the Design stage). Re-run marks as above.

| # | Sev | Finding | Re-run |
|---|-----|---------|--------|
| 1 | high | The page rule says a missing page "keeps blocking, up to three"; the code only reports, once per aj message (`design_loop.py:3503`); the Stop text at `:3547` repeats the false claim. | **confirmed** in this session: the 316-word reply got "page checkpoint (report only, #309)". |
| 2 | high | The design-loop lock does not refuse shell writes of source: `cp`, `mv`, `dd`, `curl -o`, `sh -c 'echo > src.py'` pass silently, `sed -i` gets a report-only note (`design_loop.py:2112-2119`). `.claude/hooks/*.py`, `docs/*.html` and `.json` are open. | not re-run; the report-only text is quoted from code. |
| 3 | high | The unlock phrases in the rule ("Idea A approved", "approved 1A 2C", "design loop off" on its own line) do nothing; only "Design approved: …" and "Build plan approved: …" work. | **confirmed**: "Idea 3 approved" does not match `_LOOP_DESIGN_RE` (tested earlier this session). |
| 4 | high | Force push goes through, with an outright `allow` that skips Claude Code's own prompt: `git push -fu`, `-uf`, `+branch`, `+HEAD`, `+refs/heads/*`. | **confirmed**: `-fu` allow, `+AjsAgent/y` allow, `--force` deny. |
| 5 | high | Commit or merge on `main` through a git alias (`git ci`), a Python subprocess, `git pull`, `commit-tree`, `update-ref`, a tab between words, `gh pr merge`, `gh api …/merge`, MCP `merge_pull_request` (no PreToolUse check), MCP writes to `refs/heads/main`. | **confirmed** for `git ci` and the Python subprocess (both silent allow; plain `git commit` denied). |
| 6 | high | Deletes and overwrites that skip the guard: Python `os.remove` and `shutil.rmtree`, `\rm`, quoted `rm`, `xargs rm`, `shred`, `rsync --delete`, `mv x /dev/null`, `echo > tracked`, `cp /dev/null`, `dd`, `sed -i`, `git reflog delete`, `gc --prune=now`. | **confirmed** for `os.remove` and `echo hi > a.txt` (silent allow). |
| 7 | high | "Closes #N" is refused only on `gh pr create`; `gh pr edit`, `gh api` pulls, MCP create and update PR, and commit messages pass. | not re-run. |
| 8 | high | No local-path check exists, though `checks.json` maps the rule to `guardgithub`; `/home/…` and `C:\Users\…` in PR and issue bodies pass. | not re-run. |
| 9 | high | The issue-close guard can be satisfied by the agent: it can add `needs review` itself, or clear the milestone, then close; GraphQL `closeIssue`, `gh issue delete` and `gh api -X DELETE` pass. | not re-run. |
| 10 | high | `gh api -X DELETE …/git/refs/heads/main` and `gh repo delete` pass. | not re-run. |
| 11 | high | The full-rewrite guard treats any untracked file as "mine" (a user's notes, a git-ignored `.env`), follows symlinks onto tracked files, and never sees shell writes (`cat >`, `echo >`). | not re-run. |
| 12 | medium | Claude credit gets in through `commit --file=`, `-t`, `-F -`, `$(cat …)`, `merge -m`, `tag -m`, `gh api …/git/commits`, and the committer-name variable. | not re-run. |
| 13 | medium | A hand-typed `<!-- house-rules make_page -->` comment skips the page-basics check; pages written from the shell are never checked. | not re-run. |
| 14 | medium | In Build, writing `disableAllHooks` or disabling the plugin in the project or user settings file passes; only a literal switch key is refused. | **partly**: in the Design stage the edit lock refused it; the reviewer's Build-stage result was not re-run. |
| 15 | medium | "Never skip design!" unlocks the lock (`_LOOP_SKIP_RE`, `design_loop.py:414`). | not re-run. |
| 16 | medium | The issues gate is set only from an ExitPlanMode plan, never from an approved plan page, and never sees shell writes. | not re-run. |
| 17 | medium | The clear-writing rule says replies are checked; they are not unless the editor switch is on. REST issue-create skips the section check. | not re-run. |
| 18 | medium | The six-item command handover is reminder-only and fires on compliant replies too. | not re-run. |
| 19 | medium | On the agent's own branch: `git add -A`, `commit -am`, `rebase --continue` (finishing aj's work), `branch -d`, `branch -m` and `tag -d` pass. | not re-run. |
| 20 | medium | The artifact-location check matches folder names, not the project root: `/root/notes/x.md` passes, `<project>/temp/x.md` is flagged. | not re-run. |
| 21 | medium | The rule says "one at a time, max two"; the cap allows two at once; agent types are not enforced. | not re-run. |
| 22 | low | The `no safe way:` escape is self-certified by the agent. | not re-run. |
| 23 | low | `checks.json` holds a stale key and leaves `show-dont-tell.md` and `clear-writing.md` unmapped. | matches reviewer 1, finding 11. |
| 24 | low | An exempted git write returns `allow`, which hides Claude Code's own prompt (this is why 4 and 5 run unprompted). | follows from 4. |

## Main session: grill notes

- **Text matching is the root cause of most high findings.** Every main-branch, force and delete guard
  reads the command's text, so each new spelling (alias, subprocess, `+` refspec, tab) is a new hole, and
  ordinary words in harmless commands cause false refusals. This session hit five: `grep … verify.py`
  twice (wait guard), a test script and this report's own append naming the settings file and a switch
  key (switch guard), and a script naming the plugin settings (art-pipeline's guard).
- **Git's own hooks are unused.** The only mention is a check that blocks `-c core.hooksPath`
  (`scripts/checks/safe_git.py:1831`). A `pre-commit` and `pre-push` hook would stop commits on `main` and
  force pushes on every route (alias, Python, a GUI), because git itself runs them. GitHub branch
  protection would do the same for server-side merges.
- **Reviewer 3 dropped** (decision K2): reviewer 2 already tested the guard bypasses.
