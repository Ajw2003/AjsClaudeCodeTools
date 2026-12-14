# Handoff: blender-hand-edit plugin

## 1 Last updated
2026-12-13, evening. Loop step: implementation. Committed mid-implementation because the usage limit was near.

## 2 Goal
A Claude Code plugin so every animation or model Claude generates, in any project, comes with a Blender file Eden can tune by hand, and an import brings her changes back exactly.

## 3 Mode
Standard. Next approval awaited: Eden's final approval after the reviewer's pass. Then ask her before pushing.

## 4 Done
- Design approved by Eden: docs/design.md (plugin kind, location, animations and meshes, edited mesh replaces the model file).
- Specs: docs/systems/anim-edit-import.md, mesh-edit-import.md, skill.md, ci.md. Open choices logged as proposals P1-P19 in docs/decisions-log.md; list them to Eden at the final approval.
- All files the specs name are written (1829 lines of scripts and tests): plugins/blender-hand-edit/ (plugin.json, SKILL.md, scripts/handedit.py, scripts/handedit_lib/), tests/ (test_plugin.py, run_blender_tests.py, window_autokey_test.py), .github/workflows/blender-hand-edit.yml, one entry in .claude-plugin/marketplace.json.

## 5 In progress
Implementation finished. The implementation agent reported (not yet re-run by the tester agent or seen by the Manager):
- test_plugin.py: exit 0, 9 of 9 cases pass.
- run_blender_tests.py in Blender 5.3: exit 0, 13 of 13 cases pass (A1, A2, A4-A7, M1-M7; mesh round trips for .glb, .obj, .blend).
- window_autokey_test.py: exit 0, A3 passes in a real window (key on frame 10 replaced: [1,10] stays [1,10]; key between added: [1,5,10]).
- verify.py and verify_tools.py: exit 1, but the agent reports identical failures on a clean HEAD without the plugin (safe_git crash, design_loop #646/#647, verify_tools FileNotFoundError). Not diagnosed.
Decided by Eden 2026-12-13: KEEP it. (Was: agent added it beyond the spec): Blender 5.3 gives new curves auto_smoothing CONT_ACCEL, so moving one key bent the curve into the next clip (A2 failed: 1.8 mm change in an untouched clip). anim_edit.keep_edits_local() sets auto_smoothing NONE on every curve. Options: (a) keep it, (b) remove it and accept that a moved key can nudge a neighbouring clip.
Also: plain Python can import a pip bpy 5.2 here, so "inside Blender" is detected by bpy.app.binary_path being non-empty.

2026-12-13 late: a new session started the tester agent on the 5 checks below (outputs in that session's scratchpad `tests/j1-j5.txt`, temporary). Results (Manager checked the files): test_plugin 9/9 pass; run_blender_tests 13/13 pass; window A3 pass. verify.py and verify_tools.py exit 1 on this branch AND on the pre-plugin commit b6928df3 (same cp1252 print crash; same overnight.sh case 56 fail), so the plugin did not cause them. With PYTHONIOENCODING=utf-8, verify.py on this branch shows 3 of 1537 fail: safe_git (os.symlink needs a Windows privilege) and design_loop #646/#647 (not baselined). The reviewer could not start: this session's lean-rules loop is at stage research; it needs the user's bypass. Temporary worktree of b6928df3 at the scratchpad `base` folder (remove with `git worktree remove`). Demo scripts for a visual page (`demo/make_demo.py`, `demo/shot.py`) are in the same scratchpad, not in the repo.

## 6 Next step
From the repo root, run (through lean-rules:tester) and fix until all pass:
1. `python blender-hand-edit/tests/test_plugin.py`
2. `"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python blender-hand-edit/tests/run_blender_tests.py`
3. the window auto-key test as docs/systems/ci.md says (real window, must quit by itself)
4. `python claude-house-rules/plugins/house-rules/scripts/verify.py` and `python tools/verify_tools.py`
Then lean-rules:reviewer final pass/fail, then Eden's final approval, then ask before push.

## 7 Waiting on the user
Nothing now. Later: (a) final approval of the build, (b) push the branch yes/no.

## 8 Where things are
- Worktree: C:\Users\aj\Desktop\GameDev\AjsClaudeCodeTools-handedit, branch AjsAgent/blender-hand-edit (no upstream, so a plain push cannot reach main; push with `git push -u origin AjsAgent/blender-hand-edit` only after Eden says yes).
- Proof of concept (read only, owned by another session): PlunderSpell worktree admiring-jang-695cdb, Tools/ArtForge/anim_cutscene.py and anim_forge/bake.py.
- Blender 5.3: C:\Program Files\Blender Foundation\Blender 5.3\blender.exe.

## 9 Watch out
- Unverified (from the specs): sys.exit codes under `blender --python`; whether --factory-startup enables the FBX/glTF add-ons; the OBJ exporter's selection argument name; timer + temp_override + auto-key in a real window.
- Never use workspace.copy() (crashes Blender on reload); in 5.3 bone selection is pose_bone.select.
- If the implementation agent kept writing after this commit, `git status` shows its later changes: review and commit them.
