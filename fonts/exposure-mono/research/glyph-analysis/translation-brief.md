# Exposure Mono 9x15 Translation Brief

This note turns the raw 9x15 analysis into concrete guidance for the next real drawing pass.

It is intentionally narrower than LLP 0093 and LLP 0098. Those documents explain why Exposure Mono exists and how the project should be executed. This brief focuses on the immediate question: what should survive the trip from bitmap reference to outline font, and what should be left behind.

## Keep

### 1. The generous 9:15 cell feel

The project should keep the wide monospace color implied by the original 9x15 cell. This is the clearest structural difference between 9x15 and many newer coding fonts that squeeze more aggressively toward narrow or neutral proportions.

The current scaffold keeps:

- 9-column reference width
- 15-row reference height
- 1229-unit advance width at 2048 UPM

That ratio should remain the default until there is a very good reason to change it.

### 2. Blunt, decisive stroke behavior

9x15 does not look calligraphic, delicate, or smoothed-over. The terminals are blunt. Diagonals are direct. Curves are subordinate to recognition. The outline translation should keep that decisiveness even after the literal pixels disappear.

### 3. Open counters at small sizes

The control-set analysis shows that key lowercase glyphs such as `a`, `c`, `e`, `g`, `o`, and `s` use a large fraction of the available cell width. The outline version should preserve that openness. If a prettier curve closes the aperture at 12-14 px, it is the wrong curve.

### 4. Punctuation with vertical discipline

The punctuation study is one of the strongest parts of the reference:

- `.` and `,` are compact and centered
- `:` and `;` sit on a stable vertical rhythm
- `_` reaches almost the full useful width
- `|` is unmistakably vertical and centered
- `/` and `\\` consume the full diagonal run of the cell

Those relationships matter in logs, shell prompts, code comments, and tables more than they matter in a pangram specimen.

### 5. Disambiguation by natural shape, not gimmicks

The reference differentiates confusable sets using construction, not accessories:

- `0/O/o`
- `1/l/I/|`
- braces vs. brackets
- slash vs. backslash

The outline version should follow that same philosophy. Do not reach for slashed zero or novelty serifs until the natural-shape approach has clearly failed.

## Do Not Copy Literally

### 1. Stair-step pixel artifacts

The pixel staircase is evidence of the medium, not part of the desired finished aesthetic. The outline translation should keep the decisiveness of the stroke path without freezing every pixel jog into the final form.

### 2. Full-cell occupation where it is only a bitmap side effect

Some reference glyphs look dense because the bitmap had to spend whole pixels to suggest a shape. The outline version should preserve apparent weight and recognition, not blindly preserve every filled square.

### 3. Accidental asymmetries caused by bitmap economy

If a shape is asymmetric only because the bitmap grid forced a compromise, the outline version can correct that. The test is whether the asymmetry feels like character or merely a side effect of low resolution.

## Immediate Drawing Priorities

The next real drawing pass should stay tightly scoped:

1. Regular control glyph set first.
2. Re-resolve the confusable sets at 12, 14, and 16 px.
3. Redraw punctuation before decorative letters.
4. Only then expand to full ASCII.

The highest-value glyphs remain:

- `H I M N O S W X`
- `a c e g i j m n o r s t w x y`
- `0 1 2 5 6 8 9`
- `. , : ; ' " \` - _ + = / \\ | ! ?`
- `() [] {} <> @ % & * # $`

## Current Bootstrap Status

The current in-repo source is an engineering scaffold generated from the vendored 9x15 bitmap so the project can already do all of the following:

- build static Regular and Bold TTFs
- validate monospaced widths
- validate Tier A, Tier B, and Tier C coverage
- render specimen sheets
- exercise box-drawing, block-element, Braille, and Powerline coverage

That scaffold is useful for pipeline work and raster QA. It is not the finished type design. The next meaningful leap in quality is not more automation; it is replacing the bootstrap outlines with intentional outline drawing while keeping the structural rules above.
