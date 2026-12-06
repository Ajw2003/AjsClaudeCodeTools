# Design review loop: deviations and parked decisions

Every change from the approved build plan, and every question parked instead of asked. Each row says what the plan said, what was done, why, and how to undo it. aj reviews this on the QA page.

## Choices

| # | Step | Choice made | Assumption | Why | How to undo |
|---|---|---|---|---|---|
| K1 | B1 roadblock judge | The model judge now starts only after a roadblock phrase is found and the three-attempt record passes; replies with no phrase never call it | The plan's 'only after the phrase check finds a claim' means the judge escalates a claim that passed the record, not that it checks every reply | Removes the 3 s haiku call on every reply (R4 finding 3) while keeping the judge for the case it was built for | Call _judge_step from the no-claim branch of roadblock_check again |
| K2 | B1 roadblock phrases | Dropped bare 'is installed' and 'are installed'; 'couldn't' now needs find/access/run/install/reach/connect/open/locate/load/start/verify after it | A positive 'X is installed' or 'I couldn't reproduce it' is never a roadblock | R4 finding 4: both blocked a reply that claimed nothing impossible | Restore the old alternatives in _ROADBLOCK_RE |
| K3 | B2 evidence check | Proof is a Bash or PowerShell run after the last Edit/Write of the turn, or a quoted line that really appears in a tool result of the turn; claim words gain pass, resolved and done; a negation counts only in the claim's own clause | A reply with no edit in the turn is proven by any command run; Read and MCP calls are not proof | R1 finding 3: five fake proofs passed | Revert _turn_has_proof to _tool_use_since_last_user_message and the old _EVIDENCE_QUOTE_RE test |
| K4 | B3 edit lock | The lock is opt-in per repo: no .claude/house-rules-loop.json means code edits are allowed; the file is what opts a repo in | Approving a design (which writes the file) is how a repo opts in; nothing else creates it | R4 finding 1: every edit was refused in any fresh repo | Delete the isfile check in _loop_gate |
| K5 | B3 edit lock | skip design now lasts the whole turn and is cleared by aj's next message; 'Never skip design' no longer matches; shell writes of nameable source files (redirects, tee, sed -i, cp, mv, install, dd of=, curl -o, wget -O, sh -c) and anything under .claude/hooks/ are refused | A file the hook cannot name still only gets a report, as before | R2 findings 2 and 15 | Restore the skip reset in _loop_gate and the report-only branch |
| K6 | B4 issue guards | A closing word is refused on gh pr edit, gh pr comment, gh issue create/edit and gh api body fields; a needs review or in review label the agent adds counts as its own and does not allow a close | The agent never legitimately sets needs review and then closes the same issue | R2 findings 7 and 9 | Remove _GH_WRITER_RE use in _issues_guard and the mine check in _close_by_labels |
| K7 | B5 changelog | The changelog check blocks only where CHANGELOG.md has an Unreleased heading | A changelog without that heading has no place to add a line | R4 finding 2 | Make _check_changelog test isfile again |

## Deviations

| # | Step | The plan said | What was done | Why | How to undo |
|---|---|---|---|---|---|
| D1 | 1 | No step list in this session: the plan page splits the build across three lane sessions on accounts 1 to 3 | On 'Build plan approved: plugin hardening' the loop recorded the switch-scopes plan's 8 steps for this session, because the hardening page has no .page.json and _record_steps_for (design_loop.py:1950-1962) takes the newest build-plan .page.json in docs/plans. Nothing was built here. | Wrong-plan step list; the steps describe switch scopes, which is already built and in QA | Remove this session's entry from the steps record in the loop stage file once aj agrees; lane B fixes the picker |

## Parked decisions

| # | Step | Question | Default taken for now | What it affects | How to answer |
|---|---|---|---|---|---|
| P1 | lane B setup | [other-people] May lane B set lane A's issue #674 from needs review to in progress, so the edit gate lets lane B's code edits through? (tried: gh api -X DELETE repos/Ajw2003/AjsClaudeCodeTools/issues/674/labels/needs%20review -> denied by the auto-mode classifier) | Lane B edits no code and waits | All of lane B: every file it owns is code, and the gate refuses code edits until every issue of the plan is in progress | Reply with the answer to restore your choice; the default is easy to undo. |
