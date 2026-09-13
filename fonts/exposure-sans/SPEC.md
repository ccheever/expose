# Exposure Sans — Candidate Pipeline Spec

Implementation spec for the Stage A–D machinery of
[LLP 0096](../../llp/0096-exposure-sans-implementation-plan.plan.md), design
method per [LLP 0160](../../llp/0160-parametric-type-design-and-tournament-evaluation.plan.md),
brief per [LLP 0092](../../llp/0092-exposure-sans-system-font.rfc.md).
Written 2026-08-12 by the orchestrating (Fable) session; the design decisions
here are the session's, the implementation is delegated.

Where this spec and LLP 0096 disagree, this spec is deliberate amendment
(recorded in the "Runbook amendments" section at the bottom) — LLP 0096 gets
updated after round 01 proves the pipeline.

## Ground truth (measured 2026-08-12 from shipping statics)

**Historical input:** this static pipeline still uses the upstream-derived
variable build and August metrics. As of 2026-09-12, the working product/design
baseline is `versions/ExposureSans-V2.ttf` (LLP 0092 § V2 working baseline).
Rebase inputs and namespace candidate outputs before using this machinery for
new V2 experiments; do not silently treat an old identity candidate as V2.

| Quantity | Regular | Bold | Notes |
|---|---|---|---|
| UPM | 2048 | 2048 | |
| x-height (flat, `x` top) | 1118 | 1118 | = OS/2.sxHeight; 0.5459 em |
| Round-lowercase top (`o n e p`) | 1132 | 1132 | overshoot 14 = 6.8/1000 em |
| Cap height = `l`/`b` top | 1490 | 1490 | 0.7275 em. Lowercase ascenders top at CAP height, not the 1984 ascender metric |
| `o e` bottom | −24 | −22 | baseline overshoot |
| `p` bottom | −418 | −418 | −0.2041 em, held |

## Architecture: the candidate fast path

A candidate is built by **deterministic fontTools transforms over static
instances of the already-built `ExposureSansVariable.ttf`**, not by a
per-candidate fontmake run:

```
fonts/exposure-sans/build/ExposureSansVariable.ttf         (built once by build_exposure_sans.py)
  → varLib.instancer pin {wght: W, opsz: 14}               (seconds)
  → knob transforms (ordered, in-place on the TTFont)      (seconds)
  → fonts/exposure-sans/build/candidates/<id>/ExposureSans-{Regular,Bold}.ttf
```

Rationale: fontmake on Inter is minutes per face; a tournament round needs
5–8 candidates × 2 weights and the search loop dies if a build is not
seconds. Instancer output has identical glyph point structures across
instances of the same variable font, which the bar-weight trick (below)
depends on. Master/UFO-level application of the frozen values plus the
interpolation gate happen once, at productionization, on the release path.

No autohint for candidates (the shipping rasterizer ignores hints, LLP 0157
rung 2). Candidates keep the Exposure Sans name tables from the variable font
(attribution intact); `OS/2.sxHeight` is updated to the transformed x-height.

## Candidate spec and id

`fonts/exposure-sans/candidates/<id>.json`:

```json
{
  "base": "exposure-sans-variable@<sha256-prefix-12 of ExposureSansVariable.ttf>",
  "knobs": {"x_height": 0.527, "bar_weight": "auto", "overshoot": null, "aperture": null}
}
```

id = `<tag>-<first 6 hex of sha256 of canonicalized knobs JSON>`, tag from the
primary swept knob, e.g. `xh527-3fa9c1`. Same knobs ⇒ same id ⇒ same build
dir, harness dir, ballots. `make_ladder.py` writes these specs.

Knob application order is fixed: `bar_weight` (anisotropic mix) →
`x_height` (vertical remap) → `overshoot` → `aperture` → `tracking`. A knob
with value `null` is skipped. `x_height` without `bar_weight: "auto"` must hard-fail
(LLP 0096 Part 5: co-applied or not at all) — except `bar_weight: 0` which is
the deliberate escape hatch used by the degraded anchor only.

## Knob 1: `bar_weight` — anisotropic weight mix

Purpose: vertical scaling by s thins horizontal strokes by factor s while
leaving vertical stems untouched. Compensate by thickening horizontals by 1/s
**before** the remap, so the composition leaves horizontal thickness exactly
unchanged while verticals never move.

Mechanism (lowercase glyphs only, same set as the x_height knob):

