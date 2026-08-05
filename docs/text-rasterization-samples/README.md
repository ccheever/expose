# LLP 0157 rung 2 text samples

Exposure Sans is a modified version of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, used under the SIL Open Font
License 1.1 (LLP 0158). The type shown in these samples is Inter's design.

These host-rendered PNGs exercise the opt-in Exposure Sans CPU path in
`product/backend-headless`:

- `exposure-sans-specimen.png` covers UI-label sizes, the embedded Regular and
  Bold weights, paragraph text, light UI, and white-on-blue text.
- `exposure-sans-exact-counter.png` shows the 320x240 Exact counter composition
  with the rung-2 renderer selected.

Regenerate them with:

```sh
python3 scripts/render-rung2-text-samples.py
```

The renderer uses grayscale antialiasing and linear-light blending. It does not
shape complex scripts, apply the Unicode bidirectional algorithm, enable
advanced OpenType ligatures, perform font fallback, or execute TrueType
hinting. These are evidence for the interim CPU rung, not a replacement for
LLP 0006's eventual text stack.

<!-- @ref LLP 0157#2-real-text — owner-viewable rendered evidence -->
