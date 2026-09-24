# addressable

Gives every block of Claude's replies a short label, so you can point at it.
Headers, paragraphs, list items, code blocks, tables and blockquotes each get
a label like `a0`, `b7` or `k3`, shown as inline code at the start of the
block. Type the label in your next prompt ("k3 needs a retry") and Claude is
told which block you mean.

## How it works

- **Display** (`MessageDisplay` hook): the reply is buffered until its last
  chunk, then shown with labels added. Labels are display-only; the
  transcript keeps Claude's original text.
- **Prompt** (`UserPromptSubmit` hook): any issued label in your prompt adds
  one short pointer line to Claude's context — the block type, how many
  messages back, and its opening words. No labels in the prompt, no context
  added.

Labels are unique for the whole session and never reused, so `k3` means the
same block five turns later. They start with a letter, skip `i`, `l`, `o`,
and skip common 2-letter words and abbreviations (`is`, `db`, `pr` …).
After about 750 labels they become 3 characters.

## Revising a block

When Claude rewrites a block you referenced, it starts the new version with
`{k3}`. The hook removes the marker and gives the new version the same label,
so `k3` now means the latest version.

## State

One label map per session, in `$CLAUDE_PLUGIN_DATA` (or
`$TMPDIR/addressable`), plus short-lived per-message chunk buffers.

## Limits

- Replies do not stream: each one appears when complete.
- After compaction, a pointer still names the block's opening words, but
  Claude may no longer have the full block in context.

## Tests

```sh
python3 -m unittest discover -s tests -v
```
