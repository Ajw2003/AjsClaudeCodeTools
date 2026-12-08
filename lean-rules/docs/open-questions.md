# Open questions

Reply with letters, e.g. `Q1 b, Q2 a`. Suggested option marked.

**Q1. Agent default models.** Decision 13: research Haiku, documentation Sonnet, implementation Sonnet, reviewer Opus. Your usual preference ("Opus orchestrator, Sonnet for the rest, Haiku for repetitive tasks") would make reviewer and research Sonnet.
- a) Keep decision 13; helper haiku. **(suggested: you chose it; override per run)**
- b) Research, documentation, implementation, reviewer all sonnet; helper haiku.
- c) Other: name each.

**Q2. New prompt during an unattended run, without "run unattended".**
- a) Unattended continues until the original goal is done; the new prompt is extra instructions. **(suggested: matches "lasts until that prompt's goal is done")**
- b) Any new prompt without the phrase returns to standard mode.

**Q3. Branch name for git-guard's block.**
- a) Only `main`. **(suggested: what you said)**
- b) `main` and `master`.

**Q4. CI trigger.** The workflow runs on pull requests and pushes to `main`.
- a) Leave triggers; lean-rules tests run on every pull request. **(suggested: no effect on other suites)**
- b) Run the whole workflow on every push (affects all suites).

**Q5. "Open source first" detail.** Now: "Paid comes last; each step down needs a reason."
- a) Keep short. **(suggested: fits 3,000)**
- b) Add the full ladder (local open source → cloud open source → local free closed → cloud free closed → paid), about 110 more bytes.

**Q6. If Claude treats the rules text as suspicious** (imperative hook text can trip prompt-injection defences; not yet observed).
- a) Change only if seen in the live check. **(suggested)**
- b) Rewrite now as factual statements ("The user wants...").
