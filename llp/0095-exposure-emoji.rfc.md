# LLP 0095: Exposure Emoji

**Type:** RFC
**Status:** Draft
**Systems:** Typography, Rendering, System UI
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-08-06
**Related:** LLP 0006, LLP 0092, LLP 0093, LLP 0094, LLP 0097, LLP 0160, LLP 0161

## Summary

**Exposure Emoji** is Expose's target original emoji set, completing the Exposure type family (Exposure Sans, Exposure Serif, Exposure Mono). Emoji are designed to match the **de facto meaning** established by Apple's renderings, not the often-misleading Unicode consortium names.

The central design claim of this revision: **the quality gap between Apple's emoji and everyone else's is a lighting and material problem, not a drawing problem.** Apple's glyphs read as objects in a single consistent physical world; most other sets are flat illustrations wearing a gradient. That difference is reproducible by specification, and — critically — it is *cheap*, because the material is authored once and shared across every glyph rather than painted per glyph.

Exposure Emoji therefore ships as a **shared paint kit plus per-glyph silhouettes**, compiled to a **COLRv1** color font. Consistency becomes structural rather than a feat of manual discipline. If the custom set cannot reach launch-ready quality and coverage in time, Expose falls back to Noto Color Emoji while continuing Exposure Emoji as follow-on work.

This RFC supersedes LLP 0006's provisional Noto Color Emoji default as the target direction for system emoji, while retaining Noto as the fallback launch path. LLP 0097 defines the solo-operator implementation plan.

Reference art: [`assets/emoji/reference/paint-kit-v1.svg`](../assets/emoji/reference/paint-kit-v1.svg) — six specimens built from the kit, plus the two counterexamples described below.

## Revision note (2026-08-05)

This revision reverses two decisions in the original RFC and one in LLP 0097. Both originals were reasonable inferences from a wrong premise, and the premise is worth naming so nobody re-derives it later.

**The wrong premise:** that Apple-class material shading is expensive per glyph, and therefore intractable for a small team or a solo operator. This led the original RFC to a fixed-palette, stroke-weight, one-step-shadow system, and led LLP 0097 to explicitly reject "too detailed, too glossy, too 3D" styles and to plan on "reducing gradients and fine highlights."

**Why it's wrong:** the shading is not per glyph. A key light, a bounce, an occlusion falloff and a sheen are *four gradient definitions for the entire set*. What is genuinely expensive per glyph is silhouette authoring — and silhouettes cost the same in every style, flat included. So the downgrade to flat-plus bought approximately nothing on the actual bottleneck while giving up the single property that makes a set feel native.

**What changed as a result:**

| Original | Now | Reason |
|---|---|---|
| Fixed 48-color palette, no ad hoc values | Continuous ramps from a shared paint kit | A stepped palette *is* the mechanism that produces the failure mode in "Two ways to get it wrong" below |
| 3 permitted stroke weights, "the single strongest consistency lever" | No strokes in the shipped artwork | COLRv1 has no stroking; and outlines are what make a glyph read as a sticker |
| One-step offset shadow in a fixed shadow color | Continuous occlusion falloff, hue-shifted | Stepped shadows read as pasted-on, and interact badly across hues |
| Highlight = lighter tint of fill | Sheen = low-alpha white with radial falloff; *bounce* = warm, from below | The bounce is the layer that does the most work and the one nobody else ships |
| Style found by AI style-board exploration (LLP 0097 Phase 1) | Style specified directly; AI used for silhouettes only | The style question is now answered; see below |

The semantic-brief work, the licensing position, the Noto fallback, and the Phase 3 differentiating features are unchanged and remain correct.

## Motivation

### Emoji are core OS identity

Emoji are one of the most visible and emotionally loaded design surfaces in a mobile OS, and one of the few pieces of system art a user notices within thirty seconds of picking up a phone. People have genuine aesthetic preferences about their platform's emoji — it's one of the things iPhone users cite when explaining why they don't want to switch. A new OS that ships with obviously-borrowed emoji looks unfinished.

### Why every non-Apple set looks slightly wrong

This is the question the design system has to answer, so it's worth answering precisely rather than gesturing at "Apple has good taste." Six things, in rough order of how much they matter. None of them are about draftsmanship.

