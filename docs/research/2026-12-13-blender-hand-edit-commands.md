# blender-hand-edit: what each command reads, writes and prints

**Question:** for anim-edit, anim-import, mesh-edit, mesh-import and check, what does each read, write and print (exact lines, exit codes), and how does it work; plus the workflow SKILL.md teaches.

**How:** read all of scripts/handedit.py (H), handedit_lib/common.py (C), anim_edit.py (E), anim_import.py (I), mesh.py (M) and skills/blender-hand-edit/SKILL.md (S), in full. Source reading only; Blender was not run. Paths are relative to P = C:\Users\aj\Desktop\GameDev\AjsClaudeCodeTools-handedit\blender-hand-edit\plugins\blender-hand-edit\ (H, C, E, I, M are under P\scripts\, C\E\I\M under scripts\handedit_lib\; S under P\skills\blender-hand-edit\).

**Shared behaviour**
- A refusal prints `handedit: error: <message>` and exits with its code (H:55-57).
- Unexpected exception: traceback, then `handedit: error: unexpected failure`, exit 1 (H:58-61).
- Bad arguments: `handedit: <argparse message>`, exit 64 (H:13-16).
- Exit codes: 0 ok, 1 refused or failed, 2 file saved by a newer Blender, 64 bad arguments (C:20-24).

## 1. anim-edit
- **Args:** `--motion` (required), `--out`, `--force` (H:22-25).
- **Reads:** motion.json (E:13-18, validated C:102-209); each figure's rig_blend, resolved against the motion folder (E:44-57, C:72-75); an existing output .blend (E:389).
- **Writes:** a new .blend at `--out`, or motion's `blend_out` (E:388). Inside: rig object renamed to the figure name (E:61); bone collection `Handles` (E:164); bones `IK_<handle>` and `Pole_<handle>` (E:156,158); IK constraint on the lower bone, COPY_ROTATION on the end bone (E:210-215); actions `<Figure>_edit` and `<Figure>_untouched` (E:363-364, 316-319); scene property `handedit` (JSON: format handedit-scene/1, fps, figures, clips with base_sha256) (E:340-342, 399-401); scene fps, frame range, timeline markers (E:307-313). A clean existing file at `--out` is overwritten silently (E:389).
- **Prints on success:**
  - `anim-edit: N figure(s), M clip(s) from <motion>` (E:392)
  - per handle: `    <rig> handle <name>: pole angle X degrees, elbow off by up to Y cm at the keys` (E:253-254)
  - per figure: `  <Figure>: K pose keys, J more so Blender plays within 1.0 cm of the motion` (E:380-381)
  - `anim-edit: wrote <out> (frames A-B, F fps)` (E:403). Exit 0.
- **Refusals (exit 1):**
  - `anim-edit: <motion>: file not found` (E:15)
  - `anim-edit: motion.json: <path>: <problem>` (C:81), e.g. `format: expected handedit-motion/1`
  - `anim-edit: <out> holds hand edits (the _edit action differs from _untouched). Run anim-import first; use --force to remake it and lose them.` (E:390-391)
  - `clips A and B overlap: ...` (C:190-191); `clips A and B touch at frame F but their poses differ: ...` (E:121-123)
  - `bone 'X' of clip C not found in <rig>` (E:41); `rig object 'X' not found in <blend>` (E:48, 56)
  - `<rig>: Blender's curves still drift more than N cm after 30 rounds` (E:303-304)
- **How it works:**
  1. Validate motion.json (C:102-209).
  2. Refuse if the output holds edits (E:389).
  3. Start an empty scene; append each figure's rig; check touching clips match within tolerance (E:384-395, 361).
  4. Key each pose frame, and key the handles by solving the arm to the wrist (E:367-374, 146-203).
  5. Fit the pole angle, then add keys until curves stay within tolerance, at most 30 rounds (E:377-378, 286-304).
  6. Save the _untouched copy, write scene info, save (E:379, 396-402).

