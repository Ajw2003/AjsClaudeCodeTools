---
name: launch-shorts-plan
description: Use when aj wants a YouTube Shorts (or TikTok/Reels) plan for a game or project launch - picks a clip for every day from the project's git history, then delivers a calm, visual, autism/ADHD-friendly page and a tracker Sheet. Trigger phrases - "shorts plan", "launch videos", "video plan for <game>", "make the launch page".
---

# Launch Shorts plan

Delivers two things every time: a **page** built from `templates/launch-plan.html`, and a **Sheet** with the same rows.
The page never changes shape between plans. Only its plan JSON changes. Reference plan (aj liked it, Dec 2026):
`templates/examples/plunderspell-rockskipping-2026-12.json`, built as `templates/examples/plunderspell-rockskipping-2026-12.html`.
Builder: `scripts/build_page.py` (beside this skill's folder, at `${CLAUDE_PLUGIN_ROOT}/scripts/build_page.py`).

## Steps

1. **Gather, asking only what is missing.** Projects (name + repo URL), launch date or first posting day, number of days
   (default 30), Shorts per day (default one per project), store page status (Steam Coming Soon live yet?).
   Never promise views: say plainly that no formula guarantees them, and that the plan is test, measure, repeat.
2. **Read each repo's history, read-only.** `git clone --filter=blob:none --no-checkout <url>` (history, no files), then
   `git log --all --date=short`, branches, README. Look for: bug fixes whose subject describes something visibly broken
   (film `HASH~1`, the commit before the fix), first versions of a feature (film it next to today), art or look passes,
   features only on branches (name the branch). Every "what it shows" is inferred from a commit message: mark the risky ones
   "check in Unity first" in the note field. Never check out, build or push in the user's repo.
3. **Research, cited.** Search for current Shorts practice (hook in the first seconds, length, loops) and for any reference
   launch aj names. Check who made it and whether "from zero" is true before using it as a model.
4. **Write the plan JSON** in the shape of the reference file. Keys:
   - `title`, `subtitle`, `start` (YYYY-MM-DD, day 1), `days`, `storageKey` (unique per plan), `checkDays` (analytics days).
   - `projects`: `name`, `color`, `tint`, `tintDark` (one fixed colour per project, never reused for anything else).
   - `phases`: `name`, `from`, `to`, `why`. Default four: weird hooks (bugs) -> then vs now -> how it works + votes -> countdown.
   - `shorts`: `[day, projectIndex, hook, whatToFilm, before, now, note]`. `before`/`now` are a hash, `HASH~1`,
     `HASH (branch NAME)`, `latest build` or `""`. Hook = the words on screen in the first 2 seconds.
   - Optional sections (left out = hidden): `beats` `[time, name, what, why, widthPercent]`, `sessionsIntro` + `sessions`
     `[name, days, what]`, `store` (`title`, `intro`, `timeline [[label, flex]]`, `steps [[bold, rest]]`, `why`),
     `lessons` (`title`, `warning`, `items [[title, what, you]]`), `footer`.
   Every phase, beat and step carries a `why`: aj wants the reason behind everything.
5. **Build and check.** `python "${CLAUDE_PLUGIN_ROOT}/scripts/build_page.py" plan.json page.html`. It refuses a broken plan
   and says why in plain words; fix the JSON, never the template. `--selftest` checks the builder itself.
6. **Sheet.** One row per Short: Day, Date (`=$B$1+A7-1` from a start cell, so changing one cell moves every date), Project
   (dropdown in the project colours), Phase, Hook, What to film, Before (git), Now (git), Done (checkbox), Views 48h, Notes.
   Above the table: start date, launch date, how to film a "before", the end-of-Short call to action.
7. **Publish the page as an artifact** and give aj both links. Say what was not checked (clips not run in Unity).

## Rules for the page (do not change the template for one plan)

- Plain words, short sentences, one idea per card. One day open at a time, with Prev/Next and arrow keys.
- Fixed colour meaning: each project its own colour, yellow = now / check this, green = done.
- Atkinson Hyperlegible body, Lexend headings, reduced motion respected, 44px targets, light and dark.
- Ticks save in the browser only; the Sheet is the master copy. Say so on the page (the template already does).
- If the template itself must change, change `templates/launch-plan.html`, rebuild the reference example, and run `--selftest`.
