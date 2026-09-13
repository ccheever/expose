# Exposure Sans

**Exposure Sans is a modified version of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and
contributors and released under the [SIL Open Font License 1.1](https://scripts.sil.org/OFL).**

The letterforms are derived from Inter. Expose contributes naming, integration,
weight and optical-size selection, and rasterization. The product retains
Inter's outlines; separate V2/V3 studies scale them and remap optical sizes. That
credit is required on every surface that names this font, and the build enforces
it — see [LLP 0158](../../llp/0158-derived-typeface-attribution.principle.md).
The upstream license ships as `build/OFL.txt` alongside the binaries and must
travel with them wherever they go.

This directory is the tracked workspace for [LLP 0096](../../llp/0096-exposure-sans-implementation-plan.plan.md).
The design brief is [LLP 0092](../../llp/0092-exposure-sans-system-font.rfc.md);
the method for converging it is [LLP 0160](../../llp/0160-parametric-type-design-and-tournament-evaluation.plan.md).

## Tracked here

- `config/build-config.json` — repo-local settings for the build.
- `specimens/` — browser-viewable proofing assets pointing at generated fonts.
- `versions/` — preserved V1 and separately named V2/V3 proportion studies,
  with reproducible binaries, OFL, and [an interactive comparison](versions/index.html).

## Generated locally, ignored by git

- `src/` — Inter source packages, copied and renamed as the working source tree.
- `build/` — built variable and static binaries, plus `OFL.txt`.
- `reports/` — validation output: metric snapshots, attribution checks,
  fontbakery logs.

## Build

```sh
python3 scripts/fonts/build_exposure_sans.py
```

Fetches Inter into `vendor/inter`, copies and renames the source, builds
variable and static faces, and validates naming, glyph coverage, metrics, and
tabular-figure behavior. **The build fails if any face does not credit The Inter
Project Authors.**

## Current state

As of 2026-09-12 the CPU product renderer embeds the existing variable face,
with true requested weights 100–900 and optical size selected from logical text
size, clamped to 14–32. Fractional positions and device-scale outlines are
rasterized directly. No custom outline transform is the product default; the text master
retains Inter's x-height of 1118/2048. The old 0.527 target was tested and
rejected in August, not left unstarted.

[Compare the actual before/after UI renders](../../docs/text-rasterization-samples/quiet-ui/index.html)
at 1× and 2× in light and dark themes. The optional native system-font view is
San Francisco on macOS, a direction reference only. Reproduce the product
renders with `.venv/fonts/bin/python scripts/fonts/render_quiet_ui_comparison.py`.

See LLP 0092 § Quiet UI comparison for the policy and evidence limits, and
`decisions.md` for the previous outline experiments.
