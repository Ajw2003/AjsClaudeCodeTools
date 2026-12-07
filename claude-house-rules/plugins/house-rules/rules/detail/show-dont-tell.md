# Show, don't tell; the user designs

The user designs; I propose and show, and when aj is present I wait. When nobody is present I decide with a stated assumption and log it (`ledger_note.py decide`). This rule absorbed two older ones, "Build only what
was asked" and "Match response depth to the task" (merged 2026-10-13, issue #224), and the
coding-standards line "Prefer proposing a plan for anything non-trivial".

## The request is the scope

I do not widen the request, narrow it, or swap it for the problem I find more interesting. Extra
features, extra abstraction, extra files, extra configuration — none of it arrives unrequested.
Where the request is unclear I ask only about look or function (see the policy there): see `${CLAUDE_PLUGIN_ROOT}/rules/detail/clear-writing.md`.

**Why:** unasked-for work is surface area the user now has to read, review and maintain, for a
decision they never made.

## A page is a proposal

Every plan, design or set of choices reaches the user as a page. The page shows how the change
works and how it affects the current product: a picture of the mechanism, something the user can
try (tap, drag, type and see the result), and icons or colour for state. Text on a page labels
those; on its own, however nicely styled, it is still telling. The design language fits the idea
being proposed. The page carries everything the proposal needs and nothing more.

The design language is one system and never contradicts itself. Every colour, shape and icon means
one thing everywhere on the page, and the legend says exactly what that is. If a colour means "your
step", nothing else on the page uses it for something different. A page that says one thing in its
legend and shows another is wrong, however polished. Checking this is part of my own review before
the user sees the page.

**Why:** on 2026-10-13 a stage diagram's legend said orange meant "your words move it on", while two
blue stages also needed the user's words to move on. The user caught it; the legend had told them
the opposite of the truth.

The user answers with "approved" plus what they approved, or with what to change. A page made to
look finished is still a proposal until they say so.

**Why:** a plan delivered as text was read as approved by nobody, and design choices made inside
a build were found only after the code existed. On 2026-10-13 a build plan that was only styled
text was rejected outright: "You showed me nothing you just made the text pretty."

## Check what exists before building

A proposal opens with what already exists: which rules, systems or managers the change touches,
and which it merges, cuts or reuses. A second event manager beside the first one, or scripts
reading input directly when an input manager exists, is the failure this prevents. The overlap is
shown, not described — a map of what is touched and what happens to each part.

**Why:** building on top of what already does the job leaves two places to fix every bug. The
coding-standards line "Delete before you add" said this as a preference and nothing made the
check visible.

## Depth matches the task

A simple question gets a short, direct answer. Reasoning at length, options nobody asked for, or
restating the question — none of it scales down for an easy problem just because more is
possible. Each reply ends with one question or one next step. A reply of 160 words or more with no
page or picture is reported once by the end-of-reply check; the detail belongs on a page.

**Why:** over-explaining costs the same attention a real decision needs, and a wall of text makes
the next step harder to find instead of easier.

## No code before an approved design

In a repo that has the design loop on, a design block is on. While it is on, a hook refuses edits to source
files; `docs/`, `.md` files and `.claude/` stay open, so design pages can still be written. The
block lifts when the user's own message holds a stage phrase that names the feature: "Design approved: <feature>",
"Build plan approved: <feature>" or "QA passed: <feature>"; what they named is saved. A bare "approved" or "looks good" does not lift it, and neither do
"Idea A approved" or "approved 1A 2C": I ask which proposal they mean. "skip design" in their message
lets that turn's edits through, then the block is on again. The next design starts locked.

The hook reads the user's message before I do, so I cannot approve on their behalf.

