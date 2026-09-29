# LLP 0092: Exposure Sans System Font

**Type:** RFC
**Status:** Draft
**Systems:** Typography, System UI, Compositor
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-09-29
**Related:** LLP 0006, LLP 0058, LLP 0093, LLP 0094, LLP 0096, LLP 0157, LLP 0158, LLP 0159, LLP 0160

## Attribution

**The Inter-derived Exposure Sans versions (V1–V4 and A1–A3) are modified versions of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and
contributors, used under the SIL Open Font License 1.1.** The letterforms are
derived from Inter's. Expose contributes naming, integration, weight and optical-size
selection, rasterization, proportional scaling/optical remapping of the
owner-selected V2 working baseline, and A1's experimental contour edits. This credit is mandatory on every surface that names Exposure Sans and is enforced by
the derivative build. See [LLP 0158](./0158-derived-typeface-attribution.principle.md).

**Exposure Sans Original**, the separate 2026-09-14 study described below,
is drawn entirely from new coordinates. It uses no existing font as an
outline source and carries the repository's MIT license. The original study
does not change the provenance of any earlier version.

## Summary

Exposure Sans is Expose's system sans-serif. The design goal is **quiet
familiarity with a tiny amount of individuality**: plain, unobtrusive and crisp
at UI sizes, with subtle differences in actual letterforms rather than simply
renaming Inter. **Owner clarification, 2026-09-13:** the output should not read
as just Inter or Geist, but must remain "plain Jane boring" and never distract
from the screen's content. This supersedes the strict zero-personality rule.
Expressive display typography still lives in **Exciting** (LLP 0159).

The historical 2026-08-05 revision changed the design brief in three ways:

1. The personality budget is **zero**, not "subtle warmth". The former Phase 4
   ("warmth and character") is deleted rather than deferred.
2. The primary design targets are **vertical proportions**, stated numerically
   below, not curve character.
3. Crispness is treated as a joint property of the font **and the rasterizer**,
   which we also control. Half the work is not in the font.

This supersedes LLP 0006's provisional choice of shipping upstream Inter
unmodified. Upstream Inter remains the fallback if the refinement work slips —
it is a very good typeface and shipping it is not a failure.

## Motivation

### Familiar and effortless

**Owner direction, 2026-09-12:** pursue an ordinary, unobtrusive face; when
choices are close, use San Francisco as the direction reference. Familiarity
is useful. Removing Inter's recognizability is not itself a success criterion.
The previous motivation treated association with web dashboards as a defect
of the typeface; weight hierarchy, layout, and rendering also contribute and
must be controlled before attributing that impression to the outlines.

San Francisco guides proportion, spacing rhythm, and restrained hierarchy.
It is not an outline source or a bundled fallback. Inter remains the source
and the preserved reference; V2 is the working baseline. Judge running content at its actual display scale.

**Owner direction, 2026-09-13:** also explore a fresh Inter-based synthesis of
Inter, Geist, San Francisco and Helvetica. Alter the actual letterforms. Their
proportions are references, not the complete task. The fresh A1 study below is
separate from the V2 refinement sequence and need not inherit its proportions.

### Why quietness is the goal

A system typeface is read millions of times and looked at almost never. It sets
labels, timestamps, battery percentages, error messages. A conspicuous quirk can
become a tic with repetition. The current brief permits small, coherent changes
to curves, joins and terminals, while rejecting features that call attention to
themselves during ordinary reading. Tiny individuality is permitted; novelty is
not the objective.

The corollary is that suppressing personality does not make the design work
easier or less interesting. Neutral is hard. It requires the proportions, the
spacing, and the rasterization to all be right, because there is nothing else
to look at.

### Where the character goes instead

Splitting expression into a second face (LLP 0159) lets the system sans remain
quiet. The system still needs to shout occasionally —
alerts, onboarding, the lock screen, recovery mode, branding. Concentrating that
into a display face used at large sizes and low frequency is better than
smearing a little bit of character across every label in the OS.

## Design

### Measured starting point

Inter's proportions are outliers among screen grotesques. Measured from the
historical binaries on hand (glyph bounds, not declared metrics). The Inter/V1
entry uses its text master; the SF entry uses its default display optical size
28. These are not matched-size readability comparisons. Current V2 metrics
and the SF text reference are recorded in the version sections below:

| | x-height/em | cap/em | x/cap | `l`-to-x gap | `o` overshoot |
|---|---|---|---|---|---|
| **Preserved V1 / Inter text master** | **0.5459** | 0.7275 | **0.750** | **0.182** | **6.8**/1000 |
| SF NS | 0.5078 | 0.7046 | 0.721 | 0.197 | 9.8 |
| Helvetica | 0.5229 | 0.7173 | 0.729 | 0.194 | 15.1 |
| Arial | 0.5186 | 0.7158 | 0.724 | 0.197 | 11.7 |

Inter's text master has the tallest lowercase in this measured group and a
smaller ascender gap. Those numbers motivated the earlier proportion ladder;
they do not establish a reading disadvantage or a need to remove Inter's
recognizability. The updated brief values familiar, effortless reading.

In these measured faces, `l` and `H` are the same height. Lowering x-height
would open the ascender gap without moving ascenders, but that remains a
custom-outline experiment. The current integration instead uses Inter's
existing optical designs, whose coordinated changes are described below.

### Design targets

*Historical freeze, superseded as the working baseline by the owner's V2
selection below. Revised 2026-08-12 after tournament rounds 01–02 (LLP 0096, evidence in
`fonts/exposure-sans/decisions.md`). The proportion targets below were tested
and did not survive contact with 12–16px through the shipping rasterizer:
every x-height reduction lost to upstream on held-out material once the
tournament was calibrated, and the judges' evidence shows sub-pixel grid
alignment dominating proportion at UI sizes. The proportion direction is
parked, not disproven. The 2026-09-12 integration pass below changes the
rendering conditions; re-test that corrected pipeline before deciding whether
vertical grid fitting is necessary.*

| Property | Current | Target | Status / rationale |
|---|---|---|---|
| x-height / em | 0.5459 | **0.5459 (hold)** | **Frozen 2026-08-12, reduction rejected.** Former target 0.527 lost 0–16 to upstream in round 01; the 0.541/0.535 mild reductions won on in-set material but lost 0–16 on held-out material in calibrated round 02. Anchor rule applied |
| cap height / em | 0.7275 | **hold** | Unchanged |
| x / cap | 0.750 | **hold** | Follows x-height freeze |
| `l`-to-x gap | 0.182 | **hold** | Follows x-height freeze; the word-shape benefit was real at 12–14px in round 01 but cannot beat upstream pre-grid-fitting |
| `o` overshoot | 6.8/1000 | **6.8/1000 (hold)** | **Frozen 2026-08-12 by measurement:** the 10/1000 target alters ≤0.15% of pixels at 12–14px — sub-perceptual through the shipping rasterizer. Deferred to the `opsz` phase |
| Descender (`p`) | −0.2041 | **hold** | Already between SF and Helvetica |
| Apertures on `c e s a g` | Inter default | **hold (for v1)** | **Frozen 2026-08-12, round 03:** old-renderer judgments traded counter survival against typographic color; best cutback tied upstream 8–8. Re-test under the revised rendering conditions |
| Flat tangent at round extrema | Inter default | **extended** | Untested; the crispness lever, see below |

The proposed trade between smaller lowercase and wider apertures remains a
hypothesis. The old claim that opening apertures would recover more legibility
than reducing x-height costs was not established by the tournaments. Do not
reinstate the old numeric target on that reasoning alone.

Any future lowercase scaling still needs horizontal-stroke compensation and
spacing checks (LLP 0160); a metric edit alone is not an outline refinement.

### Quiet UI comparison

**Historical V1 integration, implemented 2026-09-12.** This section and its
saved comparison describe the first integration pass. The current product
uses V2, selected below, with the same weight, exposed optical-size and
rasterization policy. V1 used the existing Inter-derived variable font:

- `wght`: the requested weight, clamped to the font's 100–900 range; 500 and
  600 are real Medium and Semibold, not aliases for 400 and 700.
- `opsz`: logical font size clamped to 14–32. This is a first integration
  policy to evaluate, not a measured optimum. Device scale does not change it.
  The prior x-height freeze refers to the text master at opsz 14. Measured
  from the embedded variable face at weight 400, x-height/em is 0.545898
  at opsz 14, 0.542536 at 16, 0.529080 at 24, 0.522353 at 28, and
  0.515625 at 32. Upstream's coordinated design supplies the quieter large-size
  proportions; we do not apply a separate lowercase scaling transform.
- Positions: shaped fractional origins reach the outline scan converter.
  Layer scaling applies to outlines before rasterization, at device density,
  with clipping before allocating glyph coverage. No horizontal grid snapping,
  synthetic weight, new hinting, or coverage-gamma change is added.

