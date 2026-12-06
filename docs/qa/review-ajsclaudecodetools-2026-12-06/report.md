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
