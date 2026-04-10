# LLP 0095: Exposure Emoji

**Type:** RFC
**Status:** Draft
**Systems:** Typography, Rendering, System UI
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-04-10
**Related:** LLP 0006, LLP 0092, LLP 0093, LLP 0094, LLP 0097

## Summary

**Exposure Emoji** is Expose's target original emoji set, completing the Exposure type family (Exposure Sans, Exposure Serif, Exposure Mono). The primary plan is to ship a fully original set, generated using an AI pipeline constrained by a strict vector design system and guided by human art direction throughout. If the custom set cannot reach launch-ready quality and coverage in time, Expose falls back to Noto Color Emoji while continuing Exposure Emoji as follow-on work. Emoji are designed to match the **de facto meaning** established by Apple's renderings, not the often-misleading Unicode consortium names. The vector-native format enables differentiating features: user-selectable emoji styles, grayscale/color duality, and on-device custom emoji generation.

This RFC supersedes LLP 0006's provisional Noto Color Emoji default as the target direction for system emoji, while retaining Noto as the fallback launch path if the custom set slips.

LLP 0097 defines the current solo-operator implementation plan: AI-first generation, intermittent human review, no dedicated illustrator required up front, and a deliberately tractable vector style.

## Motivation

### Emoji are core OS identity

Emoji are one of the most visible and emotionally loaded design surfaces in a mobile OS. People have genuine aesthetic preferences about their platform's emoji — it's one of the things iPhone users cite when explaining why they don't want to switch. A new OS that ships with obviously-borrowed emoji looks unfinished. One that ships with distinctive, high-quality emoji looks like it cares about craft.

### The scale problem

Unicode defines ~3,700 emoji codepoints. With skin tone and gender variants, the full set is closer to ~5,000 distinct glyphs. Creating all of these from scratch with human artists is a 6-12 month project for a dedicated team. This is a real commitment that doesn't make sense for an early-stage OS — but shipping *without* full coverage isn't an option either, since missing emoji break communication.

### Apple defined the semantic space

The Unicode consortium provides codepoints and short text labels like "grimacing face" or "face with tears of joy." These labels are frequently vague, misleading, or disconnected from how people actually use the emoji. Apple's visual renderings — because they were first and most widely used — became the de facto definition of what each emoji *means*. When someone sends 😬, they mean the feeling conveyed by Apple's rendering (awkward discomfort), not the Unicode label ("grimacing face"). On old Samsung devices, the same codepoint rendered as a big friendly grin, causing genuine miscommunication.

Any new emoji set should be designed against the established meaning, not the spec label.

### AI makes the economics viable

Image generation models can now produce high-quality icon-style artwork with strong style consistency. This changes the economics of creating a large set of glyphs: instead of an artist drawing each one from scratch, AI generates 10-20 candidates per emoji and an artist selects, refines, and ensures consistency. The artist's role shifts from production to art direction. This compresses the timeline for custom emoji from months to weeks for the most important subset.

## Design

### Semantic-first design briefs

For each emoji codepoint, we write a short **semantic description** based on how people actually use it, informed by Apple's visual rendering. This description — not the Unicode name — is the design brief.

Examples:

| Codepoint | Unicode name | Semantic brief |
|-----------|-------------|----------------|
| U+1F62C | Grimacing Face | Awkward discomfort. You just watched someone embarrass themselves and you're cringing on their behalf. Clenched teeth, wide eyes. |
| U+1F605 | Grinning Face with Sweat | Nervous relief or "that was close." Happy but stressed. Not the same as hot/sweating. |
| U+1F611 | Expressionless Face | Done. Over it. Flat affect, deliberate emotional blankness. |
| U+1F633 | Flushed Face | Shocked, embarrassed, caught off guard. Wide eyes, red cheeks. Not the same as angry. |
| U+1F64F | Person with Folded Hands | Thank you, please, hope, or prayer — context-dependent. Grateful energy. |

This catalog becomes a shared reference for both human artists and AI generation prompts.

### Vector-native format

Exposure Emoji are SVG, not bitmaps. This is a deliberate choice that trades some near-term expressiveness for long-term advantages:

