"""anim-edit: motion.json -> one .blend scene with keys the user can move by hand."""
import json
import os

from handedit_lib import common
from handedit_lib.common import HandEditError

HANDLE_COLLECTION = "Handles"
POLE_TAIL_LENGTH = 0.08
HANDLE_TAIL_SCALE = 1.6


def load_motion(path):
    if not os.path.isfile(path):
        raise HandEditError(f"anim-edit: {path}: file not found")
    data = common.load_json(path)
    common.validate_motion(data)
    return data


def figure_clips(motion, name):
    return common.check_overlaps([c for c in motion["clips"] if c["figure"] == name])


def frame_table(clips):
    table = {}
    for clip in clips:
        for i, frame in enumerate(clip["frames"]):
            table.setdefault(clip["start"] + i, frame)  # a shared cut frame keeps the earlier clip's value
    return table


def key_frame_list(clips):
    return sorted({clip["start"] + k for clip in clips for k in common.clip_key_frames(clip)})


def check_clip_bones(rig, clips):
    for clip in clips:
        for bone in clip["frames"][0]:
            if bone not in rig.pose.bones:
                raise HandEditError(f"bone '{bone}' of clip {clip['id']} not found in {rig.name}")


def append_rig(motion_dir, fig):
    import bpy
    from math import radians
    path = common.resolve_path(os.path.join(motion_dir, "_"), fig["rig_blend"])
    missing = HandEditError(f"rig object '{fig['rig_object']}' not found in {fig['rig_blend']}")
    if not os.path.isfile(path):
        raise missing
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    rig = next((o for o in objs if o.name == fig["rig_object"]), None)
    if rig is None:
        raise missing
    keep = [rig] + list(rig.children_recursive)
    for o in objs:
        if o not in keep:
            bpy.data.objects.remove(o)
    rig.name = fig["name"]
    rig.data = rig.data.copy()
    for o in keep:
        bpy.context.scene.collection.objects.link(o)
    rig.animation_data_clear()
    rig.location = fig["location"]
    rig.rotation_euler = (0, 0, radians(fig["yaw_deg"]))
    rig.show_in_front = True
    rig.data.display_type = "STICK"
    for o in keep[1:]:
        if o.type == "MESH" and "tint" in fig:
            o.color = fig["tint"]
    return rig, keep[1:]


def rest_info(rig):
    return {b.name: {"parent": b.parent.name if b.parent else None, "rest": b.matrix_local.copy(),
                     "length": b.length} for b in rig.data.bones}


def fk_matrices(rest, frame):
    from mathutils import Matrix, Quaternion
    out = {}

    def solve(name):
        if name in out:
            return out[name]
        info = rest[name]
        v = frame.get(name, {"loc": (0, 0, 0), "quat": (1, 0, 0, 0)})
        basis = Matrix.LocRotScale(v["loc"], Quaternion(v["quat"]), None)
        parent = info["parent"]
        if parent is None:
            out[name] = info["rest"] @ basis
        else:
            out[name] = solve(parent) @ (rest[parent]["rest"].inverted() @ info["rest"]) @ basis
        return out[name]
    for name in rest:
        solve(name)
    return out


def _pair_error(rest, a, b, tolerance_m):
    """Worst bone of two frames as (bone, head metres, turn radians), by its share of the limits."""
    ma, mb = fk_matrices(rest, a["frames"][-1]), fk_matrices(rest, b["frames"][0])
    worst = None
    for bone in rest:
        head = (ma[bone].translation - mb[bone].translation).length
        turn = ma[bone].to_quaternion().rotation_difference(mb[bone].to_quaternion()).angle
        share = max(head / tolerance_m, turn / common.ANGLE_EPS)
        if worst is None or share > worst[0]:
            worst = (share, bone, head, turn)
    return worst


def check_cuts(clips, rest, tolerance_m):
    for a, b in zip(clips, clips[1:]):
        if b["start"] != common.clip_end(a):
            continue
        share, bone, head, turn = _pair_error(rest, a, b, tolerance_m)
        if share > 1:
            raise HandEditError(f"clips {a['id']} and {b['id']} touch at frame {b['start']} but their poses differ: "
                                f"{bone} head {head * 1000:.1f} mm, turn {turn:.4f} rad "
                                f"(limit {tolerance_m * 1000:.1f} mm, {common.ANGLE_EPS} rad)")


