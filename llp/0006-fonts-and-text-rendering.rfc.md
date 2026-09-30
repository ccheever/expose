# LLP 0006: Fonts and Text Rendering

**Type:** RFC
**Status:** Draft
**Systems:** Graphics, UI
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-09-29
**Related:** LLP 0003, LLP 0092, LLP 0093, LLP 0094, LLP 0095, LLP 0157, LLP 0159, LLP 0164

## Summary

This RFC defines Expose's font rendering strategy and the baseline fallback font stack. The goal is iOS-quality text rendering on high-DPI mobile screens. The approach: adopt the Apple rendering philosophy (trust the outline, minimal hinting, grayscale antialiasing) on top of the standard open-source text stack (FreeType + HarfBuzz + Skia), and maintain a curated fallback stack that covers system UI, code, reading, emoji, and internationalization.

The rendering configuration in this RFC remains current. The primary branded font-family direction is now defined in LLP 0092 (Exposure Sans), LLP 0093 (Exposure Mono), LLP 0094 (Exposure Serif), LLP 0095 (Exposure Emoji), and LLP 0159 (Exciting, the display face). The fallback launch stack is upstream Inter / JetBrains Mono / Source Serif 4 / Noto Color Emoji if that program slips or proves too ambitious. (Literata was the fallback serif until 2026-08-12; LLP 0094 retired it when Source Serif 4 became both the interim serif and the Exposure Serif base.)

Exposure Sans is a modified version of Inter, copyright (c) 2016 The Inter Project Authors, used under the SIL Open Font License 1.1. That credit is required wherever the font is named (LLP 0158).

## Motivation

Font rendering is one of the most visible quality signals in an OS. Users can't articulate why iOS "feels nicer," but a large part of it is text. The differences between platforms come down to specific, well-understood technical choices — not fundamental capability gaps.

**iOS** renders beautifully because Apple trusts the type designer's outlines, applies minimal hinting, and targets high-DPI screens exclusively. San Francisco is designed specifically for Apple's rendering pipeline and display hardware.

**Windows** historically prioritized grid-fitting (aggressive hinting that distorts letterforms to snap to pixel boundaries). This made text sharp on 96 dpi CRTs but produces unnatural shapes that look worse, not better, on modern high-DPI displays.

**Android** uses FreeType with auto-hinting, which produces acceptable but unremarkable results. Roboto is a competent system font but lacks the optical size tuning and polish of San Francisco. Inconsistent display hardware means no single configuration is optimal everywhere.

Expose targets high-DPI mobile screens (400+ ppi). This puts us in the same position as iOS: we have enough pixels to trust the outline. We should render accordingly.

## Design

### Text rendering stack

**FreeType + HarfBuzz + Skia.** This is the standard open-source text stack and what Skia already uses internally on non-Apple platforms. No need to build something custom here — the components are mature and proven.

#### Rendering configuration

These settings define Expose's rendering philosophy. They are system-wide defaults, not per-app choices:

1. **Hinting: slight or none.** FreeType's "slight" hinting mode adjusts vertical metrics (so baselines align cleanly) without distorting horizontal features. This is the closest to the iOS approach: letterforms stay faithful to the design. Full/medium hinting should not be used — it distorts glyph shapes to fit the pixel grid, which is unnecessary at mobile display densities and produces the "Windows look."

   **Implemented in the interim CPU rasterizer, 2026-09-26:** below 24 device pixels per em, `pixel_fit.rs` snaps each glyph's baseline, x-height, cap height, ascender, descender and horizontal strokes to whole device rows and interpolates everything else; horizontal positions stay fractional. It is on by default (`EXPOSE_TEXT_FIT=off` disables it), reaches only small text at phone densities, and is the difference between soft and crisp text at 1x and 2x. The specimen harness enables it per job (`"fit": "vertical"`) so historical proofs stay reproducible.

2. **Antialiasing: grayscale only.** No subpixel rendering (no ClearType-style LCD filtering). At 400+ ppi, subpixel rendering is unnecessary — individual subpixels are invisible. Grayscale AA is simpler, has no color fringing artifacts, and works correctly at any display rotation.

3. **Gamma-correct blending.** Alpha blending for text must happen in linear color space, not sRGB. Blending in sRGB (which is what most software does by default) makes thin strokes appear too light on dark backgrounds and too heavy on light backgrounds. This is a common source of the "light text on dark backgrounds looks too thin" complaint on Android. Skia supports linear blending; we need to ensure it's enabled in our rendering path.