**Why vector:**
- **Programmable consistency.** A vector design system can *enforce* constraints — palette, stroke widths, corner radii, shadow parameters, icon grid — with code. Deviations are detectable and fixable programmatically. This is how you get "same person, same mood" across 5,000 glyphs.
- **Style variants are parameter changes.** The Phase 2 "user-selectable styles" feature is tractable with vector (swap fill rules, adjust stroke weights, remap colors) but would require regenerating every glyph from scratch with bitmaps.
- **Grayscale derivation works.** Remapping SVG fills to a grayscale palette produces clean results. Desaturating a bitmap with gradients and soft shadows usually looks muddy.
- **Scale-independent.** One source renders cleanly at 16px inline and 256px reaction size. No need to ship multiple resolutions.
- **Animation-ready.** SVG paths can be animated directly (Lottie, CSS, SMIL). No sprite sheets.
- **Smaller footprint.** Matters when shipping 5,000 of them on a mobile device.

**The bitmap-to-vector pipeline:**
AI image generation is currently much better at bitmaps than at direct SVG output. Rather than waiting for SVG generation to mature, we use a conversion pipeline:

1. Generate bitmap concepts using AI (composition, expression, color, proportions)
2. Auto-trace to SVG using tools like vtracer or potrace
3. Snap the traced output onto the design system's constraints (palette, stroke widths, grid)
4. Human cleanup — the operator fixes what auto-tracing got wrong, especially curves and small details

Step 3 is where consistency gets enforced mechanically. The design system acts as a normalizing filter: freeform AI output goes in, constrained-but-consistent vector comes out.

As direct SVG generation models improve (SVGDreamer, StarVector, and successors), we may eventually skip the bitmap step entirely. For a constrained domain like emoji — small, simple shapes, limited palette — direct SVG generation is more tractable than the general case.

### The design system

The design system is the core mechanism for style consistency. It defines the atoms that every emoji is built from:

- **Grid.** All emoji are drawn on a 128x128 unit grid with a defined safe area. Key features (eyes, mouths, centers of objects) snap to grid intersections.
- **Color palette.** A fixed palette of ~48 colors (8 hues x 6 values, plus neutrals). Every fill and stroke in every emoji uses a palette color. No ad hoc hex values. The palette is warm-biased — the face yellow is a specific warm gold, not primary yellow.
- **Stroke weights.** Three permitted stroke weights: thin (1.5u), medium (2.5u), thick (4u). No other values. This is the single strongest consistency lever — mixed stroke weights are the main reason assembled icon sets look incoherent.
- **Corner radii.** Two permitted radii: small (2u) and large (4u), plus fully round. Matching corner radii across the set creates family resemblance.
- **Shadow and lighting.** Single light source, top-left. Shadow is a single-step offset in a defined shadow color (not black-with-opacity, which interacts badly with different fill colors). Highlight is a lighter tint of the fill color, not white.
- **Shape grammar.** Faces are circles. Eyes are specific shapes with defined proportions. Mouths use a library of ~12 base curves. Hands use a consistent finger/thumb construction. These shared primitives are the visual equivalent of a type family's shared skeleton.

By constraining these parameters, two independently generated emoji that both pass validation will look like they belong together — because they literally share the same geometric DNA.

### Phased rollout

#### Phase 0: AI style exploration (days 1-5)

Before committing to any aesthetic direction, use AI image generation to rapidly explore the style space. The goal is not to produce final artwork — it's to navigate a huge aesthetic space quickly so we can point at something and say "like *that*."

**Test emoji.** Pick 10 emoji that span the design challenges:

- 3 faces: one happy (grinning face), one nuanced (grimacing face), one with effects (tears of joy)
- 2 hands: thumbs up, waving hand
- 2 objects at different complexity: heart (simple), bicycle (complex)
- 1 animal: cat face
- 1 food: pizza
- 1 symbol: fire

These cover facial expression, skin tones, mechanical detail, organic shapes, and simple symbols. If a style works across all 10, it'll probably scale to 5,000.

