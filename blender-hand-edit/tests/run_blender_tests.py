"""Real-Blender tests A1, A2, A4-A7 and M1-M7 for blender-hand-edit.
Run: blender -b --factory-startup --python blender-hand-edit/tests/run_blender_tests.py
Every file goes under a fresh temp folder; each command runs as a child process, so exit codes are the real ones."""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "plugins", "blender-hand-edit", "scripts")
HANDEDIT = os.path.join(SCRIPTS, "handedit.py")
sys.path.insert(0, SCRIPTS)
WORK = tempfile.mkdtemp(prefix="handedit_tests_")
STATE = {}


def run_handedit(args):
    """(exit code, stdout) of one handedit command in a fresh Blender; a timeout raises."""
    import bpy
    cmd = [bpy.app.binary_path, "-b", "--factory-startup", "--python", HANDEDIT, "--"] + args
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        raise AssertionError("timeout after 300 s: " + " ".join(args))
    return p.returncode, p.stdout + p.stderr


def folder(name):
    path = os.path.join(WORK, name)
    os.makedirs(path, exist_ok=True)
    return path


def sha(path):
    from handedit_lib.common import file_sha256
    return file_sha256(path)


# ---- fixtures ----

def make_rig_blend(path):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = bpy.data.armatures.new("TestRig")
    rig = bpy.data.objects.new("TestRig", arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    spec = [("Hips", (0, 0, 1), (0, 0, 1.2), None, False), ("Spine", (0, 0, 1.2), (0, 0, 1.6), "Hips", False),
            ("UpperArm.L", (0.1, 0, 1.55), (0.4, 0, 1.55), "Spine", False),
            ("LowerArm.L", (0.4, 0, 1.55), (0.7, 0, 1.55), "UpperArm.L", True),
            ("Hand.L", (0.7, 0, 1.55), (0.8, 0, 1.55), "LowerArm.L", True)]
    for name, head, tail, parent, connect in spec:
        b = arm.edit_bones.new(name)
        b.head, b.tail, b.roll = head, tail, 0.0
        if parent:
            b.parent, b.use_connect = arm.edit_bones[parent], connect
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh = bpy.data.meshes.new("RigCube")
    mesh.from_pydata([(x * 0.05, y * 0.05, 1 + z * 0.05) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], [],
                     [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    cube = bpy.data.objects.new("RigCube", mesh)
    bpy.context.scene.collection.objects.link(cube)
    cube.parent = rig
    cube.modifiers.new("Armature", "ARMATURE").object = rig
    bpy.ops.wm.save_as_mainfile(filepath=path)


def rot_x(degrees):
    h = math.radians(degrees) / 2
    return [math.cos(h), math.sin(h), 0, 0]


def make_motion(path, cut_error_m=0.0):
    c1 = [{"UpperArm.L": {"loc": [0, 0, 0], "quat": rot_x(10 + 3 * i)},
           "LowerArm.L": {"loc": [0, 0, 0], "quat": rot_x(30 + 4 * i)},
           "Hips": {"loc": [0, 0.01 * i, 0], "quat": [1, 0, 0, 0]},
           "Hand.L": {"loc": [0, 0, 0], "quat": [1, 0, 0, 0]}} for i in range(13)]
    c2 = [{"UpperArm.L": {"loc": [0, 0, 0], "quat": rot_x(46 + 3 * i)},
           "LowerArm.L": {"loc": [0, 0, 0], "quat": rot_x(78 - 2 * i)},
           "Hips": {"loc": [0, 0.12 + 0.01 * i + (cut_error_m if i == 0 else 0), 0], "quat": [1, 0, 0, 0]},
           "Hand.L": {"loc": [0, 0, 0], "quat": [1, 0, 0, 0]}} for i in range(13)]
    motion = {"format": "handedit-motion/1", "fps": 30, "blend_out": "scene.blend", "tolerance_m": 0.01,
              "figures": [{"name": "A", "rig_blend": "thief.blend", "rig_object": "TestRig", "location": [1, 2, 0],
                           "yaw_deg": 90, "handles": [{"name": "Hand.L", "upper": "UpperArm.L", "lower": "LowerArm.L",
                                                      "end": "Hand.L", "pole_offset": [0, 0.35, 0]}]}],
              "clips": [{"id": "c1", "figure": "A", "start": 0, "pose_keys": [0, 3, 6, 9, 12], "frames": c1},
                        {"id": "c2", "figure": "A", "start": 12, "pose_keys": [0, 3, 6, 9, 12], "frames": c2}],
              "markers": [{"name": "c1", "frame": 0}, {"name": "c2", "frame": 12}]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(motion, f)
    return motion


def anim_dir(name, cut_error_m=0.0):
    d = folder(name)
    make_rig_blend(os.path.join(d, "thief.blend"))
    return d, make_motion(os.path.join(d, "motion.json"), cut_error_m)


def make_model(path):
    import bpy
    from handedit_lib import mesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    bpy.context.active_object.name = "Cube"
    bpy.ops.mesh.primitive_cone_add(location=(3, 0, 0))
    bpy.context.active_object.name = "Cone"
    ext = os.path.splitext(path)[1]
    if ext in mesh.ADDONS:
        mesh.ensure_addon(mesh.ADDONS[ext])
    if ext == ".glb":
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB")
    elif ext == ".fbx":
        bpy.ops.export_scene.fbx(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_export(filepath=path)
    else:
        bpy.ops.wm.save_as_mainfile(filepath=path)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def expect(condition, message):
    if not condition:
        raise AssertionError(message)


# ---- animation tests ----

A2_TOL = 1e-4  # measured 3e-07 on Blender 5.3; A2 prints it


def test_a1_untouched_round_trip():
    import bpy
    from handedit_lib.common import frames_sha256
    d, motion = anim_dir("a1")
    scene = os.path.join(d, "scene.blend")
    code, out = run_handedit(["anim-edit", "--motion", os.path.join(d, "motion.json")])
    expect(code == 0 and os.path.exists(scene), f"anim-edit exit {code}: {out[-800:]}")
    edit_out = out
    shutil.copy(scene, os.path.join(d, "scene_a1.blend"))
    bpy.ops.wm.open_mainfile(filepath=scene)
    sc = bpy.context.scene
    expect({"A_edit", "A_untouched"} <= set(bpy.data.actions.keys()), "actions missing")
    rig = bpy.data.objects["A"]
    expect(len(rig.animation_data.nla_tracks) == 0, "NLA tracks present")
    expect("IK_Hand.L" in rig.data.bones and "Pole_Hand.L" in rig.data.bones, "handle bones missing")
    expect(sc.render.fps == 30 and (sc.frame_start, sc.frame_end) == (0, 24), f"fps/range {sc.render.fps} {sc.frame_start}-{sc.frame_end}")
    expect(sorted((m.name, m.frame) for m in sc.timeline_markers) == [("c1", 0), ("c2", 12)], "markers")
    code, out = run_handedit(["anim-import", "--blend", scene])
    edits_path = os.path.join(d, "scene.edited.json")
    expect(code == 0 and os.path.exists(edits_path), f"anim-import exit {code}: {out[-800:]}")
    m = re.search(r"elbow off by up to ([0-9.]+) cm", edit_out)
    expect(m and float(m.group(1)) <= motion["tolerance_m"] * 100, f"elbow line: {m and m.group(0)}")
    edits = load_json(edits_path)
    expect(len(edits["clips"]) == 2, "clip count")
    expect(edits["blender_version"] == bpy.app.version_string, "blender_version")
    for clip, src in zip(edits["clips"], motion["clips"]):
        lc = clip["largest_change"]
        expect(not clip["changed"] and "frames" not in clip, f"{clip['id']} changed: {lc}")
        expect(lc["radians"] < 0.002 and lc["metres"] < 0.0002, f"{clip['id']} change {lc}")
        expect(clip["base_sha256"] == frames_sha256(src["frames"]), "base_sha256")
    STATE["a_dir"] = d


def test_a2_one_clip_changed():
    import bpy
    d = STATE["a_dir"]
    scene = os.path.join(d, "scene.blend")
    bpy.ops.wm.open_mainfile(filepath=scene)
    bpy.context.scene.frame_set(6)
    ik = bpy.data.objects["A"].pose.bones["IK_Hand.L"]
    ik.location.y += 0.05
    ik.keyframe_insert("location", frame=6)
    bpy.ops.wm.save_as_mainfile(filepath=scene)
    code, out = run_handedit(["anim-import", "--blend", scene])
    expect(code == 0, f"anim-import exit {code}: {out[-800:]}")
    c1, c2 = load_json(os.path.join(d, "scene.edited.json"))["clips"]
    expect(c1["changed"] and len(c1["frames"]) == 13, f"c1 not changed: {c1['largest_change']}")
    expect(0.04 <= c1["largest_change"]["metres"] <= 0.08, f"c1 metres {c1['largest_change']}")
    expect(not c2["changed"], f"c2 changed: {c2['largest_change']}")
    f0 = c1["frames"][0]
    q = f0["UpperArm.L"]["quat"]
    want = rot_x(10)
    sign = 1 if sum(a * b for a, b in zip(q, want)) >= 0 else -1
    err = max([abs(sign * a - b) for a, b in zip(q, want)] + [abs(v) for v in f0["UpperArm.L"]["loc"]]
              + [abs(v) for v in f0["Hips"]["loc"]] + [abs(a - b) for a, b in zip(f0["Hips"]["quat"], [1, 0, 0, 0])])
    print(f"A2 frame-0 fixture error {err:.2e} (tolerance {A2_TOL})")
    expect(err <= A2_TOL, f"frame 0 UpperArm.L/Hips differ from fixture by {err}: {f0['UpperArm.L']} {f0['Hips']}")
    bones = {"UpperArm.L", "LowerArm.L", "Hips", "Hand.L"}
    for frame in c1["frames"]:
        expect(set(frame) == bones, f"bones {set(frame)}")
        expect(all(set(v) == {"loc", "quat", "arm_quat", "arm_head"} for v in frame.values()), "frame keys")


def test_a4_remake_guard():
    d = STATE["a_dir"]
    scene = os.path.join(d, "scene.blend")
    before = open(scene, "rb").read()
    code, out = run_handedit(["anim-edit", "--motion", os.path.join(d, "motion.json")])
    expect(code == 1 and "--force" in out, f"guard exit {code}: {out[-500:]}")
    expect(open(scene, "rb").read() == before, "scene.blend changed")
    code, out = run_handedit(["anim-edit", "--motion", os.path.join(d, "motion.json"), "--force"])
    expect(code == 0, f"--force exit {code}: {out[-500:]}")
    code, out = run_handedit(["anim-import", "--blend", scene])
    expect(code == 0 and "0 of 2 clip(s) changed" in out, f"import after force: {code} {out[-500:]}")


def test_a5_cut_mismatch():
    d, _ = anim_dir("a5", cut_error_m=0.05)
    code, out = run_handedit(["anim-edit", "--motion", os.path.join(d, "motion.json")])
    expect(code == 1, f"exit {code}: {out[-500:]}")
    expect("c1" in out and "c2" in out, f"message does not name c1 and c2: {out[-500:]}")
    expect(not os.path.exists(os.path.join(d, "scene.blend")), "scene.blend was written")


def test_a6_cli():
    code, out = run_handedit([])
    expect(code == 64, f"no command: exit {code}: {out[-300:]}")
    code, out = run_handedit(["anim-import", "--blend", os.path.join(WORK, "missing.blend")])
    expect(code == 1 and any(l.strip().endswith("file not found") for l in out.splitlines()), f"missing blend: exit {code}: {out[-300:]}")
    code, out = run_handedit(["check", "--model", os.path.join(WORK, "missing.glb")])
    expect(code == 0, f"check missing: exit {code}: {out[-300:]}")


def test_a7_cut_shared_key():
    import bpy
    from handedit_lib.common import fcurves_of
    bpy.ops.wm.open_mainfile(filepath=os.path.join(STATE["a_dir"], "scene_a1.blend"))
    for f in fcurves_of(bpy.data.actions["A_edit"]):
        if f.data_path == 'pose.bones["Hips"].location':
            frames = [round(k.co.x) for k in f.keyframe_points]
            expect(frames.count(12) == 1, f"index {f.array_index}: key frames {frames}")
    bpy.context.scene.frame_set(12)
    y = bpy.data.objects["A"].pose.bones["Hips"].location.y
    expect(abs(y - 0.12) < 0.01, f"Hips y at 12 is {y}")


def test_a8_shared_cut_frame_edit():
    import bpy
    d = STATE["a_dir"]
    scene = os.path.join(d, "scene_a8.blend")
    shutil.copy(os.path.join(d, "scene_a1.blend"), scene)
    bpy.ops.wm.open_mainfile(filepath=scene)
    bpy.context.scene.frame_set(12)
    ik = bpy.data.objects["A"].pose.bones["IK_Hand.L"]
    ik.location.y += 0.05
    ik.keyframe_insert("location", frame=12)
    bpy.ops.wm.save_as_mainfile(filepath=scene)
    code, out = run_handedit(["anim-import", "--blend", scene])
    expect(code == 0, f"anim-import exit {code}: {out[-800:]}")
    c1, c2 = load_json(os.path.join(d, "scene_a8.edited.json"))["clips"]
    expect(c1["changed"] and c2["changed"], f"c1 {c1['largest_change']} c2 {c2['largest_change']}")


# ---- mesh tests ----

def edit_vertex(blend, dx=0.005):
    """Open the edit file, move Cube vertex 0 by dx in x, save. Returns the moved world position."""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=blend)
    cube = bpy.data.objects["Cube"]
    cube.data.vertices[0].co.x += dx
    spot = cube.matrix_world @ cube.data.vertices[0].co
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    return spot


def edit_case(name, ext):
    """make_model, mesh-edit, one vertex moved. Returns (model, blend, moved position)."""
    d = folder(name)
    model, blend = os.path.join(d, "hero" + ext), os.path.join(d, "hero_edit.blend")
    make_model(model)
    code, out = run_handedit(["mesh-edit", "--model", model, "--out", blend])
    expect(code == 0 and os.path.exists(blend), f"mesh-edit exit {code}: {out[-800:]}")
    return model, blend, edit_vertex(blend)


def reload_world_vertices(model, name="Cube"):
    import bpy
    from handedit_lib import mesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ext = os.path.splitext(model)[1]
    if ext in mesh.ADDONS:
        mesh.ensure_addon(mesh.ADDONS[ext])
    mesh.import_model(model)
    obj = bpy.data.objects.get(name)
    return None if obj is None else [obj.matrix_world @ v.co for v in obj.data.vertices]


def test_m1_untouched_mesh():
    import bpy
    for ext in (".glb", ".obj", ".blend"):
        d = folder("m1" + ext[1:])
        model, blend = os.path.join(d, "hero" + ext), os.path.join(d, "hero_edit.blend")
        make_model(model)
        code, out = run_handedit(["mesh-edit", "--model", model, "--out", blend])
        expect(code == 0 and os.path.exists(blend), f"{ext} mesh-edit exit {code}: {out[-800:]}")
        bpy.ops.wm.open_mainfile(filepath=blend)
        coll = bpy.data.collections.get("handedit_untouched")
        expect(coll and {"Cube_untouched", "Cone_untouched"} <= {o.name for o in coll.objects}, f"{ext} copies")
        expect(bpy.context.view_layer.layer_collection.children["handedit_untouched"].exclude, f"{ext} not excluded")
        before, mtime = open(model, "rb").read(), os.path.getmtime(model)
        code, out = run_handedit(["mesh-import", "--blend", blend])
        expect(code == 0 and "no object changed" in out, f"{ext} mesh-import exit {code}: {out[-800:]}")
        expect(open(model, "rb").read() == before and os.path.getmtime(model) == mtime, f"{ext} model touched")
        expect(not os.path.exists(model + ".handedit.json"), f"{ext} marker written")


def test_m2_one_vertex():
    for ext in (".glb", ".obj", ".blend"):
        model, blend, spot = edit_case("m2" + ext[1:], ext)
        before = sha(model)
        code, out = run_handedit(["mesh-import", "--blend", blend])
        expect(code == 0, f"{ext} mesh-import exit {code}: {out[-800:]}")
        expect("Cube: CHANGED" in out and "Cone: unchanged" in out, f"{ext} report: {out[-500:]}")
        expect(sha(model) != before, f"{ext} model not rewritten")
        marker = load_json(model + ".handedit.json")
        expect(marker["format"] == "handedit-mesh/1" and marker["objects_changed"] == ["Cube"], f"{ext} marker {marker}")
        expect(marker["sha256"] == sha(model), f"{ext} marker hash")
        verts = reload_world_vertices(model)
        expect(verts and min((v - spot).length for v in verts) < 0.0005, f"{ext} moved vertex not found in the model")


def test_m3_check():
    d = folder("m3")
    model, blend = os.path.join(d, "hero.glb"), os.path.join(d, "hero_edit.blend")
    make_model(model)
    expect(run_handedit(["check", "--model", model])[0] == 0, "check before import")
    run_handedit(["mesh-edit", "--model", model, "--out", blend])
    edit_vertex(blend)
    code, out = run_handedit(["mesh-import", "--blend", blend])
    expect(code == 0, f"mesh-import exit {code}: {out[-500:]}")
    expect(run_handedit(["check", "--model", model])[0] == 1, "check after import should be 1")
    marker = open(model + ".handedit.json", "rb").read()
    with open(model, "ab") as f:
        f.write(b"x")
    expect(run_handedit(["check", "--model", model])[0] == 0, "check after model changed should be 0")
    with open(model, "r+b") as f:
        data = f.read()
        f.seek(0)
        f.truncate()
        f.write(data[:-1])
    expect(run_handedit(["check", "--model", model])[0] == 1, "check after restoring bytes should be 1")
    os.remove(model + ".handedit.json")
    expect(run_handedit(["check", "--model", model])[0] == 0, "check with marker deleted should be 0")
    expect(marker, "marker was empty")


def test_m4_remake_guard():
    model, blend, _ = edit_case("m4", ".glb")
    before = open(blend, "rb").read()
    code, out = run_handedit(["mesh-edit", "--model", model, "--out", blend])
    expect(code == 1 and "--force" in out, f"guard exit {code}: {out[-500:]}")
    expect(open(blend, "rb").read() == before, "edit file changed")
    code, out = run_handedit(["mesh-edit", "--model", model, "--out", blend, "--force"])
    expect(code == 0, f"--force exit {code}: {out[-500:]}")


def test_m5_added_deleted():
    import bpy
    d = folder("m5")
    model, blend = os.path.join(d, "hero.glb"), os.path.join(d, "hero_edit.blend")
    make_model(model)
    run_handedit(["mesh-edit", "--model", model, "--out", blend])
    bpy.ops.wm.open_mainfile(filepath=blend)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 5, 0))
    bpy.context.active_object.name = "Extra"
    bpy.data.objects.remove(bpy.data.objects["Cone"])
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    code, out = run_handedit(["mesh-import", "--blend", blend])
    expect(code == 0, f"mesh-import exit {code}: {out[-800:]}")
    expect("Extra: CHANGED (new object)" in out and "Cone: CHANGED (object deleted)" in out, f"report: {out[-500:]}")
    expect(reload_world_vertices(model, "Extra") and reload_world_vertices(model, "Cube"), "Cube or Extra missing")
    expect(reload_world_vertices(model, "Cone") is None, "Cone still in the model")


def test_m6_fbx_smoke():
    model, blend, _ = edit_case("m6", ".fbx")
    code, out = run_handedit(["mesh-import", "--blend", blend])
    expect(code == 0, f"mesh-import exit {code}: {out[-800:]}")
    expect("Cube" in load_json(model + ".handedit.json")["objects_changed"], "marker lacks Cube")


def test_m7_unsupported():
    code, out = run_handedit(["mesh-edit", "--model", os.path.join(WORK, "x.stl"), "--out", os.path.join(WORK, "x.blend")])
    expect(code == 1 and "unsupported model format" in out, f"exit {code}: {out[-300:]}")


def main():
    tests = sorted((n, f) for n, f in globals().items() if n.startswith("test_"))
    failed = 0
    for name, fn in tests:
        label = f"{name[5:7].upper()} {name[8:]}"
        try:
            fn()
            print(f"PASS {label}", flush=True)
        except Exception as e:
            failed += 1
            print(f"FAIL {label}: {e or traceback.format_exc()}", flush=True)
            traceback.print_exc()
    if failed:
        print(f"files left in {WORK}")
    print(f"RESULT: PASS ({len(tests)} cases)" if not failed else f"RESULT: FAIL ({failed} failed of {len(tests)})", flush=True)
    sys.exit(1 if failed else 0)


main()