The identical-scene comparison is
[`docs/text-rasterization-samples/quiet-ui/index.html`](../docs/text-rasterization-samples/quiet-ui/index.html).
It holds content, layout, requested weights, colors, and logical sizes fixed
and shows before/after at 1× and 2× in both polarities. Settings use 500 labels,
600 headings, and 400 descriptions/body text. These are specimen roles, not a
new global app style override. Its optional native system-font view provides
San Francisco on macOS using the browser; it is a visual reference, not a
controlled cross-rasterizer experiment. No Apple font binaries or reference
screenshots are distributed.

**Evidence and limits:** automated checks establish genuine intermediate ink
weights, fractional coverage, device-scale rendering, shaping/raster variation
agreement, and harness/product pixel parity. Visual review finds less heavy
headings and finer 2× edges; paragraph changes are small. This is an engineering
comparison, not a new tournament or evidence of faster human reading. Physical
phone and owner acceptance remain unmeasured. The combined comparison does not
identify the independent aesthetic benefit of every axis; use ablations before
claiming an optimal opsz policy or changing outlines.

### Preserved versions and San Francisco studies

**Owner-directed experiment, 2026-09-12:** preserve the quiet UI version and
make another font two steps further toward San Francisco. The product font
initially remained V1; the subsequent owner choice below promotes V2.
Tag `exposure-sans-quiet-v1` at `1b04fef` preserves V1's complete
renderer/font state; `fonts/exposure-sans/versions/ExposureSans-QuietV1.ttf`
preserves the exact 878,436-byte binary independently. Its four comparison
images remain pixel-identical to the original quiet UI “after” images.

V2 and V3 are separately named, Inter-derived variable binaries (© 2016 The
Inter Project Authors, SIL OFL 1.1). Their deterministic builder restricts
Inter's source optical range to 14.75–29.5 (V2) and 15.5–27 (V3), re-exposes
each as 14–32, and scales the complete font by 2015/2048 and 1983/2048
respectively. Outlines, deltas, advances, kerning and anchors move together.
This preserves coordinated optical designs; it is not the previous isolated
lowercase shrink. The creation of these studies did not itself choose a
default or overturn historical tournament results. Weight 100–900, coverage and
OpenType behavior remain available. V4's subsequent audit found unresolved
named-instance labels in preserved V2; V4 repairs its own menu, while the
historical binaries remain byte-identical. No Apple font data enters the builder.

The measurable direction is smaller letterforms: regular cap height moves
0.72754 → 0.71582 → 0.70459 em; smallest-optical-size x-height moves
0.54590 → 0.53564 → 0.52637. The V3 endpoints approximate local SFNS.ttf
measurements at weight 400 (text optical size 17: cap 0.70459, x 0.52637;
display optical size 28: x 0.50781). The optical interpolation and spacing
remain approximations. Uniform scaling also makes small text more compact
than SF Text in some passages; do not claim an exact imitation or better
reading from height matching alone.

[`fonts/exposure-sans/versions/index.html`](../fonts/exposure-sans/versions/index.html)
compares V1/V2/V3 with fixed compositor, layout, content, requested sizes and
weights, both polarities and 1×/2× density. It provides font downloads and an
editable browser proof, plus the native SF reference on macOS. The feature-gated
`HeadlessBackend::with_study_font` selects a process-lived study font for the
same scene pipeline without changing the product's embedded default. Build,
restore and verification commands are in that directory's README.

Geometry and shaping checks cover axis boundaries, composites, non-Latin
glyph samples, kerning, mark offsets and tabular figures; manifests record
parameters and source/output hashes. Visual inspection finds V3 smaller and
more restrained, with tighter body text. This is an owner-reviewable study,
not tournament evidence, a reading study, or physical-phone acceptance.

### V2 working baseline

**Owner selection, 2026-09-12:** “Let's make V2 the working baseline.” The
CPU product font is now an exact copy of
`fonts/exposure-sans/versions/ExposureSans-V2.ttf`, SHA-256
`3b3b8bee05347277c9b75c38fd3186eda3646528649066d10240caf3f4d58816`,
884,384 bytes. The comparison viewer initially opened on V2; it now opens on
the V4 candidate below. V1's binary, images and
checkpoint tag remain preserved, and V3 remains an available study.

V2 is the design starting point for further work as well as the embedded
font. Its regular text-master x-height is 1097/2048 (0.535645 em), cap height
1466/2048 (0.715820 em). Keep these overall proportions for the next pass.
The owner chose it following a visual preference for its balance of calmness
and small-text presence; this is not a measured readability win or acceptance
of the entire RFC. New candidates must identify their V2 source hash and
compare against untouched V2; keep V1 as an additional control. The August
static candidate tooling still targets its historical upstream input and
must be rebased and its outputs namespaced before reuse for V2 work.

### Proposed refinement priorities after V2

**Initial recommendation; the owner subsequently authorized the feasible V4
implementation described below.**
Retain V2's overall proportions and the neutral brief. Prioritize ordinary
labels, paragraphs and numbers over enlarged alphabet specimens. Investigate
the following in order, keeping font, layout and renderer changes separable:

1. **Spacing and kerning.** V2 scales advances and kerning with outlines.
   Test sidebearings, word spaces and spacing by optical size independently
   of letter size. Start with 12–17px settings, notifications and paragraphs;
   check ordinary pairs (`rn`, `ri`, `ft`, `tt`) as well as `To`, `Ta`, `Wa`
   and punctuation. Seek even rhythm, not uniformly tighter text. Recheck
   accented equivalents and wrapping before promoting a spacing change.
2. **Small-text optical design.** The current logical `opsz` policy clamps
   every size below 14 to the same master. Evaluate whether 11–13px needs
   more open counters, a little more spacing or stronger fine strokes while
   16–17px retains V2's current presence. Keep the transition to headings
   smooth and independent of device density. No further global shrinking.
3. **Rendering and perceived weight.** Evaluate fractional positions, stem
   coverage, curve subdivision and coverage blending at 1×/2× and relevant
   fractional scales. The current scan converter is unhinted and blends in
   sRGB; neither full grid fitting nor a linear-light switch is assumed to
   improve it. Trial vertical fitting or restrained darkening only against
   saved V2 output, in light/dark and low-contrast contexts.
4. **Weight hierarchy and accessibility.** Proof Regular, Medium and Semibold
   together at actual UI sizes and test a stronger-text accessibility mode.
   A possible later grade axis would alter ink while keeping advances stable;
   it is not provided by the current `wght` axis and needs dedicated design.
5. **Individual glyphs and ambiguity.** Examine `a e s c g`, round/straight
   balance, joins and terminals where normal-size reading reveals a problem.
   Re-test apertures only with evidence; August's openness/ink trade remains
   relevant. Proof `I l 1`, `O 0`, `rn m`, `cl d`. Keep conventional defaults;
   identifiers and codes use Exposure Mono per the existing policy.
6. **Numbers and punctuation.** Proof clocks, percentages, prices, dates,
   decimals, signs, brackets, quotes, ellipses and colons. Use existing
   proportional/tabular features by UI role before drawing new digits.
   Counters should not jump as numbers change; prose should keep natural
   spacing. Feature selection is also a shaping/API task, not just a font edit.
7. **Vertical metrics and alignment.** Check baselines, line gaps, accents,
   descenders and icon alignment in buttons, menus and dense lists. Avoid
   clipping or vertical movement with weight changes, text enlargement and
   language changes. Separate font metrics from component padding/leading.
8. **Italics and character coverage.** Produce and proof a matching V2 italic
   when needed; the current study covers upright only. Audit accented Latin,
   Greek, Cyrillic, combining marks, currency and symbols across weights.
   Match fallback scale and baselines for other scripts/emoji. Paragraph bidi,
   script itemization and fallback remain text-system work, not outline fixes.
9. **Release quality and evaluation.** Check interpolation throughout the
   axes, naming/OFL, glyph and anchor coverage, font validation, package size
   and deterministic builds. Keep versioned candidates; change one factor at
   a time and compare on held-out UI strings and real devices with enlarged
   text and stronger-text settings. Retain changes with a visible, repeatable
   benefit; do not manufacture differences just to make the derivative distinct.

