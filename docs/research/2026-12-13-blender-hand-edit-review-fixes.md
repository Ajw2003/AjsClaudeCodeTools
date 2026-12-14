# Research: exact changes for five reviewer findings (blender-hand-edit)

Date: 2026-12-13. Worktree: `C:\Users\aj\Desktop\GameDev\AjsClaudeCodeTools-handedit`, folder `blender-hand-edit/` (called BHE below). Reviewer log: `BHE/docs/review.md`.

## Question

For findings F3-4, H1, M1, M2 and M5 in `BHE/docs/review.md`: what must change, where (file:line), and the exact expected text or values.

## How I searched

- Read files with line numbers (Read and `cat -n`). Searched with `grep -n`.
- Measured SKILL.md size with `wc -c` (5,415 bytes). Measured the projected size by printing the two replacement lines and counting bytes. No project file was changed.
- Blender was not run. Values below come from reading code and fixtures, not from a run.
- Could not check the PlunderSpell PoC line numbers (see "Not checked").

## Findings

### 1. F3-4: SKILL.md PlunderSpell citations

- Spec: `BHE/docs/systems/skill.md:52-55` (section `## Worked example: PlunderSpell`, "(short)").
- Required text, bullet 1 (spec line 53, replaces SKILL.md line 43):
  `- Out: \`anim_cutscene.py edit\` retargets the solved cutscene clips onto the thief's skeleton, picks pose keys per clip (\`_pose_frames\`, \`anim_cutscene.py:275\`), shots touch (\`_shot_starts\`, \`:261\`), arm handles on \`UpperArm.L/R\`, \`LowerArm.L/R\`, \`Hand.L/R\` with a pole 0.35 m out (\`:400\`).`
- Required text, bullet 2 (spec line 54, replaces SKILL.md line 44):
  `- Back: per bone \`Qx_ref = q_bone_armature @ rest_q^-1 @ correction\` (\`:601\`); hips \`= (Hips head - rest Hips head) / hip_scale\` (\`:607\`); the edit is refused when \`base_sha256\` no longer matches (\`:614-615\`).`
- Where: SKILL.md `BHE/plugins/blender-hand-edit/skills/blender-hand-edit/SKILL.md:41-47`. Heading at line 41; bullets at lines 43-44 change; line 45 is the follow-up bullet.
- Spec line 55 says "Switching that script to this plugin is a follow-up in the session that owns that branch." SKILL.md line 45 says "Moving that script onto this plugin is a follow-up in the session that owns it." The wording differs. The spec does not say it must match; this is a separate small mismatch.
- Size: SKILL.md is 5,415 bytes now (`wc -c`). Lines 43-44 are 428 bytes; the spec replacement is 500 bytes. Projected size 5,487 bytes, under the 6,500 limit (`BHE/tests/test_plugin.py:87`). The review's "about 60 bytes" is low: the real growth is 72 bytes. Room left after the change: 1,013 bytes.

### 2. H1: A2 fixture values and key path

- Fixture (`BHE/tests/run_blender_tests.py`):
  - `c1` frame 0 `UpperArm.L`: `rot_x(10 + 3*0)` (line 79). `rot_x` (lines 73-75) gives `[cos(d/2), sin(d/2), 0, 0]`. For 10 degrees: quat `[0.996195, 0.087156, 0.0, 0.0]` (6 dp, as edited.json stores it). `loc [0, 0, 0]`.
  - `c1` frame 0 `Hips`: `loc [0, 0.01*0, 0]` = `[0.0, 0.0, 0.0]`; `quat [1, 0, 0, 0]` (line 81).
- Key path in edited.json, written by `anim_import.py:67-73` and `_rows`:
  `edits["clips"][k]["frames"][0]["UpperArm.L"]["quat"]` (and `["loc"]`), where `k` is the clip with `"id": "c1"`. Each frame is `{bone: {loc, quat, arm_quat, arm_head}}`. `frames` only exists when `changed` is true (`anim_import.py:71-72`). In A2, `c1` is changed, so this key exists.
- Where to add: A2 is `run_blender_tests.py:168-187`. Add the assertion after line 181, when `c1` is known to be changed.
- Caveat: `constrain_handles` puts an IK constraint on `LowerArm.L` with `chain_count = 2` (`anim_edit.py:210-213`). That chain is `LowerArm.L` and `UpperArm.L`. So the shown `UpperArm.L` at frame 0 comes from the IK solver, not pure forward kinematics. It may not match the fixture to 1e-4. `Hips` is not in the chain, so its check should hold. Not verified: run the test once and print the values before fixing the tolerance.

### 3. M1: the "elbow off by up to" line and how A1 reads it

