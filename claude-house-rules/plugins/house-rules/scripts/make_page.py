#!/usr/bin/env python3
"""make_page.py - builds a handover page from content JSON, the project's style file and the template.

    make_page.py build <content.json> [--out docs/plans/<name>.html] [--project <root>]
    make_page.py start <proposal|build-plan|qa|review|art> [--out FILE]
    make_page.py style --quick
    make_page.py style --draft [--from <tokens.json>] [--project <root>]

Content JSON has the same keys as the template's PAGE block (title, eyebrow, approval,
short, changes, choices, wrapup, and optionally `forRepo`: "owner/name", which marks a proposal for
another repo's work so its approval line may be one this repo's design loop does not accept). A Changes item may carry `{"visual": true}` as a trailing object
element (any position after the detail); it marks a visual change. The template ignores it. In a
project whose style file says `"pictures": "required"`, such an item must also carry a picture
(`{src, alt, caption}`) or a compare (`{before, after, caption}`) object, or the build refuses.

The project style file is `docs/page-style.json` (see docs/plans/page-style/plunderspell.page-style.json).
`{"use": "defaults"}` means the template's own look. One palette is applied in every theme the file
allows; when `themes` has one entry the page is forced to that theme.

A build-plan Changes row whose title starts with "Step " carries its check command as the 8th list
element (index 7), or as the key `check` when the row is a dict (a dict row also takes `title`). The spec
then needs a top-level `test_command` string, and `build` refuses a missing one. The rule applies only when
the spec has `"step_checks_required": true` or any row already has a check, so older plans keep building.

`start` copies the optional starter for a page type from templates/starters/. A content field `"pageType"` (one of
those five) is written into the built page's head as <meta name="house-rules-page">.

Exit codes: 0 built, 2 refused or bad input, 3 no style file (two options are printed).

STDLIB ONLY, Python 3.8+. Never installs anything.
"""

import argparse
import base64
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import xml.dom.minidom

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.abspath(os.path.join(HERE, ".."))
TEMPLATE = os.path.join(PLUGIN, "templates", "handover-page.html")
STYLE_REL = os.path.join("docs", "page-style.json")
DRAFT_REL = os.path.join("docs", "page-style.draft.json")
CMD_DRAFT = "make_page.py style --draft"
CMD_QUICK = "make_page.py style --quick"
PAGE_TYPES = ("proposal", "build-plan", "qa", "review", "art")  # same list as page_criteria.TYPES; a check keeps them equal
STARTERS = os.path.join(PLUGIN, "templates", "starters")
HEX = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")


def qa_folder(feature):
    """docs/qa/<folder> name for a feature (ledger_note.py uses it too)."""
    return feature.lower().replace(" ", "-").replace("/", "-")


def die(msg, code=2):
    print("make_page: " + msg, file=sys.stderr)
    sys.exit(code)


def plugin_version():
    try:
        with open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            return json.load(f)["version"]
    except (OSError, ValueError, KeyError) as e:
        die("cannot read the plugin version from .claude-plugin/plugin.json: %s" % e)


def load_json(path, what):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except OSError as e:
        die("cannot read %s %s: %s" % (what, path, e))
    except ValueError as e:
        die("%s %s is not valid JSON: %s" % (what, path, e))


def norm(c):
    c = c.strip().lower()
    if len(c) == 4:
        c = "#" + "".join(ch * 2 for ch in c[1:])
    return c


def mix(fg, bg, t):
    a, b = norm(fg), norm(bg)
    out = "#"
    for i in (1, 3, 5):
        x, y = int(a[i:i + 2], 16), int(b[i:i + 2], 16)
        out += "%02X" % round(x * t + y * (1 - t))
    return out


def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)


def has_look(style):
    """True when the style file says more than {"use": "defaults"}."""
    return style.get("use") != "defaults" and any(k not in ("use", "name", "drafted_from") for k in style)


def role_color(style, role):
    r = (style.get("roles") or {}).get(role)
    return r.get("color") if isinstance(r, dict) else r


def check_reserved(page, style):
    reserved = {}
    for r in style.get("reserved") or []:
        c = r.get("color") if isinstance(r, dict) else r
        if c:
            reserved[norm(c)] = r.get("rule", "reserved") if isinstance(r, dict) else "reserved"
    for role in ("you_act", "accent", "blocking", "done"):
        c = role_color(style, role)
        if c and norm(c) in reserved:
            die("style file role '%s' uses the reserved colour %s (%s)" % (role, c, reserved[norm(c)]))
    for key, c in (style.get("colors") or {}).items():
        if isinstance(c, str) and norm(c) in reserved:
            die("style file colour '%s' uses the reserved colour %s (%s)" % (key, c, reserved[norm(c)]))
    if reserved:
        for s in strings(page):
            for m in HEX.findall(s):
                if norm(m) in reserved:
                    die("PAGE colour %s is reserved (%s), found in: %s" % (m, reserved[norm(m)], s[:60]))


def is_pic(x):
    return isinstance(x, dict) and (x.get("src") or x.get("before"))


def check_pictures(page, style):
    if style.get("pictures") != "required":
        return
    for item in page.get("changes") or []:
        if not isinstance(item, list):
            continue
        visual = any(isinstance(x, dict) and x.get("visual") for x in item)
        if visual and not any(is_pic(x) for x in item):
            name = item[1] if len(item) > 1 else "?"
            die("Changes item '%s' is marked visual but has no picture or compare, and this project's "
                "style file says pictures are required" % name)


MAX_PIC = 1000000
PIC_MIME = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".gif": "image/gif", ".webp": "image/webp"}


