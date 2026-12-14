# Skill: blender-hand-edit

Target file: `blender-hand-edit/plugins/blender-hand-edit/skills/blender-hand-edit/SKILL.md`. Commands and formats it refers to: [anim-edit-import.md](anim-edit-import.md), [mesh-edit-import.md](mesh-edit-import.md). Design: [../design.md](../design.md) section 5 ("Skill").

## In plain words

The skill teaches Claude one habit: whenever it makes an animation or a 3D model with Blender, it also makes a Blender file the user can tune by hand, waits for her, and brings her changes back exactly. It runs in any project. It does not hold code; it points to `scripts/handedit.py`.

## Spec

### Limits (tested by P5 in [ci.md](ci.md))
- At most 6,500 bytes. Plain English, short sentences, imperative. Written for Claude, so no history of how the plugin was built.
- Must contain the strings `anim-edit`, `anim-import`, `mesh-edit`, `mesh-import`, `check`, `handedit.py`, `base_sha256`, `exit 2`.

### Frontmatter (exact)
```
---
name: blender-hand-edit
description: Use whenever you generate an animation or a 3D model with Blender (bpy or headless Blender), in any project. Also make a Blender edit file the user can tune by hand, wait for her, then import her changes back exactly with the blender-hand-edit commands (anim-edit, anim-import, mesh-edit, mesh-import, check).
---
```

### Body outline (headings in this order; the bullet is the content to write)

`# Blender hand edit`
- One paragraph: every animation or model you generate gets an edit file; the user's changes come back exactly; never use an edit before she approves it. "The user" is whoever is working with you; the PlunderSpell example names Eden.

`## The command`
- Script path: `<skill folder>/../../scripts/handedit.py`. Run: `blender -b --factory-startup --python <that path> -- <command> <arguments>`. `blender` is the Blender the user saves with; on Windows `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`. Exit codes: 0 done, 1 refused or failed (read the message), 2 the file was saved with a newer Blender, 64 bad arguments. `check` also runs as `python <script> check --model <path>`.

`## Animation, step by step`
1. Generate the motion as usual. Write `motion.json` through the project's adapter (below). Format `handedit-motion/1`; every field is in `docs/systems/anim-edit-import.md` of the plugin repo, and the skill lists only: `fps`, `blend_out`, `tolerance_m`, `figures` (name, rig_blend, rig_object, location, yaw_deg, handles), `clips` (id, figure, start, pose_keys, frames of `{bone: {loc, quat}}`), `markers`.
2. Run `anim-edit --motion <motion.json>`. If it says the file holds hand edits, stop: run step 5 first, or ask the user before using `--force`.
3. Tell the user where the `.blend` is, in plain words: open it in Blender, pose with the `IK_` and `Pole_` handles (Handles bone collection), keep auto-key on, do not rename the rig, its actions, or delete `<Figure>_untouched`; save with the same Blender you will use; tell you when done. Then wait. Do not continue without her.
4. Ask which Blender version she saved with (or read it from exit 2 in the next step). Run `anim-import --blend <scene.blend>` with that version or a newer one. On exit 2 the message names the version to use; rerun with it. Never import with an older Blender.
5. Show what changed: one line per clip from the command output (`CHANGED`/`unchanged`, largest change in radians and millimetres). Ask for her approval of exactly those clips. Without it, leave `edited.json` unused and keep the `.blend`.
6. After approval, the adapter reads `edited.json`: for each clip with `changed: true`, check `base_sha256` equals the hash of the current motion's clip (`from handedit_lib.common import frames_sha256`; add `<script folder>` to `sys.path`; it needs no Blender); on a mismatch refuse the edit and say the motion was regenerated since the edit file was made. Otherwise convert `frames` back to the generator's form and use them. Clips with `changed: false` keep the generated motion.

`## Models, step by step`
1. Before any generator overwrites a model file, run `check --model <model>`. Exit 1 means the model holds hand edits: do not overwrite; tell the user and ask. Exit 0: continue.
2. After generating the model, run `mesh-edit --model <model> --out <model.blend>`. Tell the user where it is and what to do: reshape, save, tell you. Wait.
3. Run `mesh-import --blend <model.blend>` with the Blender she saved with (exit 2 as above). It replaces the model file only if something changed, and writes `<model>.handedit.json`.
4. Show the per-object lines (`CHANGED (...)`/`unchanged`) and get her approval. If she does not approve, restore the model from version control and keep the `.blend`.
5. Note: animations in the source model are not carried; the commands warn.

`## Writing an adapter (once per project)`
- A short script in the project, outside the plugin, in two halves.
- Out: take the generator's clips and the rig's `.blend`; retarget onto the rig in `rig_blend` if the generator's skeleton differs; write `motion.json`. Frame values are pose-basis: bone `location` (metres) and `quat` `[w,x,y,z]` relative to rest, in Blender's own bone axes. The plugin converts nothing. Choose `pose_keys` (the frames a person would key) and `handles` (two-bone limbs: upper, lower, end, pole_offset). Clips of one figure that play one after another must share their cut frame: `next.start == prev.start + len(prev.frames) - 1`, with the same pose.
- Back: read `edited.json`; for each changed clip use `frames`: `loc`/`quat` are the pose basis Blender shows; `arm_quat`/`arm_head` are the bone's turn and head in the rig's armature space (use these when the game needs armature-space values). Undo the retarget. Check `base_sha256` (step 6 above).
- Write the adapter once, keep it in the project's tools folder, and reuse it.

`## Worked example: PlunderSpell` (short)
- Out: `anim_cutscene.py edit` retargets the solved cutscene clips onto the thief's skeleton, picks pose keys per clip (`_pose_frames`, `anim_cutscene.py:275`), shots touch (`_shot_starts`, `:261`), arm handles on `UpperArm.L/R`, `LowerArm.L/R`, `Hand.L/R` with a pole 0.35 m out (`:400`).
- Back: per bone `Qx_ref = q_bone_armature @ rest_q^-1 @ correction` (`:601`); hips `= (Hips head - rest Hips head) / hip_scale` (`:607`); the edit is refused when `base_sha256` no longer matches (`:614-615`).
- Switching that script to this plugin is a follow-up in the session that owns that branch.

### Notes for the writer of SKILL.md
- Replace nothing in the frontmatter text above; the description must keep "whenever you generate an animation or a 3D model with Blender".
- Do not copy the full JSON formats into the skill (size limit); point to the plugin's `docs/systems/` files by path.
- Say "the user" generally and use Eden's name only in the PlunderSpell example (P19 covers how the script is found).

## Edge cases
- The generator is not Python or does not use Blender to write the model: the skill still applies to the model file (`check`, `mesh-edit`); only the animation steps need an adapter.
- No rig in the project: animation steps do not apply; models do.
- The user is away: stop at the wait step and record in the project's handoff that an edit file is waiting for her.

## How it is tested
- P5 in `tests/test_plugin.py` ([ci.md](ci.md)): front matter, size, required strings.
- By reading: the implementation agent runs `python blender-hand-edit/tests/test_plugin.py` and confirms the outline's headings exist in order (`The command`, `Animation, step by step`, `Models, step by step`, `Writing an adapter (once per project)`, `Worked example: PlunderSpell`).
- Not tested automatically: whether Claude follows the skill in a new project. The roadmap criterion F3-5 is a manual run.

## Known gaps
1. How the skill is triggered in a new project is not measured.
2. The skill assumes the user can name the Blender version she saved with; exit 2 is the safety net.