## 2. anim-import
- **Args:** `--blend` (required), `--out` (H:27-28).
- **Reads:** the .blend (C:234-238); scene property `handedit` (I:10-13); rig objects and `_edit`/`_untouched` actions (I:83-98); the shown pose at each clip frame (I:33-48).
- **Writes:** JSON only: `<blend name>.edited.json` beside the .blend, or `--out` (I:118-119). The .blend is not saved (I has no save call). Frames are stored only for changed clips (I:67-73).
- **Prints on success:**
  - `  <clip id>: CHANGED, largest change R rad, M mm`, or `  <clip id>: unchanged` (I:122-123)
  - `anim-import: N of M clip(s) changed -> <out>` (I:125). Exit 0.
- **Refusals:**
  - exit 2: `anim-import: <blend> was saved with Blender S.S (file format S.S.S); this Blender writes format W.W.W. Run the import with Blender S.S or newer.` (C:227-231, 241-245)
  - exit 1: `anim-import: <blend>: file not found` (C:236); `... was not made by anim-edit (no handedit data)` (I:12); `... has no rig object 'X' ...` (I:89-90); `... has no action 'X_edit' ...` (I:95-96)
- **How it works:**
  1. Open the .blend; refuse if saved by a newer Blender (C:234-245).
  2. Read scene info; find each figure's rig and two actions (I:112-116, 83-98).
  3. For each clip frame, read the pose under `_untouched`, then under `_edit` (I:33-48, 101-106).
  4. A clip is changed if its largest turn exceeds 0.002 rad or any head moves over 0.2 mm (I:51-59; C:14-15).
  5. Build JSON with each clip's base_sha256 (I:62-80).
  6. Print per-clip lines and the total (I:120-125).

## 3. mesh-edit
- **Args:** `--model`, `--out` (both required), `--force` (H:29-32).
- **Reads:** the model: .fbx, .glb, .gltf, .obj or .blend (M:9, 16-20); an existing `--out` (M:228).
- **Writes:** a new .blend at `--out` (M:239). Inside: the imported meshes; a collection `handedit_untouched`, excluded from the view layer, holding copies `<name>_untouched` with custom property `handedit_matrix_world` (M:85-98); scene properties `handedit_format` (handedit-meshscene/1), `handedit_source`, `handedit_source_format`, `handedit_source_sha256`, `handedit_actions` (M:215-220). The model file is not changed.
- **Prints on success:**
  - `mesh-edit: N mesh object(s) from <model> -> <out>` (M:240)
  - if the model has animation: `mesh-edit: warning: <model> holds animation(s) <names>; they are not carried through the edit file or the import` (M:242-243). Exit 0.
- **Refusals (exit 1):**
  - `unsupported model format '.x' (use .fbx .glb .gltf .obj .blend)` (M:19)
  - `mesh-edit: <model>: file not found` (M:227)
  - `mesh-edit: <out> holds hand edits (an object differs from its _untouched copy). Run mesh-import first; use --force to remake it and lose them.` (M:229-230)
  - `mesh-edit: <model> holds no mesh object` (M:236)
  - `Blender add-on <module> is not available` (M:31)
- **How it works:**
  1. Check the format and that the model exists (M:225-227).
  2. Refuse if `--out` holds edits, unless `--force` (M:228).
  3. Reset to an empty scene, enable the importer add-on if needed, import (M:231-234).
  4. Refuse if there is no mesh (M:235-236).
  5. Make the untouched copies (M:237, 85-99).
  6. Store scene properties, save, print (M:238-244).

