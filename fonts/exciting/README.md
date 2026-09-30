# Exciting

**Exciting is original drawing.** It is *inspired by* Susan Kare's Chicago and
**derived from nothing**: no Chicago outlines or bitmaps, no Charcoal, no
ChicagoFLF or other clones, no autotraced screenshots, no third-party font data
of any kind anywhere in this directory or in this pipeline's inputs. It carries
no derivation claim and must not acquire one by accident. Per
[LLP 0158](../../llp/0158-derived-typeface-attribution.principle.md),
inspiration is a different and lesser claim than derivation. The provenance
gate (`scripts/fonts/exciting/provenance.py`) enforces this mechanically.

Exciting is Expose's display typeface: heavy, compact, confident, rationed to
the few moments the system genuinely needs attention. The text counterpart is
Exposure Sans, which is designed to have no personality at all — Exciting is
where all of it lives.

- **Brief:** [LLP 0159](../../llp/0159-exciting-display-typeface.rfc.md)
- **Process:** [LLP 0164](../../llp/0164-exciting-build-runbook.plan.md)
- **Evaluation machinery:** [LLP 0160](../../llp/0160-parametric-type-design-and-tournament-evaluation.plan.md)
- **Skeleton format / expansion semantics:** [SPEC.md](./SPEC.md)

Current build: **v18** (2026-09-29), **Exciting Black**, `Version 0.180`.
Symbols carry letter weight (arrows, `%`, new `↔ ‰`), `A Æ ð @ 8 ª £ ~` are
redrawn, `i j` dots are round like every other dot and `r` ends level.
Capitals get their own sidebearings, a wider word space between capital words
and capital-height colon, middle dot and inverted marks, all chosen by default
`calt`. Kerning is solved to measured targets, and Latin-1 is complete apart
from the default-ignorable soft hyphen, with U+2010/U+2011 so "Wi‑Fi" stays in
Exciting. The frozen proportions, Black weight, 710 caps and tabular clocks
remain.

The **bitmap strike** proposed in LLP 0159 is prototyped: 12, 18 and 24 ppem
strikes drawn on the grid from the skeletons and hand-finished, embedded in
`handoff/strike/Exciting-Black-v18-bitmap.ttf`, with per-size JSON and sprite
atlases for the bootloader. See the [proof page](./handoff/strike/strike-proof.html),
`decisions.md` (v18 bitmap strike) and [SPEC.md §17](./SPEC.md). The outline
font is unchanged by it.

[**Compare v17 and v18**](./handoff/review-v18.html) ·
[v18 TTF](./handoff/Exciting-Black-v18.ttf) ·
[WOFF2](./handoff/Exciting-Black-v18.woff2) ·
[editable sources](./handoff/Exciting-v18-sources.zip) ·
[rebuild and usage](./handoff/REBUILD-v18.md) ·
[native context](./handoff/review-context-v18.png).

**Preserved:** [v17 binary](./handoff/Exciting-Black-v17.ttf),
[complete v17 source package](./handoff/Exciting-v17-sources.zip),
[hash manifest](./handoff/preserved-v17.json) and
[v17 comparison](./handoff/review-v17.html); v16 and earlier as before.

## Alternate concept

[**Exciting Lilt**](../exciting-lilt/README.md) is a separate, original drawing
from the owner’s 2026-09-14 fresh-concept brief: rounder, gently flared, and
more open. [Compare the concepts](../exciting-lilt/specimen.html). It does not
replace Exciting or reuse its skeletons.

## Layout

```
skeletons/        stroke skeletons — the authored source (original drawing)
accents/          original marks and versioned optical variants
config/           build-config.json: knobs, ranges, ladder, inventory, spacing
candidates/       knob-override specs for tournament candidates
build/            generated UFO + binaries (gitignored)
harness/          rendered specimen grids (gitignored)
tournament/       ballots and results per round
decisions.md      the frozen-knob log — every value with its rationale
handoff/          Stage 2 designer package, assembled when Stage 1 is done
```

Current regression checks (from the repo root):

```sh
.venv/fonts/bin/python -B scripts/fonts/exciting/v18_selftest.py --font fonts/exciting/handoff/Exciting-Black-v18.ttf
.venv/fonts/bin/python -B scripts/fonts/exciting/v17_marks_selftest.py --font fonts/exciting/handoff/Exciting-Black-v18.ttf
.venv/fonts/bin/python -B scripts/fonts/exciting/v18_package_selftest.py --rebuild
.venv/fonts/bin/python -B scripts/fonts/exciting/v17_package_selftest.py --rebuild
.venv/fonts/bin/python -B scripts/fonts/exciting/gates.py --font fonts/exciting/handoff/Exciting-Black-v18.ttf --stages stage_control,stage_core,stage_caps,stage_digits,stage_punct,stage_accents,stage_extended,stage_v16_punct,stage_v16_forms,stage_latin_ext,stage_v18 --counter-fit vertical
.venv/fonts/bin/python -B scripts/fonts/exciting/v17_selftest.py --font fonts/exciting/handoff/Exciting-Black-v17.ttf
.venv/fonts/bin/python -B scripts/fonts/exciting/counter_refinement_selftest.py --font fonts/exciting/handoff/Exciting-Regular-v15.ttf
.venv/fonts/bin/python -B scripts/fonts/exciting/stacked_counter_selftest.py --font fonts/exciting/handoff/Exciting-Regular-v15.ttf
```

Earlier version-specific `*_selftest.py` files retain their historical
contracts; v14's optical check explicitly selects e/o for its gate.
The broad `selftest.py` passes the default and thin-square builds, then
still fails on the documented [heavy-round B fixture](../../issues/20260812-selftest-heavy-round-B-does-not-build.md).
Accent construction and normalization scope: [SPEC §12](./SPEC.md#12-accent-composition).
Renderer checks: `cargo test --offline -p expose-backend-headless --features
font-harness`. The app still embeds Exposure Sans; the harness loads Exciting
through the same shaping/rasterization path, and `render_harness.py
--tracking display` (or `review_sheets.py`) applies the display tracking
rule the app will use at Exciting's use sites.

## Hard limits

- Size floor **17 logical pixels**. `RuntimeFont::display_or_fallback` chooses
  Exposure Sans below the floor or for incomplete shaped-string coverage.
  Callers must use this selection at display use sites; the app still embeds
  Exposure Sans.
- Combining stacks require line height for the actual ink; the normal metrics
  enclose encoded glyphs, not arbitrarily tall stacks.
- Use sites are the rationed list in LLP 0159. Not general headings, not list
  titles, not anything that appears more than a few times per session.
