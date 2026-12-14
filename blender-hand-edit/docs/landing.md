# blender-hand-edit

## What this is
A Claude Code plugin. Whenever Claude generates an animation or a 3D model with Blender, in any project, it also makes a Blender file the user can tune by hand. After the user saves, an import brings her changes back exactly as her keys or vertices show them in Blender. A skill teaches Claude the loop. Written for Eden (she/her). Design approved 2026-12-13; nothing is built yet.

## Status
- F1 animation loop: 0%
- F2 mesh loop: 0%
- F3 skill: 0%
- F4 CI: 0%

(Copied from [roadmap.md](roadmap.md).)

## Where everything is
| Path | What |
|---|---|
| [design.md](design.md) | The approved design. Do not change decisions. |
| [roadmap.md](roadmap.md) | Features, done-criteria, percent. |
| [systems/anim-edit-import.md](systems/anim-edit-import.md) | Animation commands, JSON formats, functions, tests A1-A7. |
| [systems/mesh-edit-import.md](systems/mesh-edit-import.md) | Mesh commands, `check`, functions, tests M1-M7. |
| [systems/skill.md](systems/skill.md) | Outline of `SKILL.md`. |
| [systems/ci.md](systems/ci.md) | plugin.json, marketplace entry, workflow, tests P1-P9, window test. |
| [decisions-log.md](decisions-log.md) | Every decision; proposals P1-P19 await Eden. |
| [learnings.md](learnings.md), [CHANGELOG.md](CHANGELOG.md), [handoff.md](handoff.md) | Lessons, changes, pickup note. |
| `../plugins/blender-hand-edit/` | The plugin (to be built). |
| `../tests/` | `test_plugin.py`, `run_blender_tests.py`, `window_autokey_test.py` (to be built). |

## How to run, test and build
- Blender 5.3: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`.
- Run a command: `blender -b --factory-startup --python <plugin>/scripts/handedit.py -- <command> ...` with command one of `anim-edit`, `anim-import`, `mesh-edit`, `mesh-import`, `check`.
- CI test (plain Python, no Blender): `python blender-hand-edit/tests/test_plugin.py`.
- Blender tests: `blender -b --factory-startup --python blender-hand-edit/tests/run_blender_tests.py`.
- Window test (needs a display): `blender --factory-startup --python blender-hand-edit/tests/window_autokey_test.py -- <result.json>`, or `python blender-hand-edit/tests/window_autokey_test.py` to get an exit code (0 pass, 1 fail, 3 not run).
- Build: nothing to compile. Branch `AjsAgent/blender-hand-edit`; no push until Eden says yes.
