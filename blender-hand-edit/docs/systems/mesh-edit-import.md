# Mesh edit and import

Source of decisions: [../design.md](../design.md) section 5 (mesh-edit, mesh-import, check) and section 7 items 5-6. Open choices: [../decisions-log.md](../decisions-log.md) P1-P19. Shared terms, exit codes, `common.py` and `handedit.py` are defined in [anim-edit-import.md](anim-edit-import.md); this page does not repeat them.

Terms used once here:
- **Model file**: the 3D file a generator writes: `.fbx`, `.glb`, `.gltf`, `.obj` or `.blend`.
- **Edit file**: the `.blend` that `mesh-edit` makes for the user to reshape.
- **Untouched copy**: a hidden copy of each mesh object, kept so import can see what changed.
- **Marker**: a small file `<model>.handedit.json` beside the model file, written by `mesh-import`. It records that the model holds hand edits.

## In plain words

`mesh-edit` loads a model file into a Blender scene and hides an untouched copy of every mesh object. The user reshapes the meshes and saves. `mesh-import` compares each object with its copy. If anything changed, it writes the edited objects over the model file in the model's own format (or to `--out`) and writes the marker. If nothing changed it writes nothing. `check` tells the generator whether a model file carries hand edits, so the generator does not overwrite them. Any edit counts, including adding or deleting faces (design section 7, item 6).

## Spec

### Commands

Run as in [anim-edit-import.md](anim-edit-import.md), "Command line".

| Command | Arguments |
|---|---|
| `mesh-edit` | `--model <path>` (required), `--out <model.blend>` (required), `--force` (flag) |
| `mesh-import` | `--blend <model.blend>` (required), `--out <path>` (optional; default the source model path stored in the edit file) |
| `check` | `--model <path>` (required). Runs under plain Python or Blender. |

### Data stored in the edit file

Scene custom properties (all texts): `handedit_format` = `handedit-meshscene/1`; `handedit_source` = absolute path of the model file; `handedit_source_format` = its extension without the dot, lower case (`glb`); `handedit_source_sha256` = `common.file_sha256` of it; `handedit_actions` = JSON list of animation names found in the source (may be `[]`).

Collection `handedit_untouched`, linked to `scene.collection`, excluded from the view layer (`bpy.context.view_layer.layer_collection.children["handedit_untouched"].exclude = True`). For each mesh object `Obj`: an object `Obj_untouched` with its own copy of the mesh data (`obj.copy()`, `copy.data = obj.data.copy()`, `copy.parent = None`), linked only to that collection, with custom property `handedit_matrix_world` = JSON list of the 16 values of `obj.matrix_world` row by row at edit time.

### `mesh.py` functions

Constants: `SUPPORTED = (".fbx", ".glb", ".gltf", ".obj", ".blend")`, `UNTOUCHED_COLLECTION = "handedit_untouched"`, `COPY_SUFFIX = "_untouched"`, `MARKER_SUFFIX = ".handedit.json"`.

