# Lane C: where each of the 21 review findings landed

Issue #677 (Part of #676). Rule files are under `claude-house-rules/plugins/house-rules/rules/`. aj approved all 21 findings (option 1A) and option 2A on 2026-12-06. A line number is on the branch `AjsAgent/gifted-franklin-3r0xwh` after the #677 build.

| # | Finding | Where it landed |
|---|---|---|
| 1 | Ask or decide? | `clear-writing.md:13` |
| 2 | Rewrite approval names no phrase | `house-rules.md:109` names "Rewrite approved: <file>"; the guard does not accept it yet (request 4 in `docs/qa/plugin-hardening/lane-c-requests.md`) |
| 3 | Commit rule: heading and body disagree | `house-rules.md:99` |
| 4 | Credit rule against default trailers | `house-rules.md:99` |
| 5 | Machine rule: whose budget? | `house-rules.md:7`; the plugin-cache code fix is request 7 |
| 6 | "Announces" is not what happens | `house-rules.md:37`; the wait rule is its own section at `house-rules.md:39` |
| 7 | Two labels for "I need aj" | `house-rules.md:50` (the list lives in `show-dont-tell.md`; NEEDS YOU stays as the roadblock record's name) |
| 8 | Evidence rule covers every claim | `house-rules.md:46` |
| 9 | Page delivery: rule and check disagree | `show-dont-tell.md:9` says publish, link and also send the file (choice 2A); no check changes |
| 10 | Design lock leaves the rules open | Not in the rule text; request 5 for lane B's edit lock |
| 11 | Three rules restate the Evidence rule | `house-rules.md:46`; the Shim and Reported update sections are gone, `rules/checks.json` updated |
| 12 | Green suite: cryptic phrases | `house-rules.md:58` (kept "touched twice" because a check pins it) |
| 13 | Issues rule: three vague phrases | `house-rules.md:94`; the switch moved to `docs/4-systems/production-profile.md` |
| 14 | Docs rule: which repos? | `house-rules.md:20` |
| 15 | Long-form rule: what is an essay? | `house-rules.md:24` |
| 16 | Artifact rule against the scratchpad | `house-rules.md:86` |
| 17 | Destructive rule contradicts itself | `house-rules.md:104` |
| 18 | Standards: two soft spots | "unless it is a constant I measured" at `house-rules.md:77`; "fail with a clear message" at `standards/coding-philosophy.md:32`; the same edit in aj's source repo is request 2 |
| 19 | Delegation rule against the tool's default | `house-rules.md:81` |
| 20 | Six handover items load twice | Issue #679 (waits for the sync) |
| 21 | Plan text runs ahead of the code | Issue #679 (recheck against the merged code) |

Choice 2A (publish the page and also send the file) is the sentence at `show-dont-tell.md:9`.
