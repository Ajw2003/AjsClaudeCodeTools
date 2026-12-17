#!/bin/sh
# Prints the ON message when the prompt starts or ends with "run unattended".
unwrap(){
case $i in *'<wake'*) ;; *) return 0;; esac
printf %s "$i"|grep -Eq '[{,][[:space:]]*"prompt"[[:space:]]*:[[:space:]]*"([[:space:]]|\\n|\\t|\\r)*<wake([[:space:]>]|\\[ntr])'||return 0
q=$(printf %s "$i"|tr '<' '\n'|grep '^message[[:space:]]'|grep '^[^>]*[[:space:]]trigger=\\"true\\"'|grep '^[^>]*[[:space:]]from=\\"human\\"'|grep '^[^>]*[[:space:]]trust=\\"principal\\"')
b='<wake>'
case $i in *'reason=\"external-event\"'*) ;; *) [ "$(printf '%s\n' "$q"|grep -c '>')" = 1 ]&&case $i in *"<$q</message>"*) b=${q#*>};; esac;; esac
i="{\"prompt\":\"$b\"}";}
i=$(cat | tr '\n' ' ' | tr '[:upper:]' '[:lower:]')
unwrap
w='([[:space:]]|\\n|\\t|\\r)*'
printf %s "$i" | grep -Eq '"prompt"[[:space:]]*:[[:space:]]*"'"$w"'run unattended|run unattended[.!]*'"$w"'"[[:space:]]*[,}]' || exit 0
cat <<'E'
lean-rules: unattended mode is ON for this prompt's goal, because the prompt starts or ends with "run unattended". The three approval stops are skipped. Every design decision is made without asking the user and is logged in docs/decisions-log.md with "Mode: unattended". Work continues until the goal is done. The run ends with a plain summary of the work and of every decision made without the user. Claude Code permission prompts and the git-guard still apply.
E
