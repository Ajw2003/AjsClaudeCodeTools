"""Plain-Python tests for blender-hand-edit (no Blender). Run: python blender-hand-edit/tests/test_plugin.py [--base <git ref>]"""
import argparse
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLUGIN = os.path.join(ROOT, "blender-hand-edit", "plugins", "blender-hand-edit")
SCRIPTS = os.path.join(PLUGIN, "scripts")
PLUGIN_JSON_REL = "blender-hand-edit/plugins/blender-hand-edit/.claude-plugin/plugin.json"
EXPECTED_FILES = {
    ".claude-plugin/plugin.json", "skills/blender-hand-edit/SKILL.md", "scripts/handedit.py",
    "scripts/handedit_lib/__init__.py", "scripts/handedit_lib/common.py", "scripts/handedit_lib/anim_edit.py",
    "scripts/handedit_lib/anim_import.py", "scripts/handedit_lib/mesh.py"}
SMALL_FRAMES_HASH = "a762fa1fa62402f5808c673c2efa614a70c6c7c0369cfee26cf13de0402e64b6"
BASE = "origin/main"


def sh(*cmd, cwd=ROOT):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def bumped(old, new):
    """A missing base version counts as a bump."""
    return old is None or new > old


def version_at(ref):
    code, out, _ = sh("git", "show", f"{ref}:{PLUGIN_JSON_REL}")
    return None if code else tuple(int(x) for x in json.loads(out)["version"].split("."))


