# Review: blender-hand-edit build and demo run

Date: 2026-12-13. Reviewer: final pass. Scope: code against docs/design.md, the four specs, the roadmap done-criteria and decisions-log. I read the code and the evidence files; I did not run Blender. I re-ran one baseline check myself (item 4).

FINAL: FAIL (two small reasons, neither is a code bug). F3 criterion 4 is not met (the skill leaves out the cited line numbers the spec requires). F3 criterion 5 and F4 criterion 5 were not run, and an unchecked criterion counts as not passing. Fix the first, run the other two, and this is a PASS on what I saw.

## Criteria table (roadmap formula: passing / all x 100, rounded down)

| ID | Criterion | Result | Evidence |
|---|---|---|---|
| F1-1 | files and spec functions exist | PASS | read all 6 files; every function in the anim-edit-import.md tables is defined (anim_edit.py:13-384, anim_import.py:10-109, common.py, handedit.py:47-61) |
| F1-2 | P6, P7, P9 | PASS | j1.txt: 9/9, exit 0 |
| F1-3 | A1 | PASS | j2.txt line 3 |
| F1-4 | A2, A4, A5, A6, A7 | PASS | j2.txt lines 6-12 |
| F1-5 | A3 window | PASS | j3.txt "PASS A3 window auto-key", exit 0 (see M3 below) |
| F1-6 | P7 version functions | PASS | j1.txt P7; test_plugin.py:119-121 |
| F1 | | 6/6 = 100% | |
| F2-1 | mesh.py functions | PASS | mesh.py:16-297 has every name the spec lists |
| F2-2 | M1 for glb, obj, blend | PASS | run_blender_tests.py:270 loops the three; j2.txt line 27 |
| F2-3 | M2, M3 | PASS | j2.txt lines 47, 57 |
| F2-4 | M4-M7 | PASS | j2.txt lines 67-96 |
| F2-5 | P8 | PASS | j1.txt |
| F2 | | 5/5 = 100% | |
| F3-1 | exact frontmatter | PASS | SKILL.md lines 1-4 match skill.md |
| F3-2 | P5, at most 6,500 bytes | PASS | 5,415 bytes; P5 passes |
| F3-3 | headings in order | PASS | SKILL.md headings equal the outline; P5 checks the order |
| F3-4 | PlunderSpell example with the cited lines | FAIL | SKILL.md "Worked example" has no line numbers. skill.md asks for `:275`, `:261`, `:400`, `:601`, `:607`, `:614-615` |
| F3-5 | manual new-session run | NOT RUN | not run, counts as not passing |
| F3 | | 3/5 = 60% | |
| F4-1 | plugin.json | PASS | name, version 0.1.0 and description equal ci.md |
| F4-2 | marketplace entry | PASS | .claude-plugin/marketplace.json:29-33 equals ci.md |
| F4-3 | workflow equals spec | PASS | .github/workflows/blender-hand-edit.yml read line by line against ci.md |
| F4-4 | RESULT: PASS (9 cases) | PASS | j1.txt |
| F4-5 | CI run green | NOT RUN | waits for Eden's push approval |
| F4 | | 4/5 = 80% | |

## 1) Does the code do what the design and specs say?

Yes, on everything I could read. Checked: version gate in both imports (common.py:166-171, exit 2); the 0.002 rad and 0.2 mm thresholds (common.py:17-18, anim_import.py:51-59); `base_sha256` fixed at edit time (anim_edit.py:340-342, 401); import reads the shown pose, never raw curves (anim_import.py:33-48); shared cut key (anim_edit.py:29, 34); remake guard in both edits; mesh export skips the untouched collection (mesh.py:247-268); marker and `check` rules (mesh.py:188-206); the extra keys loop stops at 30 rounds (anim_edit.py:291-304). The demo log matches: untouched import 0 of 2 changed, one handle edit changed only "wave", the remake was refused with exit 1, `check` went 0 then 1 after import. The four screenshots show a Blender 5.3 window with the posed arm moved and the cube corner moved, and the hidden `handedit_untouched` collection is in the outliner. Differences from the spec that are harmless: `read_scene_info` and `open_blend` take an extra argument for nicer messages.

