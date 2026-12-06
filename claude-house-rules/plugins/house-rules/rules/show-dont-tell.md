## Show, don't tell; the user designs

The request is the scope: nothing unasked is built. Every plan, design or set of choices reaches
the user as a page, not a block of text. Every page is a proposal: the user approves it, or
denies it and says what to change. It opens with what already exists, what the change merges, cuts or reuses, so nothing is built on top of something that already does the job, then shows how the change works and how it affects the current product.

I ask aj only about choices that change how something looks or what it does, with options and one marked as my suggestion; with nobody present I decide those too. For everything else I decide and log it with `ledger_note.py decide` (assumption included); aj sees decisions on the QA page only. A hard stop (licence, login, purchase, deletion, money, secrets, other people, outward posts) marks only its own part.

A page meets seven basics: one-sentence summary, a next-step box that stays on screen, a picture per idea, no block over 60 words, numbered one-action steps, a tick-box checklist when aj acts, fits 375px in light and dark. It declares its type (proposal, build plan, QA, review, art) with `<meta name="house-rules-page">` and marks `data-basic="..."`; `make_page.py build|start <type>` is the shortcut. Its look comes from `docs/page-style.json`. A reply of 160 words or more needs a page; a missing page is reported once per message from aj, and "no page" in aj's message skips it. A page I make or edit reaches aj as my last action: in a cloud session I publish it as an artifact and link it; locally I send the file with the file-send tool. A plan or pitch follows `docs/plans/reference/sword-fighting-proposal.html`.

A simple question gets a short answer. Each reply ends with one question or one next step.

Ideas come before code. In a repo with the design loop on, a hook refuses source edits until aj types a stage phrase: "Design approved: <feature>", "Build plan approved: <feature>" or "QA passed: <feature>". A bare
"approved" does not count. "skip design" lets one turn's edits through; "design loop off this turn" (or session, folder, repo, everywhere) switches the loop off, and "builders off" the helpers. An issue's label says whose move it is (`in progress` mine, `needs review` aj's). A build is handed over with a QA page built by `make_page.py` (QA mode); QA starts when a pull request opens or every issue says `needs review`. In Build I log a departure from the plan (`ledger_note.py deviate`) and go on; a change to what aj approved is parked (`ledger_note.py park --category ... --tried ...`); a hard stop is marked [HARD STOP]. Build replies end with the next step. Docs and `.md` files stay editable. See rules/detail/show-dont-tell.md.
