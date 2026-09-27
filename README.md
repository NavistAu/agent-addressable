# addressable

Has Claude give every block of its replies a short label, so you can point at
it. Headers, paragraphs, list items, code blocks, tables and blockquotes each
get a label like `k0`, `k1` or `ab3`, shown as inline code at the start of
the block. Type the label in your next prompt ("k3 needs a retry") and Claude
knows which block you mean.

## How it works

Claude writes the labels itself, as a matter of behaviour. Two hooks feed it
what it needs; both only add context, so they cannot collide with other
plugins' hooks.

- **Directive** (`SessionStart` hook): tells Claude how to label and where
  labels go.
- **Prefix** (`UserPromptSubmit` hook): gives each turn a fresh prefix — `a`,
  `b` … `z`, then `aa`, `ab` … (skipping `i`, `l`, `o`). Claude numbers the
  turn's blocks from 0 after it, so labels stay unique across the session.

Labels are in the transcript, so Claude resolves a typed label by reading its
own earlier reply. When it rewrites a block you referenced, the new version
keeps the same label.

## Why not a display hook

Version 0.1 added labels in a `MessageDisplay` hook. Claude Code runs every
plugin's `MessageDisplay` hook in parallel on the same text and shows only the
last result to arrive, so it raced other display plugins (chronoclaude's
timestamps) and showed replies twice or unlabelled. Upstream:
anthropics/claude-code#88646.

## State

One counter per session, in `$CLAUDE_PLUGIN_DATA` (or `$TMPDIR/addressable`).

## Limits

- Labelling is behaviour, not code: Claude can occasionally miss a block.
- Labels cost a few output tokens per block and stay in copied text.
- After compaction, Claude may no longer have an old block's full text.

## Tests

```sh
python3 -m unittest discover -s tests -v
```
