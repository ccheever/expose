# LLP 0094: Exposure Serif — AI-Assisted System Serif Font

**Type:** RFC
**Status:** Draft
**Systems:** Typography, System UI, AI Tooling
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-08-05
**Related:** LLP 0006, LLP 0092, LLP 0093, LLP 0158, LLP 0159, LLP 0160

> **2026-08-05:** The generation pipeline in "AI generation pipeline" below is
> **superseded by [LLP 0160](./0160-parametric-type-design-and-tournament-evaluation.plan.md)**,
> which reframes the approach: models are used to *judge* rendered specimens in
> blinded pairwise tournaments, not to generate outlines. Latent-space blending
> of four references (Approach A) is specifically not the plan — it is the
> approach most likely to produce the unresolved, incoherent result this
> document's own risk 3 warns about. Serif work should adopt transform-stack
> mode over a single chosen base, with the other three references as design
> targets rather than as interpolation inputs. The reference analysis, design
> constraints, and licensing sections below remain current.

## Summary

Expose's system serif font will be **Exposure Serif**, a new typeface that synthesizes qualities from four open-source reference fonts — **EB Garamond**, **Source Serif Pro**, **Lora**, and **Charter** — into a single design optimized for Expose. The design process will use **AI-assisted font generation** to explore the stylistic space between these references and produce candidate glyphs, with human curation and refinement to arrive at the final design.

The dream font for Expose would have Charter's rendering resilience, Source Serif's screen-tuned metrics, Garamond's elegance, and Lora's warmth. A type designer would call this "having a clear design brief" rather than "crazy."

This RFC also sketches an AI-assisted font exploration pipeline that may later inform Exposure Mono (LLP 0093) and future typographic work, but Exposure Serif should be able to ship without first turning that pipeline into shared infrastructure.

This RFC supersedes LLP 0006's provisional choice of **Literata** as the target system serif. **Source Serif Pro** or **Lora** are the preferred placeholder serifs while Exposure Serif is developed; the older Literata-based stack remains the conservative fallback if this plan proves too ambitious.

## Motivation

### A serif font matters on a phone

Serif fonts appear in reading contexts: long-form articles, books, email, notes, document viewers. A phone OS that cares about the reading experience needs a serif that's optimized for small screens, variable lighting, and the specific rendering pipeline (FreeType) it ships with.

Android's serif story is Noto Serif — a massive Unicode-coverage project that prioritizes breadth over personality. iOS ships New York, which is competent but unremarkable. Neither is something users *notice* or feel strongly about. Expose can do better.

### Why four references instead of one

LLP 0092 (Exposure Sans) starts from a single source font (Inter) because Inter already does 80% of what we need — the work is incremental refinement. No single open-source serif font hits 80% of what we want. But four of them, taken together, cover the design space:

| Font | What it contributes | What it lacks |
|---|---|---|
| **EB Garamond** | Classical elegance, beautiful proportions, refined italics, centuries of typographic tradition | Designed for print, not screen. Renders poorly at small sizes under FreeType without careful hinting. |
| **Source Serif Pro** | Screen-first design, clean rendering, modern vertical metrics, excellent language coverage | Somewhat clinical. Lacks personality — it's a workhorse, not a voice. |
| **Lora** | Warmth, calligraphic energy, distinctive character, good screen hinting | Narrower design ambition — it's a web font, not a system font. Weight range is limited. |
| **Charter** | Designed by Matthew Carter specifically for hostile rendering environments. Holds up under any rasterizer, any size, any screen. | Feels dated. The design constraints that make it resilient also make it conservative. |

No font has all four of: elegance, screen optimization, warmth, and rendering resilience. Exposure Serif aims to.

### Why AI-assisted

The traditional way to create a font with these characteristics is to hire a type designer, give them this brief, and wait 12-18 months. That's valid and may still be part of the process. But AI-assisted generation offers something the traditional process doesn't: **rapid exploration of the design space between reference fonts.**

Instead of a designer mentally interpolating between four references and making thousands of individual curve decisions, an AI model can generate hundreds of candidate glyphs that sit in different regions of the style space. The designer's role shifts from drawing every curve to curating, critiquing, and refining — a role that leverages human aesthetic judgment more efficiently.

This approach also produces a **reusable pipeline**. The same tools and models can assist with Exposure Mono (LLP 0093), weight expansion, italic generation, and future font work.

## Design

### Reference font analysis

