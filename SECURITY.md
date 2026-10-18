# Security Policy

## Reporting a vulnerability

Report privately via GitHub Security Advisories:
`https://github.com/NavistAu/claude-addressable/security/advisories/new`

Do not open a public issue for a suspected vulnerability.

## Supported versions

Only the latest release is supported. Please upgrade before reporting, if possible.

## In scope

- The mod hooks in `plugin/hooks/` (`addressable.ts`, `label.ts`), in
  particular anything that reads or writes the stored reply text through
  `$.state` or rewrites a prompt or a reply.
- Anything that could make the mod hide, alter or inject text in a reply
  beyond the labels it is designed to insert.

## Out of scope

- Claude Code itself — report those to Anthropic, not here.
- Vulnerabilities in dependencies — report upstream to the dependency's
  maintainers. A heads-up here is still welcome so this project can track
  and update, but the fix belongs upstream.
