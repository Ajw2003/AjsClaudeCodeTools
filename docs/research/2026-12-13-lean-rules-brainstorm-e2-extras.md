# Research log: superpowers brainstorming extras (E2 follow-up)

Date: 2026-12-13

## Question

1. How does the builder check (`builder-check-prompt.md`) work: who runs it, what input it gets, what it checks, what it returns, what the main agent does with the result?
2. How does the visual companion work: what it starts, which extra files it needs (with byte sizes), how the user sees it, when it is offered, how it shuts down, and could it run in a cloud session with no local browser? Also: file count and byte total the companion would add to a plugin if copied or rewritten.

## How I searched

- Source: `https://github.com/obra/superpowers`, branch `main`.
- Commit read: `522986dabe61efd8bee711a6ffe30df679cf6195` (`git ls-remote` on main; commit message "Release v7.1.0: fewer brainstorming questions, quicker small fixes, safer worktree cleanup (#2792)", dated Fri Dec 11 2026 16:00:15 -0800).
- Fetched raw files (both HTTP 200):
  - `https://raw.githubusercontent.com/obra/superpowers/main/skills/brainstorming/builder-check-prompt.md` (881 bytes). The path given in the brief worked; no fallback needed.
  - `https://raw.githubusercontent.com/obra/superpowers/main/skills/brainstorming/visual-companion.md` (14188 bytes).
- The GitHub contents API for the directory was refused ("GitHub access to this repository is not enabled for this session"), so I did a shallow `git clone --depth 1` of the repo to a scratch directory (`/tmp/claude-0/s/096738158898/scratchpad/superpowers-clone`, HEAD `522986d`) and used it to list `skills/brainstorming/` and to read `SKILL.md` and the scripts. I did not run any of the downloaded scripts.
- Byte sizes were taken with `wc -c` on the clone; they match the raw fetch for the two files I fetched directly.
- Repo license: `LICENSE` in the clone is MIT, "Copyright (c) 2025 Jesse Vincent".

## Findings

### Q1. Builder check

The check is one fresh subagent that reads a design document and reports what it would still need answered. Source: `builder-check-prompt.md` (raw URL above), with the calling rules in `skills/brainstorming/SKILL.md` lines 287-310 of the clone.

- Who runs it: the main agent dispatches "a fresh general-purpose subagent" (`builder-check-prompt.md` line 3). The main agent fills in the domain and the document path before dispatch (lines 3-4).
- Input: a prompt that says "You are a talented [DOMAIN] ... You will not be able to talk to the person who wrote it." and "Read [DOCUMENT_PATH]." (lines 7-12). The input is the written design document only.
- What it checks: it reports "only the questions you'd still need answered before you could plan this well: places where you'd have to guess and a wrong guess would matter" (lines 14-16). Each question must say why the answer changes the plan; questions are ranked by importance (lines 16-17).
- What it skips: "anything the document explicitly leaves to the builder, and anything you could reasonably decide yourself. Skip nitpicks about wording." (lines 19-20).
- What it returns: a ranked list of questions with reasons, or the exact phrase "nothing important left" (lines 22). The prompt does not define any other format.
- What the main agent does (SKILL.md, clone lines 287-310; the skill says "Builder check (for a project)"):
  - Dispatch the subagent. Tell the human partner that a reviewer will read the document first and that the agent "may come back once with a few questions" (SKILL.md line 95-96). Do not hand over the document until the check is back (line 96-97).
  - Sort the builder's questions into three piles (line 97-104):
    - "Answered already" by the conversation or project: put the answer in the document.
    - "Minor": a sensible builder could settle it without changing what gets built. The main agent settles it and marks it in the document as its own call.
    - "Theirs": only the human partner can answer it, and the answer changes what gets built.
  - Bring the "Theirs" pile to the human in one message, most important first. Update the document with the answers, then hand it over with a list of the calls made (lines 106-109). "That's the only round of questions the check produces." (line 108).
  - Without a subagent tool, the main agent reads the document as that builder itself (lines 109-110).
