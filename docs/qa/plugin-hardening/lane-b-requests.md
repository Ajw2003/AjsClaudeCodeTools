# Lane B requests for lane A's files

Lane B only edits its own files. These changes live in files lane A owns.

1. **GitHub tool writers.** `scripts/house_rules/safe_git.py` (around lines 2108 and 2119, `create_pull_request`) has to run the same closing-word refusal for the GitHub tool's create and update pull request calls. Lane B added `_PR_CLOSING_RE` and `_GH_WRITER_RE` in `design_loop.py`; call `design_loop._PR_CLOSING_RE.search(body)` on the tool's `body` field and refuse on a match.
2. **Test reply wording.** `scripts/checks/common.py:428` (`_PS_PLAIN`) says "are done and pushed". "done" is now a claim word, so lane B replaces it at the call site in `checks/design_loop.py`. Lane A may change the constant to "are finished and pushed" and drop the replacement.
3. **Verify run for the whole plugin.** Lane B ran the `core` and `design_loop` parts only. `writing` and `docs` check files were touched for the same "Done." wording; lane A's merge run covers the other parts.
