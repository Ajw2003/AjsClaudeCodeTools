# The handover-cards output style: why it is forced

Moved from `claude-house-rules/plugins/house-rules/output-styles/handover-cards.md` by plugin hardening lane C (#676), so the style file no longer carries about 1,400 characters of history at every session start.

## The decision

The style is applied automatically whenever the plugin is enabled, through `force-for-plugin: true` in its front matter. That reverses how it shipped in version 2.3.0.

## Why it was reversed

The original argument was that forcing a style silently displaces whatever style the user selected. That assumed the user could select one. They cannot: `/output-style` was deprecated in Claude Code v2.1.73 and removed in v2.1.91, and the desktop app has no style picker at all. `outputStyle` has to be set in a settings file by hand.

So leaving the style un-forced made it unreachable on the surface it is actually used on. Reaching it would have needed the manual config editing that the house rules themselves forbid. What forcing displaces is a settings-file value, not a live choice.

## What guards the decision

`verify.py` asserts that the `force-for-plugin` field is present and fails if it is removed. The check exists to stop the decision being reversed by accident, in whichever direction it currently points.