1. **One light, never negotiated.** Every glyph is lit from the same place — up and slightly left, soft, with warm bounce returning from below. Human vision resolves shape-from-shading before it resolves almost anything else, so a set with a consistent light vector reads as one world of objects. A set where each glyph was shaded by whoever drew it reads as a folder of clip art even when every individual piece is competent.

2. **Shadows shift toward orange, not grey.** This is the most common failure elsewhere and nearly a one-line fix. Yellow darkened toward black goes olive, then khaki, then dead. Apple's shadow ramp *gains* saturation as it darkens; the highlight goes to warm cream, not white.

3. **No outline, ever.** Form is carried entirely by value. A keyline (Twemoji, JoyPixels) describes precisely what a sticker is — a flat shape cut out and laid on top. A real rounded edge is darker than its interior, and that is what should carry the silhouette.

4. **Mouths have interiors.** An open mouth is a throat with depth, teeth in front of it casting a shadow, and a tongue at the bottom catching light. That interior is why an open-mouth face reads as a mouth and not a hole. Most sets flatten it to one or two fills and the face goes dead.

5. **Two legibility budgets in one asset.** The high-contrast mass — dark features on a bright field — carries the read at 16 px inline. All the shading lives in mid-tones that only resolve above roughly 40 px. One asset therefore serves both inline text and a 160 px reaction. Sets optimized for the specimen sheet turn to mush in a message; sets optimized for 16 px look empty in a picker.

6. **Hand-drawn curves, not primitives.** The smile is not a circular arc. Brows taper. Small asymmetries exist. Purely geometric construction reads as cold, which is the wrong register for artwork whose entire job is conveying feeling.

### The part that is not craft

A meaningful share of "Apple's look right" is that Apple's set has been the visual prototype for most people since 2008. Anything new gets measured against it and reads slightly wrong on unfamiliarity alone.

This matters because it changes the target. **Do not chase Apple's shapes** — they are also copyrighted, so shape-similarity is both legally wrong and strategically pointless. Chase the property that earned the familiarity: that the glyphs feel like objects from one world. Review candidates against *that*, not against side-by-side similarity to Apple.

### The scale problem, restated

Unicode defines ~3,700 emoji codepoints; with skin tone and gender variants the full set is closer to ~5,000 glyphs. That is a multi-person-year illustration project in any style. The shared-material approach does not change the size of the long tail. What it changes is that the ~120 face glyphs — the overwhelming majority of actual use — become tractable quickly, and that quality does not drift as other contributors add glyphs later.

## Design

### The material system

Every glyph is composed of two separable things:

- **The paint kit** — a small set of gradient definitions describing one light, authored once, shared by the whole set.
- **The silhouette** — per-glyph outlines. This is the only part that requires an illustrator.

The kit is deliberately tiny. For the yellow face family it is four paints:

| Layer | Role | Form |
|---|---|---|
| 1 · Key | The primary form-defining light | Radial, focal offset up-left |
| 2 · Bounce | Warm light returning from below | Radial anchored at the bottom edge, low alpha |
| 3 · Occlusion | Rounds the rim, carries the silhouette | Radial, transparent center to hue-shifted dark edge |
| 4 · Sheen | Satin surface response | Broad low-alpha white with radial falloff, rotated |

Plus a **shared feature ink ramp** for eyes, brows and mouth strokes, and small ramps for mouth interior, teeth, teeth-shadow and tongue.

**The mechanism that makes this work is the coordinate space** — but only partly, and the reference
kit is currently inconsistent with the claim as it was first written here. The *feature* ramps (ink,
mouth interior, teeth, teeth-shadow, tongue) are `userSpaceOnUse` and genuinely share one light. The
*base and hue* ramps are `objectBoundingBox`, so every separately-drawn shape gets its own light. On
a head that fills the box the two are indistinguishable; on a hand drawn as its own region they are
not, which is part of why hands read as lit-but-flat. COLRv1's `PaintRadialGradient` is glyph-space,
so the shipped font would not match the SVG preview. **This must be reconciled before any COLRv1
work** — pick one behaviour and make the kit, the preview binder and this document agree. The
intended design, and the property the rest of this section argues for, is glyph coordinate space: Concretely: the eyes and the mouth sample the *same* ramp as the head, so a feature drawn low on the face is automatically darker than one drawn high, with no one deciding that. Consistency stops being discipline and becomes arithmetic.