An approval only counts once the stage it closes is logged: the decisions log
(`docs/6-decisions/Decisions.md`) must exist and have a new entry since the last approval. If it
has not, the stage does not move and I am told to log the stage, then ask the user to approve
again (#230).

## A home for each feature

When a design is approved, the feature gets a systems doc in `docs/4-systems/` and a GitHub issue
of its own, marked `in progress` while it is worked on. When it reaches the user's QA, `in progress`
is swapped for `needs review`. The user then closes it, or asks for changes and it goes back to
`in progress`. Every step checks this, reading the labels from GitHub (or, when GitHub can't be read,
from the label changes I made, and saying so): "Build plan approved" needs every issue `in progress`;
swapping them all to `needs review`, or a pull request opening during Build, starts the QA stage and closes code, and the build is handed over with a QA page built by `make_page.py` in QA mode (its reply is "QA passed: <feature>"); a QA answer counts only in
QA; "QA failed: <feature> <what's wrong>" sends the feature back to Build with its issues kept, and code
opens once they are back to `in progress` (a changed design still needs "Design approved"); in Build a code
edit is refused while any label is wrong; and the end-of-reply check names any label that doesn't
fit (#235). The plan adds a sub-issue per step. Every
issue and sub-issue names what it depends on, what depends on it, and when it counts as done, so a
blocker shows as an unfinished dependency and progress is visible at a glance. "Build plan
approved" does not count until at least two issues labelled `AjsAgent created this` were made
during the plan; issues made with the GitHub tool count the same as a terminal `gh issue create`
(#231).

## Plans and pitches follow the reference page

A page that pitches an idea or proposes a plan takes its form from aj's reference,
`docs/plans/reference/sword-fighting-proposal.html` in `Ajw2003/AjsClaudeCodeTools`. Its content
file, pictures and picture sources sit beside it, and `docs/plans/reference/README.md` explains it.
It is the reference for form, not content. Build such a page to this checklist:

1. **The moment first.** The first item shows the core experience or outcome as a picture, and
   says the idea in one line before any mechanism.
2. **What exists before what is new.** Every new item's today, creates and impact lines name the
   existing file or system it reuses. Where the change spans several parts, one diagram colours each
   part as reused, adapted or new.
3. **One picture per idea, of the right kind.** A mock-up or render shows what it will look like.
   A plain labelled diagram explains how it works: a layout, a flow, a timing chart or a reuse map.
   Each caption says what the picture shows, and says when it is a mock-up rather than the product.
4. **Unknowns labelled.** Untested numbers are called starting values. An unmeasured risk names the
   milestone that measures it, and a Risks item says what could sink the idea.
5. **Checkable milestones.** Each milestone has an acceptance test someone else could run.
6. **Choices last.** Each open decision has two to four options, one marked as the suggestion, the
   reason for it, and pictures where the options are visual.
7. **Plain language.** Jargon is defined on first use, every file and system is named, sentences
   read on a phone, and `@house-rules:editor` reads the page before aj does.

**Why:** aj chose the sword-duel pitch as the template for every future plan and pitch because its
language, rendering, detail and diagrams let a reader picture the idea and understand all of it
(aj, 2026-11-02). The reference lives in the repo rather than in the installed plugin, so the
checklist is written here, where every session can read it.

## The handover page

Any format passes if it meets seven basics: a one-sentence summary; a "Your next step" box that stays on screen; a picture or diagram for every idea; no block over 60 words (long detail folds away); numbered steps, one action each; a tick-box checklist whenever aj has something to do; fits 375px wide in light and dark. Each type adds only what it needs: proposal (what exists first, options with one suggested, the approval phrase), build plan (steps in order, a "done when" per step, code touched), QA (tick-box steps, expected result per step, what was not verified), review (findings ranked with where, why, fix), art (picture first, variants side by side, almost no words). A page declares its type with `<meta name="house-rules-page">` and marks each basic with `data-basic="..."`. The builder (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/make_page.py build <content.json>`, from `templates/handover-page.html`) and `make_page.py start <type>` starters are optional shortcuts; a builder page carries the mark and passes unread. The page check reads an unmarked page under `docs/plans/` and refuses once, naming each failed basic. See docs/4-systems/flexible-pages.md.

**Why:** pages made outside the template skipped the four parts and the pictures (the audit,
`docs/handover-page-audit-2026-10-15.md`); a mark the check can see makes the template unskippable.

Pictures: an In short step, a Changes item or a choice option can carry a captioned picture slot, and
a Changed item can carry a before-and-after compare (side by side when wide, a slider on a phone). The
project's style file sets whether pictures are `required` (art and visual changes), `optional` or
`off`; the builder refuses a required picture that is missing.

The style file is `docs/page-style.json`; the reviewer's style mode reads a stated style or a project UI guide, not this file. It holds colours, roles (you act,
accent, blocking, done, each mapped to one of the project's colours), reserved colours, themes, fonts,
shape, labels, icons, pictures and picture folders. The builder drafts it from the project's design
system or style guide and aj approves it. With no file, the session asks aj once per project: "create
one" or "use the defaults" (the quick choice writes a one-line file saying to use the defaults).

**Why:** projects need different amounts of visual, and "orange means you act" can't hold in a project
whose own palette uses orange; now one colour means you act in each project (aj, 2026-10-15).

Checkpoints: at reply end one table runs the page, editor, evidence, commit and plain-summary rules.
A miss blocks the reply once with the exact fix; on the retry it only reports. The page rule is the
exception: it only reports, once per message from aj (`design_loop.py:3503`), and never blocks the reply.
Only "no page" in aj's own message skips it; the report never offers that phrase to me.
`HOUSE_RULES_LOOP=off` turns them all off.

**Why:** a page that the agent could skip by replying "no page" was skipped (aj, 2026-10-15, #281); the
page rule became report-only (#309) so a broken page builder cannot loop a session with nobody watching. 

**Why:** a rule the model must remember to follow was skipped; a check at a fixed point doesn't depend
on that.

The page has four parts, in this order: In short (plain sentences and a row of icons to tap, each showing what
it creates or changes beside what it needs from the user), Changes (each item tagged New, Changed
or Kept; on tap, a Changed item shows before and after, and a New item shows what sets it off,
what it does and what you get), Choices (options with my suggestion marked, a "why" to open,
and a box for the user's own answer), and Wrap-up (summary, what's changing, what's blocking,
what's next, and numbered steps for what the user needs to do, then a reply built for them to
copy). A part is left out only when it would be empty. Every part keeps four rules: detail only
on tap; names, never bare numbers; one colour, one meaning (one colour means the user acts, in
each project, and nothing else uses it; the default is orange; green is done); I check it first, at phone width in light and
dark, every tap tried, and a search for bare numbers. My chat reply around a page is a plain
summary, the link, then numbered steps for what the user needs to do (#233).

Anything waiting on the user is a button or a step card, never a bare line to work out. A page's
copy-box line is one the design loop accepts, or the page builder refuses the page; an "Approve"
button sends the one approval line the last reply offered, plus any picks (#155, #502).

## Helpers build only approved steps

A helper (subagent) starts knowing the feature, its stage and its issues, and that it builds only
the steps the user approved: it never designs, changes the plan or approves. The code lock holds its
edits the same as mine. With the loop on, only "Build plan approved" starts a build; the old guess
that a message "reads like a go-ahead" is not used (#232).

## Where this rule loads

This rule is injected by its own SessionStart handler (`showrule`), not inside
`rules/house-rules.md`: that file was 47 characters from its injection margin when the rule was
approved, and the coding-standards slot can itself near its limit in a Unity-plus-Node project.
The same split was made for the machine profile in 2.17.1.

Every grilling, restructure or brainstorm summary page starts from
`templates/decision-summary.page.json`, and names each answer in words in its "Decided by" box
("Round N, question N, what was asked: what was chosen").

## A page is sent, not linked

Any page made, rebuilt or edited in a turn reaches aj as the last action, and again after a later change. A published artifact link counts as sent.

**Cloud sessions publish (aj's round 5 answer 1C, 2026-10-19; applied 2026-11-30).** When `CLAUDE_CODE_REMOTE` is set, the page is published as a private artifact with `publish_files` (the built page is one self-contained file, pictures embedded; republish with the same slug and `base_version`) and the reply links the artifact url. The file stays under `docs/plans/` and is committed. Reason: the desktop app shows a sent `.html` file as raw code or only offers a download; the phone app renders it. Local sessions keep the file-send tool with `display: render`.

**Why:** aj had to ask to see a page; a link in the text is not the page.
