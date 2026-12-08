#!/bin/sh
# At reply end: remind Claude to update docs/handoff.md if files changed since.
J=$(cat | tr '\n' ' ')
printf %s "$J" | grep -Eq '"stop_hook_active"[[:space:]]*:[[:space:]]*true' && exit 0
q=$(printf %s "$J" | sed -nE 's/.*[{,][[:space:]]*"cwd"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p' | sed 's/\\\\/\\/g')
cd "$q" 2>/dev/null || exit 0
t=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0
cd "$t" || exit 0
H=docs/handoff.md
n=; o=
L=$( { git ls-files -m -o --exclude-standard; git diff --cached --name-only; } 2>/dev/null | sort -u)
while IFS= read -r p; do
  [ "$p" = "$H" ] && continue
  [ -e "$p" ] || continue
  n=1
  [ -f "$H" ] && [ "$p" -nt "$H" ] && { o=1; break; }
done <<EOF2
$L
EOF2
if [ ! -f "$H" ]; then
  [ -n "$n" ] || exit 0
  m='lean-rules: this project has changed files but no docs/handoff.md. Create it now, using the sections in the lean-rules:living-docs skill, so another session or account can resume.'
else
  if [ -z "$o" ] && git diff --quiet HEAD -- "$H" 2>/dev/null; then
    l=$(git log -1 --format=%H -- "$H" 2>/dev/null)
    [ -n "$l" ] && [ "$(git rev-list --count "$l"..HEAD 2>/dev/null)" -gt 0 ] && o=1
  fi
  [ -n "$o" ] || exit 0
  m='lean-rules: files changed since docs/handoff.md was last updated. Update docs/handoff.md now, using the sections in the lean-rules:living-docs skill, so another session or account can resume. If nothing worth handing over changed, update only its Last updated line.'
fi
printf '{"hookSpecificOutput":{"hookEventName":"Stop","additionalContext":"%s"}}\n' "$m"
