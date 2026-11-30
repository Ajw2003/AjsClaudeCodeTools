C1. With HOUSE_RULES_AUTOSAVE unset and no CLAUDE_CODE_REMOTE, an edit on a local branch makes no commit and no save ref | proof: run | page: n/a
C2. With HOUSE_RULES_AUTOSAVE unset and CLAUDE_CODE_REMOTE=true on ajsagent/x with a base commit over 5 minutes old, an edit makes one `wip: autosave` commit and pushes the branch | proof: run | page: n/a
C3. In the same cloud setup with a base commit under 5 minutes old, an edit makes no commit and pushes nothing | proof: run | page: n/a
C4. In that recent-commit cloud setup the end-of-turn (Stop) save still commits and pushes | proof: run | page: n/a
C5. HOUSE_RULES_AUTOSAVE=on locally still saves, and HOUSE_RULES_AUTOSAVE=off in the cloud still saves nothing | proof: run | page: n/a
C6. verify.py parts delegation, core, docs, safe_git and writing exit 0; plugin version is 2.95.1 and the changelog, Decisions and autosave.md describe the change | proof: run | page: n/a
