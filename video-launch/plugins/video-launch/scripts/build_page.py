"""Build a launch-plan page from a plan JSON file and the shared template.

Usage:
  python build_page.py PLAN.json OUT.html   check the plan, then write the page
  python build_page.py --selftest           build the bundled example and check it
"""
import html
import json
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
TEMPLATE = PLUGIN / "templates" / "launch-plan.html"
EXAMPLE = PLUGIN / "templates" / "examples" / "plunderspell-rockskipping-2026-12.json"


def check(plan):
    """Return a list of plain-words problems; empty means the plan is usable."""
    errs = []
    for k in ("title", "start", "projects", "phases", "shorts"):
        if k not in plan:
            errs.append(f"missing key: {k}")
    if errs:
        return errs
    days = plan.get("days", 30)
    n = len(plan["projects"])
    for p in plan["projects"]:
        for k in ("name", "color", "tint", "tintDark"):
            if k not in p:
                errs.append(f"project {p.get('name', '?')} is missing {k}")
    for i, s in enumerate(plan["shorts"]):
        if len(s) != 7:
            errs.append(f"short {i}: needs 7 fields [day, project, hook, film, before, now, note], has {len(s)}")
            continue
        if not (1 <= s[0] <= days):
            errs.append(f"short {i}: day {s[0]} is outside 1..{days}")
        if not (0 <= s[1] < n):
            errs.append(f"short {i}: project {s[1]} does not exist")
    for ph in plan["phases"]:
        if not (1 <= ph.get("from", 0) <= ph.get("to", 0) <= days):
            errs.append(f"phase {ph.get('name', '?')}: from/to must sit inside 1..{days}")
    return errs


def build(plan):
    data = json.dumps(plan, ensure_ascii=False, indent=1).replace("</", "<\\/")
    page = TEMPLATE.read_text(encoding="utf-8")
    return page.replace("__TITLE__", html.escape(plan["title"])).replace("__PLAN_JSON__", data)


def main(argv):
    if argv == ["--selftest"]:
        plan = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        assert check(plan) == [], check(plan)
        page = build(plan)
        assert "__PLAN_JSON__" not in page and "__TITLE__" not in page
        assert check({"title": "x"}) != []  # a broken plan is caught
        bad = dict(plan, shorts=[[99, 0, "", "", "", "", ""]])
        assert any("outside" in e for e in check(bad))
        print("selftest: ok")
        return 0
    if len(argv) != 2:
        print(__doc__)
        return 2
    plan = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    errs = check(plan)
    if errs:
        print("Plan has problems, page not written:\n- " + "\n- ".join(errs))
        return 1
    Path(argv[1]).write_text(build(plan), encoding="utf-8")
    print(f"wrote {argv[1]} ({len(plan['shorts'])} shorts, {plan.get('days', 30)} days)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
