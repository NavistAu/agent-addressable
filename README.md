# addressable

Has Claude give every block of its replies a short label, so you can point at
it. Headers, paragraphs, list items, code blocks, tables and blockquotes each
get a label like `k0`, `k1` or `ab3`, shown as inline code at the start of
the block. Type the label in your next prompt ("k3 needs a retry") and Claude
knows which block you mean.

## How it works

A Claude Code mod (in-process TypeScript hooks, `plugin/hooks/addressable.ts`)
adds the labels itself, so Claude cannot forget them.

- **`prompt.submit`** gives each turn a fresh prefix — `a`, `b` … `z`, then
  `aa`, `ab` … (skipping `i`, `l`, `o`) — and tells Claude which, so it can
  resolve a label you type. The next prefix is read from the labels already in
  the transcript, so a resumed session never repeats one.
- **`session.append`** (response rows of the main conversation; not subagents,
  thinking or tool blocks) inserts a label on every block that lacks one,
  counting on through the turn across text written between tool calls. A block
  Claude labelled itself is left alone. The labelled text is what the
  transcript stores, so Claude reads its own earlier labels back.
- **`ui.render`** draws the stored text. The screen otherwise shows the text as
  it streamed, before the labels existed.

## Why the render hook

Claude Code draws a reply from the streamed text (the `MessageDisplay` stream),
not from the stored row, and does not redraw it once the row is stored. Without
the render hook the labels are in the transcript but not on screen. The hook
swaps the model's text for the stored version inside whatever the display added
(chronoclaude's timestamp stays).

A renderer that draws the whole reply itself (sidecar's `pretty.tsx`) bypasses
that swap and must read the stored text: `$.state.get({ plugin: 'addressable',
key: 'rows', id: e.requestId })` gives `{ original, labelled }` (the contract
is `plugin/types/index.d.ts`), and reading it while drawing subscribes the
render to the labels arriving.

## Install

Installed from this folder through the `local-dev` marketplace, so a
checkout of this repo is what runs: run `/reload-plugins` in a session (or start
a new one). To try it for one session only, `claude --plugin-dir <this repo>/plugin`.

## Limits

- Labels cost a few output tokens per block and stay in copied text.
- After compaction, Claude may no longer have an old block's full text.
- Text streams unlabelled and takes its labels when the block completes.

## Tests

```sh
claude plugin test plugin
claude plugin validate plugin
```
