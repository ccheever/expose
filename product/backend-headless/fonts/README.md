# Embedded Exposure Sans faces

**Exposure Sans is a modified version of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and
contributors and released under the SIL Open Font License 1.1.** Inter is the
work these files are built from; Expose's changes are refinements on top of it.
The full license and the upstream copyright notice are in `OFL.txt`, which must
ship wherever these binaries ship. See [LLP 0158](../../../llp/0158-derived-typeface-attribution.principle.md).

The CPU product renderer embeds `ExposureSansVariable.ttf`, copied without
outline changes from `fonts/exposure-sans/build/ExposureSansVariable.ttf`.
Its uncompressed payload cost is **878,436 bytes**, 15,524 fewer than the old
Regular/Bold pair. Weight uses the requested 100–900 value; optical size is
logical text size clamped to 14–32, independent of device scale. Both shaping
and rasterization use those same coordinates.

The old `ExposureSans-Regular.ttf` and `ExposureSans-Bold.ttf` are retained as
static regression/comparison fixtures; they are not embedded by the product
renderer. `OFL.txt` accompanies all three binaries. The variable face passes
the existing build's name-table attribution gate.

<!-- @ref LLP 0157#2-real-text — filesystem-independent CPU text payload -->
<!-- @ref LLP 0092#quiet-ui-comparison — variable weight and size policy -->
