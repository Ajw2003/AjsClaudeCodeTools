# blender-hand-edit

A Claude Code plugin. Every animation or 3D model Claude makes with Blender also gets a `.blend` file you can tune by hand, and an import that brings your edits back exactly.

- Commands: `anim-edit`, `anim-import`, `mesh-edit`, `mesh-import`, `check` (see `plugins/blender-hand-edit/scripts/handedit.py`).
- Needs Blender 5.3 or newer. Run: `blender -b --factory-startup --python plugins/blender-hand-edit/scripts/handedit.py -- <command> <arguments>`.
- Docs: [docs/landing.md](docs/landing.md). Specs: `docs/systems/`.
- Tests: `python blender-hand-edit/tests/test_plugin.py` (plain Python, runs in CI); `blender -b --factory-startup --python blender-hand-edit/tests/run_blender_tests.py`; `python blender-hand-edit/tests/window_autokey_test.py` (opens a real Blender window, local only).
