# LLP 0121: Exposure Mono Implementation Plan

**Type:** Plan
**Status:** Draft
**Systems:** Typography, Terminal, Developer Tools, Build Tooling, Rendering
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-04-10
**Related:** LLP 0006, LLP 0016, LLP 0090, LLP 0093, LLP 0094

## Summary

This document is the practical execution plan for building **Exposure Mono**, the Expose system monospace font defined in LLP 0093. The font is a new outline design inspired by the character, proportions, and bitmap-era clarity of X11's **9x15**. This is not a "rename an existing font" project and it is not a "trace the bitmap" project. It is original type design work with terminal-specific engineering constraints.

The plan is intentionally static-first and coverage-tiered. The first shipping target is a high-quality **Regular** and **Bold** for the glyphs that matter most in code, terminals, logs, tables, and developer tools. Full Unicode breadth is explicitly not the first milestone. The hard requirements for launch are: the font must feel recognizably descended from 9x15, it must rasterize cleanly under Expose's FreeType configuration, and it must not break terminal geometry.

JetBrains Mono remains the fallback until Exposure Mono clears the launch gates in this document.

## Motivation

LLP 0093 establishes the design direction but not the execution discipline. That discipline matters because this project has several failure modes:

- It can become a generic modern coding font if the 9x15 character is not made concrete early.
- It can become unreadable at small sizes if raster QA is deferred.
- It can become a beautiful-but-useless specimen font if terminal symbols and cell geometry are treated as secondary.
- It can balloon into an endless Unicode project if coverage is not explicitly tiered.
- It can get stuck in "maybe later" territory if Bold, hinting, and integration are left undefined.

This plan makes those constraints explicit and turns them into a sequence that can actually be executed.

## Constraints

1. **This is original type design work.** LLP 0093 is clear that Exposure Mono is not a derivative edit of an existing outline family. The work starts from reference analysis, not from a near-finished base font.
2. **The primary use cases are technical.** Terminal, code editor, log viewer, diagnostics UI, and tables matter more than marketing specimens.
3. **Monospace contexts are unforgiving.** Every glyph must honor the cell. Terminal breakage is worse than stylistic blandness.
4. **Small-size rendering is central, not cleanup.** LLP 0006's rendering philosophy is FreeType + HarfBuzz + Skia with slight hinting, grayscale AA, gamma-correct blending, and conservative stem darkening. Exposure Mono must be judged in that pipeline.
5. **9x15 is a bitmap at one native size.** Exposure Mono must capture its feel and proportions without becoming a novelty pixel-art outline font.
6. **Desktop mode still matters.** LLP 0090 makes terminal and code editing part of Expose's serious use case, especially on external displays. The font must be good on high-DPI phones and acceptable on moderate-DPI desktop monitors.
7. **Fallback exists.** JetBrains Mono remains the safe launch fallback. That should reduce pressure to over-scope the first custom release.

## Working Decisions

### 1. Canonical source and runtime artifacts

Use this artifact stack:

- **Canonical source:** UFO sources plus a designspace file
- **Reference source:** vendored 9x15 BDF and rendered analysis sheets
- **Build outputs:** static TTFs first, static OTFs second if useful
- **QA outputs:** rendered specimens, raster comparisons, and validation reports

Do not make Glyphs the canonical source unless the active design workflow absolutely requires it. UFO keeps the project tool-agnostic and scriptable.

### 2. Static first, variable later

Do **not** make a variable font part of the initial critical path.

Reasons:

- Exposure Mono needs serious raster QA and likely some manual hinting work.
- Variable font compatibility constraints add complexity before the Regular is even stable.
- Static Regular and Bold are enough to integrate the font into the terminal, editor, and system UI.

Design the outlines with future interpolation in mind where convenient, but do not let variable-font ambitions slow the first usable release.

### 3. No ligatures, no kerning dependency, minimal OpenType complexity

For v1:

- No programming ligatures by default
- No dependence on kerning for the font to look correct
- No fancy contextual alternates on the critical path
- Optional alternates such as slashed zero are explicitly secondary

