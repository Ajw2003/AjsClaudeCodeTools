# Learnings

## 2026-12-13 - Lessons from the proof of concept
- Learned: a few pose keys plus Blender's own smooth curves are what a person can edit; keying every frame is not. Extra keys must then be added where the curves drift from the real motion, or what Eden sees is not what the game plays (rounds up to 30, tolerance 1 cm).
- Source: `Tools/ArtForge/anim_cutscene.py:478-513` (PlunderSpell worktree `admiring-jang-695cdb`).
- Changes: `anim-edit` adds keys until drift is under `tolerance_m` and fails after 30 rounds.

## 2026-12-13 - Compare two reads, not keys against motion
- Learned: import compares the pose shown with the hidden `_untouched` copy against the pose shown with the edited keys. Blender's curves between keys and the IK are in both reads, so only the user's edit differs.
- Source: `anim_cutscene.py:544-607`.
- Changes: `anim-import` reads shown poses for every frame, never raw F-curves.

## 2026-12-13 - IK handles beat turning every joint
- Learned: an `IK_` bone with a 2-bone IK constraint and a `Pole_` bone made arm posing fast; the pole angle that puts the elbow where the motion has it depends on bone roll, so it is searched (coarse 10 degrees, fine 0.5 degrees) at the most bent key and the worst miss is printed.
- Source: `anim_cutscene.py:380-445`.
- Changes: handles in `motion.json`; `fit_pole_angles`.

## 2026-12-13 - Touching clips share one key
- Learned: clips that play one after another must share their cut frame so the pose cannot jump; the cut is one key.
- Source: `anim_cutscene.py:261-268`, `:332`.
- Changes: `next.start == prev.start + len(prev.frames) - 1`; `check_cuts`.

## 2026-12-13 - Quaternion signs
- Learned: a key whose quaternion has the opposite sign to the last one makes Blender's curve spin the long way. Each new rotation is negated when its dot product with the current one is negative.
- Source: `anim_forge/bake.py:117-129`, `anim_cutscene.py:461-464`.
- Changes: `key_pose`, `key_handles`; continuous signs in `edited.json`.

## 2026-12-13 - Blender traps found in the proof of concept (from the design)
- Learned: `workspace.copy()` makes a file that crashes Blender on reload (use `bpy.ops.workspace.duplicate()`); in 5.3 bone selection is `pose_bone.select`; keys inside NLA strips were unusable; auto-key must be checked in a real window.
- Source: [design.md](design.md) section 3.
- Changes: no NLA strips (anti-goal); the window test; the plugin never copies workspaces.

## 2026-12-13 - Blender 5.3 actions
- Learned: `Action.fcurves` does not exist in 5.3. F-curves are under `layers -> strips -> channelbags -> fcurves`. After `ad.action = action`, set `ad.action_slot = action.slots[0]` if it is None. A slot from another action raises `RuntimeError`. `fcurve_ensure_for_datablock` needs the Object, not a PoseBone. `keyframe_insert` creates layer, strip and slot by itself.
- Source: research log `research-handedit.md` Q3; `anim_forge/bake.py:132-144`; `anim_cutscene.py:583-584`.
- Changes: `common.fcurves_of`, `common.use_action`.

## 2026-12-13 - Blender file versions
- Learned: `bpy.data.version` is the format the open file was saved with; `bpy.app.version_file` is the format this Blender writes (here `(5, 3, 31)`). Compare these two, not `bpy.app.version`. An old PlunderSpell rig opened as `(2, 76, 0)`.
- Source: research log Q2.
- Changes: `common.version_too_new`; import refuses with exit 2.

## 2026-12-13 - Auto-key from a script in a window
- Learned (plan, not run): needs a window (no `-b`), `bpy.app.timers.register`, `temp_override` with a `VIEW_3D` area, `bpy.ops.transform.translate(value=...)`, quit from the timer. Not tested before the spec; `quit_blender` inside a timer and `mode_set` in an override are unverified.
- Source: research log Q4.
- Changes: window test A3 and its "not run" exit 3.

## 2026-12-13 - What the repo's CI does and does not check
- Learned: `verify.py` and `verify_tools.py` do not read marketplace entries; no version gate exists for new plugins; lean-rules has its own workflow and test. House-rules scanners read every text file in the repo for the retired executor agent name, so plugin files must not contain it.
- Source: research log Q1 (`checks/delegation.py:906`, `tools/check_plugin_version_bump.py:30-41`).
- Changes: own workflow, own `test_plugin.py`.

## 2026-12-13 - Import and export operators in Blender 5.3
- Learned: `import_scene.fbx`/`export_scene.fbx` and `import_scene.gltf`/`export_scene.gltf` come from `addons_core/io_scene_fbx` and `io_scene_gltf2`; `wm.obj_import`/`wm.obj_export` are built in. Both exporters have `use_selection`; `bake_anim` (fbx) and `export_animations` (gltf) exist.
- Source: `C:\Program Files\Blender Foundation\Blender 5.3\5.3\scripts\addons_core\io_scene_fbx\__init__.py:53,315,512`; `io_scene_gltf2\__init__.py:737,1957,1972`; `startup\bl_ui\space_topbar.py:418,493`.
- Changes: `mesh.import_model`, `mesh.export_model`. Not verified: that `--factory-startup` enables the add-ons; the OBJ exporter's `export_selected_objects` name.