Apple's [UI typography explanation](https://developer.apple.com/videos/play/wwdc2020/10175/)
is a useful reference for coordinating optical size, tracking and leading;
its [font overview](https://developer.apple.com/fonts/) also describes
contextual number/punctuation behavior. These inform experiments, not copied
outlines or target numbers. The next concrete proposal should be a small V2
spacing ladder plus a separate small-text rendering comparison.

### V4 refinement candidate

**Owner-directed experiment, 2026-09-12:** implement the feasible refinement
work now and produce V4. This authorizes a separately named font candidate,
not acceptance of this entire RFC. **V2 stays the working product baseline.**
V4's upright uses the preserved V2 binary; its genuine italic uses a pinned
historical Inter-derived italic with the same V2 proportional transform.
Both retain Inter attribution and SIL OFL 1.1. No Apple data enters the build.

The candidate preserves V2's body/display geometry, adds optical spacing,
word-space and bracket padding, and small `rn`/`ri`/`ft` adjustments that
include accented forms and skip combining marks. A new optical master at 11
adds modest stroke strength below 14. The upright regular caption master
also has a guarded 3/1000 em terminal cutback; this tapers to zero at body
sizes and weight endpoints. Inter's weight mapping, ordinary glyph defaults,
tabular/proportional figures, contextual clock colons and language features
remain intact. Glyph shifts are coordinated with composites and anchors.

The font exposes `opsz` 11–32, default 14, and `wght` 100–900. The renderer
now clamps optical size to the selected font's own range, so V2 still behaves
as before while V4 can reach its caption design. Typographic/hhea line
metrics remain V2's across weights and styles; Windows clipping metrics
enclose the complete master control-point envelope with a rounding guard.
V4 has complete Text/Display instance labels, STAT axis values and italic
style linking. It repairs the older derivation's missing menu labels without
altering any preserved font. A future promotion of V4 remains an owner choice.

The [versioned comparison](../fonts/exposure-sans/versions/index.html) now
opens on V4 and includes editable size/weight/italic/tabular controls plus
1×/2× light/dark product sheets. The original twelve V1–V3 images stay
unchanged. [V4's notes](../fonts/exposure-sans/versions/V4.md) record exact
parameters, source provenance, reproduction commands, spacing ablations,
rendering measurements and validation findings.

**Evidence:** geometry/shaping tests cover axes, marks, numbers and metadata;
every glyph is checked for clipping over a 7×4 size/weight grid in both
styles. Both fonts pass OpenType Sanitizer. FontBakery still reports inherited
rare case-pair gaps and mark/interpolation/internal-glyph warnings, plus its
own update check and a manual-inspection warning for flattened `dcaron`; the
full status is retained in the notes, not represented as a clean lint pass.
Preserved font hashes and the V2 product selection are regression checks.

Inspection of half/selected/1.5× spacing and a spacing-only ablation supports
the selected middle setting as a restrained review candidate. No tournament
win or human reading advantage is claimed. A separate 8×8/16×16/32×32
antialiasing trial reduced numerical error with more samples but did not
justify a renderer change on the visual/performance evidence gathered here.
Keep sampling and blending fixed in the V4 comparison. Physical-device
evaluation, hinting/grade design, expanded language coverage and full
bidi/fallback integration remain future work.

### Where crispness actually comes from

In rough order of contribution at UI sizes:

1. **Grid fitting** — snapping baseline, x-height, and cap height to whole
   pixels. This is a rasterizer property.
2. **Gamma-correct coverage and stem darkening** — also the rasterizer.
3. **Consistent stem widths** — font, and it is why the weight compensation
   above matters.
4. **Long flat tangents at round extrema** — font. The vertical extent over
   which the outline stays within ~1% of its extremum determines whether a round
   letter rasterizes as a consistent-width column or a smear. This is
   measurable, so it is a target rather than a matter of taste.
5. **Curve quality everywhere else** — font, and the least of the five.

The previous plan spent its largest phase on (5) under the name "warmth" and
said nothing about (1) or (2). We ship our own rasterizer
(`product/backend-headless/src/exposure_sans.rs`, per LLP 0157), so we control
both halves — a position almost nobody designing a typeface is in. The
rasterizer requirements now live in LLP 0096 Phase 0.

**Vertical grid fitting, 2026-09-26.** The owner found the 1x specimens at
11–18px soft and asked for special rendering at small sizes. The rasterizer
now fits glyphs below 24 device pixels per em
(`product/backend-headless/src/pixel_fit.rs`). Baseline, x-height, cap height,
ascender and descender, and each horizontal stroke, land on whole device rows;
horizontal positions stay fractional. A FreeType comparison came first:
vertical-only fitting was visibly crisper with spacing intact, while full
fitting with integer advances produced the uneven letterspacing this RFC
rejects. The product enables fitting by default (`EXPOSE_TEXT_FIT=off`
disables it); the specimen harness asks for it per job. See
[Original 08](../fonts/exposure-sans/original-08/README.md#small-sizes) and
LLP 0006 § Rendering configuration. At the target phones' density it touches
only text under about 9pt; its value is at 1x and 2x.

### Character variants: default to Inter's defaults

Inter ships an unusually large set of character variants — "Compact f",
"Compact t", "Flat-top three", "Capital G with spur", "Alternate one",
disambiguation sets. Curating these is the cheapest available source of
identity, which is exactly why we mostly decline it.

The rule: **use Inter's default form unless a variant measurably reduces
misreads without adding flavor.** Disambiguation forms — tailed `l`, slashed
zero — are noticeable, and noticeable is disqualifying here. They belong in
Exposure Mono (LLP 0093), where code, hashes, and identifiers actually live.

**Owner exception, 2026-09-26:** the Original drawings keep a short footed
default `l`. Original 07 removed it under this rule; after seeing the plain
stem, the owner chose the foot, and Original 08 restores it. The slashed
zero and every other disambiguation form stay opt-in.

This implies a system decision worth stating plainly: **the OS renders serial
numbers, 2FA codes, hashes, and identifiers in Exposure Mono, not Exposure
Sans.** That is a better fix for character ambiguity than compromising the
neutrality of the text face, and it removes the main argument for putting
disambiguation forms in the Sans at all.

### Anti-goals

Explicitly not doing these, and each is a thing a well-meaning revision might
propose:

- No conspicuous signature glyph. Subtle, consistent individuality across
  letterforms is allowed by the 2026-09-13 owner clarification.
- No single-story `a`, no geometric `o`, no humanist calligraphic stress.
- No ink traps or optical tricks visible below 20px.
- No decorative alternates enabled by default.
- No tightening toward a "designed" look; even color beats fashionable spacing.
- No attempt to be distinctive at display sizes — that is Exciting's job, and
  competing with it makes both faces worse.

### Fresh letterform study A1

**Owner-directed experiment, 2026-09-13.** Exposure Sans A1 is a modified
version of Inter, © 2016 The Inter Project Authors, SIL OFL 1.1. It starts from
a pinned upstream Inter binary, independently of V1–V4. Geist is a reference
and local proof font, © 2024 The Geist Project Authors, SIL OFL 1.1. San
Francisco and Helvetica inform proportions and visual direction; their font
binaries and outlines are not included in the build or distribution.

This is a deliberately small first contour study, not a claim to have completed
a new alphabet or literally averaged four incompatible outline sets. Seven
base glyphs change: `a c e g s r n`. Composite descendants inherit the edits.
The remaining glyphs retain Inter construction. The edits establish a proposed
shared direction: flatter terminal cuts, gentler shoulder transitions, a small
curved exit foot on `a`, and a restrained descending bowl on `g`. `e`'s crossbar
moves down without thinning it. `g`'s bottom stroke is lifted, not compressed.
Detailed point groups and their guarded topology are in
`scripts/fonts/build_exposure_average.py`.

The common proportions use the arithmetic mean of reference cap and lowercase
heights (Inter text/display, Geist Regular, SF text/display and Helvetica
Regular), implemented using Inter's coordinated optical-size designs plus
uniform scaling. They are design starting values, not a proven optimum.
Advances, kerning and positioning are identical between the control and sculpted
font at a given weight/size, so changing the contours does not change wrapping.
The `FORM` axis moves from 0 (unsculpted control) to 100 (A1, default), isolating
the letterform work. `wght` spans 100–900 and `opsz` spans 14–32. Edits taper at
the weight extremes. Existing language and number features remain available.

The [editable proof](../fonts/exposure-sans/average/index.html) puts paragraphs
and UI text before enlarged contour overlays. It includes original Inter and
Geist references, local system/Helvetica references, and fixed comparison
sheets rendered with the available Expose font harness at 1×/2× in both
polarities. Sources, font files, build instructions, and limitations live in
`fonts/exposure-sans/average/`. This is an initial visual/engineering study, not
a tournament result or proof of distinctiveness or improved readability.
**V2 remains the selected product baseline.** The owner subsequently liked
this direction and requested the alphabet extension below.

### Alphabet extension A2

**Owner direction, 2026-09-13:** complete the remaining letterforms. Exposure
Sans A2 remains a modified version of Inter, © 2016 The Inter Project Authors,
SIL OFL 1.1. It preserves A1's seven original outlines and proportions while
extending their quiet treatment across the supported upright character set.
A1's artifacts remain preserved.

The common curve rule lengthens unambiguous quadratic handles along their
existing horizontal or vertical tangent lines, by at most 8/2048 em and 12% of
the original handle length at Regular. Endpoints and tangent directions stay
fixed; marks scale the change down. Explicit topology-guarded edits coordinate
shoulders, crossbars, terminals and diagonal joins in the remaining Latin
letters and figures. The curve rule also reaches standalone Greek, Cyrillic,
extended Latin, mark and punctuation outlines. Composite descendants inherit
changes through their actual component graph. This is a shared contour
treatment, not a separate redesign of each script or a literal outline average.

The inventory accounts for all 2,937 glyphs: 618 directly edited, 1,469 inheriting
edits, seven preserved A1 bases, 489 retained constructions, 332 retained
technical/geometric symbols, and 22 spacing/control glyphs. Plain `I` and `l`,
and other constructions with no justified change, remain conventional.
Completion does not require a distinguishing quirk in every letter. The
implementation lives in `scripts/fonts/exposure_sans/alphabet.py`.

A2's FORM axis compares **A1 at 0 against A2 at 100**. The seven original
letters are preserved throughout, with stable advances, kerning, mark anchors
and line metrics. Intentional left-edge changes update sidebearings without
changing advances. FORM deltas use zero-error IUP compression; the historical
weight/optical compression policy remains. The reconstructed control is exact
at Regular/Text; tiny differences elsewhere are measured in the verification
record. Paired paragraphs and raster sheets load preserved A1 directly.

The [A2 proof](../fonts/exposure-sans/average/a2/index.html) includes paragraphs,
UI text, Latin/Greek/Cyrillic specimens, basic-Latin contour diagrams, and
Regular/Bold sheets through the available Expose renderer in both polarities
and densities. The directory's README, `glyph-inventory.json`,
`verification.json` and `renders.json` record scope, dispositions and evidence.
Checks cover source coverage, A1 preservation, shape/spacing isolation, language
and number features, finite closed outlines and sampled contour intersections.

This completes the upright alphabet-extension request as a candidate. It is
not evidence of a preference win, independent script-specific design, complete
production certification or physical-device acceptance. **V2 remains the
selected embedded product baseline.**

### Helvetica and San Francisco direction A3

**Owner direction, 2026-09-13:** nudge the completed alphabet toward Helvetica
and San Francisco so it is less obviously Inter. Exposure Sans A3 remains a
modified version of Inter, © 2016 The Inter Project Authors, SIL OFL 1.1.
Those two faces inform visual direction; their outlines are not build inputs.
A1 and A2 remain preserved candidates.

A3 combines a small proportion change with targeted contour edits. The
Regular/Text lowercase moves from 0.53125 to 0.52686 em; capital height stays
0.71484 em. The source optical design advances by 2.6 units at Text and 1.2 at
Display, coordinating counters, strokes, advances, kerning and mark positioning
instead of vertically squeezing letters. There is no added global tracking
compression. This is an owner-directed aesthetic experiment under the revised
rendering conditions, not reversal of the historical tournament results or a
claim of better reading performance.

At Regular, `c e s` receive level terminal cuts; the `c` opening is slightly
quieter and `e`'s exit modestly lifted. `a` develops its curved exit a little,
`r` loses some shoulder flare, and `t f` have more upright hook cuts. Dots
receive a restrained rounded-square treatment, inherited by `i j`, dotted
accents and punctuation, with their extrema retained. Explicit contour edits
taper at weight extremes. Other constructions retain A2's treatment while
participating in the coordinated optical design.

FORM compares reconstructed A2 at 0 with A3 at 100. Unlike A2's original
comparison, proportions and spacing intentionally vary along FORM. The
[proof](../fonts/exposure-sans/average/a3/index.html) uses the actual preserved
A2 font for the left paragraph, contour overlays and raster references.
Weight and optical axes remain 100–900 and 14–32, with stable line metrics.
Implementation is in `scripts/fonts/exposure_sans/grotesque.py`; the directory
README, manifests and verification records describe the scope and checks.
Four overlaps exposed by the optical shift are independently reproduced in
unmodified Inter at those source positions; the geometry audit records them
as inherited upstream constructions, rather than waiving unexplained crossings.
**V2 remains the embedded product baseline.**

### Original drawing study

**Owner direction, 2026-09-14:** after the Exciting Lilt experiment, create
a new Exposure Sans from scratch, keeping the mission of plain, unobtrusive
text with the tiniest amount of individuality. This explicitly permits an
original drawing independent of the Inter-based V2/A-series workflow above.
It is an aesthetic candidate for owner review, not acceptance of this RFC or
promotion to the product default. **V2 remains the embedded baseline.**

The separately named **Exposure Sans Original** lives in
[`fonts/exposure-sans/original/`](../fonts/exposure-sans/original/). Every
letter, figure, mark and symbol originates in
`scripts/fonts/exposure_original/drawing.py`. The builder reads no upstream
font, traced reference, raster alphabet or Exciting/Lilt outline. Shared
fontTools, UFO, pathops, HarfBuzz and rendering infrastructure are tools;
they contribute no typeface drawing. Original sources and binaries use the
repository's MIT license.

The drawing uses a 1,000-unit em, 520-unit lowercase, 710-unit capitals and
734-unit ascenders. These are this study's own proportions, not a new
universal screen-font target or a reversal of the historical tournaments.
The broad direction is familiar grotesque construction: two-storey `a`,
open returning `g`, mildly oval bowls with slightly sustained tangents,
modest stroke contrast and steady sidebearings. The small `a` exit and
relaxed shoulders distribute individuality across ordinary text. There is
no signature glyph or default decorative alternate.

Four independently generated upright weights—Regular 400, Medium 500,
Semibold 600 and Bold 700—control vertical, horizontal and diagonal ink
separately. They are static fonts, not a variable font or synthetic browser
emboldening. They share the same outside dimensions; the Original 02 review
below identified this as a limitation of the heavier weights. Optical revisions include balanced `m` shoulders, a four that
stays open in Bold, a weight-aware `e` crossbar/counter, joined ogoneks and a
continuous section sign. There are 477 mapped characters: printable ASCII,
complete Latin-1 and Latin Extended-A, selected additional Latin, combining
accents, punctuation, currency and arrows. This is not a non-Latin design.

Proportional figures serve prose; `tnum` supplies stable 590-unit figures
and 280-unit colon/decimal punctuation. `zero` and `ss01` offer a slashed
zero and distinct `I/l` when explicitly requested. Conventional forms stay
the default. Real GPOS kerning inherits through accented letters; mark and
mark-to-mark positioning and dot removal support decomposed text. There is
no italic in this first original family.

The [editable specimen](../fonts/exposure-sans/original/specimen.html)
presents reading and interface text before the enlarged alphabet, with
weight/size/spacing controls, light/dark paper, tabular figures, downloads
and an optional native system-font comparison. Its designed PNG uses
HarfBuzz/FreeType; the separate small-size ladder uses the available Expose
font harness with both polarities. Neither is a running-device screenshot.
No browser surface was connected for a live interaction pass; the HTML and
its links/scripts are checked statically.

Validation covers all twelve TTF/OTF/WOFF2 binaries, each glyph's contour
integrity and line-metric clearance, 262 NFC/NFD equivalences per weight,
marks, alternate features, real kerning, every minute of a tabular clock,
and byte-identical rebuilds of binaries and all four UFO sources. TrueType
and WOFF2 include natural-mode ttfautohint instructions for 8–40 ppem, with
the extra x-height-increase option disabled. The Expose rasterizer still
uses its existing unhinted outline pipeline.

The counter proof renders `o e A B 8` at 12, 14, 16 and 20px in all sixteen
quarter-pixel origins and both polarities (2,560 images). It measures actual
background inside the vector-defined counters. Each counter retains at
least 0.5 pixel² of weighted background and a pixel with at least half
background coverage. A separate half-coverage flood-fill diagnostic records
32 nonclosed/ambiguous cases: subpixel Regular borders can connect a healthy
counter to the surrounding background. This is not counted as clogging,
and the diagnostic is not silently discarded. The full measurements,
FontBakery reports and their remaining warnings accompany the family.

These checks and visual refinements establish a usable original study.
They do not establish faster reading, a preference win, native-language
approval of every accent, physical-device acceptance or production promotion.

### Original 02 optical masters

**Owner direction, 2026-09-14:** revise the original drawing after the supplied
small-text review. Correct its light Regular and inward-only weight growth
before making aesthetic claims against V2. Preserve its restraint, ascenders
above capitals, modest t/a details, and coherent bowl/shoulder construction.

The new **Exposure Sans Original 02** is a separately named family in
[`fonts/exposure-sans/original-02/`](../fonts/exposure-sans/original-02/).
Original 01 is superseded and retained only as history; it is retired from active comparisons. Its original coordinates were the starting point
for independently editable Regular and Bold coordinate masters; no Inter or
other third-party outline is used by the builder. The historical coordinate builder used `drawing.py` and `masters/*.json`.
Those inputs are preserved in the 02 archive and commit `fcc80a4d`; the active
source tree now uses the authoritative 03 UFO masters described below.
Only two endpoint weights are drawn. Medium, Semibold, and the continuous
`wght` 400–700 axis interpolate geometry, advances, anchors and GPOS kerning.
The first version's scattered stroke-delta coefficients are absent from this
build. Compatible UFO masters and a designspace are delivered alongside the
variable TTF/WOFF2 and four static TTF/OTF/WOFF2 styles.

The Regular stem moves from 78 to **86 units**. Bold moves from 126 to **144**,
with wider outside contours and independent sidebearings. The n advance grows
584→612 between the new masters, while its Bold counter is 202 units instead
of Original 01's 196. The Bold e bar thins from 110 to **94 units** while its
upper counter grows. General Bold horizontals are 104 units. The m shoulders,
a/g joins, i/l/I centering and @ progression are corrected separately; Bold
does not use the Regular's fixed advances or merely push counters inward.

Other edits are a contained curved Q tail, independently drawn 9, a narrower
g return, a larger ampersand upper eye/arm, and restrained angled r/f terminals.
Small figures, copyright/registered lettering and trademark letters have optical
drawings, and ordinals use uniform scaling from a heavier drawing. Weight-specific
kerning adds Av, Ay, ry, y-period and figure pairs. The 477-character inventory,
proportional/default figures, tabular alternates and optional I/l/zero forms remain.

Before drawing changes, Original 01 was rendered through the **same unchanged
product scenes** as V1–V4, at 1×/2× and both polarities. A font-harness-only
static-family selector makes those scenes use its actual weight files. The
new variable font uses the existing compositor's per-run axis selection.
The [comparison page](../fonts/exposure-sans/original-02/comparisons/index.html)
preserves the baseline and final scenes. The production embedded bytes remain V2.

An order-swapped, blinded ladder tested x-heights 520, 527, 535, 542 and 550
after weight correction, with V2, Original 01, identical-image controls and a
degraded reference. Two fresh Codex judge contexts passed the controls. All
64 neighboring-height judgments were ties. Across the actual typeface pairs,
149 judgments tied and 11 were decisive; the few decisive judgments do not
establish a fine-grained height ranking. **535 is selected to match V2's
535.645-unit apparent lowercase size**, supported by the absence of a contrary
ladder preference, not an asserted perceptual optimum. Capitals stay 710 and
ascenders 734. Two separate held-out passages test final files at 12–18px,
400/700, both polarities, and both nominal and size/stem-matched V2 settings.
Those final comparisons yielded 80 ties and 16 decisive judgments. All decisive
votes came from one judge: six favored Original 02 over nominal/matched V2,
while ten favored Original 01's lighter Bold over Original 02. Both judges
passed every control. The mixed result does not establish an aesthetic win.
Raw ballots, controls, responses and results live in the candidate's evaluation
directory. These are same-model-family visual screens, not the complete
multi-family/device acceptance program or measured reading-speed evidence.

**Line metrics are deliberate:** hhea and typo are 953 / −237 / 0, for a
1.190em box instead of Original 01's 1.260em. V2 is 1.190430em; the residual
line-height difference is under .008px at 18px. Windows ink-clearance metrics
stay 1040 / 290 for accents. Changed glyph advances can change wrapping;
matching the line box alone does not guarantee identical screen layout.

Validation checks all fourteen binaries, 262 normalized spelling pairs per
style, marks, real kerning, 1,440 tabular clocks and 169 tabular pairs. Contour
integrity and i/l/I centering pass at thirteen weights from 400 through 700.
The compatibility pass aligns corners and splits smooth Bézier arcs exactly;
an intermediate-weight defect in 2 was caught and corrected before the final
family checks. Every source and binary rebuilds byte for byte. The 2,560-render
counter test keeps all counters above its survival floor; the tightest 12px
Bold e retains 1.955 pixel² and 82.7% brightest eligible background, versus
1.218 pixel² and 62.4% in Original 01. FontBakery reports 531 passes, zero
failures/errors and 18 retained soft-hyphen/side-caron warnings. No italic,
non-Latin design, human reading study, physical-device acceptance, or product
font promotion is claimed by this candidate delivery.

### Original 03 multilingual family

**2026-09-14 — scope:** the owner requested a focused Bold revision and then
explicitly included Vietnamese, Greek, Cyrillic and italic in this delivery.
[Original 03](../fonts/exposure-sans/original-03/README.md) was the current
original-drawing candidate until Original 04 (below). Original 02 remains its baseline; Original 01 is
superseded. The embedded product font remains the Inter-derived V2, credited
under LLP 0158. This revision does not accept this RFC or promote a system font.

Regular retains the 535-unit x-height, 710-unit caps, 734-unit ascenders and
86-unit stem. Bold retains 144-unit stems and independent advances, while the
e bar becomes 92 units, shoulder joins open further, and Ж/ж lose excess join
weight. The @ becomes smaller without shrinking its inner eye; the Bold word
space narrows to 248 units. These changes target evenness in running text.

The family has four upright weights and four corresponding true italics, plus
separate upright and italic `wght` 400–700 variable fonts. The 10-degree italic
has an independently drawn single-storey a, descending f, footed l and contained
g return, plus Cyrillic running forms and Serbian/Macedonian `locl` variants.
Macedonian precomposed ѓ and decomposed г + acute select the same localized
body. Script-specific accent positions remain interpolatable.

All styles map **1,093 characters**. Coverage includes all Vietnamese vowel/tone
forms and O/U horns, modern and polytonic Greek letters with their combining
and standalone accents, and Cyrillic U+0400–045F plus Ґ/ґ and additional
canonically composed letters. The documented Cyrillic scope covers Russian,
Ukrainian, Belarusian, Bulgarian, Serbian and Macedonian alphabets; it does not
claim all extended Cyrillic or the entire V2 inventory. No optical-size axis is
included. A final Vietnamese pass lengthens the U-specific horn above and
beyond the stem, with dependent advances adjusted; native 16/18px diagnostic
pairs compare ư against plain u. Unicode and typographic references informed
orthography, never the outline data.

Four integer-coordinate UFO masters and two designspaces are authoritative.
The active Original 02 Python drawing generator and path-string JSON masters
are retired; its corrected historical archive and git history retain them.
The Original 03 compiler reads UFOs, resolves joined components on export
copies, and preserves the sources. Medium/Semibold, advances, anchors and
kerning interpolate from two endpoints for each style. Continuous cedilla and
ogonek outlines avoid topology errors found in intermediate-weight testing.

Hhea and typographic metrics stay **953 / −237 / 0**. Windows ink-clearance
metrics increase to 1160 / 290 for the expanded accent inventory. The 1.190em
line box preserves Latin UI leading, but tightly set lines containing tall
accent stacks and descenders need more leading. Dedicated multiline proofs
show both 1.19em and 1.45em. Matching metrics does not promise identical wrapping.

The delivered validation report covers all 28 binaries, NFC/NFD shaping,
localized forms, tabular clocks, marks, kerning, source integrity and a fresh
byte-for-byte rebuild. It exercises 26 variable outline instances and 12,288
counter rasters across four sizes, both polarities and sixteen pixel origins,
including @ and representative Greek/Cyrillic counters. FontBakery reports are
preserved separately. These checks establish mechanical properties, not reading
speed, native orthographic approval or an aesthetic advantage over V2.

The [review record](../fonts/exposure-sans/original-03/reviews/README.md) preserves
frozen visual inputs and actual GPT/Codex and Claude Opus responses. These are
qualitative reviews from different model families, not a new blinded tournament.
The first review caught Greek breathing orientation/placement, Macedonian ѓ,
italic џ tail, Vietnamese accent separation and Bold symbol/join issues; the
focused proof suite records the corrections and their small-text behavior.
Historical Original 02 vote files now withhold rankings below LLP 0160's
explicit decisive-vote floors; no preference win is inferred from mostly ties.

Identical 1×/2× product scenes compare 02, 03 and V2. The available bench had
no verified phone-camera setup, so this delivery contains rendered evidence,
not device photographs. A physical-device photo pass, native-reader review
and an explicit promotion decision remain before treating this original
family as the system font. The reproducible font milestone is separately
reviewable through the specimen, language proofs and editable source package.

### Original 04 heavy-master and spacing corrections

**2026-09-24 — owner-requested review.** The owner asked for a fresh look at
the face as a set, glyph by glyph and in common usage, and a new version
based on what should be different, keeping Original 03.
[Original 04](../fonts/exposure-sans/original-04/README.md) was the current
original-drawing candidate until Original 05 below; 03 and 04 are preserved. V2
remains embedded. The drawing, proportions, coverage, styles and line metrics
are 03's. Three measured problems are corrected.

**Heavy-master diagonals.** The Bold and Bold Italic masters kept their
diagonal strokes at or below Regular width while stems grew from 86 to 144
units. Measured perpendicular to the stroke, the Bold N diagonal was 0.47 of a
stem (Regular 0.96, V2 Bold 0.86, SF Bold 0.72–0.91 across comparable
strokes). Because Medium and Semibold interpolate, every weight above Regular
had diagonals that lightened as the stems got heavier. In 04 the straight
diagonals of N, M, K, k, z, Z, 2, 7, the 1 flag and A, their Cyrillic, Greek
and Latin relatives with separate outlines, the math operators, arrowheads,
guillemets and superior flags move outward along their normals, with joins
re-intersected and point structure untouched. Bold now measures 0.80–0.89 of a
stem on those strokes, Semibold 0.81–0.92.

**Heavy-master accents.** Acute, grave and double acute (and their combining
forms) were byte-identical in the light and heavy masters of both styles, so
about 200 composed letters carried Regular-weight marks in Bold. They now carry
1.33× their Regular area, matching the other bold marks (dieresis 1.36×,
tilde 1.45×). Eleven stacked Vietnamese and Greek composites slide their tone
mark 8–11 units to keep their clearance; source checks find no above-accent
collisions.

**Open-sided spacing.** Against SF (text optical size) and V2, 03's stem and
round letters sit 8–12 units tighter per side — an even, deliberate choice —
but open and diagonal sides sat 15–38 units tighter (T 16 against SF 46; Bold
A/V/X/Y at zero or below). 04 gives T, Z, A, V, W, X, Y, S, s, v, w, x, z and
the open sides of C, E, F, K, L, P, k, f and t proportionate room; composed
letters follow their bases. Kerned pairs open by half the added room
(`KERN_KEEP`), unkerned pairs by all of it. Stem and round letters keep their
exact spacing.

The four 04 UFO masters are authoritative. They were derived once from 03 by
[`derive_from_03.py`](../scripts/fonts/exposure_original_v4/derive_from_03.py),
which records every stroke target, spacing change and mark move; the compiler
and checks are 03's, renamed. Validation passes all 28 binaries, shaping,
localized forms, marks, 1,440 tabular clocks, 26 variable instances,
12,288 counter renders and a byte-for-byte rebuild. The heavier Bold A
diagonals reduce its worst 12px counter from 1.85 to 1.58 px² (floor 0.5).
FontBakery pass and warning counts equal 03's; the only failures are the
pinned-tool-version check. The [measurements](../fonts/exposure-sans/original-04/comparison-03-04.json)
and [native-renderer sheet](../fonts/exposure-sans/original-04/native-03-04.png)
record the before/after. Not claimed: reading speed, device photographs,
native-reader review or promotion.

### Original 05 curves, carons and lowercase l

**2026-09-25 — owner-authorized next drawing.** Following a joint review of
Exposure Sans Original 04 and Exciting Lilt v5, the owner requested another
version of each while keeping the old versions.
[Original 05](../fonts/exposure-sans/original-05/README.md) is a separate,
MIT-licensed aesthetic candidate, with 04's sources and binaries preserved.
The original brief remains quiet familiarity with a little individuality.
This drawing pass does not accept this Draft RFC or change the embedded V2.

**Smoother heavy s/S and section sign.** Bold's inner curves contained
near-rectangular shelves and small direction reversals, visible in “Settings,”
“Messages,” and “System status.” Rounded cubic transitions replace those
pockets in Bold and Bold Italic; Regular's curves stay fixed. Medium and
Semibold interpolate the change. Accented forms and Cyrillic Ѕ/ѕ inherit it;
the separately drawn Ş/ş bodies receive the same correction. The `§` pockets
and central counter are also smoothed. Outer bounds, advances and anchors
stay fixed. Ink area changes by approximately 1.2–1.9% across the five heavy
bodies, without changing the family's nominal weights.

**Capital Ľ.** Its unchanged side-caron moves left into the space beside the
stem above the L arm: 347 units in Regular/Italic, 322 in Bold/Bold Italic.
The old excess advance of 97/118 units is removed, so Ľ shares L's advance.
Its top attachment follows L, including subsequent combining marks; normalized
spellings shape equivalently. Lowercase side-carons retain their spacing.

**Default upright l.** A short curved return extends 64 units beyond the
stem. At 17px that is about 1.1 pixels of extra horizontal form, giving the
default more than the old 24-unit height distinction from I. The return is
shorter than the existing `l.ss01` alternate. *(Retired in Original 07,
below: the default returns to a plain stem, per the character-variant rule
above; `ss01` keeps the footed form. Restored in Original 08 at the owner's
request.)* The new body reaches
ĺ/ļ/ľ/ł/ŀ/ḷ/ḹ with optical spacing. Default l advances become 282/330
(Regular/Bold), from 250/294, so some strings set slightly wider. The existing
`ss01` still selects barred I and the longer footed l; its alternate drawings
and mappings are unchanged. Italic keeps its already-footed default l.

Four integer-coordinate UFO masters and two designspaces remain authoritative.
The [one-time derivation](../scripts/fonts/exposure_original_v5/derive_from_04.py)
records the explicit drawing coordinates, mark movement, affected descendants
and preserved baseline hashes. Only 9/14/2/7 source glyph records change in
Regular/Bold/Italic/Bold Italic; composed descendants bring the affected sets
to 9/34/2/27. Other source geometry, kerning, groups and feature code remain
fixed. The family name and version are Exposure Sans Original 05 / 0.005.

All 28 TTF/OTF/WOFF2 binaries pass the coverage, normalization, marks, localized
forms, clock, contour and line-clearance checks. The 26 variable outline
instances include the new l return. The counter suite grows to **13,312
renders** by adding the revised section-sign counter; all counters meet the
same survival floor. All 28 files rebuild byte for byte in the portable
package test. FontBakery reports the same pass/warning counts as 04; the
only failures are its pinned-tool-version freshness check, with no font-data
failure or error. [Full results](../fonts/exposure-sans/original-05/validation.json)
and [FontBakery results](../fonts/exposure-sans/original-05/fontbakery-summary.json)
remain inspectable.

The [focused proofs](../fonts/exposure-sans/original-05/curves-04-05.png),
[distinctions](../fonts/exposure-sans/original-05/distinctions-04-05.png),
[ordinary reading](../fonts/exposure-sans/original-05/reading-04-05.png) and
[192 native renders](../fonts/exposure-sans/original-05/comparison-04-05.json)
support a qualitative preference for smoother heavy text and clearer default
identifiers. They are not a measured reading study, native-reader approval,
physical-device photograph pass or promotion decision. The charter, 1,093
mapped characters, 535-unit x-height, 710-unit caps, 1.190em line box and
2,640-unit tabular clocks remain unchanged.

### Original 06 stem spacing and heavy-master centering

**2026-09-26 — owner-authorized next drawing.** After reviewing Original 05
and Exciting Lilt v6 together, as sets, glyph by glyph and in common usage,
the owner asked for another version of each while keeping the current ones.
[Original 06](../fonts/exposure-sans/original-06/README.md) is a separate,
MIT-licensed candidate with 05's sources and binaries preserved. The review
measured 05 against its own references rather than against taste: stems,
horizontals and overshoots agree to a unit or two across the alphabet, but
the spacing of the stem letters and the placement of the heavy master's
symbols did not. This pass does not accept this Draft RFC or change the
embedded V2.

**Stem letters on the n / H standard.** `i` sat 11 units (Regular) and 8
(Bold) looser than the `n` stem on each side, `l` 14 looser on its stem
side, and `I` 11 and 7 looser than `H`. In “Illinois”, “still”, “will” and
“Lily” the stem letters floated. 06 moves `i ı I` onto the `n`/`H` stem
sidebearings (68/68 and 76/76 Regular; 61/61 and 68/68 Bold), `l` and
`l.ss01` onto `n`'s stem side, and `j` and dotless `j` onto `i`'s. The `ij`
and `IJ` ligatures, 60 Latin, Greek and Cyrillic composites per master, the
`ĺ ļ ľ ł ŀ` family and the italic masters follow; Regular `i`, `l` and `I`
set 22, 14 and 22 units narrower. The only kerning pairs on these letters
(`r` + `i`) already matched `r` + `n` and stay.

**A centred heavy master.** The Bold dots kept Regular's left sidebearing
while growing 32 units wider, so Bold `. , : ; … ! ' "` sat 11–19 units right
of centre and the Bold `9` 6 right; Medium and Semibold inherited part of the
drift. Bold hyphen, dashes, minus, equal and not signs had grown upward only
(+14 at the centre), the middle dot +12, the closing quotes +12 while the
opening quotes dropped 12, the tilde dropped 16; the Bold dieresis and dot
accents had grown rightward by 8. 06 re-centres each of these inside its
advance or on Regular's vertical centre, in Bold and Bold Italic, and moves
Regular's exclamation marks 7 units the other way for the same reason.
Kerning pairs that touch a re-centred glyph are compensated by the same
shift, so tuned pair gaps stay put and only unkerned neighbours change.

**Room and repairs.** Bold `( )` ended 9 units past their advance on the
inner side (Regular 45) and Bold `/ \` 4 past on both sides (Regular 23);
they gain 39 and 22 units. `Ŀ` carried a 458-unit advance around a 563-unit
`L` in Regular and an `L` 140 units left of the origin in Bold; it is now
`L`'s outline with its dot, on `L`'s advance, in all four masters. Bold
capitals with a breathing or tonos (`Ἁ Ἀ Ά Ὑ …`) kept Regular-sized advances
and overlapped the next letter by 27–37 units; 26 upright and 26 italic
composites repeat Regular's advance shortfall on the heavy base.

Nothing else moves: `n`, `H`, the round letters, figures, `s/S`, `§`, `&`,
`@`, the `l` foot, the inset `Ľ` caron and the `ss01` alternates keep their
05 geometry; groups and feature code are unchanged. Four integer-coordinate
UFO masters and two designspaces remain authoritative. The
[one-time derivation](../scripts/fonts/exposure_original_v6/derive_from_05.py)
records every shift, dependent glyph, kerning compensation and before/after
measurement; 66/128/66/128 source glyph records change in
Regular/Bold/Italic/Bold Italic, 351 kerning values are compensated in each
heavy master, and the
[revision audit](../fonts/exposure-sans/original-06/revision-validation.json)
proves every changed record belongs to a named category. The family name and
version are Exposure Sans Original 06 / 0.006.

All 28 TTF/OTF/WOFF2 binaries pass the coverage, normalization, marks,
localized forms, clock, contour, line-clearance, `Ŀ`, polytonic-advance and
centred-punctuation checks; the 26 variable outline instances and the
13,312-render counter suite pass unchanged; all 28 files rebuild byte for
byte in the portable package test; FontBakery reports the same counts as
05, with the pinned-tool-version check its only failure. The
[spacing](../fonts/exposure-sans/original-06/spacing-05-06.png),
[centering](../fonts/exposure-sans/original-06/centering-05-06.png),
[ordinary reading](../fonts/exposure-sans/original-06/reading-05-06.png) and
[192 native renders](../fonts/exposure-sans/original-06/comparison-05-06.json)
support a qualitative preference for the evener stem rhythm and the settled
heavy punctuation. They are not a measured reading study, native-reader
approval, physical-device photograph pass or promotion decision.

### Original 07 plain l, fuller punctuation and fences

**2026-09-26 — owner-authorized next drawing.** The owner asked for another
review of Original 06 and Exciting Lilt v7 together, as sets, glyph by glyph
and in usage, and a new version of each keeping the current ones, with one
question for the Sans: is it boring enough?
[Original 07](../fonts/exposure-sans/original-07/README.md) is the answer's
drawing, a separate MIT-licensed candidate with 06's sources and binaries
preserved. It does not accept this Draft RFC or change the embedded V2.

**The verdict: the letters were boring enough; four details were not.**
Compared glyph by glyph with SF Text (opsz 17), Helvetica Neue and V2 at
matched x-height, and in running text at 16px, the lowercase and capitals
follow the familiar grotesque structure this RFC asks for. What drew the eye
was elsewhere. The first was the default `l` foot added in Original 05 — a
disambiguation form, which the character-variant rule above calls
disqualifying in the text face; it showed on every `l` in “little”,
“still” and “all”. The others were heavy, tall parentheses that swelled toward
their ends (86 units at the waist, 115 near the ends, 1,030 tall against the
brackets' 931), and an S-bend at `C`'s inner lower terminal (16–21° in every
master, shared by `€ Є Э ©`) that read as a beak. Beside those, the
punctuation was timid rather than distinctive. The Regular period was 1.07
stems where SF Text, Helvetica and V2 measure 1.31–1.50. The Bold period was
124×115, below its own stem, and the Bold `i` dot 144×100. Commas and quotes
were 217 units tall (references 257–278) with square heads beside a round
period, and accent dots 81–88 (104–120). Bracket verticals were 0.80 of a stem
(0.94–0.97). The hyphen and dashes were lighter than the letters' own
horizontals (66/73, 94/104).

**Changes.** The default upright `l` and `ľ ŀ ł ļ` return to 04's plain
stem on `n`'s stem sidebearings (advance 268 → 222 Regular, 316 → 266 Bold);
`ĺ ḷ ḹ` follow; `ss01` keeps the footed alternate and the italic keeps its
cursive footed `l`. Every dot is round: punctuation 112/158 (Regular/Bold), `i j` and
dot above 104/150, dieresis and dot below 98/138. Baseline punctuation keeps
its sidebearings (`. , : ;` 248/258 → 268/292), tabular forms keep 280, and
the heavy `! ¡ ? ¿` dots move 12–14 units onto their strokes' axis. Commas and
quotes keep 06's tail, scaled with the head, and take the period's round head.
Parentheses become circular arcs from a stem-weight waist to 70/116-unit ends
on the brackets' −169…762, in their old advances. Bracket verticals reach
81/136. Hyphen, soft hyphen, en and em dash reach 73/104. `C`'s inner terminal
handle leaves square to its cut, and `G`'s bowl-to-stem handle turns one way,
with its 2–5 unit outer notch removed. `A”`/`A’` gain the kerning `“A`/`‘A`
already had. 29 composites per master that stack a mark at a fixed offset on
a dieresis or dot above (Greek `ΐ ΰ ῗ ῧ ΅ ῭ ῁`, Pinyin `ǖ ǘ ǚ ǜ`, `ǟ ǡ ȫ ȱ ḯ`)
lift it by the dot's growth. Bold `Ṥ Ṧ` then reach 1161, so the Windows
clipping ascent rises 1160 → 1170; `USE_TYPO_METRICS` keeps line spacing on
the 953/−237 typo metrics.

Four integer-coordinate UFO masters and two designspaces remain authoritative.
The [one-time derivation](../scripts/fonts/exposure_original_v7/derive_from_06.py)
records every edit with before/after measurements. Its
[revision audit](../fonts/exposure-sans/original-07/revision-validation.json)
proves each of the 81/81/74/74 changed source records belongs to a named
category, with only the two `A` kerning pairs added. All 28 binaries pass
coverage, normalization, marks, localized forms, clocks, contour integrity
and line clearance. The 26 variable instances (plain `l` at every weight) and
the 13,312-render counter suite pass, all 28 files rebuild byte for byte, and
FontBakery counts equal 06's. The
[punctuation](../fonts/exposure-sans/original-07/punctuation-06-07.png),
[fences](../fonts/exposure-sans/original-07/fences-06-07.png),
[plain l](../fonts/exposure-sans/original-07/plain-l-06-07.png),
[reading](../fonts/exposure-sans/original-07/reading-06-07.png) and
[192 native renders](../fonts/exposure-sans/original-07/comparison-06-07.json)
support a qualitative preference for quieter defaults and legible
punctuation. They are not a measured reading study, native-reader approval,
physical-device photograph pass or promotion decision.

### Original 08 the footed l returns

**2026-09-26 — owner request.** After seeing Original 07, the owner preferred
the footed `l`. [Original 08](../fonts/exposure-sans/original-08/README.md)
is 07 with the upright `l` family restored from Original 06: `l ľ ł ļ` are 06's
records exactly, `ĺ ḷ ḹ` follow the restored advance (222 → 268 Regular,
266 → 316 Bold), and `ŀ` takes 06's footed body with 07's round 112/158 dot
where 06 placed its dot. The italic, the `ss01` alternates, kerning, groups,
features and every other glyph are 07's. The character-variant rule above
records the exception.

[`derive_from_07.py`](../scripts/fonts/exposure_original_v8/derive_from_07.py)
records the derivation, and the
[revision audit](../fonts/exposure-sans/original-08/revision-validation.json)
proves that exactly eight records change in each upright master and none in
the italics. All 28 binaries pass the full validation, including the foot at
all 26 variable instances, and rebuild byte for byte; FontBakery counts equal
07's. The same pass added small-size vertical fitting to the rasterizer (see
§ Where crispness actually comes from), with unfitted and fitted proofs in the
08 directory. The family name and version are Exposure Sans Original 08 /
0.008. The product continues to embed V2.

### Original 09 heavy Greek, diagonals and interface forms

**2026-09-29 — owner-authorized next drawing.** The owner asked whether
Original 08 and Exciting Lilt v8 still needed improvement, taken as whole
fonts, together, against their briefs and glyph by glyph. The review said
yes, and the owner approved a new version of each, keeping the current ones.
[Original 09](../fonts/exposure-sans/original-09/README.md) is the Sans
answer, a separate MIT-licensed candidate with 08's sources and binaries
preserved. It does not accept this Draft RFC or change the embedded V2.

The Latin letters measured sound. What failed the brief were the heavy
masters outside basic Latin and interface behaviour 08 had dropped from V2.
Earlier passes did not measure those parts of the family.

**Heavy Greek.** Bold `Λ` and `Δ` drew their diagonals thickening toward the
apex, 154 units across at the foot and 199 near the crotch. `A`'s legs hold
or taper instead. The Bold `Δ` counter therefore stopped at y = 364, and
ΔΙΑΓΡΑΦΗ and ΛΑΘΟΣ showed black wedges. The reversed taper was already in the
Regular drawing. 09 gives both letters `A`'s legs in every master, which puts
the crotch and counter apex at 580 in Bold and 594 in Regular.

Bold `ζ ξ ς` had barely been emboldened: Bold/Regular ink of 1.19, 1.19 and
1.28, against the font's median of 1.48 and SF's 1.55. Final `ς` ends a large
share of Greek words. All three are regrown from the Regular drawing at the
family's stem and horizontal weights (86 → 144, 73 → 104), with the x-height,
baseline and descender held in place. They now measure 1.44–1.48. Bold `γ`
overhung its advance, so `γγ` touched; it takes `v`'s sidebearings.

**Heavy diagonals and marks.** Original 04 fixed the Bold diagonals of
`N M K Z A` but left `V W X Y v w x y` and Cyrillic `У Ж ж`. In Bold those
measured 0.61–0.85 of the stem; SF Bold and Helvetica Neue Bold measure
0.91–0.98, with W's inner strokes 0.75–0.81. They now reach 0.67–0.90 by
04's method, keeping each letter's thick and thin strokes and its ink
sidebearings.

Measured by stroke width, some Bold marks still carried Regular weight:
- the horns merged into `ơ ư Ơ Ư`, identical in both masters;
- hook above 1.18× Regular;
- ogonek 1.11×, cedilla 1.18×, comma below 1.18×;
- the Greek breathings 1.10×;

against 1.20× for the family's acute and 1.23–1.36× for SF's marks. They grow
along their normals, and the side that meets the letter keeps its clearance.
The circumflex, caron, breve and ring already progress like the acute.

**Spacing and kerning.**
- `j`'s stem sat 19 (Regular) and 18 (Bold) units looser than `i`'s; it now
  sits on `i`'s.
- Regular `м` drew 99-unit diagonals beside `М`'s 82; it now takes 84.
- Ukrainian `її`, one of the language's commonest words, overlapped its
  dieresis dots by 56 units in Regular and 90 in Bold. 09 follows SF's
  approach: a narrower Cyrillic dieresis, plus a Bold `ї ї` kern, spaces the
  four dots of "її" evenly, 24–26 units apart, in every style.
- The kerning was directional: `OV OW OX OY` were −20 to −29 while
  `VO WO XO YO` were zero ("YOUR VOLUME"). `D Ð Đ` shared none of `O`'s
  right-side pairs, and `x` none of `v`'s pairs with round letters.
  09 adds the mirrored, `D` and `x` pairs from each master's own values:
  2,898 upright and 2,935 italic pairs. No 08 value changes, except where
  `j` keeps its 08 position after ogonek letters and opening fences.

**Interface forms and coverage.** V2, the embedded baseline, raises the colon
between figures and has case-sensitive punctuation; so does SF. 08 had
neither, so the status-bar "9:41" would have regressed if it replaced V2.
- `calt` now substitutes a colon centred on the figures only between two of
  them. With `tnum` it keeps the 280-unit width, and every `HH:MM` stays 2,640
  units.
- `case` lifts dashes, fences, guillemets and `·` to the capitals' centre and
  `¡ ¿` to the cap height.
- Coverage grows from 1,093 to 1,107 characters. The additions are characters
  the family's own languages need: `‐ ‑ ‒ ―`, `ʼ ʻ`, `′ ″`, `№`, `∆`, `Ω`
  (ohm, mapped to omega), and `₽ ₴ ₺`, built from `P`, mirrored `S` and
  mirrored `J` with the family's bars.
- `₹` and `ẞ` needed original drawings and were deferred to Original 10.

Four integer-coordinate UFO masters and two designspaces remain authoritative.
The [one-time derivation](../scripts/fonts/exposure_original_v9/derive_from_08.py)
records every edit. The italic masters follow their uprights by an exact 10°
shear, checked per glyph; the one exception, Original 04's separately drawn
Bold Italic `м`, takes the same edit directly. The
[revision audit](../fonts/exposure-sans/original-09/revision-validation.json)
proves each changed record belongs to a named correction or is built from one.
All 28 binaries pass coverage, normalization, marks, localized forms, clocks,
contour integrity, the new figure-colon, case, `її ЇЇ γγ` and
symmetric-kerning checks, 26 variable instances and 14,336 counter renders
(`Δ` added), and they rebuild byte for byte. The family name and version are
Exposure Sans Original 09 / 0.009. These are rendered proofs, not a measured
reading study, native-reader approval, physical-device photograph pass or
promotion decision. The product continues to embed V2.

### Original 10 capital sharp s and rupee

**2026-09-29 — owner-authorized follow-up.** Original 09 left two characters
undrawn: `ẞ`, which German has allowed in capitals since 2017 ("STRAẞE"), and
the Indian rupee sign `₹`. Each needs a drawing of its own, not an assembly
of other letters. [Original 10](../fonts/exposure-sans/original-10/README.md)
adds both and changes nothing else; 09 is preserved.

Both follow the forms their typography has settled on. SF and V2 were read
for that structure, not traced. The proportions come from this family:

- **`ẞ`**:
  - `B`'s stem rises into a round shoulder, thickening from the bar's weight
    to the stem's, and a flat top.
  - A diagonal of `Z`'s weight, joined at the top like `Z`'s, runs down to a
    lower bowl.
  - The bowl joins the diagonal as `ß`'s lower bowl joins its upper one, and
    ends in `ß`'s terminal.
  - The terminal stays clear of the stem by at least `ß`'s distance, so the
    lower counter stays open (96 / 53 units against 88 / 44).
- **`₹`**:
  - a top line, and a stemless bowl hanging from it at `P`'s proportions and
    weights;
  - a second line crossing the bowl;
  - a leg at `R`'s weight.

  Both lines carry the `€` / `¥` bar weight (56 / 80). The three stroke ends
  on the left are evenly spaced.

Bold/Regular ink is 1.48 for `ẞ` (`B` 1.43, `ß` 1.48) and 1.45 for `₹` (the
currency signs 1.43–1.49). Each glyph is one contour, and the two masters share
one point structure. The italics are the exact 10° shear.

The [revision audit](../fonts/exposure-sans/original-10/revision-validation.json)
proves 09's glyphs, kerning, groups and features are unchanged. All 28
binaries pass 09's checks and the new shaping, opening and clearance checks,
and they rebuild byte for byte. The family name and version are Exposure Sans
Original 10 / 0.010, with 1,109 characters. These are rendered proofs, not a
reading study or device photograph. The product continues to embed V2.

## Relationship to other system fonts

- **Serif:** Exposure Serif (LLP 0094). Pairing should be evaluated at the chosen optical sizes; 0.527 is a
  rejected Sans experiment, not a final matching requirement.
- **Monospace:** Exposure Mono (LLP 0093), which additionally owns the
  disambiguation forms this face declines. JetBrains Mono remains the interim.
- **Display:** Exciting (LLP 0159). Holds the expressive role, allowing this
  face to retain only quiet, background individuality.

## Risks and open questions

1. **Neutrality is hard to evaluate.** "Did this get more invisible?" is a
   harder judgment than "is this prettier?", and it inverts the instincts of
   most evaluators, human and model alike. LLP 0160's tournament must ask the
   right question — which candidate is *less* noticeable in running text — or it
   will optimize toward attractive and away from correct.
2. **Optimizing toward a model's preference regresses to a generic mean.**
   Mitigated by anchor candidates (upstream Inter, SF, Helvetica) in every
   tournament round: a change that loses to plain Inter is not shipped.
3. **x-height reduction may not survive contact with 12px.** *Resolved
   2026-08-12: it did not.* Rounds 01–02 (LLP 0096) tested 0.541→0.521; even
   the mildest reduction lost 0–16 to upstream on held-out material once the
   tournament was calibrated. The empirical mechanism: at UI sizes through
   our unhinted rasterizer, sub-pixel proportion changes mostly re-roll
   pixel-grid alignment of the x-line. This was evidence under the old
   rendering conditions; re-test fractional positioning and device-density
   output before deciding whether vertical grid fitting is needed.
4. **Maintenance against upstream.** Keeping modifications as a parametric
   transform stack over Inter's masters (LLP 0160) rather than a hard fork keeps
   upstream improvements mergeable.
5. **Variable vs. static.** Ship variable as primary, statics as fallback. The
   CPU payload now embeds the 884,384-byte V2 variable face (LLP 0157); the old
   statics remain as comparison fixtures.
6. **Rendering differences across backends.** Our rasterizer, FreeType, and
   CoreText will not agree. Validation runs through the rasterizer we ship, and
   the others are checked for absence of disasters, not for parity.

## Decision

Adopt **Exposure Sans** — a modified version of Inter, credited per LLP 0158 —
as the system sans-serif, designed for **quiet familiarity and crispness,
with a tiny allowance for coherent letterform individuality**. Evaluate the
proportion studies above, treat rasterizer work as in-scope, and route expressive
typography to Exciting (LLP 0159). Implementation sequencing is in LLP 0096; the
method for converging the numbers is in LLP 0160.