## 2) Could a test pass while the behaviour is wrong?

Yes, in three places.

HIGH
- H1 Nothing proves the `loc` and `quat` written to edited.json are right. This is the exact data the game gets ("what my keys show"). `shown_basis` (anim_import.py:16-24) is the P1 formula from the Documentation agent, never checked. A2 (run_blender_tests.py:181-187) only checks key names, a 13 frame count and the metres range. Unchanged clips write no frames, so A1 cannot catch it either. A wrong parent-rest formula would pass all 13 tests. Fix: in A2, for c1 frame 0 (a frame the edit did not touch) assert the `UpperArm.L` and `Hips` `loc` and `quat` equal the fixture frame within 1e-4, and `LowerArm.L` `quat` at the edited frame is not the fixture value.

MEDIUM
- M1 A1 compares `_edit` with `_untouched`, and both are the same keys by construction (anim_edit.py:316-319). So A1 passes even if Blender plays the motion badly. The only fit check is A7 on one bone at one frame (run_blender_tests.py:228-230). anim-edit prints "elbow off by up to X cm" and "within 1.0 cm" (anim_edit.py:253, 380) but no test reads these. The demo log shows 0.0 cm and "2 more keys", so it works on the demo rig. Fix: in A1 parse the printed "elbow off by up to" value and assert it is at most 1.0 cm; also assert Hand.L head at a mid key is within `tolerance_m` of the motion.
- M2 A2 edits at frame 6 only, a frame no clip shares. The documented case "handle moved at a shared cut key changes both clips" (spec edge table) and the keep_edits_local effect on a neighbour are tested only in the one direction. Fix: add A2b moving the handle at frame 12 and expect both clips changed.
- M3 A3 uses its own one-bone rig (window_autokey_test.py:23-37), so it proves Blender's auto-key, not that auto-key behaves on an anim-edit scene (IK handles, `_edit` slot, no-smoothing curves). j3.txt also shows four "Could not insert key into FCurve ...location[1]/[2]" warnings that nobody explained. The result is still right (x_at_1 0.1, keys [1,5,10]). Fix: add a second window pass that opens a scene made by anim-edit; read the warning cause.

LOW
- L1 M6 (fbx) only checks the marker; it never reloads the .fbx to see the moved vertex (run_blender_tests.py:355-359). M2 does this for glb, obj and blend.
- L2 The exit-2 path (a really newer file) is tested only through the pure functions. This is accepted in roadmap F1-6, so it is not a fail.
- L3 `test_m3_check` has a trivial `expect(marker, ...)` (run_blender_tests.py:324).

## 3) Done-criteria met now and percentages

F1 100%, F2 100%, F3 60%, F4 80% (table above). The roadmap table still says 0 for every feature and "nothing is built" in its first paragraph. Update it (LOW, docs/roadmap.md:3-10).

## 4) Are the repo-wide failures caused by this branch?

No. Evidence:
- j4/j5 and b2/b3 show the same cp1252 print crash and the same overnight_loop FileNotFoundError on this branch and on b6928df3.
- With UTF-8 output the branch shows 3 of 1537 failing: safe_git (os.symlink, Windows error 1314, a privilege the user account lacks), design_loop #646 and #647 (b4.txt lines 568-569, 2106-2108).
- I ran the baseline for those parts myself on the pre-plugin worktree with `PYTHONIOENCODING=utf-8 ... verify.py --parts design_loop,safe_git` (output in scratchpad tests/rev_base.txt). It shows the same three: safe_git crash at the same os.symlink line, design_loop #646 and #647. It also showed one extra failure (pagecheck 401) that the branch run did not, so these suites are a little flaky.
- `git diff --stat b6928df3 HEAD` outside blender-hand-edit/ is only .claude-plugin/marketplace.json (+5) and the new workflow (+30). Neither is read by those checks.

## Other findings

