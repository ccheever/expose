# Exposure Sans

This directory holds the tracked workspace for LLP 0096.

What is tracked here:

- `config/build-config.json` - repo-local settings for the Exposure Sans build.
- `specimens/` - browser-viewable proofing assets that point at generated font files.

What is generated locally and ignored by git:

- `src/` - copied and renamed Inter source packages used as the working source tree.
- `build/` - built variable and static font binaries.
- `reports/` - validation output, including metric snapshots and fontbakery logs.

The current implementation focuses on the executable parts of LLP 0096:

- fetch the upstream Inter source into `vendor/inter`
- copy and rename the source into `fonts/exposure-sans/src`
- build Exposure Sans variable fonts and static TTF fallbacks
- validate naming tables, glyph coverage, metrics, and tabular-figure behavior

Phase 1 metric tuning is intentionally left configurable rather than hard-coded because the repo still does not define the compositor grid module that LLP 0096 depends on.
