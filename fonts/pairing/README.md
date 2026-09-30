# Lilt v10 + Exposure Sans Original 10

Matched before/after compositions for the September 2026 drawing pass:

- [Light proof](pairing-light.png)
- [Dark proof](pairing-dark.png)
- [Browser gallery](index.html)
- [Phone-resolution screens](#phone-resolution-screens)

Each sheet places **Lilt v9 + Sans Original 09** on the left and
**Lilt v10 + Sans Original 10** on the right. Text, sizes, colours and roles
match. Lilt carries the clock, welcome and critical-action title; Sans
carries the body, controls and routine settings.

The change to look for is Lilt's weight. v10's lowercase carries 0.572 ink
density, against v9's 0.505 and Sans 10 Bold's 0.562. A 28–36 px Lilt title
and a 17 px Lilt action now render at Sans Bold's colour; v9 sat just below
Sans Semibold. The Sans rows match on both sides, because Original 10 only
adds `ẞ` and `₹`. Those characters appear in
[Sans 10's own specimen](../exposure-sans/original-10/README.md) and in the
phone screens below.

These are HarfBuzz / unhinted FreeType compositions with native kerning,
zero added tracking and real static weights. They are not device screenshots
or evidence of physical-device legibility. Each family's evidence includes
its own shipping-renderer proofs and glyph checks:

- [Exciting Lilt v10](../exciting-lilt/README.md)
- [Exposure Sans Original 10](../exposure-sans/original-10/README.md)
- Preserved baselines: [Lilt v9](../exciting-lilt/versions/v9/README.md),
  [Sans Original 09](../exposure-sans/original-09/README.md)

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

## Phone-resolution screens

[Lock screen](phone/lock.png) · [Alerts](phone/alerts.png) ·
[Settings](phone/settings.png) · [Inputs and choices](phone/screens.json)

Three screens at a Nothing Phone (4a) Pro panel's full resolution, 1260 × 2800
at 3 device pixels per logical pixel. The UI sizes are logical: 12–17 px text,
a 28 px alert title and a 104 px clock. Expose's own rasterizer (the font
harness) draws every text run at device resolution, with Lilt's display
tracking keyed to the logical size.

The lock-screen clock uses Lilt Semibold, and titles and a dialog's single
primary action use Lilt Bold, following LLP 0159's suggested use. Both follow
the display rule in LLP 0006 and LLP 0159: Lilt only when Lilt covers every
character, otherwise the whole string in Sans at the same weight. The
Vietnamese dialog shows the fallback, since Lilt has `à` but not `ừ`.
`screens.json` records each choice and the font hashes.

Viewed at one image pixel per device pixel, these are what the panel would
show. They are not photographs of a phone.

```sh
.venv/fonts/bin/python scripts/fonts/proof_phone_screens.py
```
