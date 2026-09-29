# Lilt v9 + Exposure Sans Original 09

Matched before/after compositions for the September 2026 drawing pass:

- [Light proof](pairing-light.png)
- [Dark proof](pairing-dark.png)
- [Browser gallery](index.html)

Each sheet places **Lilt v8 + Sans Original 08** on the left and
**Lilt v9 + Sans Original 09** on the right. Text, sizes, colours and roles
match. Lilt carries the clock, welcome, and critical-action title;
Sans carries the body, controls, and routine settings. The display detail
shows Lilt v9's baseline colon and lower fences in "Error: storage full
(2 GB left)", its `j`, and `VO` kerning. The Sans rows show 09's figure
colon in "9:41" and, in Bold, the corrected Greek, Ukrainian `її` and
Vietnamese horns.

These are HarfBuzz / unhinted FreeType compositions with native kerning,
zero added tracking, and real static weights. They are not device screenshots
or evidence of physical-device legibility. Each family's evidence includes
its own shipping-renderer proofs and glyph checks:

- [Exciting Lilt v9](../exciting-lilt/README.md)
- [Exposure Sans Original 09](../exposure-sans/original-09/README.md)
- Preserved baselines: [Lilt v8](../exciting-lilt/versions/v8/README.md),
  [Sans Original 08](../exposure-sans/original-08/README.md)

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
