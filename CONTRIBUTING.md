# Contributing

Outside contributions are welcome. This document covers the branch model, how to test locally, the documentation style this repo uses, and what bar a new configuration option needs to clear.

## Branch model

- Feature branches (`feat/…`, `fix/…`, `docs/…`) start from `develop` and target `develop` in their pull request.
- `develop` → `main` is the only path to `main`.
- Every push to `main` is a release: the Release workflow reads `VERSION` and creates the tag `vVERSION`. Don't open a PR directly against `main`.

If you don't have push access, fork the repo, branch from `develop` on your fork, and open your pull request back against this repo's `develop` branch.

If the tag job fails after the gate passed, or a release needs to be redone, re-run the Release workflow via `workflow_dispatch` with `force: true`, which re-tags (force) instead of requiring a version bump. Without `force`, every push to `main` of an already-tagged version fails the `gate` job's tag-exists check by design.

## Build and test

Install Claude Code 2.1.287 or later, then run:

```sh
claude plugin validate plugin
claude plugin test plugin
```

CI runs the same two commands on every PR, so running them locally first catches failures before CI does.

## Documentation style: two registers

This README deliberately mixes two different registers, and a PR that touches docs needs to preserve the split rather than "fixing" it toward one style:

- **Controlled, terse language** in the Requirements and Installation sections. These are reference material: a version requirement, a step in an install sequence. Precision and scannability matter more than voice here.
- **Ordinary prose** everywhere else: the opening, "How it works," "When to use it," "Design constraints." These sections explain motivation and trade-offs, which reads better as normal writing.

If your PR touches README.md, match the register of the section you're editing.

## Adding configuration surface

The mod takes no settings today. New options are not free: every one is a thing to document, test, and support indefinitely. Before adding one, have a concrete use case the existing behavior can't already express. "Might be useful" or "matches what other tools do" isn't sufficient by itself. If you're not sure whether your use case clears this bar, open an issue describing it before writing the PR.

## CHANGELOG discipline

This project follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Add your entry to `CHANGELOG.md` as part of the same PR that makes the change, not deferred to release time. If your change affects what text the mod inserts into or hides from a reply (label format, prefix rules, the render swap), call that out explicitly in the entry regardless of how small it is.

## Code of conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md). Reports go to `foss+conduct@navist.com.au`.
