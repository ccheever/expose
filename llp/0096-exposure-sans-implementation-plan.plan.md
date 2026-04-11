# LLP 0096: Exposure Sans Implementation Plan

**Type:** Plan
**Status:** Draft
**Systems:** Typography, Build Tooling
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-04-10
**Related:** LLP 0092, LLP 0006

## Summary

This document is the step-by-step implementation plan for building Exposure Sans as defined in LLP 0092. It covers environment setup, the concrete work for each phase, build pipeline, testing methodology, integration with the compositor, and the variable font decision. The goal is to make each step actionable enough that you can sit down and execute.

## Prerequisites

### Acquire Inter source files

Inter's source is on GitHub at `rsms/inter`. Clone it:

```bash
git clone https://github.com/rsms/inter.git vendor/inter
```

Inter's source files are in Glyphs 3 format (`.glyphspackage`), with older UFO sources also available. The Glyphs package format is the canonical source — it contains all masters, instances, and OpenType features in a structured directory.

Key source locations in the Inter repo:
- `src/Inter-Roman.glyphspackage/` — non-italic source (Glyphs 3 package format)
- `src/Inter-Italic.glyphspackage/` — italic source (Glyphs 3 package format)
- `build/` — build scripts and configuration
- `docs/` — specimen and documentation
- `fonts/` — pre-built binaries (useful for comparison but we won't use these directly)

The upstream repo used to document a single `Inter.glyphspackage`, but the current source tree is split into Roman and Italic packages. Any implementation should follow the actual upstream layout rather than assuming the older single-package path.

### Python font toolchain

Set up a dedicated Python environment for font work:

```bash
python3 -m venv .venv/fonts
source .venv/fonts/bin/activate
pip install fonttools[woff,lxml,ufo,unicode] fontmake glyphsLib ufoLib2 \
            fontbakery ttfautohint-py beziers defcon ufo2ft
```

Package purposes:
- **fonttools** — read/write/modify font binaries (TTF, OTF, WOFF2). The core library. Its `ttLib.TTFont` class is how you open and manipulate compiled fonts.
- **fontmake** — builds fonts from source (Glyphs or UFO format) into TTF/OTF/variable font binaries. This is what Inter's own build process uses.
- **glyphsLib** — converts between Glyphs format and UFO format. Needed because many fonttools operations work on UFO.
- **ufoLib2** / **defcon** — read/write UFO font sources. UFO (Unified Font Object) is an open XML-based source format that most Python font tools operate on natively.
- **ufo2ft** — compiles UFO sources into OpenType binaries. Used internally by fontmake.
- **fontbakery** — automated font QA checks (vertical metric consistency, naming conventions, glyph coverage, etc.). Run it after every build.
- **ttfautohint-py** — auto-hinting for TrueType outlines. Despite LLP 0006's "slight hinting" philosophy, auto-hinting still helps with baseline alignment.
- **beziers** — Bezier curve manipulation utilities. Useful for programmatic glyph modifications in Phase 3-4.

### Verify the build pipeline before modifying anything

Before making any changes, verify you can build Inter from source and get a binary that matches (or closely matches) the official release:

```bash
cd vendor/inter
# Inter uses its own build system
python3 build.py
```

If Inter's build system has issues, use fontmake directly:

```bash
# Convert Glyphs source to UFO
glyphs2ufo src/Inter.glyphspackage --output-dir build/ufo

# Build variable TTF from UFO designspace
fontmake -m build/ufo/Inter.designspace -o variable --output-dir build/out
```

Compare the output against Inter's official release binaries using fontbakery and visual comparison at target sizes. Don't proceed until you can reproduce a clean build.

### Set up a working copy

Copy Inter's source into our project tree so we can modify it independently:

```bash
mkdir -p fonts/exposure-sans/src
cp -r vendor/inter/src/Inter-Roman.glyphspackage fonts/exposure-sans/src/ExposureSans-Roman.glyphspackage
cp -r vendor/inter/src/Inter-Italic.glyphspackage fonts/exposure-sans/src/ExposureSans-Italic.glyphspackage
```

Rename inside the source files — the font family name, menu name, and postscript name all need to change from "Inter" to "Exposure Sans" per OFL requirements. This is metadata, not glyph data:

```python
# scripts/fonts/rename_family.py
from glyphsLib import GSFont

font = GSFont("fonts/exposure-sans/src/ExposureSans-Roman.glyphspackage")
font.familyName = "Exposure Sans"
# Update each instance's name
for instance in font.instances:
    instance.familyName = "Exposure Sans"
    # Preserve style name (Regular, Bold, etc.)
font.save("fonts/exposure-sans/src/ExposureSans-Roman.glyphspackage")
```

Repeat the same rename step for the italic package. Build the renamed fonts and verify they install and display correctly with the new name.

## Phase 1: Metric alignment and grid tuning

This is the highest-leverage phase. A font whose metrics align with the UI grid looks intentional; one that doesn't looks borrowed.

### Step 1.1: Define target vertical metrics

The compositor's layout grid (defined elsewhere in the system architecture) determines what values we need. The key vertical metrics in a font are:

| Metric | What it controls | Where it lives in the font |
|---|---|---|
| **Units per em (UPM)** | The coordinate system scale. Inter uses 2048. | `head` table |
| **Ascender** | Top of tallest glyph (d, l, h). Affects line height. | `OS/2.sTypoAscender`, `hhea.ascent` |
| **Descender** | Bottom of deepest glyph (p, g, y). Affects line height. | `OS/2.sTypoDescender`, `hhea.descent` |
| **Line gap** | Extra space between lines beyond ascender+descender. | `OS/2.sTypoLineGap`, `hhea.lineGap` |
| **x-height** | Top of lowercase letters (x, z, n). Affects perceived size. | `OS/2.sxHeight` |
| **Cap height** | Top of uppercase letters (H, E, T). | `OS/2.sCapHeight` |
| **Win ascent/descent** | Windows-specific clipping box. Must enclose all glyphs. | `OS/2.usWinAscent`, `OS/2.usWinDescent` |

Inter's current values (at 2048 UPM):
- Ascender: 2048
- Descender: -512
- Line gap: 0
- x-height: 1118
- Cap height: 1490

**Action:** Before modifying anything, define the target values. This requires input from:
1. The compositor's layout grid spacing (what multiple should line heights snap to?)
2. The status bar height and standard UI element sizes
3. Nico's design system specs if available

Write a short script that, given a target grid module (e.g., 4px or 8px), computes what ascender/descender/line-gap values produce line heights that are exact multiples of that module at each standard text size:

```python
# scripts/fonts/compute_metrics.py
"""
Given a grid module and target text sizes, compute vertical metrics
that produce grid-aligned line heights.
"""

def line_height(font_size_pt, ascender, descender, line_gap, upm):
    """Line height in points for a given font size."""
    return font_size_pt * (ascender - descender + line_gap) / upm

def find_metrics(target_sizes, grid_module, upm=2048):
    """Search for ascender/descender/line_gap values that produce
    line heights that are multiples of grid_module at all target sizes."""
    # ... search logic
    pass

# Standard UI text sizes from LLP 0092
target_sizes = [12, 14, 16, 20, 24, 32]
grid_module = 4  # pixels — adjust based on compositor grid
```

The output of this step is a concrete set of metric values. Everything else in Phase 1 depends on these numbers.

### Step 1.2: Modify vertical metrics

Once target values are defined, apply them to the font source:

```python
# scripts/fonts/set_metrics.py
from fontTools.ttLib import TTFont

font = TTFont("build/ExposureSans-Regular.ttf")

# Set OS/2 metrics
font["OS/2"].sTypoAscender = TARGET_ASCENDER
font["OS/2"].sTypoDescender = TARGET_DESCENDER
font["OS/2"].sTypoLineGap = TARGET_LINE_GAP
font["OS/2"].sxHeight = TARGET_X_HEIGHT
font["OS/2"].sCapHeight = TARGET_CAP_HEIGHT

# Set hhea metrics to match
font["hhea"].ascent = TARGET_ASCENDER
font["hhea"].descent = TARGET_DESCENDER
font["hhea"].lineGap = TARGET_LINE_GAP

# Win metrics must enclose all glyphs — compute from actual bounds
font["OS/2"].usWinAscent = TARGET_WIN_ASCENT
font["OS/2"].usWinDescent = abs(TARGET_WIN_DESCENT)

# Set fsSelection bit 7 (USE_TYPO_METRICS) so apps use OS/2 typo metrics
font["OS/2"].fsSelection |= (1 << 7)

font.save("build/ExposureSans-Regular.ttf")
```

**Important:** Changing vertical metrics without scaling glyph outlines means the glyphs stay the same shape but their positioning relative to the line box changes. If the x-height target differs from Inter's, you may need to scale all outlines proportionally. Scaling outlines is a bigger change — it affects sidebearings, kerning, and every glyph in the font:

```python
# Only if x-height needs to change
scale_factor = TARGET_X_HEIGHT / INTER_X_HEIGHT
# Scale all glyph outlines, sidebearings, and kerning by scale_factor
```

Prefer adjusting ascender/descender/line-gap (positioning) over scaling glyphs (reshaping) when possible. Glyph scaling is a Phase 1.5 decision — only do it if the x-height mismatch with Exposure Serif's target (LLP 0094 constraint #1) requires it.

### Step 1.3: Validate alignment at target sizes

Build the modified font and render test strings at each target size against the layout grid:

```python
# scripts/fonts/validate_grid_alignment.py
"""
Render sample text at target sizes using FreeType and overlay
the compositor's grid to verify alignment.
"""
import freetype  # pip install freetype-py
from PIL import Image, ImageDraw

def render_at_size(font_path, text, size_pt, dpi=440):
    """Render text at a given size and return a PIL image."""
    face = freetype.Face(font_path)
    face.set_char_size(int(size_pt * 64), 0, dpi, dpi)
    # ... render each glyph and composite
    pass

def overlay_grid(image, grid_module_px):
    """Draw horizontal grid lines over the rendered text."""
    draw = ImageDraw.Draw(image)
    for y in range(0, image.height, grid_module_px):
        draw.line([(0, y), (image.width, y)], fill=(255, 0, 0, 80))
    return image

# Render at each target size
for size in [12, 14, 16, 20, 24, 32]:
    img = render_at_size("build/ExposureSans-Regular.ttf",
                         "Expose Settings 10:42 AM", size, dpi=440)
    img = overlay_grid(img, grid_module_px=4)
    img.save(f"tests/fonts/grid_alignment_{size}pt.png")
```

**What to look for:**
- Baselines should land on grid lines at every target size
- x-height (top of lowercase) should be at or near a grid line
- Cap height should be at or near a grid line
- Ascenders and descenders should not be clipped

If alignment is off, iterate on the metric values in Step 1.1. This is a manual tuning loop — there may not be a single set of values that perfectly aligns at all sizes, so prioritize the most common sizes (14, 16 pt for body text, 12 pt for captions, 20-24 pt for titles).

### Step 1.4: Validate across all weights

Inter has 9 weights (Thin through Black). The metric changes must apply uniformly across all weights. Vertical metrics should be identical across all weights — this is standard practice and Inter already does it.

Build all 9 weights and verify:
- Same line height at every weight
- No vertical shifting when switching weights (e.g., bold text shouldn't jump up or down relative to regular)
- Grid alignment holds at all weights

## Phase 2: Tabular figure and number refinement

### Step 2.1: Analyze Inter's current tabular figures

Inter already has tabular figures (accessed via the OpenType `tnum` feature). Examine how they work:

```python
# scripts/fonts/analyze_tnum.py
from fontTools.ttLib import TTFont

font = TTFont("build/ExposureSans-Regular.ttf")

# Get advance widths for all digits
hmtx = font["hmtx"]
for digit in "0123456789":
    glyph_name = f"uni{ord(digit):04X}"  # or the actual glyph name
    width, lsb = hmtx[glyph_name]
    print(f"{digit}: width={width}, lsb={lsb}")

# Check tnum feature — are there alternate glyphs with different metrics?
gsub = font["GSUB"]
# ... parse feature lookups for 'tnum'
```

**Key questions to answer:**
1. What is the tabular width? (All tabular digits share one advance width.)
2. Are the tabular digits separate glyphs (substitution) or the same glyphs with different advance widths (positioning)?
3. How do colon `:` and period `.` behave in tabular mode?

### Step 2.2: Define target tabular width

The tabular width must be wide enough for the widest digit (usually `0` or `4`) with comfortable sidebearings, but not so wide that numbers look spaced-out.

Test in the specific UI contexts that matter:
- **Status bar clock:** `10:42 AM` — digits must not shift position when values change
- **Timer:** `09:59` -> `10:00` — the transition from 1-digit to 2-digit hours must not cause layout shift
- **Notification badges:** `99+` — must fit in a circle/pill
- **Data tables:** columns of numbers must align vertically

```python
# scripts/fonts/test_tabular_contexts.py
"""
Render clock, timer, and table strings with tabular figures
and verify no layout shift between value changes.
"""

test_pairs = [
    ("9:59 AM", "10:00 AM"),
    ("11:11", "00:00"),
    ("99", "100"),
    ("$1,234.56", "$9,876.54"),
]

for before, after in test_pairs:
    img_before = render_tabular(font_path, before, size=14)
    img_after = render_tabular(font_path, after, size=14)
    # Overlay and diff — any pixel shift is a failure
```

### Step 2.3: Adjust tabular figure metrics

If Inter's tabular figures aren't ideal for our UI contexts, adjust:

```python
# scripts/fonts/adjust_tnum.py
from fontTools.ttLib import TTFont

font = TTFont("build/ExposureSans-Regular.ttf")
hmtx = font["hmtx"]

TARGET_TABULAR_WIDTH = ...  # determined from Step 2.2

for digit in "0123456789":
    glyph_name = get_tabular_glyph_name(font, digit)
    old_width, lsb = hmtx[glyph_name]
    # Center the glyph in the new width
    glyph_actual_width = old_width - lsb - rsb  # compute from glyph bounds
    new_lsb = (TARGET_TABULAR_WIDTH - glyph_actual_width) // 2
    hmtx[glyph_name] = (TARGET_TABULAR_WIDTH, new_lsb)

# Also adjust colon and period for clock/timer contexts
for char in ":.":
    glyph_name = get_tabular_glyph_name(font, char)
    # ... center in appropriate width
```

### Step 2.4: Colon and decimal point for clock/timer

The colon in clock displays (`10:42`) has specific requirements:
- It should be vertically centered between digits (not sitting on the baseline like a text colon)
- Its width should allow clean alignment in time strings
- If the system clock uses a blinking colon animation, the colon glyph needs to be centered in its advance width

Check if Inter has a `colonmonospace` or similar alternate glyph. If not, consider adding one as a stylistic alternate or modifying the colon used in tabular mode.

## Phase 3: Small-size legibility

### Step 3.1: Identify problematic glyphs

Render all lowercase glyphs at 9, 10, 11, 12, and 13 pt using FreeType at target device DPI (440 ppi for Nothing Phone, ~530 ppi for Pixel 10 Pro XL) and flag glyphs where:
- Counters (enclosed spaces in a, e, g, etc.) fill in or become ambiguous
- Apertures (openings in c, e, s) close up too much
- Similar glyphs become hard to distinguish (Il1, 0O, rn/m)

```python
# scripts/fonts/legibility_audit.py
"""
Render every glyph at small sizes and compute metrics that
correlate with legibility issues.
"""

PROBLEM_GLYPHS = []

for glyph in lowercase_glyphs:
    for size in [9, 10, 11, 12, 13]:
        bitmap = render_glyph(font_path, glyph, size, dpi=440)
        counter_area = measure_counter_area(bitmap)
        aperture_width = measure_aperture(bitmap)

        if counter_area < THRESHOLD_COUNTER:
            PROBLEM_GLYPHS.append((glyph, size, "counter_closing"))
        if aperture_width < THRESHOLD_APERTURE:
            PROBLEM_GLYPHS.append((glyph, size, "aperture_narrow"))
```

Inter is already quite good at small sizes, so the set of problematic glyphs may be small. Focus on:
- **c** — aperture can close, making it look like an o
- **e** — counter and aperture both at risk
- **s** — curves can blur together
- **a** — counter can fill, especially in bold weights
- **g** — double-story form has small counters

### Step 3.2: Modify letterforms for small sizes

Two approaches, in order of preference:

**Approach A: OpenType `size`-conditional alternates (preferred)**

Create alternate glyph outlines for small sizes and use OpenType's `size` feature or `rvrn` (required variation alternates) to swap them in automatically below a threshold size. This means the Display/Text distinction is built into a single font file rather than requiring separate cuts.

```python
# In the Glyphs/UFO source:
# 1. Duplicate the problematic glyphs (e.g., create "a.text" alternates)
# 2. Modify the alternates: widen apertures, open counters
# 3. Add a GSUB lookup that substitutes default -> alternate below size threshold
```

**Approach B: Separate Exposure Sans Text cut**

Build a separate font binary optimized for small sizes. Simpler to implement but doubles the number of files and requires the compositor to switch fonts based on size.

For Phase 3, start with Approach A unless it proves technically infeasible. Reserve Approach B for Phase 5 (optical sizing) where the differences between Display and Text are larger.

### Step 3.3: Modify specific glyph outlines

For each identified glyph, the modifications are:

**Widening apertures:**
- Move the terminal (endpoint) of open curves outward
- This is a control-point adjustment — move the last few Bezier control points to open the curve

**Opening counters:**
- Thin the strokes around the enclosed space (reduce stroke weight locally)
- Or move the inner contour outward slightly to increase the enclosed area
- Be careful: changing stroke weight locally can create inconsistency

**Increasing differentiation:**
- Make the tail of `l` or `1` more distinctive
- Ensure `I` (capital i) has clear serifs or terminals
- Widen the `r` to distinguish from the left half of `n`

```python
# scripts/fonts/modify_glyph.py
"""
Programmatic glyph modification using fontTools + beziers.
"""
from fontTools.pens.pointPen import PointToSegmentPen
from fontTools.pens.t2Pen import T2Pen
from beziers.path import BezierPath

def widen_aperture(glyph, terminal_index, offset_x, offset_y):
    """Move a terminal point to widen an aperture."""
    # Load glyph outline as BezierPath
    paths = BezierPath.fromFonttoolsGlyph(font, glyph_name)
    # Identify the terminal segment
    # Move the endpoint and adjust surrounding control points
    # Write back to the glyph
    pass
```

**Important:** Every modification must be validated at the target sizes. A change that helps at 10pt but hurts at 16pt is a regression.

### Step 3.4: A/B test against unmodified Inter

Render side-by-side comparisons of modified Exposure Sans vs. unmodified Inter at each target size. The test should include:
- Individual glyph comparisons (zoomed in)
- Full words and sentences at actual size
- Both light-on-dark and dark-on-light (rendering differs)
- On actual target hardware if possible (FreeType rendering on Nothing Phone / Pixel)

Create a test specimen document:

```
The quick brown fox jumps over the lazy dog.
Pack my box with five dozen liquor jugs.
0123456789 — Clock: 10:42 AM
Settings | Notifications | Battery: 87%
aecsg aecsg aecsg (focus: problem glyphs)
```

## Phase 4: Warmth and personality

### Step 4.1: Identify target curves

This phase is taste-sensitive and requires collaboration with Nico. Before modifying anything, prepare a reference document showing:

1. **Inter's current shapes** for key glyphs — magnified outlines showing curve construction
2. **San Francisco's shapes** for the same glyphs — for comparison (Inter is more geometric; SF is more humanist)
3. **Source Sans Pro's shapes** — another reference for humanist warmth within a geometric framework

Key glyphs to examine:
- **o** — is it a perfect circle/oval, or does it have subtle asymmetry?
- **n, u** — are the joins (where the stroke meets the stem) sharp/mechanical, or do they have a slight flare?
- **a** — single-story vs double-story, bowl shape
- **g** — ear shape, link curve
- **e** — crossbar angle, terminal shape
- **s** — spine curve, how the weight distributes

### Step 4.2: Define specific modifications

After design review with Nico, document exactly which curves to adjust and by how much. Each modification should be:
- Described verbally ("soften the join on n/m/h by adding a 2-unit fillet")
- Quantified with control point deltas
- Illustrated with before/after overlays

### Step 4.3: Apply modifications conservatively

The key risk in Phase 4 is making things worse. Mitigations:
- Make one category of change at a time (e.g., all joins, then all terminals)
- Build and review after each category
- Keep changes small — 5-10 font units of control point movement, not 50
- Compare at multiple sizes after each change
- Be prepared to revert — not every "improvement" survives rendering at 14px

### Step 4.4: Cross-weight consistency

Any curve modification must be applied consistently across all 9 weights. In a variable font, this means modifying the corresponding control points in all masters and verifying that interpolation still produces smooth results at intermediate weights.

This is one reason to do Phase 4 work in the Glyphs/UFO source (masters) rather than in compiled binaries — changes to masters propagate through interpolation automatically.

## Phase 5: Optical sizing (Display vs. Text)

This is the most ambitious phase and may be deferred past v1. Include it here for completeness.

### Step 5.1: Define the optical size axis

An optical size axis (`opsz` in OpenType) continuously adjusts letterforms based on the rendered size. At the implementation level, this requires:

- A "Display" master (optimized for ~24pt+): tighter spacing, sharper details, higher stroke contrast, more refined joins
- A "Text" master (optimized for ~10-16pt): wider spacing, simpler details, lower stroke contrast, wider apertures — essentially the Phase 3 modifications taken further
- The variable font interpolates between these masters based on the `opsz` axis value

### Step 5.2: Create the Display master

Starting from the Regular weight master, create a Display variant:

1. Reduce sidebearings (tighter default spacing for headlines)
2. Tighten default tracking
3. Increase stroke contrast (thinner thins, thicker thicks)
4. Sharpen joins and terminals
5. Add fine details that would disappear at small sizes (ink traps, subtle serifs)

This is essentially designing a second font and is a multi-week effort per weight.

### Step 5.3: Register the opsz axis

Add the optical size axis to the designspace so the variable font can interpolate between Text and Display:

```python
# In the designspace definition:
# - Text master at opsz=10
# - Regular master at opsz=14 (or wherever the "default" sits)
# - Display master at opsz=24
# Intermediate sizes are interpolated
```

### Step 5.4: Compositor integration

The compositor needs to set the `opsz` axis value based on the rendered size. This should happen automatically (the CSS spec calls this "auto" optical sizing) so that apps get the right cut without explicit requests:

```
// In the compositor's text rendering path:
// @ref LLP 0092#optical-sizing — auto-select optical size
float opsz = clamp(rendered_size_pt, 10.0, 24.0);
set_font_variation("opsz", opsz);
```

## Build pipeline

### Build script

Create a single build script that produces all outputs from source:

```bash
# scripts/fonts/build_exposure_sans.sh

#!/bin/bash
set -euo pipefail

SRC="fonts/exposure-sans/src/ExposureSans.glyphspackage"
OUT="fonts/exposure-sans/build"

mkdir -p "$OUT"

echo "=== Building Exposure Sans ==="

# Step 1: Convert Glyphs source to UFO designspace
echo "Converting source..."
glyphs2ufo "$SRC" --output-dir "$OUT/ufo"

# Step 2: Build variable TTF
echo "Building variable font..."
fontmake -m "$OUT/ufo/ExposureSans.designspace" \
    -o variable \
    --output-path "$OUT/ExposureSans[wght].ttf"

# Step 3: Build variable OTF (CFF2)
echo "Building variable OTF..."
fontmake -m "$OUT/ufo/ExposureSans.designspace" \
    -o variable-cff2 \
    --output-path "$OUT/ExposureSans[wght].otf"

# Step 4: Build static instances (all 9 weights)
echo "Building static instances..."
fontmake -m "$OUT/ufo/ExposureSans.designspace" \
    -o ttf \
    --output-dir "$OUT/static/ttf"
fontmake -m "$OUT/ufo/ExposureSans.designspace" \
    -o otf \
    --output-dir "$OUT/static/otf"

# Step 5: Auto-hint TTF static instances
echo "Hinting..."
for ttf in "$OUT"/static/ttf/*.ttf; do
    ttfautohint --stem-width-mode=nnn --increase-x-height=0 "$ttf" "$ttf.hinted"
    mv "$ttf.hinted" "$ttf"
done

# Step 6: Run fontbakery checks
echo "Validating..."
fontbakery check-universal "$OUT/ExposureSans[wght].ttf" \
    --checkrunner fontbakery.checkrunner \
    -x com.google.fonts/check/file_size \
    --loglevel WARN \
    2>&1 | tee "$OUT/fontbakery-report.txt"

echo "=== Build complete ==="
echo "Variable TTF: $OUT/ExposureSans[wght].ttf"
echo "Static TTFs:  $OUT/static/ttf/"
```

### Hinting strategy

Per LLP 0006, Expose uses FreeType with "slight" hinting. For the font binary:

- **Variable font:** Do NOT apply ttfautohint to the variable font. Variable fonts with manual hints are complex and often break. Rely on FreeType's auto-hinter at runtime with slight mode.
- **Static instances:** Apply ttfautohint with conservative settings. The `--stem-width-mode=nnn` flag disables stem width quantization (which would fight with slight hinting). The `--increase-x-height=0` flag prevents ttfautohint from modifying glyph outlines.

### CI validation

Add font builds to CI so regressions are caught early:

```yaml
# In CI config (e.g., GitHub Actions)
font-build:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-python@v5
      with:
        python-version: '3.12'
    - run: pip install fonttools fontmake glyphsLib fontbakery ttfautohint-py
    - run: bash scripts/fonts/build_exposure_sans.sh
    - run: python scripts/fonts/validate_grid_alignment.py
    - run: python scripts/fonts/test_tabular_contexts.py
    # Archive build artifacts
    - uses: actions/upload-artifact@v4
      with:
        name: exposure-sans
        path: fonts/exposure-sans/build/
```

## Variable font vs. static instances decision

LLP 0092 flagged this as an open question. Recommendation: **ship the variable font as primary, with static instances available as fallback.**

Reasons for variable:
- **Smaller total file size.** One variable font file (~500KB) vs. 9 static weight instances (~200KB each = ~1.8MB total).
- **Continuous weight axis.** The compositor can request any weight (e.g., 450 for "slightly bolder than regular") rather than being limited to predefined stops. This enables smooth weight transitions in animations.
- **Optical sizing (Phase 5)** requires a variable font to interpolate along the `opsz` axis.
- **Inter already ships as variable.** The source is designed for it; fighting against this adds complexity.

Risk to test:
- **FreeType rendering quality.** Verify that FreeType renders the variable font identically to static instances at the predefined weight stops. If there are rendering differences, investigate whether they're visible at target DPIs.

Test this during Phase 1 by building both and comparing output.

## Integration with Expose

### File placement

```
system/fonts/
  ExposureSans[wght].ttf          # variable font, primary
  ExposureSans-Regular.ttf         # static fallback for weight 400
  ExposureSans-Bold.ttf            # static fallback for weight 700
  # ... other static instances as needed
```

### Compositor integration

The compositor (LLP 0003 area) needs to:
1. Load Exposure Sans as the default system UI font
2. Set the font fallback chain: Exposure Sans -> Inter -> Noto Sans -> Noto Sans CJK -> Exposure Emoji/Noto Color Emoji
3. Apply the weight axis value from the UI framework's requested font weight
4. Apply the opsz axis value (Phase 5) automatically based on rendered size
5. Enforce rendering settings (slight hinting, grayscale AA) regardless of the font

### App access

Apps that use the system font (via `fontFamily: "system"` or equivalent) should automatically get Exposure Sans. No code changes needed for apps — this is a system-level font swap.

## Testing strategy

### Automated tests

1. **Build verification:** Font builds without errors from source.
2. **Metric validation:** Vertical metrics match target values. Line heights are grid-aligned at target sizes.
3. **Tabular figure validation:** No layout shift when digit values change in clock/timer contexts.
4. **fontbakery checks:** No FAIL-level issues in the fontbakery universal profile.
5. **Glyph coverage:** All glyphs present in Inter are present in Exposure Sans.
6. **Name table validation:** Family name is "Exposure Sans", no references to "Inter" remain in naming tables.

### Visual/manual tests

1. **Grid alignment:** Rendered text overlaid on compositor grid at 12, 14, 16, 20, 24, 32 pt.
2. **Weight ramp:** All 9 weights displayed side by side to verify smooth visual progression.
3. **Tabular figures in UI:** Clock, timer, notification badges, data tables with changing values.
4. **Small size legibility (Phase 3):** Side-by-side with Inter at 9-13 pt, both light-on-dark and dark-on-light.
5. **Cross-font pairing:** Exposure Sans alongside Exposure Serif (or placeholder serif) to verify x-height and color match.
6. **On-device rendering:** Must be tested on actual Nothing Phone and Pixel hardware, not just desktop simulators. FreeType rendering is device-specific.

### Comparison specimens

Create standard test specimens that can be used throughout development:

```
fonts/exposure-sans/specimens/
  system-ui.txt        # Settings screens, menus, labels
  clock-status.txt     # Status bar, clock, battery, signal
  notifications.txt    # Notification content at various lengths
  long-form.txt        # Body text paragraphs for reading contexts
  data-table.txt       # Columns of numbers, dates, currencies
  all-weights.txt      # Same string at all 9 weights
  i18n-basic.txt       # Latin + Cyrillic + Greek coverage test
```

## Execution sequence and dependencies

```
Phase 1 (Metrics)
  1.1 Define target metrics         ← needs: compositor grid spec
  1.2 Modify vertical metrics       ← needs: 1.1
  1.3 Validate grid alignment       ← needs: 1.2, build pipeline
  1.4 Validate across weights       ← needs: 1.3

Phase 2 (Tabular figures)           ← can start in parallel with Phase 1
  2.1 Analyze current tnum          ← needs: build pipeline
  2.2 Define target tabular width   ← needs: 2.1, status bar spec
  2.3 Adjust tabular metrics        ← needs: 2.2
  2.4 Clock/timer colon             ← needs: 2.3

Phase 3 (Small-size legibility)     ← needs: Phase 1 complete
  3.1 Identify problematic glyphs   ← needs: Phase 1 font build
  3.2 Modify letterforms            ← needs: 3.1
  3.3 Modify glyph outlines         ← needs: 3.2 (design decision)
  3.4 A/B test                      ← needs: 3.3

Phase 4 (Warmth)                    ← needs: Phase 1 complete, Nico
  4.1 Identify target curves        ← needs: design review with Nico
  4.2 Define modifications          ← needs: 4.1
  4.3 Apply modifications           ← needs: 4.2
  4.4 Cross-weight consistency      ← needs: 4.3

Phase 5 (Optical sizing)            ← needs: Phase 3+4 complete
  5.1 Define opsz axis              ← needs: Phase 3 Text modifications
  5.2 Create Display master         ← needs: 5.1, design work
  5.3 Register axis                 ← needs: 5.2
  5.4 Compositor integration        ← needs: 5.3
```

**Critical path:** Compositor grid spec -> Phase 1.1 -> 1.2 -> 1.3 -> Phase 3 -> Phase 5.

**Parallel work:** Phase 2 can run alongside Phase 1. Build pipeline setup can run before any phase. Phase 4 is blocked on Nico's availability but not on Phase 2 or 3.

## What "done" looks like for v1 launch

The minimum viable Exposure Sans for v1 is **Phase 1 + Phase 2 complete, with the build pipeline working.** This gives us a font that:
- Has its own name (not shipping someone else's font)
- Aligns to our layout grid (feels intentional)
- Has tuned tabular figures for the status bar and clock (the most visible numbers in the OS)

Phase 3-5 are "better" but not "blocking." If Phase 1+2 are done and Phase 3+ slips, ship Phase 1+2. If Phase 1+2 aren't done, ship upstream Inter as the fallback — it's still a good font.
