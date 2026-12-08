#!/bin/sh
# Prints the ON message when the prompt starts or ends with "run unattended".
i=$(cat | tr '\n' ' ' | tr '[:upper:]' '[:lower:]')
w='([[:space:]]|\\n|\\t|\\r)*'
printf %s "$i" | grep -Eq '"prompt"[[:space:]]*:[[:space:]]*"'"$w"'run unattended|run unattended[.!]*'"$w"'"[[:space:]]*[,}]' || exit 0
cat <<'E'
lean-rules: unattended mode is ON for this prompt's goal, because the prompt starts or ends with "run unattended". The three approval stops are skipped. Every design decision is made without asking the user and is logged in docs/decisions-log.md with "Mode: unattended". Work continues until the goal is done. The run ends with a plain summary of the work and of every decision made without the user. Claude Code permission prompts and the git-guard still apply.
E