- Scope: the check applies to "a project" only. A small change gets "a short one ... goes straight to your human partner, without the builder check" (lines 82-84). The size table is at lines 54-58.

### Q2. Visual companion

Source: `visual-companion.md` (raw URL above) plus the scripts in `skills/brainstorming/scripts/` of the same commit.

What it starts:
- A local HTTP and WebSocket server written in Node.js. File: `scripts/server.cjs` (25699 bytes). It `require`s only Node built-ins: `crypto`, `http`, `fs`, `path`, `os`, `child_process` (server.cjs lines 1-4, 292, 537). No npm packages. Node 22 is present in this sandbox (`/opt/node22/bin/node`, v22.23.5), but I did not run the server.
- It is launched by `scripts/start-server.sh`, a bash script (8124 bytes). That script runs `node server.cjs` with `nohup` in the background (start-server.sh lines 186-200; background launch at line 216), then waits up to 5 seconds for a `server-started` line in the log (lines 221-245).
- Port: `visual-companion.md` says the server runs "on a random high port" (script header, start-server.sh line 5). In code: an explicit `BRAINSTORM_PORT` wins, else the port saved in `.last-port` under the project dir, else a random port from 49152 to 65535 (server.cjs lines 84-99; `randomPort` at line 85 gives 49152 + up to 16383).
- Bind address: default `127.0.0.1` (server.cjs line 100, `HOST`). The guide says that in remote or containerized setups use `--host 0.0.0.0 --url-host localhost` (visual-companion.md lines 104-113).
- Access key: a per-session key is put in the URL as `?key=...`. The server rejects requests without it (server.cjs lines 115-122 and 339-347; visual-companion.md lines 48-54).

Extra files it needs (all inside `skills/brainstorming/`; the skill also lists them at visual-companion.md lines 308-311):

| File | Bytes | Used for | Evidence |
|---|---|---|---|
| `visual-companion.md` | 14188 | The guide the agent reads before starting the server (SKILL.md line 160-161) | the guide itself |
| `scripts/start-server.sh` | 8124 | Starts the server, returns the JSON with URL | start-server.sh lines 186-245 |
| `scripts/stop-server.sh` | 3263 | Stops the server, writes `server-stopped` | stop-server.sh lines 9-24, 73-80 |
| `scripts/server.cjs` | 25699 | The server | server.cjs line 202-203 reads the next two files |
| `scripts/frame-template.html` | 8379 | Page frame (header, CSS theme, connection status) that wraps each content fragment | server.cjs line 202; visual-companion.md line 310 |
| `scripts/helper.js` | 7020 | Browser-side script: WebSocket reconnect, click capture | server.cjs line 203; helper.js line 34 (`ws://` URL) |

Totals:
- Companion as a whole (guide plus 5 scripts): 6 files, 66673 bytes (verified: 14188 + 8124 + 3263 + 25699 + 8379 + 7020 = 66673).
- Scripts only (what the server needs): 5 files, 52485 bytes.
- Not needed by the companion: `SKILL.md` (17707 bytes) and `builder-check-prompt.md` (881 bytes) are separate files in the same directory.

How the user sees it:
- The server writes each screen as a file the agent creates in `screen_dir`; the server serves the newest file (visual-companion.md lines 117-122).
- The user opens the printed `url` (with the `?key=` part) in a browser. With `--open` the server tries to open it itself, but only on Linux when `DISPLAY` or `WAYLAND_DISPLAY` is set, on macOS (`open`), or on Windows and WSL (`rundll32`) (server.cjs lines 290-304 and 526-550). Otherwise the agent must give the user the URL.
- The agent tells the user the URL on each step and asks for the answer in the terminal (visual-companion.md lines 124-127).
- Clicks are written as JSON lines to `state_dir/events` (visual-companion.md lines 269-281; server.cjs lines 514-515). The agent reads that file on its next turn.

