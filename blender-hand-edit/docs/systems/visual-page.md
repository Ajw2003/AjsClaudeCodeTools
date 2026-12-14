# Visual page: demo run and screenshots

Plain summary: the visual page (design `docs/design/2026-12-13-hand-edit-visual-page-design.md`) needs real command output and four real Blender screenshots. This spec covers only how to make them: one headless demo run, then four window screenshots. The Manager builds the page itself. The plugin is never edited.

D = `C:\Users\aj\AppData\Local\Temp\claude\s\034152977122\scratchpad\demo` (scripts `make_demo.py`, `shot.py`; outputs `work/` and `out/` are made inside it).
B = `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`.

## 1. Demo run

Command (from any folder):
`"B" -b --factory-startup --python D\make_demo.py`

What the script does (read from `make_demo.py`): builds a test rig, a 2-clip motion ("wave", "reach") and a Cube + Cone model; runs each handedit command in its own Blender; moves the IK hand handle up 15 cm at frame 6; pulls one Cube corner up 50 cm; saves everything.

Done when all of these hold:
1. The output ends with the line `DEMO DONE`.
2. `D\out\log.json` exists and has exactly these keys: `anim_edit`, `anim_import_untouched`, `anim_import_edited`, `edited_summary`, `anim_edit_remake`, `check_fresh`, `mesh_edit`, `mesh_import`, `check_edited`, `marker` (the script also writes `ik_before`; extra key allowed).
3. The `exit` value of each command key is the one below (research `docs/research/2026-12-13-blender-hand-edit-commands.md`):

| Key | Exit | Why |
|---|---|---|
| anim_edit | 0 | success, section 1 |
| anim_import_untouched | 0 | success; every clip `unchanged` |
| anim_import_edited | 0 | success; the edited clip `CHANGED` |
| anim_edit_remake | 1 | refused: `anim-edit: <out> holds hand edits ... use --force ...` |
| check_fresh | 0 | no marker yet: `has no hand-edit marker; safe to overwrite` |
| mesh_edit | 0 | success |
| mesh_import | 0 | success: `mesh-import: 1 object(s) changed; wrote ...` |
| check_edited | 1 | `was hand-edited (...) and is unchanged since; do not overwrite it` |

`edited_summary` and `marker` hold data, not exit codes. Expected: `wave` changed true (frame 6 is inside frames 0-12); `reach` changed false; `marker` has format `handedit-mesh/1`, `objects_changed` 1.
If a value differs from this table, report it; do not adjust the table.

## 2. Screenshots

Run each from `D`, one at a time (each opens a real window, shoots after about 3.5 s, quits). Form:
`"B" <file> --factory-startup --python shot.py -- <png> <frame> <anim|mesh>`

| # | File | Frame | Mode | Output |
|---|---|---|---|---|
| 1 | `work/scene_before.blend` | 6 | anim | `out/anim_before.png` |
| 2 | `work/scene.blend` | 6 | anim | `out/anim_after.png` |
| 3 | `work/hero_edit_before.blend` | 1 | mesh | `out/mesh_before.png` |
| 4 | `work/hero_edit.blend` | 1 | mesh | `out/mesh_after.png` |

Done when, for each of the four: the PNG exists, is over 50 KB, and shows the rig (anim) or the cube (mesh). The size is checked by the implementation agent; what the picture shows is checked by eye by the Manager. A shot that fails either check is redone once, then reported.

## 3. If a script errors
The implementation agent may fix only `make_demo.py` and `shot.py` in D, never the plugin under `blender-hand-edit/`. Re-run the whole demo (step 1) after any change to `make_demo.py`, because it wipes `work/`. Report each fix made.
