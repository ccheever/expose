# LLP 0165: Exposure Serif Build Runbook

**Type:** Plan
**Status:** Draft
**Systems:** Typography, Build Tooling
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-12
**Related:** LLP 0006, LLP 0092, LLP 0094, LLP 0096, LLP 0158, LLP 0160, LLP 0164

## Attribution

**Exposure Serif is a modified version of [Source Serif 4](https://github.com/adobe-fonts/source-serif),
copyright Adobe, released under the SIL Open Font License 1.1.** Every step
below operates on Source Serif's outlines and inherits the obligations in
[LLP 0158](./0158-derived-typeface-attribution.principle.md) on exactly the
terms Exposure Sans already meets — name-table credit, bundled license, credit
on every naming surface, and a build gate that fails without it.

**Charter is a design target and contributes no outline data.** It is credited
as inspiration, which is the lesser claim. This is a design choice, not a legal
firewall: Charter is permissively licensed and could legitimately be sampled. If
that ever happens it moves to the derivation column and gets full credit.

## What this document is

The **executable process** for Exposure Serif. The brief and the numeric targets
are [LLP 0094](./0094-exposure-serif-quiet-screen-serif.rfc.md); the method is
[LLP 0160](./0160-parametric-type-design-and-tournament-evaluation.plan.md);
this is what you actually do.

**This is the third face through the pipeline and the second in transform-stack
mode**, so this document is deliberately short. Where the process is identical
to [LLP 0096](./0096-exposure-sans-implementation-plan.plan.md), it says so and
does not repeat it. Only the serif-specific parts are spelled out.

| Inherited unchanged from LLP 0096 | Serif-specific, defined here |
|---|---|
| Environment and toolchain | Vendoring and measuring Source Serif (Part 2) |
| Candidate-as-knob-spec model, id hashing | The serif knob set (Part 4) |
| Build → gate → render → judge → freeze loop | The contrast corridor gates (Part 5) |
| Decision-log format and freezing discipline | Reading-ladder harness and long-form specimens (Part 6) |
| Attribution gate mechanics | Anchor set and question set (Part 7) |

## Prerequisites

1. **LLP 0096 Phase 0 complete** — the rasterizer contract (vertical grid
   fitting, stem darkening, gamma-correct coverage). LLP 0094 § Sequencing
   explains why this binds harder for the serif than for the sans: contrast is
   this face's central design lever, and grid fitting and stem darkening change
   exactly what contrast decisions depend on at 14–18px. Tuning before Phase 0
   means tuning twice.
2. **Shared tooling promoted** — see Part 1.
3. **`issues/20260812-counter-area-floor-gate-not-enforcing.md` closed** — the
   serif's critical gate is the same shape as the broken one. See Part 5.

The **x-height match is the exception** and does not wait on any of this. It is
required for pairing with Exposure Sans regardless of path, and it is one knob.
Do it when Source Serif is vendored (Part 3).

## Part 1 — Promote the shared tooling first

Exciting Stage 1 built a working pipeline in `scripts/fonts/exciting/`. Most of
it is face-agnostic and is about to have a third consumer. Promote before
starting, not after:

```
scripts/fonts/lib/          # NEW — face-agnostic
  bradley_terry.py          # from exciting/, unchanged
  make_ballots.py           # from exciting/ — pair generation, blinding, both orders
  collect_votes.py          # from exciting/ — judge invocation
  render_harness.py         # from exciting/ — parameterize the size ladder
  gates.py                  # from exciting/ — split shared gates from face-specific
  attribution.py            # NEW — extracted from build_exposure_sans.py
```

Two extractions worth doing carefully:

**`attribution.py`.** `build_exposure_sans.py` hardcodes Inter in
`ATTRIBUTION_STRINGS`, `UPSTREAM_COPYRIGHT`, and the identity/attribution nameID
split. The split and the enforcement are general; only the upstream identity is
not. Parameterize by upstream (name, copyright line, project URL, license URL)
and keep the two-class rule and the `enforce_attribution()` failure path exactly
as they are. That rule is the thing LLP 0158 exists to protect — refactor it
without loosening it, and keep the existing Exposure Sans behavior byte-identical
so the regression is visible if it isn't.

**`render_harness.py`.** Exciting's ladder is display sizes (17–96px); the
serif's is reading sizes (14–24px). Parameterize the ladder rather than forking.

What stays face-specific: `exciting/expand.py` (skeleton mode — the serif does
not use it), `exciting/provenance.py` (original-drawing firewall — the serif
needs attribution instead, which is its opposite).

## Part 2 — Stage 0: vendor and measure

```sh
git clone --depth 1 https://github.com/adobe-fonts/source-serif vendor/source-serif
python3 scripts/fonts/compute_metrics.py vendor/source-serif/... --out fonts/exposure-serif/reports/baseline.json
```

**Then populate LLP 0094's design-target table with real numbers.** That table
currently reads *measure* in the Current column, deliberately — do not fill it
from memory. Use the same script that produced LLP 0092's measurements so the
two faces are measured identically and their x-heights are comparable on the
same basis.

Measure at minimum: x-height/em, cap/em, ascender/em, descender/em, stem width,
thin-stroke width (and therefore contrast ratio), serif length, and bracket
depth. Contrast is the one to get right — it is the knob the whole brief turns on.

**Also verify, before committing to the base:** current OFL status, italic
coverage in the current release, and the variable axis range. LLP 0094 flags all
three as unverified.

## Part 3 — The x-height match (do this now)

The only work that does not wait on Phase 0.

Target: **0.527 em**, matching Exposure Sans's frozen value (LLP 0092).

Same trap as the Sans, and the module should refuse to run alone: scaling
lowercase vertically at constant advance width thins horizontal strokes while
leaving verticals untouched, which in a serif corrupts the stress angle as well
as the weight. `x_height` and `bar_weight` are applied together.

This is a single-knob change and does not need a tournament. Build it, gate it,
render it beside Exposure Sans at 16px, and confirm the two faces sit on the same
baseline with matching lowercase. That is the entire acceptance test.

Ship this as the interim serif with full attribution (LLP 0094 § Sequencing).

## Part 4 — Knobs

Shared with LLP 0096: `x_height`, `bar_weight`, `overshoot`, `sidebearing`,
`round_flat_ratio`, `tracking_curve`.

Serif-specific:

| Knob | Range | Notes |
|---|---|---|
| `contrast` | 1:2.0 – 1:3.5 | Thick:thin ratio. **The central knob.** Target ~1:2.5 |
| `stress_angle` | 0–15° | Off vertical. Target 5–10°. Above ~12° starts reading calligraphic |
| `serif_length` | 0.85–1.15 | Relative to upstream. Short-to-medium is quiet; long is bookish |
| `serif_bracket` | 0.6–1.3 | Bracket depth and curvature. Deep brackets read old-style |
| `terminal_shear` | 0–20° | Terminal cut angle. Flat/sheared throughout; **ball terminals are not a knob value, they are excluded by the brief** |

Knob order for coordinate ascent: `contrast` → `serif_length` → `terminal_shear`
→ `serif_bracket` → `stress_angle`.

Rationale for that order: it runs from most to least discriminable. LLP 0094
predicts contrast and terminal shape will judge cleanly while serif length and
bracket depth may fall below the noise floor — front-load the knobs the
tournament can actually resolve.

## Part 5 — Gates

Inherited from LLP 0096: attribution, fontbakery, interpolation compatibility,
contour integrity, stem consistency, coverage, vertical metrics.

Serif-specific, and they form a **corridor** rather than a floor — this face can
fail in both directions:

| Gate | Bound | Catches |
|---|---|---|
| **Thin-stroke survival** | Minimum thin-stroke coverage at **14px** through the shipping rasterizer | Contrast too *high* — hairlines dropping out at reading size. The classic serif-on-screen failure |
| **Contrast floor** | Minimum measured thick:thin ratio | Contrast too *low* — the face flattening into a sans with feet (LLP 0094 risk 2) |
| **Serif-tip survival** | Serif tips render at ≥1px coverage at 14px | Serifs so short or so finely bracketed they vanish, which is the same failure wearing different clothes |

⚠️ **Do not build these on top of `exciting/gates.py` until
`issues/20260812-counter-area-floor-gate-not-enforcing.md` is closed.** That gate
reports PASS while its measurements sit an order of magnitude below its stated
threshold — a unit mismatch plus a comparison that is not wired to the status.
All three gates above are the same shape (measured value versus a floor at a
render size), and the thin-stroke gate is to this face what the counter gate was
meant to be to Exciting: the check the entire brief depends on. Inheriting a gate
that cannot fail would be worse than having no gate, because it would look like
evidence.

Each gate ships with a self-test that feeds it a deliberately failing input and
asserts FAIL. That is the lesson of the Exciting gate bug, generalized.

## Part 6 — Harness

Same shipping rasterizer, same determinism requirement, different material.

**Reading ladder:** 14, 15, 16, 17, 18, 20, 24 px, both polarities. Note the
dense 14–18 band — that is where the decisions live, and a coarse ladder would
step over them.

**Specimens are long-form.** Paragraphs, not UI labels. Add to
`fonts/exposure-serif/specimens/`:

- `article.txt` — several hundred words of continuous prose
- `mixed-case.txt` — sentence-case body text with proper nouns and numerals
- `pairing.txt` — serif body under an Exposure Sans heading, the real use case
- `italic.txt` — italic in running text, the way emphasis actually appears
- `figures.txt` — dates, times, currency, version numbers in prose

`pairing.txt` is the one that matters most and has no analogue in the Sans or
Exciting harnesses. Exposure Serif never appears alone in the product.

## Part 7 — Tournament

Mechanics inherited from LLP 0096 Part 6 and `scripts/fonts/lib/`.

**Anchors:**

- **Unmodified Source Serif 4** — the must-beat baseline, exactly as upstream
  Inter is for the Sans. A candidate that loses to it is rejected automatically.
- **Charter** — the design target. Useful as a direction signal: if candidates
  keep losing to Charter on the quiet questions, tune further toward it.
- **Georgia** — a widely-read screen serif, as a sanity reference.
- **A deliberately degraded candidate** — the attention check.

**Questions**, decomposed and perceptual per LLP 0160, asking about absence:

- *"In which paragraph does the typeface call less attention to itself while
  staying easy to read?"*
- *"At 15px, in which do the thin strokes hold up rather than fading?"*
- *"Which has more even color down the paragraph — no light or dark patches?"*
- *"In which do the serifs read as structure rather than as decoration?"*

The last is the costume check for this face. Its Exciting analogue asked whether
the face read as a novelty; here it asks whether the serifs are doing a job or
performing.

## Part 8 — A worked round: contrast

The first real round after Phase 0. Everything else is this shape.

**Ladder:** five points spanning the 1:2.5 target, anchored at the measured
upstream value. If Source Serif measures ~1:3.0, the ladder is 3.0 (upstream,
doubles as the regression anchor), 2.85, 2.7, 2.5, 2.3.

```sh
python3 scripts/fonts/make_ladder.py --knob contrast \
    --values 3.0,2.85,2.7,2.5,2.3 --out fonts/exposure-serif/candidates/
for spec in fonts/exposure-serif/candidates/contrast-*.json; do
    python3 scripts/fonts/build_candidate.py "$spec"
done
python3 scripts/fonts/gates.py --candidates 'contrast-*'
python3 scripts/fonts/render_specimens.py --candidates 'contrast-*' --ladder reading
python3 scripts/fonts/tournament.py --round 01 --candidates 'contrast-*' --anchors all
```

**What to read in the result.** Expect the same per-question split Exciting
produced: the *thin-stroke* question should rank monotonically toward lower
contrast, the *serifs-as-structure* question monotonically toward higher, and
the *less attention* question — the one balancing them — should pick the middle.
A middle pick is the round working. If *less attention* also ranks monotonically,
the question is not doing its job and needs rewording before the value is frozen.

**Then confirm on hardware** — winner and both neighbours on a bench device,
reading an actual paragraph, before freezing.

## Part 9 — Freezing and sequencing

Decision-log format is LLP 0096 Part 8, unchanged, in
`fonts/exposure-serif/decisions.md`. Every frozen knob updates LLP 0094's target
table.

Sequencing per LLP 0094:

| Work | Gate |
|---|---|
| x-height match | None — do on vendoring |
| contrast, serif shape, bracket, terminals | LLP 0096 Phase 0 complete |
| Final acceptance | A reading surface exists in the OS |

That last one is real. There is no reading app yet, so long-form specimens in the
harness are a proxy. Expect the tournament to settle contrast and terminals
credibly and to be less trustworthy about rhythm across a full article. **Do not
declare the face done on harness evidence alone.**

## Part 10 — Release

1. Build with frozen knobs; attribution gate must pass on every face.
2. Bundle `OFL.txt` beside the binaries (LLP 0158) and register in the shared
   font cache (LLP 0067).
3. Compositor fallback chain per LLP 0006, with Noto Serif behind it for script
   coverage.
4. Settings → About → Legal Notices lists Source Serif with its copyright and
   full OFL text.
5. Owner acceptance in a real reading view.

## Definition of done

**Interim done:** Source Serif 4 vendored, x-height matched to 0.527, attribution
gate passing, shipping as the system serif, paired correctly with Exposure Sans.

**v1 done:** contrast, serif shape, and terminals tuned and frozen with recorded
rationale; the corridor gates passing and *proven capable of failing*; roman and
italic; accepted by the owner in a real reading view.

## Risks

1. **The gate bug is inherited.** Highest-probability failure and the one with a
   named fix. Part 5 blocks on it deliberately.
2. **Contrast reduction flattens the face.** The contrast floor gate exists for
   this, but a gate is a bound, not judgment — if rounds keep pushing toward the
   floor, that is a signal to stop rather than to keep descending.
3. **The italic may be more work than the roman.** Evaluate Source Serif's
   existing italic honestly before assuming it needs touching. It may already be
   quiet enough.
4. **Judging without a reading surface.** Mitigated by holding final acceptance,
   not by trusting the proxy.
5. **This face has the smallest delta of the three.** If the tournament shows the
   tuned candidates are indistinguishable from x-height-matched upstream Source
   Serif, that is a legitimate result: ship the interim, close the project, and
   spend the time on Exciting Stage 2. LLP 0094 already treats that as an
   acceptable outcome rather than a failure.
