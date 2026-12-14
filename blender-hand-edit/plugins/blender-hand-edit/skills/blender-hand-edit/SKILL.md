---
name: blender-hand-edit
description: Use whenever you generate an animation or a 3D model with Blender (bpy or headless Blender), in any project. Also make a Blender edit file the user can tune by hand, wait for her, then import her changes back exactly with the blender-hand-edit commands (anim-edit, anim-import, mesh-edit, mesh-import, check).
---

# Blender hand edit

Every animation or model you generate gets a Blender edit file. The user tunes it by hand and her changes come back exactly. Never use an edit before she approves it. "The user" is whoever works with you; the PlunderSpell example below names Eden.

## The command

Script: `<skill folder>/../../scripts/handedit.py`. Run: `blender -b --factory-startup --python <that path> -- <command> <arguments>`. `blender` is the Blender the user saves with; on Windows `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`.

Exit codes: 0 done, 1 refused or failed (read the message), 2 the file was saved with a newer Blender (exit 2), 64 bad arguments. `check` also runs as `python <script> check --model <path>`.

## Animation, step by step

1. Generate the motion as usual. Write `motion.json` through the project's adapter (below). Format `handedit-motion/1`; every field is in `docs/systems/anim-edit-import.md` of the plugin repo. Fields: `fps`, `blend_out`, `tolerance_m`, `figures` (name, rig_blend, rig_object, location, yaw_deg, handles), `clips` (id, figure, start, pose_keys, frames of `{bone: {loc, quat}}`), `markers`.
2. Run `anim-edit --motion <motion.json>`. If it says the file holds hand edits, stop: run step 5 first, or ask the user before using `--force`.
3. Tell the user where the `.blend` is, in plain words: open it in Blender, pose with the `IK_` and `Pole_` handles (Handles bone collection), keep auto-key on, do not rename the rig or its actions, do not delete `<Figure>_untouched`, save with the same Blender you will use, and tell you when done. Then wait. Do not continue without her.
4. Ask which Blender version she saved with (or read it from exit 2 in the next step). Run `anim-import --blend <scene.blend>` with that version or newer. On exit 2 the message names the version to use; rerun with it. Never import with an older Blender.
5. Show what changed: one line per clip from the output (`CHANGED` or `unchanged`, largest change in radians and millimetres). Ask her to approve exactly those clips. Without approval, leave `edited.json` unused and keep the `.blend`.
6. After approval the adapter reads `edited.json`. For each clip with `changed: true`, check `base_sha256` equals the hash of the current motion's clip (`from handedit_lib.common import frames_sha256`; add `<script folder>` to `sys.path`; no Blender needed). On a mismatch refuse the edit and say the motion was regenerated since the edit file was made. Otherwise convert `frames` back to the generator's form and use them. Clips with `changed: false` keep the generated motion.

## Models, step by step

1. Before any generator overwrites a model file, run `check --model <model>`. Exit 1 means the model holds hand edits: do not overwrite; tell the user and ask. Exit 0: continue.
2. After generating the model, run `mesh-edit --model <model> --out <model.blend>`. Tell the user where it is and what to do: reshape, save, tell you. Wait.
3. Run `mesh-import --blend <model.blend>` with the Blender she saved with (exit 2 as above). It replaces the model file only if something changed, and writes `<model>.handedit.json`.
4. Show the per-object lines (`CHANGED (...)` or `unchanged`) and get her approval. If she does not approve, restore the model from version control and keep the `.blend`.
5. Animations in the source model are not carried; the commands warn.

## Writing an adapter (once per project)

A short script in the project, outside the plugin, in two halves.
- Out: take the generator's clips and the rig's `.blend`. Retarget onto the rig in `rig_blend` if the skeletons differ. Write `motion.json`. Frame values are pose-basis: bone `location` (metres) and `quat` `[w,x,y,z]` relative to rest, in Blender's own bone axes. The plugin converts nothing. Choose `pose_keys` (the frames a person would key) and `handles` (two-bone limbs: upper, lower, end, pole_offset). Clips of one figure that play one after another share their cut frame: `next.start == prev.start + len(prev.frames) - 1`, same pose.
- Back: read `edited.json`. For each changed clip use `frames`: `loc` and `quat` are the pose basis Blender shows; `arm_quat` and `arm_head` are the bone's turn and head in the rig's armature space (use these when the game needs armature-space values). Undo the retarget. Check `base_sha256` (step 6).

Keep the adapter in the project's tools folder and reuse it.

## Worked example: PlunderSpell

- Out: `anim_cutscene.py edit` retargets the solved cutscene clips onto the thief's skeleton, picks pose keys per clip (`_pose_frames`, `anim_cutscene.py:275`), shots touch (`_shot_starts`, `:261`), arm handles on `UpperArm.L/R`, `LowerArm.L/R`, `Hand.L/R` with a pole 0.35 m out (`:400`).
- Back: per bone `Qx_ref = q_bone_armature @ rest_q^-1 @ correction` (`:601`); hips `= (Hips head - rest Hips head) / hip_scale` (`:607`); the edit is refused when `base_sha256` no longer matches (`:614-615`).
- Switching that script to this plugin is a follow-up in the session that owns that branch.

If the user is away, stop at the wait step and note in the project's handoff that an edit file waits for her.
