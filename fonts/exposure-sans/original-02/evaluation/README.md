# Original 02 evaluation record

**Reporting correction, 2026-09-14:** all result JSON has been reanalyzed under the shared decisive-vote floor: at least 24 overall and a connected graph supported by at least 8 per edge. The design-only reports now set `ranking_identified: false`, with empty rankings and strengths. Raw votes and images are unchanged. These floors govern reporting; they are not a significance test.

This is a bounded visual screen of a new drawing, using Expose's actual
unhinted product rasterizer. It is not a human reading experiment or the full
multi-family, physical-device acceptance program in LLP 0160.

## Protocol

Two fresh Codex judge contexts independently inspected anonymous A/B cards.
Neither received the font identities or the other judge's responses. Each
pair appeared in both orders, shuffled with a recorded seed. Four questions
covered quietness while remaining readable, small-size word shapes, even text
color, and open counters/joins. Ties were explicitly encouraged when a visible
difference was unreliable. Identical-image controls and a deliberately
undersized reference checked abstention and attention.

The cards contain native raster pixels at aligned baselines and the same
subpixel phase, in both polarities. V2 uses `opsz` 14. Judges could inspect
crops or nearest-neighbor enlargements without resampling the underlying
letterforms. Image-viewer omissions were recovered with fresh crops; both
judges confirmed that both samples were visible before completing their votes.
No response treating a display omission as a font defect was retained.

Each round preserves:

- `blind/`: the anonymous PNG cards and judging instructions.
- `ballots.json`: the identity key, strings, sizes, font configuration and
  recorded input hashes; this file was withheld from judges.
- `judge-a.json`, `judge-b.json`: the actual responses and visible evidence.
- `votes.json`, `results.json`: mapped votes and the shared tournament
  aggregator's output, including controls.
- `design-votes.json`, `design-results.json`: the same analysis with the
  deliberately degraded candidate excluded from the aesthetic comparison.

Both judges passed every control in all three rounds: 48 identical-image
judgments were ties, and all 48 attention judgments favored the intact sample.
The judgments come from two contexts of the same model family. Repeated
questions, orders and passages are correlated observations, not independent
human participants.

## Preliminary x-height ladder

[The ladder](x-height/design-results.json) used corrected Regular drawings at
x-heights 520, 527, 535, 542 and 550, plus V2 and Original 01, at 12, 14 and
16px. It compared adjacent heights and each height against V2 on three training
lines. Twenty-four cards produced 192 raw judgments, including controls.

All **64 adjacent-height judgments tied**. Across actual typeface pairs there
were 149 ties and 11 decisive judgments. Four height candidates received two
preferences apiece over V2; 550 received one, and V2 received two over Original
01. Every decisive typeface preference came from judge A. This does not
identify a fine-grained x-height optimum; the tied candidates' order in the
Bradley–Terry output is now withheld by the reporting floor.

**535 was selected to match V2's 535.645-unit lowercase height.** The ladder
provided no contrary preference for a smaller height. Capitals remain 710 and
ascenders 734. The small training set was not reused for the final passages.

These are historical preliminary renders. The PNGs, responses and recorded
input hashes are preserved; not every intermediate candidate binary is
bundled. Subsequent compatibility and interpolation cleanup preceded the final
held-out rounds. The complete final family has a separate byte-for-byte
rebuild check; that claim does not extend to reconstructing every historical
ladder input from the final coordinate sources.

## Final held-out passages

[Passage one](heldout-1/design-results.json) uses 12, 16 and 18px;
[passage two](heldout-2/design-results.json) uses 14, 17 and 18px. Both compare
Regular 400 and Bold 700 in both polarities. The final variable font is tested
against V2, Original 01's actual static Regular/Bold files, and V2 matched to
Original 02's x-height and n vertical stem. Each passage contains ordinary
prose and everyday symbols; the second includes “Illinois”, “minimum”,
“little”, timestamps and a fraction.

The matched V2 settings use a size multiplier of 0.9987967183 and weights
398.45 / 701.184, with `opsz` 14. This matches two measured outline properties;
it does not claim complete perceptual equivalence of size or darkness.

| Comparison, both passages | Prefer Original 02 | Prefer reference | Tie |
|---|---:|---:|---:|
| Original 02 versus V2, nominal settings | 3 | 0 | 29 |
| Original 02 versus V2, size/stem matched | 3 | 0 | 29 |
| Original 02 versus Original 01 | 0 | 10 | 22 |

The held-out comparisons produced **80 ties and 16 decisive judgments**,
excluding controls. Judge B tied every actual typeface comparison. Judge A
found Original 02 slightly quieter than V2 in some Bold passages, but preferred
Original 01's lighter Bold for quietness and color; one passage also favored
Original 01's e/@ interiors. Those reservations are retained, not converted
into an overall victory for the revision. Judge A reported no unambiguous
glyph-specific defect. Order-swapped answers agreed throughout passage one;
passage two had two disagreements among 24 paired question judgments.

The revision therefore addresses the measured weight, geometry, spacing and
line-metric problems, and survives this limited visual screen. The evidence
does **not** establish an overall aesthetic or reading advantage over either
reference. The actual 1×/2× [product comparisons](../comparisons/index.html)
and [editable specimen](../specimen.html) are provided for the owner's judgment.

## Mechanical evidence

[Measurements](../measurements.json), [validation](../validation.json) and
[FontBakery reports](../fontbakery-summary.json) accompany the visual evidence.
They cover the final delivered files. Thirteen variable weights pass contour
checks, and the product counter probe covers 2,560 size/phase/polarity samples.
The tightest 12px Bold e improves from 1.218 to 1.955 pixel² of background.
This explains one concrete geometric improvement without overriding the
mixed visual preferences above.
