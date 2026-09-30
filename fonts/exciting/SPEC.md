# Exciting — Skeleton Format and Expansion Spec

This is the authoritative spec for `fonts/exciting/skeletons/*.json` and
`scripts/fonts/exciting/expand.py`. Process: [LLP 0164]. Brief: [LLP 0159].

**Provenance:** every skeleton in this directory is original drawing, authored
as coordinates in this repo. No third-party font data is an input to any part
of this pipeline. See README.md.

## 1. Coordinate system

- Em-normalized floats. `y = 0` is the baseline, positive y is up.
- `x = 0` is the left edge of the glyph *body* (the outermost black at the
  left, before sidebearings are applied). The body spans `[0, W]`.
- Advance width = `LSB + W + RSB`, where sidebearings come from the spacing
  model (§6), not from the skeleton.

## 2. Expressions

Any coordinate or scalar field may be a number or a string expression.
Expressions support `+ - * / ( )`, numeric literals, and these variables,
all in em units, all derived from the active knob set
(`config/build-config.json` defaults, overridden by a candidate file):

| Var | Meaning |
|---|---|
| `SW` | vertical stem width = `stroke_width` knob |
| `BAR` | horizontal stroke width = `SW * bar_ratio` |
| `DIAG` | diagonal stroke width = `SW * 0.95` (fixed ratio) |
| `XH` | x-height |
| `CAP` | cap height (frozen 0.7275) |
| `ASC` | ascender height |
| `DESC` | descender depth (negative) |
| `OS` | overshoot |
| `JR` | joint relief |
| `W` | this glyph's body width = glyph `width` field × `width` knob |
| `CS` | counter_size knob |

Evaluation must be a safe AST walk (no `eval`). Unknown variable → hard error.

**Overshoot is authored, not inferred**: round extrema that overshoot write it
explicitly (`"XH + OS"`, `"-OS"`, `"CAP + OS"`). The expander never adds
overshoot on its own.

## 3. Glyph file

**Filenames are case-insensitive-safe** (macOS default filesystem): any glyph
whose name is an uppercase letter gets a trailing underscore in its filename —
`H_.json`, `O_.json` — same convention as UFO `.glif` filenames. The `glyph`
field inside the file carries the true name. Digits and punctuation use
production names (`zero.json`, `colon.json`).

```json
{
  "glyph": "n",
  "codepoint": "U+006E",
  "width": 0.52,
  "spacing": {"left": "flat", "right": "flat"},
  "strokes": [ ... ],
  "rings": [ ... ]
}
```

- `width`: body width in em at `width` knob = 1.0. May be an expression
  (evaluated with all variables except `W` — e.g. `"SW"` for `l` and `i`,
  whose body is just the stem).
- `spacing.left/right`: `"flat" | "round" | "diag" | "open"` — picks the
  sidebearing class (§6).
- `strokes` and `rings` are both optional (a glyph may be all rings, e.g. `O`).
- `extends` (optional, v16): the name of another skeleton to start from. The
  derived glyph keeps its own `glyph` and `codepoint` (never the base's),
  falls back to the base's `width` and to each of its `spacing` keys, and
  appends its own `strokes`, `rings` and `cuts` after the base's. Added cuts
  therefore subtract after the base's, and base edits reach every derived
  letter at build time. Chains are allowed; cycles fail. `pad` lets a
  derived letter carry ink past its base's body (bars and strokes); see §13.

## 4. Strokes

A stroke is a centerline plus enough class information for width and
correction treatment:

```json
{"kind": "stem", "path": [["SW/2", "0"], ["SW/2", "XH"]]}
{"kind": "bar",  "path": [["0.05", "CAP/2"], ["W - 0.05", "CAP/2"]]}
{"kind": "diagonal", "path": [["SW/2", "CAP"], ["W - SW/2", "0"]],
 "junction": ["end"]}
{"kind": "shoulder", "path": [["SW/2", "XH - 0.20"], ["W/2", "XH + OS"],
                              ["W - SW/2", "XH - 0.20"]],
 "curve": "superellipse", "taper": ["start", "end"]}
```

### 4.1 Kinds and widths

| kind | width | notes |
|---|---|---|
| `stem` | `SW` | vertical or near-vertical straight |
| `bar` | `BAR` | horizontal straight |
| `diagonal` | `DIAG` | straight, any angle |
| `shoulder` | tapers `BAR→SW` (§4.3) | curved arch/bowl segment |
| `hook` | as shoulder | curved terminal segment (f, j, t ends) |

Optional `"width_scale"`: expression multiplying the stroke's width (used for
the narrowed middles of `m`/`w`, e.g. `0.93`).

