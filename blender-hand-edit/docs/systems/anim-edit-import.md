# Animation edit and import

Source of decisions: [../design.md](../design.md). Choices the design left open are in [../decisions-log.md](../decisions-log.md) as P1-P19. Proof of concept (PoC, read only): `Tools/ArtForge/anim_cutscene.py` and `Tools/ArtForge/anim_forge/bake.py` in the PlunderSpell worktree `admiring-jang-695cdb`.

Terms used once here:
- **Clip**: one named stretch of animation for one figure, a list of frames.
- **Figure**: one rig (armature) in the scene, with a name.
- **Pose key**: a frame where a key is set in the edit file. Between keys Blender draws its own smooth curve.
- **Pose basis**: a bone's own location and turn relative to its rest pose, as Blender shows them in the Bone panel (`pose_bone.location`, `pose_bone.rotation_quaternion`). Units are metres and quaternions in order `[w, x, y, z]`.
- **Armature space**: positions and turns measured from the rig object's origin, ignoring where the rig object stands in the scene (`pose_bone.matrix`).
- **Shown pose**: the pose Blender evaluates at a frame after `scene.frame_set(frame)`, including IK and other constraints.
- **Handle**: an extra bone the user drags to pose a two-bone limb (`IK_<name>`, with `Pole_<name>` for the joint direction).
- **Adapter**: a small script in the user's project that turns the generator's output into `motion.json` and turns `edited.json` back (see [skill.md](skill.md)).

## In plain words

`anim-edit` takes a `motion.json` file (what the generator made) and writes one `.blend` scene. In it every figure has one action, `<Figure>_edit`, with a few keys the user can select and move. Handles make arms and legs quick to pose. A hidden copy, `<Figure>_untouched`, keeps the keys as built.

The user poses the scene by hand and saves. `anim-import` then plays every frame of every clip twice, once with `_untouched` and once with `_edit`, and compares what Blender shows. A clip whose shown pose differs is "changed" and gets its full per-frame pose written to `edited.json`. Clips the user did not touch are never written. Nothing is read from raw F-curves.

## Spec

### Files

All paths are inside `blender-hand-edit/plugins/blender-hand-edit/scripts/`. Plain-Python parts need no Blender; Blender parts import `bpy` inside the function, never at the top of the file, so every file imports under plain Python.

| File | Job |
|---|---|
| `handedit.py` | The command line. Not a library. |
| `handedit_lib/__init__.py` | Empty. |
| `handedit_lib/common.py` | Constants, errors, hashing, JSON, version gate, motion validation, action helpers. |
| `handedit_lib/anim_edit.py` | `anim-edit`. |
| `handedit_lib/anim_import.py` | `anim-import`. |
| `handedit_lib/mesh.py` | Mesh commands and `check` ([mesh-edit-import.md](mesh-edit-import.md)). |

### Command line (`handedit.py`)

Run: `blender -b --factory-startup --python <plugin>/scripts/handedit.py -- <command> <arguments>`. Blender 5.3 is `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`. `check` also runs under plain Python: `python handedit.py check --model <path>`.