def test_p1_plugin_json():
    data = json.load(open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json"), encoding="utf-8"))
    assert data["name"] == "blender-hand-edit", data["name"]
    assert re.match(r"^\d+\.\d+\.\d+$", data["version"]), data["version"]
    assert isinstance(data["description"], str) and data["description"].strip()


def test_p2_marketplace():
    plugins = json.load(open(os.path.join(ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8"))["plugins"]
    names = [p["name"] for p in plugins]
    assert names.count("blender-hand-edit") == 1, "expected exactly one blender-hand-edit entry"
    assert len(names) == len(set(names)), "plugin names are not unique"
    entry = next(p for p in plugins if p["name"] == "blender-hand-edit")
    assert entry["source"] == "./blender-hand-edit/plugins/blender-hand-edit", entry["source"]
    sub = json.load(open(os.path.join(ROOT, entry["source"], ".claude-plugin", "plugin.json"), encoding="utf-8"))
    assert sub["name"] == "blender-hand-edit"


def test_p3_version_bump():
    assert bumped((0, 9, 0), (0, 10, 0)) and not bumped((0, 2, 0), (0, 2, 0)) and bumped(None, (0, 1, 0))
    if sh("git", "rev-parse", "--verify", BASE)[0]:
        if os.environ.get("GITHUB_ACTIONS") == "true":
            raise AssertionError(f"no {BASE}")
        print(f"SKIP P3 (no {BASE})")
        return
    code, out, _ = sh("git", "diff", "--name-only", f"{BASE}...HEAD", "--", "blender-hand-edit/plugins/")
    if not out.strip():
        return
    old = version_at(BASE)
    new = tuple(int(x) for x in json.load(open(os.path.join(ROOT, PLUGIN_JSON_REL), encoding="utf-8"))["version"].split("."))
    assert bumped(old, new), f"plugin files changed but version stays {new} (base {old})"


def test_p4_file_list():
    found = set()
    for folder, dirs, files in os.walk(PLUGIN):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        found |= {os.path.relpath(os.path.join(folder, f), PLUGIN).replace(os.sep, "/") for f in files}
    assert found == EXPECTED_FILES, f"extra {sorted(found - EXPECTED_FILES)} missing {sorted(EXPECTED_FILES - found)}"


def test_p5_skill():
    path = os.path.join(PLUGIN, "skills", "blender-hand-edit", "SKILL.md")
    text = open(path, encoding="utf-8").read()
    assert text.startswith("---"), "no front matter"
    assert "name: blender-hand-edit" in text
    desc = re.search(r"^description: (.+)$", text, re.M)
    assert desc and 20 <= len(desc.group(1)) <= 1024, "description missing or wrong length"
    assert os.path.getsize(path) <= 6500, f"{os.path.getsize(path)} bytes"
    for needle in ("anim-edit", "anim-import", "mesh-edit", "mesh-import", "check", "handedit.py", "base_sha256", "exit 2"):
        assert needle in text, f"missing '{needle}'"
    heads = ["The command", "Animation, step by step", "Models, step by step",
             "Writing an adapter (once per project)", "Worked example: PlunderSpell"]
    pos = [text.find(f"## {h}") for h in heads]
    assert all(p >= 0 for p in pos) and pos == sorted(pos), f"headings missing or out of order {pos}"


def test_p6_no_top_level_bpy():
    for folder, dirs, files in os.walk(SCRIPTS):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in (f for f in files if f.endswith(".py")):
            path = os.path.join(folder, name)
            source = open(path, encoding="utf-8").read()
            tree = ast.parse(source)
            compile(source, path, "exec")
            for node in tree.body:
                mods = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module or ""] if isinstance(node, ast.ImportFrom) else []
                for m in mods:
                    assert m.split(".")[0] not in ("bpy", "mathutils"), f"{name}: top-level import {m}"


def _motion_clip(frames, **kw):
    clip = {"id": "c", "figure": "A", "start": 0, "pose_keys": [], "frames": frames}
    clip.update(kw)
    return clip


def _good_motion():
    frame = {"Hips": {"loc": [0, 0, 0], "quat": [1, 0, 0, 0]}}
    return {"format": "handedit-motion/1", "fps": 30, "blend_out": "s.blend",
            "figures": [{"name": "A", "rig_blend": "r.blend", "rig_object": "R", "location": [0, 0, 0], "yaw_deg": 0}],
            "clips": [_motion_clip([frame, frame])]}


def test_p7_common():
    sys.path.insert(0, SCRIPTS)
    from handedit_lib import common as c
    import copy
    frames = [{"Hips": {"loc": [0.1, 0.2, 0.3], "quat": [1, 0, 0, 0]}}, {"Hips": {"loc": [0.0, 0.0, 0.5], "quat": [0.5, 0.5, 0.5, 0.5]}}]
    assert c.frames_sha256(frames) == SMALL_FRAMES_HASH, c.frames_sha256(frames)
    near = [{"Hips": {"loc": [0.1 + 0.00003, 0.2, 0.3], "quat": [1, 0, 0, 0]}}, frames[1]]
    far = [{"Hips": {"loc": [0.1 + 0.0001, 0.2, 0.3], "quat": [1, 0, 0, 0]}}, frames[1]]
    assert c.frames_sha256(near) == c.frames_sha256(frames)
    assert c.frames_sha256(far) != c.frames_sha256(frames)
    assert c.round_floats({"a": [1, "x", 1.23456789, True]}, 3) == {"a": [1, "x", 1.235, True]}
    assert not c.version_too_new((5, 3, 31), (5, 3, 31)) and c.version_too_new((5, 4, 0), (5, 3, 31))
    assert not c.version_too_new((2, 76, 0), (5, 3, 31))
    msg = c.version_message("anim-import", "x.blend", (5, 4, 0), (5, 3, 31))
    assert msg.startswith("anim-import") and "Blender 5.4" in msg
    assert c.clip_key_frames({"frames": [0] * 13, "pose_keys": [3, 6]}) == [0, 3, 6, 12]
    c.validate_motion(copy.deepcopy(_good_motion()))
    bad = {}
    m = _good_motion(); m["format"] = "x"; bad["format"] = m
    m = _good_motion(); m["fps"] = 0; bad["fps"] = m
    m = _good_motion(); m["clips"][0]["figure"] = "Z"; bad["figure"] = m
    m = _good_motion(); m["clips"][0]["frames"][0]["Hips"]["quat"] = [1, 1, 0, 0]; m["clips"][0]["frames"][1]["Hips"]["quat"] = [1, 1]; bad["quat"] = m
    m = _good_motion(); m["clips"].append(_motion_clip(m["clips"][0]["frames"], id="d", start=0)); bad["overlap"] = m
    for what, motion in bad.items():
        try:
            c.validate_motion(motion)
        except c.HandEditError:
            continue
        raise AssertionError(f"validate_motion accepted bad {what}")


def test_p8_check_model():
    sys.path.insert(0, SCRIPTS)
    from handedit_lib import common as c, mesh
    with tempfile.TemporaryDirectory() as d:
        model = os.path.join(d, "hero.glb")
        assert mesh.check_model(model)[0] == 0
        open(model, "wb").write(b"abc")
        assert mesh.check_model(model)[0] == 0
        marker = mesh.marker_path(model)
        assert marker == model + ".handedit.json"
        open(marker, "w").write("not json")
        assert mesh.check_model(model)[0] == 1
        c.write_json(marker, {"format": "handedit-mesh/1", "objects_changed": ["Cube"], "date": "D"})
        assert mesh.check_model(model)[0] == 1
        c.write_json(marker, {"format": "handedit-mesh/1", "sha256": c.file_sha256(model), "objects_changed": ["Cube"], "date": "D"})
        assert mesh.check_model(model)[0] == 1
        script = os.path.join(SCRIPTS, "handedit.py")
        assert sh(sys.executable, script, "check", "--model", model)[0] == 1
        open(model, "ab").write(b"d")
        assert mesh.check_model(model)[0] == 0
        assert sh(sys.executable, script, "check", "--model", model)[0] == 0


def test_p9_cli_usage():
    script = os.path.join(SCRIPTS, "handedit.py")
    assert sh(sys.executable, script)[0] == 64
    assert sh(sys.executable, script, "check")[0] == 64


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/main")
    global BASE
    BASE = ap.parse_args().base
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_p")]
    failed = 0
    for name, fn in tests:
        label = f"{name[5:7].upper()} {name[8:]}"
        try:
            fn()
            print(f"PASS {label}")
        except Exception as e:
            failed += 1
            print(f"FAIL {label}: {e or traceback.format_exc()}")
    print(f"RESULT: PASS ({len(tests)} cases)" if not failed else f"RESULT: FAIL ({failed} failed of {len(tests)})")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