1. Instance the variable at `{wght: W}` (base A) and `{wght: W+δ}` (donor B).
2. For each lowercase glyph, build the output outline taking **x-coordinates
   from A and y-coordinates from B**, point by point. Same for composite
   component offsets. Point structures are identical by construction; assert
   this and fail loudly if not.
3. Advances, sidebearings (x), caps, digits, punctuation: pure A.

Solving δ: measure the `e` crossbar thickness t(w) — cast a vertical scanline
at the x-midpoint of `e`'s bbox, collect interior (filled) intervals, the
middle interval is the bar. Measure at `wght=W` and `wght=W+50`, assume local
linearity: `δ = t(W)·(1/s − 1) · 50 / (t(W+50) − t(W))`. Round δ to 0.1.
Calibrate per weight (Regular δ and Bold δ differ). This is computed at build
time from the actual font, never hardcoded.

Sanity: for s = 0.527/0.5459 = 0.9654, 1/s−1 ≈ 3.6%; expect δ in the 10–30
range. Log the measured t values and δ into the candidate's build report.

Vertical metrics are shared across Inter weights (verified above: x-height,
cap identical in Regular/Bold), so a small y-donor mix does not shift
x-height by more than ~1 unit; the x_height remap runs after and normalizes
scale anyway.

## Knob 2: `x_height` — piecewise vertical remap

Value: target x-height in em (flat reference). s = target_em / 0.5459
(compute from measured flat x-height of the *input* font, don't hardcode
1118 — after bar_weight mixing, re-measure).

Remap function, applied to y of every point of every **lowercase** glyph
(and to component y-offsets; see below), with A = cap height 1490 measured
from `l`, B1 = 1160 (x-height 1118 + overshoot 14 + margin; recompute as
`xh_flat + overshoot + 28` from the input font):

```
f(y) = y                                        y ≤ 0        (descenders hold)
f(y) = s·y                                      0 ≤ y ≤ B1   (body scales)
f(y) = s·B1 + (y − B1)·(A − s·B1)/(A − B1)      B1 ≤ y ≤ A   (extenders stretch, l-top holds at cap)
f(y) = y                                        y ≥ A        (identity above cap)
```

Continuous everywhere; slope kinks at 0, B1, A land on straight vertical
stems only (bowls of b/d/p/q top at 1132 < B1; f/t/i-dot geometry sits inside
one zone each). Round coordinates to int once, after the full knob stack.

Why extenders stretch instead of holding rigidly: `l` tops at cap height in
all comparator faces (LLP 0092 measured table) and the design target says
the l-to-x gap opens to 0.198 em with `l` = `H`. Holding A fixed while the
body drops is exactly that.

Glyph set ("lowercase"): glyphs mapped from Unicode Ll codepoints in the
Latin blocks (a–z, Latin-1/Ext-A/Ext-B lowercase), plus lowercase ligatures
(fi, fl, f_f…), plus any glyph reachable only as a composite of those. Caps,
figures, punctuation, marks-as-glyphs: untouched. Log the affected-glyph
count (expect several hundred).

Composites: if a lowercase composite references a transformed base at pure
translation, fix the **mark component's** dy so the mark tracks the remap:
`dy' = dy + f(c) − c` where c = the component's post-offset bbox center y.
Base components need no offset change (their outlines already moved).
Ballot specimens are ASCII, so this only needs to be sane, not perfect —
gates and the i18n harness page verify sanity.

After the stack: set `OS/2.sxHeight = round(s · old_sxHeight)`. All other
vertical metrics (hhea, typo, win, sCapHeight) must remain byte-identical.

## Knob 3: `overshoot` — round-extremum displacement

Value: target overshoot in em·1000 (LLP 0092 current 6.8, target ~10).
Δ_units = round(value/1000 · 2048) − measured_current. Runs after the
x_height remap, so measure the current overshoot in post-remap space
(o-top − x-top).

Mechanism: banded y-shift near each flat reference F with old overshoot v:

- top bands: lowercase F = x-top (post-remap), caps/figures F = cap 1490.
  Points with y ∈ (F, F + v + 8] get `y' = y + Δ · w(y)` with
  `w = smoothstep((y − F) / v)` clamped to [0,1] — crest moves by Δ, points
  at the flat line don't move.
- bottom band: F = 0 baseline, points with y ∈ [−v−8, 0) mirror the same.

Applied to the round-extremum glyph classes only:
lowercase `o c e s b d p q g u a` (top and/or bottom where round), caps
`O C G Q S U J`, figures `0 3 6 8 9 5 2`. A glyph participates in a band only
if it actually has points inside the band (flat-topped glyphs are naturally
excluded because their extremum sits ON the flat line — assert no point of
`x z E H` etc. moves).