| Command | Arguments |
|---|---|
| `anim-edit` | `--motion <motion.json>` (required), `--out <scene.blend>` (optional; default is `blend_out` from the motion file, resolved against the motion file's folder), `--force` (flag) |
| `anim-import` | `--blend <scene.blend>` (required), `--out <edited.json>` (optional; default `<blend folder>/<blend stem>.edited.json`) |
| `mesh-edit`, `mesh-import`, `check` | see [mesh-edit-import.md](mesh-edit-import.md) |

Functions in `handedit.py`:
- `main(argv: list[str] | None = None) -> int`. Takes `argv`, or `sys.argv` after the first `--` (if there is no `--`, `sys.argv[1:]`). Builds an `argparse` parser with one sub-command per command above (`required=True`). A subclass of `ArgumentParser` overrides `error()` to print the message and `raise SystemExit(64)`. Calls the command function with the parsed namespace and returns its int. Catches `HandEditError` (prints `handedit: error: <message>`, returns `err.code`). Catches any other exception (prints the traceback, then `handedit: error: unexpected failure`, returns 1).
- At the bottom: `sys.stdout.flush(); sys.exit(main())`. It starts with `sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))` so `import handedit_lib` works. Whether Blender passes the `sys.exit` code to the shell, and whether `__file__` is set under `--python`, is checked by test A6; if Blender swallows the code, replace `sys.exit(code)` with `os._exit(code)` after the flush.

Exit codes (one table for every command):

| Code | Meaning |
|---|---|
| 0 | Done (or `check`: safe to overwrite). |
| 1 | Refused or failed; the message says why (`check`: the file was hand-edited). |
| 2 | The `.blend` was saved with a newer Blender than the one running. |
| 3 | Only for the window test: "not run". |
| 64 | Bad command-line arguments. |

### `motion.json` (read by `anim-edit`)

Format `handedit-motion/1`. The generator's adapter writes it ([design.md](../design.md) section 5).

```
{"format":"handedit-motion/1","fps":30,"blend_out":"scene.blend","tolerance_m":0.01,
 "figures":[{"name":"Thief","rig_blend":"thief.blend","rig_object":"Armature",
             "location":[0,0,0],"yaw_deg":0,"tint":[0.6,0.4,0.3,1],
             "handles":[{"name":"Hand.L","upper":"UpperArm.L","lower":"LowerArm.L","end":"Hand.L","pole_offset":[0,0.35,0]}],
             "drift_bones":["Hips","Hand.L"]}],
 "clips":[{"id":"intro1_Thief","figure":"Thief","start":0,"pose_keys":[0,6,12],
           "frames":[{"Hips":{"loc":[0,0,0],"quat":[1,0,0,0]}}]}],
 "markers":[{"name":"shot 1","frame":0}]}
```

Rules (checked by `common.validate_motion`; the first failure stops with exit 1 and `anim-edit: motion.json: <path>: <problem>`, for example `anim-edit: motion.json: clips[2].frames[5].Hips.quat: expected 4 numbers`):
1. `format` equals `handedit-motion/1`. `fps` is an integer from 1 to 240. `tolerance_m` is a number above 0 (default 0.01 if missing). `blend_out` is a text.
2. `figures` and `clips` are non-empty lists. Figure `name` values are unique and each matches `^[A-Za-z][A-Za-z0-9_]*$` (it becomes an object and action name). `rig_blend` and `rig_object` are texts; `location` is 3 numbers; `yaw_deg` is a number. `tint` is 4 numbers in 0-1 (optional). `handles` and `drift_bones` are optional. A handle needs `name`, `upper`, `lower`, `end` (texts) and `pole_offset` (3 numbers, not all zero).
3. Clip `id` values are unique texts; `figure` names an existing figure; `start` is an integer 0 or more; `frames` has at least 2 entries; every frame is an object mapping a bone name to `{"loc": 3 numbers, "quat": 4 numbers with length within 0.01 of 1}`. Every frame of a clip names the same bones.
4. `pose_keys` are integers from 0 to `len(frames) - 1`. `common.clip_key_frames(clip)` returns them sorted, unique, with `0` and `len(frames) - 1` always added.
5. Clip frame `i` is scene frame `start + i`. Clips of one figure are sorted by `start`. Two clips of one figure may not overlap. They touch when `next.start == prev.start + len(prev.frames) - 1`; a gap is allowed.
6. `markers` entries have a text `name` and an integer scene `frame`.
7. Paths `rig_blend` and `blend_out` that are not absolute are resolved against the motion file's folder (`common.resolve_path`).

### `edited.json` (written by `anim-import`)

Format `handedit-edits/1`:
```
{"format":"handedit-edits/1","blend":"C:/x/scene.blend","blender_version":"5.3.0",
 "clips":[
  {"id":"intro1_Thief","changed":false,"largest_change":{"radians":0.000012,"metres":0.000003},
   "base_sha256":"<64 hex>"},
  {"id":"intro2_Thief","changed":true,"largest_change":{"radians":0.31,"metres":0.052},
   "base_sha256":"<64 hex>",
   "frames":[{"Hips":{"loc":[0,0,0],"quat":[1,0,0,0],"arm_quat":[1,0,0,0],"arm_head":[0,0,1]}}]}]}
```
- `blend`: absolute path of the scene file read. `blender_version`: `bpy.app.version_string` of the Blender that ran the import.
- Every clip of the scene is listed, in the order of `motion.json`. `frames` is present only when `changed` is true, and then holds exactly one entry per frame of the clip (the clip's frame count at `anim-edit` time).
- Each frame lists the bones the clip's frames named. `loc` and `quat` are the shown pose basis (formula below). `arm_quat` and `arm_head` are `pose_bone.matrix.to_quaternion()` and `pose_bone.matrix.translation`, in armature space. All numbers are rounded to 6 places. Quaternion signs are continuous: the first frame has `w >= 0`, and each later quaternion is negated if its dot product with the previous frame's is negative (same for `arm_quat`).
- `base_sha256`: the value stored at `anim-edit` time (see `frames_sha256`). The adapter refuses an edit whose value differs from the hash of the current motion's clip.
- Written with `json.dump(..., separators=(",", ":"))` plus a final newline.

Shown pose basis (`anim_import.shown_basis(pose_bone)`): with `B = pose_bone`, `Bm = B.bone.matrix_local`, and for a bone with parent `P`, `rest_rel = P.bone.matrix_local.inverted() @ Bm` and `basis = (P.matrix @ rest_rel).inverted() @ B.matrix`; for a bone with no parent `basis = Bm.inverted() @ B.matrix`. Then `loc = basis.translation`, `quat = basis.to_quaternion()`. This gives the pose basis of the pose Blender shows, even for bones an IK constraint turns (P1). It assumes scale 1.

### Scene data written by `anim-edit` and read by `anim-import`

- Rig object named exactly the figure `name`; actions `<name>_edit` and `<name>_untouched` (fake user on `_untouched`).
- Scene custom property `handedit` (a JSON text): `{"format":"handedit-scene/1","fps":30,"figures":["Thief"],"clips":[{"id","figure","start","length","bones":[...],"base_sha256"}]}`. `length` is the frame count; `bones` is the sorted bone names of the clip's frames. This lets `anim-import` run without `motion.json` and fixes `base_sha256` at edit time (P2).

### `anim-edit`: `handedit_lib/anim_edit.py`

Constants: `HANDLE_COLLECTION = "Handles"`, `POLE_TAIL_LENGTH = 0.08`, `HANDLE_TAIL_SCALE = 1.6` (PoC `anim_cutscene.py:398,401`).

Functions, in the order they run:

| Function | Input | Output / effect |
|---|---|---|
| `cmd_anim_edit(args) -> int` | parsed arguments | Runs the steps below. Returns 0. |
| `load_motion(path) -> dict` | motion file path | Reads JSON, runs `common.validate_motion`, returns the dict with defaults filled (`tolerance_m`, `markers`, `handles`). |
| `figure_clips(motion, name) -> list[dict]` | motion, figure name | That figure's clips sorted by `start`. Raises `HandEditError` `clips <A> and <B> overlap: <A> ends at frame <e>, <B> starts at frame <s>` on overlap. |
| `frame_table(clips) -> dict[int, dict]` | clips of one figure | Scene frame to frame dict, for every frame of every clip. A shared cut frame takes the earlier clip's value. |
| `key_frame_list(clips) -> list[int]` | clips of one figure | Sorted unique scene frames of every clip's `common.clip_key_frames` shifted by `start`. A shared cut appears once. |
| `append_rig(motion_dir, fig) -> tuple[Object, list[Object]]` | folder, figure dict | Under `bpy.data.libraries.load(rig_blend, link=False)` loads every object. Keeps the object `rig_object` and all its descendants; removes the rest. Renames the rig to `fig["name"]`, makes its armature data single-user, links all into `scene.collection`, clears its `animation_data`, sets `rig.location = fig["location"]`, `rig.rotation_euler = (0, 0, radians(yaw_deg))`, `rig.show_in_front = True`, `rig.data.display_type = "STICK"`, sets each child mesh's `color` to `tint` when given. Missing file or object: `HandEditError` `rig object '<rig_object>' not found in <rig_blend>`. Returns the rig and the children. |
| `rest_info(rig) -> dict[str, dict]` | rig | Per bone: `{"parent": name or None, "rest": matrix_local copy, "length": float}`. Taken before handles are added. |
| `fk_matrices(rest, frame) -> dict[str, Matrix]` | rest info, one frame dict | Armature-space matrix per bone: `m = parent_m @ (parent_rest.inverted() @ rest) @ basis` (no parent: `rest @ basis`), where `basis = Matrix.LocRotScale(loc, Quaternion(quat), None)`; a bone missing from the frame uses identity. Bones are visited parents first. |
| `check_cuts(clips, rest, tolerance_m) -> None` | clips of one figure | For each touching pair, compares the earlier clip's last frame with the later clip's first frame through `fk_matrices`: largest head distance over all bones and largest turn angle. Over `tolerance_m` or `ANGLE_EPS` raises `HandEditError` `clips <A> and <B> touch at frame <f> but their poses differ: <bone> head <x> mm, turn <y> rad (limit <tol> mm, 0.002 rad)`. |
| `key_pose(rig, frame_dict, scene_frame) -> None` | | For each bone in the dict: set `rotation_mode = "QUATERNION"`; negate the quaternion if its dot product with the bone's current `rotation_quaternion` is negative (PoC `bake.py:117-129`); set `location`, `rotation_quaternion`; `keyframe_insert` both with `frame=scene_frame, group=<bone>`. |
| `add_handles(rig, handles) -> None` | | In Edit mode, per handle: bone `IK_<name>` (head = `lower.tail`, tail = `lower.tail + (end.tail - end.head) * 1.6`, roll = `end.roll`) and `Pole_<name>` (head = `lower.head + Vector(pole_offset)`, tail = head + `(0, 0, 0.08)`); `use_deform = False` on both. In Pose mode: both in bone collection `Handles` (created once), `rotation_mode = "QUATERNION"`. Missing bone name: `HandEditError` `handle <name>: bone '<bone>' not found in <Figure>` (PoC `anim_cutscene.py:393-410`). |
| `key_handles(rig, rest, handle, fk, scene_frame, state) -> None` | | Keys `IK_<name>` and `Pole_<name>` at `scene_frame` to match the motion: `wrist = lower_m @ Vector((0, rest[lower]["length"], 0))`; `target = Translation(wrist) @ end_m.to_quaternion().to_matrix().to_4x4()`; `loc, rot = (ik.matrix_local.inverted() @ target).decompose()[:2]`; `rot` sign-matched to `state` (last key, else the current value). Pole: `bend` = the part of `(elbow - shoulder)` perpendicular to `(wrist - shoulder)`, normalised; if shorter than 0.01 m use `state` bend, else `Vector(pole_offset).normalized()`; pole location = `(pole.matrix_local.inverted() @ Translation(elbow + bend * |pole_offset|)).translation`. `keyframe_insert` with `group=<handle bone>` (PoC `anim_cutscene.py:448-475`). `state` is one dict per rig and handle, frames in order. |
| `constrain_handles(rig, handles) -> None` | | On bone `lower`: IK constraint, `target=rig`, `subtarget=IK_<name>`, `pole_target=rig`, `pole_subtarget=Pole_<name>`, `chain_count=2`. On bone `end`: `COPY_ROTATION` to `IK_<name>` (PoC `:415-420`). The `upper` name is used only to check that it exists and is the parent of `lower`; otherwise `HandEditError` `handle <name>: '<upper>' is not the parent of '<lower>'`. |
| `fit_pole_angles(rig, rest, handles, table, key_frames) -> list[tuple[str, float, float]]` | | Per handle: pick the key frame where the elbow is farthest from the line shoulder-wrist (a straight limb says nothing about the angle, so the most bent one is used). `miss(angle)` sets `constraint.pole_angle = radians(angle)`, `scene.frame_set(frame)`, returns the distance between `pose.bones[lower].head` and the motion's lower-bone head. Coarse search `range(-180, 180, 10)`, then fine search `best + d * 0.5` for `d in -20..20`. Set the best angle, compute the worst miss over every key frame. Returns `(handle name, angle degrees, worst miss metres)`; prints one line (below). |
| `add_keys_until_close(rig, rest, handles, table, key_frames, drift_bones, tolerance_m) -> int` | | Loop up to `MAX_ROUNDS` (30). Each round, for every frame in `table`: `scene.frame_set(f)`, drift = largest distance between `pose.bones[b].head` and the motion's head for `b` in `drift_bones`. For each pair of neighbouring keyed frames, take the interior frame with the largest drift; if above `tolerance_m` add it. If none added, return the count of keys added so far. Else `frame_set(f)` for each new frame, `key_pose` with its frame dict and `key_handles` for every handle, then repeat. After 30 rounds: `HandEditError` `<Figure>: Blender's curves still drift more than <tol> cm after 30 rounds` (PoC `:482-513`). |
| `finish_scene(scene, motion, frame_range) -> None` | | `scene.render.fps = fps`, `fps_base = 1`; `frame_start`/`frame_end` = first and last scene frame over all clips; one timeline marker per `markers` entry; `scene.frame_set(frame_start)`. |
| `make_untouched(rig, edit_action) -> None` | | `copy = edit_action.copy()`; `copy.name = "<Figure>_untouched"`; `copy.use_fake_user = True`. Not assigned to anything (PoC `:337-339`). |
| `file_has_edits(blend, command) -> bool` | path, command name (`"anim-edit"`) | Opens the file (`common.open_blend`), then `common.require_current_blender(command, blend)` (a file saved by a newer Blender raises `HandEditError`, exit 2), and returns true if, for any action named `*_edit`, the sorted tuples `(data_path, array_index, round(co.x, 3), round(co.y, 5))` of all its keys differ from those of the matching `*_untouched`; a missing `_untouched` counts as edited when the `_edit` has any key. Uses `common.fcurves_of`. A missing file returns false (PoC `:516-536`). |
| `write_scene_info(scene, motion, clips_info) -> None` | | Stores the `handedit` custom property (above). |

Steps of `cmd_anim_edit`:
1. `load_motion`. Set `out` (`--out` or `blend_out`).
2. If `out` exists and not `--force` and `file_has_edits(out, "anim-edit")`: exit 1 with `anim-edit: <out> holds hand edits (the _edit action differs from _untouched). Run anim-import first; use --force to remake it and lose them.` and write nothing.
3. `bpy.ops.wm.read_factory_settings(use_empty=True)`.
4. For each figure: `append_rig`, `rest_info`, `figure_clips`, `check_cuts`, create action `<name>_edit` (`bpy.data.actions.new`, `use_fake_user = True`, `rig.animation_data_create()`, `rig.animation_data.action = action`, then `ad.action_slot = action.slots[0]` as soon as a key has made a slot; there are no NLA tracks or strips), `add_handles`, `key_pose` at each `key_frame_list` frame, `key_handles` at the same frames, `constrain_handles`, `fit_pole_angles`, `add_keys_until_close`, `make_untouched`. `drift_bones` default: the names of all bones with `use_deform` true (taken before handles were added, so handle bones never count). A `drift_bones` name that is not a bone raises `HandEditError` `drift bone '<b>' not found in <Figure>`.
5. `finish_scene`, `write_scene_info`, `bpy.ops.wm.save_as_mainfile(filepath=out)`.

Printed lines (stdout):
- `anim-edit: <F> figure(s), <C> clip(s) from <motion path>`
- `  <Figure>: <K> pose keys, <E> more so Blender plays within <T> cm of the motion` (`<T>` = `tolerance_m * 100`, one decimal)
- `    <Figure> handle <name>: pole angle <A> degrees, elbow off by up to <X> cm at the keys`
- `anim-edit: wrote <out> (frames <s>-<e>, <fps> fps)`

### `anim-import`: `handedit_lib/anim_import.py`

Constants: `ANGLE_EPS = 0.002` radians, `HEAD_EPS_M = 0.0002` metres (in `common.py`).

| Function | Input | Output / effect |
|---|---|---|
| `cmd_anim_import(args) -> int` | arguments | Steps below. Returns 0. |
| `read_scene_info(scene) -> dict` | scene | Parses `scene["handedit"]`; absent: `HandEditError` `<blend> was not made by anim-edit (no handedit data)`. |
| `shown_basis(pose_bone) -> tuple[Vector, Quaternion]` | | Formula above. |
| `read_shown_pose(scene, rig, action, bones, frames) -> dict[int, dict]` | | `common.use_action(rig, action)`; for each scene frame (ascending) `scene.frame_set(f)`; per bone returns `{"loc", "quat", "arm_quat", "arm_head"}` as `Vector`/`Quaternion` copies, with the continuous-sign rule applied per bone along the frames. |
| `compare_clip(untouched, edit, clip) -> tuple[bool, float, float]` | two result dicts, clip info | For every frame of the clip and every bone of `clip["bones"]`: turn = angle of `edit.arm_quat @ untouched.arm_quat.inverted()` folded to 0..pi; move = `(edit.arm_head - untouched.arm_head).length`. Returns `(changed, largest_radians, largest_metres)`; `changed` when largest radians `> ANGLE_EPS` or largest metres `> HEAD_EPS_M`. |
| `clip_entry(clip, changed, rad, metres, edit_rows) -> dict` | | One `clips` item of `edited.json`; `frames` list (rounded, via `common.round_floats(x, 6)`) only when changed. |
| `build_edits(blend, info, results) -> dict` | | The whole `handedit-edits/1` document. |

Steps of `cmd_anim_import`:
1. `common.open_blend(args.blend)` (error if the file is missing: `anim-import: <blend>: file not found`), then `common.require_current_blender(blend)`.
2. `read_scene_info`. For each figure: find `bpy.data.objects[<name>]` and actions `<name>_edit`, `<name>_untouched`; any missing: exit 1 with `anim-import: <blend> has no <what> '<name>' (the file was changed in a way import cannot read; remake it with anim-edit)` where `<what>` is `rig object` or `action`.
3. For each figure, read the shown pose of every scene frame of every one of its clips with `_untouched`, then with `_edit` (`read_shown_pose`). The rig's action and slot are set by the function itself, so whatever the user did to keys (delete, move, add) is read as shown. The final state leaves `_edit` assigned.
4. `compare_clip` per clip; `build_edits`; write `--out` (default `<blend folder>/<blend stem>.edited.json`). The `.blend` is not saved or changed.
5. Print one line per clip: `  <id>: unchanged` or `  <id>: CHANGED, largest change <r> rad, <m> mm`, then `anim-import: <N> of <M> clip(s) changed -> <out>`. Exit 0 even when nothing changed (`edited.json` is still written).

### `common.py` functions

| Function | Input -> output |
|---|---|
| constants `FORMAT_MOTION="handedit-motion/1"`, `FORMAT_EDITS="handedit-edits/1"`, `FORMAT_MESH="handedit-mesh/1"`, `FORMAT_SCENE="handedit-scene/1"`, `FORMAT_MESH_SCENE="handedit-meshscene/1"`, `ANGLE_EPS=0.002`, `HEAD_EPS_M=0.0002`, `VERT_EPS_M=0.0001`, `UV_EPS=1e-5`, `MATRIX_EPS=1e-5`, `MAX_ROUNDS=30`, `EXIT_OK=0`, `EXIT_FAIL=1`, `EXIT_OLD_BLENDER=2`, `EXIT_NOT_RUN=3`, `EXIT_USAGE=64` | |
| `class HandEditError(Exception)` | `HandEditError(message, code=1)`; attributes `.code`. |
| `round_floats(value, places) -> value` | Recursively rounds every float in lists, tuples and dicts; ints, texts, bools unchanged; tuples become lists. |
| `frames_sha256(frames: list[dict]) -> str` | Hex SHA-256 of `json.dumps(round_floats(frames, 4), sort_keys=True, separators=(",", ":")).encode("utf-8")` (P3). `frames` is a clip's `frames` list exactly as in `motion.json`. Plain Python; adapters may import it. |
| `file_sha256(path) -> str` | Hex SHA-256 of the file, read in 1 MiB chunks. |
| `load_json(path) -> Any`, `write_json(path, data, indent=None) -> None` | UTF-8; `write_json` adds a final newline; compact separators when `indent` is None; creates the folder. |
| `resolve_path(base_file, path) -> str` | Absolute `path` unchanged; else joined to `dirname(base_file)`; always `os.path.abspath`. |
| `validate_motion(data) -> None` | Rules 1-7 above; raises `HandEditError`. |
| `clip_key_frames(clip) -> list[int]` | Rule 4. |
| `clip_end(clip) -> int` | `clip["start"] + len(clip["frames"]) - 1`. |
| `version_too_new(saved: tuple, writes: tuple) -> bool` | `tuple(saved) > tuple(writes)`. Plain Python. |
| `version_message(command, blend, saved, writes) -> str` | `<command>: <blend> was saved with Blender <M>.<m> (file format <a>.<b>.<c>); this Blender writes format <x>.<y>.<z>. Run the import with Blender <M>.<m> or newer.` (`<M>.<m>` = first two numbers of `saved`, P5). |
| `open_blend(path) -> None` | Missing file: `HandEditError("<path>: file not found")`; else `bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)`. |
| `require_current_blender(command, blend) -> None` | If `version_too_new(tuple(bpy.data.version), tuple(bpy.app.version_file))` raises `HandEditError(version_message(...), EXIT_OLD_BLENDER)`. Call it right after `open_blend`. Both are file-format versions, so they compare like for like (research log Q2). |
| `fcurves_of(action) -> list` | `[f for layer in action.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves]`. Blender 5.3 has no `Action.fcurves` (research log Q3; PoC `bake.py:132-144`). |
| `use_action(rig, action) -> None` | `rig.animation_data_create()` if needed; `ad.action = action`; if `ad.action_slot is None and action.slots`: `ad.action_slot = action.slots[0]` (PoC `anim_cutscene.py:583-584`). |

## Edge cases

| Case | Result |
|---|---|
| Untouched file | Every clip `changed: false`; every `largest_change` below the limits; no `frames`. |
| User deletes a key, moves it in time, or adds one | Import reads the shown pose; no failure. |
| User deletes `<Figure>_edit` or `_untouched`, or the rig object | Exit 1, message in step 2. |
| User renames a figure's rig object | Same as a missing rig object. The skill tells her not to rename. |
| Edit moves a handle at a key shared by two clips | Both clips change. Shown pose is what counts. |
| Edit between keys of clip A changes the curve into clip B's first keys | Honest result: B may also change (Blender's smooth curves spread an edit to the neighbouring key). Tests pick keys that do not do this. |
| Clip frames outside `frame_start`-`frame_end` | Cannot happen; the range covers all clips. |
| Two clips of one figure with a gap between them | Allowed; gap frames are never read. |
| Remake over an edited file | Refused (exit 1) unless `--force`. |
| Bone in `frames` missing from the rig | `key_pose` raises `HandEditError` `bone '<b>' of clip <id> not found in <Figure>` (exit 1). |
| Saved with a newer Blender | Exit 2, nothing written. |
| Bones with non-uniform scale, or inherit-rotation turned off | Not supported (see gaps). |

## How it is tested

Real Blender 5.3. Each test builds its own small rig in `tests/run_blender_tests.py`. Run: `blender -b --factory-startup --python blender-hand-edit/tests/run_blender_tests.py`. Output: one line `PASS <id> <name>` or `FAIL <id> <name>: <reason>` per test, then `RESULT: PASS (<n> cases)` or `RESULT: FAIL (<n> failed of <n>)`; exit 0 or 1. The runner builds files in a fresh temp folder (`tempfile.mkdtemp`) and runs each command as a child process, `[bpy.app.binary_path, "-b", "--factory-startup", "--python", <handedit.py>, "--", ...]`, so exit codes and messages are the real ones.

Fixture, function `make_rig_blend(path)`: armature object `TestRig`, bones (head -> tail in armature space, roll 0): `Hips` (0,0,1)->(0,0,1.2); `Spine` (0,0,1.2)->(0,0,1.6), parent `Hips`; `UpperArm.L` (0.1,0,1.55)->(0.4,0,1.55), parent `Spine`; `LowerArm.L` (0.4,0,1.55)->(0.7,0,1.55), parent `UpperArm.L`, connected; `Hand.L` (0.7,0,1.55)->(0.8,0,1.55), parent `LowerArm.L`, connected. One small cube mesh parented to the rig with an Armature modifier. Saved to `thief.blend`.

Fixture, function `make_motion(path, cut_error_m=0.0)`: one figure `A`, `rig_blend` `thief.blend`, `rig_object` `TestRig`, `location [1, 2, 0]`, `yaw_deg 90`, handles `[{"name":"Hand.L","upper":"UpperArm.L","lower":"LowerArm.L","end":"Hand.L","pole_offset":[0,0.35,0]}]`, `tolerance_m 0.01`, `fps 30`, `blend_out "scene.blend"`. Two clips: `c1` start 0, 13 frames; `c2` start 12, 13 frames; `pose_keys` `[0,3,6,9,12]` for both (they touch: 12 == 0 + 13 - 1). Frame `i` of `c1` (0-12): `UpperArm.L` quat = rotation about local X by `(10 + 3 i)` degrees, `LowerArm.L` by `(30 + 4 i)` degrees, `Hips` loc `(0, 0.01 i, 0)`, `Hand.L` identity; `c2` frame `i`: `UpperArm.L` `(46 + 3 i)` degrees, `LowerArm.L` `(78 - 2 i)` degrees, `Hips` loc `(0, 0.12 + 0.01 i, 0)`. A rotation about local X by `d` degrees is the quaternion `[cos(d/2), sin(d/2), 0, 0]`. `cut_error_m` adds that much to `c2` frame 0 `Hips` loc y. Markers `[{"name":"c1","frame":0},{"name":"c2","frame":12}]`.

| ID | File and test function | Asserts |
|---|---|---|
| A1 | `run_blender_tests.py: test_a1_untouched_round_trip` | `anim-edit` exits 0 and `scene.blend` exists. In the saved file: actions `A_edit` and `A_untouched` exist; `rig.animation_data.nla_tracks` is empty; bones `IK_Hand.L`, `Pole_Hand.L` exist; fps 30; frame range 0-24; two markers at 0 and 12. `anim-import` exits 0; `edited.json` has 2 clips, both `changed: false`, no `frames`, `largest_change.radians < 0.002` and `metres < 0.0002`, `blender_version` equals the running version, each `base_sha256` equals `frames_sha256` of the fixture clip's frames. The `anim-edit` output has a line matching `elbow off by up to ([0-9.]+) cm`; that number is `<= 1.0` (`tolerance_m` x 100). |
| A2 | `test_a2_one_clip_changed` | After A1's edit, in-process: open `scene.blend`, set `IK_Hand.L` `location.y += 0.05` and `keyframe_insert("location", frame=6)`, save. `anim-import` exits 0: `c1` `changed: true` with 13 `frames`, `largest_change.metres` between 0.04 and 0.08; `c2` `changed: false`. Each frame of `c1` has keys `loc`, `quat`, `arm_quat`, `arm_head` for every bone of the clip. In `c1`, `frames[0]["UpperArm.L"]` and `frames[0]["Hips"]` `loc` equal the fixture and `quat` equals the fixture `q` or `-q`, within 1e-4. If the IK solve misses 1e-4 for `UpperArm.L`, measure the error and use the smallest of 1e-3 / 1e-2 that passes; report the measured error. |
| A3 | `window_autokey_test.py` | See [ci.md](ci.md) section "Window test". |
| A4 | `test_a4_remake_guard` | After A2's edit: `anim-edit` again exits 1 and prints `--force`; `scene.blend` bytes unchanged; with `--force` exit 0 and a following `anim-import` reports 0 changed. |
| A5 | `test_a5_cut_mismatch` | `make_motion(cut_error_m=0.05)`: `anim-edit` exits 1, the message names `c1` and `c2`, and no `scene.blend` is written. |
| A6 | `test_a6_cli` | No command: exit 64. `anim-import --blend <missing>`: exit 1, message ends `file not found`. `check --model <missing>` exits 0. Proves the exit code reaches the shell and `__file__` is set. |
| A7 | `test_a7_cut_shared_key` | In A1's saved file: the keyed frames of `A_edit` location curves of `Hips` include 12 exactly once, and `rig.pose.bones["Hips"]` shown at frame 12 equals the fixture value within 0.01 m. |
| A8 | `test_a8_cut_shared_handle_move` | From a fresh copy of `scene_a1.blend` (not A2's file): set `IK_Hand.L` `location.y += 0.05` and `keyframe_insert("location", frame=12)`, save. `anim-import` exits 0; `c1` and `c2` both `changed: true` (a neighbour may change too). |

Plain-Python tests of this spec (`common.py`: `frames_sha256`, `round_floats`, `version_too_new`, `version_message`, `validate_motion` bad inputs, `clip_key_frames`) are in `tests/test_plugin.py` ([ci.md](ci.md)).

## Known gaps

1. Bone scale, shear and non-default inherit settings are not read or written; only location and quaternion turn.
2. Only two-bone limbs get handles.
3. `anim-import` names the Blender to use from the first two numbers of the file-format version (P5); this holds for 2.76 and 5.3 (research log Q2) but was not checked for later releases.
4. A move of the Root bone is not separate from Hips in the PoC adapter (`anim_cutscene.py:606`); that is the adapter's concern, not the plugin's.
5. The pole angle search uses one probe frame per handle (PoC `:430`); a rig whose roll differs along the limb may show a larger miss, printed as `elbow off by up to ... cm`.
6. `anim-edit` was not run against any rig except the test rig at the time of writing; the implementation agent must run A1-A7.
