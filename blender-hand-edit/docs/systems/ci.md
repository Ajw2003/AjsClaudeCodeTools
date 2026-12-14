# Plugin files, marketplace entry, tests and CI

Pattern copied from lean-rules: `lean-rules/tests/check_version_bump.py`, `.github/workflows/lean-rules.yml`, `lean-rules/plugins/lean-rules/.claude-plugin/plugin.json`. Facts about the repo's checks are from the research log (`research-handedit.md`, Q1): `verify.py` and `verify_tools.py` do not read marketplace entries and have no version gate for new plugins, so the plugin needs its own test and its own workflow.

## In plain words

Three things make the plugin installable and keep it safe to change: a `plugin.json` with a version, one entry in the repo's marketplace file, and a test that runs on every pull request. CI has no Blender, so CI runs only one plain-Python test. The Blender tests are run by hand (and by the implementation agent) on a machine with Blender 5.3.

## Spec

### Files (the plugin folder holds exactly these; nothing else)

Under `blender-hand-edit/plugins/blender-hand-edit/`:
```
.claude-plugin/plugin.json
skills/blender-hand-edit/SKILL.md
scripts/handedit.py
scripts/handedit_lib/__init__.py
scripts/handedit_lib/common.py
scripts/handedit_lib/anim_edit.py
scripts/handedit_lib/anim_import.py
scripts/handedit_lib/mesh.py
```
Outside the plugin folder: `blender-hand-edit/README.md`, `blender-hand-edit/docs/` (these docs), `blender-hand-edit/tests/test_plugin.py`, `blender-hand-edit/tests/run_blender_tests.py`, `blender-hand-edit/tests/window_autokey_test.py`, `.github/workflows/blender-hand-edit.yml`, and the marketplace entry. No `CLAUDE.md` and no `bin/` inside the plugin folder (lean-rules test S6, `test_lean_rules.py:124`). `__pycache__` folders are ignored by the file-list test.

### `plugin.json` (exact)
```json
{
  "name": "blender-hand-edit",
  "description": "Every animation or 3D model Claude makes with Blender also gets a Blender file you can tune by hand, and an import that brings your edits back exactly.",
  "version": "0.1.0"
}
```

### Marketplace entry

Add this object to `plugins[]` in the repo's `.claude-plugin/marketplace.json` (same shape as the lean-rules entry):
```json
{
  "name": "blender-hand-edit",
  "source": "./blender-hand-edit/plugins/blender-hand-edit",
  "description": "STATUS: v0.1. Generated animations and models come with a Blender edit file; hand edits are imported back exactly. Needs Blender 5.3 or newer on the machine."
}
```
Do not push the branch `AjsAgent/blender-hand-edit` until Eden says yes (design section 5).

### Workflow `.github/workflows/blender-hand-edit.yml` (exact)
```yaml
name: blender-hand-edit

# blender-hand-edit has its own CI. CI has no Blender, so it runs only the plain-Python test.

on:
  pull_request:
    paths: ['blender-hand-edit/**', '.github/workflows/blender-hand-edit.yml']
  push:
    branches: [main]
    paths: ['blender-hand-edit/**', '.github/workflows/blender-hand-edit.yml']
  workflow_dispatch:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          # the version-bump check diffs against origin/main, which needs history.
          fetch-depth: 0

      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Run the blender-hand-edit plain-Python test
        run: python blender-hand-edit/tests/test_plugin.py
```
(Copy of `.github/workflows/lean-rules.yml:1-34` with names and paths changed and the separate version step removed, because `test_plugin.py` does the version check itself.)

### `tests/test_plugin.py`

Plain Python 3.12, standard library only, no Blender. Run: `python blender-hand-edit/tests/test_plugin.py [--base <git ref>]`. Prints `PASS <id> <name>` or `FAIL <id> <name>: <reason>` per case, then `RESULT: PASS (<n> cases)` or `RESULT: FAIL (<k> failed of <n>)`; exit 0 or 1. The repo root is the folder two levels above `tests/` (`<root>/blender-hand-edit/tests/`); the plugin folder is `<root>/blender-hand-edit/plugins/blender-hand-edit`.

