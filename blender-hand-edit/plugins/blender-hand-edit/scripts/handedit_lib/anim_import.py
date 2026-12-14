"""anim-import: compare the pose shown with _untouched and with _edit, write edited.json."""
import json
import math
import os

from handedit_lib import common
from handedit_lib.common import HandEditError


def read_scene_info(scene, blend="blend"):
    if "handedit" not in scene:
        raise HandEditError(f"anim-import: {blend} was not made by anim-edit (no handedit data)")
    return json.loads(scene["handedit"])


def shown_basis(pose_bone):
    bm = pose_bone.bone.matrix_local
    parent = pose_bone.parent
    if parent is None:
        basis = bm.inverted() @ pose_bone.matrix
    else:
        rest_rel = parent.bone.matrix_local.inverted() @ bm
        basis = (parent.matrix @ rest_rel).inverted() @ pose_bone.matrix
    return basis.translation.copy(), basis.to_quaternion()


def _continuous(quat, previous):
    if previous is None:
        return quat if quat.w >= 0 else -quat
    return -quat if quat.dot(previous) < 0 else quat


def read_shown_pose(scene, rig, action, bones, frames):
    common.use_action(rig, action)
    out, last = {}, {}
    for f in frames:
        scene.frame_set(f)
        row = {}
        for bone in bones:
            pb = rig.pose.bones[bone]
            loc, quat = shown_basis(pb)
            arm_quat = pb.matrix.to_quaternion()
            quat = _continuous(quat, last.get((bone, "q")))
            arm_quat = _continuous(arm_quat, last.get((bone, "a")))
            last[(bone, "q")], last[(bone, "a")] = quat, arm_quat
            row[bone] = {"loc": loc, "quat": quat, "arm_quat": arm_quat, "arm_head": pb.matrix.translation.copy()}
        out[f] = row
    return out


def compare_clip(untouched, edit, clip):
    rad = metres = 0.0
    for f, row in edit.items():
        for bone in clip["bones"]:
            a, b = row[bone], untouched[f][bone]
            turn = (a["arm_quat"] @ b["arm_quat"].inverted()).angle
            rad = max(rad, turn if turn <= math.pi else 2 * math.pi - turn)
            metres = max(metres, (a["arm_head"] - b["arm_head"]).length)
    return rad > common.ANGLE_EPS or metres > common.HEAD_EPS_M, rad, metres


def _rows(edit_rows):
    return [{bone: {k: list(v) for k, v in vals.items()} for bone, vals in row.items()}
            for row in (edit_rows[f] for f in sorted(edit_rows))]


def clip_entry(clip, changed, rad, metres, edit_rows):
    entry = {"id": clip["id"], "changed": changed,
             "largest_change": {"radians": round(rad, 6), "metres": round(metres, 6)},
             "base_sha256": clip["base_sha256"]}
    if changed:
        entry["frames"] = common.round_floats(_rows(edit_rows), 6)
    return entry


def build_edits(blend, info, results):
    import bpy
    return {"format": common.FORMAT_EDITS, "blend": os.path.abspath(blend),
            "blender_version": bpy.app.version_string,
            "clips": [clip_entry(c, *results[c["id"]]) for c in info["clips"]]}


def _find_figure_data(blend, info):
    import bpy
    found = {}
    for name in info["figures"]:
        rig = bpy.data.objects.get(name)
        if rig is None:
            raise HandEditError(f"anim-import: {blend} has no rig object '{name}' (the file was changed in a way "
                                f"import cannot read; remake it with anim-edit)")
        acts = {}
        for suffix in ("edit", "untouched"):
            acts[suffix] = bpy.data.actions.get(f"{name}_{suffix}")
            if acts[suffix] is None:
                raise HandEditError(f"anim-import: {blend} has no action '{name}_{suffix}' (the file was changed in "
                                    f"a way import cannot read; remake it with anim-edit)")
        found[name] = (rig, acts["untouched"], acts["edit"])
    return found


def _read_clip(scene, clip, figure):
    rig, untouched, edit = figure
    frames = range(clip["start"], clip["start"] + clip["length"])
    base = read_shown_pose(scene, rig, untouched, clip["bones"], frames)
    shown = read_shown_pose(scene, rig, edit, clip["bones"], frames)  # last, so _edit stays assigned
    return (*compare_clip(base, shown, clip), shown)


def cmd_anim_import(args):
    import bpy
    blend = os.path.abspath(args.blend)
    common.open_blend(blend, "anim-import")
    common.require_current_blender("anim-import", blend)
    scene = bpy.context.scene
    info = read_scene_info(scene, blend)
    figures = _find_figure_data(blend, info)
    results = {c["id"]: _read_clip(scene, c, figures[c["figure"]]) for c in info["clips"]}
    out = args.out or os.path.join(os.path.dirname(blend), os.path.splitext(os.path.basename(blend))[0] + ".edited.json")
    common.write_json(out, build_edits(blend, info, results))
    for c in info["clips"]:
        changed, rad, metres, _ = results[c["id"]]
        print(f"  {c['id']}: CHANGED, largest change {rad:.4f} rad, {metres * 1000:.1f} mm" if changed
              else f"  {c['id']}: unchanged")
    n = sum(r[0] for r in results.values())
    print(f"anim-import: {n} of {len(results)} clip(s) changed -> {out}")
    return 0
