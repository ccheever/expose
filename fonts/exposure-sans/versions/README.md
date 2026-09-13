# Exposure Sans — preserved versions

**Derived from [Inter](https://github.com/rsms/inter), © 2016 The Inter Project
Authors, created by Rasmus Andersson and contributors, under SIL OFL 1.1.**
Keep the accompanying [OFL.txt](OFL.txt) with every font distribution.

[Open the comparison](index.html). **V2 is the owner-selected working baseline
and the product font as of 2026-09-12.** **[V4](V4.md) is the new refinement
candidate**, with upright and genuine italic fonts; the comparison opens on V4.
V1 is the saved original, and V3 is the “two steps further” study. These are actual variable font binaries with
separate family and PostScript names. No Apple outlines or font files are included.

| Version | File | Proportional scale | Source optical range mapped onto exposed 14–32 |
| --- | --- | --- | --- |
| V1, saved original | `ExposureSans-QuietV1.ttf` | 100% | 14–32 |
| V2, working baseline | `ExposureSans-V2.ttf` | 2015/2048 ≈ 98.39% | 14.75–29.5 |
| V3, two steps | `ExposureSans-V3.ttf` | 1983/2048 ≈ 96.83% | 15.5–27 |
| V4, refinement candidate | `ExposureSans-V4.ttf`, `ExposureSans-V4Italic.ttf` | V2 proportions | V2 range plus a new caption master at 11 |

The transform scales outlines, variation deltas, advances, kerning and mark
anchors together. It preserves Inter's coordinated optical designs, with a
gentler change across sizes. It does not independently compress lowercase
letters, thin just their crossbars, or substitute stylistic alternates.
V1–V3 retain `wght` 100–900, exposed `opsz` 14–32, glyph coverage and OpenType
features. V4 extends `opsz` to 11–32 and includes italic. V4's release audit
also found unresolved named-instance labels in preserved V2; V4 reconstructs
its own complete Text/Display weight menu without rewriting the saved copies.

At weight 400, the cap height changes from 0.72754 em (V1), through 0.71582
(V2), to 0.70459 (V3). At the smallest optical size, x-height changes from
0.54590 through 0.53564 to 0.52637. Local measurements of SFNS.ttf at weight
400, optical size 17 give cap height 0.70459 and x-height 0.52637. SF's default
optical size 28 is a different reference: its x-height is 0.50781. V3 reaches
0.50732 at its display endpoint. Intermediate sizes are an approximation;
these measurements do not establish a San Francisco clone or improved reading.

Spacing also scales, so small text is more compact than SF Text in some
passages. This is a proportional study, not an exact spacing match or a
redrawing of SF's distinctive glyphs. Small 1× labels need particular attention
because reduced letterforms change pixel coverage. No new hinting is added.

## Preservation and return path

The V1 file is an exact copy of the previously embedded font, SHA-256:

`0f0b1c0d12a6b11bbad276303b244180d3d9c3d05473174c6d84a5b6b432928a`

Git tag **`exposure-sans-quiet-v1`** preserves the whole font/renderer state
at `1b04fef750256e9e779100f9889e41626120508f`. The original before/after
comparison remains at `docs/text-rasterization-samples/quiet-ui/index.html`.
The four V1 images here reproduce its “after” images pixel for pixel.

To deliberately return the product font to preserved V1, from the repo root:

```sh
cp fonts/exposure-sans/versions/ExposureSans-QuietV1.ttf product/backend-headless/fonts/ExposureSansVariable.ttf
```

The current V2 selection is reproducible with:

```sh
cp fonts/exposure-sans/versions/ExposureSans-V2.ttf product/backend-headless/fonts/ExposureSansVariable.ttf
```

New refinements should start from V2 and compare against untouched V2. Keep
V1 as an additional reference. The August static candidate pipeline in
`scripts/fonts/exposure_sans/` still uses its historical upstream input;
rebase and namespace it explicitly before using it for new V2 experiments.

To inspect the full checkpoint without changing the current checkout:

```sh
git worktree add --detach /tmp/exposure-sans-quiet-v1 exposure-sans-quiet-v1
```

## Reproduction and evidence

From the repo root, use the font environment with **fontTools 4.60.2**
(`scripts/fonts/requirements.txt`), Pillow and uharfbuzz:

```sh
.venv/fonts/bin/python scripts/fonts/build_exposure_versions.py
.venv/fonts/bin/python scripts/fonts/test_build_exposure_versions.py
.venv/fonts/bin/python scripts/fonts/build_exposure_v4.py
.venv/fonts/bin/python scripts/fonts/test_exposure_v4.py
.venv/fonts/bin/python scripts/fonts/render_exposure_versions.py
python3 -m http.server 8776 --bind 127.0.0.1 --directory fonts/exposure-sans/versions
```

Open `http://127.0.0.1:8776/`. Build and render scripts accept `--output DIR`
for verification without overwriting saved artifacts. The render example
embeds the five tracked font files, not arbitrary files from that output directory.
`manifest.json` records font hashes, parameters and measured heights;
`v4-manifest.json` records V4's sources, parameters, masters and hashes;
`renders.json` records compositor inputs and all 36 image hashes.

The top comparison holds renderer, content, layout, sizes, colors and requested
weights fixed at 1×/2× in light/dark themes. Its native system reference and
editable passage use browser rendering; on macOS the native font is San
Francisco. They help visual comparison but are not compositor parity checks.

Automated geometry/shaping checks sample weight extremes and intermediate
weights across the optical range, including accented composites, Greek,
Cyrillic, kerning, mark positioning and tabular figures. Visual inspection
covers saved product renders. No human reading study, new tournament or
physical phone validation is claimed. See
[LLP 0092](../../../llp/0092-exposure-sans-system-font.rfc.md#preserved-versions-and-san-francisco-studies).
