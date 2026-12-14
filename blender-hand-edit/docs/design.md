# Design: blender-hand-edit
Date: 2026-12-13. Mode: standard. Size: full.

## 1 Intent
A reusable Claude Code plugin so that every animation or model Claude generates, in any project, comes with a Blender file Eden can tune by hand, and an import that brings her changes back exactly. It generalises the loop that works for 18 PlunderSpell cutscene clips (2026-12-13). Success: in a new project, Claude follows the skill, writes a small adapter, and Eden's Blender edits reach the game with no difference from what her keys show in Blender.

## 2 Goals, non-goals, anti-goals
Goals: generic animation edit/import for any armature the generator can describe; generic mesh edit/import; tests that prove both; a skill that teaches Claude the workflow.
Non-goals (not in v1): Blender buttons or add-on; re-applying vertex moves over a regenerated mesh; switching PlunderSpell's anim_cutscene.py to the plugin (follow-up in the session that owns that branch).
Anti-goals: an import that changes a clip Eden did not touch; a remake that overwrites her edits silently; keys hidden in NLA strips; an import run in an older Blender than the one she saved with.

## 3 Constraints
- Proof of concept (read only): PlunderSpell worktree admiring-jang-695cdb, Tools/ArtForge/anim_cutscene.py:282-625 (edit, handles, extra keys, _has_keys, import) and Tools/ArtForge/anim_forge/bake.py:96-145 (bake_keys, key_pose, _fcurves).
- Blender 5.3 (research log research-handedit.md): Action.fcurves does not exist; F-curves are under layers -> strips -> channelbags; assign ad.action then ad.action_slot = action.slots[0]. bpy.data.version is the saved file's format; compare it with bpy.app.version_file.
- AjsClaudeCodeTools CI (research Q1): verify.py and verify_tools.py do not enumerate marketplace plugins; a new plugin needs a marketplace entry, plugin.json (name, semver, description), its own test and its own workflow like lean-rules.yml.
- Lessons: workspace.copy() makes a file that crashes Blender on reload (use bpy.ops.workspace.duplicate()); in 5.3 bone selection is pose_bone.select; NLA strip keys were unusable; auto-key must be checked in a real window.

## 4 Approaches
A. Claude Code plugin: skill + Python scripts run inside Blender. Gains: works in any project, no install inside Blender, Claude learns the loop. Costs: each project writes a small adapter.
B. Blender extension with edit/import buttons. Gains: buttons for Eden. Costs: Claude must still be taught per project; second install.
C. Both. Gains: everything. Costs: twice the build and tests.
Recommended: A, because it reaches every project with one install and the buttons are not needed for the loop. (Eden chose A.)

## 5 Decided
Location (user): repo Ajw2003/AjsClaudeCodeTools, folder blender-hand-edit/, branch AjsAgent/blender-hand-edit, one entry in .claude-plugin/marketplace.json. No push until Eden says yes.
Scope (user): animations and meshes. Mesh import (user): the edited mesh replaces the generated model file.

Layout (Manager's call): blender-hand-edit/README.md; docs/design.md (this design); docs/decisions-log.md; tests/; .github/workflows/blender-hand-edit.yml (runs only the non-Blender test; CI has no Blender); plugins/blender-hand-edit/.claude-plugin/plugin.json (version 0.1.0); plugins/blender-hand-edit/skills/blender-hand-edit/SKILL.md; plugins/blender-hand-edit/scripts/handedit.py (CLI, `blender -b --factory-startup --python handedit.py -- <command> ...`) with package scripts/handedit_lib/ (common.py, anim_edit.py, anim_import.py, mesh.py).

Flow: [generator] -> [project adapter] -> motion.json -> anim-edit -> scene.blend -> Eden poses -> anim-import -> edited.json -> [adapter inverts its retarget] -> game. Mesh: model file -> mesh-edit -> model.blend -> Eden reshapes -> mesh-import -> model file replaced + <model>.handedit.json marker.

motion.json, format "handedit-motion/1" (Manager's call):
{"format","fps","blend_out",
 "figures":[{"name","rig_blend","rig_object","location":[x,y,z],"yaw_deg","tint" (optional),
   "handles":[{"name":"Hand.L","upper":"UpperArm.L","lower":"LowerArm.L","end":"Hand.L","pole_offset":[0,0.35,0]}] (optional, 2-bone limbs only),
   "drift_bones" (optional; default every deforming bone)}],
 "clips":[{"id","figure","start","pose_keys":[clip-relative frames],"frames":[{bone:{"loc":[x,y,z],"quat":[w,x,y,z]}}]}],
 "markers":[{"name","frame"}] (optional), "tolerance_m": 0.01}
Frames are pose-basis values (bone location and turn relative to rest). Clip frame i = scene frame start+i. First and last frame are always pose keys. Clips of one figure touch when next.start == prev.start + len(prev.frames) - 1; the cut is one shared key and the two poses must agree within tolerance_m, else anim-edit stops naming both clips.

anim-edit (user, from the PoC): 1 one rig action "<Figure>_edit" keyed only at pose keys, no NLA strips; 2 extra keys at the worst frame of each stretch between keys while drift_bones heads drift more than tolerance_m, at most 30 rounds then error; 3 per handle: IK_<name> bone (2-bone IK on lower, Copy Rotation on end) and Pole_<name> at pole_offset, keyed at the same frames, pole angle searched so the joint lands where the motion puts it, worst miss printed; 4 touching clips share the cut key; 5 hidden "<Figure>_untouched" copy (fake user); refuse to remake an existing file whose _edit differs from _untouched unless --force; 6 markers, frame range, fps set, quaternion signs continuous.

anim-import (user): refuse with exit 2 when bpy.data.version is newer than bpy.app.version_file, naming the Blender version to use. For each clip and frame, read the shown pose with _untouched and with _edit; a bone turned more than 0.002 rad or a head moved more than 0.2 mm marks the clip changed (Manager's call on thresholds; PoC used 0.002 with 1 cm = 0.1). Writes edited.json "handedit-edits/1": {"format","blend","blender_version","clips":[{"id","changed","largest_change":{"radians","metres"},"base_sha256" (sha256 of the clip's motion.json frames rounded to 4 places),"frames":[{bone:{"loc","quat","arm_quat","arm_head"}}] (only when changed)}]}. arm_quat/arm_head are the armature-space turn and head Blender shows. Adapter example: PlunderSpell Qx_ref = q_bone_armature @ rest_q^-1 @ correction, hips = (Hips head - rest Hips head) / hip_scale. The adapter refuses an edit whose base_sha256 no longer matches the current motion.

