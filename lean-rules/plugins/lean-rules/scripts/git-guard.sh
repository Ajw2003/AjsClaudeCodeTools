#!/bin/sh
set -f
J=$(cat | tr '\n' ' ')
S=$(printf '\1')
fld(){ printf %s "$J" | sed -E -e 's/^.*[{,][[:space:]]*"'"$1"'"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*$/\1/' -e tx -e 's/.*//' -e :x -e 's/\\\\/'"$S"'/g;s/\\"/"/g;s/\\n/ ; /g;s/\\[rt]/ /g;s/'"$S"'/\\/g'; }
C=$(fld command); Q=$(fld cwd); M=$(fld permission_mode); N=$(fld tool_name)
ASK= DENY= PS=
[ "$N" = PowerShell ] && PS=1
ask(){
case $1 in
PUSH) m="can overwrite or delete commits or branches on the remote. They may not be recoverable.";;
BRANCH) m="deletes or force-moves a branch. Commits only on that branch can be lost.";;
TAG) m="deletes or moves a tag.";;
REWRITE) m="rewrites git history. Work can be lost.";;
DISCARD) m="throws away changes that are not committed. They cannot be got back.";;
DISCARD-FIND) m="deletes every file find matches, which the guard cannot check.";;
DELETE) m="deletes $2, which $3. It cannot be got back.";;
DELETE-UNKNOWN) m="deletes files named by a pattern or variable, which the guard cannot check.";;
CD-UNKNOWN) m="comes after a folder change the guard cannot follow, so it cannot check it.";;
DELETE-MANY) m="deletes more than 20 items, too many to check.";;
OVERWRITE) m="overwrites $2, which $3. The old content cannot be got back.";;
OVERWRITE-UNKNOWN) m="writes over files named by a pattern or variable, which the guard cannot check.";;
esac
[ -n "$ASK" ] || ASK="lean-rules git-guard: \"$c\" $m Allow only if you asked for exactly this."
}
cl(){ case $1 in --*) return 1;; -[A-Za-z][A-Za-z]*) case $1 in *[$2]*) return 0;; esac;; esac; return 1; }
tchk(){
case $2 in /dev/null|/dev/stdout|/dev/stderr|/dev/tty|nul|'$null'|'') return;; esac
case $2 in *[']*?[{}~%$`'\"\']*) ask "$1-UNKNOWN"; return;; esac
case $2 in /*|[A-Za-z]:*) tp=$2;; *) [ -n "$UNK" ] && { ask CD-UNKNOWN; return; }; tp=$3/$2;; esac
[ -e "$tp" ] || [ -L "$tp" ] || return
if [ -d "$tp" ]; then td=$tp; tf=.; else td=${tp%/*}; tf=${tp##*/}; fi
git -C "$td" rev-parse --is-inside-work-tree >/dev/null 2>&1 || { ask "$1" "$2" 'is not in a git repository'; return; }
[ -n "$(git -C "$td" ls-files -- "$tf")" ] || { ask "$1" "$2" 'has never been committed'; return; }
[ -z "$(git -C "$td" status --porcelain --ignored --untracked-files=all -- "$tf")" ] || ask "$1" "$2" 'has changes that are not committed'
}
del(){
B=$1; shift 2; dn=0; dd=; dl=
for a; do
if [ -z "$dd" ]; then case $a in --) dd=1; continue;; -*) continue;; esac; fi
dn=$((dn+1)); dl="$dl $a"
done
[ $dn -gt 20 ] && { ask DELETE-MANY; return; }
for a in $dl; do tchk DELETE "$a" "$B"; done
}
mvcp(){
shift; ws=; tg=; sk=
for a; do
if [ -n "$sk" ]; then tg=$a; sk=; continue; fi
case $a in
-t|--target-directory|-destination) sk=1;;
--target-directory=*) tg=${a#*=};;
-n|--no-clobber|--update=none) return;;
-*) cl "$a" n && return;;
*) ws="$ws $a";;
esac
done
set -- $ws; di=$#; [ -n "$PS" ] && di=2
if [ -n "$tg" ]; then ds=$tg; di=0; else [ $# -ge 2 ] || return; i=0; for a; do i=$((i+1)); [ $i = $di ] && ds=$a; done; fi
ds=${ds%/}; i=0
case $ds in /*|[A-Za-z]:*) pd=$ds;; *) pd=$Q/$ds;; esac
for a; do
i=$((i+1)); [ $i = $di ] && continue
if [ -d "$pd" ]; then tchk OVERWRITE "$ds/${a##*/}" "$Q"; else tchk OVERWRITE "$ds" "$Q"; fi
done
}
gitchk(){
shift; G=$Q
while :; do case $1 in
-C) [ $# -ge 2 ] || break; case $2 in /*|[A-Za-z]:*) G=$2;; *) G=$Q/$2;; esac; shift 2;;
-c|--git-dir|--work-tree|--namespace) [ $# -ge 2 ] || break; shift 2;;
-*) shift;;
*) break;; esac; done
sub=$1; [ $# -gt 0 ] && shift
k=; st=; ot=; rm_=; ff=
case $sub in rebase|filter-branch|filter-repo|replace|prune) k=REWRITE;; clean) k=DISCARD;; esac
for a; do
case $sub:$a in
push:-f|push:--force*|push:--mirror|push:--delete|push:-d|push:--prune|push:+*|push:[:]*) k=PUSH;;
branch:-[dDfM]|branch:--delete|branch:--force) k=BRANCH;;
tag:-[df]|tag:--delete|tag:--force) k=TAG;;
reset:--hard|commit:--amend|reflog:expire|reflog:delete|gc:--prune*|update-ref:-d|update-ref:--stdin) k=REWRITE;;
rebase:--abort|rebase:--quit|rebase:--continue|rebase:--skip|rebase:--edit-todo|rebase:--show-current-patch|clean:-n|clean:--dry-run) k=;;
checkout:-f|checkout:--force|checkout:--|checkout:.|switch:-f|switch:--force|switch:--discard-changes|switch:-C|switch:--force-create|stash:drop|stash:clear) k=DISCARD;;
checkout:[!-]*) case $a in /*) tp=$a;; *) tp=$G/$a;; esac; [ -e "$tp" ] && k=DISCARD;;
restore:--staged|restore:-S) st=1;;
restore:-*) ot=1;;
worktree:remove) rm_=1;;
worktree:-f|worktree:--force|rm:-f|rm:--force) ff=1;;
esac
case $sub in push) cl "$a" fd && k=PUSH;; branch) cl "$a" dDfM && k=BRANCH;; tag) cl "$a" df && k=TAG;; clean) cl "$a" n && k=;; rm) cl "$a" f && ff=1;; esac
done
case $sub in restore) { [ -n "$st" ] && [ -z "$ot" ]; } || k=DISCARD;; worktree) [ -n "$rm_" ] && [ -n "$ff" ] && k=DISCARD;; rm) [ -n "$ff" ] && del "$G" x "$@";; esac
[ -n "$k" ] && ask $k
case $sub in commit|merge|cherry-pick|revert|am)
[ -n "$UNK" ] && ask CD-UNKNOWN
sk=; for a; do case $a in --abort|--quit) sk=1;; esac; done
[ -z "$sk" ] && [ "$(git -C "$G" symbolic-ref --short -q HEAD 2>/dev/null)" = main ] && DENY='lean-rules git-guard: committing on the main branch is blocked, with no override. Make a branch first (git switch -c <name>) and commit there.';;
esac
}
nz(){
for nn in 1 2 3 4 5; do
o=$s
s=${s#"${s%%[![:space:]]*}"}; s=${s%"${s##*[![:space:]]}"}
case $s in \'*) s=${s#?}; case $s in *\') s=${s%?};; esac;; \"*) s=${s#?}; case $s in *\") s=${s%?};; esac;; esac
fw=${s%% *}; rs=${s#"$fw"}
case $fw in
[A-Za-z_]*=*|if|then|do|else|elif|while|until|!) s=${rs# };;
sudo|env|exec|eval|command|builtin|nohup|nice|time|stdbuf|xargs)
s=${rs# }; while :; do case $s in -*) fw=${s%% *}; s=${s#"$fw"}; s=${s# };; *) break;; esac; done;;
timeout) s=${rs# }; fw=${s%% *}; s=${s#"$fw"}; s=${s# };;
esac
case $s in "sh -c "*|"bash -c "*|"zsh -c "*|"sh -lc "*|"bash -lc "*) s=${s#* }; s=${s#* };; esac
[ "$s" = "$o" ] && break
done
fw=${s%% *}; rs=${s#"$fw"}; fw=${fw##*[/\\]}; s=${fw%.exe}$rs
[ -n "$PS" ] && s=$(printf %s "$s" | tr '[:upper:]' '[:lower:]')
}
[ -n "$C" ] || ASK='lean-rules git-guard: could not read this command, so it asks to be safe.'
SEGS=$(printf %s "$C" | sed -E -e 's/&>>/ >> /g' -e 's/&>/ > /g' -e 's/>\|/ > /g' -e 's/[0-9]*>&[0-9-]*//g' -e 's/<&[0-9-]*//g' | tr ';|&(){}`' '\n\n\n\n\n\n\n\n')
while IFS= read -r s; do
s=${s#"${s%%[![:space:]]*}"}; [ -n "$s" ] || continue
c=$s; [ ${#c} -gt 80 ] && c="$(printf %.80s "$c")..."
nz
set -- $s; [ $# -gt 0 ] || continue
qn=$#; for a; do case $a in \'?*\'|\"?*\") a=${a#?}; a=${a%?};; *\"|*\') a=${a%?};; esac; set -- "$@" "$a"; done; shift $qn
case $1 in
cd|pushd|push-location|sl|set-location) case $C in *'('*|*'|'*|*'`'*|*then*|*else*|*' do '*|*';do '*) UNK=1;; esac
case $2 in /*|[A-Za-z]:*) [ -d "$2" ] && Q=$2 || UNK=1;; ''|-*) UNK=1;; *) [ -d "$Q/$2" ] && Q=$Q/$2 || UNK=1;; esac;;
popd|pop-location) UNK=1;;
git) gitchk "$@";;
find) x=; for a; do [ "$a" = -delete ] && ask DISCARD-FIND; [ -n "$x" ] && case $a in rm|unlink|shred) ask DISCARD-FIND;; esac
case $a in -exec|-execdir|-ok|-okdir) x=1;; *) x=;; esac; done;;
rm|unlink|shred) shift; del "$Q" x "$@";;
tee) ta=; for a; do case $a in -a|--append) ta=1;; esac; cl "$a" a && ta=1; done
[ -n "$ta" ] || for a in "$@"; do case $a in tee|-*) ;; *) tchk OVERWRITE "$a" "$Q";; esac; done;;
mv|cp) mvcp "$@";;
esac
if [ -n "$PS" ]; then
case $1 in remove-item|ri|del|erase|rd|rmdir) shift; del "$Q" x "$@";; move-item|mi|move|copy-item|cpi|copy) mvcp "$@";; esac
pa=; af=; nx=; fo=; tg=
for a; do
if [ -n "$nx" ]; then tg=$a; nx=; continue; fi
case $a in -append|-noclobber) pa=1;; set-content|sc|out-file) af=1;; -path|-filepath|-literalpath) nx=1;;
-*) ;; *) [ -n "$af" ] && [ -z "$fo" ] && fo=$a;; esac
done
[ -n "$af" ] && [ -z "$pa" ] && { [ -n "$tg" ] || tg=$fo; [ -n "$tg" ] && tchk OVERWRITE "$tg" "$Q"; }
fi
rd=; for a; do
if [ -n "$rd" ]; then rd=; tchk OVERWRITE "$a" "$Q"; continue; fi
case $a in *\>*) y=${a#*>}; case $y in \>*) ;; '') rd=1;; *) tchk OVERWRITE "$y" "$Q";; esac;; esac
done
done <<EOF2
$SEGS
EOF2
out(){ printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"%s","permissionDecisionReason":"%s"}}\n' "$1" "$(printf %s "$2" | sed 's/\\/\\\\/g;s/"/\\"/g')"; }
if [ -n "$DENY" ]; then out deny "$DENY"
elif [ -n "$ASK" ]; then case $M in bypassPermissions|dontAsk) out deny "$ASK"' This permission mode cannot show a confirmation, so the command is blocked. Ask the user in chat. If they agree, they run it themselves or switch to a mode that asks.';; *) out ask "$ASK";; esac
fi
exit 0
