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
The implementation agent was still running when this was committed. Its test results were NOT received. Treat every test as not run.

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