MEDIUM
- M4 Proposals P1-P19 in decisions-log.md are still marked "need the user's approval", and the code depends on them (P1 shown basis, P4 exit 64, P10 tolerances, P11 export without backup). Only keep_edits_local has Eden's yes. Fix: show P1-P19 to Eden at the final approval, as handoff.md section 4 already says.
- M5 `file_has_edits` for anim and mesh opens an existing output file with no version check (anim_edit.py:327-337, mesh.py:167-171). A file saved by a newer Blender is read and then overwritten. Fix: call `require_current_blender` after `open_blend` there.

LOW
- L4 anim-edit's remake guard sees only key changes. A pose moved with auto-key off is not a key change, so it is not protected. The import would not see it either, so it is consistent, but say it in the skill's step 3 ("keep auto-key on" is there; add "unkeyed moves are lost").
- L5 mesh-import selects objects with `select_set(True)` (mesh.py:266-267); a hidden object stays unselected and is silently left out of an fbx/glb export. Fix: unhide or fail with a message.
- L6 `.gltf` marker hash covers the .gltf only (accepted as P11), so a changed .bin is not seen by `check`.
- L7 SKILL.md exit-code line repeats "(exit 2)" (SKILL.md line 14) only to satisfy P5 text. Harmless; reword.
- L8 Uncommitted: docs/decisions-log.md, docs/handoff.md modified and docs/systems/visual-page.md untracked. Commit them (not done by me).
- L9 `__pycache__` folders exist in the plugin folder; ignored by .gitignore and by P4, fine.

## Fixes in order
1. Add the cited line numbers to SKILL.md "Worked example" (about 60 bytes; there is room, 1,085 bytes left) or change skill.md and roadmap F3-4 with Eden's yes.
2. Add the H1 assertion to A2, then M1, M2.
3. Run F3-5 by hand and F4-5 after Eden approves the push.
4. Update roadmap percentages; show P1-P19 to Eden; commit the docs.

---

# Round 2 (commit ca527f76 against 8c80e9ab)

Read the diff, p.txt (test_plugin PASS 9 cases) and b2.txt (run_blender_tests PASS 14 cases, A2 error 3.02e-07). Did not run Blender.

1) Round-1 findings
- F3-4 FIXED: SKILL.md "Worked example" now equals skill.md:53-55 word for word, with `:275 :261 :400 :601 :607 :614-615`. Size 5,497 bytes, under 6,500; P5 passes.
- H1 FIXED: A2 compares c1 frame 0 UpperArm.L (quat up to sign, loc) and Hips (loc, quat) with the fixture, tolerance 1e-4, measured 3.02e-07. The check is real: it covers the IK-solved bone and the unedited frame.
- M1 FIXED: A1 reads "elbow off by up to X cm" from the anim-edit output and asserts X <= tolerance_m x 100 (1.0 cm). It fails if the line is missing.
- M2 FIXED: A8 starts from a fresh scene_a1.blend, moves IK_Hand.L at shared frame 12, and asserts both clips changed. PASS in b2.txt.
- M5 FIXED in code: both file_has_edits take `command` and call require_current_blender after open_blend; both callers updated (anim_edit.py:390, mesh.py:229). Gap, not blocking: no test opens a newer-version file there, which cannot be made on Blender 5.3 (same limit as roadmap F1-6). The existing remake-guard tests still pass, so the new call does not break the normal path.

2) Breakage: none found. Only the two call sites use file_has_edits (grep). A3 (window_autokey_test.py) uses its own one-bone rig and does not import handedit_lib, so ca527f76 cannot change its result; the earlier PASS stands.

3) Roadmap now: F1 6/6 = 100%, F2 5/5 = 100%, F3 4/5 = 80% (F3-5 not run), F4 4/5 = 80% (F4-5 not run). roadmap.md matches.

Still open, not criteria: M3 (A3 not run on an anim-edit scene; unexplained "Could not insert key" warnings), M4 (proposals P1-P19 still need Eden's yes), L1-L7. None blocks a PASS under the roadmap's own criteria.

Nothing other than F3-5 and F4-5 blocks a PASS. Those two are not run, and under the roadmap rule an unchecked criterion is not passing, so this PASS is conditional on them.

FINAL: PASS (code and tests; F3-5 and F4-5 remain to be run by hand and after the push)