**Style axes to explore.** Rather than generating randomly, vary along intentional dimensions:

| Axis | Range |
|------|-------|
| Dimensionality | Flat ... soft shadow ... full 3D |
| Line weight | No outlines ... thin ... bold strokes |
| Detail level | Minimal/abstract ... richly detailed |
| Geometry | Geometric/constructed ... organic/hand-drawn |
| Color approach | Limited palette ... full spectrum; desaturated ... vivid |
| Warmth | Cool/clinical ... warm/friendly |
| Texture | Clean/smooth ... gritty/textured |
| Mood | Neutral/restrained ... playful/bouncy |

Generate 5-8 points along each axis for all 10 test emoji, producing a grid of ~60-80 distinct styles.

**Pull from unexpected visual traditions.** The most interesting directions will come from referencing styles nobody has applied to emoji:

- Transit system pictograms (Tokyo Metro, NYC subway)
- Isotype / Otto Neurath statistical pictograms
- Charley Harper's geometric wildlife illustrations
- Alexander Girard's folk art-inspired designs for Herman Miller
- Saul Bass title sequences
- Lance Wyman's Olimpiadas México 68 pictograms
- Noma Bar's negative-space illustrations
- Nordic design studios (Ramarama, Werklig)
- Risograph printing aesthetics
- Vintage enamel pin style
- Mid-century children's book illustration

The point isn't to ship emoji that look like subway signage. It's that seeing the test emoji rendered in an unfamiliar style can reveal something about shape language, restraint, or warmth worth carrying forward.

**Generate all 10 test emoji together, not individually.** Prompt for a set in each style so you can judge *set cohesion*, not just individual quality. A style that produces a beautiful thumbs up and a terrible bicycle isn't a good style.

**Three rounds of narrowing:**

1. **Round 1 — Wide exploration (day 1-2).** 60-80 styles. Organize as a grid: rows = styles, columns = the 10 test emoji. Print it out or display on a large screen. Goal: identify 5-8 directions worth pursuing. Most styles will be obviously wrong — too flat, too busy, too childish, too cold.
2. **Round 2 — Refinement (day 2-3).** Take the 5-8 finalists and generate variations within each: adjust warmth, tweak line weight, try with and without outlines, vary shadow depth. 20-30 refined variants. Goal: narrow to 2-3 candidates.
3. **Round 3 — Stress test (day 3-4).** Expand the 2-3 finalists from 10 to 30-50 emoji, including harder cases: flags, skin tone variants, complex scenes (person surfing), tiny symbols (trademark sign). See which style holds up across the full range. Goal: pick one direction.

**Involve Nico and a few others at decision points.** Not for the exploration itself (fast solo work), but for the narrowing. Dot-voting on the Round 1 grid quickly reveals where taste converges.

Output of Phase 0: a concrete visual style target — actual images, not abstract descriptions — that can guide construction of the anchor set, whether by an illustrator or by the solo operator.

#### Phase 1: Anchor set and design system (weeks 1-4)

Build an anchor set of 30-50 high-quality emoji that realize the style direction chosen in Phase 0. The ideal path uses an illustrator-created set, but LLP 0097 defines a solo-operator fallback that bootstraps this from AI-generated seeds plus intermittent human review. In either case, these are the **anchor set** — the source of truth for what every other emoji should feel like.

How to find the right artist:
- Brief 3-5 illustrators to each draw the same 10 test emoji (the ones from Phase 0) in the chosen style direction. Pay each for the work (~$500-1000 each). Compare side by side. Pick the one that feels most like Expose.
- Look at icon/pictogram designers, animation character designers, people who've designed sticker/emoji sets for Telegram or LINE, and illustrators whose portfolio work happens to look like good emoji.

The anchor set should cover:
- 15-20 face expressions (the emotional core)
- 5-8 hand gestures
- 5-8 common objects at different complexity levels (simple: heart, star; medium: house, car; complex: bicycle, guitar)
- 2-3 animals
- 2-3 food items

From the anchor set, extract the formal design system: measure the actual stroke widths, corner radii, palette values, and grid alignment embodied in the selected anchors, and codify them as rules.

