# LLP 0006: Fonts and Text Rendering

**Type:** RFC
**Status:** Draft
**Systems:** Graphics, UI
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0003

## Summary

This RFC defines Expose's font rendering strategy and default font stack. The goal is iOS-quality text rendering on high-DPI mobile screens. The approach: adopt the Apple rendering philosophy (trust the outline, minimal hinting, grayscale antialiasing) on top of the standard open-source text stack (FreeType + HarfBuzz + Skia), and ship a curated set of default fonts that cover system UI, code, reading, emoji, and internationalization.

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

2. **Antialiasing: grayscale only.** No subpixel rendering (no ClearType-style LCD filtering). At 400+ ppi, subpixel rendering is unnecessary — individual subpixels are invisible. Grayscale AA is simpler, has no color fringing artifacts, and works correctly at any display rotation.

3. **Gamma-correct blending.** Alpha blending for text must happen in linear color space, not sRGB. Blending in sRGB (which is what most software does by default) makes thin strokes appear too light on dark backgrounds and too heavy on light backgrounds. This is a common source of the "light text on dark backgrounds looks too thin" complaint on Android. Skia supports linear blending; we need to ensure it's enabled in our rendering path.

4. **Stem darkening.** FreeType supports stem darkening (slightly thickening thin strokes at small sizes) to improve readability. This should be enabled with conservative settings — enough to keep small text readable without making it look bold.

### Default font stack

#### System UI font: Inter

**Inter** is the default system font. It's open source (SIL OFL), designed for screens, and has:
- Full variable font axes (weight 100-900, optical size)
- Excellent Latin, Cyrillic, and Greek coverage
- Tabular and proportional figures
- Active maintenance

Inter is the starting point. If Expose reaches meaningful adoption, we should commission a custom system font that serves the same role San Francisco does for iOS — a typeface designed specifically for our rendering pipeline, display targets, and brand identity. But Inter is good enough to ship with and shouldn't block anything.

#### Monospace: custom font inspired by 9x15

The default monospace/code font should be a new scalable font inspired by the classic **9x15 X11 bitmap font**. The 9x15 has a distinctive, clean look that's highly readable for code while being visually distinct from the wave of modern monospace fonts (JetBrains Mono, Fira Code, Cascadia, etc.) that all share a similar aesthetic.

The goal is a vector font that captures the proportions and character of 9x15 — its generous spacing, uniform stroke weight, and no-nonsense clarity — while being a proper scalable font with hinting, full Unicode coverage, and variable weight.

This is a medium-term project. In the interim, ship **JetBrains Mono** (SIL OFL) as the default monospace font.

#### Serif: Literata

**Literata** is the default serif font. It was designed by TypeTogether specifically for Google Play Books — reading on mobile screens is its primary use case. It has:
- Variable font axes (weight, optical size)
- Excellent readability at body text sizes on mobile displays
- Good language coverage

Literata is a strong choice because it was literally designed for the exact use case we care about: reading long-form text on a phone screen. **Noto Serif** is available as a fallback and provides broader script coverage.

#### Emoji: Noto Color Emoji (initially), custom set (long-term)

Ship with **Noto Color Emoji** (Apache 2.0) initially. Emoji are a surprisingly important part of how an OS feels — iOS emoji are widely considered the best, and people notice and care about this.

Long-term, commission a custom color emoji set for Expose. This is a significant investment (thousands of glyphs, each essentially a small illustration) but contributes meaningfully to the OS's personality and perceived quality. Apple, Google, Samsung, and Microsoft all maintain their own emoji sets for this reason.

#### CJK: Noto Sans CJK / Noto Serif CJK

**Noto Sans CJK** and **Noto Serif CJK** (SIL OFL) for Chinese, Japanese, and Korean. These are large fonts (~15-20 MB each) but essential for internationalization. The Noto CJK fonts are high quality and cover all CJK unified ideographs in Unicode.

#### Other scripts: Noto family

The **Noto font family** provides coverage for Arabic, Devanagari, Thai, Bengali, and essentially every other script in Unicode. Bundle the most common Noto script fonts and download others on demand.

### Font loading and fallback

The system font stack should be configured so that:

1. Missing glyphs fall back gracefully through the chain (Inter -> Noto Sans -> Noto Sans CJK -> Noto Color Emoji -> last-resort glyph)
2. Script-specific fonts are loaded on demand, not all at boot (CJK fonts alone are 30-40 MB)
3. Apps can bundle custom fonts, which take precedence over system fonts when specified
4. The system enforces consistent rendering settings (hinting mode, AA mode) regardless of which font is active — apps should not be able to opt into Windows-style grid-fitted rendering

### Font API for apps

Apps should be able to:
- Use the system font (Inter / future custom) without bundling it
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

### Phase 2: Ship default font stack

- Bundle Inter (variable, all weights)
- Bundle JetBrains Mono (interim monospace)
- Bundle Literata (variable, all weights)
- Bundle Noto Color Emoji
- Bundle Noto Sans CJK + Noto Serif CJK
- Bundle core Noto script fonts (Arabic, Devanagari, Thai, Bengali)
- Implement font fallback chain
- Implement on-demand font loading for additional scripts

### Phase 3: Custom fonts (if Expose gains traction)

- Commission custom system font (inspired by Inter, designed for our rendering pipeline)
- Develop custom monospace font inspired by 9x15
- Commission custom color emoji set

## Open questions

1. **Variable font axis animation.** Should the UI framework support animating variable font axes (e.g., smoothly transitioning weight from 400 to 700)? iOS does this for some system animations and it looks great, but it's not free.

2. **Font size accessibility.** How do we handle system-wide font size scaling (like iOS Dynamic Type)? This affects layout, not just rendering, and needs to be designed into the UI framework from the start.

3. **Emoji rendering engine.** Noto Color Emoji uses CBDT/CBLC format (bitmap) at multiple sizes. Should we support COLRv1 (vector color fonts) as well? COLRv1 is more future-proof and scales better, but has less tooling support.

4. **Licensing for custom emoji.** If we commission custom emoji, what license? Open source (like Noto) builds community goodwill and allows third-party use. Proprietary (like Apple's) makes emoji a differentiator. This is a brand/business decision more than a technical one.

5. **9x15-inspired font: how faithful?** Should the custom monospace font be pixel-accurate to 9x15 at its native size, or just capture the general feel and proportions? Pixel accuracy would be a fun design constraint but might limit the font's utility at other sizes.