## 4. mesh-import
- **Args:** `--blend` (required), `--out` (optional; default is the recorded source model) (H:33-35; M:280).
- **Reads:** the edit .blend (M:274); scene properties; each mesh and its copy (M:147-164).
- **Writes**, only if something changed: the target model (overwrites the source by default) (M:294); `<target>.handedit.json` with format handedit-mesh/1, sha256, objects_changed, blender_version, date (M:178-185, 295). Before writing, the copies, their collection and the handedit scene keys are removed in memory (M:247-256, 293).
- **Prints per object, sorted:** `  <name>: CHANGED (<reasons>)` or `  <name>: unchanged` (M:284-286). Reasons: vertex count change; N vertices moved, largest X mm; faces changed; uv X changed; material slots changed; transform changed; new object; object deleted (M:108-164).
- **Prints on success:** `mesh-import: N object(s) changed; wrote <target>; marker <marker>` (M:296). Exit 0.
- **Prints if nothing changed:** `mesh-import: no object changed; nothing written`, exit 0, no file written (M:288-289).
- **Refusals (exit 1 unless noted):**
  - exit 2: too new, same wording as anim-import (C:245)
  - `mesh-import: <blend> was not made by mesh-edit (no handedit data)` (M:278)
  - `mesh-import: --out must keep the source format .<fmt>` (M:282)
  - `export failed for <path>: the model file may be partly written; ...` (M:69-70)
- **Warning:** `mesh-import: warning: the source held animation(s) ...` (M:292).
- **How it works:**
  1. Open the .blend; refuse if too new (M:273-275).
  2. Refuse without handedit data; pick the target; check its format (M:277-282).
  3. Compare each mesh to its copy: vertices (0.1 mm), faces, UVs, slots, transform (M:283, 108-164).
  4. Print per-object lines; stop if nothing changed (M:284-289).
  5. Remove the copies; write the target (M:293-294, 259-268).
  6. Write the marker; print the summary (M:295-296).

## 5. check
- **Args:** `--model` (required) (H:36-37).
- **Reads:** the model and `<model>.handedit.json` (M:188-206). Runs in plain Python (H:3).
- **Writes:** nothing. Prints one line:
  - exit 0: `check: <model> does not exist; nothing to overwrite` (M:190)
  - exit 0: `check: <model> has no hand-edit marker; safe to overwrite` (M:193)
  - exit 1: `check: <marker> is unreadable; treat <model> as hand-edited and do not overwrite` (M:201)
  - exit 1: `check: <model> was hand-edited (N object(s) on <date>) and is unchanged since; do not overwrite it` (M:205)
  - exit 0: `check: <model> changed since its marker was written (<date>); the marker is stale; safe to overwrite` (M:206)
- **How it works:**
  1. Model missing: exit 0.
  2. No marker: exit 0.
  3. Marker unreadable, wrong format or no sha256: exit 1 (M:194-201).
  4. Compare the marker's sha256 with the model's current hash (M:203).
  5. Equal: exit 1. Different: exit 0 (M:203-206).

## 6. Workflow SKILL.md teaches
SKILL.md has 6 animation steps and 5 model steps, not 4 (S:18-31).
- **Animation:** (1) generate motion.json (S:18); (2) run anim-edit; if it reports hand edits, run step 5 first or ask before `--force` (S:19); (3) tell the user where the .blend is and wait for her to save (S:20); (4) run anim-import with the Blender she saved with, or newer (S:21); (5) show per-clip lines and get approval for exactly those clips (S:22); (6) for approved changed clips, check base_sha256 and use the frames; refuse on mismatch; unchanged clips keep the generated motion (S:23).
- **Models:** (1) run check before any overwrite; exit 1 means ask (S:27); (2) run mesh-edit, then wait for her (S:28); (3) run mesh-import; it replaces the model only if something changed, and writes the marker (S:29); (4) show lines, get approval, otherwise restore the model from version control (S:30); (5) animations are not carried; the commands warn (S:31).

## Could not check
- Blender was not run, so every behaviour above is read from source. Blender API calls (e.g. layered actions, C:250-251) were not checked against the bundled API docs.
- Failure paths not run, e.g. a clip bone missing from an untouched pose (I:101-106) would probably print the generic `unexpected failure` (H:58-61). This is inferred.
- docs/systems/anim-edit-import.md was not read.

## Open questions
- A. Show printed text exactly, including the `handedit: error:` prefix? **(suggested)**
- B. Include the IK, pole-angle and drift maths, or keep to the six steps per command?
