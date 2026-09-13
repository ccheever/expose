# Exposure Sans A1 — first letterform study

**Derived from Inter by Rasmus Andersson and The Inter Project Authors,
© 2016, SIL OFL 1.1.** Keep [OFL.txt](OFL.txt) with the fonts. Geist is a design
reference, © 2024 The Geist Project Authors, SIL OFL 1.1; its license is in
[sources/OFL-Geist.txt](sources/OFL-Geist.txt).

[Open the editable proof](index.html) · [Variable TTF](ExposureSans-A1.ttf) ·
[Regular](ExposureSans-A1-Regular.ttf) · [Medium](ExposureSans-A1-Medium.ttf) ·
[Semibold](ExposureSans-A1-SemiBold.ttf) · [Bold](ExposureSans-A1-Bold.ttf)

The brief is a plain, familiar face with the tiniest amount of individuality:
something that does not immediately read as just Inter or Geist, but lets
content lead. This first pass changes actual quadratic curves in seven base
glyphs and their composite descendants. It is not a complete new alphabet or
a literal four-way outline interpolation.

| Glyph | Contour change |
|---|---|
| a | A small curved exit foot, plus a flatter upper-hook cut |
| c | Flatter terminal cuts and a slight terminal cutback |
| e | A slightly lower crossbar of the same thickness; a flatter lower cut |
| g | A slightly lifted descending bowl, preserving its bottom stroke |
| s | Flatter terminal cuts and a less diagonal central spine |
| r | A flatter shoulder and a shorter overhang |
| n | A subtly broader shoulder transition, with unchanged vertical stems |

These are explicit, topology-guarded Bézier-point edits over a pinned upstream
Inter source. The changes taper toward the lightest and heaviest weights.
Accented/composite forms inherit the base changes. Capitals, digits, most
lowercase letters and alternate designs retain Inter's construction.

The common proportions are a fresh study using averaged reference cap and
x-heights, achieved with Inter's coordinated optical design and uniform
scaling. San Francisco and Helvetica are influences, not outline sources;
their binaries are neither bundled nor required for rebuilding. The exact
height values and source optical remapping are recorded in [manifest.json](manifest.json).

## Compare the letterforms

The variable face has `wght` 100–900, `opsz` 14–32, and an experimental `FORM`
axis from 0 (control) to 100 (A1, the default). The control shares every advance,
kern, proportion and line metric with A1 at matching settings. Moving `FORM`
isolates the contour changes without changing text wrapping. The separately
named Control font freezes `FORM=0` for renderers without custom-axis support.

Use the proof's slider and edit its right-hand paragraph. Enlarged orange
overlays compare the original/control contours against A1 at Regular/Text;
those diagrams are fixed while the editable text responds to the controls.
Original Inter/Geist references retain their original proportions. The system
font panel uses San Francisco on macOS; on other platforms it uses that
system's font. Helvetica is used only if available locally, otherwise the
browser uses the stated fallback.

## Build and verification

From the repository root, using the existing font toolchain:

```sh
.venv/fonts/bin/python scripts/fonts/build_exposure_average.py
.venv/fonts/bin/python scripts/fonts/test_exposure_average.py
.venv/fonts/bin/python scripts/fonts/proof_exposure_average.py
```

The build uses the pinned Inter file and checks its SHA-256 before editing.
The proof uses the existing `target/debug/font_harness`; build that binary with
the `font-harness` feature if it is missing. `--skip-render` regenerates the
HTML and vector overlays without the harness. The build is reproducible with
the toolchain version in the manifest. Both source fonts and license files are
preserved in `sources/`, with URLs and hashes in [provenance](sources/provenance.json).

The saved [light 1×](renderer-light-1x.png), [light 2×](renderer-light-2x.png),
[dark 1×](renderer-dark-1x.png), and [dark 2×](renderer-dark-2x.png) sheets use the
same Expose renderer for both candidates. Render provenance records the local
harness binary hash; unrelated worktree renderer edits may exist. These are
comparisons within that binary, not a certification of a clean product commit.

## Status and limits

A1 is a reviewable experiment; V2 remains the product baseline. The ordinary
paragraph is the primary visual test. Zoomed contours help diagnose detail,
but noticeable changes at large sizes do not establish a better reading face.
This pass does not claim a blinded preference win, measured distinctiveness,
full production font validation, or physical-device acceptance. Italic remains
future work. The `a` foot and `g` descent are the most visible changes to judge
before extending the treatment to more letters.