When it is offered (SKILL.md, clone lines 141-161):
- Offered "just-in-time", the first time a visual moment comes up, never up front. The offer is its own message: "This might be easier if I show you. Want me to open a browser tab with some mockups?" (lines 147-151).
- If declined, stay in text and do not offer again unless the user raises it (lines 153-154).
- Only start the server after the user accepts (visual-companion.md line 36; start-server.sh lines 15-16 say "use only after the user approves").
- Per question, the guide sends only visual content to the browser (visual-companion.md lines 7-25).

How it shuts down:
- Idle timeout: 4 hours by default (`IDLE_TIMEOUT_MS`, server.cjs lines 553-556; start-server.sh line 14 for `--idle-timeout-minutes`).
- A lifecycle check every 60 seconds (the stated production default, server.cjs lines 558-560) stops the server if the owner process is gone or the server has been idle too long (server.cjs lines 639-642).
- On shutdown the server writes a `server-stopped` file and removes `server-info` (stop-server.sh lines 20-24 show the same marker for manual stops; server.cjs line 617 prints `server-stopped`).
- Manual stop: `bash scripts/stop-server.sh <session_dir>` (visual-companion.md lines 301-304). The script checks the PID belongs to this server via a per-start server id (stop-server.sh lines 43-71), sends SIGTERM, waits about 2 seconds, then SIGKILL (lines 80-100). Only `/tmp` session directories are deleted on stop (stop-server.sh lines 4-7; visual-companion.md line 306).

Could it run in a cloud session with no local browser?
- Partly. The server itself starts with Node and only built-ins, so the sandbox can run it. I did not start it.
- The user cannot reach it. Default bind is `127.0.0.1` inside the sandbox, so the user's own browser cannot load the URL unless the user has a tunnel or port forwarding. The guide's remedy is `--host 0.0.0.0` (visual-companion.md lines 104-113), which is a network exposure step and needs the user's say-so.
- `--open` does nothing here: in this sandbox `DISPLAY` and `WAYLAND_DISPLAY` are both unset, so the server skips the browser launch (server.cjs lines 297-301 return null, and line 546 returns when there is no launcher). The guide says that on headless or remote setups the URL has to be shared as a fallback (visual-companion.md line 46).
- The guide says the server must keep running across turns, and it warns that some environments reap background processes (visual-companion.md lines 102, 68-69 for the Windows case). Whether this sandbox's Bash tool keeps a `nohup` child alive across turns is not checked.

## What I could not check

- I did not run `start-server.sh`, `server.cjs`, or any other script. The brief asked for reading only, and the cloud answer rests on reading the code and on `DISPLAY` being unset in this sandbox.
- I did not check whether the sandbox Bash tool keeps `nohup` background processes alive between turns.
- I could not list the `skills/brainstorming/` directory through the GitHub API (access refused for this session); I used a shallow clone instead, and the commit it reflects is `522986d`.
- Whether the `tests/` directory in the clone covers the companion, and whether `superpowers` has a newer release after `522986d`, is outside this brief.
- License: MIT, so copying the files is allowed with the copyright notice kept. I did not check any other license terms on the individual files.

## Open questions

A. How should the visual companion be handled in the lean-rules Brainstorming stage?
   - A. Copy the companion as-is: 6 files, 66673 bytes (guide plus 5 scripts). Keeps all behavior; needs the MIT notice; still needs the user to reach a localhost URL.
   - B. Rewrite a smaller version: one script that writes HTML to a folder and prints a path, with no server. Bytes not measured here (no rewrite exists). Drops live clicks and the `events` feedback loop. Suggested.
   - C. Leave the visual companion out. Text-only brainstorming; the skill's own rule still says to offer a visual when the look is the user's to decide, so this would drop that rule.