def embed_pictures(page, content_dir, project):
    """Set each local picture's src to a data: address, so the page is one self-contained file."""
    n = 0
    for item in page.get("changes") or []:  # an inline svg that is not well-formed XML shows as a broken picture
        for d in walk(item):
            m = re.match(r"^data:image/svg\+xml(;[^,]*)?,(.*)$", d.get("src") or "", re.S | re.I)
            if m:
                body = urllib.parse.unquote(m.group(2)) if "base64" not in (m.group(1) or "") else base64.b64decode(m.group(2)).decode("utf-8", "replace")
                try:
                    xml.dom.minidom.parseString(body.encode("utf-8"))
                except Exception as e:
                    die("Changes item '%s' has an inline svg picture that is not valid XML: %s"
                        % (item[1] if isinstance(item, list) and len(item) > 1 else "?", e))
    for d in walk(page):
        src = d.get("src")
        if not isinstance(src, str) or re.match(r"^(data:|#)", src):
            continue
        if re.match(r"^(https?:|//)", src):
            die("picture %s is linked from the web; pictures linked from the web are not used - save it "
                "as a local file" % src)
        found = None
        for root in (project, content_dir):
            p = src if os.path.isabs(src) else os.path.join(root, src)
            if os.path.isfile(p):
                found = p
                break
        if not found:
            die("picture not found: %s (looked under %s and %s)" % (src, project, content_dir))
        ext = os.path.splitext(found)[1].lower()
        if ext not in PIC_MIME:
            die("picture %s has the type %r, which is not supported (use svg, png, jpg, jpeg, gif or webp)" % (found, ext))
        size = os.path.getsize(found)
        if size > MAX_PIC:
            die("picture %s is %d bytes, over the %d byte limit" % (found, size, MAX_PIC))
        with open(found, "rb") as f:
            d["src"] = "data:%s;base64,%s" % (PIC_MIME[ext], base64.b64encode(f.read()).decode("ascii"))
        n += 1
    return n


def style_css(style):
    colors = style.get("colors") or {}
    bg = colors.get("background")
    v = []
    for var, key in (("bg", "background"), ("card", "surface"), ("fg", "text"),
                     ("muted", "text_muted"), ("line", "line")):
        if colors.get(key):
            v.append("--%s:%s" % (var, colors[key]))
    for var, role in (("you", "you_act"), ("accent", "accent"), ("gap", "blocking"), ("ok", "done")):
        c = role_color(style, role)
        if c:
            v.append("--%s:%s" % (var, c))
            if bg:
                v.append("--%s-soft:%s" % (var, mix(c, bg, 0.15)))
    fonts = style.get("fonts") or {}
    if fonts.get("display"):
        v.append('--display:"%s",Georgia,serif' % fonts["display"])
    if fonts.get("body"):
        v.append('--body:"%s",Georgia,serif' % fonts["body"])
    if fonts.get("label"):
        v.append('--label:"%s",ui-monospace,monospace' % fonts["label"])
    themes = style.get("themes") or []
    scheme = ""
    if len(themes) == 1:
        scheme = ";color-scheme:%s" % themes[0]
    decl = ";".join(v) + scheme
    css = ["/* house-rules make_page: project style from docs/page-style.json */"]
    if len(themes) == 1:
        css.append(":root,:root[data-theme],:root:not([data-theme=\"light\"]){%s}" % decl)
        css.append("@media (prefers-color-scheme: light){:root{%s}}" % decl)
        css.append("@media (prefers-color-scheme: dark){:root{%s}}" % decl)
    else:
        css.append(":root,:root[data-theme]{%s}" % decl)
    if (style.get("shape") or {}).get("corner_radius") == 0:
        css.append("*{border-radius:0!important}")
    lab = style.get("labels") or {}
    sel = (".eyebrow,.tag,.crh,.more,.stepper button,.flow small,.files h4,.rec,.key,.why summary,"
           ".status,#cc-count,.g,.st .nm small,.row>span:first-child")
    rules = []
    if lab.get("family") and fonts.get(lab["family"]):
        rules.append("font-family:var(--%s)!important" % lab["family"])
    if lab.get("case") == "upper":
        rules.append("text-transform:uppercase")
    if lab.get("letter_spacing"):
        rules.append("letter-spacing:%s" % lab["letter_spacing"])
    if rules:
        css.append("%s{%s;font-size:.68rem}" % (sel, ";".join(rules)))
    ic = style.get("icons") or {}
    if ic.get("frame") == "sigil":
        ring = ic.get("ring") or colors.get("line") or "currentColor"
        css.append(".g span.c,.st .c,.wu .c{border-radius:50%%!important;background:transparent!important;"
                   "border:1.5px solid %s;position:relative}" % ring)
        css.append(".g span.c::after,.st .c::after,.wu .c::after{content:\"\";position:absolute;inset:4px;"
                   "border-radius:50%!important;border:1px dashed currentColor;opacity:.9}")
        if ic.get("glyph_stroke"):
            css.append(".g span.c .ico,.wu .c .ico{stroke-width:%s}" % ic["glyph_stroke"])
        css.append(".g.you span.c,.st.you .c{color:var(--you)}.g.done span.c{color:var(--ok)}"
                   ".g:not(.you):not(.done) span.c{color:var(--accent)}")
    out = "<style>\n" + "\n".join(css) + "\n</style>\n"
    families = [fonts[k] for k in ("display", "body", "label") if fonts.get(k)]
    # shortcut: asks Google Fonts for 400 and 700, which a single-weight family lacks; set fonts.load then
    load = fonts.get("load") or (families and "https://fonts.googleapis.com/css2?%s&display=swap" % "&".join(
        "family=%s:wght@400;700" % f.replace(" ", "+") for f in dict.fromkeys(families)))
    if load:
        out = '<link rel="stylesheet" href="%s">\n' % load + out
    return out


