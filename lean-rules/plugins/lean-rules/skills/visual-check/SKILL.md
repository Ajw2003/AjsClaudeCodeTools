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
