# visual-check-skill (F8)

Status: specified, 0%.

## Plain summary

For work that changes how something looks, Claude takes four screenshots per page (phone and desktop size, light and dark colours). The reviewer agent looks at each and says pass or fail per criterion. No automatic fix-and-retry loop: results go back through the normal steps.

## Files

`lean-rules/plugins/lean-rules/skills/visual-check/SKILL.md` — ≤ 1,800 bytes.

## SKILL.md (exact)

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

Measured: 1,527 bytes.

## Edge cases

- No dark mode: still take dark shots; a criterion may say "stays readable".
- No screen (a script): skill not used.
- No screenshot tool installable: "visual check not done" + reason; reviewer marks visual criteria FAIL.
- Unattended: same steps.

Unverified: Playwright's exact flag names (running `npx playwright` here was refused by the session's permission classifier, as it downloads a package). Hence step 4 reads `--help` first.

## Tests

- V1 `name: visual-check`, description ≤ 300 chars.
- V2 contains `390 x 844`, `1440 x 900`, `phone-light.png`, `phone-dark.png`, `desktop-light.png`, `desktop-dark.png`, `lean-rules:reviewer`.
- V3 does not contain `max_rounds`, `round 2`, `loop until`.
- V4 ≤ 1,800 bytes.

## Budget

~180 chars of description in context; 0 ms.

## Source

User decision 14a.
