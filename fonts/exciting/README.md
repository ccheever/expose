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

Current build: **v17** (2026-09-29), **Exciting Black**, `Version 0.170`.
The original Exciting has continuous lowercase shoulders, refined apertures
and joins, clearer accents and local forms, and an oblique, flowing section
sign. A shorter j hook and a measured clearance pass protect difficult pairs
through the full display tracking allowance. OpenType `case`, `mark`, `mkmk`,
GDEF and dot removal make the Latin accents portable beyond precomposed text.
The frozen proportions, Black weight, 710 cap alignment with Exposure Sans
Original 08, and tabular clocks remain intact.

[**Compare v16 and v17**](./handoff/review-v17.html) ·
[v17 TTF](./handoff/Exciting-Black-v17.ttf) ·
[WOFF2](./handoff/Exciting-Black-v17.woff2) ·
[editable sources](./handoff/Exciting-v17-sources.zip) ·
[rebuild and usage](./handoff/REBUILD-v17.md) ·
[native context](./handoff/review-context-v17.png).

**Preserved:** [v16 binary](./handoff/Exciting-Black-v16.ttf),
[complete v16 source snapshot](./handoff/Exciting-v16-sources.zip),
[hash manifest](./handoff/preserved-v16.json), and
[v16 comparison](./handoff/review-v16.html). Earlier versioned fonts remain.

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
.venv/fonts/bin/python -B scripts/fonts/exciting/v17_selftest.py --font fonts/exciting/handoff/Exciting-Black-v17.ttf
.venv/fonts/bin/python -B scripts/fonts/exciting/v17_marks_selftest.py --font fonts/exciting/handoff/Exciting-Black-v17.ttf
.venv/fonts/bin/python -B scripts/fonts/exciting/v17_package_selftest.py --rebuild
.venv/fonts/bin/python -B scripts/fonts/exciting/gates.py --font fonts/exciting/handoff/Exciting-Black-v17.ttf --stages stage_control,stage_core,stage_caps,stage_digits,stage_punct,stage_accents,stage_extended,stage_v16_punct,stage_v16_forms,stage_latin_ext --counter-fit vertical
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