Before generating anything, we need a structured analysis of what each reference font contributes. These attributes define the target for generation:

**From EB Garamond — Elegance:**
- Old-style proportions: moderate x-height, generous ascenders
- Diagonal stress (the thinnest part of curved strokes is on a diagonal, not vertical)
- Refined serif shapes: bracketed, slightly concave transitions
- Italic forms with genuine calligraphic construction, not slanted roman

**From Source Serif Pro — Screen metrics:**
- Generous x-height tuned for screen legibility
- Consistent vertical metrics across weights
- Open counters and apertures
- Clear stroke weight even at small sizes on screen

**From Lora — Warmth:**
- Brush-influenced stroke modulation — thickness varies in ways that suggest a hand, not a machine
- Slightly rounded serif terminals
- Organic curves that aren't perfectly geometric
- A general feeling of "someone made this" rather than "a system produced this"

**From Charter — Rendering resilience:**
- Simplified curves that rasterize cleanly at any size
- Reduced stroke contrast (thins aren't too thin to disappear on screen)
- Design decisions that anticipate and survive poor rendering
- Proportions that work without relying on hinting

### AI generation pipeline

The pipeline has four stages. It is defined here for Exposure Serif first. If parts of it prove useful elsewhere, extract them later; shipping Exposure Serif does not depend on generalizing the pipeline up front.

#### Stage 1: Reference encoding

Convert reference font glyphs into representations suitable for AI model input:

- **Outline representation:** Convert glyph outlines (cubic Bézier curves from OTF/UFO sources) into a normalized sequence format — control points, on-curve/off-curve flags, and coordinates normalized to a standard em-square.
- **Raster representation:** Render each glyph at multiple sizes (12, 16, 24, 48, 96 px) to capture how the design behaves across the size range.
- **Skeleton extraction:** Compute medial axis / stroke skeletons for each glyph, capturing the underlying stroke structure independent of weight.
- **Attribute tagging:** For each reference font, tag the specific attributes we want to extract (see reference font analysis above).

#### Stage 2: Model-assisted generation

Use one or more AI approaches to generate candidate glyphs. These are not exclusive — different approaches may work better for different aspects:

**Approach A: Latent-space interpolation**
Train or fine-tune a VAE or diffusion model on a font corpus that includes the four reference fonts. Encode each reference into the latent space. Sample from the region of latent space that combines the desired attributes — not the centroid (which would be an average), but a guided position that weights each reference's contribution by attribute.

**Approach B: Conditioned generation**
Use a model that accepts multiple reference glyphs + a text description as input and generates a new glyph. For each target glyph, provide all four reference versions and a prompt describing the desired blend: "Generate a lowercase 'g' with the stress angle of EB Garamond, the x-height proportion of Source Serif, the stroke modulation of Lora, and the curve simplification of Charter."

**Approach C: Skeleton blending + learned stroke profiles**
Blend the medial-axis skeletons of the four references (skeletons are simpler and more compatible than full outlines). Then apply a learned stroke profile model that re-fleshes the blended skeleton with consistent stroke weight, contrast, and serif shapes derived from the reference analysis.

**Approach D: Iterative refinement with vision models**
Generate an initial candidate using any of the above, then render it alongside the references and use a vision-language model to critique: "This 'e' has the right stress but the counter is too closed compared to the Source Serif reference. Open the aperture by 15%." Iterate programmatically.

#### Stage 3: Curation and selection

AI generates candidates; humans choose. For each glyph:

1. Generate N candidates (10-50) spanning different blending ratios
2. Render at target sizes on simulated FreeType output
3. Present candidates alongside the four references for side-by-side comparison
4. Select the best candidate or provide feedback for re-generation
5. Group selected glyphs and evaluate for inter-glyph consistency

This stage is where type design expertise is most valuable. The AI handles the combinatorial exploration; the human handles aesthetic coherence.

#### Stage 4: Post-processing and font compilation

Convert selected glyph outlines into a production font:

- Normalize point counts and smooth curves (fontTools)
- Set vertical metrics, sidebearings, and kerning
- Auto-hint with ttfautohint, manually refine critical glyphs
- Build OTF/TTF with fontmake
- Validate with fontbakery (automated quality checks)
- Render tests at target device DPIs under FreeType

### Design constraints

These are non-negotiable properties of the final font, regardless of what the AI generates:

1. **x-height must match Exposure Sans.** The serif and sans-serif system fonts must pair well. Matching x-height is the minimum requirement for harmonious pairing. **The target is Exposure Sans's final value of 0.527 em, not Inter's 0.5459** — LLP 0092's 2026-08-05 revision lowers the x-height, and serif work must not be started against the old number.
2. **Must render cleanly at 13-16px under FreeType.** This is the bread-and-butter size range for body text on phone screens. If a glyph looks good at 48px but falls apart at 14px, it fails.
3. **Minimum stroke weight must survive screen rendering.** Hairline strokes that disappear on screen are a non-starter. Charter's approach (reduced contrast, no vanishing thins) takes priority over Garamond's approach (high contrast, delicate thins) when they conflict.
4. **Four weights minimum at launch:** Regular, Italic, Bold, Bold Italic. Additional weights (Light, Medium, SemiBold) are desirable but not blocking.

### Naming and family structure

- **Exposure Serif Regular / Italic / Bold / Bold Italic** — launch weights
- Follows the Exposure font family convention established in LLP 0092 (Sans) and LLP 0093 (Mono)
- If optical sizing is added later, use the same Display/Text convention as Exposure Sans

### Licensing

All four reference fonts permit derivative works:
- EB Garamond: SIL Open Font License 1.1
- Source Serif Pro: SIL Open Font License 1.1
- Lora: SIL Open Font License 1.1
- Charter: Bitstream permissive license (allows modification and redistribution)

Since the AI pipeline generates new outlines informed by the style of the references rather than copying or interpolating their actual curves, the output is original work. The same licensing considerations as LLP 0092 apply — ship under OFL or keep proprietary, to be decided.

## Potential reuse for other Exposure fonts

If the serif pipeline proves effective, parts of it can be applied to:

- **Exposure Mono (LLP 0093):** Instead of four serif references, use 9x15 (rasterized), JetBrains Mono, and other monospace references. The skeleton-blending approach (Approach C) is particularly promising for monospace since stroke consistency is paramount.
- **Weight expansion:** Generate intermediate weights (Light, Medium, SemiBold) by conditioning on existing Regular and Bold masters.
- **Italic generation:** Generate true italics by conditioning on the roman forms plus italic references, rather than naive slanting.

## Risks and open questions

1. **Model quality for font generation.** Current AI font generation models are improving rapidly but are not yet at the level where output is directly shippable without significant human refinement. The pipeline is designed around curation, not full automation — but if model quality is lower than expected, the human effort increases proportionally.

2. **Coherence across glyphs.** Individual AI-generated glyphs may each look good in isolation but feel inconsistent as a set. Inter-glyph consistency (consistent stroke weight, consistent serif treatment, consistent curve quality) is one of the hardest things to achieve and may require substantial manual harmonization after AI generation.

3. **The "uncanny valley" of font blending.** Combining attributes from fonts with fundamentally different construction logic (Garamond's diagonal stress vs. Charter's near-vertical stress) may produce glyphs that feel unresolved — not quite one thing or the other. The curation stage needs to watch for this aggressively.

4. **Evaluation is subjective.** "Does this feel warm?" and "Does this feel elegant?" are judgment calls. The pipeline can generate options, but converging on a final design still requires taste. Nico and ideally a type design consultant should be in the loop.

5. **Training data and model selection.** We need to evaluate available font generation models (open-source and commercial) and determine whether fine-tuning on our specific references is necessary or whether zero/few-shot conditioning is sufficient. This is an early research task.

6. **Timeline relative to other fonts.** Exposure Sans (LLP 0092) is a modification of an existing font and can ship sooner. Exposure Mono (LLP 0093) is original design work. Exposure Serif sits between the two in ambition — the AI pipeline accelerates exploration but doesn't eliminate the need for design refinement. A realistic interim plan is to ship with Source Serif Pro or Lora as a placeholder while Exposure Serif is developed. If the custom-serif effort proves too ambitious on the launch timeline, the older Literata-based stack from LLP 0006 remains a conservative fallback.

## Decision

Adopt **Exposure Serif** as the target system serif font, designed using an AI-assisted pipeline that synthesizes qualities from EB Garamond (elegance), Source Serif Pro (screen optimization), Lora (warmth), and Charter (rendering resilience). This supersedes LLP 0006's provisional Literata choice. Build the serif-specific exploration pipeline first and only extract reusable components later if they prove valuable. Use Source Serif Pro or Lora as the preferred placeholder until Exposure Serif is ready, with the older Literata-based stack still available as a conservative fallback.