This is also the property that survives contributors. A new glyph cannot drift off-light, because it does not carry its own light.

#### Hard rules

These are pass/fail and machine-checkable:

1. **No outlines.** No keylines, no stroked borders around silhouettes.
2. **No cast shadows, no drop shadows, no assumed ground plane.** Emoji land on backgrounds nobody controls — white, a chat bubble, black, paper. All depth is internal; the occlusion layer does that job and works on any ground.
3. **No filter primitives.** No blur, ever. COLRv1 has no filters, so a blur authored in a design tool will not survive the font build. Soft edges come from gradient falloff only. This is the single most likely way for an illustrator's file to silently fail.
4. **No strokes in shipped artwork.** COLRv1 has no stroking. Strokes are permitted in *authoring* (the reference kit uses them for mouths) but must be expanded to filled outlines at build time. The build must verify no stroke survives.
5. **All shading comes from the kit.** A glyph may not define its own light. New material classes extend the kit by proposal, not by local override.
6. **Shadow ramps shift hue toward saturation, never toward grey.** Validated numerically — see below.
7. **Hands default to the face's own yellow. Hue shifts only where a hand overlaps the face.**
   Amended 2026-08-06 after comparing all sixteen hand-bearing glyphs against Apple's set. Every
   Apple hand — standalone and on-face alike — is the same yellow as its faces; peach and brown are
   what the Fitzpatrick modifiers *produce*, never the base. We had shipped peach standalone hands
   and orange on-face hands against yellow faces: three hand colours in one set, which reads as
   disembodied flesh beside a cartoon head and is exactly the clip-art incoherence this document
   exists to prevent.

   The cause was a conflation in the authoring contract between *the region tone modifiers remap*
   (which `data-hue="skin"` correctly marks) and *the colour it renders unmodified* (which is
   yellow). The kit now binds `skin` to the yellow ramp and holds the five tone ramps separately for
   substitution.

   The overlap exception stands and is load-bearing: rebinding hands to yellow was tested across
   twelve glyphs and fixed eight outright while breaking three — 🤭 🫣 🫡, where the hand dissolves
   into the face. Those keep a shifted hue. Apple solves the same case with a soft contact shadow at
   the boundary, which rules 1 and 2 forbid us, so hue is our substitute for a contour line.

<a id="declared-occlusion"></a>

#### Rule 5 exception: declared occlusion

Adopted 2026-08-06. The one loosening of a hard rule in this document, and it is
narrower than it first appears — **a glyph still may not define its own light.** It may
declare *topology*: that one region sits in front of another it overlaps or abuts. The
kit paints the separation. Direction, falloff, depth and hue all remain kit-owned, so a
glyph cannot make its crease darker, softer, or pointed a different way.

That distinction is the whole rule. "This region is nearer" is a fact about the drawing;
"this region casts a shadow like *so*" is authoring light, and is still forbidden.

**It needs no filter.** The crease is a gradient-filled band clipped to the occluded
region — the same primitive the occlusion rim already uses, and expressible in COLRv1 as
`PaintGlyph` + `PaintComposite`. Rule 3 is untouched.

**Scope it structurally, not semantically.** The temptation is to write "hands and
hand-like forms," but that is a semantic gate nobody can enforce — is a paw a hand? a
leaf? a folded wing? Instead: legal wherever one region overlaps or abuts another **of
the same hue family**. That is machine-checkable, and it turns out to be true almost
exclusively of hands, which is the point.

**It is not a cast shadow** (rule 2 stands): the band lies strictly *inside* the occluded
region, hugs the shared boundary, and never extends into empty space or onto the ground.
**It is not an outline** (rule 1 stands): it appears on one side only, is soft, is
hue-shifted toward the ramp's dark end rather than being a keyline, and is absent
wherever nothing sits behind.

