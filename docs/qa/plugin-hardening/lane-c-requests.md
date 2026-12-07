# Lane C requests for lane A (and lane B)

Lane C (#676) owns the rule text, so anything below sits in another lane's files. Apply each when merging.

## For lane A (`scripts/checks/common.py`)

1. **Docstiers size case.** `_size_cases` ends with `("docstiers", 9_500, env_in(DOCSTIERS_NOT_OWNED))`. A repo owned by someone else is now silent (`docs.py`, `event_docstiers`), so that case reads no output. Lane C works around it inside `checks/docs.py` by measuring `DOCSTIERS_GARBAGE_CONFIG` instead. Change the tuple to `DOCSTIERS_GARBAGE_CONFIG` and delete the override line in `checks/docs.py` that says "A repo owned by someone else is silent now (lane C)".

## For aj (outside this repo)

2. **Coding standards source.** `rules/standards/coding-philosophy.md` was cut here (you chose option A on the cut-list page). `tools/sync_standards.py` copies it from `Ajw2003/Coding-Standards` and will put the cut text back on the next sync. Make the same edit in that repo: remove the scope note under the title, and the sections "Git & commits", "Working with Claude Code specifically" and "Quick review checklist". Also (aj chose 3A on 2026-12-06) remove the sections "Naming" and "Comments & documentation", and in "Error handling" use "fail with a clear message in production, never silently" in place of "fail gracefully in production".

## For lane B

3. **Production profile page.** `docs/4-systems/production-profile.md` says `HOUSE_RULES_PROFILE=lite` does not exist yet. When lane B adds it, update that page.

## From the rules review (apply only if aj approves the matching finding)

4. **Lane A, guard:** accept the phrase "Rewrite approved: <file>" as approval by name for a whole-file write (finding "Rewrite approval names no phrase").
5. **Lane B, edit lock:** keep `rules/` and `output-styles/` of the plugin locked during Design; today `.md` is always open (`design_loop.py:170`).
6. **Lane B, end-of-reply check:** not needed. aj chose option 2A on 2026-12-06 (publish the page and also send the file), so the check stays as it is.
7. **Plugin, `rules/environment.md`:** it lives in the versioned plugin cache and is lost on update (review R1 finding 10); the record needs a stable home.