def run_git(project, *a):
    try:
        r = subprocess.run(["git", "-C", project] + list(a), capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        die("git did not run in %s: %s" % (project, e))
    if r.returncode:
        die("git %s failed in %s: %s" % (" ".join(a), project, (r.stderr or r.stdout).strip()))
    return r.stdout


def apply_qa(page, project):
    """QA mode: add the git-counted Files changed item and the Still unverified item."""
    qa = page["qa"]
    if not isinstance(qa, dict):
        die("content 'qa' must be an object with feature, base, unverified and files")
    for k in ("feature", "base"):
        if not qa.get(k):
            die("QA mode needs qa.%s in the content file; add it" % k)
    unv = qa.get("unverified") or []
    if not isinstance(unv, list):
        die("qa.unverified must be a list of strings (empty means everything passed the acceptance run)")
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import acceptance
    folder = qa.get("folder") or qa_folder(qa["feature"])
    fpath = os.path.join(project, "docs", "qa", folder)
    problem = acceptance.stamp_problem(fpath, project)
    if problem:
        die("%s (%s). Run the acceptance run first (the visual-loop skill, whole-feature acceptance), "
            "then `acceptance.py stamp %s`" % (problem, fpath, fpath))
    machine = []
    nm = qa.get("needs_machine") or []
    if not isinstance(nm, list):
        die("qa.needs_machine must be a list of {title, folder, shell, command, expect, untested}")
    for i, e in enumerate(nm):
        if not isinstance(e, dict):
            die("qa.needs_machine entry %d is not an object" % i)
        for k in ("title", "folder", "shell", "command", "expect"):
            if not e.get(k):
                die("qa.needs_machine entry %d (%s) needs %s" % (i, e.get("title") or "untitled", k))
        machine.append("\n".join(
            ([e["title"]] + (["UNTESTED:"] if e.get("untested", True) else [])
             + ["Folder: %s, shell: %s" % (e["folder"], e["shell"]), "Command: %s" % e["command"],
                "You should see: %s" % e["expect"]])))
    ledger = []
    lp = os.path.join(fpath, "ledger.md")
    if os.path.isfile(lp):
        with open(lp, encoding="utf-8") as f:
            for ln in f.read().splitlines():
                # split on an unescaped pipe only; ledger_note.py writes a pipe in a cell as \|
                c = [x.strip().replace("\\|", "|") for x in re.split(r"(?<!\\)\|", ln)]
                if ln.startswith("| S") and len(c) > 6:  # #641: a hook's self-approval, shown first
                    ledger.append(("S", "SELF-APPROVED %s: %s (verdict %s, %s; undo: %s)" % (c[2], c[3], c[4][:12], c[5], c[6])))
                elif ln.startswith("| K") and len(c) > 6:
                    ledger.append(("K", "%s: %s (why: %s; undo: %s)" % (c[1], c[3], c[5], c[6])))
                elif ln.startswith("| D") and len(c) > 4:
                    ledger.append(("D", "%s: %s" % (c[1], c[4])))
                elif ln.startswith("| P") and len(c) > 3:
                    ledger.append(("P", "%s: %s" % (c[1], c[3])))
        short = lambda s: s if len(s) <= 160 else s[:157].rstrip() + "..."
        ledger.sort(key=lambda kt: "SK".find(kt[0]) if kt[0] in "SK" else 2)  # self-approvals, choices, then the file's order (stable)
        nd, nk = sum(1 for k, _ in ledger if k == "D"), sum(1 for k, _ in ledger if k == "K")
        ns = sum(1 for k, _ in ledger if k == "S")
        page.setdefault("changes", []).insert(
            0, ["chg", "Deviations and parked decisions", "%d deviation(s), %d parked" % (nd, len(ledger) - nd - nk - ns)
                + (", %d choice(s)" % nk if nk else "") + (", %d SELF-APPROVAL(s)" % ns if ns else ""), None,
                "\n".join(t if k in "SK" else short(t) for k, t in ledger) or "None recorded", None, None])
    plan = qa.get("files") or {}
    base = qa["base"]
    rows, seen, tot_a, tot_r = [], set(), 0, 0
    for line in run_git(project, "diff", "--numstat", base + "...HEAD").splitlines():
        a, r, f = line.split("\t", 2)
        a, r = (int(a), int(r)) if a != "-" else (0, 0)
        tot_a, tot_r = tot_a + a, tot_r + r
        seen.add(f)
        est = plan.get(f)
        part = ["Plan estimate: %s" % est[2], est[0], est[1]] if est else ["Not in the plan", 0, 0]
        rows.append([f, a, r, [part]])
    for f, est in plan.items():
        if f not in seen:
            rows.append([f, 0, 0, [["Planned but not changed: %s" % est[2], est[0], est[1]]]])
    page.setdefault("changes", []).append(
        ["chg", "Files changed, counted from git against %s" % base,
         "%d files, +%d −%d" % (len(seen), tot_a, tot_r),
         None, "The added and removed counts come from git (git diff --numstat %s...HEAD); the estimates "
         "beside them come from the plan." % base, None, rows])
    if machine:
        page["changes"].append(["chg", "Needs your machine", "%d step(s), one command each" % len(machine), None,
                                "\n\n".join(machine), None, None])
    page["changes"].append(["keep", "Still unverified", "%d things not yet proven" % len(unv), None,
                            " ".join(u if u.rstrip()[-1:] in ".!?" else u.rstrip() + "." for u in unv)
                            or "Nothing is unverified: every acceptance item passed the acceptance run (stamp for the current source).",
                            None, None])
    page.setdefault("choices", [])  # a QA page usually has none, and the template maps over the list
    page["approval"] = "QA passed: %s" % qa["feature"]
    page.pop("replyPrefix", None)
    page.pop("reply", None)


def apply_sweep(page):
    """Sweep mode (#364): each row becomes a Changes item showing its evidence and suggested action."""
    rows = page["sweep"]
    if not isinstance(rows, list) or not rows:
        die("content 'sweep' must be a non-empty list of {repo, number, title, action, replaced_by, evidence}")
    for i, r in enumerate(rows):
        if not isinstance(r, dict):
            die("sweep row %d is not an object" % i)
        for k in ("repo", "number", "title", "evidence"):
            if not r.get(k):
                die("sweep row %d needs %s" % (i, k))
        if not isinstance(r["number"], int):
            die("sweep row %d: number must be an integer" % i)
        if r.get("action") not in ("completed", "not_planned", "keep"):
            die("sweep row %d (#%s): action must be completed, not_planned or keep, not %r"
                % (i, r["number"], r.get("action")))
        if r["action"] == "not_planned" and not isinstance(r.get("replaced_by"), int):
            die("sweep row %d (#%s): a not_planned row needs replaced_by, the number of the issue that replaces it"
                % (i, r["number"]))
    for r in rows:
        act = r["action"]
        label = {"completed": "Close as completed",
                 "not_planned": "Close as not planned, replaced by #%s" % r.get("replaced_by"),
                 "keep": "Keep open"}[act]
        page.setdefault("changes", []).append(
            ["keep" if act == "keep" else "chg", "%s#%d %s" % (r["repo"], r["number"], r["title"]), label,
             None, "Evidence: %s" % r["evidence"], None, None])
    page.setdefault("choices", [])
    page["approval"] = "Sweep approved: issues"
    page.pop("replyPrefix", None)
    page.pop("reply", None)


def load_gate_patterns():
    """The design-loop gate's own regexes, loaded from hook.py beside this script, not copied.
    hook.py only runs main() under __main__, so importing it by path has no side effects
    (verify.py loads it the same way)."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hook.py")
    spec = importlib.util.spec_from_file_location("hook_for_make_page", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    dl = mod.design_loop  # #359: the stage regexes live in the design loop part now
    return dl._LOOP_DESIGN_RE, dl._LOOP_PLAN_RE, dl._LOOP_QA_RE


def is_qa_approval(page):
    return "qa" in page or str(page.get("approval", "")).startswith("QA passed")


def check_approval(page):
    """The copy box holds the approval phrase (plus picks); it must be text the gate accepts."""
    appr = page.get("approval")
    if not isinstance(appr, str) or not appr.strip():
        die("content needs an 'approval' field: the exact phrase the design-loop gate accepts, such as "
            "\"Build plan approved: <feature>\" or \"Design approved: <feature>\" (a QA page gets \"QA passed: <feature>\")")
    design, plan, qa = load_gate_patterns()
    lines = appr.split("\n")
    if len(lines) == 2 and not is_qa_approval(page):  # #600: design line, then build-plan line, same rules each
        if not (design.search(lines[0]) and plan.search(lines[1])):
            die("approval has two lines: the first must be \"Design approved: <feature>\" and the second "
                "\"Build plan approved: <feature>\"; got %r and %r" % tuple(lines))
        for ln in lines:
            if ln != ln.strip() or not ln:
                die("approval line %r must have no spaces at either end" % ln)
        for ln, p in zip(lines, (design, plan)):
            if not p.search(ln + " 1A"):
                die("approval line %r would not open the design-loop gate with picks added" % ln)
        return
    if appr != appr.strip() or "\n" in appr:
        die("approval must be one line with no spaces at either end")
    qa_page = is_qa_approval(page)
    pats = [qa] if qa_page else [design, plan]
    want = "QA passed: <feature>" if qa_page else "Design approved: <feature> or Build plan approved: <feature>"
    for text in (appr, appr + " 1A"):
        if not any(p.search(text) for p in pats):
            # #491: never offer aj a line that moves nothing. Exempt: a page for another repo's work (`forRepo`) and a
            # summary page (`kind: summary`), which is a record and asks aj to approve nothing.
            # A sweep page's "Sweep approved: issues" is read by the loop's sweep step, not the stage gate.
            if qa_page or not (page.get("forRepo") or page.get("kind") == "summary"
                               or appr.startswith("Sweep approved:")):
                die("approval %r would not open the design-loop gate (checked %r); write it as %s%s"
                    % (appr, text, want, "" if qa_page else " (a proposal for another repo's work names it in a "
                       "'forRepo' field, \"owner/name\")"))
            # #309 (incident 7 of #303): any approval line builds. A proposal for another repo's work must not
            # carry a phrase that would move this repo's stage when aj sends it back.
            print("make_page: note - approval %r is not a design-loop phrase, so sending it back moves no stage "
                  "(the phrases are %s)." % (appr, want))
            return


def apply_approval_todo(page):
    """Make the wrap-up's last to-do line say the phrase the copy box holds."""
    import html
    appr = html.escape(page["approval"], quote=False).replace("\n", " then ")  # #600: two lines read as one to-do
    if is_qa_approval(page):
        feature = appr.split(":", 1)[1].strip()
        line = ('Tap <b>Copy my reply</b> and send it: "%s", or send "QA failed: %s" with what to change.'
                % (appr, feature))
    else:
        line = 'Tap <b>Copy my reply</b> and send it: "%s", or say what to change.' % appr
    wrap = page.setdefault("wrapup", {})
    todo = wrap.get("todo")
    if not isinstance(todo, list) or not todo:
        wrap["todo"] = [line]
    else:
        todo[-1] = line


def record_sweep(project, page):
    rows = [{"repo": r["repo"], "number": r["number"], "action": r["action"], "replaced_by": r.get("replaced_by")}
            for r in page["sweep"] if r["action"] != "keep"]
    record_qa_page(project, None, key="sweep_proposed", value=rows, what="sweep rows")


def record_qa_page(project, out, key="qa_page", value=None, what="QA page"):
    common = os.path.abspath(os.path.join(project, run_git(project, "rev-parse", "--git-common-dir").strip()))
    stage = os.path.join(os.path.dirname(common), ".claude", "house-rules-loop.json")
    if not os.path.isfile(stage):
        print("make_page: %s not recorded because no feature is in progress (no %s)" % (what, stage))
        return
    try:
        with open(stage, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("not a JSON object")
    except (OSError, ValueError) as e:
        print("make_page: %s not recorded: %s is unreadable (%s); left untouched" % (what, stage, e))
        return
    data[key] = value if value is not None else os.path.relpath(out, project).replace(os.sep, "/")
    tmp = "%s.%d.tmp" % (stage, os.getpid())  # A7: never leave a half-written stage file
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, stage)
    print("make_page: recorded %s %s in %s" % (key, data[key], stage))


def _plain(s):
    import html
    return html.unescape(re.sub(r"<[^>]+>", "", str(s))).strip()


def static_parts(page):
    """The summary, next step, to-do list and per-type facts written into the file itself, so the page check
    (which reads HTML, not script) sees the basics' markers. The template's script writes the same first three."""
    import html
    esc = lambda t: html.escape(str(t), quote=False)
    w = page["wrapup"]
    todo = w["todo"]
    facts = []
    for c in page.get("changes") or []:
        if len(c) > 5 and isinstance(c[5], list) and not any(f[0] == "exists" for f in facts):
            facts.append(("exists", "What exists today", c[5][0]))
        if len(c) > 4 and str(c[4]).startswith("Done when"):
            facts.append(("done-when", c[1], c[4]))
        if c[0] == "keep" and c[1] == "Still unverified":
            facts.append(("unverified", "Still unverified", c[4]))
    for q in page.get("choices") or []:
        for o in q[2]:
            if o[2] and not any(f[0] == "suggested" for f in facts):
                facts.append(("suggested", "Suggested", "%s · %s" % (o[0], o[1])))
    ico = '<span class="c" style="background:var(--accent-soft);color:var(--accent)"><svg class="ico"><use href="#i-file"/></svg></span>'
    rows = []
    for k, h, t in facts:
        p = '<p data-basic="%s">%s</p>' % (k, esc(t))
        if len(str(t).split()) > 50:  # a long text folds away (basic 4)
            p = "<details><summary>Show</summary>%s</details>" % p
        rows.append('<div class="wu">%s<div><h3>%s</h3>%s</div></div>' % (ico, esc(h), p))
    return (esc(page["short"]["lead"]), esc(_plain(w.get("next") or todo[0])),
            "".join('<li><label><input type="checkbox"> %s</label></li>' % x for x in todo), "".join(rows))


def step_rows(page):
    """[(title, check)] for each build-plan Changes row titled "Step ..." (list row: check at index 7; dict row: keys title, check)."""
    out = []
    for c in page.get("changes") or []:
        t, ck = (c.get("title"), c.get("check")) if isinstance(c, dict) else (
            (c[1], c[7] if len(c) > 7 else None) if isinstance(c, list) and len(c) > 1 else (None, None))
        if str(t or "").startswith("Step "):
            out.append((str(t), ck if isinstance(ck, str) else ""))
    return out


def check_steps(page):
    steps = step_rows(page)
    if not (page.get("step_checks_required") is True or any(ck.strip() for _, ck in steps)):
        return  # older plan: exempt
    for t, ck in steps:
        if not ck.strip():
            die("build plan step %r has no check command (8th element of its Changes row)" % t)
    if not isinstance(page.get("test_command"), str) or not page["test_command"].strip():
        die("a build plan with step checks needs a top-level test_command string")


def build(args):
    project = os.path.abspath(args.project or os.getcwd())
    style_path = os.path.join(project, STYLE_REL)
    if not os.path.isfile(style_path):
        print("make_page: this project has no page style file (%s)." % style_path)
        print("Pick one, then run the build again:")
        print("  1. %s   (create one from the project's own style, for aj to approve)" % CMD_DRAFT)
        print("  2. %s   (write {\"use\": \"defaults\"} so you are never asked again)" % CMD_QUICK)
        sys.exit(3)
    style = load_json(style_path, "style file")
    page = load_json(args.content, "content")
    if not isinstance(page, dict):
        die("content %s must be a JSON object" % args.content)
    if "kind" in page and page["kind"] != "summary":
        die("content 'kind' is %r; the only allowed value is \"summary\" (or leave 'kind' out)" % (page["kind"],))
    if "qa" in page:
        apply_qa(page, project)
    if "sweep" in page:
        apply_sweep(page)
    if "pageType" in page and page["pageType"] not in PAGE_TYPES:
        die("content 'pageType' is %r; the allowed values are: %s" % (page["pageType"], ", ".join(PAGE_TYPES)))
    if page.get("pageType") == "build-plan" and not any(
            isinstance(c, list) and len(c) > 4 and str(c[1]).startswith("Acceptance") and str(c[4] or "").strip()
            for c in page.get("changes") or []):
        die("a build plan page needs an Acceptance tests item: one test per design item")
    if page.get("pageType") == "build-plan":
        check_steps(page)
    check_approval(page)
    apply_approval_todo(page)
    page.setdefault("choices", [])  # the template maps over the list, so a page with no choices gets an empty one
    check_reserved(page, style)
    check_pictures(page, style)
    stem = os.path.basename(args.content)
    for suffix in (".page.json", ".json"):
        if stem.endswith(suffix):
            stem = stem[:-len(suffix)]
            break
    out = os.path.abspath(args.out or os.path.join(project, "docs", "plans", stem + ".html"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    npics = embed_pictures(page, os.path.dirname(os.path.abspath(args.content)), project)
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    m = re.search(r"^const PAGE = \{.*?^\};\n", html, re.S | re.M)
    if not m:
        die("the template has no 'const PAGE = {...};' block: %s" % TEMPLATE)
    js = json.dumps(page, ensure_ascii=False, indent=2).replace("</", "<\\/")
    html = html[:m.start()] + "const PAGE = " + js + ";\n" + html[m.end():]
    lead, nxt, todo, facts = static_parts(page)
    for old, new in (('id="lead" data-basic="summary">', lead), ('id="nextstep">', nxt),
                     ('id="todo" data-basic="steps">', todo), ('id="facts">', facts)):
        i = html.find(old)
        if i < 0:
            die("the template lacks %s: %s" % (old, TEMPLATE))
        i += len(old)
        html = html[:i] + new + html[i:]
    if page.get("pageType"):
        html = html.replace('<meta charset="utf-8">\n', '<meta charset="utf-8">\n<meta name="house-rules-page" content="%s">\n'
                            % page["pageType"], 1)
    title = str(page.get("title", ""))
    esc = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    html = re.sub(r"<title>.*?</title>", lambda _: "<title>%s</title>" % esc, html, count=1, flags=re.S)
    if has_look(style):
        block = style_css(style)
        if "fonts.googleapis.com" in block:  # the project's fonts replace the template's default ones
            html = re.sub(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com/[^"]*">\n', "", html, count=1)
        i = html.index("<svg width=\"0\"") if "<svg width=\"0\"" in html else html.index("<script>")
        html = html[:i] + block + html[i:]
    html = "<!doctype html>\n<!-- house-rules make_page %s -->\n" % plugin_version() + html
    if args.reviewed:  # last step: the hash must cover the final HTML
        if not 1 <= args.rounds <= 2:
            die("--rounds is %r; the cap is 2, so it must be 1 or 2" % args.rounds)
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import page_criteria
        i = html.index("\n", html.index("<meta charset")) + 1
        html = html[:i] + page_criteria.stamp_line(html, args.reviewed, args.rounds) + html[i:]
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print("make_page: wrote %s (%d picture(s) embedded)" % (out, npics))
    here = os.path.normcase(os.path.abspath(os.getcwd()))
    o = os.path.normcase(out)
    if o != here and not o.startswith(here + os.sep):
        print("make_page: %s is outside %s; a link to it will not open in the app (#329). Copy it into %s before linking."
              % (out, os.getcwd(), os.path.join(os.getcwd(), "docs", "plans")))
    visual_check(out, style)
    if "qa" in page:
        record_qa_page(project, out)
    if "sweep" in page:
        record_sweep(project, page)
    print("make_page: SEND THIS PAGE NOW: %s - in a cloud session (CLAUDE_CODE_REMOTE set) publish it as a private artifact with publish_files and link it, because the desktop app shows a sent HTML file as raw code; otherwise send it to aj with the file-send tool (display render). Do it as the last action of the turn." % out)


def start_cmd(args):
    if args.type not in PAGE_TYPES:
        die("unknown page type %r; the allowed values are: %s" % (args.type, ", ".join(PAGE_TYPES)))
    out = os.path.abspath(args.out or "%s.page.json" % args.type)
    if os.path.exists(out):
        die("%s already exists; pick another --out, this will not overwrite it" % out)
    shutil.copyfile(os.path.join(STARTERS, args.type + ".page.json"), out)
    print("make_page: wrote the %s starter to %s" % (args.type, out))
    print("Replace every <replace: ...> in it with the project's words, then run: make_page.py build %s" % out)


# ---- step 2: visual check -------------------------------------------------------------------

NODE_JS = r"""
const { chromium } = require('playwright');
(async () => {
  const [file, themes] = [process.argv[2], JSON.parse(process.argv[3])];
  const b = await chromium.launch();
  let bad = 0;
  for (const t of themes) {
    const p = await b.newPage({ viewport: { width: 375, height: 800 }, colorScheme: t });
    const errs = []; p.on('pageerror', e => errs.push(String(e)));
    await p.goto('file://' + file); await p.waitForTimeout(300);
    const w = await p.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
    console.log(`visual check ${t}: page errors ${errs.length}, overflow ${w[0] > w[1] ? 'YES ' + w[0] + '>' + w[1] : 'none'}`);
    errs.forEach(e => console.log('  error: ' + e));
    const clipped = await p.evaluate(process.argv[4]);
    clipped.forEach(c => console.log(`visual check ${t}: clipped card "${c}"`));
    if (errs.length || w[0] > w[1] || clipped.length) bad = 1;
  }
  // Lone copy (#557): the page opened alone in an empty folder, as aj receives it; broken pictures fail it.
  const q = await b.newPage({ viewport: { width: 375, height: 800 } });
  await q.goto('file://' + process.argv[5]); await q.waitForTimeout(500);
  const broken = await q.evaluate((() => [...document.images].filter(i => i.getAttribute('src') && i.complete && i.naturalWidth === 0).map(i => i.getAttribute('src'))));
  console.log(`visual check alone: broken pictures ${broken.length}`);
  broken.forEach(s => { console.log(`broken picture when the page is opened alone: ${s}`); bad = 1; });
  await b.close(); process.exit(bad);
})().catch(e => { console.log('LAUNCHFAIL ' + e.message.split('\n')[0]); process.exit(9); });
"""

# Shared by both checks: shows every part, opens every card and shows each short item in turn
# (they render one at a time into #sd), then names each card with content wider than the card (#288).
CLIP_JS = r"""() => {
  const out = new Set();
  const scan = card => {
    if (!card || !card.getClientRects().length) return;
    const title = ((card.querySelector('h3,b,summary') || card).textContent || '').trim().split('\n')[0].trim().slice(0, 60);
    const cr = card.getBoundingClientRect();
    for (const el of [card, ...card.querySelectorAll('*')]) {
      const r = el.getBoundingClientRect();
      const wider = el.clientWidth > 0 && el.scrollWidth - el.clientWidth > 1;
      if (wider || (r.width > 0 && r.right > cr.right + 1)) { out.add(title); return; }
    }
  };
  document.querySelectorAll('[data-part]').forEach(p => p.hidden = false);
  document.querySelectorAll('details').forEach(d => d.open = true);
  if (typeof showItem === 'function' && typeof PAGE !== 'undefined')
    PAGE.short.items.forEach((_, n) => { showItem(n); scan(document.getElementById('sd')); });
  document.querySelectorAll('details.ci, .opt, .wu').forEach(scan);
  return [...out];
}"""

PY_CHECK = r"""
import sys, json
from playwright.sync_api import sync_playwright
file, themes = sys.argv[1], json.loads(sys.argv[2])
bad = 0
with sync_playwright() as pw:
    try:
        b = pw.chromium.launch()
    except Exception as e:
        print("LAUNCHFAIL " + str(e).split("\n")[0]); sys.exit(9)
    for t in themes:
        p = b.new_page(viewport={"width": 375, "height": 800}, color_scheme=t)
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto("file://" + file); p.wait_for_timeout(300)
        w = p.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        print("visual check %s: page errors %d, overflow %s" % (t, len(errs), ("YES %d>%d" % (w[0], w[1])) if w[0] > w[1] else "none"))
        for e in errs: print("  error: " + e)
        clipped = p.evaluate(sys.argv[3])
        for c in clipped: print('visual check %s: clipped card "%s"' % (t, c))
        if errs or w[0] > w[1] or clipped: bad = 1
    q = b.new_page(viewport={"width": 375, "height": 800})
    q.goto("file://" + sys.argv[4]); q.wait_for_timeout(500)
    broken = q.evaluate("(() => [...document.images].filter(i => i.getAttribute('src') && i.complete && i.naturalWidth === 0).map(i => i.getAttribute('src')))()")
    print("visual check alone: broken pictures %d" % len(broken))
    for s in broken:
        print("broken picture when the page is opened alone: " + s); bad = 1
    b.close()
sys.exit(bad)
"""


_IMG_EXT = re.compile(r"\.(png|jpe?g|gif|svg|webp|avif|bmp|ico)$", re.I)
_PIC_SRC = (re.compile(r"""<img\b[^>]*?\ssrc\s*=\s*["']([^"']+)["']""", re.I | re.S),  # any img src
            re.compile(r"""\bsrcset\s*=\s*["']([^"']+)["']""", re.I),
            re.compile(r"""["']?\bsrc["']?\s*:\s*["']([^"']+)["']"""),  # PAGE data / JS object src
            re.compile(r"""url\(\s*["']?([^"')\s]+)"""))


def static_broken_pictures(html):
    """#557: picture sources a page opened alone cannot load (not data:, not an in-page #). Needs no browser.
    shortcut: img src is trusted as a picture whatever its name; the other forms must end in an image extension."""
    found = []
    for i, rx in enumerate(_PIC_SRC):
        for m in rx.findall(html):
            parts = [p.split()[0] for p in m.split(",") if p.strip()] if i == 1 else [m]
            for s in parts:
                s = s.strip()
                if not s or s.startswith(("data:", "#")) or s in found or re.search(r"[${}`]", s):  # JS template text
                    continue
                if i == 0 or _IMG_EXT.search(re.split(r"[?#]", s)[0]):
                    found.append(s)
    return found


def visual_check(out, style):
    # The lone copy sits in an otherwise empty folder, so a picture linked beside the page cannot load (#557).
    lone = os.path.join(tempfile.mkdtemp(prefix="lone-page-"), os.path.basename(out))
    if os.path.isfile(out):  # a missing page has nothing to copy; the browser run reports it
        shutil.copyfile(out, lone)
    try:
        static = []
        if os.path.isfile(out):
            with open(out, encoding="utf-8", errors="replace") as f:
                static = static_broken_pictures(f.read())
        for s in static:
            print("broken picture when the page is opened alone: " + s)
        try:
            _visual_check(out, style, lone)
        except SystemExit as e:  # the browser found problems; the static ones count too
            sys.exit(e.code or (2 if static else 0))
        if static:
            sys.exit(2)
    finally:
        shutil.rmtree(os.path.dirname(lone), ignore_errors=True)


def _visual_check(out, style, lone):
    themes = style.get("themes") or ["light", "dark"]
    arg = json.dumps(themes)
    reasons = []
    runs = []
    try:
        import importlib.util
        if importlib.util.find_spec("playwright"):
            runs.append(("python playwright", [sys.executable, "-c", PY_CHECK, out, arg, "(%s)()" % CLIP_JS, lone]))
        else:
            reasons.append("python playwright is not installed")
    except (ImportError, ValueError) as e:
        reasons.append("python playwright check failed: %s" % e)
    node = shutil.which("node")
    if not node:
        reasons.append("node is not installed")
    else:
        try:
            r = subprocess.run([node, "-e", "require.resolve('playwright')"], capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError) as e:
            r = None
            reasons.append("node playwright probe failed: %s" % e)
        if r is not None:
            if r.returncode == 0:
                # A14: run from the folder the probe ran in, so require finds the same playwright; "make_page"
                # fills process.argv[1], keeping the page at argv[2] as NODE_JS expects. No temp file is left behind.
                runs.append(("node playwright", [node, "-e", NODE_JS, "make_page", out, arg, "(%s)()" % CLIP_JS, lone]))
            else:
                reasons.append("node has no playwright module")
    for label, cmd in runs:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.SubprocessError) as e:
            reasons.append("%s did not run: %s" % (label, e))
            continue
        if "LAUNCHFAIL" in r.stdout:
            reasons.append("%s found no usable Chromium (%s)" % (label, r.stdout.split("LAUNCHFAIL", 1)[1].strip()))
            continue
        print(r.stdout.rstrip())
        if r.returncode:
            print("make_page: visual check found problems (see above); the page was still written")
            sys.exit(2)
        return
    print("visual check did not run: " + "; ".join(reasons))


# ---- style subcommand -----------------------------------------------------------------------

def style_cmd(args):
    project = os.path.abspath(args.project or os.getcwd())
    if args.quick:
        p = os.path.join(project, STYLE_REL)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write('{"use": "defaults"}\n')
        print("make_page: wrote %s" % p)
        return
    if not args.draft:
        die("style needs --quick or --draft")
    src = args.from_tokens
    if not src:
        found = sorted(glob.glob(os.path.join(project, "**", "design-system", "**", "tokens.json"), recursive=True))
        if not found:
            die("no design-system tokens.json found under %s; pass --from <tokens.json>" % project)
        src = found[0]
    tokens = load_json(src, "tokens file")
    draft, guesses = draft_style(tokens, project, src)
    p = os.path.join(project, DRAFT_REL)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(draft, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(json.dumps(draft, indent=2, ensure_ascii=False))
    print("\nmake_page: wrote draft to %s (docs/page-style.json is untouched)." % p)
    print("aj: confirm this role mapping, it is a best guess:")
    for g in guesses:
        print("  - " + g)
    print("To approve, copy the draft to %s after any edits." % os.path.join(project, STYLE_REL))


def draft_style(tokens, project, src):
    dark, usage = {}, {}
    for t in (tokens.get("color") or {}).get("tokens") or []:
        v = t.get("value")
        c = v.get("dark") if isinstance(v, dict) else v
        if isinstance(c, str) and t.get("name"):
            dark[t["name"]] = c
            usage[t["name"]] = str(t.get("usage") or "").lower()

    # Design systems often name colours for what they are (PlunderSpell's "bone-black", "verdigris")
    # and say what they're for only in the usage note, so a word is matched against both.
    # A token's own name beats a mention in another token's usage note, and a shade of a colour
    # already taken ("verdigris-lo" beside "verdigris") never fills a second role.
    def pick(*words, skip=()):
        def free(n):
            return n not in skip and not any(n.startswith(s + "-") for s in skip)
        for w in words:
            for n, c in dark.items():
                if free(n) and w in n.lower():
                    return n, c
            for n, c in dark.items():
                if free(n) and w in usage[n]:
                    return n, c
        return None, None

    guesses, colors, roles = [], {}, {}
    for key, words in (("background", ("background", "bg", "ground", "canvas")),
                       ("surface", ("surface", "card", "panel")),
                       ("text", ("text", "foreground", "fg", "ink")),
                       ("text_muted", ("muted", "dim", "secondary")),
                       ("line", ("line", "border", "divider", "hairline"))):
        n, c = pick(*words)
        if c:
            colors[key] = c
            guesses.append("%s <- token '%s' (%s)" % (key, n, c))
        else:
            guesses.append("%s: no token matched, left out" % key)
    # A colour the project keeps for one meaning is reserved, and never offered as a page role.
    reserved = [{"color": dark[n], "token": n, "rule": "its usage note keeps it for one meaning; aj to confirm"}
                for n in dark if re.search(r"nothing but|no other (ui )?element may|never used", usage[n])]
    used = {r["token"] for r in reserved}
    for r in reserved:
        guesses.append("reserved <- token '%s' (%s)" % (r["token"], r["color"]))
    for role, words in (("you_act", ("interact", "action", "success", "primary")),
                        ("blocking", ("danger", "alarm", "error", "warn")),
                        ("accent", ("accent", "brand", "voice", "secondary")),
                        ("done", ("done", "muted", "dim"))):
        # done may share a colour with muted text; the other roles each need their own.
        n, c = pick(*words, skip=used if role != "done" else {r["token"] for r in reserved})
        if c:
            used.add(n)
            roles[role] = {"color": c, "why": "drafted from token '%s'; aj to confirm" % n}
            guesses.append("role %s <- token '%s' (%s)" % (role, n, c))
        else:
            guesses.append("role %s: no token matched, left out" % role)
    fam = (tokens.get("type") or {}).get("families") or {}
    fonts = {}
    items = fam.items() if isinstance(fam, dict) else [((f.get("name") or f.get("role")), f) for f in fam if isinstance(f, dict)]
    for k, v in items:
        name = v if isinstance(v, str) else (v.get("family") or v.get("value") or v.get("name"))
        if isinstance(name, str) and k:
            name = name.split(",")[0].strip().strip("'\"")
            kl = str(k).lower()
            slot = "display" if ("display" in kl or "head" in kl) else "label" if ("mono" in kl or "label" in kl) \
                else "body" if "body" in kl else None
            if slot and slot not in fonts:
                fonts[slot] = name
                guesses.append("font %s <- '%s' (%s)" % (slot, name, k))
    shape = {}
    radii = (tokens.get("radius") or {}).get("tokens") or []
    vals = [t.get("value") for t in radii if isinstance(t, dict)]
    if vals and all(str(v).strip() in ("0", "0px", "none") for v in vals):
        shape["corner_radius"] = 0
        guesses.append("shape: every radius token is 0, so square corners")
    draft = {"name": os.path.basename(project),
             "drafted_from": os.path.relpath(src, project) if src.startswith(project) else src,
             "themes": ["dark"], "colors": colors, "roles": roles,
             "reserved": [{"color": r["color"], "rule": r["rule"]} for r in reserved], "fonts": fonts,
             "shape": shape, "pictures": "optional"}
    guesses.append("themes: dark (the tokens file read here is the dark column); pictures: optional")
    return draft, guesses


def main(argv=None):
    ap = argparse.ArgumentParser(prog="make_page.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("content")
    b.add_argument("--out")
    b.add_argument("--project")
    b.add_argument("--reviewed", choices=("clean", "open-risks"))
    b.add_argument("--rounds", type=int, default=1)
    st = sub.add_parser("start")
    st.add_argument("type")
    st.add_argument("--out")
    s = sub.add_parser("style")
    s.add_argument("--quick", action="store_true")
    s.add_argument("--draft", action="store_true")
    s.add_argument("--from", dest="from_tokens")
    s.add_argument("--project")
    args = ap.parse_args(argv)
    if args.cmd == "build":
        build(args)
    elif args.cmd == "start":
        start_cmd(args)
    else:
        style_cmd(args)


if __name__ == "__main__":
    main()
