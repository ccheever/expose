# LLP 0097: Exposure Emoji Solo Implementation Plan

**Type:** Plan
**Status:** Draft
**Systems:** Typography, Rendering, AI Tooling, Developer Workflow
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-08-05
**Related:** LLP 0006, LLP 0016, LLP 0095, LLP 0160, LLP 0161

## Summary

This document is the practical build plan for **Exposure Emoji** under a single-operator constraint. Assume no dedicated illustrator, no constant review loop, and limited bandwidth for manual cleanup. The plan is therefore aggressively automation-first: pick a style that is tractable for AI and vector normalization, build a pipeline that can generate and score candidates in bulk, review only small filtered batches, and derive as many variants as possible programmatically.

The canonical source of truth is a set of per-emoji **SVG** assets plus a manifest that records codepoint sequences, semantic briefs, category membership, variant relationships, prompts, selected candidates, and QA state. Those SVGs compile into a **COLRv1 emoji font** for inline text rendering, and also remain available as source assets for previews, system UI, and future style transforms.

This plan operationalizes LLP 0095's emoji direction for the current reality: one person, intermittent taste checks, and a strong need to get useful output quickly.

## Revision note (2026-08-05)

LLP 0095 was substantially revised on 2026-08-05 and reversed the premise this plan was built on. The original reasoning here was: Apple-class material shading requires continuous taste supervision and heavy manual correction, therefore a solo operator must pick a flat-plus style. That inference was sound; the premise was wrong.

Shading is not per glyph. One light, authored once as a shared paint kit, covers the entire set. What costs per glyph is silhouette authoring — identical in every style, flat included. So the flat-plus downgrade saved nothing on the real bottleneck and gave away the property that makes a set feel native.