**Why this is necessary and not merely nicer — the part that changes an ordering.** Cut
gaps only separate same-hue sub-forms today because of the coordinate-space defect
recorded above: every separately-drawn shape currently gets its own bounding-box ramp, so
adjacent fingers are accidentally lit differently. Prototyped under a *single shared
glyph-space light* — the behaviour this document specifies and COLRv1 will enforce — cut
gaps produce **no separation whatsoever**; the fingers of a fist vanish into it entirely,
because the gap between two fingers reveals the palm behind, which is the same colour.
Declared occlusion under the same shared light reads clearly at 128 px and survives to
20 px.

So the two open items are coupled, and in one direction only:

> **Declared occlusion must land before the coordinate-space fix.** Fixing the gradient
> space first would silently remove the accidental separation that hands currently rely
> on, and every articulated form in the set would flatten at once.

<a id="what-apple-does-that-we-cannot"></a>

#### What Apple does that this contract forbids — and what it leaves on the table

Two of Apple's three hand mechanisms are closed to us, and the third we simply had not used.

**Closed: value-separated digits.** Apple divides the curled fingers of 👍 with soft shading and no
gaps at all. Rule 5 forbids a glyph its own shading, so our only substitute is a cut gap — and a row
of cut gaps is what produces the comb-or-spider silhouette that made the first hand passes read as
nightmare fuel. This is the strongest argument for the licensed occlusion role in the open questions.

**Closed: the contact shadow** at a hand/face boundary, per rule 2.

**Open, and unused:** pose. Apple's hands are gestural — 🤝 is a diagonal clasp, 👍 is three-quarter
with stacked curled fingers, 💪 carries a bicep bulge and forearm taper, 👋 has motion lines. Ours
were frontal, flat and symmetric, which is why the handshake read as a bandage roll. **Nothing in
this contract requires that.** Before proposing any loosening of rules 1, 2 or 5, exhaust pose.

<a id="the-occlusion-bet"></a>

#### The occlusion rim cannot separate same-hue overlaps

Worth recording because it was tested rather than argued, and because the intuition is strong enough
that someone will propose it again. The first pass concluded no geometric fix existed for a hand on a
face and bet on the kit's occlusion rim to do the separating. That bet was implemented and rendered
at true 16 px: at kit strength the rim band is about **one unit** — sub-pixel, no effect. At double
strength it starts to register at 16 px and simultaneously reads as a dirty seam at 128 px, which is
rule 1 by another route.

The general statement: **the kit's light adds form only where contrast already exists.** At 16 px
contrast can come from exactly four places — the outer silhouette against the background, two regions
in different hue families, ink/white/cavity features, and a feature visibly *interrupted* by an
occluder. Nothing in the lighting layer creates contrast that the geometry and hue tags did not.

#### Two ways to get it wrong

Both are in the reference plate, drawn with geometry identical to the correct version, so the difference is isolated to treatment.

**A — flat fill.** Honest and inert. This is Twemoji's register. It is not *bad*; it is a different and cheaper aesthetic that reads as iconography rather than objects.

**B — gradient plus gloss.** What most sets produce when they try to add depth, and *worse than flat*. Two causes, both mechanical: the fill is darkened toward grey (producing olive), and the highlight is a hard-edged white shape (producing a sticker). Any pipeline that shades by "multiply 20 % black" lands here by default. This is what the original RFC's one-step-shadow-plus-lighter-tint rule would have produced.

The ramp check is arithmetic, so it belongs in CI: **saturation must be monotonically non-decreasing from the light end of a ramp to the dark end.** The correct face ramp runs `#FFE896 → #FFD65A → #FCBC2F → #F09E17 → #DD800B`; the failing one runs `#FFE896 → #F1D66E → #CBB861 → #9E9155 → #7C724A`.

### Format: COLRv1

Apple ships `sbix` — PNG bitmaps at a handful of fixed sizes. That is tens of megabytes, it does not scale to arbitrary sizes, and changing the light means re-rendering every glyph. Their consistency across thousands of hand-painted bitmaps is a heroic manual achievement; we should not try to reproduce the heroism.

**COLRv1** is the right target, and it is what makes the shared-kit approach expressible rather than merely conceptual:

- `PaintLinearGradient` / `PaintRadialGradient` / `PaintSweepGradient` with per-stop alpha, defined **in glyph coordinate space** — the shared-light property is native to the format, not a trick.
- `PaintColrGlyph` references another COLR glyph's paint graph, so the painted head can be *literally one asset* referenced by every face glyph rather than duplicated 120 times.
- `PaintComposite` (Porter-Duff plus blend modes) gives intersection, which is how the authoring kit's `clipPath` usage maps across.
- `PaintTransform` / `PaintRotate` / `PaintScale` for the rotated sheen ellipse and for variant composition.
- Vector, so one source serves 16 px inline and 256 px reaction with no size variants shipped.
- Small: Noto's COLRv1 build is on the order of a megabyte and a half for the full set.

The format choice also makes the Phase 3 features tractable. Grayscale duality becomes a remap of *the kit's* ramps — a handful of gradient definitions — rather than a per-glyph operation across 5,000 assets.

**What must be verified before committing production art.** The reference kit is SVG; the claim that it maps cleanly to COLRv1 is argued here, not yet demonstrated. Open items:

- Build the reference kit as an actual COLRv1 font and diff the rasterization against the SVG at 16/20/26/34/64/160 px.
- Confirm stroke-to-outline expansion preserves the gradient-along-stroke behaviour used by mouths and brows.
- Measure rasterization cost. Gradient-heavy glyphs are not free at 16 px in a fast-scrolling list, and per LLP 0016 we bias toward performance over ship speed. If the cost is real, the mitigation is a rasterized glyph cache keyed on size, not a downgrade of the artwork.
- Pin and verify COLRv1 support versions in our actual stack (FreeType and Skia both implement it; CoreText does not, which matters only for our own macOS tooling, not for the device).

### The face kit

Faces are roughly 120 glyphs and the overwhelming majority of real use. They ship first.

Construction is: one shared painted head, plus a feature library.

- **Eye sets** — open oval, closed happy arc, closed flat, wide, squint, X, spiral, heart, star.
- **Brow sets** — neutral, angry, worried, raised.
- **Mouth sets** — the base curves, plus open-mouth shapes with the full interior stack (throat, teeth band, teeth shadow, tongue).
- **Overlays** — tears, sweat drop, blush, halo, steam, zzz.
- **Hands** — the hardest primitives in the set; see the rule above and the note below.

**Per-glyph exception, signed off 2026-08-06:** 🫡 (U+1FAE1) renders its head at 0.72 against the set
norm of 0.86, because the forearm is the entire gesture and needs the room. Recorded here rather than
left implicit so a later consistency pass does not "fix" it.

**Why hands are the weak spot, and what the actual lever is.** Not draughtsmanship. A hand normally
relies on four separating mechanisms and this contract bans two of them outright: real emoji sets
separate hand from face with a **contour line** and separate fingers with **creases or shading**, and
rules 1 and 5 forbid both. That leaves silhouette protrusion and hue family — two tools for a form
that normally needs four. Faces sail through the same contract because their features are
high-contrast ink on yellow. The contract happens to suit faces and happens to be hostile to hands,
so the next step change on hands is a change to the contract, not better drawing instruction. See the
open question on a licensed occlusion role.

A face glyph is then a small declarative composition, not a drawing. This is why the set can grow without drifting, and why "add a new expression" is minutes rather than a day.

### Material classes for the long tail

The remaining ~3,700 glyphs are grouped **by material, not by Unicode block**. Each class extends the kit with its own light response, all derived from the same key direction:

- **Organic / food** — softer terminator, a hint of subsurface warmth.
- **Manufactured objects** — tighter speculars, edge chamfers, harder occlusion.
- **Symbols** — deliberately flat. Apple does this too; ▶️ is not a glossy sphere and should not be. Flatness here is a decision, not an omission.

Scope these after the face kit ships. The long tail is where the multi-person-year cost actually lives and it should be scoped against real throughput data, not estimated up front.

### Semantic-first design briefs

*(Unchanged from the original RFC — this remains correct and is orthogonal to the material question.)*

For each emoji codepoint, we write a short **semantic description** based on how people actually use it, informed by Apple's visual rendering. This description — not the Unicode name — is the design brief.