Spacing must work from glyph widths and sidebearings alone. Terminals and many code paths will not honor typographic niceties consistently.

### 4. Coverage is tiered, not all-at-once

Define explicit coverage tiers:

- **Tier A: Core ASCII** - U+0020-U+007E plus the full disambiguation set for code
- **Tier B: Developer Latin and punctuation** - Latin-1 Supplement, common currencies, smart quotes, dashes, bullets, arrows used in docs, and the punctuation commonly seen in code comments, shells, and logs
- **Tier C: Terminal geometry set** - box drawing, block elements, geometric fills used in TUIs, Braille patterns, and Powerline-compatible prompt symbols
- **Tier D: Family expansion** - Bold is required; Italic and Bold Italic are optional unless a concrete product requirement appears
- **Tier E: Broader language and technical coverage** - Latin Extended, Greek, Cyrillic, more math, and additional symbols

Public launch requires Tier A + Tier B + Tier C + Bold. It does not require full Unicode coverage.

### 5. 9x15 translation uses a concrete metric scaffold

Start from a metric scaffold that preserves the **9:15** cell proportion:

- **UPM:** 2048
- **Vertical analysis grid:** 15 units
- **Horizontal analysis grid:** 9 units
- **Initial module size:** 2048 / 15 = 136.53 design units
- **Initial advance width:** 2048 * (9 / 15) = 1228.8, rounded to **1229**

These are starting values, not sacred values. But they give the project a concrete first geometry and preserve the generous width that LLP 0093 calls out as central to 9x15's feel.

### 6. Hinting strategy is hybrid

Use a two-stage hinting strategy:

- **Stage 1:** autohint the entire font as a baseline
- **Stage 2:** manually tune the core ASCII, punctuation, digits, box-drawing, block-element, and Braille-critical glyphs that fail raster QA

Do not attempt full manual hinting across the entire Unicode surface early. Spend manual effort where it visibly matters.

### 7. Review happens at fixed checkpoints

Do not design hundreds of glyphs before validating the direction. Review checkpoints are mandatory after:

1. the reference study and metric brief
2. the control glyph set
3. the full ASCII Regular
4. the first Bold pass
5. terminal-geometry coverage

Per LLP 0016, Nico should be involved in design work. A type-design consultant is highly desirable at checkpoints 2-4 if available.

### 8. Fallback policy is binary for public launch

During development, mixed fallback is acceptable for missing glyphs.

For public launch, avoid a visibly mixed monospace experience. If Exposure Mono does not cover the developer-critical set coherently, use **JetBrains Mono** as the primary monospace font and continue Exposure Mono in parallel. Do not ship a half-finished default terminal font that constantly drops into a different voice.

### 9. Automation is on the critical path

Use scripts aggressively for:

- BDF parsing and reference-sheet generation
- metric analysis
- specimen rendering
- raster diffing
- terminal-symbol validation
- coverage reports
- build reproducibility

AI-assisted outline exploration is optional and off the critical path. It may help produce alternatives, but the project should not depend on AI to converge on a coherent, hintable, shipping monospace font.

### 10. Nerd Font-style icon sprawl is a non-goal

Do not fold large third-party icon sets into Exposure Mono's launch scope. If developer tools eventually need patched icon coverage, that should be a separate packaging decision, not part of the core type-design brief.

## Deliverables

The project should produce these concrete outputs:

1. A vendored 9x15 reference corpus with license and rendered analysis sheets
2. A written design brief that makes the 9x15 translation explicit
3. UFO sources for Exposure Mono Regular and Bold
4. Static TTF builds suitable for system integration
5. A specimen suite covering code, logs, tables, terminal geometry, and international text
6. QA scripts for coverage, rasterization, and terminal geometry validation
7. Integration guidance for compositor, terminal, editor, and fallback behavior
8. A launch-ready Tier A/B/C coverage set or a documented fallback decision to JetBrains Mono

## Proposed Repository Layout