### 4.2 Geometry

- A 2-point path is a straight segment.
- A 3-point path with `"curve": "superellipse"` is two superellipse quadrant
  arcs: `p0 → p1` and `p1 → p2`, where `p1` is the extremum (horizontal
  tangent) and `p0`/`p2` have vertical tangents. For the quadrant from
  `A` (vertical tangent) to apex `B` (horizontal tangent): center
  `(B.x, A.y)`, `rx = |A.x − B.x|`, `ry = |B.y − A.y|`, exponent
  `n = squareness` knob. Same construction rotated for side-facing extrema
  (vertical apex tangent), which the expander infers from which coordinate
  the apex shares with its neighbors.
- A 2-point path with `"curve": "superellipse"` is a **single quadrant arc**.
  The optional `"apex"` field (`"start"` or `"end"`, default `"end"`) names
  the endpoint with the horizontal tangent; the other end has the vertical
  tangent. Used for hooks (`f`, `j`, `t`, `r`).
- A path may chain more points; each consecutive triple sharing a tangent
  alternation is treated the same way. Straight and curved runs may be mixed
  by splitting into multiple strokes instead — keep the format dumb.
- `"curve": "cubic"` describes an inflected **centerline**, with `1 + 3n`
  points: start, then two handles and an endpoint for each cubic. Coordinates
  use the same expressions and global stroke profile as other skeletons;
  they are not filled glyph outlines. Cubics are sampled at 64 intervals per
  segment before the existing offset/refit/union pipeline. Adjacent cubics
  must have matching tangent directions, including through an inflection;
  zero-length handles, reversals, and kinked joins are rejected. `apex` does
  not apply. Use a single chain for a continuous sweep; automatic welding
  remains limited to straight and superellipse strokes.

  This construction is used for `S s 2 6 9 ?` (v8). Quarter-ellipse pieces
  plus bars left visible seams at their changing curvature; one continuous
  skeleton preserves the shared stroke weight without those joins. See
  [LLP 0164: continuous curve refinement](../../llp/0164-exciting-build-runbook.plan.md#continuous-curve-refinement).

Superellipse arcs are realized by dense sampling (≥64 points/quadrant) and
cubic refit with exact on-curve points and horizontal/vertical tangents at
extrema. Extrema must land on-curve.

### 4.3 Expansion, caps, taper

Expansion = offset the centerline by width/2 on each side (flatten → offset →
refit per LLP 0164 §2.2), then cap, then boolean-union all strokes and rings
of the glyph into one outline, then orient contours (outer CW, counters CCW
in font convention after UFO conversion).

**Caps** — default is the Chicago-adjacent axis-aligned cut: at a free stroke
end whose tangent is more vertical than horizontal, the terminal edge is a
horizontal line; at a more-horizontal end it is a vertical line.
`terminal_angle` rotates the cut from axis-aligned (0°) toward perpendicular
to the stroke. For a vertical stem at 0° this equals a butt cap. A stroke end that is buried inside another stroke (a junction)
needs no cap treatment beyond the union; ends listed in `"junction"` extend
0.02em past their endpoint before union so hairline gaps cannot occur.

**Taper (joint relief)** — `"taper": ["start"|"end", ...]` marks ends that
merge into a stem. Over the final 35% of arc length toward a tapered end, the
stroke's width narrows linearly from its full width to `width − 2·JR`.
Shoulders additionally vary width along their run: `BAR` at the apex
(horizontal region) to `SW` at vertical-tangent ends, interpolated by tangent
angle, *then* taper applies on top. This is what keeps a monolinear-looking
face from clogging: the measured horizontal at an arch top is `BAR`, the
measured vertical at its sides is `SW`, and the join into a stem is relieved
by `JR`.

**Diagonal junction narrowing** — ends listed in `"junction"` on `diagonal`
strokes narrow to `width − 2·JR` over the final 25% of length (v w x y k and
the diagonal caps). `"joint_relief": false` disables this ramp for a stroke:
a diagonal welded at both ends has its two ramps meet mid-stroke and its
edges bow visibly (~1px at 120px on the long diagonals of `two`/`four`);
when the welded ends are buried inside much wider strokes the relief serves
nothing, so those strokes opt out and stay straight.

## 5. Rings

Closed round forms (`O o b d p q D` bowls) are not stroked centerlines; they
are parametric superellipse annuli:

```json
{"kind": "ring",
 "center": ["W/2", "XH/2"],
 "rx": "W/2", "ry": "XH/2 + OS",
 "counter_scale": 1.0}
```

- Outer contour: superellipse, exponent `squareness`, radii `(rx, ry)`.
- Counter: superellipse, exponent `squareness · 1.06` (counters read slightly
  squarer), radii `((rx − SW) · CS · counter_scale, (ry − BAR) · CS ·
  counter_scale)`, same center. `CS` < 1 shrinks counters (darker), > 1 opens
  them.
- `counter_rx` / `counter_ry` (expressions, optional) override the derived
  counter radii directly. Use where wall weights must be anisotropic — the
  `e` opening and two-story `a` bowl need horizontal walls thinner than the sides, which
  uniform `counter_scale` cannot express without pushing the counter past the
  ring sides. When present they take precedence over `counter_scale`.
- `"filled": true` makes the ring a solid superellipse with **no counter**
  (the dots of `i j`, `period`, etc.). `counter_scale`/`CS` are ignored for
  filled rings, and the degenerate-counter rejection (§8) does not apply.
- A `"sides"` field limits the ring to named quadrant spans for partial bowls
  (`"sides": ["left"]` for `c`-like shapes is **not** used — open shapes are
  authored as `shoulder`/`hook` strokes; rings are only for fully closed
  bowls, optionally unioned with stems as in `b d p q`).

## 6. Spacing model

`config/build-config.json` carries base sidebearings in em:

```json
"spacing": {"flat": 0.060, "round": 0.045, "diag": 0.025, "open": 0.035}
```

Applied sidebearing = base × `sidebearing` knob. Round sides sit closer
because their black arrives later; diagonal sides closer still. Optional
`spacing.left_adjust` and `spacing.right_adjust` expressions add local optical
offsets in em after class scaling; the resulting bearing must remain nonnegative.
The v11 pass uses this for the open side of `r`.

**Reference edges (v16).** `spacing.left_edge` and `spacing.right_edge`
(expressions in body coordinates, default `0` and `W`) name where each bearing
is measured from. The origin is placed `left bearing` before `left_edge`, and
the advance is `left bearing + (right_edge − left_edge) + right bearing`. Ink
may then extend past the advance on either side: `j` measures from its stem
(`W - SW`) so its foot hangs under the previous letter, `k`/`K` measure from
their arm tips, and `Q` measures from its bowl so the tail passes the advance.
Edges must lie in `[−0.002, W + 0.002]` in order. Before v16, bearings were
measured from the declared body and nothing required the ink to reach it:
`j f k J K A` carried 24–80 units of invisible slack.

`config/build-config.json` also declares `kerning` rules: arrays of `left`
and `right` glyph names plus an `adjust` value in em. Every combination
receives that pair adjustment, including accented variants of named bases.
Unknown names and conflicting rules fail. A subset retains only pairs whose
two glyphs are present. `kerning.py` writes deterministic UFO kerning, which
fontmake compiles into the OpenType `kern` feature in GPOS. Digits and colon
receive no pair adjustments, preserving tabular clock layout.

`kerning_inherit` (v16) maps a letter that is not a canonical composition
(barred, stroked or joined, e.g. `lslash → l`) to the letter whose exposed
edges it shares; it joins that letter's kerning family exactly as accented
compositions do.

The v12 extension lists `Æ æ Œ œ Ø ø` explicitly in rules for matching
exposed edges. Ligatures have different left/right identities: `VÆ` receives
the A-side adjustment, while `ÆV` does not. They are not accent recipes.

The v13 pass adds ten rule families (42 rules, 1129 pairs): lowercase
diagonals before period/comma, `r` before diagonals, `P` before `A`, round
capitals against diagonal capitals in both orders, round lowercase against
`v w y` in both orders, and `L` before quotes.

V14 preserves these pairs and every advance. Its two-story `æ` keeps the
existing 0.93 em body; the changed bowl's left bound rounds from 51 to 52
UPM in the compiled font, with no change to its 1022 UPM advance.

**Display tracking** is not a font table. `build-config.json` records
`display_tracking_em` (0 through 24px, linear to −0.03 em at 64px, flat
above) for proofs and documentation; the runtime source of truth is
`display_tracking_em` in `product/backend-headless/src/font_harness.rs`,
which the harness applies with `--tracking display` and the app applies at
Exciting's use sites. Its argument is the **logical** text size; harness jobs
pass `device_scale` when they render above 1x. The frozen `sidebearing` knob was set by the 17px
counter test; tracking claws that air back at display sizes without
touching the font's advances.

These adjustments require shaping. The real-text app path and font harness
now use Rustybuzz glyph positions before rasterization; both consume GPOS.
Browsers also apply these pairs when kerning is enabled.

## 7. Vertical metrics

From knobs: `ASC` (default 0.80 since v16), `CAP` 0.7275 frozen, `XH` knob,
`DESC` (default −0.19). Design heights remain independent of accent clearance.

**Design scale (v16).** Optional `em_scale.cap_height_target` sets one factor,
`target / CAP`, by which every em value is multiplied at the unit boundary:
outline coordinates, advances, bearings, metrics, space widths and kerning.
V16 targets 0.71 (Exposure Sans Original 08's cap height), a factor of 0.976.
Skeletons, knobs and expressions stay in design em units; only the compiled
font is smaller on its em. Do not re-anchor by moving `CAP` alone.
`write_ufo()` expands hhea/OS2 line ascenders and descenders as needed to
enclose the generated ink, rounded outward to 10 UPM. `build_exciting.py`
also ensures the final binary's Windows metrics enclose its bounds.
Cap alignment with the partner Exposure Sans comes from the design scale above
(LLP 0159).

## 8. What the expander must reject (fail loudly)

- Any self-intersecting output contour after union (gate also checks; the
  expander pre-checks and errors with the glyph + stroke index).
- An expression referencing unknown variables.
- A ring whose counter radii go ≤ 0 at the active knob values (stroke too
  heavy for the body — this is real design information, not a warning).
- A glyph whose body black extends outside `[−0.002, W + 0.002]`.

## 9. Determinism

Same skeletons + same knob values → byte-identical UFO. No timestamps in
generated UFOs beyond fixed values; no randomness; stable contour and point
ordering. The tournament depends on this.

## 10. Chain welding

Before offsetting, the expander welds open strokes into one flattened
centerline chain when they have the same `kind`, equal evaluated
`width_scale`, coincident endpoints within `0.000001` em, and continuous
tangents within 25°. Both strokes must be superellipse curves, or both must be
straight with collinear tangents. Welding is transitive and ordered by original
stroke index. A welded chain is offset and capped once: `junction` and `taper`
flags at interior joins are discarded, while flags on its two free ends are
preserved.

## 11. Cuts

A glyph may contain a top-level `cuts` array. Each item has exactly one of:

- `polygon`: at least three `[x, y]` points forming a simple, nonzero-area polygon.
- `superellipse`: an object containing exactly `center`, `rx`, and `ry`.
  Both radii must be positive. Its exponent is `squareness * 1.06`, matching
  ring counters, and it uses the same sampled/refitted curve construction.

Coordinates and radii use the expression language in §2 and may lie outside
`[0, W]` or the vertical body box. After all strokes and rings have been
boolean-unioned, each cut is subtracted in authored order with PathOps
difference. The resulting outline then undergoes the normal integrity,
body-bound, counter, winding, and determinism checks.

V15 uses triangular cuts to open `A/4`, and adjoining rectangles and
superellipses to open `B` with a square left edge and curved right edge.
This avoids the notches left by thinning only B's middle bar. Interior cuts
preserve the outside drawing; the v15 regression checks geometric equality
because boolean cleanup can rotate a contour's starting point.

## 12. Accent composition

`inventory.stage_accents` declares precomposed Latin glyph names. Each must
have a canonical Unicode decomposition into an ASCII base letter and one
supported mark: grave, acute, circumflex, tilde, dieresis, ring, or cedilla.
The seven original mark skeletons live in the sibling `accents/` directory
and use the same vocabulary and stroke profiles as ordinary glyphs. They
are build helpers, with no independent character mappings in v10.

The composer preserves the base outline and advance. It removes the dot
from lowercase `i` before adding a mark. Above marks are centered on the
base's black bounds, separated by `accent_top_gap` (default `SW * 0.30`).
Marks wider than the advance minus 0.04 em are compressed horizontally to
fit narrow letters. Cedillas attach at the bowl bottom and are boolean
united with it. All composed contours pass the usual output integrity checks.

Selecting a composite with `--glyphs eacute` resolves its base and mark
internally, without adding either helper to the requested output. Isolated
control skeleton directories without a sibling `accents/` directory retain
their original behavior.

Coverage is 54 precomposed letters: the Latin-1 canonical accent pairs plus
`Ÿ`. HarfBuzz also composes their decomposed equivalents during shaping.
The shipping renderer now performs run shaping, so these 54 pairs work in
both NFC and NFD. Exciting does not contain a general combining-mark set;
additional combinations still require coverage. Mark positioning for fonts
that provide it is supported by the shared renderer.

**V16 extends the mark set to complete Latin Extended-A.** `stage_latin_ext`
may mix compositions with authored letters: a name whose canonical
decomposition is an ASCII base plus one supported mark is composed, and any
other name must have a skeleton of its own (`stage_accents` stays strict).
Seven new marks join the original seven, all original skeletons at letter
weight: macron (a 0.30 em bar at 0.78·BAR), breve (a squarish 0.17 em cup,
a superellipse shoulder at 0.6), dot above (one 0.12 em dieresis dot),
double acute (two steep 0.68·DIAG strokes, 0.18 em apart so their gap stays
open at 17px), caron (the circumflex inverted), ogonek (one cubic hook at
0.5, like the cedilla) and comma below (the comma at 0.56 scale). Three
variants are chosen by the composer rather than by Unicode:

| Pair | Drawn as | Why |
|---|---|---|
| `d l t L` + caron | `caron.side`: a slanted wedge right of the stem top | Czech and Slovak ď ľ ť Ľ; a caron above an ascender reads as a different letter |
| `G K k L l N n R r` + cedilla | comma below | Latvian letters decompose with U+0327 but are written with a comma |
| `g` + cedilla | `commaaccent.turned` above the bowl | ģ's descender leaves no room below |
| `i` + tilde | `tilde.narrow` | compressing the full wave to i's advance folds its curve |

Attachment classes: above marks keep the v10 rule (centred on the base's
black bounds, `accent_top_gap` above it, compressed to fit narrow bases);
a top mark on `i` or `j` replaces the dot and is centred where the dot was
(j's foot would otherwise pull it left), while `į` keeps it and `İ` adds a
dot above the capital; `J`'s marks centre on its stem top for the same
reason. A stack on an ascender (`ĥ ĺ`) may rise no higher
than Å's ring, the tallest capital stack, so the line ascender does not
move: its gap tightens to 0.7 of the usual and the mark is shortened
vertically. Heights are measured by control points, because the line
metrics enclose them. The cedilla and ogonek are unioned with the base; the
ogonek leaves the last stem, foot or bowl end at the baseline (under the
stem for the serifed `I`) and curls right. The comma below hangs free,
0.7 of the gap under the letter's lowest point, centred except under `r`'s
stem, and stays inside the existing −210 line descender. The side caron
stands `0.035 em` right of the stem at the stem top; on `t` it is shortened
to clear the crossbar, and on `d l` the advance grows just enough to reach
its right edge.

## 13. Latin extensions and utility symbols

`stage_extended` adds `Æ æ Œ œ Ø ø ß ° × ÷ © ® ™ « »` as original skeletons.
Joined letters share a stem instead of placing two complete advances next
to each other. Slashed bowls and utility symbols use lighter strokes to
keep small counters open. Copyright, registered, and trademark lettering is
scaled from Exciting's own authored forms, with no outside font data.

**V16 authored letters.** Latin Extended-A letters that are not canonical
compositions, and `Ð ð Þ þ ª º µ § ¶`, are skeletons. Where a letter reuses
its base drawing it says `"extends": "<base>"`, so later edits to the base
reach it at build time: `Đ Ð` (D), `đ` (d), `Ħ` (H), `Ł ł Ŀ ŀ` (L l),
`Ŧ ŧ` (T t), `Ŋ ŋ` (N n, with a j-depth hook, a little lighter on `Ŋ` to
clear the N's foot), `µ` (u), `þ` (p), `ĸ` (k, its ascender clipped flat at
the x-height) and `ŉ` (n). A derived letter whose added ink passes its
base's body declares `"pad": [left, right]` in em: the base drawing shifts
right by the left pad and each `W` in it becomes the base's own width inside
the widened body, so the base outline is unchanged at any width knob, and
spacing edges default to the base body, so the letter keeps its base's
advance with the bar or slash hanging into the sidebearings. V17 removes h's shoulder clip, so `ħ` now uses `extends: h` with its
bar and left pad; the arch follows h automatically. `ı ſ Þ ð ª º § ¶` are drawn outright (`ð` keeps a slightly
low bowl so its leaning ascender and crossbar fit under the short
ascender). Barred letters use lighter additions (0.58–0.72·BAR). Letters
without a canonical decomposition take their base's pairs through
`kerning_inherit`; `Þ` inherits `D`, not `P`, because its closed lower bowl
cannot take `P`'s period kerning.

`latin_ext_selftest.py` checks every `stage_latin_ext` code point, NFC/NFD
shaping equality for each composition, that each free-standing mark keeps
its base's outline intact and stands at least 0.02 em clear of it, advance
rules, inherited kerning in both directions, that no new ink rises above
Å or below the line descender, and that neighbours such as `ďá ľú ťé ŀl`
never overlap.

The v12 legibility pass gives capital I restrained top/bottom bars (inherited
by its four accents), widens m/w slightly, and matches their stroke joins.
`finish_selftest.py` checks exact outline/advance scope against v11, extension
coverage and independent subsets, asymmetric ligature kerning, accent
normalization, and unchanged digit/colon spacing.

V14 rebuilds `æ` with the two-story `a` hood and low bowl, fitted to the
existing 0.55 em left half and sharing an upright with `e`. The hood's
top-clipping polygon stops at the shared upright: allowing it to extend
across `e` would shave that bowl's overshoot. Both `æ` and `œ` carry the
same enlarged inner radii as the standalone `e`. Their authored skeletons
contain that geometry explicitly; subsequent `e` edits must update all
three. V17 changes `$` to `extends: S`, so its curve follows S automatically.

`optical_selftest.py` pins v14's eleven-outline scope against v13, all
advances and kerning, 54 NFC/NFD accent pairs, independent subsets,
`æ/œ` distinction, and counter survival across fractional pixel origins.
The curve changes and phase-aware gate are specified in
[LLP 0164](../../llp/0164-exciting-build-runbook.plan.md#counter-opening-and-curve-finish).

`counter_refinement_selftest.py` pins v15's ten changed interiors against
v14: `A`, its six accents, `B`, `4`, and `8`. It checks unchanged exterior
geometry, bearings, advances, kerning, coverage, line metrics, accent
subsets and clock shaping. `stacked_counter_selftest.py` checks each
enclosed opening separately at 17px across fractional origins. Shape-specific
floors and the spatial identity of stacked counters are specified in
[LLP 0164](../../llp/0164-exciting-build-runbook.plan.md#triangular-and-stacked-counters).

The v13 pass redraws the seven marks at letter weight: acute and grave at
0.85·DIAG, circumflex at 0.75 with a lower apex, dieresis dots 0.12 em,
ring 0.19 em with 0.057 em walls, tilde at 0.70 and 0.46 em wide, and a
cedilla that is one cubic hook starting inside the base's bottom wall (a
separate neck stroke left a nub the composed `ç` could not round away).
Marks are still centered on the base's black bounds with the same gap;
the line ascender becomes 970. Mark composition rules are unchanged.

Two constructions from v13 extend the vocabulary without new fields: the
two-story `a` draws its hood as a single cubic centerline (a superellipse
quadrant with a 0.095 em rise folds its inner offset at this stroke), and
its bowl is a ring centered left of the body so the ring's far wall hides
inside the stem — a ring need not be centered on `W/2`. `1` gains a baseline
`bar` foot within the tabular cell. `legibility_selftest.py` checks the
exact 57-outline scope against v12, zero advance changes, the measured a/o
ink difference at 17px, mark and foot bounds, real GPOS values for the new
pairs, and unchanged clock pairs.

## 14. Spaces and contextual forms

`spaces` (v16) adds empty, encoded glyphs: each entry names a code point and
either an em `width` or `same_as` an existing glyph (the figure space takes
`zero`'s advance). V16 adds U+2007 figure, U+2009 thin, U+200A hair and U+202F
narrow no-break spaces; CLDR's English time format puts U+202F before AM/PM.

The runtime shapes with default features only, so forms that depend on layout
are chosen by `calt`, generated in `write_ufo()` from `contextual_alternates`
(`target`, `by`, `before`, `after`) and `glyph_classes`. A class member
`@unicode:<category>` selects every encoded glyph of that general category
(`Lu`, `Nd`), so contexts follow coverage. Rules whose glyphs a subset build
lacks are skipped, and class members are filtered to present glyphs. V16
substitutes `colon.clock` between figures and `hyphen/endash/emdash.case`
between capitals or figures. The default colon is a text colon on the
baseline; the clock colon is centred on the caps.


## 15. V17 optical finish and portable Latin

`features_v17` selects the new accent construction and the post-expansion
`v17_features.apply` stage. It adds 14 encoded, zero-advance combining marks,
optical mark variants, dot removal, mark-to-base and mark-to-mark anchors,
GDEF classes, and explicit `case` punctuation. Default `calt` clock and dash
substitutions remain. Both DFLT and Latin scripts register the positioning
features, including kerning. Canonical NFC/NFD forms shape identically.
The original accent files remain for historical builds; v17 files have a
version suffix. Above marks adapt to narrow bases, capitals and ascenders.
Localized side carons, Latvian marks, Romanian commas, cedillas and ogoneks
keep their distinct constructions. Encoded outlines fit the ordinary line
metrics; unusual below-descender combinations and arbitrary mark stacks require extra layout height.

`spacing_safety` runs after feature generation, so generated advancing forms
participate. Facing ink is sampled every unit with short curve chords. The
pass retains authored kerning and adds positive corrections only where the
native gap is less than 50 units. This reserves 30 units for maximum display
tracking and leaves 20 units of clearance before quadratic conversion.
The compiled-font check reads real GPOS adjustments and requires at least
48 units before tracking (18 after), allowing only conversion rounding.
Zero-advance marks are positioned by anchors and excluded from this
advancing-pair test. Clock-to-clock pairs are protected and fail the build
if they would need a correction. Standalone or stacked marks are not a claim
of collision-free spacing for every arbitrary sequence.

The renderer applies tracking between shaped clusters, not individual glyphs.
`RuntimeFont::display_or_fallback` tests the shaped whole string and the logical
17px floor. The self-contained comparison uses the same floor and conservative
NFC coverage selection. The product's global embedded text font is unchanged.

The v17 source package records all authored skeletons and accents, generated
UFO, scripts, frozen config, binary and toolchain pins. V16's complete source
package and binary hash are preserved independently. See
[rebuild instructions](handoff/REBUILD-v17.md) and
[LLP 0164](../../llp/0164-exciting-build-runbook.plan.md#v17-optical-finish-and-portable-latin).

## 16. V18 components, coverage and case

**Components.** A skeleton may list `components`: each names another skeleton
(`glyph`), a `scale`, an optional `weight` (default 1) and an optional
`offset` in the host's body coordinates. `expand_all` inlines the named
skeleton's strokes, rings and cuts: every coordinate is scaled about the
component's origin and moved by the offset, and each `W` in it becomes the
component's own width inside the host body, so both follow the width knob.
Stroke widths and ring walls scale by `scale × weight`; `weight` 1 is a pure
reduction. A component's cuts subtract from the whole host after the union,
like the host's own, so a component's clip can nick a neighbouring stroke
(`¼`'s slash leans to clear the `4`'s cap-height clip). A cut drawn with
absolute offsets only fits a pure reduction: the `4`'s counter cut assumes its
own stem weight, so the fractions use `weight` 1. `ª ¹ ² ³ ¼ ½ ¾` are built
this way; `expand_glyph` rejects an unresolved `components` key.

**Capital room.** `capital_room` maps spacing classes to em values added to
each side of uppercase skeletons (general category Lu, including barred and
joined capitals with their own code points). Accented capitals inherit their
base's advance as before. V18 adds 0.014 (flat), 0.007 (round), 0.004
(diagonal) and 0.005 (open): capitals had lowercase sidebearings around
counters half again as wide.

**Extra code points.** `extra_codepoints` maps a glyph to further code points
that share its drawing, its kerning and its contextual forms: U+2010 and U+2011
map to `hyphen`, U+2015 to `emdash`. The soft hyphen U+00AD stays unmapped.
Shapers hide it as default-ignorable, and a mapped glyph would show mid-word in
renderers that do not.

**`features_v18`.** A post-expansion stage after `features_v17` and before
spacing safety. It encodes `uni0237` as a copy of the dot-removed `j`, adds
`exclamdown.case` and `questiondown.case` (raised by cap height minus x-height,
so the dot tops the capitals and the foot meets the baseline),
`periodcentered.case` (on the capitals' middle) and `space.case` (the space plus
`case_space_em`). Default `calt` chooses them from context: a colon after two
capitals or figures, an inverted mark before two capitals, a middle dot between
capitals (directly or with spaces), and a space between capital words with at
least two capitals or figures on one side. Fences and guillemets stay on the
explicit `case` feature, because a one-sided context could raise one
parenthesis of a pair and not the other. The `case` feature gains the new
forms, and each alternate carries its source's kerning.

## 17. Bitmap strike (prototype)

The strike is a separate build (`scripts/fonts/exciting/strike.py`) that reads
the same skeletons and knobs and writes `EBDT`/`EBLC` into a copy of the
compiled font, plus per-size JSON and 1-bit atlases. It changes nothing in the
outline pipeline.

**Zones.** For a pixel size, the baseline is row 0 and the x-height, cap
height, ascender and descender round to whole rows (the ascender is at least a
row above the cap; the descender gains a row). Stems and bars round to whole
pixels, at least one. `fonts/exciting/strike/zones.json` may override any zone
per size.

**Pen.** Strokes are stamped along their sampled centerlines with a pen of
whole-pixel width: full-weight stems and bars take the zone widths; other kinds
round `BAR + (SW − BAR)·|tangent_y|` times the width scale. A steep segment
lays one horizontal run per row (a diagonal may widen by one pixel below 0.85
steepness); a shallow one lays one vertical run per column. A free end fills
its last row or column only when it covers at least half of it. The
design-to-row warp folds the overshoot onto the zone lines; a level sample pair
on a zone row (a plateau) steers by the tangent over one pixel, and a level run
whose design edge only overshoots a zone line stays inside it. Rings are
integer boxes with walls snapped to the zone stem or bar when the design wall
is the stem or bar, keeping at least a pixel of counter; filled rings are
squares, and a tittle sits one clear row above the x-height. Polygon cuts erase
pixels covered 35 % or more; superellipse cuts erase by centre test. Lone
pixels are removed, ink never starts left of the origin, and the advance keeps
a pixel of air right of the ink.

**Overrides.** `fonts/exciting/strike/overrides-{ppem}.txt` holds text art: a
header `# glyph adv=<px> top=<row above the top ink row>`, then rows from the
top with `#` for ink and `.` for paper; other `#` lines are comments. An
override replaces the drawn glyph whole.

**Alternates.** The strike covers every glyph the default `calt` can choose.
`colon.clock` and the `.case` dashes are drawn from their skeletons; the
capital colon and middle dot are the base glyph recentred on half the cap row,
the inverted marks are the base raised by cap minus x-height, and `space.case`
is the space plus the `hmtx` difference, at least one pixel.
