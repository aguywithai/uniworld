# Changelog

All notable changes to UniWorld are documented in this file.

## [0.3.1] - 2027-01-01

Corrected descriptions only. The library behaves exactly as in 0.3.0.

### Changed

- The README says plainly that ICU and ICU4X cover the same algorithms and more, and when to choose them.
- The VS Code page no longer says that the arrow keys split emoji. VS Code already steps over whole emoji; its backspace and its handling of Indic conjuncts are what differ.

## [0.3.0] - 2026-12-30

### Changed

- Unicode 18.0 data and rules throughout, tested against the official Unicode 18.0 suites.
- Display width is measured per grapheme cluster: emoji sequences are 2 columns, invisible characters 0.
- `cursor::select_word` finds Thai, Lao, Khmer and Myanmar words with the dictionary.
- Python 3.9 or later. One wheel per platform now covers every Python version.

### Added

- `word_boundaries_with_dictionary` in Rust, Python and C; `GraphemeBoundaries` and `WordBoundaries` in Go.
- Ready-made packages: Python for Windows, macOS and Linux (Intel and ARM); PowerShell for the same systems.
- The npm package works in Node as well as in browsers.
- `LICENSE-UNICODE.txt`: the Unicode and ICU notices for the data included in UniWorld.

### Fixed

- Word and sentence boundaries: Chinese characters and hiragana were joined into one word, and thousands of other characters had the wrong class.
- A flag emoji right after a line break was split by word segmentation.
- The ICU License link pointed to an unrelated project.
- The official Unicode suites no longer pass silently when their files are missing.

## [0.2.1] - 2026-07-13

### Fixed

- README Python quick-start: `display_width("Hello")` is 5, not 10; added CJK width example.

[0.2.1]: https://github.com/aguywithai/uniworld/compare/v0.2.0...v0.2.1

## [0.2.0] - 2026-05-04

### Summary

- Minor release: Unicode 17.0 UCD alignment, expanded publishing prep (GitHub Actions release workflow, CI UCD fetch), and version alignment across Rust, Python, VS Code, PowerShell, and npm metadata.

### Details

- CI can download pinned UCD conformance files before `cargo test` (see `_development/scripts/download_ucd_tests.sh`).
- Release workflow (`.github/workflows/release.yml`) runs tests on tag `v*` and publishes when registry secrets are set.

[0.2.0]: https://github.com/aguywithai/uniworld/compare/v0.1.0...v0.2.0