def key_pose(rig, frame_dict, scene_frame):
    from mathutils import Quaternion
    for bone, v in frame_dict.items():
        pb = rig.pose.bones[bone]
        pb.rotation_mode = "QUATERNION"
        q = Quaternion(v["quat"])
        if q.dot(pb.rotation_quaternion) < 0:
            q.negate()
        pb.location = v["loc"]
        pb.rotation_quaternion = q
        pb.keyframe_insert("location", frame=scene_frame, group=bone)
        pb.keyframe_insert("rotation_quaternion", frame=scene_frame, group=bone)


def _check_handle_bones(rig, fig_name, handle):
    for key in ("upper", "lower", "end"):
        if handle[key] not in rig.data.bones:
            raise HandEditError(f"handle {handle['name']}: bone '{handle[key]}' not found in {fig_name}")


def add_handles(rig, handles):
    import bpy
    from mathutils import Vector
    for h in handles:
        _check_handle_bones(rig, rig.name, h)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    for h in handles:
        lo, end = eb[h["lower"]], eb[h["end"]]
        ik = eb.new(f"IK_{h['name']}")
        ik.head, ik.tail, ik.roll = lo.tail.copy(), lo.tail + (end.tail - end.head) * HANDLE_TAIL_SCALE, end.roll
        pole = eb.new(f"Pole_{h['name']}")
        pole.head = lo.head + Vector(h["pole_offset"])
        pole.tail = pole.head + Vector((0, 0, POLE_TAIL_LENGTH))
        ik.use_deform = pole.use_deform = False
    bpy.ops.object.mode_set(mode="POSE")
    if handles:
        group = rig.data.collections.new(HANDLE_COLLECTION)
        for h in handles:
            for n in (f"IK_{h['name']}", f"Pole_{h['name']}"):
                group.assign(rig.data.bones[n])
                rig.pose.bones[n].rotation_mode = "QUATERNION"
    bpy.ops.object.mode_set(mode="OBJECT")


def _elbow_bend(fk, handle, wrist, state):
    """Unit direction the elbow sticks out from the shoulder-wrist line."""
    from mathutils import Vector
    shoulder, elbow = fk[handle["upper"]].translation, fk[handle["lower"]].translation
    line = (wrist - shoulder).normalized()
    out = (elbow - shoulder) - line * (elbow - shoulder).dot(line)
    if out.length > 0.01:
        return out.normalized()
    return state.get(("bend", handle["name"]), Vector(handle["pole_offset"]).normalized())


def key_handles(rig, rest, handle, fk, scene_frame, state):
    from mathutils import Matrix, Vector
    name = handle["name"]
    wrist = fk[handle["lower"]] @ Vector((0, rest[handle["lower"]]["length"], 0))
    target = Matrix.Translation(wrist) @ fk[handle["end"]].to_quaternion().to_matrix().to_4x4()
    bones = rig.data.bones
    ik = rig.pose.bones[f"IK_{name}"]
    loc, rot = (bones[ik.name].matrix_local.inverted() @ target).decompose()[:2]
    if state.get(("rot", name), ik.rotation_quaternion).dot(rot) < 0:
        rot = -rot
    state[("rot", name)] = rot.copy()
    ik.location, ik.rotation_quaternion = loc, rot
    ik.keyframe_insert("location", frame=scene_frame, group=ik.name)
    ik.keyframe_insert("rotation_quaternion", frame=scene_frame, group=ik.name)
    bend = _elbow_bend(fk, handle, wrist, state)
    state[("bend", name)] = bend
    pole = rig.pose.bones[f"Pole_{name}"]
    spot = fk[handle["lower"]].translation + bend * Vector(handle["pole_offset"]).length
    pole.location = (bones[pole.name].matrix_local.inverted() @ Matrix.Translation(spot)).translation
    pole.keyframe_insert("location", frame=scene_frame, group=pole.name)


