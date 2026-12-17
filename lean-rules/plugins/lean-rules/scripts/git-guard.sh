#!/bin/sh
set -f
J=$(cat | tr '\n' ' ')
S=$(printf '\1')
fld(){ printf %s "$J" | sed -E -e 's/^.*[{,][[:space:]]*"'"$1"'"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*$/\1/' -e tx -e 's/.*//' -e :x -e 's/\\\\/'"$S"'/g;s/\\"/"/g;s/\\n/ ; /g;s/\\[rt]/ /g;s/'"$S"'/\\/g'; }
C=$(fld command); Q=$(fld cwd); N=$(fld tool_name)
ASK= DENY= PS=
[ "$N" = PowerShell ] && PS=1
ask(){
case $1 in
PUSH) m="can overwrite or delete commits or branches on the remote. They may not be recoverable."; w="Push to a new branch name instead (git push -u origin <new-name>), with no force or delete.";;
BRANCH) m="deletes or force-moves a branch. Commits only on that branch can be lost."; w="Leave the branch as it is. For new work make a new branch (git switch -c <name>).";;
TAG) m="deletes or moves a tag."; w="Leave the tag as it is. Make a new tag with a new name.";;
REWRITE) m="rewrites git history. Work can be lost."; w="Add a new commit instead (a normal git commit, or git revert <commit>), so history stays as it is.";;
DISCARD) m="throws away changes that are not committed. They cannot be got back."; w="Save the changes first (git stash push -u, or commit them on a branch), so they can be got back. Then run git stash, git switch or git restore --staged instead.";;
DISCARD-FIND) m="deletes every file find matches, which the guard cannot check."; w="Run find without -delete or -exec to list the files, then move them into a backup folder by name.";;
DELETE) m="deletes $2, which $3. It cannot be got back."; w="Commit it first, or move it into a backup folder instead of deleting it (mv $2 <scratchpad>/trash/).";;
DELETE-UNKNOWN) m="deletes files named by a pattern or variable, which the guard cannot check."; w="Name each file in full, with no wildcard, variable, quote or ~; or move the files into a backup folder instead.";;
CD-UNKNOWN) m="comes after a folder change the guard cannot follow, so it cannot check it."; w="Drop the cd and use full absolute paths, or run the cd alone as a plain command (cd /full/path) and this command after it.";;
DELETE-MANY) m="deletes more than 20 items, too many to check."; w="Move the folder into a backup folder instead, or delete at most 20 named paths per command.";;
OVERWRITE) m="overwrites $2, which $3. The old content cannot be got back."; w="Write to a new file name instead, or commit it first, or use the Write or Edit tool, which Claude Code can undo.";;
CBRANCH) m="names a branch claude/..., which credits Claude."; w="Use another prefix, such as agent/<name>.";;
CREDIT) m="credits Claude. Only the git user who commits is credited."; w="Remove the Co-Authored-By Claude trailer, the Generated with Claude Code line and any Claude session link, then run it again.";;
OVERWRITE-UNKNOWN) m="writes over files named by a pattern or variable, which the guard cannot check."; w="Name the file in full, or use the Write or Edit tool.";;
esac
[ -n "$ASK" ] || ASK="lean-rules git-guard: \"$c\" $m Blocked, so the user is not asked to judge it. Do it another way: $w"
}
cl(){ case $1 in --*) return 1;; -[A-Za-z][A-Za-z]*) case $1 in *[$2]*) return 0;; esac;; esac; return 1; }
tchk(){
case $2 in /dev/null|/dev/stdout|/dev/stderr|/dev/tty|nul|'$null'|''|*/claude*/scratchpad/*) return;; esac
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
k=; st=; ot=; rm_=; ff=; cr=; cb=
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
switch:-c|switch:-C|switch:--create|switch:--force-create|checkout:-[bB]|worktree:-[bB]|push:*|branch:[!-]*|branch:-[mMcC]|branch:--move|branch:--copy) cr=1;;
branch:-l|branch:--list|branch:-a|branch:--all|branch:-r|branch:--remotes) cb=1;;
esac
case $sub in push) cl "$a" fd && k=PUSH;; branch) cl "$a" dDfM && k=BRANCH;; tag) cl "$a" df && k=TAG;; clean) cl "$a" n && k=;; rm) cl "$a" f && ff=1;; esac
done
case $sub in restore) { [ -n "$st" ] && [ -z "$ot" ]; } || k=DISCARD;; worktree) [ -n "$rm_" ] && [ -n "$ff" ] && k=DISCARD;; rm) [ -n "$ff" ] && del "$G" x "$@";; esac
# A new or pushed branch named claude/... credits Claude.
[ -n "$cr" ] && [ -z "$cb" ] && for a; do case $a in claude/*|*:claude/*|*/heads/claude/*) ask CBRANCH;; esac; done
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
[ -n "$C" ] || ASK='lean-rules git-guard: could not read this command, so it is blocked. Do it another way: write the steps into a script file with the Write tool, then run that file.'
# Checked on the whole command, before heredoc bodies are dropped. shortcut: a message read from a file (git commit -F) is not checked; read the file if that matters.
case $C in *git*commit*|*gh\ *) printf %s "$C" | grep -Eiq 'co-authored-by:[^;]*(claude|anthropic)|noreply@anthropic\.com|generated (with|by) \[?claude|claude\.ai/code/session_' && { c=$(printf %.80s "$C"); ask CREDIT; };; esac
# A heredoc body is data, not commands, unless a shell reads it.
case $C in *'<<'*) C=$(printf %s "$C" | awk '{n=split($0,L," ; "); o=""; h=""
for(i=1;i<=n;i++){x=L[i]; if(h!=""){t=x; if(tb) sub(/^[ \t]+/,"",t); sub(/[ \t]+$/,"",t); if(t==h) h=""; continue}
o=o x " ; "; l=x; gsub(/<<</,"",l)
if(l !~ /(^|[^A-Za-z0-9_.-])(sh|bash|zsh|dash|ksh|source|eval)([ \t]|$)/ && match(l,/<<-?[ \t]*[\047"]?[A-Za-z_][A-Za-z0-9_]*/)){w=substr(l,RSTART,RLENGTH); tb=(w ~ /^<<-/); sub(/^<<-?[ \t]*[\047"]?/,"",w); h=w}}
printf "%s", o}');; esac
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
# Never ask: the user cannot judge a long command, so block and say how to do it safely.
if [ -n "$DENY" ]; then out deny "$DENY"; elif [ -n "$ASK" ]; then out deny "$ASK"; fi
exit 0
