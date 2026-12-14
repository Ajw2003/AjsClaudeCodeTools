"""blender-hand-edit command line. Run:
blender -b --factory-startup --python <this file> -- <command> <arguments>
`check` also runs under plain Python."""
import argparse
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from handedit_lib.common import EXIT_USAGE, HandEditError  # noqa: E402


class Parser(argparse.ArgumentParser):
    def error(self, message):
        print(f"handedit: {message}")
        raise SystemExit(EXIT_USAGE)


def build_parser():
    ap = Parser(prog="handedit", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True, parser_class=Parser)
    p = sub.add_parser("anim-edit")
    p.add_argument("--motion", required=True)
    p.add_argument("--out")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("anim-import")
    p.add_argument("--blend", required=True)
    p.add_argument("--out")
    p = sub.add_parser("mesh-edit")
    p.add_argument("--model", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("mesh-import")
    p.add_argument("--blend", required=True)
    p.add_argument("--out")
    p = sub.add_parser("check")
    p.add_argument("--model", required=True)
    return ap


def command_function(name):
    # imported late so a usage error never loads the command modules
    from handedit_lib import anim_edit, anim_import, mesh
    return {"anim-edit": anim_edit.cmd_anim_edit, "anim-import": anim_import.cmd_anim_import,
            "mesh-edit": mesh.cmd_mesh_edit, "mesh-import": mesh.cmd_mesh_import,
            "check": mesh.cmd_check}[name]


def main(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    try:
        args = build_parser().parse_args(argv)
        return command_function(args.cmd)(args)
    except HandEditError as err:
        print(f"handedit: error: {err}")
        return err.code
    except Exception:
        traceback.print_exc()
        print("handedit: error: unexpected failure")
        return 1


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    sys.exit(code)
