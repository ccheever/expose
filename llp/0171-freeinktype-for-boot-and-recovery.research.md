# LLP 0171: FreeInkType for boot and recovery

**Type:** Research
**Status:** Draft
**Systems:** Expose2-Astra, Boot, Recovery, Typography, Exact Native
**Author:** Codex
**Date:** 2026-12-28
**Related:** LLP 0006, LLP 0103, LLP 0158, LLP 0170

## When would we need it?

[inferred] A recovery screen can say “Restart” in Japanese even if the
phone has no working font service. We know the words when we build the
image. We can draw them then. The harder case is showing the name of a
backup the owner wants to restore. We only learn that name at runtime.

[inferred] **Start with pre-rendered labels for fixed choices. Investigate
[FreeInkType](https://font.ink/) if recovery needs to show unfamiliar
Chinese or Japanese text offline.** A name that the font cannot display
could make two backups look identical. Keep a separate identifier visible
even when every character appears to render.

[observed] [LLP 0170](./0170-expose2-astra.decision.md#architecture-to-test)
asks whether recovery still works when Exact dies. The
[ARM64 guest](../docs/current-state.md#expose2-astra) has no display yet.
[LLP 0103](./0103-recovery-factory-reset-and-device-supportability.rfc.md#recovery-mode)
describes recovery without a healthy user partition. [LLP 0006](./0006-fonts-and-text-rendering.rfc.md#font-loading-and-fallback)
proposes loading fonts for additional scripts on demand in the full OS.
The backup picker is a hypothetical test of what recovery could do
before those fonts become available.

## Findings

### Four choices in three languages

[observed] These twelve sample labels fit in an estimated **7,776 bytes**
at 24 px with four shades. The columns are illustrative translations for
sizing. They have had no language or usability review.

| Action | Simplified Chinese | Traditional Chinese | Japanese |
| --- | --- | --- | --- |
| Restart | 重新启动 | 重新啟動 | 再起動 |
| Retry | 重试 | 重試 | 再試行 |
| Export diagnostics | 导出诊断信息 | 匯出診斷資訊 | 診断情報を書き出す |
| Factory reset | 恢复出厂设置 | 回復原廠設定 | 初期化 |

| Representation of the twelve labels | Bytes |
| --- | ---: |
| 24 px masks | 7,776 |
| 48 px masks | 29,579 |
| Both sets of masks | 37,355 |
| Three scalable OpenType subsets | 31,380 |
| The same subsets as WOFF2 | 21,964 |

I used Noto Sans CJK Regular 2.004 from Ubuntu's `fonts-noto-cjk`
`1:20230817+repack1-3`, faces 2, 3 and 0 respectively. For each label I
cropped the grayscale mask to its ink bounds and counted
`ceil(width / 4) × height` bytes (Pillow 13.0.0, FreeType 2.14.3, BASIC
layout). For each language I subset its face to the four strings with
fontTools 4.69.1, default subset options except hinting off, timestamps
preserved. Counts exclude placement data for masks, executable code and
working memory. These are illustrative pixel sizes. A second size already
makes the masks larger than the uncompressed subsets. Masks still have
one advantage. Recovery can copy the pixels without a font parser.

### What 393 KB buys us

[observed] FreeInk reports that its [Han compiler](https://font.ink/#compression)
shares recurring parts of Noto Sans CJK characters and their placements.
It can select different regional forms for the same code point. The
reader can look up widths before drawing, fetch just the blocks it needs
and rasterize in horizontal strips. The downloadable FreeInk Han v4 file contains
10,847 code points in 393,080 bytes. FreeInk reports 1.57 MB for a WOFF2
subset of Noto Sans SC covering the same codes with layout and hinting
removed. The compression changes outlines. FreeInk measured
[11.92% absolute change in pixel coverage](https://font.ink/#methods)
relative to source ink across four fitting sizes. That figure says
nothing about how often a reader misidentifies a character.

[observed] I checked the [v4 file](https://font.ink/web/FreeInkHan.inkfont)
with the decoder in [FreeInk's web kit](https://font.ink/web/freeink-han.js).
It returned a nonempty glyph record for every character in the twelve
labels. On [Exact's line-breaking corpus](https://github.com/expo/exact/blob/bfcfee394cdba8d74f86d71ad950f8de1fec6aa1/text/engine/tests/breaks.txt)
it missed seven distinct Han characters.

| Sample | Distinct Han characters covered | Missing occurrences |
| --- | ---: | ---: |
| Japanese | 454 / 454 | 0 / 1,336 |
| Chinese | 863 / 870 | 16 / 4,069 |
| Combined, counting shared characters once | 1,099 / 1,106 | 16 / 5,405 |

To repeat the count, take the text lines in the two `ja` and two `zh`
sections, skipping headers, comments and `=` results. Keep Unicode
`Script=Han` without normalization. Call the embedded WebAssembly
decoder's `glyph` for each code point with region 2 (`ja`) or 1
(`zh-Hant`, chosen for the Chinese excerpts). Count a hit only when the
pointer and record length are both nonzero. Disable system fallback.
The misses were `鄕 緖 淸 揑 弶 鵓 靑`, including the last character in
`故鄕`. This measures character coverage in four literary excerpts.
It cannot establish coverage of people's names or correct shaping.
The [reader's larger repertoire](https://font.ink/#engine) of 28,434 visible
characters in 1.10 MB includes other scripts. That figure does not
describe the file tested here.

### What carries over to Exact and Explain

[observed] The [experimental web loader](https://font.ink/web/) builds
a TrueType face on the main thread. I counted 4,655,228 bytes just for
the Japanese glyph outlines after reconstruction, including four-byte
padding. The small download does not imply a small runtime footprint.

[observed] The [general converter](https://font.ink/convert/) writes a different
format, v3. I ran its [compiler](https://font.ink/convert/compiler.zip)
locally with all characters on each of [Explain's six faces](https://github.com/ccheever/explain/tree/50e70d54898e7ed98dc7cb43012cd53559dbb7cc/font)
(five Explain Sans styles and Extra). Totals were 181,572 bytes for TTF,
106,720 for v3 and 67,488 for WOFF2. Brotli 1.2.1 at quality 11 on each
v3 file brought the total to 60,684 bytes. That saves 6,804 bytes over
WOFF2 before adding a decoder. The web kit only accepts its v4 Han file.

[inferred] Keep [Exact's existing font formats](https://github.com/expo/exact/blob/main/llp/1019-fonts.rfc.md).
Borrow FreeInk's [pixel comparison](https://font.ink/#distinct) for
small text. Compare the glyphs that should stay distinct at each size
and have readers inspect the close cases. Some matches are intentional.

[observed] I compared cropped grayscale masks within each of the six
faces using Pillow at every integer size from 8 through 24 px. The only
nonblank pair with identical pixels was the comma and the low single
quote. Both use the same
drawing in [Explain Sans](https://github.com/ccheever/explain/blob/50e70d54898e7ed98dc7cb43012cd53559dbb7cc/font/regular/marks.py)
and [Extra](https://github.com/ccheever/explain/blob/50e70d54898e7ed98dc7cb43012cd53559dbb7cc/font/extra/symbols.py).

## Confidence and next experiment

[observed] The sizes and coverage above are host measurements or estimates
except where attributed to FreeInk. Its [timings](https://font.ink/#bench)
are for ESP32 e-readers. We have no Exposé measurements of startup time,
peak memory or reading quality.

[inferred] Once we have a recovery screen, render the same translated
choices at the actual display scales with Exact and the main font service
unavailable. Compare masks with subsets first. If names are necessary,
add FreeInk Han and a conventional font covering the same characters.
Keep the font data in the recovery image and the decoder out of the
kernel. Retain the [source credits](https://font.ink/web/licenses.txt)
as described in [LLP 0158](./0158-derived-typeface-attribution.principle.md#the-principle).

Measure the whole image including code, peak scratch and cache bytes,
and time to the first readable choice. Try two names that differ only in
a character the font lacks, such as `鄕` versus `緖`. Switch regions on the
same string. Then remove the font file and try to restart.
Have native readers check the choices at both scales. If the owner cannot
distinguish the targets, or a failed decoder prevents restart, discard
that design. If all text is fixed, stop after the simpler comparison.