The three sections revised below are **Choose a tractable style**, **Style System**, and **Phase 1**. Everything else in this plan — the control plane, the manifest, coverage tiers, the review protocol, batch cadence, programmatic variants, launch gates — was correct and is unchanged. See [LLP 0095#the-material-system](0095-exposure-emoji.rfc.md#the-material-system).

## Motivation

LLP 0095 describes an ambitious artist-directed emoji program. That is still the ideal end state. It is not, however, the right immediate execution model if one person has to do everything. A solo plan needs different constraints:

- The style must be rule-driven enough that most violations are machine-detectable.
- Review must happen in short bursts against pre-filtered contact sheets, not continuously.
- Manual drawing must be reserved for only the highest-leverage fixes.
- The pipeline must support partial progress without requiring 5,000 hand-curated glyphs before anything is useful.
- Fallback to Noto remains acceptable while the custom set matures.

The main mistake to avoid is trying to produce a polished, full-coverage set from day one, or trying to hand-paint shading per glyph. The first fails on throughput; the second is the trap LLP 0095's revision note describes. The plan below separates the shared material from the per-glyph silhouette and builds the machinery to scale the silhouette half.

## Constraints

1. **Single operator.** One person owns design direction, generation, filtering, QA, and integration.
2. **Intermittent review only.** Human review happens in short sessions, not as a constant art-direction loop.
3. **AI-first generation.** The system must generate large candidate sets automatically.
4. **Minimal manual vector editing.** Hand cleanup is allowed, but should be exceptional rather than routine.
5. **Vector-native output.** Final source assets remain SVG, consistent with LLP 0095.
6. **Text rendering matters.** Emoji are not just sticker assets; they must work inline in text at 16-20 px.
7. **Fallback exists.** LLP 0095 and LLP 0006 permit fallback to Noto Color Emoji if the custom set is not launch-ready.

## Working Decisions

### 1. Separate the material from the silhouette

*(Revised 2026-08-05. This section previously prescribed a flat-plus style; see the revision note.)*

Do **not** treat the style as a per-glyph property. Split every glyph in two:

- **The shared paint kit** — four gradients defining one light for the whole set, plus the feature ink ramps. Authored once. A glyph may never define its own light.
- **The per-glyph silhouette** — filled outlines only. Unshaded. This is the only artwork that scales with coverage.

For a solo operator this is strictly better than the flat-plus style it replaces:

- Shading requires zero taste supervision per glyph, because no per-glyph shading exists.
- Auto-tracing never has to preserve a gradient, so vectorization stops being the weak link. Trace flat high-contrast shapes; that is the easy case.
- Consistency is arithmetic, not vigilance. A new glyph cannot drift off-light.
- Review time goes entirely to shape and expression, which is what a human is actually needed for.

The hard rules — no outlines, no cast shadows, no filters, no strokes in shipped artwork, no local light — are specified in [LLP 0095#hard-rules](0095-exposure-emoji.rfc.md#hard-rules) and are all machine-checkable.

The goal is not generic flat icons and not a hand-painted set. It is a set whose material is a fixture and whose silhouettes are the work.

### 2. Canonical source and runtime artifact

Use this artifact stack:

- **Source of truth:** one normalized SVG per emoji sequence
- **Metadata:** SQLite database plus exported JSON manifests
- **Preview renders:** PNG at 16, 20, 32, 64, and 128 px
- **Text runtime artifact:** COLRv1 font built from the SVG source set
- **Fallback runtime artifact:** Noto Color Emoji stays available while the custom font is incomplete

This resolves LLP 0006's emoji-rendering question pragmatically: keep SVG as the authoring format, compile COLRv1 for text, and preserve the SVG sources for tooling and future transforms.

### 3. Coverage strategy

Do not attempt full coverage in the first pass.

Define explicit coverage tiers:

- **Tier A: Core 100** most recognizable and frequently used emoji
- **Tier B: Core 300** enough for a daily-driver feel
- **Tier C: Daily 600** broad enough that internal dogfooding feels mostly custom
- **Tier D: Full base set** all primary non-derived emoji
- **Tier E: Derived variants** skin tones, gender variants, ZWJ families, flags, keycaps, etc.

During development, per-glyph fallback to Noto is acceptable. For public launch, keep LLP 0095's binary rule: if the custom set is not coherent and broad enough, ship Noto rather than a visibly inconsistent public mix.

### 4. AI strategy

Use the following order of operations:

1. Prompt-only generation for very early style exploration
2. Prompt + reference-image generation once a seed style exists
3. Image-to-image / reference-conditioned generation for category consistency
4. Optional LoRA or style adapter training only after 40-60 anchor emoji are stable

Do **not** start by training a LoRA. You do not yet know what the stable style is, and early training will only lock in noise.

### 5. Review strategy

The human only reviews filtered top candidates.

The pipeline should generate many, filter aggressively, and present:

- the top 2-4 candidates per emoji
- small-size renders side by side
- nearest-neighbor comparisons against similar emoji
- simple accept / reject / regenerate decisions

If the pipeline requires the human to inspect 20 raw candidates for every emoji, the plan has failed.

## Deliverables

The work produces seven concrete outputs:

1. A canonical emoji manifest with sequence metadata and semantic briefs
2. A design-token file for palette, grid, stroke, radii, and lighting rules
3. A generation pipeline that can create, filter, and normalize candidates in bulk
4. A seed anchor set of 40-60 approved emoji
5. A growing normalized SVG library
6. A COLRv1 build pipeline for inline text rendering
7. A QA dashboard with multi-size previews and batch review sheets

## Proposed Repository Layout

This plan assumes a layout like:

```text
assets/emoji/
  unicode/
    emoji-test.txt
    annotations.json
  manifest/
    emoji.db
    emoji_manifest.json
    categories.json
    priority_tiers.json
  prompts/
    style_tokens.json
    negative_tokens.json
  seeds/
    style-board/
    anchors/
  candidates/
    raw/
    traced/
    normalized/
  svg/
    source/
  previews/
    contact-sheets/
    sizes/
  font/
    build/
    colrv1/

scripts/emoji/
  ingest_unicode.py
  generate_briefs.py
  build_priority_tiers.py
  generate_candidates.py
  trace_candidates.py
  normalize_svg.py
  validate_svg.py
  render_previews.py
  build_contact_sheets.py
  build_font.py
```

Do **not** commit every raw candidate bitmap to git. Commit selected SVGs, manifests, scripts, and a small number of reference boards. Keep bulk candidate caches local or in ignored storage.

## Data Model

Every emoji sequence should have one manifest row with at least:

- `id`
- `unicode_sequence`
- `short_name`
- `category`
- `priority_tier`
- `is_base`
- `base_id`
- `variant_kind`
- `semantic_brief`
- `prompt_tokens`
- `negative_prompt_tokens`
- `reference_ids`
- `status` (`unstarted`, `generated`, `selected`, `normalized`, `qa_pass`, `shipped`)
- `fallback_allowed`
- `notes`

For derived variants, also store:

- `derivation_strategy`
- `palette_map`
- `component_ids`
- `mask_requirements`

This manifest is the control plane for the entire pipeline. If the manifest is messy, everything downstream becomes unmanageable.

## Style System

*(Revised 2026-08-05. The stepped-palette and one-step-shadow tokens below were replaced; a stepped palette is the mechanism that produces the failure case in LLP 0095's "Two ways to get it wrong.")*

Lock two artifacts before building many assets.

**The paint kit** (`style_tokens.json`) — shared, authored once:

- Key light: radial, focal offset up-left
- Bounce: radial anchored at the bottom edge, warm, low alpha
- Occlusion: radial, transparent center to hue-shifted dark edge
- Sheen: broad low-alpha white with radial falloff, rotated
- Feature ink ramp, mouth interior, teeth, teeth-shadow, tongue
- All defined in **glyph coordinate space**, never per-shape bounding box. This is the whole mechanism.
- Every ramp must have saturation non-decreasing from light end to dark end. Validate numerically.

Reference implementation: [`assets/emoji/reference/paint-kit-v1.svg`](../assets/emoji/reference/paint-kit-v1.svg).

**The silhouette grammar** — per-glyph rules:

- Canvas size: `128x128`, fixed safe-area inset
- Fills only. No strokes survive to the shipped font; expand at build time
- Corner radii: 2 allowed values plus fully round
- Face construction: fixed eye, brow, and mouth primitives; a face glyph is a declarative composition over the feature library, not a drawing
- Hand construction: fixed finger/thumb logic
- Neutral geometry rules: centerlines, snap points, symmetry conventions
- Node-count and path-count budgets

Expressiveness lives in shape language. Shape survives vectorization and small-size rendering; the material is applied afterward and survives by construction.

## Quality Gates

Every selected emoji must pass these gates before it is considered done:

1. **Semantic gate:** It clearly communicates the intended meaning.
2. **Style gate:** It matches the seed anchors and does not look like it belongs to another set.
3. **Material gate:** All shading comes from the shared kit. No local light, no cast shadow, no filter primitive, no surviving stroke. Ramp saturation is non-decreasing into shadow.
4. **Geometry gate:** Grid alignment, corner rules, and node-count budgets are valid.
5. **Complexity gate:** Path count and node count are below a maintainable threshold.
6. **Small-size gate:** It is still legible at 16 and 20 px.
7. **Neighborhood gate:** It is distinguishable from similar emoji in the same semantic cluster.

The small-size gate matters more than large-size beauty. Emoji mostly live inline in text.

## Review Protocol

Human review should run like this:

- Work in batches of 20-30 emoji
- Present 2-4 candidates per emoji
- Show 16, 20, 32, and 64 px renders
- Show nearest semantic neighbors
- Allow only `accept`, `reject`, `regenerate`, `needs-edit`

Budget no more than 20-30 minutes per review session. If a batch takes longer, the filtering is too weak or the style is too unstable.

Reserve `needs-edit` for:

- anchor emoji
- top-tier faces
- symbols that recur everywhere
- cases where one tiny fix rescues an otherwise excellent candidate

Do not manually rescue weak candidates in bulk. Regenerate instead.

## Execution Phases

### Phase 0: Build the control plane

Estimate: 2-3 days

Tasks:

- Ingest Unicode `emoji-test.txt`
- Build the canonical manifest and SQLite database
- Normalize categories and sequence labels
- Mark base vs derived sequences
- Define initial priority tiers
- Add room for semantic briefs and prompt metadata

Exit criteria:

- Every emoji sequence exists in the manifest
- Derived relationships are represented
- You can query "show me all Tier A smileys" or "show me all variants derived from thumbs up"

### Phase 1: Instantiate and prove the paint kit

Estimate: 3-5 days

*(Revised 2026-08-05. This was previously an open-ended AI style search. The style question is now answered by LLP 0095; what remains is proving the kit compiles and holds up.)*

Tasks:

- Port `paint-kit-v1.svg` to `style_tokens.json` as the canonical kit definition
- Build the kit as a real COLRv1 font and diff rasterization against the SVG at 16/20/26/34/64/160 px
- Confirm stroke-to-outline expansion preserves gradient-along-stroke on mouths and brows
- Measure rasterization cost at 16 px in a scrolling list; decide whether a glyph cache is required
- Test the kit against a mechanically complex silhouette (bicycle) and a scene glyph (person surfing) — the two cases the reference plate does not cover
- Settle the gloss-vs-satin call via LLP 0161's kit tournament (`sheen_alpha`), not by eyeballing it here

Output:

- A canonical kit definition that compiles
- Rasterization diff and cost numbers
- One taste decision recorded (gloss or satin)

Exit criteria:

- A COLRv1 build of the six reference specimens renders correctly at all six sizes
- The kit survives a complex silhouette without local overrides
- 16 px inline rendering cost is measured, not assumed

### Phase 2: Build normalization and QA tooling

Estimate: 4-7 days

Tasks:

- Generate raw bitmap candidates
- Auto-trace to SVG
- Simplify paths
- Quantize colors to the palette
- Snap geometry to the grid
- Enforce stroke widths
- Render previews at multiple sizes
- Build contact-sheet output
- Add validators for off-palette colors, path explosion, bad bounds, and tiny details

Important:

- This phase is more important than producing many final emoji
- A weak pipeline guarantees later pain

Exit criteria:

- One raw candidate can flow all the way to normalized SVG automatically
- A validator can reject obvious garbage without human help
- Contact sheets are easy to scan in a short session

### Phase 3: Bootstrap the seed anchor set

Estimate: 1-2 weeks

Goal:

Create 40-60 anchor emoji that define the set strongly enough to guide later generation.

Recommended anchor mix:

- 20 faces and emotional expressions
- 8 hands and gestures
- 10 symbols and hearts
- 8 objects / food / nature items
- 4 people or busts

Tasks:

- Generate many candidates for each anchor target
- Pick only the strongest few
- Do minimal manual cleanup where necessary
- Standardize face grammar, eye shapes, mouth families, and hand primitives
- Save the final anchors as the reference core for future generation

Important:

- The anchor set does not need to be entirely hand-drawn
- It does need to look intentional and internally coherent

Exit criteria:

- The anchor set can sit on one wall/grid and visibly feels like one family
- Similar faces differ in expression but share the same construction
- Hands, hearts, and symbols look like they came from the same set

### Phase 4: Decide whether style fine-tuning is needed

Estimate: 2-4 days

After the seed set exists, evaluate generation quality.

If prompt + reference conditioning is already good enough:

- Skip LoRA training for now

If consistency is still poor:

- Train a small style adapter or LoRA on the seed anchors
- Use it only after the anchors are stable

Decision rule:

- If anchor-conditioned generation yields greater than roughly 70% "reviewable" candidates for Tier A emoji, do not spend more time on training yet
- If most outputs still miss style badly, train the adapter

### Phase 5: Build the Core 100

Estimate: 1-2 weeks

This is the first serious output milestone. These should be the emoji that define whether the set feels real.

Recommended composition:

- High-frequency smileys and emotional faces
- Common hand gestures
- Hearts, fire, sparkles, stars, warning, check, cross, arrows
- A small number of everyday objects
- A small number of food, weather, and celebration icons

Tasks:

- Generate candidates in batches
- Filter automatically
- Review short contact sheets
- Normalize and lock accepted SVGs
- Compile the first pilot COLRv1 font
- Test inline rendering in realistic text strings

Exit criteria:

- The Core 100 work inline in text
- They are not embarrassing next to each other
- They already feel recognizably "Exposure"

### Phase 6: Build the Core 300

Estimate: 2-4 weeks

Expand to a daily-driver level set:

- More emotional nuance
- More gestures
- More symbols
- More animals, food, travel, and objects
- A modest number of people glyphs

At this stage, the main job is not inventing style anymore. It is throughput while preserving consistency.

Tasks:

- Work by category
- Use category anchors heavily
- Track failure patterns and improve prompts / validators instead of manually patching every problem
- Keep a review backlog small enough that you can clear it in short bursts

Exit criteria:

- Internal dogfooding feels mostly custom
- Noto fallback triggers less often in typical casual messaging
- The set still feels coherent in a category wall

### Phase 7: Programmatic variants

Estimate: 1-3 weeks, overlapping with later coverage work

This phase is where solo development wins or loses. Do not hand-author variants that can be derived.

Programmatic targets:

- Skin tone modifiers
- Gender variants where the style supports clean derivation
- Keycaps
- Flags
- Basic ZWJ compositions
- Hair / accessory substitutions where the underlying figure system allows it

Derivation methods:

- Palette remaps
- Layer substitutions
- Component composition
- Template positioning
- Sequence-specific masks

Do not expect every family or couple sequence to derive cleanly immediately. It is acceptable to leave the hardest compositions on fallback until the component library is mature.

Exit criteria:

- At least one major variant family works reliably without manual drawing
- Derived assets remain within style rules automatically

### Phase 8: Build the font and rendering integration properly

Estimate: 3-7 days once enough assets exist

Tasks:

- Map accepted SVGs into a buildable color font
- Build a COLRv1 artifact
- Test in the actual text stack
- Verify sequence shaping for ZWJ, skin tones, variation selectors, and flags
- Measure render quality at small sizes
- Check grayscale remapping experiments for system UI

Exit criteria:

- The font builds reproducibly
- Inline rendering works in representative UI contexts
- Fallback routing for missing glyphs works cleanly

### Phase 9: Expand to Daily 600 and beyond

Estimate: ongoing

Once the system is working, expansion becomes a pipeline operations problem:

- pick the next category
- generate
- filter
- review
- normalize
- ship

Recommended order after Core 300:

1. additional faces and symbols
2. hands and body
3. common objects
4. animals and nature
5. food and drink
6. people and professions
7. transport and places
8. activities
9. flags and obscure sequences

The later categories are less identity-defining and can tolerate fallback longer.

## Automation Heuristics

The pipeline should score candidates automatically before review. Useful signals:

- CLIP or equivalent semantic similarity to the brief
- distance from the anchor-style embedding centroid
- material-rule violations (local light, stray filter, surviving stroke)
- total path count
- number of tiny disconnected shapes
- center alignment for symmetric faces
- size of facial features at 16 px
- overlap / clipping anomalies
- accuracy on a small human-labeled benchmark for ambiguous faces and gestures
- optional score from experimental semantic-response proxies such as TRIBE v2, if they correlate with the benchmark better than simpler baselines

The exact formula matters less than having one. If scoring is manual and intuitive only, batch throughput will collapse.

The benchmark comes first. Do **not** make the plan depend on TRIBE v2, any specific neuroscience model, or any gated research stack. The default path is still semantic-brief scoring, anchor-distance scoring, rule-based validation, and human review. Neural-response proxies are sidecar experiments only, and should be kept only if they materially improve candidate ordering on the benchmark.

## Semantic Brief Generation

Do not write 5,000 briefs by hand at the start.

Use a staged briefing strategy:

1. Start from Unicode names and category metadata
2. Add a few handcrafted semantic rules for high-value ambiguous emoji
3. Use an LLM to draft short semantic briefs in a consistent format
4. Manually refine only Tier A and Tier B briefs

Many emoji do not need nuanced prose. The nuance matters most for faces and socially loaded gestures.

## Batch Size and Cadence

Use a fixed operating rhythm:

- 1 generation batch = 20-30 emoji
- 1 review session = up to 30 minutes
- 1 accepted batch target = 10-20 emoji

If review debt grows beyond two or three batches, stop generating and clear the queue. Otherwise you will accumulate too many unstable decisions.

## Risk Management

### Risk: the style is still too ambitious

Mitigation:

- downgrade the style before you scale it
- prefer clarity and coherence over polish
- reduce shading and detail

### Risk: vectorization destroys the character

Largely dissolved by the material split — auto-tracing never sees a gradient, because generation targets unshaded silhouettes and the kit is applied afterward. Residual mitigation:

- bias generation toward simpler shapes
- use image-to-image against normalized anchors
- enforce node-count budgets so traced curves stay editable

### Risk: faces remain uncanny

Mitigation:

- invest disproportionate effort in face anchors
- shrink the allowed face grammar
- manually tune the top emotional faces if necessary

### Risk: review is still too time-consuming

Mitigation:

- improve auto-filtering
- reduce candidate count but improve reference conditioning
- review only top tiers first

### Risk: the font integration lags behind the art pipeline

Mitigation:

- build a pilot COLRv1 font as soon as Core 100 exists
- do not wait for broad coverage before testing inline rendering

## Launch Gates

Before Exposure Emoji can replace Noto publicly, all of these should be true:

1. Core 300 is complete and coherent
2. Most common messaging flows no longer hit fallback constantly
3. Faces, gestures, hearts, and top symbols are strong
4. The COLRv1 font build is stable
5. Inline text rendering at 16-20 px is acceptable
6. Missing-glyph behavior is controlled and predictable

If these gates are not met, use Noto for public launch and continue building Exposure Emoji post-launch.

## Immediate Next Actions

Start with this exact order:

1. Create the emoji manifest and SQLite database from Unicode data.
2. Define priority tiers: Core 100, Core 300, Daily 600, Full Base, Derived.
3. Port `paint-kit-v1.svg` into `style_tokens.json` as the canonical kit.
4. Build the six reference specimens as a COLRv1 font and verify rasterization at 16-160 px.
5. Settle gloss vs satin, and test the kit on a complex silhouette.
6. Build the trace -> normalize -> validate -> preview pipeline.
7. Define a small benchmark of ambiguous reaction-heavy emoji, especially faces and gestures, and test simple scorers first.
8. Optionally compare TRIBE v2 or similar models as secondary rankers, but do not block progress on them.
9. Produce the first 40-60 anchor emoji.
10. Decide whether a style adapter / LoRA is necessary.
11. Build the Core 100 and compile the first pilot font.
12. Review the result in real text UI before scaling further.

## Decision

Implement Exposure Emoji as a **solo, automation-first, AI-assisted vector asset pipeline** built on the material/silhouette split. A shared paint kit supplies the light for the whole set; AI generation and human review target silhouettes and expression only. Use SVG as the source of truth, compile a COLRv1 font for runtime text rendering, derive variants programmatically where possible, and rely on Noto fallback until the custom set clears the launch gates above.
