# addressable

[![CI](https://github.com/NavistAu/agent-addressable/actions/workflows/ci.yml/badge.svg)](https://github.com/NavistAu/agent-addressable/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Label every block of an AI agent's replies with a short reference you can point at.**

Agent replies get long, and when you want to respond to one part of one, you end up quoting it back or saying "the second bullet under the retry bit". *(Named **addressable** because every paragraph, heading, list item, code block, and table in a reply gets its own short address you can point back to.)* Built by **[Navist](https://navist.com.au)**.

## Before & After

**Without `addressable`:**

```text
> That second bullet under the retry section sounds right, skip the third one
> about giving up after five attempts, and cap the sleep at 30s.
```

**With `addressable`**, every block in the reply comes back labelled:

```markdown
`k0` The retry loop never backs off, so a dead host gets 50 requests a second.

`k1` Two fixes would work:

- `k2` Sleep between attempts, doubling each time.
- `k3` Give up after five attempts and report the host as down.
```

And you answer like this:

```text
> k2 yes, k3 no. Keep retrying forever but cap the sleep at 30s.
```

The agent looks up `k2` and `k3` in the transcript and knows exactly which blocks you mean.

## Install

`addressable` ships a multi-harness agent plugin in [`plugin/`](plugin/). The in-process TypeScript hook runtime (`plugin/hooks/addressable.ts`) currently targets **Claude Code 2.1.287+**, with plugin manifests included for Antigravity CLI, Gemini CLI, Codex, Cursor, and Pi.

### Marketplace (Claude Code)

```sh
claude plugin marketplace add navistau/claude-marketplace
claude plugin install addressable@navistau
```

### Per-harness install (from a local clone)

Clone `https://github.com/NavistAu/agent-addressable` and point your harness at `plugin/`:

| Harness | Install command |
| --- | --- |
| **Claude Code** | `claude --plugin-dir /path/to/agent-addressable/plugin` (or marketplace above) |
| **Antigravity CLI** | `ln -s /path/to/agent-addressable/plugin ~/.gemini/config/plugins/addressable` |
| **Gemini CLI** | `gemini extensions install /path/to/agent-addressable/plugin` |
| **Codex** | Add `/path/to/agent-addressable/plugin` as a plugin directory (uses `.codex-plugin/plugin.json`) |
| **Cursor** | Add `/path/to/agent-addressable/plugin` as a plugin directory (uses `.cursor-plugin/plugin.json`) |
| **Pi** | Point Pi at `/path/to/agent-addressable/plugin` (uses `package.json`) |

Restart your agent harness and the next reply comes back labelled.

## How it works

Each turn gets its own prefix: `a`, then `b`, through to `z`, then `aa`, `ab` and so on, skipping the ambiguous letters `i`, `l`, and `o`. That means `k3` uniquely identifies one block across the whole conversation, not just in the last reply.

Paragraphs, headings, list items, and blockquotes get the label inline at the start. Code blocks and tables get the label on its own line immediately above them.

Labels are added by the plugin's hooks (`prompt.submit`, `session.append`, and `ui.render`) rather than written by the model, so they never depend on the model remembering to add them. The agent sees the labels in the transcript and is told what they are for, so when you type one it resolves the block that carries it — without ever echoing labels back in its own prose.

### What it changes in your sessions

- Every prompt carries a short context note telling the agent that turn's prefix and how to resolve a label. It costs a few tokens per turn.
- Labels are saved in the transcript, so they survive copied text, exported transcripts, and resumed sessions.
- The agent is instructed not to write labels itself or cite them in its own replies.

### Limits

- Only assistant text in the main conversation is labelled. Subagent output, thinking blocks, tool calls, and horizontal rules are left untouched.
- Replies stream in without labels and receive them once each block finishes.
- Labelling fails open: if a fault occurs, the prompt goes through and the reply is stored unlabelled rather than dropped.
- If another mod redraws the entire reply on screen, it may bypass the label swap; see [docs/renderers.md](docs/renderers.md) for how custom renderers can read the labelled text.
- After conversation compaction, the agent may no longer have the full text of an older block.
- After 552 turns, prefixes wrap around and restart from `a`.

## Contributing, security, and license

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). To report a security issue, see [SECURITY.md](SECURITY.md).

MIT licensed — see [LICENSE](LICENSE).

---

*Built by **[Navist](https://navist.com.au)**.*
