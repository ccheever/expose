# LLP 0093: Exposure Mono System Monospace Font

**Type:** RFC
**Status:** Draft
**Systems:** Typography, System UI, Terminal, Developer Tools
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Related:** LLP 0092

## Summary

Expose's system monospace font will be **Exposure Mono**, a new outline font inspired by the spirit and feel of the classic Unix **9x15 bitmap font** from the X Window System's misc-fixed family. Unlike Exposure Sans (LLP 0092), which is a modified version of Inter — copyright (c) 2016 The Inter Project Authors, used under the SIL Open Font License 1.1 (LLP 0158) — Exposure Mono is more of a ground-up design effort using 9x15 as a reference point for character and personality rather than a direct source to modify.

Exposure Mono additionally **owns the disambiguation forms that Exposure Sans declines**. Per LLP 0092, the text face stays neutral and the OS renders serial numbers, 2FA codes, hashes, and identifiers in Exposure Mono instead. Tailed `l`, slashed or dotted zero, and clearly differentiated `I`/`l`/`1` and `0`/`O` are therefore launch requirements here, not options.

## Motivation

### Why a custom monospace font matters

Monospace fonts appear everywhere in a phone OS: the terminal, code editors, developer tools, log viewers, system diagnostics, and anywhere the user sees raw data. For Expose — which treats on-device development as a first-class activity (LLP 0090) — the monospace font is not a secondary concern. It's part of the core experience.

### Why 9x15

The X11 9x15 font occupies a specific place in computing history. It was the default terminal font for a generation of Unix users and it has qualities that most modern coding fonts have optimized away:

- **Honesty.** It looks like what it is — a font made for reading code on a screen. No pretension, no branding exercise. Every glyph exists to be identified instantly at the size it was designed for.
- **Pixel-level intentionality.** Every pixel in 9x15 was placed by hand. There are no curves — just decisions about which pixels are on and which are off. This gives it a crispness and decisiveness that outline fonts approximated through hinting can't fully replicate.
- **Distinctive character.** 9x15 doesn't look like Menlo, which doesn't look like Consolas, which doesn't look like Fira Code. It has its own voice. In a landscape where most coding fonts are converging on the same general shapes (Cascadia Code, JetBrains Mono, SF Mono, Geist Mono), drawing from a different tradition gives Exposure Mono a reason to exist.
- **Generous proportions.** At 9x15 pixels, the font is relatively wide and tall for its era. Characters have room to breathe. Counters are open. Descenders have clearance. This generosity translates well to a phone screen where you're reading code at smaller sizes than a desktop monitor.
- **Nostalgia as design signal.** Expose is a new OS with a point of view. Using a monospace font that nods to Unix heritage — the lineage this OS descends from — is a way of saying something about what we value. Not in a retro-kitsch way, but in a "we know where we came from" way.

### What's wrong with existing options

Modern coding fonts are good. JetBrains Mono, Fira Code, Cascadia Code, SF Mono, and others are all well-crafted. But they share a design philosophy: clean geometric shapes, careful neutrality, ligature support, and a general convergence toward the same ideal of "what a modern coding font should look like."

None of them feel like 9x15. None of them have that bitmap-era directness. And none of them would signal that Expose's terminal is part of a lineage that goes back to the machines where Unix was born.

## Design

### The challenge: bitmap to outline

9x15 is a bitmap font — a grid of on/off pixels at a single fixed size. You cannot simply "vectorize" it by tracing the pixel edges; that gives you a chunky pixel-art font, not a usable text font. The work is fundamentally different from what LLP 0092 describes for Exposure Sans:

| | Exposure Sans | Exposure Mono |
|---|---|---|
| Starting point | Inter (complete outline font) | 9x15 (bitmap reference for feel) |
| Approach | Modify existing outlines | Design new outlines inspired by reference |
| Effort level | Incremental modification | Substantial original design work |
| What carries over | Glyphs, metrics, weights | Character, proportions, personality |

### Design principles

1. **Capture the feel, not the pixels.** The goal is a font that evokes the same response as 9x15 — direct, clear, no-nonsense — not one that literally looks like a bitmap font at large sizes. At text sizes on screen, it should feel like a spiritual relative. At display sizes, it should look like a proper outline font.

2. **Bitmap-informed stroke decisions.** Where 9x15 makes a distinctive choice (like its particular `g`, `a`, `@`, or `%`), use that as a starting point for the outline version rather than defaulting to what other coding fonts do. The specific letterforms are what give 9x15 its character.

3. **Generous width.** 9x15 is wide for a monospace font. Exposure Mono should preserve this — lean toward the wider end of the monospace spectrum. Wider characters are more legible on small phone screens and in split-pane code editors.

4. **Clear disambiguation without gimmicks.** 9x15 distinguishes 0/O, 1/l/I, and similar confusable pairs through letterform differences, not by adding slashes through zeros or serifs onto lowercase L. Exposure Mono should follow this approach — disambiguation through the natural shape of the letter, not bolted-on decorations.

