# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/), and this project adheres to
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-07-23

### Added
- Fluent, chainable `Plot` builder with a `qp.plot(data)` entry point.
- Conventional chart types: `hist` (optional KDE), `line`, `area`, `scatter`,
  `bar` (rounded tops, value labels, `highlight`), `box`.
- Modern chart forms: `lollipop`, `ridgeline` (joyplot), and `raincloud`.
- Editorial framing: `title` / `subtitle` / `source`, with a signature accent
  rule, direct end-of-line labels, and decluttered axes.
- Built-in themes (`light`, `dark`, `minimal`) applied per-figure via
  `rc_context`, each with a colourblind-checked palette.
- Bundled Inter typeface (SIL Open Font License 1.1) for consistent output.

[Unreleased]: https://github.com/naryan/quickplot/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/naryan/quickplot/releases/tag/v0.1.0
