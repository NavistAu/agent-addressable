# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Any change to what text the mod inserts into or hides from a reply (the label
format, the prefix rules, the render swap) is called out here regardless of
size.

## [Unreleased]

## [0.4.1] - 2026-10-18

### Fixed

- A fault while labelling no longer blocks the prompt or drops the reply: the
  prompt goes through without the note and the reply is stored unlabelled.

## [0.4.0] - 2026-10-18

First public release.

### Added

- `prompt.submit` hook: gives each turn a fresh label prefix and tells Claude
  which one, so Claude can resolve a label you type.
- `session.append` hook: labels every block of a reply that lacks a label.
- `ui.render` hook: draws the stored, labelled text on screen.
