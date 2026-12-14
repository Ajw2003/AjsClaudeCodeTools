"""mesh-edit, mesh-import and check."""
import datetime
import json
import os

from handedit_lib import common
from handedit_lib.common import HandEditError

SUPPORTED = (".fbx", ".glb", ".gltf", ".obj", ".blend")
UNTOUCHED_COLLECTION = "handedit_untouched"
COPY_SUFFIX = "_untouched"
MARKER_SUFFIX = ".handedit.json"
ADDONS = {".fbx": "io_scene_fbx", ".glb": "io_scene_gltf2", ".gltf": "io_scene_gltf2"}


def model_ext(path):
    ext = os.path.splitext(path)[1].lower()
    if ext not in SUPPORTED:
        raise HandEditError(f"unsupported model format '{ext}' (use .fbx .glb .gltf .obj .blend)")
    return ext


def ensure_addon(module):
    import addon_utils
    if not addon_utils.check(module)[1]:
        try:
            addon_utils.enable(module, default_set=False, persistent=False)
        except Exception:
            pass
        if not addon_utils.check(module)[1]:
            raise HandEditError(f"Blender add-on {module} is not available")


def import_model(path):
    import bpy
    ext = model_ext(path)
    if ext == ".blend":
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = list(src.objects)
            names = list(src.actions)
        for o in dst.objects:
            if o is not None:
                bpy.context.scene.collection.objects.link(o)
        return names
    before = set(bpy.data.actions)
    if ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        bpy.ops.wm.obj_import(filepath=path)
    new = [a for a in bpy.data.actions if a not in before]
    names = [a.name for a in new]
    for a in new:
        bpy.data.actions.remove(a)
    return names


def export_model(path, fmt):
    import bpy
    if fmt == ".fbx":
        result = bpy.ops.export_scene.fbx(filepath=path, use_selection=True, bake_anim=False)
    elif fmt in (".glb", ".gltf"):
        result = bpy.ops.export_scene.gltf(filepath=path, export_format="GLB" if fmt == ".glb" else "GLTF_SEPARATE",
                                           use_selection=True, export_animations=False)
    else:
        result = bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True)
    if result != {"FINISHED"}:
        raise HandEditError(f"export failed for {path}: the model file may be partly written; the edit file is "
                            f"unchanged, so restore the model from version control and run mesh-import again")


def _untouched_names():
    import bpy
    coll = bpy.data.collections.get(UNTOUCHED_COLLECTION)
    return {o.name for o in coll.objects} if coll else set()


def mesh_objects():
    import bpy
    skip = _untouched_names()
    return sorted((o for o in bpy.data.objects if o.type == "MESH" and o.name not in skip), key=lambda o: o.name)


def make_untouched_copies():
    import bpy
    bpy.context.view_layer.update()
    coll = bpy.data.collections.new(UNTOUCHED_COLLECTION)
    bpy.context.scene.collection.children.link(coll)
    objs = mesh_objects()
    for obj in objs:
        copy = obj.copy()
        copy.data = obj.data.copy()
        copy.parent = None
        copy.name = obj.name + COPY_SUFFIX
        copy["handedit_matrix_world"] = json.dumps([v for row in obj.matrix_world for v in row])
        coll.objects.link(copy)
    bpy.context.view_layer.layer_collection.children[UNTOUCHED_COLLECTION].exclude = True
    return len(objs)


def _floats(collection, attr, count):
    buf = [0.0] * (len(collection) * count)
    collection.foreach_get(attr, buf)
    return buf


def _vertex_reasons(a, b):
    if len(a.vertices) != len(b.vertices):
        return [f"vertex count {len(b.vertices)} -> {len(a.vertices)}"]
    pa, pb = _floats(a.vertices, "co", 3), _floats(b.vertices, "co", 3)
    dist = [sum((pa[i + k] - pb[i + k]) ** 2 for k in range(3)) ** 0.5 for i in range(0, len(pa), 3)]
    moved = [d for d in dist if d > common.VERT_EPS_M]
    return [f"{len(moved)} vertices moved, largest {max(moved) * 1000:.1f} mm"] if moved else []


def _uv_reasons(a, b):
    if [u.name for u in a.uv_layers] != [u.name for u in b.uv_layers]:
        return ["uv layers changed"]
    out = []
    for la, lb in zip(a.uv_layers, b.uv_layers):
        va, vb = _floats(la.uv, "vector", 2), _floats(lb.uv, "vector", 2)
        if len(va) != len(vb) or any(abs(x - y) > common.UV_EPS for x, y in zip(va, vb)):
            out.append(f"uv {la.name} changed")
    return out


def _slot_names(obj):
    return [s.material.name if s.material else "" for s in obj.material_slots]


def compare_object(obj, copy):
    a, b = obj.data, copy.data
    reasons = _vertex_reasons(a, b)
    if [tuple(p.vertices) for p in a.polygons] != [tuple(p.vertices) for p in b.polygons]:
        reasons.append("faces changed")
    reasons += _uv_reasons(a, b)
    if _slot_names(obj) != _slot_names(copy):
        reasons.append("material slots changed")
    now = [v for row in obj.matrix_world for v in row]
    then = json.loads(copy["handedit_matrix_world"])
    if any(abs(x - y) > common.MATRIX_EPS for x, y in zip(now, then)):
        reasons.append("transform changed")
    return reasons


