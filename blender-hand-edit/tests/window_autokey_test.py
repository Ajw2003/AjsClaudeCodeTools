"""A3: auto-key in a real Blender window. Local only; CI never runs it.
Inside Blender: blender --factory-startup --python blender-hand-edit/tests/window_autokey_test.py -- <result.json>
Plain Python:   python blender-hand-edit/tests/window_autokey_test.py [--blender <exe>] [--timeout 90]"""
import json
import os
import sys
import traceback

try:
    import bpy
except ImportError:
    bpy = None

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "plugins", "blender-hand-edit", "scripts")
DEFAULT_BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
MAX_TRIES = 20
STATE = {"tries": 0, "result": None}


# ---- inside Blender ----

def build_rig():
    rig_data = bpy.data.armatures.new("WinRig")
    rig = bpy.data.objects.new("WinRig", rig_data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    bone = rig_data.edit_bones.new("B")
    bone.head, bone.tail = (0, 0, 0), (0, 0, 1)
    bpy.ops.object.mode_set(mode="OBJECT")
    pb = rig.pose.bones["B"]
    pb.rotation_mode = "QUATERNION"
    for frame, z in ((1, 0.0), (10, 1.0)):
        pb.location = (0, 0, z)
        pb.keyframe_insert("location", frame=frame)
    return rig


def find_view3d():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                region = next((r for r in area.regions if r.type == "WINDOW"), None)
                return dict(window=win, screen=win.screen, area=area, region=region)
    return None


def location_curves(rig):
    sys.path.insert(0, SCRIPTS)
    from handedit_lib.common import fcurves_of
    return [f for f in fcurves_of(rig.animation_data.action) if f.data_path == 'pose.bones["B"].location']


def key_frames(rig):
    return sorted({round(k.co.x) for f in location_curves(rig) for k in f.keyframe_points})


def write_result(path, status, details):
    data = {"status": status, "before": [], "on_key": [], "between": [], "x_at_1": 0.0, "message": ""}
    data.update(details)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


def translate_at(rig, override, frame):
    scene = bpy.context.scene
    scene.frame_set(frame)
    with bpy.context.temp_override(**override):
        bpy.ops.transform.translate(value=(0.1, 0, 0))
    return key_frames(rig)


def run_checks(rig, override):
    scene = bpy.context.scene
    scene.tool_settings.use_keyframe_insert_auto = True
    before = key_frames(rig)
    with bpy.context.temp_override(**override):
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="POSE")
        for pb in rig.pose.bones:
            pb.select = pb.name == "B"
    on_key = translate_at(rig, override, 1)
    x_curve = next(f for f in location_curves(rig) if f.array_index == 0)
    x_at_1 = x_curve.evaluate(1)
    between = translate_at(rig, override, 5)
    ok = before == [1, 10] and on_key == [1, 10] and abs(x_at_1 - 0.1) < 0.001 and between == [1, 5, 10]
    return {"status": "pass" if ok else "fail", "before": before, "on_key": on_key, "between": between,
            "x_at_1": x_at_1, "message": "" if ok else f"before {before}, on_key {on_key}, between {between}, x_at_1 {x_at_1}"}


def step():
    out = sys.argv[sys.argv.index("--") + 1]
    try:
        override = find_view3d()
        if override is None:
            STATE["tries"] += 1
            if STATE["tries"] <= MAX_TRIES:
                return 0.5
            write_result(out, "not run", {"message": "no 3D View area appeared"})
        else:
            result = run_checks(STATE["rig"], override)
            write_result(out, result.pop("status"), result)
    except Exception:
        write_result(out, "fail", {"message": traceback.format_exc()})
    bpy.ops.wm.quit_blender()
    return None


def inside_blender():
    STATE["rig"] = build_rig()
    bpy.app.timers.register(step, first_interval=1.0)


# ---- plain Python ----

def outside_blender(argv):
    import argparse
    import subprocess
    import tempfile
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender", default=DEFAULT_BLENDER)
    ap.add_argument("--timeout", type=int, default=90)
    args = ap.parse_args(argv)
    result = os.path.join(tempfile.mkdtemp(prefix="handedit_window_"), "result.json")
    cmd = [args.blender, "--factory-startup", "--python", os.path.abspath(__file__), "--", result]
    try:
        proc = subprocess.Popen(cmd)
    except OSError as e:
        print(f"NOT RUN A3: could not start Blender: {e}")
        return 3
    try:
        proc.wait(timeout=args.timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    if not os.path.exists(result):
        print("NOT RUN A3: no result file (no display, or Blender did not reach the timer)")
        return 3
    data = json.load(open(result, encoding="utf-8"))
    if data["status"] == "pass":
        print("PASS A3 window auto-key")
        return 0
    if data["status"] == "fail":
        print(f"FAIL A3 window auto-key: {data['message']}")
        return 1
    print(f"NOT RUN A3: {data['message']}")
    return 3


# a pip-installed bpy module also imports under plain Python; only a real Blender has a binary path
if bpy is not None and bpy.app.binary_path:
    inside_blender()
elif __name__ == "__main__":
    sys.exit(outside_blender(sys.argv[1:]))