| Codepoint | Unicode name | Semantic brief |
|-----------|-------------|----------------|
| U+1F62C | Grimacing Face | Awkward discomfort. You just watched someone embarrass themselves and you're cringing on their behalf. Clenched teeth, wide eyes. |
| U+1F605 | Grinning Face with Sweat | Nervous relief or "that was close." Happy but stressed. Not the same as hot/sweating. |
| U+1F611 | Expressionless Face | Done. Over it. Flat affect, deliberate emotional blankness. |
| U+1F633 | Flushed Face | Shocked, embarrassed, caught off guard. Wide eyes, red cheeks. Not the same as angry. |
| U+1F64F | Person with Folded Hands | Thank you, please, hope, or prayer — context-dependent. Grateful energy. |

The Unicode labels are frequently vague or disconnected from use. When someone sends 😬 they mean the feeling conveyed by Apple's rendering (awkward discomfort), not the label ("grimacing face"). On old Samsung devices the same codepoint rendered as a friendly grin, causing genuine miscommunication. Design against established meaning, not the spec label.

This catalog is a shared reference for human illustrators and for AI generation prompts.

### Where AI belongs in the pipeline

The original RFC put AI generation at the centre: generate bitmaps, auto-trace to SVG, snap to a design system. It also correctly identified auto-tracing as the pipeline's weakest link, and mitigated by reducing gradients and fine highlights — that is, by degrading the artwork to protect the tool.

The material split dissolves that problem instead of mitigating it. **AI generates silhouettes and composition. It never generates shading.** Shading is applied afterward by the kit. Nothing traced needs to preserve a gradient, because no gradient is ever traced.

The revised pipeline:

1. **Semantic brief** drives the prompt (staged generation per LLP 0097 — Unicode names, then LLM drafts, then hand refinement for Tier A/B).
2. **Silhouette generation** — bitmap candidates prompted for flat, high-contrast, unshaded shape. This is a far easier generation target than painterly artwork and far more robust to auto-tracing.
3. **Trace and normalize** — to filled outlines on the 128-unit grid. Node-count and complexity budgets apply.
4. **Material application** — the kit is composed onto the silhouette by the build, not by a person and not by a model.
5. **Automated validation** — the hard rules above, plus the legibility gates below.
6. **Human curation** — reviews *shape and expression only*, which is the thing humans are actually good at judging and models are worst at.

Faces are the exception at the top: the face kit is hand-authored, because expression is where uncanny-valley risk concentrates and where the whole set's character is set.

### Legibility as a build gate

Emoji sets rot glyph by glyph. The only defence is CI. Render every glyph at 16 / 20 / 26 / 34 / 64 / 160 px and fail the build on:

- **Contrast** — feature-to-face luminance contrast below threshold at 16 px.
- **Silhouette area** — filled fraction of the em box outside the allowed band, so glyphs stay optically the same weight.
- **Optical centroid drift** — beyond tolerance from the intended center.
- **Mush score** — blur the 16 px render, downsample the 160 px reference, diff. Catches glyphs that only work large.
- **Ramp monotonicity** — saturation non-decreasing into shadow, per the hard rules.
- **Rule compliance** — no strokes, no filters, no local light definitions, no cast shadows.

The small-size gates matter more than large-size beauty. Emoji mostly live inline in text.

### Skin tones and ZWJ sequences

Each of the five Fitzpatrick modifiers needs **its own five-stop ramp authored against the same light**. A hue rotation of the yellow ramp will look wrong, and worse, will look wrong *unevenly* across tones — which is a fairness problem, not just an aesthetic one. This is a design task, not a shader parameter, and it should be reviewed as such.

Everything else about variant derivation (keycaps, flags, component composition, ZWJ) remains as specified in LLP 0097 Phase 7.

### Phase 3: Differentiating features (v2+)

*(Unchanged in intent; the material system makes each of these cheaper.)*

**User-selectable emoji styles.** Ship multiple rendering modes reinterpreting the same source: standard, flat, outline, pixel. With the split, a style is a *different kit* applied to the same silhouettes — not a redraw and not even a per-glyph transform.

