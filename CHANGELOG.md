# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

No version has been tagged yet (the package version is 0.3.0). This section
describes the project as it stands.

### Added

- TypeScript-style language that transpiles to Clarity for Stacks, with a CLI
  (`stxscript new`, `fmt` and others), a language server and a VS Code extension.
- Claude Code / Codex plugin for writing StxScript contracts (#39).
- CI that runs the test suite and lint on every push and pull request.

### Changed

- Docs describe what StxScript emits today, including which lambda forms compile.

### Fixed

- Declared maps now report incorrect argument counts and incompatible keys or
  values before Clarity generation. For example, `scores.set(1u, true)` on
  `map scores<uint, uint>` reports `expected uint, got bool` (#63).
- Trait methods must return a `Response`; a missing or non-response return
  type is a compile error instead of emitting `bool` or invalid Clarity (#79).
- `stxscript fmt` changes whitespace only and refuses unsafe rewrites (#42).
- Every `stxscript new` template transpiles (#41).
- `m.insert(k, v)` statements emit `map-insert` (#40).
- Reads of top-level data variables emit `var-get` (#35).
- Clarity tuple types are valid (#34).
- camelCase constant declarations match their references (#33).
- `@readonly` functions and map methods produced wrong Clarity.

### Security

- The pickled Lark parser cache is no longer shipped or loaded; the parser is
  cached in memory only.

[Unreleased]: https://github.com/cryptuon/stxscript/commits/main