```text
fonts/exposure-mono/
  refs/
    9x15/
      9x15.bdf
      LICENSE.txt
      README.md
    benchmarks/
      JetBrainsMono-Regular.ttf
      JetBrainsMono-Bold.ttf
  research/
    metrics/
    glyph-analysis/
    review-sheets/
  src/
    ufo/
      ExposureMono-Regular.ufo
      ExposureMono-Bold.ufo
    designspace/
      ExposureMono.designspace
  build/
    ttf/
    otf/
    reports/
  specimens/
    ascii.txt
    ambiguity.txt
    rust.txt
    javascript.txt
    shell.txt
    logs.txt
    hexdump.txt
    markdown.txt
    table.txt
    box-drawing.txt
    block-elements.txt
    braille.txt
    powerline.txt
    i18n.txt
  qa/
    renders/
    diffs/
    terminal/
  manifests/
    glyphs.csv

scripts/fonts/exposure_mono/
  extract_bdf_metrics.py
  render_reference_sheets.py
  build_font.py
  render_specimens.py
  compare_to_9x15.py
  compare_to_benchmark.py
  validate_widths.py
  validate_terminal_symbols.py
  validate_coverage.py
  make_review_sheet.py
```

Do not commit large piles of autogenerated renders. Commit the scripts, the source, selected review artifacts, and compact summary reports. Keep bulk intermediate rasters as generated outputs.

## Glyph Tracking Model

Track glyph progress in a small manifest such as `fonts/exposure-mono/manifests/glyphs.csv` with at least these fields:

- `codepoint_or_sequence`
- `glyph_name`
- `tier`
- `category`
- `source_kind` (`drawn`, `component`, `programmatic`)
- `status` (`unstarted`, `drawn`, `spaced`, `hinted`, `qa_pass`, `shipped`)
- `manual_hint_priority`
- `review_required`
- `notes`

This prevents the project from losing track of what is actually complete versus merely sketched.

## Prerequisites

### Acquire and vendor the reference materials

Before drawing anything:

- Vendor the original **9x15 BDF** source plus its license text.
- Render the BDF at native size and at comparison scales so it can be inspected next to outline experiments.
- Vendor **JetBrains Mono** Regular and Bold as comparison and fallback benchmarks.
- Optionally keep one additional comparison font locally for sanity checks, but do not turn benchmark collecting into a project.

The important part is provenance and repeatability: everyone should be looking at the same 9x15 source data and the same benchmark binaries.

### Python font and QA toolchain

Set up a dedicated environment for build and analysis work:

```bash
python3 -m venv .venv/fonts
source .venv/fonts/bin/activate
pip install fonttools[woff,lxml,ufo,unicode] fontmake ufoLib2 ufo2ft \
            fontbakery ttfautohint-py freetype-py pillow fontPens
```

Recommended local design tools:

- **FontForge** for open-source editing and hint inspection
- **Glyphs** if preferred for drawing, but only if UFO remains the canonical checked-in format

### Verify the build and render loop before the design loop

Before starting the type design itself:

1. Build a trivial test UFO into a TTF.
2. Render that TTF through FreeType with Expose-like settings.
3. Confirm that the specimen generation scripts work.
4. Confirm that BDF parsing and 9x15 raster-sheet generation work.

Do not wait until dozens of glyphs exist before learning that the pipeline is broken.

## Metric Framework

### Translate the bitmap into an outline grid

The purpose of the bitmap study is not to extract outlines. It is to extract **structure**:

- occupied width ranges by glyph class
- common stem positions
- baseline behavior
- cap and x-height relationships
- descender depth
- punctuation placement
- diagonal handling
- internal counter sizes

Produce a sheet that maps each 9x15 glyph onto the 15-row by 9-column analysis grid and annotate the choices that appear repeatedly.

### Define the control glyph set

Before the full ASCII set, define a control set that covers the hard problems:

- Uppercase: `H I M N O S W X`
- Lowercase: `a c e g i j m n o r s t w x y`
- Digits: `0 1 2 5 6 8 9`
- Punctuation: `. , : ; ' \" \` - _ + = / \\ | ! ?`
- Grouping and operators: `() [] {} <> @ % & * # $`

This set should be enough to establish:

- straight-vs-curved stroke logic
- open-counter logic
- diagonal logic
- confusable-character separation
- punctuation rhythm
- bracket and brace behavior

### Define initial vertical targets

The exact final metrics should come from the reference study plus raster QA, but the first brief should explicitly define:

- UPM
- advance width
- cap height
- x-height
- ascender
- descender
- overshoot policy
- punctuation zone
- digit alignment rules

Write these down as numbers before spacing the font widely. A lot of bad font work comes from leaving the geometry implicit.

### Define target raster sizes and contexts

Judge the font at real target sizes, not only at 200 percent zoom in a design app.

Target contexts:

- phone terminal and editor on high-DPI screens
- system diagnostics and developer panels on-device
- desktop mode / external display terminal sessions

Minimum raster test set:

- **Phone/high DPI:** 11, 12, 13, 14, 16, 18 px
- **External display/moderate DPI:** 12, 13, 14, 15, 16 px
- both dark-on-light and light-on-dark

If a design decision only looks good at poster size, it does not count.

## Quality Gates

Every major milestone should be judged against these gates:

1. **Style gate:** the font feels like a 9x15 descendant, not a traced bitmap and not a generic 2020s coding font.
2. **Cell gate:** every glyph that belongs in the monospace set has the correct advance width and does not clip vertically or horizontally in the intended cell.
3. **Distinction gate:** confusable sets such as `0/O/o`, `1/l/I/|`, `2/Z`, `5/S`, `8/B`, braces vs brackets, and punctuation families are clearly separable at target sizes.
4. **Raster gate:** the glyphs remain legible and stable under FreeType slight hinting at the target pixel sizes.
5. **Terminal geometry gate:** box-drawing joins, block fill levels, Braille dots, and Powerline-compatible separators align correctly inside the cell.
6. **Build gate:** the font builds reproducibly and passes `fontbakery` without FAIL-level issues that matter to runtime behavior.
7. **Integration gate:** the font works in representative code, shell, log, and TUI specimens on actual target hardware.

## Review Protocol

Run reviews as short, concrete checkpoints rather than vague taste discussions.

At each checkpoint, generate sheets that show:

- Exposure Mono next to native 9x15 renders
- Exposure Mono next to JetBrains Mono
- 1x raster renders at target sizes
- dark and light background variants
- relevant specimen strings, not just isolated glyphs

Required checkpoints:

1. **Reference brief review:** after the 9x15 study and metric brief
2. **Control glyph review:** after the initial 30-40 glyph control set
3. **ASCII review:** after the full Regular ASCII is complete
4. **Bold review:** after the first usable Bold pass
5. **Terminal-symbol review:** after Tier C geometry glyphs render correctly

Keep a short list of actionable review outcomes: keep, revise, reject, or defer. Do not let review notes accumulate as vague impressions.

## Specimen Suite

Create a fixed specimen suite early and use it throughout the project.

Recommended files:

- `ascii.txt` - printable ASCII in rows
- `ambiguity.txt` - confusable character clusters
- `rust.txt` - Rust sample with punctuation, lifetimes, generics, comments
- `javascript.txt` - JS/TS sample with braces, arrows, template strings, regex
- `shell.txt` - shell script and prompt examples
- `logs.txt` - timestamps, levels, stack traces, paths
- `hexdump.txt` - offsets, grouped bytes, ASCII preview
- `markdown.txt` - bullets, code fences, tables, inline code
- `table.txt` - aligned numeric and text columns
- `box-drawing.txt` - nested boxes, dividers, pane layouts
- `block-elements.txt` - progress bars and sparklines
- `braille.txt` - Braille plots and dot patterns
- `powerline.txt` - prompt separators and patched-shell scenarios
- `i18n.txt` - Latin Extended, Greek, Cyrillic, mixed-script filenames and comments

Do not change these specimens casually. Stability matters so improvements and regressions are comparable over time.

## Build Pipeline

Create one repeatable build script that turns source into artifacts and QA outputs:

```bash
#!/bin/bash
set -euo pipefail

python scripts/fonts/exposure_mono/build_font.py
python scripts/fonts/exposure_mono/validate_widths.py
python scripts/fonts/exposure_mono/validate_coverage.py
python scripts/fonts/exposure_mono/validate_terminal_symbols.py
python scripts/fonts/exposure_mono/render_specimens.py
fontbakery check-universal fonts/exposure-mono/build/ttf/ExposureMono-Regular.ttf
```

The build script should do at least this:

1. Build static TTFs from UFO/designspace sources.
2. Optionally build OTFs for comparison or packaging.
3. Run autohinting as the baseline.
4. Validate widths and coverage.
5. Render the full specimen suite.
6. Emit compact reports into `fonts/exposure-mono/build/reports/`.

Do not make builds depend on manual app clicks.

## Execution Phases

### Phase 0: Build the control plane and reference corpus

Estimate: 2-3 days

Tasks:

- Vendor the 9x15 BDF and license.
- Write `extract_bdf_metrics.py` to parse glyph bounds and occupancy.
- Write `render_reference_sheets.py` to render native-size 9x15 sheets.
- Collect JetBrains Mono benchmark binaries.
- Create the repository layout and glyph manifest.
- Set up a minimal build path from UFO to TTF to raster specimen.

Exit criteria:

- The reference corpus is checked in.
- The build pipeline can compile a dummy font and render specimens.
- The glyph manifest exists and can track coverage state.

### Phase 1: Lock the 9x15 translation brief

Estimate: 3-5 days

Tasks:

- Analyze 9x15 systematically by glyph family.
- Identify the specific traits that must survive translation: width feel, stroke bluntness, open counters, punctuation stance, diagonal treatment, and character disambiguation style.
- Identify what should **not** be copied literally: pixel stair-steps, bitmap artifacts, and any shape that collapses when naively vectorized.
- Produce annotated sheets for key glyphs such as `a`, `g`, `@`, `%`, `0`, `1`, `M`, `W`, braces, brackets, and slashes.
- Write the metric brief with initial numeric targets.
- Get checkpoint review from Nico before drawing the full set.

Deliverables:

- written design brief
- annotated reference sheets
- initial metric table
- control glyph list

Exit criteria:

- The phrase "what makes this 9x15-derived?" can be answered concretely.
- The metric scaffold is documented.
- The review outcome is to proceed, not to continue wandering in reference land.

### Phase 2: Draw the Regular control set

Estimate: 4-7 days

Goal:

Produce the first cohesive subset that proves the design can work as an outline monospace.

Tasks:

- Draw the 30-40 control glyphs defined earlier.
- Establish stroke thickness, corner logic, joins, bowls, diagonals, and terminals.
- Tune the confusable sets aggressively.
- Start spacing using specimen strings, not isolated glyph windows.
- Compare continuously against 9x15 and JetBrains Mono at raster sizes.

Important:

- Do not trace the bitmap.
- Do not over-smooth the forms into something generic.
- Do not move on to full ASCII until the control set clearly has a point of view.

Exit criteria:

- The control set looks coherent in code-like strings.
- The confusable sets are resolved.
- Reviewers can recognize the 9x15 lineage without the result looking like a novelty bitmap font.

### Phase 3: Complete Regular ASCII and harden spacing

Estimate: 1-2 weeks

Tasks:

- Complete U+0020-U+007E.
- Tune punctuation, quotes, dashes, operators, grouping symbols, and ASCII art characters.
- Ensure the font does not rely on kerning to look correct.
- Render the code, shell, log, and table specimen suite at target sizes.
- Freeze glyph naming and family naming sanity before wider expansion.

Special attention areas:

- slash and backslash
- brace and bracket shape separation
- underscore, hyphen, en-like dash behavior in code comments
- colon and semicolon for logs and timestamps
- backtick and apostrophe distinction
- percent, ampersand, and at-sign personality

Exit criteria:

- Full ASCII exists in one coherent Regular.
- Code specimens are stable and readable.
- No obvious spacing failures remain in common programming text.

### Phase 4: Raster QA and hinting loop for Regular

Estimate: 1-2 weeks

Tasks:

- Build the first real TTF.
- Autohint the font as the baseline.
- Render all key specimens at the target pixel sizes on dark and light backgrounds.
- Compare with unhinted output to detect autohint regressions.
- Manually adjust outlines where the raster results consistently fail.
- Add manual hinting or other glyph-specific corrections for the highest-impact glyphs.

Priority glyphs for manual attention:

- core lowercase counters: `a e s g c`
- vertical confusion set: `1 l I |`
- digits: `0 2 5 6 8 9`
- punctuation: `. , : ; ! ? ' \" \``
- grouping: `() [] {}`
- slash family: `/ \\`

Exit criteria:

- The Regular font passes raster QA at phone and desktop sizes.
- The hinted font is not making the design worse.
- The highest-frequency glyphs no longer have obvious collapse or blur problems.

### Phase 5: Build the terminal geometry set

Estimate: 1-2 weeks

Goal:

Make the font actually work for terminal UI, not just source code.

Tasks:

- Add box-drawing characters.
- Add block elements.
- Add Braille patterns.
- Add prompt-separator / Powerline-compatible symbols needed for common shell prompts.
- Add the arrows and operators that show up constantly in developer tooling.

Engineering rules:

- **Box drawing** should be built from a strict cell geometry so joins meet cleanly.
- **Block elements** should be generated from precise fill fractions, not eyeballed.
- **Braille patterns** should be generated from a consistent 2x4 dot grid and verified programmatically.
- **Prompt separators** should be centered and balanced so patched prompts do not look lopsided.

Programmatic generation is preferred for systematic sets such as block elements and Braille. Do not hand-draw 256 Braille patterns if a script can generate them correctly.

Exit criteria:

- Nested terminal boxes connect cleanly.
- Progress bars and sparklines look intentional.
- Braille plots align to the cell.
- Prompt separators are usable in real shell specimens.

### Phase 6: Expand developer-facing coverage beyond ASCII

Estimate: 1-2 weeks

Tasks:

- Add Latin-1 Supplement.
- Add the punctuation and symbols commonly used in Markdown, docs, paths, and technical writing.
- Add common currency and measurement symbols.
- Add enough Latin Extended coverage to support common Western and Central European developer text.
- Set up accent components and anchors so later expansion is systematic rather than ad hoc.

Important:

- Prefer component-based construction for accented glyphs.
- Keep widths and vertical fit consistent with the core font.
- Do not pretend this is "broad Unicode" yet. This phase is still about realistic developer workflows.

Exit criteria:

- Mixed code-and-comment text in common European languages works without constant fallback.
- Accented glyph construction is systematic, not hand-crafted chaos.

### Phase 7: Design Bold as a real companion

Estimate: 1-2 weeks

Tasks:

- Draw Bold as a true design pass, not a mechanical embolden.
- Preserve the same advance width and overall family voice.
- Retest all confusable sets and punctuation at small sizes.
- Rebuild the terminal geometry set for Bold where needed.

Important:

- Bold is easy to ruin in monospace fonts because counters clog and punctuation gets too heavy.
- If Bold cannot be made to work cleanly at small sizes, reduce ambition before shipping a bad Bold.

Italic policy:

- A true Italic or restrained Oblique is optional and explicitly not launch-blocking.
- If code syntax themes eventually require italic styling, design that after Regular and Bold are stable.

Exit criteria:

- Bold reads as the same family.
- Small-size Bold remains legible.
- Regular/Bold pair is good enough for real editor use.

### Phase 8: Broader script and technical expansion

Estimate: ongoing

Tasks:

- Add more Latin Extended coverage.
- Add Greek and Cyrillic according to actual product need.
- Add broader math and technical symbols where developer tools benefit.
- Add combining marks and attachment logic for the covered scripts.

This phase is intentionally open-ended. It should begin only after the launch-critical set is already useful.

Exit criteria:

- There is a clear, tracked expansion backlog rather than an unbounded wish list.
- New coverage does not regress the core font.

### Phase 9: Integration, CI, and packaging

Estimate: 3-5 days once the font is usable

Tasks:

- Finalize the repeatable build script.
- Add CI jobs for build, width validation, terminal-symbol validation, and specimen rendering.
- Package the TTFs into the system font location.
- Document the monospace fallback chain.
- Test the font in the terminal, editor, log viewer, and any diagnostics UI.

Monospace fallback integration rules:

- Prefer whole-run fallback when a script is entirely unsupported.
- Do not allow fallback to break the cell width in terminal contexts.
- Keep the fallback chain explicit and testable.

Exit criteria:

- Builds are reproducible.
- CI catches regressions in cell width or symbol geometry.
- The font can be swapped into the system cleanly.

## Testing Strategy

### Automated tests

1. **Build verification:** sources compile to TTFs successfully.
2. **Width validation:** every glyph intended to be monospaced has the expected advance width.
3. **Coverage validation:** all Tier A/B/C glyphs exist before launch.
4. **Terminal geometry validation:** box, block, Braille, and prompt glyphs satisfy cell-geometry rules.
5. **fontbakery validation:** no meaningful FAIL-level issues remain.
6. **Naming validation:** family and style names are correct and stable.

### Visual/manual tests

1. Compare Exposure Mono, 9x15, and JetBrains Mono at target raster sizes.
2. Review confusable character sheets at 1x.
3. Review real code samples in at least Rust, JavaScript/TypeScript, and shell.
4. Review logs, timestamps, tables, and hexdumps.
5. Review terminal geometry specimens, including nested boxes and progress bars.
6. Review on real target hardware and on an external display.

## Execution Sequence and Dependencies

```text
Phase 0  Control plane and corpus
  ->
Phase 1  9x15 translation brief
  ->
Phase 2  Regular control set
  ->
Phase 3  Full Regular ASCII
  ->
Phase 4  Regular raster QA and hinting
  -> \
      \
       -> Phase 5  Terminal geometry set
      /
  -> /
Phase 6  Developer-facing extended coverage
  ->
Phase 7  Bold
  ->
Phase 9  Integration and packaging

Phase 8  Broader expansion continues after the launch-critical path
```

Critical path:

- reference corpus
- brief
- control glyphs
- full ASCII Regular
- raster QA
- terminal geometry
- Bold
- integration

Work that can overlap:

- Phase 5 can begin as soon as the Regular metrics are stable enough to define terminal cell geometry.
- Phase 6 can start after the ASCII Regular is mostly stable.
- CI and specimen infrastructure should be developed in parallel rather than saved for the end.

## Launch Gates

Exposure Mono is ready to replace JetBrains Mono publicly only when all of these are true:

1. Regular covers Tier A, Tier B, and Tier C.
2. Bold exists and is usable in real editor/UI contexts.
3. Core confusable sets are clearly distinguishable at target sizes.
4. Raster QA passes on phone and external-display scenarios.
5. Terminal geometry specimens render correctly.
6. Build and validation scripts are stable enough to catch regressions.
7. Nico has reviewed the direction and it still feels like the right Expose monospace voice.

If those gates are not met, the correct decision is to keep shipping JetBrains Mono and continue the custom font privately or experimentally.

## Immediate Next Actions

Start in this exact order:

1. Vendor the 9x15 BDF, license, and JetBrains Mono benchmark fonts.
2. Create the `fonts/exposure-mono/` layout and the glyph manifest.
3. Build the BDF analysis and reference-sheet scripts.
4. Stand up the minimal UFO -> TTF -> specimen render loop.
5. Write the 9x15 translation brief and metric table.
6. Draw and review the control glyph set.
7. Complete the Regular ASCII.
8. Run the first real raster QA pass.
9. Build the terminal geometry set.
10. Expand the developer-facing coverage beyond ASCII.
11. Draw Bold.
12. Integrate only after the font is already genuinely usable.

## Decision

Implement Exposure Mono as a **static-first, 9x15-informed outline type design program** with explicit coverage tiers, terminal-specific engineering requirements, and an early raster-QA loop. Optimize for a strong Regular and Bold that work in real developer contexts before chasing variable fonts, italics, or broad Unicode breadth. Keep JetBrains Mono as the fallback until Exposure Mono clears the launch gates above.
