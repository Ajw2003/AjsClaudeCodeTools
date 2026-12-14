# Design: hand-edit-visual-page
Date: 2026-12-13. Mode: unattended. Size: short.

## 1 Intent
A visual page that shows what the blender-hand-edit plugin (worktree `C:\Users\aj\Desktop\GameDev\AjsClaudeCodeTools-handedit`, folder `blender-hand-edit/`) does and how, made from real Blender 5.3 screenshots and real command output. Success: a reader sees both loops (animation, mesh) working, step by step, with each screenshot and printed line taken from an actual run.

## 4 Approaches
A. Published artifact page (one HTML file, screenshots inlined as data URIs). Gains: one link, works on phone. Costs: none worth naming.
B. Markdown doc with PNGs in the repo. Gains: lives with the code. Costs: not visual, adds binaries to the repo.
Recommended: A, because the user asked for a visual page.

## 5 Decided
All (Manager's call, unattended):
- Demo built by scratchpad scripts `demo/make_demo.py` and `demo/shot.py` (outside the repo), using the test rig from `tests/run_blender_tests.py:45-96`: 2 clips "wave" and "reach", IK hand handle moved 15 cm up at frame 6; model hero.glb (Cube + Cone), one Cube corner raised 50 cm.
- Screenshots: real Blender windows (not renders), at least: animation scene before edit, after edit (frame 6), mesh edit file before and after.
- Page shows: the two loops as step rows, each step with its command, the exact lines printed (from the demo log), and a screenshot; the five commands; the safety guards (remake refused, check marker, version gate) with their real messages; test results 9/9, 13/13, A3.
- Look: Blender's own UI colours (dark grey ground, orange selection accent, blue support).
- Nothing in the repo changes except docs (this design, handoff, decisions log).