def constrain_handles(rig, handles):
    for h in handles:
        parent = rig.data.bones[h["lower"]].parent
        if parent is None or parent.name != h["upper"]:
            raise HandEditError(f"handle {h['name']}: '{h['upper']}' is not the parent of '{h['lower']}'")
        ik = rig.pose.bones[h["lower"]].constraints.new("IK")
        ik.target, ik.subtarget = rig, f"IK_{h['name']}"
        ik.pole_target, ik.pole_subtarget = rig, f"Pole_{h['name']}"
        ik.chain_count = 2
        cr = rig.pose.bones[h["end"]].constraints.new("COPY_ROTATION")
        cr.target, cr.subtarget = rig, f"IK_{h['name']}"


def _ik_constraint(rig, lower):
    return next(c for c in rig.pose.bones[lower].constraints if c.type == "IK")


def _most_bent_frame(handle, rest, table, key_frames):
    """A straight limb says nothing about the pole angle, so the most bent key is the probe."""
    from mathutils import Vector
    def bent(f):
        fk = fk_matrices(rest, table[f])
        shoulder, elbow = fk[handle["upper"]].translation, fk[handle["lower"]].translation
        wrist = fk[handle["lower"]] @ Vector((0, rest[handle["lower"]]["length"], 0))
        line = (wrist - shoulder).normalized()
        return ((elbow - shoulder) - line * (elbow - shoulder).dot(line)).length
    return max(key_frames, key=bent)


def fit_pole_angles(rig, rest, handles, table, key_frames):
    import bpy
    from math import degrees, radians
    scene = bpy.context.scene
    result = []
    for h in handles:
        con = _ik_constraint(rig, h["lower"])

        def miss(angle, frame):
            con.pole_angle = radians(angle)
            scene.frame_set(frame)
            want = fk_matrices(rest, table[frame])[h["lower"]].translation
            return (rig.pose.bones[h["lower"]].head - want).length
        probe = _most_bent_frame(h, rest, table, key_frames)
        best = min(range(-180, 180, 10), key=lambda a: miss(a, probe))
        best = min((best + d * 0.5 for d in range(-20, 21)), key=lambda a: miss(a, probe))
        worst = max(miss(best, f) for f in key_frames)
        miss(best, probe)
        result.append((h["name"], best, worst))
        print(f"    {rig.name} handle {h['name']}: pole angle {best:.1f} degrees, "
              f"elbow off by up to {worst * 100:.1f} cm at the keys")
    return result


def _drift_by_frame(rig, wants, drift_bones):
    import bpy
    scene = bpy.context.scene
    drift = {}
    for f, want in wants.items():
        scene.frame_set(f)
        drift[f] = max((rig.pose.bones[b].head - want[b].translation).length for b in drift_bones)
    return drift


def keep_edits_local(action):
    """Blender 5.3 smooths new curves with continuous acceleration, so moving one key bends the curve for several
    keys on each side; with no smoothing a moved key only changes its own two stretches (spec gap: see report)."""
    for fc in common.fcurves_of(action):
        fc.auto_smoothing = "NONE"


def _worst_in_gaps(have, drift, tolerance_m):
    new = []
    for a, b in zip(have, have[1:]):
        inside = [f for f in drift if a < f < b]
        if inside:
            worst = max(inside, key=drift.get)
            if drift[worst] > tolerance_m:
                new.append(worst)
    return new


def add_keys_until_close(rig, rest, handles, table, key_frames, drift_bones, tolerance_m):
    import bpy
    scene = bpy.context.scene
    wants = {f: fk_matrices(rest, table[f]) for f in table}
    have, added = sorted(key_frames), 0
    for _ in range(common.MAX_ROUNDS):
        new = _worst_in_gaps(have, _drift_by_frame(rig, wants, drift_bones), tolerance_m)
        if not new:
            return added
        for f in new:
            scene.frame_set(f)  # the curves' values here, so each new key turns the short way from them
            key_pose(rig, table[f], f)
            for h in handles:
                key_handles(rig, rest, h, wants[f], f, {})
        keep_edits_local(rig.animation_data.action)
        have = sorted(set(have) | set(new))
        added += len(new)
    raise HandEditError(f"{rig.name}: Blender's curves still drift more than {tolerance_m * 100:g} cm "
                        f"after {common.MAX_ROUNDS} rounds")


