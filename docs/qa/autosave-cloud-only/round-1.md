# Round 1
C1: PASS - local default (no CLAUDE_CODE_REMOTE, HOUSE_RULES_AUTOSAVE unset), Write on ajsagent/x with 20-min-old base: hook exit 0, no output, log still only `base`, no refs/house-rules/saves ref local or on origin, edits left dirty; Stop also saves nothing - docs/qa/autosave-cloud-only/c1-local-default.txt, docs/qa/autosave-cloud-only/x3-local-default-stop.txt
C2: PASS - CLAUDE_CODE_REMOTE=true, base 20 min old: one `wip: autosave` commit on base, origin refs/heads/ajsagent/x moved to it, tree clean - docs/qa/autosave-cloud-only/c2-cloud-old-base.txt
C3: PASS - CLAUDE_CODE_REMOTE=true, fresh base: no commit, origin still at `base`, edits left dirty, no output - docs/qa/autosave-cloud-only/c3-cloud-recent-base.txt
C4: PASS - same fresh-base cloud setup, Stop (autosavefinal): `wip: autosave` committed and origin ajsagent/x moved to it, tree clean - docs/qa/autosave-cloud-only/c4-cloud-recent-stop.txt
C5: PASS - local HOUSE_RULES_AUTOSAVE=on: save ref refs/house-rules/saves/ajsagent/x/<id> made and pushed to origin; cloud HOUSE_RULES_AUTOSAVE=off: no commit, ref or push for Write and Stop - docs/qa/autosave-cloud-only/c5a-local-on.txt, docs/qa/autosave-cloud-only/c5b-cloud-off.txt, docs/qa/autosave-cloud-only/c5c-cloud-off-stop.txt
C6: PASS - verify.py delegation --only autosave 37/37 (48.7 s), core 281/281 (23.8 s), docs, safe_git, writing all exit 0 inside 60 s; plugin.json 2.95.1; CHANGELOG.md:7, docs/6-decisions/Decisions.md:3918, docs/4-systems/autosave.md:9-11 describe the change - docs/qa/autosave-cloud-only/c6-verify-*.txt
STATUS: pass