mesh-edit --model <path> --out <model.blend> [--force] (Manager's call on details): import by extension (.fbx .glb .gltf .obj .blend); each mesh object gets a hidden "<Obj>_untouched" copy with copied mesh data in collection "handedit_untouched", excluded from the view layer; source path, format and sha256 stored as scene custom properties; same --force guard.
mesh-import --blend <model.blend> [--out <path>]: per object compare vertex count and positions (0.1 mm), face vertex lists, UVs, material slot names and object transform with the copy. If any changed: export the edited objects (not the copies) over the source or --out in the source format (.blend: save a copy without the untouched collection), and write <model>.handedit.json {"format":"handedit-mesh/1","sha256","objects_changed","blender_version","date"}. Report each object. No change: write nothing.
check --model <path>: exit 1 when the marker exists and its sha256 matches the file (hand-edited: do not overwrite), else 0. The skill tells Claude to run it before any generator overwrites a model.

Tests (user list; real Blender 5.3; each builds its own small rig or mesh): 1 untouched animation round trip: 0 clips changed; 2 two clips, a 5 cm move of one IK hand handle at one key: only that clip changed; 3 real window (no -b, bpy.app.timers, temp_override on a VIEW_3D area, quit from the timer, result file): with auto-key on, a transform on an existing key frame keeps the key count, between keys adds one key; 4 untouched mesh round trip: 0 objects changed, nothing written; 5 one vertex moved 5 mm: only that object changed, model re-exported, marker written, check exits 1. Plus a plain-Python CI test for plugin.json, marketplace entry and version bump.

Skill (Manager's call): when Claude generates an animation or model, it also makes the edit file; how to write an adapter; run import in the Blender version Eden saves with; show what changed and get Eden's approval before the edit is used; run check before overwriting a model.

## 6 Left to the builder
Internal function split; CLI argument names beyond those above; test rig bone names; README wording; how the window test finds the VIEW_3D area.

## 7 Builder check
Reviewer asked 8 questions; none needed Eden.
1 Answered: motion.json frames are written straight to pose_bone.location / rotation_quaternion (Blender's own bone axes and metres); the plugin does no conversion. edited.json loc/quat are the same channels as Blender shows them; arm_quat/arm_head are pose_bone.matrix (armature space).
2 Answered: import reads every scene frame of every clip; each changed clip's "frames" has exactly len(motion frames) entries (Eden: "I want what my keys show in blender").
3 Answered: import reads the evaluated pose (scene.frame_set, then pose_bone.matrix), through IK and constraints, as the PoC does; never raw F-curves.
4 Minor (Manager's call): whatever Eden did to the keys (deleted, moved, added), import reads the shown pose. It fails (exit 1, plain message) only when the rig object, its <Figure>_edit or its <Figure>_untouched action is missing. It sets the rig's action and slot itself before reading.
5 Minor (Manager's call): mesh-import exports everything in the file except the handedit_untouched collection, so armatures, parenting, vertex groups, weights and all UV sets go along with the edited mesh. Actions in the source model are not carried; if the source held any, mesh-edit prints a warning and stores their names, and mesh-import prints them again.
6 Answered: a changed vertex or face count is a normal edit and is exported (Eden chose "any edit counts, including adding or deleting faces").
7 Minor (Manager's call): the CI test compares plugin.json version with the one on origin/main when any file under blender-hand-edit/plugins/ changed, as lean-rules' check_version_bump.py does; a plugin missing on main passes.
8 Minor (Manager's call): test 3 runs locally only. If no window can open, it reports "not run" with exit code 3, never a pass.