def finish_scene(scene, motion, frame_range):
    scene.render.fps = motion["fps"]
    scene.render.fps_base = 1
    scene.frame_start, scene.frame_end = frame_range
    for m in motion["markers"]:
        scene.timeline_markers.new(m["name"], frame=m["frame"])
    scene.frame_set(scene.frame_start)


def make_untouched(rig, edit_action):
    copy = edit_action.copy()
    copy.name = f"{rig.name}_untouched"
    copy.use_fake_user = True


def _keys_of(action):
    return sorted((c.data_path, c.array_index, round(k.co.x, 3), round(k.co.y, 5))
                  for c in common.fcurves_of(action) for k in c.keyframe_points)


def file_has_edits(blend, command):
    import bpy
    if not os.path.isfile(blend):
        return False
    common.open_blend(blend)
    common.require_current_blender(command, blend)
    for action in bpy.data.actions:
        if action.name.endswith("_edit"):
            base = bpy.data.actions.get(action.name[:-5] + "_untouched")
            if (_keys_of(action) != _keys_of(base)) if base else bool(_keys_of(action)):
                return True
    return False


def write_scene_info(scene, motion, clips_info):
    scene["handedit"] = json.dumps({"format": common.FORMAT_SCENE, "fps": motion["fps"],
                                    "figures": [f["name"] for f in motion["figures"]], "clips": clips_info})


def _drift_bone_names(rig, fig):
    names = fig["drift_bones"]
    if names is None:
        return [b.name for b in rig.data.bones if b.use_deform]
    for n in names:
        if n not in rig.data.bones:
            raise HandEditError(f"drift bone '{n}' not found in {fig['name']}")
    return names


def _build_figure(motion, motion_dir, fig):
    import bpy
    rig, _children = append_rig(motion_dir, fig)
    rest = rest_info(rig)
    drift_bones = _drift_bone_names(rig, fig)
    clips = figure_clips(motion, fig["name"])
    check_cuts(clips, rest, motion["tolerance_m"])
    check_clip_bones(rig, clips)
    action = bpy.data.actions.new(f"{fig['name']}_edit")
    action.use_fake_user = True
    rig.animation_data_create().action = action
    add_handles(rig, fig["handles"])
    table, keys = frame_table(clips), key_frame_list(clips)
    state = {}
    for f in keys:
        key_pose(rig, table[f], f)
        common.use_action(rig, action)
        fk = fk_matrices(rest, table[f])
        for h in fig["handles"]:
            key_handles(rig, rest, h, fk, f, state)
    keep_edits_local(action)
    constrain_handles(rig, fig["handles"])
    fit_pole_angles(rig, rest, fig["handles"], table, keys)
    added = add_keys_until_close(rig, rest, fig["handles"], table, keys, drift_bones, motion["tolerance_m"])
    make_untouched(rig, action)
    print(f"  {fig['name']}: {len(keys)} pose keys, {added} more so Blender plays within "
          f"{motion['tolerance_m'] * 100:.1f} cm of the motion")


def cmd_anim_edit(args):
    import bpy
    motion = load_motion(args.motion)
    motion_dir = os.path.dirname(os.path.abspath(args.motion))
    out = common.resolve_path(args.motion, args.out or motion["blend_out"])
    if os.path.exists(out) and not args.force and file_has_edits(out, "anim-edit"):
        raise HandEditError(f"anim-edit: {out} holds hand edits (the _edit action differs from _untouched). "
                            f"Run anim-import first; use --force to remake it and lose them.")
    print(f"anim-edit: {len(motion['figures'])} figure(s), {len(motion['clips'])} clip(s) from {args.motion}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for fig in motion["figures"]:
        _build_figure(motion, motion_dir, fig)
    clips = motion["clips"]
    first, last = min(c["start"] for c in clips), max(common.clip_end(c) for c in clips)
    finish_scene(bpy.context.scene, motion, (first, last))
    write_scene_info(bpy.context.scene, motion, [
        {"id": c["id"], "figure": c["figure"], "start": c["start"], "length": len(c["frames"]),
         "bones": sorted(c["frames"][0]), "base_sha256": common.frames_sha256(c["frames"])} for c in clips])
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print(f"anim-edit: wrote {out} (frames {first}-{last}, {motion['fps']} fps)")
    return 0
