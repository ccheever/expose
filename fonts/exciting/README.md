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

Current build: **v9** (2026-09-12), tidying the `2 4 e` terminals after the
v8 curve refinement.
[Before/after comparison](./handoff/terminal-review-v9.html) ·
[TTF](./handoff/Exciting-Regular-v9.ttf) ·
[shipping-renderer specimen](./handoff/terminal-specimen-v9.png).

## Layout

```
skeletons/        stroke skeletons — the authored source (original drawing)
config/           build-config.json: knobs, ranges, ladder, inventory, spacing
candidates/       knob-override specs for tournament candidates
build/            generated UFO + binaries (gitignored)
harness/          rendered specimen grids (gitignored)
tournament/       ballots and results per round
decisions.md      the frozen-knob log — every value with its rationale
handoff/          Stage 2 designer package, assembled when Stage 1 is done
```

## Hard limits

- Size floor **17px**. Below that Exciting is not rendered, not tested, and
  its use is a design-system lint error.
- Use sites are the rationed list in LLP 0159. Not general headings, not list
  titles, not anything that appears more than a few times per session.
