# Exposure Sans A2 — alphabet extension

**Derived from Inter by Rasmus Andersson and The Inter Project Authors,
© 2016, SIL OFL 1.1.** Keep [OFL.txt](OFL.txt) with these fonts. Geist, San
Francisco and Helvetica are design references. Inter is the sole outline source.

[Open the interactive proof](index.html) · [Variable TTF](ExposureSans-A2.ttf) ·
[Regular](ExposureSans-A2-Regular.ttf) · [Medium](ExposureSans-A2-Medium.ttf) ·
[Semibold](ExposureSans-A2-SemiBold.ttf) · [Bold](ExposureSans-A2-Bold.ttf)

A2 extends the owner-liked A1 direction across the supported upright character
set. The seven original `a c e g s r n` outlines are preserved. The work covers
the remaining Latin alphabet, Greek and Cyrillic, figures, marks, punctuation
and currency. All 2,937 glyphs have a disposition in the
[glyph inventory](glyph-inventory.json): 618 direct edits, 1,469 inherited
changes, seven preserved A1 bases, and deliberately retained constructions,
technical symbols and spacing/control glyphs.

## The common treatment

- **Bowls:** quadratic handles extend slightly along their existing tangent
  lines, making the approach to round extrema subtly fuller. On-curve endpoints
  stay put. This is a curve edit, not global scaling or geometric circles.
- **Shoulders:** `h m u` carry the restrained transitions established by `n`.
  The turns of `b d o p q` belong to the same bowl system.
- **Crossbars and terminals:** small lowering or shortening adjustments
  coordinate `f t A B E F G H P R T`, preserving straight-bar thickness.
  `C`'s cuts already run horizontally; they receive a small cutback.
- **Diagonals:** restrained changes to junctions and apex approaches coordinate
  `k v w x y z` and `K M N Q V W X Y Z`, preserving conventional construction.
- **Figures and punctuation:** round numbers, small figures, dots, hooks,
  braces, parentheses and currency receive the same curve treatment. Explicit
  number and terminal edits also reach compatible variants.
- **Marks and scripts:** composite characters inherit changes through their
  actual component references. Standalone Latin, Greek and Cyrillic curves
  receive the shared rule while retaining their native constructions. Small
  marks receive smaller adjustments; attachment anchors remain unchanged.

Changes taper at weight extremes. Shared tangent movement is at most 8/2048 em
at Regular and at most 12% of the existing handle length. Only unambiguous
tangent handles move. Explicit point edits have pinned topology guards.
`I`, `l`, straight accents, mathematical/geometric forms and other constructions
with no justified change are deliberately retained. Completion does not mean
adding a distinguishing quirk to every glyph.

## Compare with A1

`FORM=0` is A1; `FORM=100` is A2 (default). The original seven A1 glyphs stay
unchanged throughout. This differs from A1's own FORM axis, which compares
upstream-like letterforms against its first seven edits.

Weight spans 100–900 and optical size 14–32. A2 keeps A1's proportions, advances,
kerning, mark anchors and line metrics. Sidebearings follow intentional
left-edge movements without changing advances or wrapping. FORM compression
uses zero error tolerance. The control exactly reproduces A1 at Regular/Text;
the retained weight/optical compression can introduce tiny differences elsewhere
(maximum 1.29/2048 em across the additional checked locations). The proof's
left-hand paragraph and raster sheets load the preserved A1 binary directly.

The proof includes editable paragraphs, UI text, Latin/Greek/Cyrillic specimens,
and collapsible contour comparisons for all basic Latin letters, ten figures
and common punctuation. Orange shows A1 and solid ink shows A2 at Regular/Text.
Those diagrams are fixed; live text follows the controls. Original Inter and
Geist are separate references. System/Helvetica panels use local fonts only.

## Build and verification

From the repository root:

```sh
.venv/fonts/bin/python scripts/fonts/build_exposure_average.py --edition A2
.venv/fonts/bin/python scripts/fonts/test_exposure_alphabet.py
.venv/fonts/bin/python scripts/fonts/proof_exposure_average.py --edition A2
```

The pinned source is in [../sources](../sources/README.md). `--output <path>`
builds independently for byte comparison. A1 commands and artifacts remain
available; the A1 default build has not changed its design.

[Verification](verification.json) checks every glyph disposition, unchanged
coverage, style linking, line metrics and the complete A1 control at
Regular/Text. It checks the seven original outlines and text behavior at 54
axis locations, including kerning, combining marks, accented Latin, Greek,
Cyrillic, tabular digits, slashed zero and small figures. The 618 directly edited
glyphs are checked at six master corners plus a central interpolation sample:
4,326 glyph/location checks reject newly crossing contours while retaining
existing source overlaps. Geometry remains finite and closed throughout the
full default glyph set.

Saved sheets use the existing Expose font harness with identical rendering,
content and layout on both sides:

- [Reading 1×](renderer-light-1x.png) · [Reading 2×](renderer-light-2x.png)
- [Reading dark 1×](renderer-dark-1x.png) · [Reading dark 2×](renderer-dark-2x.png)
- [Alphabet 1×](alphabet-light-1x.png) · [Alphabet 2×](alphabet-light-2x.png)
- [Alphabet dark 1×](alphabet-dark-1x.png) · [Alphabet dark 2×](alphabet-dark-2x.png)

The alphabet sheets include Regular and Bold. `renders.json` records the
harness and image hashes. The local harness may include unrelated worktree
changes; these are within-renderer comparisons, not clean-product certification.

## Status

This completes the upright alphabet-extension pass as a candidate. V2 remains
the embedded product baseline and A1 is preserved byte-for-byte. This is a
restrained extension, not a claim to have independently redrawn every Unicode
glyph or proved better reading performance. Italic and physical-device
acceptance are separate work. International characters have shared-rule geometry
and shaping checks; native-script design review would provide additional
evidence before production adoption.
