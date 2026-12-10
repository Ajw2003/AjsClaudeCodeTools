#!/usr/bin/env python3
"""check_version_bump.py - fails when lean-rules plugin files changed but plugin.json's version did not go up.

Usage: python lean-rules/tests/check_version_bump.py [--base origin/main] [--head HEAD] [--self-test]
Exit 0 = PASS, 1 = FAIL. Every path prints a line. Stdlib only.
"""
import argparse
import json
import subprocess
import sys

PLUGIN_DIR = "lean-rules/plugins/lean-rules/"
PLUGIN_JSON = PLUGIN_DIR + ".claude-plugin/plugin.json"


def git(*args):
    p = subprocess.run(["git", *args], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr.strip()


def version_at(ref):
    """Version tuple at ref, or None when the file is missing there."""
    code, out, _ = git("show", f"{ref}:{PLUGIN_JSON}")
    return None if code else tuple(int(x) for x in json.loads(out)["version"].split("."))


def bumped(old, new):
    """A missing base version counts as a bump."""
    return old is None or new > old


def self_test():
    assert bumped((0, 2, 0), (0, 3, 0))
    assert bumped((0, 9, 0), (0, 10, 0))  # integers, not strings
    assert not bumped((0, 2, 0), (0, 2, 0))
    assert not bumped((0, 3, 0), (0, 2, 9))
    assert bumped(None, (0, 1, 0))
    print("check_version_bump: self-test ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    code, out, err = git("diff", "--name-only", f"{a.base}...{a.head}", "--", PLUGIN_DIR)
    if code:
        print(f"check_version_bump: FAIL - git diff failed: {err}")
        sys.exit(1)
    files = out.split()
    if not files:
        print("check_version_bump: PASS - no lean-rules plugin files changed")
        return
    old, new = version_at(a.base), version_at(a.head)
    if new is None:
        print(f"check_version_bump: FAIL - {PLUGIN_JSON} missing at {a.head}")
        sys.exit(1)
    names = ", ".join(files)
    if bumped(old, new):
        print(f"check_version_bump: PASS - {names} changed; version {old} -> {new}")
        return
    print(f"check_version_bump: FAIL - {names} changed, but version is {old} -> {new}; bump it")
    sys.exit(1)


if __name__ == "__main__":
    main()
