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

Current build: **v11** (2026-09-12), refining `K k Q 3 5`, counters, symbols,
and quote spacing, and adding kerning across 569 pairs including accented
forms. The 54 accented letters and complete printable ASCII coverage from
v10 remain. Clock widths are unchanged.
[Interactive before/after](./handoff/polish-review-v11.html) ·
[TTF](./handoff/Exciting-Regular-v11.ttf) ·
[shipping-renderer specimen](./handoff/polish-specimen-v11.png).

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
scripts/fonts/exciting/polish_selftest.py --font
fonts/exciting/handoff/Exciting-Regular-v11.ttf`.
Accent construction and normalization scope: [SPEC §12](./SPEC.md#12-accent-composition).
Kerning requires shaping: it works in browsers, while the app's current
per-character text path still uses only the base advances.

## Hard limits

- Size floor **17px**. Below that Exciting is not rendered, not tested, and
  its use is a design-system lint error.
- Use sites are the rationed list in LLP 0159. Not general headings, not list
  titles, not anything that appears more than a few times per session.
