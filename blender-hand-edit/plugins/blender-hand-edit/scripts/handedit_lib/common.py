"""Shared constants, errors, hashing, JSON, version gate, motion validation and action helpers.
Plain Python: bpy is imported inside the functions that need it, never at the top."""
import hashlib
import json
import math
import os
import re

FORMAT_MOTION = "handedit-motion/1"
FORMAT_EDITS = "handedit-edits/1"
FORMAT_MESH = "handedit-mesh/1"
FORMAT_SCENE = "handedit-scene/1"
FORMAT_MESH_SCENE = "handedit-meshscene/1"
ANGLE_EPS = 0.002        # radians
HEAD_EPS_M = 0.0002      # metres
VERT_EPS_M = 0.0001
UV_EPS = 1e-5
MATRIX_EPS = 1e-5
MAX_ROUNDS = 30
EXIT_OK = 0
EXIT_FAIL = 1
EXIT_OLD_BLENDER = 2
EXIT_NOT_RUN = 3
EXIT_USAGE = 64
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


class HandEditError(Exception):
    def __init__(self, message, code=EXIT_FAIL):
        super().__init__(message)
        self.code = code


def round_floats(value, places):
    if isinstance(value, float):
        return round(value, places)
    if isinstance(value, dict):
        return {k: round_floats(v, places) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [round_floats(v, places) for v in value]
    return value


def frames_sha256(frames):
    text = json.dumps(round_floats(frames, 4), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, data, indent=None):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        if indent is None:
            json.dump(data, handle, separators=(",", ":"))
        else:
            json.dump(data, handle, indent=indent)
        handle.write("\n")


def resolve_path(base_file, path):
    if not os.path.isabs(path):
        path = os.path.join(os.path.dirname(base_file), path)
    return os.path.abspath(path)


# ---- motion.json ----

def _fail(path, problem):
    raise HandEditError(f"anim-edit: motion.json: {path}: {problem}")


def _is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _numbers(path, value, count):
    if not (isinstance(value, list) and len(value) == count and all(_is_num(x) for x in value)):
        _fail(path, f"expected {count} numbers")


def _text(path, obj, key):
    if not isinstance(obj.get(key), str):
        _fail(f"{path}.{key}", "expected text")


def _validate_header(data):
    if data.get("format") != FORMAT_MOTION:
        _fail("format", f"expected {FORMAT_MOTION}")
    fps = data.get("fps")
    if not _is_int(fps) or not 1 <= fps <= 240:
        _fail("fps", "expected an integer from 1 to 240")
    tol = data.setdefault("tolerance_m", 0.01)
    if not _is_num(tol) or tol <= 0:
        _fail("tolerance_m", "expected a number above 0")
    _text("", data, "blend_out")
    for key in ("figures", "clips"):
        if not isinstance(data.get(key), list) or not data[key]:
            _fail(key, "expected a non-empty list")


def _validate_handle(path, h):
    if not isinstance(h, dict):
        _fail(path, "expected an object")
    for key in ("name", "upper", "lower", "end"):
        _text(path, h, key)
    _numbers(f"{path}.pole_offset", h.get("pole_offset"), 3)
    if not any(h["pole_offset"]):
        _fail(f"{path}.pole_offset", "must not be all zero")


def _validate_figure(path, fig, seen):
    if not isinstance(fig, dict):
        _fail(path, "expected an object")
    name = fig.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        _fail(f"{path}.name", "expected a name of letters, digits and _ starting with a letter")
    if name in seen:
        _fail(f"{path}.name", f"duplicate figure name '{name}'")
    seen.add(name)
    _text(path, fig, "rig_blend")
    _text(path, fig, "rig_object")
    _numbers(f"{path}.location", fig.get("location"), 3)
    if not _is_num(fig.get("yaw_deg")):
        _fail(f"{path}.yaw_deg", "expected a number")
    if "tint" in fig:
        _numbers(f"{path}.tint", fig["tint"], 4)
        if not all(0 <= x <= 1 for x in fig["tint"]):
            _fail(f"{path}.tint", "expected numbers in 0-1")
    for i, h in enumerate(fig.setdefault("handles", [])):
        _validate_handle(f"{path}.handles[{i}]", h)
    fig.setdefault("drift_bones", None)


def _validate_frame(path, frame):
    if not isinstance(frame, dict):
        _fail(path, "expected an object")
    for bone, v in frame.items():
        if not isinstance(v, dict):
            _fail(f"{path}.{bone}", "expected an object")
        _numbers(f"{path}.{bone}.loc", v.get("loc"), 3)
        _numbers(f"{path}.{bone}.quat", v.get("quat"), 4)
        if abs(math.sqrt(sum(x * x for x in v["quat"])) - 1) > 0.01:
            _fail(f"{path}.{bone}.quat", "length is not within 0.01 of 1")


def _validate_clip(path, clip, figures, ids):
    if not isinstance(clip, dict):
        _fail(path, "expected an object")
    _text(path, clip, "id")
    if clip["id"] in ids:
        _fail(f"{path}.id", f"duplicate clip id '{clip['id']}'")
    ids.add(clip["id"])
    if clip.get("figure") not in figures:
        _fail(f"{path}.figure", f"unknown figure '{clip.get('figure')}'")
    if not _is_int(clip.get("start")) or clip["start"] < 0:
        _fail(f"{path}.start", "expected an integer of 0 or more")
    frames = clip.get("frames")
    if not isinstance(frames, list) or len(frames) < 2:
        _fail(f"{path}.frames", "expected at least 2 frames")
    for i, frame in enumerate(frames):
        _validate_frame(f"{path}.frames[{i}]", frame)
    if any(set(f) != set(frames[0]) for f in frames):
        _fail(f"{path}.frames", "every frame must name the same bones")
    keys = clip.setdefault("pose_keys", [])
    if not all(_is_int(k) and 0 <= k < len(frames) for k in keys):
        _fail(f"{path}.pose_keys", f"expected integers from 0 to {len(frames) - 1}")


def check_overlaps(clips):
    """Clips of one figure, sorted by start; raises when two overlap (touching is allowed)."""
    ordered = sorted(clips, key=lambda c: c["start"])
    for a, b in zip(ordered, ordered[1:]):
        if b["start"] < clip_end(a):
            raise HandEditError(f"clips {a['id']} and {b['id']} overlap: {a['id']} ends at frame "
                                f"{clip_end(a)}, {b['id']} starts at frame {b['start']}")
    return ordered


def validate_motion(data):
    if not isinstance(data, dict):
        _fail("", "expected an object")
    _validate_header(data)
    figures = set()
    for i, fig in enumerate(data["figures"]):
        _validate_figure(f"figures[{i}]", fig, figures)
    ids = set()
    for i, clip in enumerate(data["clips"]):
        _validate_clip(f"clips[{i}]", clip, figures, ids)
    for name in figures:
        check_overlaps([c for c in data["clips"] if c["figure"] == name])
    for i, m in enumerate(data.setdefault("markers", [])):
        if not (isinstance(m, dict) and isinstance(m.get("name"), str) and _is_int(m.get("frame"))):
            _fail(f"markers[{i}]", "expected {name: text, frame: integer}")


def clip_key_frames(clip):
    last = len(clip["frames"]) - 1
    return sorted(set(clip.get("pose_keys", [])) | {0, last})


def clip_end(clip):
    return clip["start"] + len(clip["frames"]) - 1


# ---- Blender version gate ----

def version_too_new(saved, writes):
    return tuple(saved) > tuple(writes)


def version_message(command, blend, saved, writes):
    s, w = tuple(saved), tuple(writes)
    return (f"{command}: {blend} was saved with Blender {s[0]}.{s[1]} (file format {s[0]}.{s[1]}.{s[2]}); "
            f"this Blender writes format {w[0]}.{w[1]}.{w[2]}. "
            f"Run the import with Blender {s[0]}.{s[1]} or newer.")


def open_blend(path, command=None):
    if not os.path.isfile(path):
        raise HandEditError(f"{command + ': ' if command else ''}{path}: file not found")
    import bpy
    bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)


def require_current_blender(command, blend):
    import bpy
    saved, writes = tuple(bpy.data.version), tuple(bpy.app.version_file)
    if version_too_new(saved, writes):
        raise HandEditError(version_message(command, blend, saved, writes), EXIT_OLD_BLENDER)


# ---- actions (Blender 5.3 layered actions) ----

def fcurves_of(action):
    return [f for layer in action.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves]


def use_action(rig, action):
    ad = rig.animation_data or rig.animation_data_create()
    ad.action = action
    if ad.action_slot is None and action.slots:
        ad.action_slot = action.slots[0]