| Function | Input | Output / effect |
|---|---|---|
| `cmd_mesh_edit(args) -> int` | arguments | Steps below. |
| `cmd_mesh_import(args) -> int` | arguments | Steps below. |
| `cmd_check(args) -> int` | arguments | Prints the message from `check_model`, returns its code. |
| `model_ext(path) -> str` | path | Lower-case extension. Not in `SUPPORTED`: `HandEditError` `unsupported model format '<ext>' (use .fbx .glb .gltf .obj .blend)`. |
| `ensure_addon(module) -> None` | `"io_scene_fbx"` or `"io_scene_gltf2"` | If the module is not enabled, `addon_utils.enable(module, default_set=False, persistent=False)`; if it still fails, `HandEditError` `Blender add-on <module> is not available`. Both folders ship in Blender 5.3 at `5.3/scripts/addons_core/`, and register `import_scene.fbx`, `export_scene.fbx`, `import_scene.gltf`, `export_scene.gltf` (checked in `addons_core/io_scene_fbx/__init__.py:53,315` and `io_scene_gltf2/__init__.py:1957,1972`). |
| `import_model(path) -> list[str]` | model path | Loads into the current scene and returns the names of animations found, after removing them (`bpy.data.actions.remove`). `.fbx`: `bpy.ops.import_scene.fbx(filepath=...)`. `.glb`, `.gltf`: `bpy.ops.import_scene.gltf(filepath=...)`. `.obj`: `bpy.ops.wm.obj_import(filepath=...)`. `.blend`: `bpy.data.libraries.load(path, link=False)` with all objects, each linked to `scene.collection`; action names come from the file's list. |
| `export_model(path, fmt) -> None` | target path, extension | Everything not in the untouched collection is selected (`use_selection`), then: `.fbx`: `bpy.ops.export_scene.fbx(filepath=path, use_selection=True, bake_anim=False)`; `.glb` / `.gltf`: `bpy.ops.export_scene.gltf(filepath=path, export_format="GLB" or "GLTF_SEPARATE", use_selection=True, export_animations=False)`; `.obj`: `bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True)`; `.blend`: see step 6 of import. Operator names and the arguments `use_selection`, `bake_anim` (`io_scene_fbx/__init__.py:512`) and `export_animations` (`io_scene_gltf2/__init__.py:737`) are checked in the add-on files. `export_selected_objects` of the built-in OBJ exporter is not in any Python file (the exporter is compiled); the implementation agent confirms it with `bpy.ops.wm.obj_export.get_rna_type().properties` and corrects this file if the name differs. An operator that returns anything but `{'FINISHED'}`: `HandEditError` `export failed for <path>: the model file may be partly written; the edit file is unchanged, so restore the model from version control and run mesh-import again`. |
| `mesh_objects() -> list[Object]` | | Objects of type `MESH` not in the untouched collection, sorted by name. |
| `make_untouched_copies() -> int` | | Creates the collection and copies above; returns how many. |
| `compare_object(obj, copy) -> list[str]` | edited object, its copy | Reasons it differs; empty list = same. Checks, in order: vertex count (`vertex count <a> -> <b>`); if equal, vertex positions in object space (`foreach_get("co")`), count with distance above `VERT_EPS_M` (`<n> vertices moved, largest <x> mm`); face vertex lists `[tuple(p.vertices) for p in mesh.polygons]` (`faces changed`); UV layer names and every loop value of every layer, difference above `UV_EPS` (`uv layers changed` or `uv <layer> changed`); material slot names, `""` for an empty slot (`material slots changed`); `obj.matrix_world` against the copy's `handedit_matrix_world`, any value off by more than `MATRIX_EPS` (`transform changed`). |
| `compare_all() -> dict` | | `{"changed": {name: [reasons]}, "same": [names]}`. An object with no copy is `added` (reason `new object`); a copy with no object is `deleted` (reason `object deleted`). A renamed object shows as one added and one deleted. Matching is by name (P10). |
| `file_has_edits(blend, command) -> bool` | path, command name (`"mesh-edit"`) | `common.open_blend`, then `common.require_current_blender(command, blend)` (exit 2 on a newer file), then true if `compare_all()["changed"]` is not empty. Missing file: false. |
| `marker_path(model) -> str` | | `model + ".handedit.json"` (for `hero.glb`: `hero.glb.handedit.json`). |
| `write_marker(model, changed_names) -> str` | | Writes `{"format":"handedit-mesh/1","sha256":<file_sha256(model)>,"objects_changed":[names sorted],"blender_version":bpy.app.version_string,"date":"<UTC YYYY-MM-DDTHH:MM:SSZ>"}` with `write_json(..., indent=2)`; returns the marker path. |
| `check_model(model) -> tuple[int, str]` | path | Plain Python; no `bpy`. Rules in "check" below. |

### `mesh-edit` steps

1. `model_ext(--model)`; the model file must exist (`mesh-edit: <model>: file not found`, exit 1).
2. If `--out` exists, not `--force`, and `file_has_edits(--out, "mesh-edit")`: exit 1, `mesh-edit: <out> holds hand edits (an object differs from its _untouched copy). Run mesh-import first; use --force to remake it and lose them.` Nothing is written.
3. `bpy.ops.wm.read_factory_settings(use_empty=True)`; `ensure_addon` for fbx or gltf; `import_model`.
4. No mesh object: exit 1, `mesh-edit: <model> holds no mesh object`.
5. `make_untouched_copies`; set the scene properties above; `bpy.ops.wm.save_as_mainfile(filepath=--out)`.
6. Print `mesh-edit: <n> mesh object(s) from <model> -> <out>`. If the source held animations also print `mesh-edit: warning: <model> holds animation(s) <names>; they are not carried through the edit file or the import`. Exit 0.

### `mesh-import` steps

1. `common.open_blend(--blend)`, then `common.require_current_blender("mesh-import", blend)` (exit 2 on a newer file; same message form as `anim-import`, P5).
2. Read the scene properties. If `handedit_format` is missing: exit 1, `mesh-import: <blend> was not made by mesh-edit (no handedit data)`.
3. `target = --out or handedit_source`. `model_ext(target)` must equal `handedit_source_format`, else exit 1 `mesh-import: --out must keep the source format .<fmt>` (P11).
4. `result = compare_all()`. Print `  <name>: CHANGED (<reasons joined by "; ">)` or `  <name>: unchanged` for every object and copy name. If none changed: print `mesh-import: no object changed; nothing written` and exit 0 without touching any file.
5. If `handedit_actions` is not empty print `mesh-import: warning: the source held animation(s) <names>; they are not in the new file`.
6. Remove the untouched collection and its objects and meshes; delete every scene property starting with `handedit`. Export everything left: formats other than `.blend` through `export_model`; `.blend` through `bpy.ops.wm.save_as_mainfile(filepath=target, copy=True)`. Armatures, parenting, vertex groups, weights and all UV sets go along, because everything except the untouched collection is exported (design section 7, item 5). The export writes straight over `target` with no backup and no temporary file (P11); for `.gltf` the `.bin` file beside it is rewritten, and the marker hash covers the `.gltf` file only.
7. `write_marker(target, sorted changed names)`. Print `mesh-import: <n> object(s) changed; wrote <target>; marker <marker path>`. Exit 0. The edit file is not saved.

