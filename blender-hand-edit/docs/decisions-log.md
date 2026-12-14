# Decisions log

Append only. Source of the first entries: [design.md](design.md) sections 4, 5 and 7, approved by Eden (she/her). The Documentation agent's proposals are at the end and need Eden's approval.

## 2026-12-13 - Approach A: a Claude Code plugin
- Mode: standard
- Decided by: the user (Eden chose it)
- Decision: skill plus Python scripts run inside Blender. No Blender add-on or buttons in v1.
- Why: works in any project with one install; the loop does not need buttons.
- Options considered: B Blender extension with buttons; C both.
- Can be undone: yes

## 2026-12-13 - Location, scope, mesh import (design section 5)
- Mode: standard
- Decided by: the user
- Decision: repo Ajw2003/AjsClaudeCodeTools, folder `blender-hand-edit/`, branch `AjsAgent/blender-hand-edit`, one entry in `.claude-plugin/marketplace.json`; no push until Eden says yes. Scope: animations and meshes. Mesh import: the edited mesh replaces the generated model file.
- Why: Eden's choice.
- Options considered: none recorded.
- Can be undone: yes

## 2026-12-13 - Layout (design section 5)
- Mode: standard
- Decided by: the Manager (Manager's call)
- Decision: `blender-hand-edit/README.md`, `docs/`, `tests/`, `.github/workflows/blender-hand-edit.yml` (runs only the non-Blender test), `plugins/blender-hand-edit/` with `.claude-plugin/plugin.json` (0.1.0), `skills/blender-hand-edit/SKILL.md`, `scripts/handedit.py` and `scripts/handedit_lib/` (`common.py`, `anim_edit.py`, `anim_import.py`, `mesh.py`).
- Why: copies the lean-rules layout; CI has no Blender.
- Options considered: a step in `verify.yml` (the prompt-workshop way); rejected for an own workflow like lean-rules.
- Can be undone: yes

## 2026-12-13 - motion.json format `handedit-motion/1` (design section 5)
- Mode: standard
- Decided by: the Manager (Manager's call)
- Decision: fields as in design section 5 and [systems/anim-edit-import.md](systems/anim-edit-import.md); frames are pose-basis values; clip frame i is scene frame start+i; first and last frame are always pose keys; touching clips share the cut key and must agree within `tolerance_m`.
- Why: one format any generator's adapter can write.
- Options considered: none recorded.
- Can be undone: yes

## 2026-12-13 - anim-edit behaviour (design section 5)
- Mode: standard
- Decided by: the user (from the proof of concept); thresholds and details by the Manager
- Decision: six rules: one action `<Figure>_edit` keyed at pose keys with no NLA strips; extra keys at the worst frame of each stretch while drift exceeds `tolerance_m`, at most 30 rounds then an error; per handle an `IK_<name>` and `Pole_<name>` bone with a searched pole angle and the worst miss printed; touching clips share the cut key; hidden `<Figure>_untouched` copy with fake user, remake refused unless `--force`; markers, frame range, fps, continuous quaternion signs.
- Why: the loop worked for 18 PlunderSpell clips.
- Options considered: none recorded.
- Can be undone: yes

## 2026-12-13 - anim-import behaviour and thresholds (design section 5)
- Mode: standard
- Decided by: the user (behaviour); the Manager (thresholds: 0.002 rad, 0.2 mm)
- Decision: exit 2 when `bpy.data.version` is newer than `bpy.app.version_file`, naming the Blender to use; per clip and frame compare shown pose of `_untouched` and `_edit`; write `edited.json` format `handedit-edits/1` with `base_sha256`; the adapter refuses an edit whose hash no longer matches.
- Why: the user's wish: "I want what my keys show in blender".
- Options considered: reading raw F-curves; rejected.
- Can be undone: yes

## 2026-12-13 - mesh-edit, mesh-import, check (design section 5)
- Mode: standard
- Decided by: the Manager (Manager's call on details)
- Decision: as in design section 5 and [systems/mesh-edit-import.md](systems/mesh-edit-import.md): import by extension; hidden `_untouched` copies in `handedit_untouched`; marker `<model>.handedit.json` format `handedit-mesh/1`; `check` exits 1 when the marker matches the file.
- Why: stops a generator from silently overwriting a hand-edited model.
- Options considered: none recorded.
- Can be undone: yes

## 2026-12-13 - Tests and skill (design section 5)
- Mode: standard
- Decided by: the user (test list); the Manager (skill)
- Decision: five real-Blender-5.3 tests plus a plain-Python CI test; the skill covers make the edit file, how to write an adapter, import in the Blender she saved with, show changes and get approval, run `check` before overwriting.
- Why: prove both loops; teach Claude the workflow.
- Options considered: none recorded.
- Can be undone: yes

## 2026-12-13 - Builder check answers (design section 7)
- Mode: standard
- Decided by: the Manager (Manager's call on items 4, 5, 7, 8; items 1, 2, 3, 6 answered by Eden's earlier choices)
- Decision: 1 frames go straight to pose_bone channels with no conversion; edited.json loc/quat are the channels Blender shows, arm_quat/arm_head are `pose_bone.matrix`. 2 import reads every scene frame of every clip and a changed clip's `frames` has exactly the motion's frame count. 3 import reads the evaluated pose (`scene.frame_set` then `pose_bone.matrix`), never raw F-curves. 4 whatever Eden did to keys, import reads the shown pose; it fails (exit 1) only when the rig object, `<Figure>_edit` or `<Figure>_untouched` is missing; it sets action and slot itself. 5 mesh-import exports everything except the `handedit_untouched` collection; source actions are not carried and are warned about. 6 any edit counts, including adding or deleting faces. 7 the CI test compares plugin.json's version with origin/main when a file under `blender-hand-edit/plugins/` changed; a plugin missing on main passes. 8 the window test runs locally only; if no window can open it reports "not run" with exit code 3, never a pass.
- Why: see design section 7.
- Options considered: see design section 7.
- Can be undone: yes

## 2026-12-13 - Visual explainer page
- Mode: unattended
- Decided by: the Manager
- Decision: a published artifact page with real Blender 5.3 window screenshots and real command output, built by scratchpad demo scripts (not in the repo). Design: AjsClaudeCodeTools checkout `docs/design/2026-12-13-hand-edit-visual-page-design.md`.
- Why: the user asked for screenshots and a visual page showing what the plugin does and how.
- Options considered: a markdown doc with PNGs in the repo (rejected: adds binaries, not visual).
- Can be undone: yes

## 2026-12-13 - Review round 1 fixes
- Mode: unattended
- Decided by: the Manager
- Decision: fix F3-4, H1, M1, M2 (new test A8), M5 in one round, per AjsClaudeCodeTools checkout `docs/design/2026-12-13-hand-edit-review-fixes-design.md`. SKILL.md takes spec wording from skill.md:53-55. H1 tolerance 1e-4, loosened to the smallest of 1e-3/1e-2 that passes if the IK solve misses, with the measured error reported. file_has_edits gets a command parameter.
- Why: reviewer FINAL: FAIL, round 1 (docs/review.md).
- Options considered: fix only F3-4.
- Can be undone: yes

## Documentation agent proposals (need the user's approval)

Mode: standard. Date: 2026-12-13. Decided by: the Documentation agent proposal, needs the user's approval. Can be undone: yes (all are in the specs only; nothing is built).

- **P1 - Shown pose basis.** Design says edited.json `loc`/`quat` are "the same channels as Blender shows them" and that import reads through IK. A bone turned by IK never has those channels set by hand, so they are computed from the evaluated matrix: `basis = (parent.matrix @ parent_rest_inv @ rest).inverted() @ bone.matrix` (no parent: `rest.inverted() @ bone.matrix`). Assumes scale 1. Alternative: read `pose_bone.location` directly (wrong for IK bones).
- **P2 - Clip data stored in the scene.** `anim-edit` stores a JSON property `handedit` on the scene (clips, start, length, bones, `base_sha256`). `anim-import` then needs no `motion.json` and `base_sha256` is the hash at edit time. If import took the current `motion.json`, a regenerated motion would hide a stale edit.
- **P3 - `base_sha256` form.** SHA-256 of `json.dumps(round_floats(frames, 4), sort_keys=True, separators=(",", ":"))` in UTF-8, where `frames` is the clip's list exactly as in motion.json.
- **P4 - Exit codes.** 0 done, 1 refused or failed, 2 saved with a newer Blender, 3 window test not run, 64 bad arguments (argparse's default 2 would clash with the version code).
- **P5 - Version gate in both imports.** `mesh-import` also refuses with exit 2 (the anti-goal is about any import). The message names `Blender <major>.<minor>` taken from the first two numbers of the file-format version; true for 2.76 and 5.3 (research log Q2), not checked for later releases.
- **P6 - Default file names.** `anim-edit` writes to `--out`, else `blend_out` resolved against the motion file's folder. `anim-import` writes `<blend stem>.edited.json` next to the scene (design says "edited.json"; the stem keeps six scenes in one folder apart).
- **P7 - Figures in the scene.** `anim-edit` loads every object of `rig_blend`, keeps `rig_object` and its descendants, names the rig object the figure name, sets rotation Z to `radians(yaw_deg)` (Blender's counter-clockwise turn; the PoC's `-radians(yaw)` was its own convention) and tints child meshes' object colour.
- **P8 - Cut agreement test.** Touching clips agree when every bone's armature-space head differs by at most `tolerance_m` and every bone's turn by at most 0.002 rad.
- **P9 - Pole position.** Pole sits `|pole_offset|` away from the elbow along the elbow's actual bend direction; if the limb is nearly straight (bend under 0.01 m) it uses the last bend, else `pole_offset` normalised. The PoC used a fixed 0.35 (`anim_cutscene.py:474`).
- **P10 - Mesh matching and tolerances.** Objects match their copy by name; an added, deleted or renamed object counts as changed. UV tolerance 1e-5, transform tolerance 1e-5 (design gives only 0.1 mm for positions).
- **P11 - Mesh export target.** `--out` must keep the source's extension; export writes straight over the target with no backup or temporary file; a failed export tells the user to restore from version control. `.gltf` hash covers the `.gltf` only.
- **P12 - `check` details.** Runs under plain Python too; missing model: exit 0; unreadable marker: exit 1 (safe side); stale marker (file changed since): exit 0.
- **P13 - Extra plain-Python tests.** `test_plugin.py` also tests the pure functions of `common.py`, `check_model`, the CLI usage exit code, no top-level `bpy` import, and does the version-bump check itself (so CI runs exactly one command). The skill file is limited to 6,500 bytes.
- **P14 - Window test has two modes.** Inside Blender it writes a result file; run under plain Python it starts Blender, applies a 90 s timeout and turns the result into exit 0, 1 or 3. Needed because a timer cannot give a reliable process exit code and a machine with no display never fires the timer.
- **P15 - Overlap and gaps.** Overlapping clips of one figure are an error; a gap between clips is allowed.
- **P16 - edited.json header.** `blend` is the absolute path read; `blender_version` is the running Blender's `version_string`.
- **P17 - Quaternion signs in edited.json.** Continuous along the clip (first frame `w >= 0`), so an adapter never sees a sign flip.
- **P18 - Add-ons and animations.** `io_scene_fbx` and `io_scene_gltf2` are enabled in code if they are not (not verified whether `--factory-startup` enables them). Source animations are removed at import and never exported.
- **P19 - Finding the script.** The skill tells Claude to use `<skill folder>/../../scripts/handedit.py`; no plugin-root variable is assumed.

## 2026-12-13 - Curves do not smooth across keys (keep_edits_local)
- Mode: standard
- Decided by: the user
- Decision: keep anim_edit.keep_edits_local(), which sets auto_smoothing to NONE on every F-curve of the edit and untouched actions.
- Why: Blender 5.3 gives new curves CONT_ACCEL smoothing, so moving one key changed a neighbouring untouched clip by 1.8 mm (test A2 failed). Untouched clips must keep the generated motion exactly.
- Options considered: keep it; remove it and accept a few mm of drift in neighbouring clips; loosen the thresholds.
- Can be undone: yes