4. **Stem darkening.** FreeType supports stem darkening (slightly thickening thin strokes at small sizes) to improve readability. This should be enabled with conservative settings — enough to keep small text readable without making it look bold.

### Interim CPU text shaping

As of 2026-09-12, the LLP 0157 CPU renderer shapes each text run with
Rustybuzz before scan-converting outlines with `ttf-parser` and the existing
grayscale rasterizer. The real-text app path and runtime font harness both
consume the resulting glyph IDs, advances, and x/y offsets. This applies
OpenType kerning and supported substitutions/mark positioning, including
Exciting's precomposed/decomposed Latin accent equivalence. Missing glyphs
retain the app's replacement policy after shaping; specimens retain .notdef
so missing coverage stays visible. The deterministic 5x7 fixture mode is
unchanged.

Rustybuzz is a pure-Rust interim dependency that works with the existing font
parser. Each run guesses its direction and script; this is not paragraph
bidi, script itemization, a font fallback chain, or line breaking. It does
not change the eventual FreeType/HarfBuzz/Skia direction or add hinting.
The app continues to embed Exposure Sans; the harness can load Exciting.
Selecting Exciting at its rationed use sites remains a separate integration.

The same-day quiet-UI pass selects a single Inter-derived variable face;
the subsequent owner choice makes V2 (884,384 bytes) the working product
baseline (LLP 0092 § V2 working baseline), with requested `wght` clamped to 100–900 and
`opsz` set from logical text size in 14–32. The shaper and rasterizer consume
the same variation coordinates. Shaped fractional positions and the layer's
scale/translation are applied to the outline before scan conversion at device
resolution. Glyph allocation is clipped to the visible text rectangle first.
The harness uses the same fractional positioning at its requested pixel size.
This replaces integer-positioned glyph masks and post-raster scaling. It does
not run TrueType hint programs or stem darkening; small text instead gets the
rasterizer's own vertical fitting (§ Rendering configuration, item 1). See
LLP 0092 § Quiet UI comparison.

The harness path also accepts a per-run tracking value in em, applied
cumulatively between shaped glyphs. `display_tracking_em` (0 through 24px,
linear to −0.03 em at 64px, flat above) is Exciting's display rule
(LLP 0159, LLP 0164 § Legibility and identity): the font's spacing is sized
for the 17px floor and display sizes claw the air back. `StyledGlyphBlocks`
carries no tracking today; when Exciting is selected at a use site the
compositor applies this rule through the same function, passing the
**logical** text size (the quantity that also selects Exposure Sans's optical
size), never device pixels: a 17px label must track the same at 1x and 3x.
Harness jobs take an optional `device_scale` for that reason.

The interim text blend remains the existing sRGB coverage blend in
`blend_linear_text_pixel` (the historical name is misleading). This pass does
not implement the eventual linear-light policy described above; comparisons
hold the existing blend fixed.


### Font families

The primary direction for Expose's branded font families now lives in LLP 0092-0095. This section retains the fallback launch stack plus the international coverage strategy:

- **System UI sans:** Exposure Sans (LLP 0092), a modified version of Inter, copyright (c) 2016 The Inter Project Authors, used under the SIL Open Font License 1.1 (LLP 0158); fallback upstream Inter
- **Monospace:** Exposure Mono (LLP 0093); fallback JetBrains Mono
- **Serif:** Exposure Serif (LLP 0094), a modified version of Source Serif 4 (Adobe, SIL Open Font License 1.1) tuned toward Charter's construction, credited per LLP 0158. Source Serif 4 is simultaneously the placeholder and the base — the interim ship is Source Serif with an x-height adjustment, not an unrelated font. Literata is retired as the fallback
- **Display:** Exciting (LLP 0159), for alerts, boot and recovery screens, and other attention moments; no fallback — the system uses Exposure Sans at a heavier weight until Exciting exists
- **Emoji:** Exposure Emoji (LLP 0095); fallback Noto Color Emoji

#### Fallback system UI font: Inter

**Inter** is the fallback system font. It's open source (SIL OFL), designed for screens, and has:
- Full variable font axes (weight 100-900, optical size)
- Excellent Latin, Cyrillic, and Greek coverage
- Tabular and proportional figures
- Active maintenance

