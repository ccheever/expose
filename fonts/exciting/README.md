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

Current build: **v14** (2026-09-13): a more open `e`, a two-story `æ`
that is distinct from `œ`, squarer `s/S` sweeps, and a smoother, slightly
lighter `g` descender. Related accents, `œ`, and `$` inherit the changes.
The 17px counter gate now checks 16 fractional x/y positions: `e`'s minimum
rises from 6px² in v13 to 8px² in v14, with the threshold unchanged.
Eleven outlines change; all advance widths, GPOS kerning, clock widths,
coverage (184 mapped characters), line metrics, and global knobs are preserved.
[Interactive before/after](./handoff/optical-review-v14.html) ·
[TTF](./handoff/Exciting-Regular-v14.ttf) ·
[shipping-renderer ladder](./handoff/optical-specimen-v14.png).
Previous: [v13](./handoff/legibility-review-v13.html), preserved alongside.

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

Current regression checks: `.venv/fonts/bin/python
scripts/fonts/exciting/optical_selftest.py --font
fonts/exciting/handoff/Exciting-Regular-v14.ttf` and `.venv/fonts/bin/python
scripts/fonts/exciting/phase_selftest.py --font
fonts/exciting/handoff/Exciting-Regular-v14.ttf` (run from the repo root). Each earlier `*_selftest.py` pins its own
version's scope against its predecessor and stays as history.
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
