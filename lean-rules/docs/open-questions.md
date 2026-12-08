# Open questions

Loop enforcement (`systems/loop-enforcement.md`). Each: lettered options, one marked suggested.

Q1. The rules text needs one sentence (173 bytes) so the Manager knows option 1 is "Approve" and that hooks enforce the loop; test R2's 3,000-byte limit must change.
- A) Approve the sentence; raise R2 to 3,200 (suggested).
- B) Approve the sentence; keep 3,000 by cutting other words from the approved text.
- C) No rules-text change: approval is then only the word `approved` (drops the numbered pick of decision 3).

Q2. A new session, or a `/clear` if it gives a new session id (unverified), starts at Research; the user can only pass one turn with the bypass phrase.
- A) Do nothing now; watch live check 11 first (suggested).
- B) Add a typed phrase `lean-rules: stage <research|documentation|implementation|review>` that sets the stage.

Q3. The visual-check skill spawns the reviewer during Implementation.
- A) Allow `reviewer` in Implementation and Review (suggested).
- B) Only in Review (the visual-check skill then stops working in Implementation).

Q4. When does the unattended flag end?
- A) When the reviewer returns without `FINAL: FAIL` (suggested; keeps Q2 a).
- B) At the next prompt without the phrase (a background-agent report would end it mid-run).
- C) Only a new session.

Q5. Bypass phrase.
- A) `lean-rules: bypass this turn` (suggested).
- B) `gate off this turn`.
- C) The user's own words.

Q6. Where may `helper` run?
- A) Implementation only (suggested; it edits code).
- B) Any stage.

Q7. Shell strictness. Interpreters and build tools (`python`, `node`, `npm`, `dotnet`) are not blocked, so the Manager can run tests.
- A) As specified (suggested).
- B) Also refuse interpreters that name a source path (blocks running tests; the Manager must use the Implementation agent).