5. **No ligatures by default.** Programming ligatures (`!=` becoming `≠`, `->` becoming `→`) are polarizing and change the visual length of tokens. Exposure Mono should not include them. If there's demand, they could be added as an optional OpenType feature, but the default experience should show you exactly what you typed.

6. **Hinting matters enormously.** The reason 9x15 looks so crisp is that every pixel is hand-placed. An outline font achieves similar crispness through hinting — instructions that tell the rasterizer how to snap curves to the pixel grid. For a font that aspires to bitmap-level clarity, hinting is not optional polish; it's core to the design. This is especially true under FreeType, which is what Expose will use.

### Phased approach

#### Phase 1: Character study and proportion framework

Study 9x15 systematically: catalog the specific letterform choices, proportions, and spacing that define its character. Establish the basic metrics for Exposure Mono (em-square partitioning, advance width, ascender/descender, x-height) that translate 9x15's proportions into outline-font terms.

Deliverables:
- Annotated analysis of 9x15's key glyphs and design choices
- Defined metric framework for Exposure Mono
- Reference sheet mapping 9x15 glyphs to proposed outline interpretations

#### Phase 2: Core ASCII set (Regular weight)

Design the Regular weight for the core ASCII printable range (U+0020–U+007E) — the 95 characters that cover the vast majority of code. This is where the font's identity is established.

Deliverables:
- Complete ASCII set in a single weight
- Tested in terminal emulator and code editor contexts on target devices
- Validated glyph disambiguation (0/O, 1/l/I, etc.)
- Basic hinting

#### Phase 3: Extended character set and weights

Expand coverage to include:
- Latin Extended (accented characters, common symbols)
- Box-drawing and block element characters (U+2500–U+259F) — essential for terminal UI
- Powerline symbols
- Common mathematical operators and arrows
- Bold weight (minimum; additional weights if bandwidth allows)

#### Phase 4: Hinting and rendering optimization

Serious hinting work targeting FreeType at the specific pixel densities of our target devices. Test at the actual DPI values of the Nothing Phone (4a) Pro and Pixel 10 Pro XL displays.

Deliverables:
- Per-glyph hinting for core ASCII set
- Rendering tests at target device DPIs under FreeType
- Comparison renders against 9x15 at equivalent pixel sizes to validate "feel"

#### Phase 5: Unicode breadth

Broad Unicode coverage for international use, emoji-adjacent symbols, and specialized technical characters. This is ongoing work that continues past v1.

### Tooling and format

- Design work in **FontForge** or **Glyphs** (or both — FontForge is free and has good hinting tools; Glyphs has a better design workflow)
- Source format: **UFO** (Universal Font Object) for interoperability
- Build pipeline: **fontmake** for producing final binaries
- Output formats: OTF and TTF (TTF preferred for hinting under FreeType)
- Hinting: **ttfautohint** as a starting point, with manual hinting overrides for key glyphs

### Licensing

The X11 misc-fixed fonts (including 9x15) are under a permissive license (MIT/X11 variant) that allows any use. However, since we're designing new outlines rather than modifying the original bitmap data, licensing of the source material is largely moot — Exposure Mono would be original work inspired by 9x15, not a derivative of it in the copyright sense.

Exposure Mono should ship under a license compatible with Expose's distribution model. Options include keeping it proprietary (bundled with the OS) or releasing it under SIL OFL like Exposure Sans's upstream.

## Risks and open questions

1. **This is real type design work.** Unlike Exposure Sans (modifying an existing outline font), Exposure Mono requires designing glyphs from scratch. This likely needs a professional type designer, at least in a consulting/review role. The phases above can be started by engineers using the bitmap reference, but getting from "functional" to "good" requires typographic expertise.

2. **"Inspired by" is subjective.** Two designers given the brief "make an outline font that feels like 9x15" will produce very different results. Early design reviews are essential to converge on what "capturing the feel" actually means in practice.

3. **Hinting cost.** Serious per-glyph hinting is labor-intensive. It's also one of the most impactful things for a font that aspires to bitmap-level crispness. We may need to evaluate whether autohinting is "good enough" or whether manual hinting for the core ASCII set is worth the investment.

4. **Weight expansion.** 9x15 exists in a single weight. Designing a Bold that feels like it belongs to the same family — rather than just a mechanically thickened Regular — is nontrivial and is itself a design challenge.

5. **Variable font axis.** If we later want a weight axis (variable font), the Regular and Bold need to be designed with compatible outlines from the start. This constraint should be considered in Phase 2 even if we don't ship a variable font in v1.

6. **Timeline.** This is a longer effort than Exposure Sans. Phase 1-2 might produce something usable for internal development; a polished, shipping-quality font with broad coverage is a multi-month project. We should plan to use a placeholder monospace font (JetBrains Mono or similar) until Exposure Mono is ready.

## Decision

Adopt **Exposure Mono** as the system monospace font, designed as new outline work inspired by the character and proportions of the X11 9x15 bitmap font. Begin with Phase 1 (character study) and Phase 2 (core ASCII Regular weight). Use JetBrains Mono as a placeholder in the interim.
