# Exposure Sans Original 03: visual review, round 1

**Reviewer:** Claude Opus 5 (`claude-opus-5`). If Anthropic models drew or built this font, this is not a review from a different model family.

**Scope:** An unblinded visual review of the 10 listed files only. I couldn't zoom or crop, so anything a few pixels wide (horns, breathing marks, tails) is judged at the size the sheets were rendered. This is not approval from a native reader, a human reviewer or a physical device. As asked, I left out the Uogonek gate and the pi/omega split.

## Material issues

1. **The Vietnamese ươ pair isn't shown working.** In both small light-on-dark ladders, at 12–18px, *Trường* and *ướt* look like "Truờng" and "uớt": I can see the horn on the o, but not on the u. Either the test string is misspelled, or the u's horn disappears or merges into the o next to it. The large sheets never set ươ at all (*những* only shows ữ on its own). ươ is the most common horn pair in Vietnamese, so drawing all 144 accented vowels doesn't yet show the language works.

2. **The polytonic Greek breathing marks can't be checked.** In *Ἀθήνη ... Ὀδυσσεύς ... Ἕλλην* (multilingual-Regular and -Bold), the marks are tiny ticks sitting well away from the capitals. I can't tell smooth from rough breathing. What I can see before Α and Ο looks more like a rough breathing, which would be wrong for those two words. Before polytonic support is claimed, this needs a large proof of ἀ ἁ ἄ ἅ ἆ ἇ and Ἀ Ἁ.

3. **The Macedonian italic ѓ may not match the local г.** In cyrillic-localization.png, the MK rows switch г to the ī-like form (*Беоīрад*). But *Ѓорѓи* looks the same as the default row, still a г with an acute. If so, г and ѓ are built on different shapes in the same Macedonian line. Please check this, and have a Macedonian reader confirm which б/г/д/п/т/ѓ alternates should apply to Macedonian as opposed to Serbian.

4. **The italic џ tail reads as a dot.** In the Italic and BoldItalic sheets, *џеб* looks like "ụеб": the centred tail is so short it looks like a dot below. The upright џ is fine.

5. **Bold ж clogs.** In "Важные" in the Bold and BoldItalic Cyrillic rows, ж is clearly the darkest spot in the line. Bold Latin looks even, but this Cyrillic letter doesn't.

6. **The @ sits high and large.** In shape-review.png, @ rises above 9, & and Q and doesn't sit down with them. In *billie@fieldnotes.email* it becomes the biggest and darkest shape in Bold and BoldItalic. Also, no proof shows the @ on its own at small light-on-dark sizes, and there is no Bold comparison with 02. So the brief's "refine Bold dense words and @" can only be judged as it looks now, not as an improvement.

7. **The Latin italic changes less than the Cyrillic italic.**
   - The Latin italic is basically a slanted roman plus a single-storey a and a descending f.
   - The footed l that the README claims isn't visible in "Il1" or "Illinois" at these sizes.
   - The Cyrillic italic, by contrast, uses full handwriting-style forms (и→u, т→m, п→n, д→g).

   That split is a normal convention, but the two scripts feel different. Separately, the default I and l differ only in height, so "Illinois" is still ambiguous unless `ss01` is on.

## Mapped characters versus real language support

- **Bulgarian:** covered by the basic alphabet, with no Bulgarian-specific forms. That's acceptable, but it's generic.
- **Belarusian:** ў doesn't appear in any proof.
- **Serbian and Macedonian italic:** the local forms only appear when the text is tagged with its language. Untagged Serbian text in the product will get the Russian forms.
- **Vietnamese and polytonic Greek:** see issues 1 and 2.

## Strengths

- **Regular is preserved.** In the dark 1× phone scene, Regular 03 looks the same as 02. That fits the brief, but it isn't evidence of improvement.
- **Cyrillic feels like part of the family.** Upright Cyrillic matches the Latin in stems and proportions. Ђ/ћ, Љ/њ, Ґ and Ї look plausibly drawn, not like Latin lookalikes.
- **Serbian and Macedonian italics:** real italic alternates for б, г, п and т shape correctly with explicit language tags, including the ш̄-like т.
- **Vietnamese on the large sheets:** stacked marks look consistently placed. Horns are attached, dots below sit in place, capital stacks aren't clipped, and italic accents follow the slant.
- **Monotonic Greek:** η and μ descend correctly, ς is distinct, υ is rounded and tonos placement looks reasonable.
- **Bold at small sizes:** Bold and BoldItalic stay readable light-on-dark at 12–18px in these unhinted renderings.
- **The README is candid** about scope, extended Cyrillic, the missing optical-size axis and what the evidence can't show.

## Evidence limits

- **Phone comparison:** Latin only, and nearly identical across 02, 03 and V2. It says nothing about which is better, or about the multilingual, Bold or @ work.
- **Ladders:** Bold and BoldItalic only. The labels show "?" where a separator should be, which is a bug in the proof tool, not the font.
- **12px Vietnamese:** marks such as *Nguyễn* and *Đặng* can't be told apart at these rasters. That's true of most unhinted fonts at that size.
- **Missing comparisons:** no Bold 02-vs-03 pair, no large Greek mark proof, and nothing from native readers.

## Verdict

This is a credible **candidate** for a multilingual milestone. The scripts are really drawn and fit together, and the Serbian/Macedonian italic forms work. It isn't ready to claim Vietnamese, polytonic Greek or Macedonian support yet. To get there:

- Fix or re-proof the ươ cluster.
- Make a large proof of the breathing marks.
- Settle the Macedonian ѓ.
- Lengthen the italic џ tail.
- Open up Bold ж.
- Decide where the @ should sit.
- Then get native-reader review.
