# Design: two-approval loop
Date: 2026-12-13. Mode: standard. Size: full.

## 1 Intent
Remove lean-rules' zero-autonomy rule and the approval stop after every step, because it slows work down. Approval is needed only for the brainstormed design and once after the build. Built together with the brainstorming stage (D-BRAIN-1), so the gate is changed once.

## 4 Approaches
- Merge with the brainstorming-stage build (one gate edit, one bypass turn). Chosen (user).
- Two separate changes. Rejected: two gate edits.

## 5 Decided
- Loop: Research → Brainstorming → approval (design) → Documentation → Implementation → Review → approval (end). Research, documentation and implementation advance when their agent returns. (user)
- Between the approvals the Manager decides unclear points, logs each in docs/decisions-log.md and lists them at the final approval; it stops only if the answer would change the approved design or the action cannot be undone (deleting data, pushing to main, spending money). (user)
- Reviewer FAIL goes back to implementation automatically, up to 3 rounds; a 4th FAIL stops for the user. The final approval comes after a PASS and shows the verdict, the proof and the Manager's calls. (user)
- Unattended mode: `unattended on` anywhere in a message, for the rest of the session; `unattended off` ends it; a new session starts with it off; `run unattended` stops working. It skips both stops. (user)
- Kept: git safety, permission prompts, the gate's order checks, no source reads by the Manager, the bypass phrase. (user)
- Fail-round count is an optional 5th field of the gate's state line, written only when not 0, so old state files stay valid. (Manager's call)
- While the gate waits for the user after 3 failed rounds, every spawn but the tester is denied. (Manager's call)
- The EARLY and BRAIN-EARLY messages are dropped: "1" before anything is ready is usually an answer to a numbered brainstorming question, so it is silent. (Manager's call)

## 7 Builder check
Skipped: the user approved the design in chat in two parts and the lean-rules reviewer agent was not available (plugin disabled). Recorded as a gap in D-LOOP-18.
