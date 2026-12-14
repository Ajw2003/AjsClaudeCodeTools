# Design: hand-edit-review-fixes
Date: 2026-12-13. Mode: unattended. Size: short.

## 1 Intent
Fix the reviewer's round-1 findings on blender-hand-edit (worktree `C:\Users\aj\Desktop\GameDev\AjsClaudeCodeTools-handedit`, log `blender-hand-edit/docs/review.md`): F3-4 citations, tests H1, M1, M2, version check M5, roadmap update. Research: `docs/research/2026-12-13-blender-hand-edit-review-fixes.md` in that worktree.

## 4 Approaches
A. Fix all five in one round. B. Fix only F3-4 (the criterion that fails). Recommended: A, because H1 covers the data that reaches the game.

## 5 Decided
All (Manager's call, unattended):
- F3-4: SKILL.md gets the spec text from docs/systems/skill.md:53-54 verbatim; line 45 also takes spec line 55 wording.
- H1: A2 asserts c1 frame 0 UpperArm.L and Hips loc/quat equal the fixture (q or -q). Tolerance 1e-4; if the IK solve misses it, measure and use the smallest of 1e-3 / 1e-2 that passes, and report the measured error.
- M1: A1 parses "elbow off by up to X cm" and asserts X <= 1.0.
- M2: new test A8 from a fresh copy of scene_a1.blend: move IK_Hand.L at frame 12; both clips changed (spec anim-edit-import.md:200).
- M5: file_has_edits in anim_edit.py and mesh.py take a command parameter and call common.require_current_blender(command, blend) after open_blend.
- Roadmap % and CHANGELOG updated; commit on the branch, no push (push needs Eden).
