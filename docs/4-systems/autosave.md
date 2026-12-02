# Autosave

Autosave saves uncommitted work so a killed session does not lose it. Issue #652 (children #653, #654, #655) changed when it runs; the checks are in `scripts/checks/delegation.py`.

Local trade-off: unattended overnight runs on a PC no longer autosave unless `HOUSE_RULES_AUTOSAVE=on` is set.

## When it runs (built, #652)

- **Default:** on only when `CLAUDE_CODE_REMOTE=true`, because cloud work is lost when the container ends. On a local machine it is off unless `HOUSE_RULES_AUTOSAVE=on` (or `autosave on`). An explicit value always wins.
- **Quiet window:** a mid-turn save is skipped while the newest commit is under `AUTOSAVE_QUIET_MINUTES` (5) old. The save's own `wip: autosave` commit counts, so saves land at most every 5 minutes.
- **End of turn:** the `Stop` and `StopFailure` save ignores the quiet window, because it is the last chance before the container is reclaimed.
- **Subagents:** off locally too. The commit gate, the worktree sweep and the subagent snapshot all follow `_autosave_enabled`.

Decided by aj on 2026-11-30 (page `docs/plans/2026-11-30-autosave-cloud-only/proposal.html`, choices 1A and 2A).

## Where

`house_rules/delegation.py`: `_autosave_enabled`, `_committed_recently`, `_cloud_autosave`, `event_autosave`, `event_autosave_final`.