### `check`

`check_model(model)` returns `(code, message)`:

| Situation | Code | Message |
|---|---|---|
| Model file does not exist | 0 | `check: <model> does not exist; nothing to overwrite` |
| No marker file | 0 | `check: <model> has no hand-edit marker; safe to overwrite` |
| Marker is not valid JSON, lacks `sha256`, or has another `format` | 1 | `check: <marker> is unreadable; treat <model> as hand-edited and do not overwrite` |
| Marker `sha256` equals `file_sha256(model)` | 1 | `check: <model> was hand-edited (<n> object(s) on <date>) and is unchanged since; do not overwrite it` |
| Marker `sha256` differs | 0 | `check: <model> changed since its marker was written (<date>); the marker is stale; safe to overwrite` |

The skill runs `check` before any generator overwrites a model ([skill.md](skill.md)).

## Edge cases

| Case | Result |
|---|---|
| Untouched edit file | Every object `unchanged`; nothing written; no marker; exit 0. |
| One vertex moved 5 mm (more than 0.1 mm) | That object `CHANGED (1 vertices moved, largest 5.0 mm)`; the file is re-exported; marker written. |
| Vertex moved 0.05 mm | Not a change. |
| Object added, deleted or renamed | Counts as changed; exported. |
| Object moved, rotated or scaled | `transform changed`; exported with the new transform. |
| Source held animations | Warned at edit and again at import; not exported. |
| Non-mesh objects (armature, empty, camera) | Not compared; exported with the rest. |
| `--out` with another extension than the source | Exit 1 (step 3). |
| Export fails halfway | Exit 1 with the message above; the edit file still holds the work. |
| Marker exists, model overwritten later | `check` returns 0 (stale marker). |
| Hand-edited model but marker deleted | `check` cannot know; returns 0. |

## How it is tested

Same runner and rules as in [anim-edit-import.md](anim-edit-import.md): `tests/run_blender_tests.py`, real Blender 5.3, child processes.

Fixture `make_model(path)`: an empty scene with a cube `Cube` (size 1, at the origin) and a cone `Cone` (at x = 3), exported to `path` by the format's own exporter (`.glb` through `bpy.ops.export_scene.gltf`, `.obj` through `bpy.ops.wm.obj_export`, `.fbx` through `bpy.ops.export_scene.fbx`, `.blend` through `save_as_mainfile`). Tests M1-M3 run for `.glb`, `.obj` and `.blend`.

| ID | Test function in `run_blender_tests.py` | Asserts |
|---|---|---|
| M1 | `test_m1_untouched_mesh` | `mesh-edit` exits 0, the `.blend` exists and has collection `handedit_untouched` with `Cube_untouched` and `Cone_untouched`, excluded from the view layer. `mesh-import` exits 0, prints `no object changed`, the model file's bytes and mtime are unchanged, no marker exists. |
| M2 | `test_m2_one_vertex` | In-process: open the edit file, `Cube` vertex 0 `co.x += 0.005`, save. `mesh-import` exits 0; output has `Cube: CHANGED` and `Cone: unchanged`; the model file's SHA-256 differs from before; the marker exists with `format` `handedit-mesh/1`, `objects_changed` `["Cube"]`, `sha256` equal to the model's SHA-256; re-loading the model has a `Cube` vertex within 0.0005 m of the moved position. |
| M3 | `test_m3_check` | After M2, `check --model <model>` exits 1. After appending one byte to the model, `check` exits 0. With the marker deleted, exits 0. Before any import, exits 0. |
| M4 | `test_m4_remake_guard` | After a vertex edit, `mesh-edit` again exits 1 and prints `--force`; the edit file is byte-identical; with `--force` exits 0. |
| M5 | `test_m5_added_deleted` | Edit file with `Extra` added and `Cone` deleted: output has `Extra: CHANGED (new object)` and `Cone: CHANGED (object deleted)`; the re-exported model has `Cube` and `Extra`, and no `Cone`. |
| M6 | `test_m6_fbx_smoke` | `.fbx` model: `mesh-edit`, one vertex moved, `mesh-import` exits 0 and the marker lists `Cube`. |
| M7 | `test_m7_unsupported` | `--model x.stl` exits 1 with `unsupported model format`. |

Plain-Python tests of `check_model` (all five table rows, with a hand-written marker) are in `tests/test_plugin.py` ([ci.md](ci.md)).

## Known gaps

1. Vertex moves are not re-applied over a regenerated mesh (design non-goal).
2. Matching by object name means a renamed object is exported as a new one.
3. Modifiers, parent links, vertex groups and shape keys are not compared; a change to them alone is not detected as an edit (they go along in the export when something else changed).
4. Animations in the source model are dropped.
5. The marker hash for `.gltf` covers the `.gltf` file only, not its `.bin`.
6. The OBJ exporter argument `export_selected_objects` is not yet checked against Blender 5.3 (see `export_model`).