| ID | Function | Asserts |
|---|---|---|
| P1 | `test_p1_plugin_json` | `plugin.json` parses; `name == "blender-hand-edit"`; `version` matches `^\d+\.\d+\.\d+$`; `description` is a non-empty text (as lean-rules S1, `test_lean_rules.py:90-96`). |
| P2 | `test_p2_marketplace` | `<root>/.claude-plugin/marketplace.json` has exactly one entry named `blender-hand-edit`; its `source` is `./blender-hand-edit/plugins/blender-hand-edit`; that folder has `.claude-plugin/plugin.json` with the same name; plugin names in the file are unique (as lean-rules M1-M3, `test_lean_rules.py:580-589`). |
| P3 | `test_p3_version_bump` | `check_version_bump(base)`: runs `git diff --name-only <base>...HEAD -- blender-hand-edit/plugins/`. No changed file: pass. Else reads `plugin.json` at `<base>` (`git show <base>:blender-hand-edit/plugins/blender-hand-edit/.claude-plugin/plugin.json`) and at HEAD and compares them as integer tuples; the new one must be larger. A missing file at `<base>` passes (new plugin). `<base>` defaults to `origin/main`. If `git rev-parse --verify <base>` fails: print `SKIP P3 (no <base>)` and count it as passed, unless the environment variable `GITHUB_ACTIONS` is `true`, then fail. Self-test inside the same function: `bumped((0,9,0),(0,10,0))` true, `bumped((0,2,0),(0,2,0))` false, `bumped(None,(0,1,0))` true (copy of `lean-rules/tests/check_version_bump.py:27-38`). |
| P4 | `test_p4_file_list` | The set of files under the plugin folder (ignoring `__pycache__`) equals the list above; no `CLAUDE.md`, no `bin/`. |
| P5 | `test_p5_skill` | `SKILL.md` begins with `---`, has `name: blender-hand-edit` and a one-line `description:` of 20 to 1024 characters; file size at most 6,500 bytes; it contains every one of the strings `anim-edit`, `anim-import`, `mesh-edit`, `mesh-import`, `check`, `handedit.py`, `base_sha256`, `exit 2`. |
| P6 | `test_p6_no_top_level_bpy` | Each `.py` file in `scripts/` parses with `ast`; no module-level `import bpy`, `from bpy`, `import mathutils` or `from mathutils` (they must sit inside functions); each file compiles. |
| P7 | `test_p7_common` | Imports `handedit_lib.common` with `scripts/` on `sys.path`. `frames_sha256` of a fixed small frames list equals the hash printed once by the implementation agent and pasted into the test (so a change of the canonical form is seen); values differing by under 0.00004 hash alike, by 0.0001 differ; `round_floats` keeps ints and texts; `version_too_new((5,3,31),(5,3,31))` false, `((5,4,0),(5,3,31))` true, `((2,76,0),(5,3,31))` false; `version_message` starts with the command name and contains `Blender 5.4`; `clip_key_frames` of a 13-frame clip with `pose_keys [3, 6]` is `[0,3,6,12]`; `validate_motion` raises `HandEditError` for each of: wrong `format`, `fps` 0, a clip naming an unknown figure, a quaternion of length 2, overlapping clips. |
| P8 | `test_p8_check_model` | In a temp folder: all five `check_model` rows of [mesh-edit-import.md](mesh-edit-import.md) with a hand-written marker and model; plus `handedit.py check --model <path>` run as `sys.executable` child process: exit codes 0 and 1 match. |
| P9 | `test_p9_cli_usage` | `python handedit.py` (no command) exits 64; `python handedit.py check` (missing argument) exits 64. |

### `tests/run_blender_tests.py`

Run: `blender -b --factory-startup --python blender-hand-edit/tests/run_blender_tests.py`. Runs tests A1, A2, A4-A7 ([anim-edit-import.md](anim-edit-import.md)) and M1-M7 ([mesh-edit-import.md](mesh-edit-import.md)). Functions: `make_rig_blend`, `make_motion`, `make_model`, `run_handedit(args) -> (exit_code, stdout)` (child process, 300 s timeout; a timeout is a fail), one `test_*` per ID, `main()` which catches each test's exception (a failed assertion or a crash is `FAIL <id> <name>: <reason>`), prints one `PASS`/`FAIL` line per test and `RESULT: ...`, and ends with `sys.exit(0 or 1)`. The runner never touches the repo's files; every file goes under a fresh `tempfile.mkdtemp` folder that is left in place and printed on failure.

