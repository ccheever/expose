# Embedded Exposure Sans faces

**Exposure Sans is a modified version of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and
contributors and released under the SIL Open Font License 1.1.** Inter is the
work these files are built from; Expose's changes are refinements on top of it.
The full license and the upstream copyright notice are in `OFL.txt`, which must
ship wherever these binaries ship. See [LLP 0158](../../../llp/0158-derived-typeface-attribution.principle.md).

The CPU product renderer embeds `ExposureSansVariable.ttf`, an exact copy of
the owner-selected working baseline `fonts/exposure-sans/versions/ExposureSans-V2.ttf`.
V2 scales the Inter-derived V1 by 2015/2048 and remaps its source optical
range 14.75–29.5 onto exposed 14–32. Its uncompressed payload cost is
**884,384 bytes**, 9,576 fewer than the old Regular/Bold pair.
Weight uses the requested 100–900 value; optical size is
logical text size clamped to 14–32, independent of device scale. Both shaping
and rasterization use those same coordinates.

The old `ExposureSans-Regular.ttf` and `ExposureSans-Bold.ttf` are retained as
static regression/comparison fixtures; they are not embedded by the product
renderer. `OFL.txt` accompanies all three binaries. The variable face passes
the existing build's name-table attribution gate.

V1 and V3 remain preserved under `fonts/exposure-sans/versions/`, with
reproduction and return instructions. Rebuilding the upstream source package
under `fonts/exposure-sans/build/` does not select or replace the product font.

<!-- @ref LLP 0157#2-real-text — filesystem-independent CPU text payload -->
<!-- @ref LLP 0092#quiet-ui-comparison — variable weight and size policy -->
<!-- @ref LLP 0092#v2-working-baseline — owner-selected font binary -->
