# Embedded Exposure Sans faces

LLP 0157 rung 2 embeds two static Exposure Sans instances in the headless
renderer so the static stage0 payload never reads a host or phone filesystem:

- `ExposureSans-Regular.ttf` (weight 400), 440,404 bytes, copied from
  `fonts/exposure-sans/build/static/ExposureSans-Regular.ttf`
- `ExposureSans-Bold.ttf` (weight 700), 447,460 bytes, copied from
  `fonts/exposure-sans/build/static/ExposureSans-Bold.ttf`

The total uncompressed payload cost is 887,864 bytes. These are the two weights
the admitted Exact counter actually requests. Other CSS weights select the
nearest embedded instance; a later text stack can replace that quantization
with a variable `wght` axis.

The files are derivatives of Inter and remain licensed under the SIL Open Font
License in `OFL.txt`.

<!-- @ref LLP 0157#2-real-text — filesystem-independent CPU text payload -->
<!-- @ref LLP 0092#decision — Exposure Sans is the system UI face -->
