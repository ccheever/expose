# Exposure Sans Original 03: visual review, round 2

I read the README and all 11 PNGs at full size; I didn't need specimen.png. This review is unblinded and only compares against round 1. Nothing here stands in for a native reader or a physical device, and it says nothing about the mechanical checks.

## Corrected

- **Greek breathing marks: fixed.** In Regular and BoldItalic, ἀ now clearly has the smooth mark and ἁ the rough one. The three test words are right:
  - Ἀθήνη and Ὀδυσσεύς take the smooth breathing.
  - Ἕλλην takes the rough breathing with an acute.

  Breathing plus acute or grave sits side by side, and the perispomeni stacks above the breathing. On capitals, the marks sit before the letter without touching it, in italic too. The iota subscript in ᾳ/ᾷ and the spacing ᾿ ῾ look fine.
- **Macedonian ѓ: fixed.** In the mk rows, г uses the footed ī form, and ѓ uses the same body with an acute instead of the bar. The precomposed ѓ and г + combining acute look identical at every size, in Italic and BoldItalic. The sr rows keep the default г + acute for ѓ. Serbian doesn't use ѓ, so that's harmless. Whether Macedonian readers prefer the acute replacing the bar is a question for the limits record, not a drawing defect. At 12px the acute shrinks to almost a dot, which is a raster limit.
- **Bold Ж/ж: fixed.** The joins now have visible gaps. In Важные, ж is no longer the darkest spot at display size or at 18–32px. At 12–16px Жж still fill in, which is expected for a letter this heavy with this many strokes.
- **@: fixed.** In Bold and BoldItalic, @ now tops out level with 9, & and Q, and its inner eye stays open. The 02/03 Bold sheet shows this best: at 14–18px the 02 @ dominated *marin@quiet.example*, while the 03 @ sits inside the word. At 12px both are blobs.
- **Circumflex + tilde: fixed.** In ễ ẫ ỗ the two marks are clearly apart at display size and still readable at 18px. They merge at 12–14px, which is raster.
- **Missing evidence: now supplied.** Bold 02-vs-03, language-tagged sr/mk proofs at 12–18px in both polarities, multiline leading proofs and a Belarusian sample are all there. The breve on ў/Ў clears.

## Remaining

1. **The ư horn gets lost at text sizes. This is still material for Vietnamese.** The plain-u spellings (uơ, uo, UƠ, Truờng, uớt) are deliberately wrong controls, not typos.
   - **Display size:** they show the encoding is right. ư carries an attached horn and u doesn't, so the round-1 symptom wasn't a misspelled test string.
   - **The symptom is still there, though:**
     - In the Bold and BoldItalic native ladders, Trường and Truờng look the same at 12–18px, and so do ướt and uớt.
     - At 24–32px I can only tell them apart by comparing them side by side.
     - In the BoldItalic multilingual ladder at 18px, *Trường* and *ướt* still read as "Truờng" and "uớt", while the ơ horn in *phở* stays visible from 14px.
   - **Why:** the same rasterizer keeps the ơ horn, so this isn't just a raster limit. The ư horn is a small spur off the top of the stem and sticks out less than the ơ horn does from its bowl.
   - **Suggested fix:** the geometry wasn't changed, so the new proof confirms the problem rather than fixing it. Make the ư horn stick out further right and higher, closer to the ơ horn, then re-run the same controls. 12px may stay a raster limit, but 16–18px should hold.
2. **The italic џ is better and now only a minor issue.** The tail is longer and attached. At display size it's distinguishable from the ụ control by that attachment and length. In the BoldItalic ladders the two still differ by only a pixel or two. In the tagged 16–18px lines, *џеб* reads as џ. ụ never appears in Cyrillic, so the risk in real text is low. Lengthening the tail a little more is optional.
3. **Accent stacks touch at 1.19em leading. This is documented, not a glyph defect.** In BoldItalic at 12–18px, the descenders of *gypqj* touch the stacked Vietnamese capitals on the next line; at 1.45em everything clears. The README already says this. In practice, multiline Vietnamese UI text with accented capitals needs more leading than the line box inherited from 02.
4. **Small evidence gaps.**
   - Capital Greek breathing clusters appear only at display size.
   - Of the new spacing accents, only ᾿ and ῾ are shown.
   - The round-1 note about I and l looking alike (*Illinois*) is unchanged; it wasn't part of this set of fixes.

## Verdict

Original 03 is now a credible **candidate** milestone for:
- the Bold refinement,
- core Cyrillic, including Serbian/Macedonian italic forms when the text is language-tagged,
- modern and polytonic Greek, as far as these proofs can show.

I found no malformed glyphs. Vietnamese is correctly encoded and its accent stacks are well placed at display sizes. I would still hold back the claim of Vietnamese support at text sizes until the ư horn survives at 16–18px the way the ơ horn does.