Inter is the fallback starting point. LLP 0092 supersedes it as the target UI sans with an Inter-derived custom system font, but upstream Inter remains good enough to ship with and should not block launch.

#### Fallback monospace: JetBrains Mono

The target monospace direction now lives in LLP 0093, but the earlier 9x15-inspired rationale still stands: the default monospace/code font should be a new scalable font inspired by the classic **9x15 X11 bitmap font**. The 9x15 has a distinctive, clean look that's highly readable for code while being visually distinct from the wave of modern monospace fonts (JetBrains Mono, Fira Code, Cascadia, etc.) that all share a similar aesthetic.

The goal is a vector font that captures the proportions and character of 9x15 — its generous spacing, uniform stroke weight, and no-nonsense clarity — while being a proper scalable font with hinting, full Unicode coverage, and variable weight.

This is a medium-term project. In the interim, ship **JetBrains Mono** (SIL OFL) as the fallback monospace font.

#### Interim serif: Source Serif 4

**Literata is retired** (2026-08-12, LLP 0094). It was a good choice under the
old brief, where the target serif was an original four-reference synthesis and
the placeholder therefore had to be something unrelated. Under the revised
brief the target *is* a modified Source Serif 4, so shipping Literata in the
interim would mean shipping a font with no relationship to what replaces it —
a visible discontinuity for no benefit.

**Source Serif 4** (Adobe, SIL OFL 1.1) is now both the interim and the base:
screen-designed, low-to-moderate contrast, modern vertical metrics, real
italics, actively maintained. The interim ship is Source Serif with its
x-height matched to Exposure Sans's 0.527 and full attribution per LLP 0158;
the eventual Exposure Serif is the same font with further tuning toward
Charter's construction. Users see one continuous face that gets quieter, not
two different ones.

**Noto Serif** remains available for broader script coverage.

#### Fallback emoji: Noto Color Emoji

LLP 0095 supersedes Noto Color Emoji as the target emoji direction, but **Noto Color Emoji** (Apache 2.0) remains the fallback launch set. Emoji are a surprisingly important part of how an OS feels — iOS emoji are widely considered the best, and people notice and care about this.

Long-term, commission a custom color emoji set for Expose. This is a significant investment (thousands of glyphs, each essentially a small illustration) but contributes meaningfully to the OS's personality and perceived quality. Apple, Google, Samsung, and Microsoft all maintain their own emoji sets for this reason.

#### CJK: Noto Sans CJK / Noto Serif CJK

**Noto Sans CJK** and **Noto Serif CJK** (SIL OFL) for Chinese, Japanese, and Korean. These are large fonts (~15-20 MB each) but essential for internationalization. The Noto CJK fonts are high quality and cover all CJK unified ideographs in Unicode.

#### Other scripts: Noto family

The **Noto font family** provides coverage for Arabic, Devanagari, Thai, Bengali, and essentially every other script in Unicode. Bundle the most common Noto script fonts and download others on demand.

### Font loading and fallback

The system font stack should be configured so that:

1. Missing glyphs fall back gracefully through the chain (active system Latin font, e.g. Exposure Sans or fallback Inter -> Noto Sans -> Noto Sans CJK -> active emoji font, e.g. Exposure Emoji or fallback Noto Color Emoji -> last-resort glyph)
2. Script-specific fonts are loaded on demand, not all at boot (CJK fonts alone are 30-40 MB)
3. Apps can bundle custom fonts, which take precedence over system fonts when specified
4. The system enforces consistent rendering settings (hinting mode, AA mode) regardless of which font is active — apps should not be able to opt into Windows-style grid-fitted rendering
5. The display face falls back per string, not per glyph: a string is set in Exciting only when Exciting covers every character in it, otherwise the whole string is set in Exposure Sans at a heavier weight (LLP 0159 § Coverage and whole-string fallback). Per-glyph fallback would switch faces mid-word in Vietnamese, Greek or Cyrillic alerts.

   **Implemented 2026-09-29.** A scene's styled text carries a `TextRole`, either `Text` (the default) or `Display`. For a `Display` string, the CPU text renderer shapes the string with the display face nearest the requested weight. It sets the string in that face only if no glyph comes back missing. Shaping first means a decomposed accent counts when it composes to a glyph the face has. Otherwise the whole string is set in Exposure Sans at the requested weight, but never below Semibold (600). Lilt's Semibold and Bold are drawn to Exposure Sans Semibold's and Bold's colour, so a weight number means the same darkness in either face. The product embeds no display face until LLP 0159 selects one, so today every display string renders in Sans Semibold or Bold. The deterministic fixture renderer ignores the role. The code is `FontFaces::run_for` in `product/backend-headless/src/exposure_sans.rs`.