The degraded anchor uses a negative target (overshoot → ~0) to flatten
rounds — same code path.

## Knob 4: `aperture` — terminal cutback (spec'd 2026-08-12 for round 03)

Value: cutback distance in em·1000 (LLP 0160 range 0–60). Opening an
aperture = shortening the arms that enclose it, by translating each arm's
terminal cap backward along the arm's own direction. Round 03 scope:
**`c e s a` only** (the letters the judges cited); `g r f t y` join later
once the mechanism is proven.

Mechanism per declared terminal, on the (post-remap) outline in font units,
t = value/1000 · UPM:

1. **Find the tip.** Each terminal is declared as a *search region* — a
   quadrant/band of the glyph bbox plus an extremum axis (see table). The tip
   is the contour point extremal along that axis within the region. Regions
   are declared in bbox-relative terms so they survive both weights and the
   frozen x_height (identity) space.
2. **Find the arm direction.** Walk K points along the contour in both
   directions from the tip (K chosen so the walked arc ≈ 1.5× the local
   stroke width, measured as the distance between the two walked branches).
   Arm axis = unit vector from the centroid of the walked points to the tip.
3. **Cut back.** Every contour point within arc-distance R of the tip
   (R ≈ 2.2× local stroke width, both branches) moves by
   `−t · armAxis · w(d)` where `w = smoothstep(1 − d/R)` — the cap
   translates by the full t, the blend zone tapers to zero. Both cap edges
   move together, so stroke weight at the terminal is preserved; the blend
   slightly compresses the arm, which at t ≤ 60/1000 em is the intended
   "pulled back" look.

Declared terminals (Inter Regular/Bold, single outer contour each):

| Glyph | Terminal | Search region (bbox-relative) | Extremum |
|---|---|---|---|
| c | upper arm | x > 0.55·w, y > 0.55·h | max x + 0.35·y |
| c | lower arm | x > 0.55·w, y < 0.45·h | max x − 0.35·y |
| e | lower arm | x > 0.55·w, y < 0.40·h | max x − 0.35·y |
| s | upper arm | x > 0.50·w, y > 0.60·h | max x + 0.35·y |
| s | lower arm | x < 0.50·w, y < 0.40·h | max −x − 0.35·y |
| a | bowl-entry arm | x > 0.60·w, y in 0.45–0.85·h | max x + 0.2·y |

(`a` is Inter's double-story; the cutback applies to the top hook terminal.
If the found tip for any terminal lands within 1.5 stroke-widths of another
declared tip on the same glyph, hard-fail — the regions have collided and
the declaration needs retuning, not silent tolerance.)

Build-report obligations: per glyph, log tip coordinates, arm axis, local
stroke width, R, and the **aperture gap**, measured as the arm-path opening —
how far the tip has retreated along its own arm axis relative to t=0 — not
the Euclidean tip-to-tip distance (for `s` and `a` the two arms do not face
each other, so cross-glyph tip distance *decreases* as each mouth opens; the
literal distance is logged separately as `geometric_gap`). The arm-path
opening must increase strictly monotonically with t across a ladder, and the
t=0 candidate must be byte-identical to identity (same rule as x_height's
|s−1| guard).

Verification loop before any ballot: render 64px crops of `c e s a` per
ladder point; the orchestrating session inspects them visually. Contour
gate 4 must pass; if the smoothstep blend kinks a curve, widen R before
touching the mechanism.

## The degraded anchor

`make_ladder.py --degraded` emits `degraded-<hash>.json`:
`{"x_height": 0.513, "bar_weight": 0, "overshoot": 1.0, "tracking": 0.95}` —
body dropped with **no** horizontal compensation (washed-out bars), rounds
flattened to ~1/1000 em, and every advance and left sidebearing scaled to 95%.
The former 0.505 x-height grid-locked at 12–14px and rasterized too crisply, so
tracking is now the visible degradation axis while 0.513 straddles pixel rows.
Recognizably font-shaped, reliably worse in running text. It must fail no hard
gate other than being ugly (gates check integrity, not taste) — if it fails
integrity gates, soften the values.

## Stage A: `render_specimens.py`

Adapt `scripts/fonts/exciting/render_harness.py` (copy-and-diverge; keep the
deterministic PPM→PNG encoder and manifest-with-sha256 pattern). Differences:

