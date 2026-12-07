import sys, os, json
src = open(sys.argv[1]).read().split("STEPS = ")[0]
g = {"__file__": sys.argv[1], "__name__": "drv"}
exec(compile(src, sys.argv[1], "exec"), g)
try:
    git, write, repo, hook, decision, reason, edit, stop_log, PID, BASE = (g[k] for k in "git write repo hook decision reason edit stop_log PID BASE".split())
    def deprepo(ledger_row):
        d = repo(); git(d, "switch", "-q", "-c", "AjsAgent/deps")
        write(d, "package.json", '{\n  "dependencies": {\n    "left-pad": "1.0.0"\n  }\n}\n'); git(d, "add", "package.json"); git(d, "commit", "-q", "-m", "deps")
        write(d, ".claude/house-rules-loop.json", json.dumps({"feature": "Dep Demo", "stage": "build"}))
        write(d, "docs/qa/dep-demo/ledger.md", "## Choices\n\n| # | Step | Choice made |\n|---|---|---|\n" + ledger_row + "\n")
        write(d, "package.json", '{\n  "dependencies": {\n    "left-pad": "1.0.0",\n    "chalk": "5.0.0"\n  }\n}\n'); git(d, "add", "package.json")
        return d
    def commit(d, sid):
        return hook("guard", {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": sid, "cwd": d, "tool_input": {"command": 'git commit -m "feat: chalk"'}}, cwd=d)[1]
    d = deprepo("| K1 | 1 | chalk; weighed open source options, MIT licence |")
    print("P1 decide row mentions open source:", repr(decision(commit(d, "p1-%d" % PID))))
    d = deprepo("| K1 | 1 | use a thing |")
    print("P1b control same commit, no free row:", repr(decision(commit(d, "p1b-%d" % PID))))
    d = deprepo("| D1 | 1 | open source weighed (deviation row, not K) |")
    print("P1c open source only in a D row:", repr(decision(commit(d, "p1c-%d" % PID))))
    # C3 probes
    def edit2(d, reads, sid, tool="Edit", **extra):
        tp = os.path.join(d, "t-%s.jsonl" % sid)
        with open(tp, "w") as f:
            for name, inp in reads:
                f.write(json.dumps({"message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}) + "\n")
        pl = {"hook_event_name": "PreToolUse", "tool_name": tool, "session_id": sid, "cwd": d, "tool_input": {"file_path": os.path.join(d, "b.py"), "content": "x"}, "transcript_path": tp}
        pl.update(extra)
        return hook("commitgate", pl, cwd=d, CLAUDE_PROJECT_DIR=d)[1]
    d = repo(); write(d, "docs/1-landing/README.md")
    nr = [("Read", {"file_path": os.path.join(d, "base.py")})]
    print("P2 Write instead of Edit, no docs Read:", repr(decision(edit2(d, nr, "p2-%d" % PID, tool="Write"))))
    print("P3 Read of docs/x.md in ANOTHER repo:", repr(decision(edit2(d, [("Read", {"file_path": "/elsewhere/docs/x.md"})], "p3-%d" % PID))))
    print("P4 Bash cat docs/x.md (not Read tool):", repr(decision(edit2(d, [("Bash", {"command": "cat docs/x.md"})], "p4-%d" % PID))))
    print("P5 subagent edit (agent_id):", repr(decision(edit2(d, nr, "p5-%d" % PID, agent_id="a1"))))
    print("P5b docs-only edit (docs/y.md):", end=" ")
    tp = os.path.join(d, "t-p5b.jsonl"); open(tp, "w").write("\n")
    print(repr(decision(hook("commitgate", {"hook_event_name": "PreToolUse", "tool_name": "Edit", "session_id": "p5b-%d" % PID, "cwd": d, "tool_input": {"file_path": os.path.join(d, "docs", "y.md")}, "transcript_path": tp}, cwd=d, CLAUDE_PROJECT_DIR=d)[1])))
    # C5 probes
    h = {"type": "user", "origin": {"kind": "human"}, "message": {"content": "go"}}
    log = stop_log([h], "Run:\n\n```bash\ngit checkout <branch-name>\n```\n")
    print("P6 criterion's own example git checkout <branch-name>:", repr(log[-400:]))
    log = stop_log([h], "Run:\n\n```bash\ncat <placeholder>\n```\n")
    print("P6b driver's cat <placeholder> log text:", repr(log[-400:]))
    log = stop_log([h], "Run:\n\n```bash\ngit checkout main\n```\n")
    print("P6c no placeholder, plain git checkout main:", repr(log[-300:]))
finally:
    import shutil; shutil.rmtree(BASE, ignore_errors=True)
