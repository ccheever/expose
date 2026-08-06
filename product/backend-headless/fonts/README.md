# Embedded Exposure Sans faces

**Exposure Sans is a modified version of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and
contributors and released under the SIL Open Font License 1.1.** Inter is the
work these files are built from; Expose's changes are refinements on top of it.
The full license and the upstream copyright notice are in `OFL.txt`, which must
ship wherever these binaries ship. See [LLP 0158](../../../llp/0158-derived-typeface-attribution.principle.md).

LLP 0157 rung 2 embeds two static Exposure Sans instances in the headless
renderer so the static stage0 payload never reads a host or phone filesystem:

- `ExposureSans-Regular.ttf` (weight 400), 443,436 bytes, copied from
  `fonts/exposure-sans/build/static/ExposureSans-Regular.ttf`
- `ExposureSans-Bold.ttf` (weight 700), 450,524 bytes, copied from
  `fonts/exposure-sans/build/static/ExposureSans-Bold.ttf`

The total uncompressed payload cost is 893,960 bytes. These are the two weights
the admitted Exact counter actually requests. Other CSS weights select the
nearest embedded instance; a later text stack can replace that quantization
with a variable `wght` axis.

<!-- @ref LLP 0157#2-real-text — filesystem-independent CPU text payload -->
<!-- @ref LLP 0092#decision — Exposure Sans is the system UI face -->
