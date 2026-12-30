#!/bin/sh
set -f
L='lean-rules loop:'; R=lean-rules:; md=$1; D=$HOME/.claude/lean-rules-state; st=research; dn=0; un=0; bp=0; fr=0; qs=0
lg(){ mkdir -p "$D" 2>/dev/null; printf '%s %s %s\n' "$(date +%s)" "$md" "$1" 2>/dev/null >>"$D/gate.log"; }
fo(){ lg "$1"; echo "lean-rules loop-gate: $1; the gate is open for this call. See ~/.claude/lean-rules-state/gate.log." >&2; exit 1; }
J=$(cat)
case $J in *'
'*) J=$(printf %s "$J" | tr '\n' ' ');; esac
case $md in pre|prompt|stop|end|start) ;; *) fo "unknown mode";; esac
case $J in *{*) ;; *) fo "not JSON";; esac
ms(){ case $1 in
SRC) M="$L the Manager may not read or edit project source itself. Stage: $st. Spawn $R$sa to do it. Docs, .md files and files outside the project are open. If the user wants it done here, ask if they want the loop off (the lean-rules mode question).";;
WA) M="$L $R$AS cannot start. Stage $st is waiting for the user's approval. Ask the user; they answer 1 or \"approved\".";;
RUN) M="$L $R$AS cannot start. Stage $st comes first: spawn $R$ag.";;
BR) M="$L $R$AS cannot start. Stage brainstorming comes first: brainstorm with the user in chat (lean-rules:brainstorming skill), then save docs/design/YYYY-MM-DD-<topic>-design.md.";;
NL) M="$L only lean-rules agents may do stage work. Spawn $R$sa, not \"$ty\".";;
HLP) M="$L ${R}helper is not used in the loop; only ${R}implementation implements. Stage: $st.";;
ST) M="$L the loop state and its hook script belong to the user. The Manager may not read, write or run them.";;
ADV) M="$L the user approved $st. Stage is now $nx: spawn $R$na.";;
BADV) M="$L the user approved $st. Stage is now $nx: brainstorm with the user in chat (lean-rules:brainstorming skill), then save docs/design/YYYY-MM-DD-<topic>-design.md.";;
FIX) M="$L the user approved the fix after the reviewer's FAIL. Stage is now implementation: spawn ${R}implementation.";;
DONE) M="$L the user approved review. The loop is complete. The next request starts at research.";;
WAIT) M="$L $st awaits the user's approval; this message was not one. Ask again: they answer 1 or \"approved\". Do not start the next stage.";;
ASK) M="$L end this reply with the lean-rules mode question (the last thing you write). Do the user's request now with the default, attended and loop on, until they answer.";;
UNC) M="$L that reply did not say a mode, so it is $mu, loop $ml. Go on with the user's request; if it was meant as an answer, end your reply with the mode question again.";;
SCH) M="$L the mode question is waiting for the user, so Claude may not schedule prompts or wake-ups now. Schedule after the user answers.";;
SET) M="$L mode recorded: $mu, loop $ml. Tell the user this in one line, then go on with their task.";;
PARSE) M="$L this command has an unclosed quote, so the gate cannot check it. Close the quote, or write docs with the Write tool.";;
EXEC) M="$L the Manager may not run project code (scripts, tests, builds, interpreters). Spawn ${R}tester with the full command lines. If the user wants it run here, ask if they want the loop off (the lean-rules mode question).";;
esac; }
den(){ ms $1; printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"%s"}}\n' "$(printf %s "$M" | sed 's/\\/\\\\/g;s/"/\\"/g')"; exit 0; }
say(){ ms $1; printf '%s\n' "$M"; }
ext(){ sc=
for f; do u=$UE; [ $f = prompt ] && u=$LR
sc="$sc
h
s/^(.*[{,][[:space:]]*\"$f\"[[:space:]]*:[[:space:]]*\"(([^\"\\\\]|\\\\.)*)\")?.*\$/\2/
$u
p
g"; done
sed -n -E "$sc" <<E4
$J
E4
}
UE='s/\\\\/\
/g;s/\\"/"/g;s/\\n/ ; /g;s/\\[rt]/ /g;s/\n/\\/g'
LR='y/ABCDEFGHIJKLMNOPQRSTUVWXYZ/abcdefghijklmnopqrstuvwxyz/;s/^([[:space:]]|\\[ntr])*//;s/([[:space:]]|\\[ntr])*$//'
ix(){ case $1 in research) I=1;; brainstorming) I=2;; documentation) I=3;; implementation) I=4;; *) I=5;; esac;}
sg(){ case $sid in ''|*[!A-Za-z0-9_-]*) fo "bad session_id";; esac;F=$D/$sid;NEW=;ok=
[ -d "$D" ] || [ ! -e "$D" ] || fo "state dir is a file"
if [ -f "$F" ];then l=;read -r l <"$F";set -- $l
# optional 5th field: review FAIL rounds (1-3), written only when not 0
case "$#:$2$3$4${5-0}" in [45]:[012][01][01][0-3]) case $1 in research|brainstorming|documentation|implementation|review) st=$1 dn=$2 un=$3 bp=$4 fr=${5-0};ok=1;; esac;; esac
[ "$ok" ] || lg "corrupt state"
else NEW=1;fi
# mode file: 0 not asked, 1 first answer pending, 2 answered, 3 change pending; no file (new or old session) = defaults
qs=;[ -f "$F.m" ] && read -r qs <"$F.m";case $qs in [0-3]) ;; *) qs=0 un=0 bp=0;; esac
ag=$st;[ $st = review ] && ag=reviewer;sa=$ag;[ $st = brainstorming ] && sa=research
case $st in research) nx=brainstorming;; brainstorming) nx=documentation;; documentation) nx=implementation;; *) nx=review;; esac
na=$nx;[ $nx = review ] && na=reviewer;}
wr(){ mkdir -p "$D" 2>/dev/null || fo "no state dir"
f=;[ $fr = 0 ] || f=" $fr"
printf '%s %s %s %s%s\n' "$st" "$dn" "$un" "$bp" "$f" 2>/dev/null >"$F.$$" && mv -f "$F.$$" "$F" 2>/dev/null || fo "state not written"
printf '%s\n' "$qs" 2>/dev/null >"$F.m"
[ "$NEW" ] || return 0
find "$D" -type f -mtime +30 -exec rm -f {} + 2>/dev/null
tail -n 100 "$D/gate.log" 2>/dev/null >"$D/g.$$" && mv -f "$D/g.$$" "$D/gate.log" || rm -f "$D/g.$$";}
rd2(){ { IFS= read -r sid;IFS= read -r v2;} <<E
$(ext session_id $1)
E
}
if [ $md = prompt ];then
rd2 prompt;sg;t=$v2
ch=;A=;t=$(printf %s "$t"|sed "s/’/'/g;s/\\\\u2019/'/g")
case $t in '<'*|*'[subagent hand-back]'*|*'<agent-message'*|*'<task-notification>'*|*'another claude session sent a message'*) qs=-$qs;; esac
if [ $qs = 0 ];then say ASK;ch=1
elif [ $qs = 1 ] || [ $qs = 3 ];then u=;l=
# shortcut: fixed phrase lists, not a grammar; a reply nothing matches keeps the safe default and is reported as unclear
[ ${#t} -lt 300 ] && { n=$(printf %s "$t"|tr -cd 0-9);case $n in 1) u=0 l=0;; 2) u=1 l=0;; 3) u=0 l=1;; 4) u=1 l=1;; *)
case $t in *'not away'*|*"n't be away"*|*"n't away"*|*'not unattended'*|*"n't unattended"*|*'not leaving'*|*"n't leaving"*) u=0;; *unattended*|*away*|*'not here'*|*"n't be here"*|*'leave it'*|*'heading out'*) u=1;; *attended*|*here*|*watching*|*'stay with me'*) u=0;; esac
case $t in *'no loop'*|*'loop off'*|*'without loop'*|*'without the loop'*|*'without a loop'*|*'off the loop'*|*'stop the loop'*|*'skip the loop'*|*'skip loop'*|*'drop the loop'*|*"n't run the loop"*|*"n't want the loop"*|*"n't want a loop"*|*"n't use the loop"*|*'dont run the loop'*|*'dont want the loop'*|*'not the loop'*) l=1;; *loop*) l=0;; esac;; esac;}
k=SET;[ "$u$l" ] || k=UNC
[ $qs = 1 ] && u=${u:-0} l=${l:-0}
un=${u:-$un} bp=${l:-$bp} qs=2 ch=1 A=1;mu=attended;[ $un = 1 ] && mu=unattended;ml=on;[ $bp = 1 ] && ml=off;say $k
fi;qs=${qs#-}
[ "$A$bp" = 0 ] && { q=${t%"${t##*[!.!)]}"}
case $q in 1|'option 1'|approve|approved|approve[!a-z]*|approved[!a-z]*)
if [ $dn != 0 ];then
if [ $dn = 2 ];then say FIX;st=implementation fr=0;elif [ $st = review ];then say DONE;st=research fr=0;elif [ $nx = brainstorming ];then say BADV;st=$nx;else say ADV;st=$nx;fi
dn=0;ch=1;fi;;
*) [ "$t" ] && [ $dn != 0 ] && say WAIT;; esac;}
[ -n "$ch$NEW" ] && wr
exit 0
fi
if [ $md = end ];then
# Stop: the Manager's last message asked the mode question (its full first line, at a line start; bold, quote or indent allowed)
rd2 transcript_path;sg;m=$J
case $J in *'"last_assistant_message"'*) ;; *) [ -f "$v2" ] && m=$(tail -n 40 "$v2"|grep -E '"role": ?"assistant"'|tail -n 1);; esac
printf %s "$m"|grep -Eqi '(":"|": "|\\n)[[:space:]*>#_]*lean-rules mode:[[:space:]*_]*how should this session run' && { case $qs in 0|1) qs=1;; *) qs=3;; esac;wr;}
exit 0
fi
# SessionStart: a new, resumed or cleared session is asked again; defaults until answered
if [ $md = start ];then rd2 source;sg;case $v2 in startup|resume|clear) qs=0 un=0 bp=0;wr;; esac;exit 0;fi
if [ $md = stop ];then
rd2 agent_type;sg;at=${v2#$R}
[ "$at" = "$ag" ] || exit 0
if [ $st != review ];then st=$nx dn=0
# the last FINAL: line decides
else case ${J##*FINAL: } in FAIL*) if [ $fr -lt 3 ];then fr=$((fr+1)) st=implementation dn=0;else dn=2;fi;; *) dn=1;[ $un = 1 ] && st=research dn=0 fr=0;; esac;fi
wr;exit 0
fi
nr(){ p=$1
while :;do case $p in *\\*) p=${p%%\\*}/${p#*\\};; *) break;; esac;done
case $p in /*|[A-Za-z]:*) ;; *) [ "$2" ] || fo "no cwd";p=$2/$p;; esac
IFS=/;set -- $p;unset IFS;o=
for a;do case $a in ''|.) ;; ..) o=${o%/*};; *) o=$o/$a;; esac;done
case $o in /?:*) o=${o#/};; /?|/?/*) z=${o#/};o=${z%%/*}:${z#?};; esac;NP=$o;}
lc(){ printf %s "$1"|tr A-Z a-z;}
is(){ nr "$1" "$Q";[ "$EX" ] && [ ! -e "$NP" ] && return 1
k=$RT;case $NP in "$k"|"$k"/*) ;; *) NP=$(lc "$NP");k=$(lc "$RT");case $NP in "$k"|"$k"/*) ;; *) return 1;; esac;; esac
r=${NP#"$k"};r=${r#/};[ "$r" ] && {
case /$r/ in */[Dd][Oo][Cc][Ss]/*|/.[Cc][Ll][Aa][Uu][Dd][Ee]/*|/.[Gg][Ii][Tt]/*) return 1;; esac
[ "$2" ] || case $r in *.[Mm][Dd]) return 1;; esac;}
return 0;}
wt(){ EX=;is "$1" && H=1;}
rc(){ a=$1;case $a in *[*?[]*) case $a in *.[Mm][Dd]) ;; */*) a=${a%/*};; *) a=.;; esac;; esac;EX=1;is "$a" && H=1;}
gc(){ shift;while :;do case $1 in -C|-c|--git-dir|--work-tree|--namespace) [ $# -gt 1 ] || break;shift 2;; -*) shift;; *) break;; esac;done
case $1 in show|grep|blame|cat-file) H=1;;
diff) H=1;for a;do case $a in --stat|--name-only|--name-status|--shortstat|--numstat|--check|--quiet|--exit-code) H=;; esac;done;;
log) for a;do case $a in -p|--patch|-u|--cc|-L*) H=1;; esac;done;; esac;}
RD=' cat bat head tail less more nl tac od xxd hexdump strings sed awk gawk grep egrep fgrep rg ag ack find fd diff cmp patch ed ex vi vim nvim nano emacs code type gc get-content select-string sls '
RS=' python python3 py node npm npx pnpm yarn pytest dotnet bash sh zsh pwsh powershell cmd make cargo go unity Unity iex invoke-expression start-process RUNX '
WR=' tee cp mv install touch truncate sponge copy-item move-item '
bs(){ BM=$1;H=;Q=$NC
[ "$SG" ] || { [ $tn = PowerShell ] && { cm=$(printf %s "$cm" | tr A-Z a-z);pw=1;}
c0=$cm
case $cm in *[\"\']*) o=$(printf %s "$cm"|awk -v p=$pw 'BEGIN{S=";|&(){}`"}{t=$0;n=1
for(i=1;i<=length(t);i++){c=substr(t,i,1);m=y[n]
if(m!="S"&&!p&&c=="\\"){o=o c;i++;c=substr(t,i,1);if(index(S,c))c="\001"}
else if(m=="S"){if(c=="\047")n--}
else if(m=="D"){if(c=="\"")n--;else if(c=="$"&&substr(t,i+1,1)=="("){y[++n]="$";d[n]=0;o=o c;i++;c="("}else if(c=="`")y[++n]="`"}
else if(c=="\047")y[++n]="S"
else if(c=="\"")y[++n]="D"
else if(c=="`"){if(m=="`")n--;else y[++n]="`"}
else if(m=="$"){if(c=="(")d[n]++;else if(c==")")d[n]-->0||n--}
if(m~/[SD]/&&y[n]==m&&index(S"<>",c))c="\001"
o=o c}
if(n>1)exit 3;print o}');case $? in 0) cm=$o;; 3) PD=1;; esac;; esac
W='[[:space:]]';X='[^[:space:]]'
T="([A-Za-z_]+=$X*|if|then|do|else|elif|while|until|!|(sudo|env|exec|eval|command|builtin|nohup|nice|time|stdbuf|xargs)( +-$X*)*|timeout +$X+|(sh|bash|zsh) +-l?c)"
SG=$(sed -E -e 's/&>>/ >> /g;s/&>/ > /g;s/>\|/ > /g;s/[0-9]*>&[0-9-]*//g;s/<&[0-9-]*//g;s/[;|&(){}`]/\
/g' -e "s#(^|\n)$W*([\"']|$T$W+)*#\1#g;s#(^|\n)[^[:space:]/\\~\$:<>=]+[/\\]#\1RUNX RUNX #g;s#(^|\n)$W*$X*[/\\]#\1#g;s#(^|\n)($X*)\.exe#\1\2#g" <<E3
$cm
E3
);}
[ $BM$PD = R1 ] && den PARSE
while IFS= read -r s;do
if [ $BM = S ];then case $s in git|git\ *) ;; *lean-rules-state*|*loop-g*) H=1;; *.claude*) case $s in *.claude/*) NG=1;; esac;case $s in *lean-rules-s*) H=1;; *) for w in $s;do while :;do case $w in *\\*) w=${w%%\\*}/${w#*\\};; *) break;; esac;done
y=${w#*.claude/};x=${y%%/*};case $w:$x in *.claude/*:*[*?[$]*) [ "$x" != "$y" ] && H=1;; esac;done;; esac;; esac;continue;fi
set -- $s;[ $# -gt 0 ] || continue
qn=$#;for a;do case $a in \'?*\'|\"?*\") a=${a#?};a=${a%?};; *\"|*\') a=${a%?};; esac; set -- "$@" "$a"; done; shift $qn
case $1 in cd|pushd|push-location|sl|set-location) nr "$2" "$Q";[ -d "$NP" ] && Q=$NP;continue;; git) gc "$@";; esac
m=;case $RD in *" $1 "*) m=R;; esac;case $WR in *" $1 "*) m=W;; esac;case $1 in set-content|sc|add-content|out-file|new-item) m=P;; esac
rd=;pn=;pt=;pf=;f=$1;shift
case $RS in *" $f "*) v=$#;for a;do case $a in --version|-V|-v|--help|-h|version) ;; *) v=;; esac;done;[ "${v#0}" ] || XC=1;; esac
for a;do
if [ "$rd" ];then rd=;wt "$a";continue;fi
case $a in *\>*) y=${a#*>};y=${y#>};if [ "$y" ];then wt "$y";else rd=1;fi;continue;; esac
[ "$pn" ] && { pt=$a;pn=;continue;}
case $a in -*) [ "$m" = P ] && case $a in -path|-filepath|-literalpath) pn=1;; esac;continue;; esac
case $m in R) rc "$a";; W) wt "$a";; P) [ "$pf" ] || pf=$a;; esac
done
[ "$m" = P ] && [ "${pt:-$pf}" ] && wt "${pt:-$pf}"
done <<E2
$SG
E2
[ $BM = S ] && case $c0 in *.claude/*\{*) c2=${c0#"${c0%%[![:space:]]*}"};case $c2 in git|git\ *) [ "$NG" ] && H=1;; *) H=1;; esac;; esac;}
SUB=;PC=
case $J in *'"agent_id"'*) printf %s "$J" | grep -Eq '[{,][[:space:]]*"agent_id"[[:space:]]*:[[:space:]]*"[^"]' && SUB=1;; esac
case $J in *lean-rules-state*|*loop-g*|*.claude*) PC=1;; esac
[ "$SUB" ] && [ -z "$PC" ] && exit 0
{ IFS= read -r sid;IFS= read -r CW;IFS= read -r tn;IFS= read -r fp;IFS= read -r np;IFS= read -r pa;IFS= read -r cm;IFS= read -r sty;} <<E
$(ext session_id cwd tool_name file_path notebook_path path command subagent_type)
E
if [ "$PC" ];then
for x in "$fp" "$np" "$pa";do [ "$x" ] || continue;nr "$x" "$CW";case /$NP in */lean-rules-state|*/lean-rules-state/*|*loop-gate.sh) den ST;; esac;done
case $tn in Bash|PowerShell) [ "$cm" ] && { bs S;[ "$H" ] && den ST;};; esac
fi
[ "$SUB" ] && exit 0
case $tn in Read|Grep|Glob|Edit|Write|NotebookEdit|Bash|PowerShell|Agent) ;; CronCreate|ScheduleWakeup|*send_later|*create_trigger|*fire_trigger|*update_trigger) sg;[ $qs = 2 ] || den SCH;exit 0;; '') fo "no tool_name";; *) exit 0;; esac
sg
[ $bp = 1 ] && exit 0
case $tn in
Agent)
AS=${sty#$R}
case $AS in research|documentation|implementation|reviewer|helper|tester) ;; *) ty=$(printf %.40s "${sty:-(none)}");den NL;; esac
[ $AS = helper ] && den HLP
[ $AS = tester ] && exit 0
[ $dn = 2 ] && [ $AS != research ] && den WA
case $AS:$st in reviewer:implementation|reviewer:brainstorming|research:brainstorming) exit 0;; esac
ix $st;c=$I;ix $AS
if [ $I -gt $c ];then [ $dn != 0 ] && den WA;[ $st = brainstorming ] && den BR;den RUN
elif [ $I = $c ];then [ $dn != 0 ] && { dn=0;wr;}
else st=$AS dn=0;[ $AS = research ] && fr=0;wr;fi
exit 0;;
esac
nr "$CW" "";NC=$NP;RT=$NC;d=$NC
while :;do [ -e "$d/.git" ] && { RT=$d;break;};case $d in */*) d=${d%/*};; *) break;; esac;[ "$d" ] || break;done
DF=;EX=;Q=$NC
case $tn in
Read|Edit|Write) pc=$fp;;
NotebookEdit) pc=$np;;
Grep|Glob) pc=${pa:-$CW};DF=1;;
*) [ "$cm" ] || fo "no command";bs R;[ "$H" ] && den SRC;[ "$XC" ] && den EXEC;exit 0;;
esac
[ "$pc" ] || fo "no path"
# the Manager's save of docs/design/<name>-design.md (project root) ends brainstorming
[ $st$dn = brainstorming0 ] && case $tn in Write|Edit) nr "$pc" "$NC";x=$(lc "$NP");k=$(lc "$RT");case $x in "$k"/docs/design/?*-design.md) case ${x#"$k"/docs/design/} in */*) ;; *) dn=1;[ $un = 1 ] && st=documentation dn=0;wr;; esac;; esac;; esac
is "$pc" $DF && den SRC
exit 0