#### Phase 2: Full set generation (weeks 4-10)

Generate the remaining ~4,950 emoji using the AI pipeline, constrained by the design system. Work in category batches:

1. **Faces and people** (~500) — highest scrutiny, most human curation time
2. **Hands and body** (~200) — consistency with face construction matters
3. **Animals and nature** (~300) — fun category where AI tends to do well
4. **Food and drink** (~200) — detail-rich, good test of the pipeline
5. **Objects** (~400) — large diverse category, design system does heavy lifting
6. **Symbols, flags, and miscellaneous** (~300+) — most mechanical, least curation needed
7. **Skin tone and gender variants** (~3,000) — derived programmatically from base glyphs where possible

Within each batch:
1. Generate one anchor emoji per sub-category and get approval on the anchor direction
2. Generate the rest of the batch, conditioning on the anchor
3. Run automated consistency validation (palette compliance, stroke weights, grid alignment)
4. Artist reviews and approves/rejects/adjusts
5. Consistency pass across the batch as a set

#### Phase 3: Differentiating features (v2+)

These features are enabled by the vector-native format and would be impractical with bitmaps:

**User-selectable emoji styles.** Ship multiple rendering modes that reinterpret the same vector source: "standard" (the default), "flat" (no shadows/gradients), "outline" (stroke only), "pixel" (quantized to a pixel grid). Adding a new style means writing a new set of rendering rules, not re-drawing 5,000 glyphs.

**Grayscale/color duality.** Aligned with Expose's grayscale-first design language, emoji in system UI contexts (settings, notifications, status bar) render using a monochrome palette remap. Full color appears in messaging and content apps. This reinforces the "system is quiet, content is vivid" principle. Because the emoji are vector with a defined palette, the grayscale mapping is a simple palette substitution that preserves visual weight.

**Custom emoji generation.** Users describe an emoji and generate it on-device or via Expose cloud. The generation pipeline produces a vector emoji in the Expose design system, so it's stylistically consistent with the built-in set regardless of what the user asks for. Recipients see a native-looking emoji, not an obviously AI-generated sticker.

### Visual style guidelines

The Exposure Emoji style targets the qualities people respond to in Apple's set without imitating it:

- **Subtle dimensionality.** Soft gradients and gentle shadows — not flat, not full 3D. Things should feel like they have weight without looking like plastic toys.
- **Warm color palette.** Slightly warm yellows for faces (not primary yellow), rich saturated accent colors. The palette should feel premium, not clinical.
- **Consistent lighting.** Single light source direction across the entire set. Same shadow depth, same highlight intensity. Consistency is what makes a set feel "native" rather than assembled.
- **Expressive faces above all.** Invest disproportionate effort in the face emoji. Eyebrow angle, mouth curve, cheek shading, eye shape — these are where emotional nuance lives. This is also where AI generation needs the most human oversight, because "uncanny valley" risk is highest with facial expressions.
- **Legibility at small sizes.** Every emoji must read clearly at 16x16px (inline text size). Avoid fine details that disappear at small scale. Test at actual rendered sizes, not just in a design tool at 10x zoom.

### AI generation pipeline

The pipeline produces vector emoji from text descriptions:

1. **Anchor set creation.** Create 30-50 anchor emoji in the Exposure Emoji style. Ideally these are hand-drawn, but a solo operator can bootstrap them from AI-generated seeds plus manual selection and cleanup. These define the visual language and become training data or reference conditioning inputs.
2. **Design system extraction.** From the anchor set, codify the formal rules: palette, stroke weights, grid, corner radii, shadow parameters. Build automated validators.
3. **LoRA fine-tuning.** Train a LoRA adapter on the anchor set so the generation model produces on-style bitmap concepts.
4. **Batch generation.** For each emoji, generate 10-20 bitmap candidates using the semantic brief as prompt and the LoRA for style. Generate in category batches, conditioning on a per-category anchor.
5. **Bitmap-to-vector conversion.** Auto-trace top candidates to SVG. Snap to design system constraints (palette remap, stroke weight normalization, grid alignment).
6. **Automated validation.** Programmatic checks: palette compliance, stroke weight compliance, grid alignment score, CLIP similarity to semantic brief, outlier detection via embedding distance from category centroid. Maintain a small human-labeled benchmark for ambiguous faces and gestures, and optionally test secondary evaluators such as TRIBE v2 or successors for "does this read like the intended reaction?" scoring. These models are exploratory only and must outperform simpler VLM or embedding baselines before they influence selection.
7. **Human curation.** Artist reviews candidates that pass validation, selects best, makes manual adjustments. Faces and people get extra scrutiny.
8. **Set-level consistency pass.** After each category batch, review as a group. Flag and regenerate outliers.
9. **Multi-size QA.** Render at 16px, 32px, 64px, and 128px. Verify legibility and quality at each size.

