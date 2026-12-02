# Switch scopes: one fixed phrase per scope

**Owns:** how aj turns the design loop (and unattended mode) off or on, for which span, with which words.
Status: design approved 2026-12-02 as "Design approved: switch scopes 1A 2A 3A 4B 5A 6A 7A"; **not built yet**
(Plan stage). Proposal page: `docs/plans/2026-12-02-switch-scopes-v2.html` (picks and reasons). Builds on
[per-task-design-loop.md](per-task-design-loop.md) and [speed-switches.md](speed-switches.md). Built on the same
branch and pull request as the per-task off (pick 7A), so it ships with plugin 2.96.0 (no new bump).

## What aj approved

| Pick | Answer |
|---|---|
| 1A wording | The scope is the last words of a fixed phrase. |
| 2A bare phrase | A bare "design loop off" or "design loop on" changes nothing and the note lists the phrases. |
| 3A folder and everywhere | "This folder" is a real scope; "everywhere" stays. |
| 4B undo | "on" with a scope deletes that scope's saved value, so the next wider scope applies again. |
| 5A unattended | Session and wider, no this-turn. |
| 6A other switches | Pages, builders, issues, writing checks, autosave, waits keep today's phrases; a scope word after one gets a note. "house rules off" is untouched. |
| 7A where | On this branch, in pull request 663. |

## The phrases (fixed, case-insensitive, any run of spaces)

Design loop: `design loop off this turn`, `... this session`, `... this folder`, `... this repo`, `... everywhere`.
`design loop on this session|folder|repo|everywhere` (no `on this turn`: a turn ends by itself).
Unattended: `unattended on|off this session|folder|repo|everywhere` (no this-turn, pick 5A).
Kept filters (a phrase counts only in aj's own words): a question (any `?` in the line), a quoted line (`>` or the phrase
inside quote marks), a pasted or relayed message, and a cancelling word (don't, not, never, no) in the line. Talking
about a phrase never switches anything. The position rules of the 2026-11-30 build (`_ONCE_START_RE`, `_ONCE_END_RE`,
"a sentence on its own is repo-wide") are retired: a fixed phrase has no shape to guess.
Bare `design loop off|on` and bare `unattended on|off` save nothing; the note lists the phrases. Decision for the build
(log it): the existing form `unattended on everywhere` is just the new `everywhere` phrase; the old bare
`unattended on` (repo-wide) retires like the bare design-loop form.
`house rules off` still turns the design loop off repo-wide through its group; not changed.

## Where each scope is stored, and who wins

Narrowest wins: this turn > this session > this folder > this repo > everywhere > the plugin setting in the settings
file (`HOUSE_RULES_LOOP`, `HOUSE_RULES_UNATTENDED`) > on.

| Scope | Store | Ends |
|---|---|---|
| this turn | `house-rules-once-<session>.json` in the Claude config folder (built; design group only) | aj's next real prompt (`once_clear`) |
| this session | NEW `house-rules-session-<session>.json` in the config folder; holds `design` and `unattended` values | `... on this session`, or a 7-day clean-up counted from its last use (refreshed at every SessionStart of that id) |
| this folder | NEW `<folder>/.claude/house-rules-mode-folder.json` (its own name, never the repo or everywhere file) | `... on this folder` deletes the key |
| this repo | `<main checkout>/.claude/house-rules-mode.json` (today's file) | `... on this repo` deletes the key |
| everywhere | `<config folder>/house-rules-mode.json` (today's file) | `... on everywhere` deletes the key |

- The folder is the hook's working folder. In a linked git worktree it is mapped back to the same relative folder of
  the main checkout. The search for the nearest folder file walks up from there and stops at the repo root; outside a
  repo it stops at the starting folder. `... this repo` outside a repo is refused with a note; `... this folder` works.
- `... on <scope>` removes the group's key from that scope's file or marker and leaves other keys.
- The write guard (`switch_file_refusal`) refuses tool writes to both new file names, like the existing ones. The
  one-message marker's one-day clean-up is unchanged; session markers have their own 7-day clean-up.
- Existing saved files keep working unchanged; only what aj types changes.

## What the build touches

- `house_rules/core.py`: the layer merge `_mode_typed` (add folder, session; session also for `unattended`), a new fixed
  phrase reader replacing `_once_apply`'s position logic and the design/unattended parts of `_mode_apply`, the guard
  names, the session sweep, worktree mapping, `_mode_where` (add "for this session", "in this folder", "in this repo"),
  the note and its hint text (`_mode_note`), the unattended note (it says the loop stays on; a typed off now beats it).
- `house_rules/design_loop.py`: only the one lock-refusal sentence (`_lock_text`), now naming `design loop off this turn`.
- Other switches: a scope word after `pages`, `builders`, `issues`, `writing checks`, `autosave`, `waits` gets a note
  that only the design loop and unattended take scopes yet.
- Tests in `scripts/checks/design_loop.py` and `checks/core.py`: the 15 `per-task phrase` cases assert the old shapes
  and must be rewritten for the fixed phrases; new `switch scopes ...` cases for storage, resolution order, undo,
  folder and worktree mapping, bare notes, filters, the guard and the sweep.
- Docs: speed-switches.md, design-loop.md, per-task-design-loop.md (what it superseded), `commands/mode.md`, a dated
  entry in `docs/6-decisions/Decisions.md` that reverses the 2026-11-30 choice of message-only over a session form (1A over 1B).

## Known limits to carry into QA

- Whether a helper's tool calls and a resumed session carry the main session id is unproved (ledger K1), and what
  `/clear` does to a session marker is unknown. "This session" depends on both.
- The marker guard refuses plain writes only; a shell write that splits the file name is not caught (ledger K2), and
  the new files inherit that.