### Font API for apps

Apps should be able to:
- Use the active system font family without bundling it
- Bundle custom fonts (.ttf, .otf, variable fonts)
- Access the full variable font axis (weight, width, optical size) via the style system
- Request specific OpenType features (tabular figures, ligatures, small caps, etc.)

Apps should NOT be able to:
- Override the system's hinting or antialiasing mode
- Access raw FreeType/HarfBuzz APIs directly (these are system internals)

## Alternatives considered

### Roboto as system font

Roboto is Android's system font and is open source. Rejected because: Inter is a better design for UI text (wider apertures, more distinguishable letterforms), and using Roboto would invite direct comparison with Android that we'd prefer to avoid.

### Subpixel rendering

Rejected. Unnecessary at mobile display densities (400+ ppi). Adds complexity (need to know subpixel layout, handle rotation), causes color fringing, and is the wrong trade-off for our target hardware.

### Custom text rendering engine (replacing FreeType)

Rejected for now. FreeType + HarfBuzz is battle-tested and handles the enormous complexity of Unicode text rendering (bidirectional text, complex scripts, ligatures, combining characters). Building a replacement would be a multi-year effort with no clear upside. If specific FreeType limitations become blocking, contributing patches upstream is preferable to forking or replacing it.

### Full hinting for "sharpness"

Rejected. Full hinting distorts letterforms to fit the pixel grid. This was a reasonable trade-off at 96 dpi; it's counterproductive at 400+ ppi. The whole point of high-DPI displays is that you can render the actual designed shapes.

## Implementation plan

### Phase 1: Rendering pipeline (with graphics stack, LLP 0003)

- Configure Skia's text rendering with FreeType slight hinting, grayscale AA, gamma-correct blending, and stem darkening
- Validate rendering quality on target hardware (Nothing Phone, Pixel)
- Compare against iOS and Android rendering of the same fonts at the same sizes

### Phase 2: Ship baseline / fallback font stack

- Bundle Inter (variable, all weights)
- Bundle JetBrains Mono (interim monospace)
- Bundle Source Serif 4 (variable, all weights, roman + italic) — the interim serif and the Exposure Serif base (LLP 0094)
- Bundle Noto Color Emoji
- Bundle Noto Sans CJK + Noto Serif CJK
- Bundle core Noto script fonts (Arabic, Devanagari, Thai, Bengali)
- Implement font fallback chain
- Implement on-demand font loading for additional scripts

### Phase 3: Branded font family (details superseded by LLP 0092-0095)

- Build Exposure Sans (LLP 0092)
- Build Exposure Mono (LLP 0093)
- Build Exposure Serif (LLP 0094)
- Build Exposure Emoji (LLP 0095)

## Open questions

1. **Variable font axis animation.** Should the UI framework support animating variable font axes (e.g., smoothly transitioning weight from 400 to 700)? iOS does this for some system animations and it looks great, but it's not free.

2. **Font size accessibility.** How do we handle system-wide font size scaling (like iOS Dynamic Type)? This affects layout, not just rendering, and needs to be designed into the UI framework from the start.

3. ~~**Emoji rendering engine.** CBDT/CBLC vs COLRv1.~~ **Resolved 2026-08-05.** COLRv1 is the target format for Exposure Emoji — see LLP 0095#format-colrv1. It is what makes a shared paint kit expressible: gradients live in glyph coordinate space and `PaintColrGlyph` lets one painted asset be referenced by every glyph that uses it. The bundled Noto fallback stays CBDT/CBLC; the runtime must handle both. Rasterization cost at 16 px is still to be measured (LLP 0097 Phase 1).

4. **Licensing for custom emoji.** If we commission custom emoji, what license? Open source (like Noto) builds community goodwill and allows third-party use. Proprietary (like Apple's) makes emoji a differentiator. This is a brand/business decision more than a technical one.

5. **9x15-inspired font: how faithful?** Should the custom monospace font be pixel-accurate to 9x15 at its native size, or just capture the general feel and proportions? Pixel accuracy would be a fun design constraint but might limit the font's utility at other sizes.
