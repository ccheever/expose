# Exposure Sans

**Exposure Sans is a modified version of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and
contributors and released under the [SIL Open Font License 1.1](https://scripts.sil.org/OFL).**

The letterforms are derived from Inter. Expose contributes naming, integration,
weight and optical-size selection, and rasterization. The product uses V2,
which scales the Inter-derived outlines and remaps optical sizes. That
credit is required on every surface that names this font, and the build enforces
it — see [LLP 0158](../../llp/0158-derived-typeface-attribution.principle.md).
The upstream license ships as `build/OFL.txt` alongside the binaries and must
travel with them wherever they go.

The separately named **[Exposure Sans Original 10](original-10/README.md)**
is an independent drawing under MIT. It adds Vietnamese, modern/polytonic Greek,
core Cyrillic and a full italic family, with four editable UFO masters. 10 is
Original 09 with the capital sharp s `ẞ` and the rupee sign `₹` drawn.
[Original 09](original-09/README.md) caught the heavy masters up: Bold Greek
`Λ Δ ζ ξ ς`, the remaining diagonals and several marks gained the family's
weight. It also spaced `j`, `її` and `γγ`, kerned `VO`, `D` and `x`
symmetrically, and added a figure colon, case forms and the missing currency
signs. [Original 08](original-08/README.md) (07 with the footed `l` restored),
[Original 07](original-07/README.md), [Original 06](original-06/README.md),
[Original 05](original-05/README.md), [Original 04](original-04/README.md) and
[Original 03](original-03/README.md) remain preserved with their editable
sources, binaries and evidence. The same pass added
[small-size vertical fitting](original-08/README.md#small-sizes) to Expose's
own rasterizer.
V2 remains embedded in the product.

This directory is the tracked workspace for [LLP 0096](../../llp/0096-exposure-sans-implementation-plan.plan.md).
The design brief is [LLP 0092](../../llp/0092-exposure-sans-system-font.rfc.md);
the method for converging it is [LLP 0160](../../llp/0160-parametric-type-design-and-tournament-evaluation.plan.md).

## Tracked here

- `config/build-config.json` — repo-local settings for the build.
- `specimens/` — browser-viewable proofing assets pointing at generated fonts.
- `versions/` — preserved V1, the V2 working baseline, the V3 proportion study,
  and the [V4 upright/italic refinement candidate](versions/V4.md),
  with reproducible binaries, OFL, and [an interactive comparison](versions/index.html).
- `original-10/` — current original-drawing multilingual candidate and editable
  sources; `original-09/` is preserved as its comparison baseline, followed by
  `original-08/`, `original-07/`, `original-06/`, `original-05/`, `original-04/`, `original-03/`
  and `original-02/`; `original/` is superseded.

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

As of 2026-09-12 the owner selected **V2 as the working baseline**. The CPU
product renderer embeds the exact `versions/ExposureSans-V2.ttf` binary
(884,384 bytes), with real weights 100–900 and logical optical sizes 14–32.
Its regular text-master x-height is 1097/2048 and cap height 1466/2048.
Fractional positions and device-scale outlines are rasterized directly.
V1 remains preserved, and V3 remains a study. August's isolated lowercase
experiments remain historical evidence, not a prohibition on this choice.

[Compare the versions](versions/index.html), now opening on V4 for review.
V4 adds optical spacing, stronger caption strokes, small punctuation/pair
adjustments and a genuine matching italic. V2 remains the embedded baseline.
Rebuild V1–V3 with `.venv/fonts/bin/python scripts/fonts/build_exposure_versions.py`
and V4 with `.venv/fonts/bin/python scripts/fonts/build_exposure_v4.py`.
The older `build_exposure_sans.py` command above rebuilds the upstream-derived
source package; it does not select the working product baseline.

[The preserved V1 before/after UI renders](../../docs/text-rasterization-samples/quiet-ui/index.html)
show the original integration pass at 1× and 2× in light and dark themes. The optional native system-font view is
San Francisco on macOS, a direction reference only. Reproduce the product
renders at tag `exposure-sans-quiet-v1` with
`.venv/fonts/bin/python scripts/fonts/render_quiet_ui_comparison.py`.

See LLP 0092 § Quiet UI comparison for the policy and evidence limits, and
`decisions.md` for the previous outline experiments.
