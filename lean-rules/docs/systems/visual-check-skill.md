# System: visual-check-skill

Status: specified, not built (0%). Roadmap row: F8.

## In plain words

When work changes how something looks (a web page, an app screen), Claude takes pictures of it
(screenshots) at phone size and desktop size, in light colours and dark colours. That is four pictures
per page. The reviewer agent then looks at each picture and says pass or fail for each thing the page
must get right. There is no automatic "fix and try again" loop: the reviewer reports, and the normal
Iteration Loop decides what happens next.

## Files

| File | Size budget |
|---|---|
| `lean-rules/plugins/lean-rules/skills/visual-check/SKILL.md` | ≤ 2,400 bytes |

## SKILL.md (exact text)

````markdown
---
name: visual-check
description: Check visual work with screenshots at phone and desktop size, light and dark, judged by the lean-rules:reviewer agent. Use for any change to how a page or screen looks.
---

# Visual check

1. Criteria first. Before building, write `docs/visual/<feature>/criteria.md`: one numbered line per thing that must be true, for example `V1. The Save button is fully visible at phone size.`
2. Build the change.
3. Take four screenshots per page into `docs/visual/<feature>/<YYYY-MM-DD>/`:
   - `phone-light.png` and `phone-dark.png` at 390 x 844 pixels,
   - `desktop-light.png` and `desktop-dark.png` at 1440 x 900 pixels.
4. Web pages: use Playwright (open source). Run `npx playwright screenshot --help` first and use the flags it lists for viewport size and colour scheme. Other apps: use the platform's own screenshot tool. No tool available: say "visual check not done" and why. Never claim it looks right without pictures.
5. Spawn `lean-rules:reviewer` with: the criteria file path, every image path, and this instruction: "Use the Read tool to look at every image. For each criterion write `V<n>: PASS|FAIL - <what the image shows> - <image path>`. A doubt is a FAIL. End with `VISUAL: PASS` only if all pass, else `VISUAL: FAIL`."
6. Save the reviewer's reply unchanged as `docs/visual/<feature>/<YYYY-MM-DD>/review.md`.
7. Show the user the result: the verdict, the failed criteria in plain words, and the image paths. Do not loop to fix automatically; fixes go through the normal steps.
````

## Edge cases

| Case | Result |
|---|---|
| Page has no dark mode | Still take the dark pictures; a criterion can say "dark mode not supported, page stays readable" |
| Feature has no screen (a script) | Skill not used |
| Playwright not installed and cannot be installed | "visual check not done" with the reason; the reviewer marks visual criteria FAIL |
| Unattended mode | Same steps; no question to the user |

Unverified: the exact Playwright CLI flag names for viewport and colour scheme. Running
`npx playwright` to check was refused by this session's permission classifier (it downloads a
package). That is why step 4 tells Claude to read `--help` first instead of naming flags.

## How it is tested

In `lean-rules/tests/test_lean_rules.py`:

- V1: file exists with `name: visual-check`, description ≤ 300 characters.
- V2: contains `390 x 844`, `1440 x 900`, `phone-light.png`, `phone-dark.png`, `desktop-light.png`,
  `desktop-dark.png`, `lean-rules:reviewer`.
- V3: does not contain the words `round 2`, `max_rounds` or `loop until` (no automatic fix loop).
- V4: size ≤ 2,400 bytes.

## Size and speed budget

- About 180 characters of description in context. 0 ms hook time.

## Sources

- The user's decision 14a (research log F; gate page question 14).
- Old skill used for wording: `claude-house-rules/plugins/house-rules/skills/visual-loop/SKILL.md`
  (separate reviewer, one line per criterion, "a doubt is a FAIL").