**Grayscale/color duality.** Aligned with Expose's grayscale-first system UI, emoji in system contexts (settings, notifications, status bar) render through a monochrome kit; full color appears in messaging and content. Emoji are content, so they sit on the color side of that line by default — the monochrome kit is for chrome placement, not a global mode. Because the light is shared, the grayscale kit is a handful of ramp substitutions that preserve visual weight by construction.

**Custom emoji generation.** Users describe an emoji; generation produces a *silhouette*, and the kit makes it stylistically native automatically. Recipients see a native-looking emoji, not an obviously AI-generated sticker. The material split is what makes this credible — the hard part of on-device generation was never the shape.

### Licensing

- **Exposure Emoji:** Owned by Expose. Original works. The semantic briefs reference Apple's renderings for *meaning* and this RFC analyses their *lighting method*; neither copies artwork, and the hard rules explicitly steer away from shape similarity.
- **User-generated emoji (Phase 3):** Users own their creations. Expose retains a license to transmit and render them across devices.
- **The paint kit and design system:** Consider open-sourcing. A published kit lets third parties build Expose-compatible sets that are automatically on-light, which is a genuinely novel thing to offer and costs us little.

## Decision

Adopt **Exposure Emoji** as the target system emoji set, superseding LLP 0006's provisional Noto Color Emoji default, built as:

1. A **shared paint kit** defining one light for the entire set, authored in glyph coordinate space.
2. **Per-glyph silhouettes** as the only per-glyph artwork.
3. Compiled to **COLRv1**, with the paint kit shared via `PaintColrGlyph` rather than duplicated.
4. Gated in CI on legibility at small sizes and on the hard rules.
5. **Faces first** — hand-authored kit, ~120 glyphs, shipped ahead of everything else with Noto fallback for the remainder.

If the custom set cannot meet launch quality, coverage, or schedule requirements, ship **Noto Color Emoji** as the fallback launch set and continue building Exposure Emoji after launch. Per LLP 0097, do not ship a visibly inconsistent public mix.

## Open questions

1. **Gloss or satin?** The v1 kit leans glossy, which reads closer to Samsung than to Apple. Pulling sheen alpha down roughly 20 % moves toward satin enamel and further from every existing set. This is now `sheen_alpha` in LLP 0161's knob table and is settled by the kit tournament, not by argument here.

2. **Does the COLRv1 mapping hold?** The verification list under [Format: COLRv1](#format-colrv1) is the gating work. If stroke-to-outline expansion or `PaintComposite` clipping turns out to be lossy, the authoring format may need to change — though the material split survives either way.

3. **What is the rasterization budget?** Gradient-heavy glyphs at 16 px in a scrolling list. If a glyph cache is required, where does it live and who invalidates it?

4. **Who owns the silhouettes?** The kit is engineerable and this RFC largely specifies it. ~3,700 silhouettes are not. Is this a Nico project, a commission, or an AI-first pipeline with a human curator? The answer sets the timeline more than any technical decision here. LLP 0161 defines the selection process and how generation models get chosen; it does not answer who owns the work.

5. **Skin tone ramp authoring.** Five hand-authored ramps is the correct answer for quality, but it is five times the ramp-design work and needs review by someone other than the author. Who reviews?

6. **How far does declared occlusion let hue retreat?** The mechanism is adopted (see above), which
   reopens a question rule 7 had closed by force: on-face hands currently spend a *hue family* on
   figure/ground separation, which is what a contour line would normally do. With a crease available
   at the hand/face boundary, some of those glyphs may be able to return to plain yellow and match
   Apple exactly. Test per glyph before relaxing rule 7 — the earlier rebind test broke three, and
   the crease may not carry all three back.

7. **How far does the kit generalize?** The reference plate tests one non-round silhouette and one hue change (the red heart) and the light survives. It has not been tested on a mechanically complex object (bicycle) or a scene glyph (person surfing). Test before scoping the long tail.

8. **Semantic evaluation for ambiguous glyphs.** Retained from the original RFC: a small human-labeled benchmark for reaction-heavy faces and gestures comes first. Neural-response proxies such as TRIBE v2 remain sidecar experiments only, kept only if they beat simpler embedding or VLM baselines on that benchmark. Do not make the plan depend on any gated research stack.
