# video-launch

STATUS: v0.1. One skill, `launch-shorts-plan`: a day-by-day plan of short videos for a launch, built from the project's
git history, delivered as a page and a Sheet.

| Path | What it is |
| --- | --- |
| `plugins/video-launch/skills/launch-shorts-plan/SKILL.md` | The steps Claude follows |
| `plugins/video-launch/templates/launch-plan.html` | The page. Shared by every plan; only its plan JSON changes |
| `plugins/video-launch/templates/examples/plunderspell-rockskipping-2026-12.json` | The reference plan (Plunderspell + Rock Skipping, Dec 2026) |
| `plugins/video-launch/templates/examples/plunderspell-rockskipping-2026-12.html` | That plan, built. Open it in a browser |
| `plugins/video-launch/scripts/build_page.py` | Checks a plan JSON and builds the page. `--selftest` checks itself |

Build a page: `python video-launch/plugins/video-launch/scripts/build_page.py plan.json page.html`.
