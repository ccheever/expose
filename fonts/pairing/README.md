# Lilt v8 + Exposure Sans Original 07

Matched before/after compositions for the September 2026 drawing pass:

- [Light proof](pairing-light.png)
- [Dark proof](pairing-dark.png)
- [Browser gallery](index.html)

Each sheet places **Lilt v7 + Sans Original 06** on the left and the new
**Lilt v8 + Sans Original 07** candidates on the right. Text, sizes, colours,
and roles match. Lilt carries the clock, welcome, and critical-action title;
Sans carries the body, controls, and routine settings. The bottom rows put
this pass's changes back into words: Lilt's `%`, `A.` and guillemets, and
Sans's plain `l`, punctuation and parentheses at reading sizes.

These are HarfBuzz / unhinted FreeType compositions with native kerning,
zero added tracking, and real static weights. They are not device screenshots
or evidence of physical-device legibility. Each family's evidence includes
its own shipping-renderer proofs and glyph checks:

- [Exciting Lilt v8](../exciting-lilt/README.md)
- [Exposure Sans Original 07](../exposure-sans/original-07/README.md)
- Preserved baselines: [Lilt v7](../exciting-lilt/versions/v7/README.md),
  [Sans Original 06](../exposure-sans/original-06/README.md)

Both families are original drawings under MIT. This specimen uses no
Inter-derived fonts. [inputs.json](inputs.json) records the exact binaries.
The [font-feel app](../../apps/font-feel/README.md) loads the new candidates
for interactive phone layouts.

Regenerate from the repository root with the font toolchain:

```sh
.venv/fonts/bin/python scripts/fonts/proof_lilt_sans_pairing.py
```

Use `--out /tmp/pairing-check` to verify a fresh rendering without replacing
the checked-in sheets. The script checks font revisions, missing glyphs, and
text/image bounds before writing the proofs.