### Consistency enforcement

Multiple reinforcing mechanisms ensure the set feels unified:

- **Design system validation** catches mechanical inconsistencies (wrong colors, stroke weights, grid violations) — these are binary pass/fail.
- **Embedding-based outlier detection** catches stylistic inconsistencies that rules can't express — an emoji that's technically valid but "feels different." Outliers are flagged for human review or regeneration.
- **Category-anchor conditioning** keeps related emoji aligned — all fruits look like they belong together, all vehicles look like they belong together.
- **The bitmap-to-vector conversion step** acts as a normalizing filter. Two very different bitmap inputs can produce similar-feeling vector outputs if they're both snapped to the same design system.
- **Human art director** reviews every batch and has final say. The AI pipeline proposes; the human disposes.

### Licensing

- **Exposure Emoji:** Owned by Expose. Created as original works using AI-assisted tooling. The semantic briefs reference Apple's renderings for meaning but do not copy any artwork.
- **User-generated emoji (Phase 3):** Users own their creations. Expose retains a license to transmit and render them across devices.
- **Design system specification:** Consider open-sourcing the design system (grid, palette, stroke rules) to allow third-party emoji sets that are compatible with Expose's rendering pipeline.

## Decision

Adopt **Exposure Emoji** as the target system emoji set, superseding LLP 0006's provisional Noto Color Emoji default. If the custom set cannot meet launch quality, full-coverage, or schedule requirements in time, ship **Noto Color Emoji** as the fallback launch set and continue building Exposure Emoji after launch.

## Open questions

1. **Do we later replace the solo-generated anchor set with commissioned anchor art?** The current plan allows bootstrapping without a dedicated illustrator, but a future artist-led pass could still materially improve quality and distinctiveness.

2. **How much face work eventually needs hand-tuning or commissioned redraws?** Face emoji are the most important and the hardest to get right with AI — "uncanny valley" risk is highest with facial expressions. Even if the set is bootstrapped solo, we may eventually want a more manual pass over the face inventory.

3. **What's the right generation model?** The landscape is moving fast. Evaluate current options (Flux, Stable Diffusion 3, DALL-E, Midjourney) closer to when we start. Also evaluate direct SVG generation models — if they're good enough for this constrained domain, we can skip the bitmap step.

4. **Auto-tracing quality.** The bitmap-to-vector step is the pipeline's weakest link. We need to evaluate vtracer, potrace, and newer ML-based tracers on actual emoji-style bitmaps. If the output requires heavy manual cleanup, the pipeline's speed advantage erodes.

5. **Should custom emoji (Phase 3) be text-prompt-based or sketch-based?** Users could describe what they want in words, or draw a rough sketch that gets refined. Both are technically feasible. Sketching might produce more intentional results.

6. **Skin tone variant strategy.** Can skin tone variants be derived programmatically from base glyphs (palette remap on skin-colored fills), or do some require distinct artwork? Programmatic derivation is far more efficient but may not handle all cases well.

7. **Can neural-response proxy models help with semantic evaluation?** Models such as TRIBE v2 may be worth testing as a secondary ranking signal for ambiguous faces and gestures where "what reaction does this evoke?" matters more than literal object recognition. This should remain a research track, not a launch dependency, unless it clearly beats simpler embedding or VLM baselines on a human-labeled benchmark.
