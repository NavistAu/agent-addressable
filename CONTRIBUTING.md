# Contributing

Outside contributions are welcome. This document covers the branch model, how to test locally, the documentation style
this repo uses, and what bar a new configuration option needs to clear.

## Branch model

- Feature branches (`feat/…`, `fix/…`, `docs/…`) start from `main` (or `develop` when active) and open a pull request.
- Every push to `main` with a new `VERSION` triggers `.github/workflows/release.yml`, which validates all manifests and
  creates the tag and GitHub Release `vVERSION`. See [docs/releasing.md](docs/releasing.md) for the release process.

If you don't have push access, fork the repo, branch from `main`, and open your pull request back against this repo.

## Build and test

Install Claude Code 2.1.287 or later (which provides the TypeScript mod test harness), then run:

```sh
claude plugin validate plugin
claude plugin test plugin
./scripts/set-version "$(cat VERSION)" --dry-run
```

CI and Audit run these checks on every PR, so running them locally first catches failures before CI does.

## Documentation style

The README runs in this order: what the plugin is and why you'd want it, a before/after example, how to install it
across harnesses, how it works, then contributing and license. Write it in plain prose for someone deciding whether to
use it, and keep that order when you add to it.

## Adding configuration surface

The plugin takes no settings today. New options are not free: every one is a thing to document, test, and support
indefinitely. Before adding one, have a concrete use case the existing behavior can't already express. "Might be useful"
or "matches what other tools do" isn't sufficient by itself. If you're not sure whether your use case clears this bar,
open an issue describing it before writing the PR.

## CHANGELOG discipline

This project follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Add your entry to `CHANGELOG.md` as part
of the same PR that makes the change, not deferred to release time. If your change affects what text the plugin inserts
into or hides from a reply (label format, prefix rules, the render swap), call that out explicitly in the entry
regardless of how small it is.

## Code of conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md). Reports go to `foss+conduct@navist.com.au`.
