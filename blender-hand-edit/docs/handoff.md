# Handoff: blender-hand-edit plugin

## 1 Last updated
2026-12-13, late night. Loop step: reviewer round 2 passed (unattended mode). Waiting on Eden.

## 2 Goal
A Claude Code plugin so every animation or model Claude generates, in any project, comes with a Blender file Eden can tune by hand, and an import brings her changes back exactly.

## 3 Mode
Unattended (turned on by the user 2026-12-13). Pushed 2026-12-13 with Eden's yes (origin/AjsAgent/blender-hand-edit at 2741967c).

## 4 Done
- Design approved by Eden: docs/design.md. Specs: docs/systems/anim-edit-import.md, mesh-edit-import.md, skill.md, ci.md, visual-page.md.
- Build: plugins/blender-hand-edit/, tests/, .github/workflows/blender-hand-edit.yml, one marketplace entry.
- Review round 1 FAIL (docs/review.md): no code bug; F3-4 citations, tests H1/M1/M2, version check M5. All fixed in ca527f76 (A8 added).
- Tests (Manager checked the output files): test_plugin 9/9; run_blender_tests 14/14 (A2 fixture error 3.02e-07, limit 1e-4); window test A3 PASS (before ca527f76; the reviewer confirmed ca527f76 cannot affect it).
- Review round 2: FINAL: PASS for code and tests. Roadmap: F1 100, F2 100, F3 80, F4 80.
- Repo-wide verify.py / verify_tools.py fail the same way on the pre-plugin commit b6928df3 (cp1252 print crash, overnight.sh case 56, safe_git symlink privilege, design_loop #646/#647); not caused by this branch.
- Visual explainer page (real screenshots and command output), private to the owner: https://claude.ai/artifact/S3j7hVTpfgq6g7wAMqEnwG

## 5 In progress
Nothing.

## 6 Next step
1. Eden: final approval of the build; review proposals P1-P19 in docs/decisions-log.md (still "need approval").
2. Pushed. CI did not run: the workflows run only on pull requests and on main, so F4-5 needs a pull request into main. Eden: open one yes/no.
3. F3-5: in a new Claude session in a scratch project, ask for a small animation with Blender and check it loads the skill and follows steps 1-3; write the result here.
4. Open, not blocking: M3 (A3 never run on an anim-edit scene; 4 "Could not insert key" warnings unexplained), L1-L7 in docs/review.md.

## 7 Waiting on the user
Final approval, P1-P19, and whether to open a pull request (CI runs only on one).

## 8 Where things are
- Worktree: C:\Users\aj\Desktop\GameDev\AjsClaudeCodeTools-handedit, branch AjsAgent/blender-hand-edit (no upstream).
- Proof of concept (read only, owned by another session): PlunderSpell worktree admiring-jang-695cdb, Tools/ArtForge/anim_cutscene.py and anim_forge/bake.py.
- Blender 5.3: C:\Program Files\Blender Foundation\Blender 5.3\blender.exe.
- Designs for the unattended loops, in the AjsClaudeCodeTools main checkout: docs/design/2026-12-13-hand-edit-visual-page-design.md, docs/design/2026-12-13-hand-edit-review-fixes-design.md.
- Temporary (session scratchpad, may be cleared): demo scripts demo/make_demo.py and demo/shot.py, test outputs, and a git worktree of b6928df3 in folder `base` (remove with `git worktree remove <path>`).

## 9 Watch out
- Never use workspace.copy() (crashes Blender on reload); in 5.3 bone selection is pose_bone.select.
- A window screenshot from a timer is written on the next redraw: quit Blender from a later timer, not in the same call.
- The lean-rules gate resets to research after a reviewer FAIL; a fix round runs the full loop again.