- **Multi-line paragraphs.** Specimens are text files under
  `fonts/exposure-sans/specimens/*.txt`; each file is one specimen; each line
  is rendered as one `font_harness` job and the lines are stacked in Python
  into a single PNG with `line_advance_px = round(size_px × 1.5)` from
  baseline to baseline, left-aligned, `padding_px = 12` around the block,
  background from polarity. Deterministic composition, byte-identical across
  runs.
- **Weights**: render both `ExposureSans-Regular.ttf` and `-Bold.ttf` from
  the candidate build dir; filename carries `w400`/`w700`.
- **Size ladder**: 12, 14, 16, 17, 20, 24, 32 px (config: exposure-sans
  build-config `target_sizes_px` ∪ {17}; just hardcode the seven with a
  `--sizes` override like exciting's).
- Output: `fonts/exposure-sans/harness/<id>/unlabeled/<size>px-<weight>-<polarity>-<slug>.png`
  plus `labeled/grid.png` (reuse the grid composer; it may need column-width
  care with paragraph-sized cells) and `manifest.json` with per-file sha256.
- CLI: `--candidate <id>` (resolves fonts from
  `fonts/exposure-sans/build/candidates/<id>/`) or `--font <path> --id <id>`
  for anchors (single font ⇒ w400 only).
- Specimen slugs = the txt filename stem (`long-form`, `system-ui`,
  `clock-status`, `notifications`, `data-table`, `i18n-basic`,
  `all-weights`). i18n and all-weights may contain non-ASCII the shipping
  rasterizer can't shape — if a job fails, record the failure in the
  manifest and continue (`--strict` to fail); ballots never use those slugs.

The rasterizer path is the harness binary from
`cargo build --offline -p expose-backend-headless --features font-harness`
(`target/debug/font_harness`, batch JSON protocol — see
`scripts/fonts/exciting/render_harness.py::harness_binary`).

## Stage B: `gates.py`

`scripts/fonts/exposure_sans/gates.py --candidates '<glob>'` (also accepts
explicit ids); runs per candidate against
`fonts/exposure-sans/build/candidates/<id>/`, writes
`fonts/exposure-sans/build/candidates/<id>/gates.json`; exit nonzero if any
gate FAILs. The nine gates of LLP 0096 Part 4, with these mechanics:

| # | Gate | Mechanic | Threshold |
|---|---|---|---|
| 1 | Attribution | reuse `name_table_report`/`enforce_attribution` from `scripts/fonts/build_exposure_sans.py` (import it) | both faces pass |
| 2 | fontbakery | **freeze-time, not per-round** (runbook amendment 3) — `--fontbakery` flag runs it | no FAIL |
| 3 | Interpolation | **productionization-time** (amendment 2); per-round it is `SKIPPED(deferred)` in gates.json | — |
| 4 | Contour integrity | per transformed glyph: closed contours, no self-intersection (segment-pair test on the flattened outline, 1e-3 tol), monotone-preserving remap sanity | 0 defects; identity candidate must pass ⇒ calibrates the checker itself |
| 5 | Stem consistency | vertical stem widths: horizontal scanline at y = 0.55·sxHeight through each of `b d h i l m n p q r u` stems (fill intervals whose width < 0.35·UPM/10 counted as stems); σ/μ across collected widths | ≤ 1.10 × identity candidate's σ/μ (per weight) |
| 6 | Min stem coverage @12px | render `n l o minimum` at 12px dark via font_harness; per glyph-column cluster take max alpha; floor = min over stems | ≥ 0.92 × identity candidate's floor |
| 7 | Tabular stability | reuse `tabular_report` (harfbuzz) with `tabular_test_pairs` from build-config.json | zero advance shift, both weights |
| 8 | Coverage | glyph set == base variable's glyph set | exact |
| 9 | Vertical metrics | `metric_snapshot` equality vs identity candidate across both weights, **except** sxHeight which must equal `round(s·1118)` | exact |

Gates 5/6 thresholds are *relative to the identity candidate* (the pipeline
output at x_height 0.5459), built by the same pipeline — this self-calibrates
the measurements and makes the identity candidate the regression anchor in
code as well as in ballots.

## Stage D: tournament scripts

Copy-and-diverge `make_ballots.py` and `collect_votes.py` from
`scripts/fonts/exciting/` into `scripts/fonts/exposure_sans/`, pointed at
`fonts/exposure-sans/{harness,tournament}`. `bradley_terry.py` is reused
in place from `scripts/fonts/exciting/` (it is path-agnostic).

Changes to make_ballots:

- Cell filenames now carry weight: parse `<size>px-<w400|w700>-<polarity>-<slug>.png`.
- A ballot **cell list** is explicit config, not a cross-product — the round
  runner passes `--cells` as comma-separated `slug:size:weight:polarity`
  tuples. Round-01 default:
  `long-form:12:w400:dark, long-form:14:w400:dark, long-form:24:w400:dark,
   system-ui:12:w400:dark, system-ui:14:w400:dark, system-ui:17:w400:dark,
   clock-status:12:w400:light, clock-status:14:w400:light, clock-status:24:w400:light`
  (9 cells per side; 16/20/32px, w700, notifications/data-table and opposite
  polarities are held out per LLP 0160's overfitting mitigations).
- Questions (the neutrality set — LLP 0096 Part 6, never preference):

```python
QUESTIONS = {
    "invisibility": (
        "Read both paragraph samples. In which does the typeface call less "
        "attention to itself while remaining easy to read — nothing to "
        "notice, just text?"),
    "wordshape": (
        "In which do word shapes resolve faster at the smallest sizes — you "
        "recognize whole words at a glance rather than letter by letter?"),
    "color": (
        "Which paragraph has more even typographic color — a uniform gray "
        "when you squint, with fewer dark, light, or spotty patches?"),
    "openness": (
        "In which do c, e, s, and a stay more open and clearly "
        "distinguishable at the smallest sizes (12–14px)?"),
}
```

- Anchor policy stays: anchors are paired against every candidate but not
  against each other.

`prepare_anchors.py` (new): produce single-weight anchor fonts under
`fonts/exposure-sans/anchors/` (gitignored, never committed — SF and
Helvetica are proprietary):

- `anchor-sf`: `varLib.instancer` on `/System/Library/Fonts/SFNS.ttf`
  pinned to its default location (wght 400); if ttf-parser/font_harness
  cannot render it (verify with a smoke render), fall back to
  `/System/Library/Fonts/Supplemental/Arial.ttf` and name it `anchor-arial`.
- `anchor-helvetica`: extract face 0 ("Helvetica") from
  `/System/Library/Fonts/Helvetica.ttc` (TTFont(..., fontNumber=0), save as
  .ttf); same smoke-render check.
- The **upstream Inter anchor is the identity ladder point** (x_height
  0.5459 through our pipeline — it *is* Inter with our name tables); no
  separate anchor font needed. Losing to it rejects a candidate (LLP 0160).
- Smoke render = one `font_harness` job (`"noon"` 14px dark); a candidate
  anchor that fails smoke rendering is reported and dropped, not fatal.

## Round runner contract (orchestrator-driven, no new script)

The orchestrating session drives a round as:

```sh
make_ladder.py --knob x_height --values 0.5459,0.541,0.535,0.527,0.521   # + --degraded
build_candidate.py fonts/exposure-sans/candidates/<id>.json              # ×6
gates.py --candidates 'xh*,degraded*'
render_specimens.py --candidate <id>                                     # ×6, + anchors via --font
make_ballots.py --round round-01 --candidates ... --anchors anchor-sf,anchor-helvetica,degraded-<h> --cells <see above>
# judging: Opus 5 primary + Sonnet 5 secondary agents write votes-raw/<judge>--<batch>.json
collect_votes.py --round round-01
python3 scripts/fonts/exciting/bradley_terry.py fonts/exposure-sans/tournament/round-01/votes.json --out .../result.json
```

Determinism check: `build_candidate.py` twice for one id ⇒ byte-identical
TTFs; `render_specimens.py` twice ⇒ identical manifest sha256 map. The round
runner does this once for the identity candidate before round 01.

## Runbook amendments (to fold into LLP 0096 after round 01)

1. **Candidate fast path** replaces per-candidate fontmake: transforms run on
   instanced statics of the built variable. UFO/master-level application of
   frozen values remains the release path.
2. **Interpolation gate** moves to productionization (it needs masters; the
   fast path has none). Recorded per-candidate as SKIPPED(deferred).
3. **fontbakery gate** runs at freeze time (winner + neighbours) and release,
   not per ladder candidate (20+ min/candidate would gate the loop on a check
   the transforms cannot affect beyond what gates 4/9 already catch).
4. Scripts live in `scripts/fonts/exposure_sans/` (per-face subdir, matching
   `scripts/fonts/exciting/`), not flat in `scripts/fonts/`.
5. Ballot cells are an explicit list, not the full cross-product; held-out
   sizes/specimens/weight/polarity per LLP 0160's overfitting row.