### Window test (A3): `tests/window_autokey_test.py`

Why it exists: auto-key (Blender's "record keys while you move things" switch, `scene.tool_settings.use_keyframe_insert_auto`) can only be proved in a real window, because it fires from the interface's transform operator. It runs locally only; CI never runs it (design section 7, item 8).

Two modes in one file, chosen by whether `import bpy` works:

1. **Inside Blender** (the fixed command): `blender --factory-startup --python blender-hand-edit/tests/window_autokey_test.py -- <result.json>` (no `-b`, a window opens). Functions:
   - `build_rig() -> Object`: armature `WinRig` with one bone `B` (head (0,0,0), tail (0,0,1)); pose bone `rotation_mode = "QUATERNION"`; `location` keyed at frame 1 `(0,0,0)` and frame 10 `(0,0,1)` (`keyframe_insert("location", frame=f)`); stays assigned to the object.
   - `find_view3d() -> dict | None`: loops `bpy.context.window_manager.windows`, their `screen.areas`, first area of type `VIEW_3D`; returns `dict(window=win, screen=win.screen, area=area, region=<the area's region of type WINDOW>)`; None if none.
   - `key_frames(rig) -> list[int]`: sorted distinct frames of the keyframe points of the three `pose.bones["B"].location` curves (use `common.fcurves_of`).
   - `step() -> float | None`: the timer function. If `find_view3d()` is None: return `0.5` and count the try; after 20 tries write result `not run` (reason `no 3D View area appeared`) and quit. Otherwise: `use_keyframe_insert_auto = True`; `with bpy.context.temp_override(**override)`: set the rig active, `bpy.ops.object.mode_set(mode="POSE")`, select only bone `B` (`pose_bone.select = True`; in 5.3 selection is `pose_bone.select`, not `bone.select`, per the design's lessons), `scene.frame_set(1)`, `bpy.ops.transform.translate(value=(0.1, 0, 0))`, record `key_frames` (`on_key`) and the value of the X location curve at frame 1; then `scene.frame_set(5)`, `translate` again, record `key_frames` (`between`). Write the result, quit, return None.
   - `write_result(path, status, details) -> None`: JSON `{"status": "pass" | "fail" | "not run", "before": [1,10], "on_key": [...], "between": [...], "x_at_1": float, "message": str}`.
   - The timer is `bpy.app.timers.register(step, first_interval=1.0)`. Quit is `bpy.ops.wm.quit_blender()` called from the timer. An exception in `step` writes `fail` with the traceback in `message` and quits.
   - Pass when `before == [1, 10]`, `on_key == [1, 10]` (no new key), `abs(x_at_1 - 0.1) < 0.001` (auto-key really replaced the key), and `between == [1, 5, 10]`. Anything else is `fail` with the three lists in `message`.
2. **Outside Blender** (plain Python): `python blender-hand-edit/tests/window_autokey_test.py [--blender <exe>] [--timeout 90]`. Default exe `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`. Starts Blender with the command above and a result path in a temp folder, waits up to the timeout, kills it on timeout, reads the result file. Prints `PASS A3 window auto-key`, `FAIL A3 ...: <message>` or `NOT RUN A3: <reason>`. Exit 0 for pass, 1 for fail, 3 for not run (no result file, a result of `not run`, or the process could not start). It never reports a pass without a result file saying pass (P14).

## Edge cases

- A machine with no display: mode 2 ends `NOT RUN`, exit 3. The implementation agent reports that A3 was not run, never "passed".
- Push to `main` with no plugin change: P3 passes (empty diff).
- First pull request that adds the plugin: P3 passes (missing at base).

## How it is tested

This page is the tests. Checks on it: `python blender-hand-edit/tests/test_plugin.py` prints `RESULT: PASS (9 cases)`; the workflow file is valid YAML and runs that one command (the implementation agent runs it once on a branch pushed with Eden's approval and reports the CI result).

## Known gaps

1. `test_p7_common` needs the implementation agent to paste the real hash once; that is a build step, not a design choice.
2. The version check passes silently-on-skip locally when `origin/main` does not exist; in CI it fails instead.
3. The Blender tests are not in CI. A change that breaks them is caught only when someone runs them.