- Print site: `BHE/plugins/blender-hand-edit/scripts/handedit_lib/anim_edit.py:253-254`:
  `    {rig.name} handle {h['name']}: pole angle {best:.1f} degrees, elbow off by up to {worst * 100:.1f} cm at the keys`
  The rig name is `A` in the test, since `append_rig` renames it (`anim_edit.py:61`). Example: `    A handle Hand.L: pole angle <A> degrees, elbow off by up to <X> cm at the keys`.
- Second print, the tolerance line: `anim_edit.py:380-381`: `  A: <K> pose keys, <E> more so Blender plays within 1.0 cm of the motion` (1.0 = `tolerance_m` 0.01 times 100).
- How A1 reads it: `test_a1_untouched_round_trip` already calls `code, out = run_handedit(["anim-edit", ...])` (`run_blender_tests.py:143`). `out` is stdout plus stderr (`run_blender_tests.py:29`). Parse it with `re.search(r"elbow off by up to ([0-9.]+) cm", out)`, then assert the number is `<= 1.0`. The `<= 1.0` limit is `motion["tolerance_m"] * 100`.
- The spec lists the same line format at `docs/systems/anim-edit-import.md:147`.

### 4. M2: moving IK_Hand.L at shared cut frame 12

- Spec: `BHE/docs/systems/anim-edit-import.md:200`: "Edit moves a handle at a key shared by two clips | Both clips change. Shown pose is what counts."
- So both `c1` and `c2` should report `changed: true`. Spec line 201 adds that a neighbour may also change.
- Why both change: the shared frame 12 is `c1` frame 12 (last) and `c2` frame 0 (first). `compare_clip` (`anim_import.py:51-59`) checks all frames of each clip, so both see the change.
- Where to add: a new test A2b after A2. Note that A2 saves the edit into `scene.blend` in place (`run_blender_tests.py:173-177`). A2b must start from a fresh copy, `scene_a1.blend` (made at `run_blender_tests.py:145`). Otherwise A2's frame-6 change is still in the file.
- Expected: frame 12 `IK_Hand.L` `location.y += 0.05` with `keyframe_insert(..., frame=12)`; `anim-import` exit 0; `c1["changed"]` true; `c2["changed"]` true.

### 5. M5: file_has_edits and the version check

- Anim: `BHE/plugins/blender-hand-edit/scripts/handedit_lib/anim_edit.py:327-337`. `common.open_blend(blend)` at line 331. Call site: line 389 (`file_has_edits(out)` before `read_factory_settings` at line 393).
- Mesh: `BHE/plugins/blender-hand-edit/scripts/handedit_lib/mesh.py:167-171`. `common.open_blend(blend)` at line 170. Call site: line 228.
- Existing version check: `common.require_current_blender(command, blend) -> None`, `BHE/plugins/blender-hand-edit/scripts/handedit_lib/common.py:241-245`. It raises `HandEditError(version_message(...), EXIT_OLD_BLENDER)` (exit 2). It must be called right after `open_blend`. Pure helper: `common.version_too_new(saved, writes)` at `common.py:223-224`.
- Existing use, the pattern to copy: `anim_import.py:112-113` (`open_blend(blend, "anim-import")` then `require_current_blender("anim-import", blend)`); `mesh.py:274-275` the same with `"mesh-import"`.
- Exit code path: `handedit.py:55-57` returns `err.code`, so exit 2 reaches the shell.
- Note: `file_has_edits` has no command name parameter. The fix must pass one, e.g. `file_has_edits(blend, command)`, and call `common.require_current_blender(command, blend)` after line 331 (anim) or line 170 (mesh). Callers: `anim_edit.py:389` passes `"anim-edit"`; `mesh.py:228` passes `"mesh-edit"`.

## Not checked, and why

- PlunderSpell PoC line numbers (`anim_cutscene.py:261, 275, 400, 601, 607, 614-615`). Two copies exist, in the worktrees `admiring-jang-695cdb` and `funny-booth-b2f7c5` under `GameDev\PlunderSpell`. My attempt to read them was blocked by a PreToolUse hook (lean-rules loop policy) because the path has a `.claude` segment. I did not work around it. Check them with the owner before final text.
- Blender behaviour: no run. Whether `UpperArm.L` at frame 0 matches the fixture within 1e-4 (IK caveat above), and whether the frame-12 edit changes both clips in practice.
- F3-5 and F4-5 (manual run, CI run): outside this question.

## Open questions

A. Replace SKILL.md line 45 with the spec line 55 wording? (suggested: yes, one-line change, keeps spec and skill identical)
B. For H1, tolerance: keep 1e-4 for `UpperArm.L` and tighten only `Hips`, or loosen `UpperArm.L` to the IK solver error after measuring? (suggested: measure first, then decide)
C. file_has_edits signature: add a `command` parameter (suggested), or hard-code `"anim-edit"` / `"mesh-edit"` inside each function?
