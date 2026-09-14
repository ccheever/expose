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

Current build: **v15** (2026-09-14): more open triangular `A/4` counters
and better balanced `B/8` bowls. At 17px across 16 fractional positions,
`A/4` minima rise from 2 to 4px²; B's upper/lower counters from 3/7 to
8/8px²; 8's from 6/4 to 9/8px², in both polarities. Each stacked counter
is now gated independently. The existing e/o floor stays at 8px².
Ten interiors change, including six accented As; all exterior geometry,
bearings, advances, kerning, clock widths, 184-character coverage, line
metrics and global knobs are preserved.
[Interactive before/after](./handoff/counter-review-v15.html) ·
[TTF](./handoff/Exciting-Regular-v15.ttf) ·
[alert and clock proofs](./handoff/counter-context-v15.png) ·
[shipping-renderer ladder](./handoff/counter-specimen-v15.png).
Previous: [v14](./handoff/optical-review-v14.html), preserved alongside.

## Alternate concept

[**Exciting Lilt**](../exciting-lilt/README.md) is a separate, original drawing
from the owner’s 2026-09-14 fresh-concept brief: rounder, gently flared, and
more open. [Compare the concepts](../exciting-lilt/specimen.html). It does not
replace v15 or reuse its skeletons.

## Layout

```
skeletons/        stroke skeletons — the authored source (original drawing)
accents/          seven shared original mark skeletons for Latin composition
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

- Size floor **17px**. Below that Exciting is not rendered, not tested, and
  its use is a design-system lint error.
- Use sites are the rationed list in LLP 0159. Not general headings, not list
  titles, not anything that appears more than a few times per session.
