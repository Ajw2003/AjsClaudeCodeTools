# Open questions

Reply with the letters, e.g. `Q1 b, Q2 a`. The suggested option is marked.

**Q1. Agent default models.** Decision 13 chose research Haiku, documentation Sonnet, implementation Sonnet, reviewer Opus. You also said you normally want "Opus as orchestrator, Sonnet for the rest, Haiku for repetitive tasks", which would put the reviewer on Sonnet and research on Sonnet.
- a) Keep decision 13: research haiku, documentation sonnet, implementation sonnet, reviewer opus, helper haiku. **(suggested: it is what you chose, and you can override per run)**
- b) Usual preference: research sonnet, documentation sonnet, implementation sonnet, reviewer sonnet, helper haiku.
- c) Other: name each.

**Q2. New prompt during an unattended run, without "run unattended".**
- a) Unattended mode continues until the original goal is done; the new prompt is treated as extra instructions for that goal. **(suggested: matches "lasts until that prompt's goal is done")**
- b) Any new prompt without the phrase switches back to standard mode.

**Q3. Branch name for git-guard's "main" block.**
- a) Only a branch named exactly `main`. **(suggested: what you said)**
- b) `main` and `master`.

**Q4. CI trigger.** The workflow runs on pull requests and pushes to `main`, not on every push.
- a) Leave triggers as they are; lean-rules tests run on every pull request. **(suggested: no effect on other suites)**
- b) Run the whole workflow on every push to any branch (affects all suites).

**Q5. "Open source first" detail.** The rules text says "Open source first. Paid comes last; each step down needs a reason."
- a) Keep it short as is. **(suggested: fits the 3,000 target)**
- b) Add the full ladder (local open source → cloud open source → local free closed → cloud free closed → paid), about 110 more bytes.

**Q6. If Claude treats the rules text as suspicious** (imperative hook text can trigger prompt-injection defences; not observed yet):
- a) Leave as is and only change if seen in the live check. **(suggested)**
- b) Rewrite now as factual statements ("The user wants…").
