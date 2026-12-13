#!/bin/sh
# Prints the ON or OFF message when the prompt holds "unattended on" or "unattended off"; loop-gate.sh keeps the state per session.
i=$(cat | tr '\n' ' ' | tr '[:upper:]' '[:lower:]')
p=$(printf %s "$i" | sed -n -E 's/.*"prompt"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p')
case $p in
*'unattended off'|*'unattended off'[!a-z]*) cat <<'E'
lean-rules: unattended mode is OFF for this session. The two approval stops are back: the user approves the design and the end of the loop.
E
;;
*'unattended on'|*'unattended on'[!a-z]*) cat <<'E'
lean-rules: unattended mode is ON for this session, until the user types "unattended off". The two approval stops (the design and the end of the loop) are skipped. Brainstorming runs with no questions to the user. Every decision made without the user is logged in docs/decisions-log.md with "Mode: unattended". Each goal ends with a plain summary of the work and of every decision made without the user. Claude Code permission prompts and the git-guard still apply.
E
;;
esac