def compare_all():
    import bpy
    objs = {o.name: o for o in mesh_objects()}
    coll = bpy.data.collections.get(UNTOUCHED_COLLECTION)
    copies = {o.name[:-len(COPY_SUFFIX)]: o for o in coll.objects} if coll else {}
    result = {"changed": {}, "same": []}
    for name in sorted(set(objs) | set(copies)):
        if name not in copies:
            reasons = ["new object"]
        elif name not in objs:
            reasons = ["object deleted"]
        else:
            reasons = compare_object(objs[name], copies[name])
        if reasons:
            result["changed"][name] = reasons
        else:
            result["same"].append(name)
    return result


def file_has_edits(blend, command):
    if not os.path.isfile(blend):
        return False
    common.open_blend(blend)
    common.require_current_blender(command, blend)
    return bool(compare_all()["changed"])


def marker_path(model):
    return model + MARKER_SUFFIX


def write_marker(model, changed_names):
    import bpy
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path = marker_path(model)
    common.write_json(path, {"format": common.FORMAT_MESH, "sha256": common.file_sha256(model),
                             "objects_changed": sorted(changed_names), "blender_version": bpy.app.version_string,
                             "date": now}, indent=2)
    return path


def check_model(model):
    if not os.path.isfile(model):
        return 0, f"check: {model} does not exist; nothing to overwrite"
    marker = marker_path(model)
    if not os.path.isfile(marker):
        return 0, f"check: {model} has no hand-edit marker; safe to overwrite"
    try:
        data = common.load_json(marker)
        sha = data["sha256"]
        ok = data.get("format") == common.FORMAT_MESH
    except (ValueError, KeyError, TypeError, AttributeError):
        ok = False
    if not ok:
        return 1, f"check: {marker} is unreadable; treat {model} as hand-edited and do not overwrite"
    when = data.get("date", "unknown date")
    if sha == common.file_sha256(model):
        n = len(data.get("objects_changed", []))
        return 1, f"check: {model} was hand-edited ({n} object(s) on {when}) and is unchanged since; do not overwrite it"
    return 0, f"check: {model} changed since its marker was written ({when}); the marker is stale; safe to overwrite"


def cmd_check(args):
    code, message = check_model(args.model)
    print(message)
    return code


def _set_scene_props(scene, model, ext, actions):
    scene["handedit_format"] = common.FORMAT_MESH_SCENE
    scene["handedit_source"] = os.path.abspath(model)
    scene["handedit_source_format"] = ext[1:]
    scene["handedit_source_sha256"] = common.file_sha256(model)
    scene["handedit_actions"] = json.dumps(actions)


def cmd_mesh_edit(args):
    import bpy
    ext = model_ext(args.model)
    if not os.path.isfile(args.model):
        raise HandEditError(f"mesh-edit: {args.model}: file not found")
    if os.path.exists(args.out) and not args.force and file_has_edits(args.out, "mesh-edit"):
        raise HandEditError(f"mesh-edit: {args.out} holds hand edits (an object differs from its _untouched copy). "
                            f"Run mesh-import first; use --force to remake it and lose them.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext in ADDONS:
        ensure_addon(ADDONS[ext])
    actions = import_model(os.path.abspath(args.model))
    if not mesh_objects():
        raise HandEditError(f"mesh-edit: {args.model} holds no mesh object")
    count = make_untouched_copies()
    _set_scene_props(bpy.context.scene, args.model, ext, actions)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.out))
    print(f"mesh-edit: {count} mesh object(s) from {args.model} -> {args.out}")
    if actions:
        print(f"mesh-edit: warning: {args.model} holds animation(s) {', '.join(actions)}; "
              f"they are not carried through the edit file or the import")
    return 0


def _remove_untouched():
    import bpy
    coll = bpy.data.collections.get(UNTOUCHED_COLLECTION)
    for obj in list(coll.objects):
        mesh = obj.data
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(mesh)
    bpy.data.collections.remove(coll)
    for key in [k for k in bpy.context.scene.keys() if k.startswith("handedit")]:
        del bpy.context.scene[key]


def _write_target(target, ext):
    import bpy
    if ext == ".blend":
        bpy.ops.wm.save_as_mainfile(filepath=target, copy=True)
        return
    if ext in ADDONS:
        ensure_addon(ADDONS[ext])
    for o in bpy.context.scene.objects:
        o.select_set(True)
    export_model(target, ext)


def cmd_mesh_import(args):
    import bpy
    blend = os.path.abspath(args.blend)
    common.open_blend(blend, "mesh-import")
    common.require_current_blender("mesh-import", blend)
    scene = bpy.context.scene
    if "handedit_format" not in scene:
        raise HandEditError(f"mesh-import: {blend} was not made by mesh-edit (no handedit data)")
    fmt = scene["handedit_source_format"]
    target = os.path.abspath(args.out or scene["handedit_source"])
    if model_ext(target) != "." + fmt:
        raise HandEditError(f"mesh-import: --out must keep the source format .{fmt}")
    result = compare_all()
    for name in sorted(list(result["changed"]) + result["same"]):
        reasons = result["changed"].get(name)
        print(f"  {name}: CHANGED ({'; '.join(reasons)})" if reasons else f"  {name}: unchanged")
    if not result["changed"]:
        print("mesh-import: no object changed; nothing written")
        return 0
    actions = json.loads(scene.get("handedit_actions", "[]"))
    if actions:
        print(f"mesh-import: warning: the source held animation(s) {', '.join(actions)}; they are not in the new file")
    _remove_untouched()
    _write_target(target, "." + fmt)
    marker = write_marker(target, list(result["changed"]))
    print(f"mesh-import: {len(result['changed'])} object(s) changed; wrote {target}; marker {marker}")
    return 0
