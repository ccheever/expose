# Original 03 review record

**Date:** 2026-09-14. **Conclusion:** both reviewing model families consider
the final drawings a credible multilingual candidate. This is qualitative,
unblinded review of rendered proofs. It is not a preference tournament,
native-reader acceptance, device assessment or system-font promotion.

## Reviewers and evidence

- **GPT/Codex:** a separate review agent, identified by its session as GPT-6;
  the exact deployment model ID was unavailable. Its complete responses are
  saved as `gpt-review.md`. The reviewer verified frozen input hashes and did
  not read the other model's review.
- **Claude Opus 5:** a real Claude CLI invocation using `--model opus` with
  read-only tools. Each raw response reports `claude-opus-5` as the main model.
  The CLI also reports a small auxiliary Haiku call; that is not counted as
  another reviewer. Exact prompts, raw JSON, extracted responses and empty
  stderr logs are preserved. Display Markdown removes trailing whitespace;
  raw JSON retains the exact response. No tool permission denial occurred.

Each round retains its exact PNG inputs and SHA-256 manifest. Rounds 2 and 3
also record the font hashes. The round-3 font hashes match the delivered
TTFs. The historical inputs are deliberately unchanged after corrections.

| Round | Received reviews | Result and action |
|---|---|---|
| 1 | [GPT](round-1/gpt-review.md), [Claude](round-1/claude-review.md) | Preserve Regular; correct Macedonian ѓ localization, Greek breathings, @ scale/density, Bold Ж/ж joins, italic џ tail and circumflex/tilde separation. Add native tagged-language, direct 02/03 Bold and multiline proofs. |
| 2 | [GPT](round-2/gpt-review.md), [Claude](round-2/claude-review.md) | GPT found no remaining material drawing blocker. Claude still found the U horn insufficient at 16–18px. Both supported the other corrections and documented accent-stack leading limits. |
| 3 | [GPT](round-3/gpt-review.md), [Claude](round-3/claude-review.md) | The U-specific horn projects farther right and 72 units higher, with 44 more advance units propagated to its composites. Both reviewers found the ư/u distinction adequate at 16–18px without a new collision or spacing defect. |

The final [compact horn proof](../vietnamese-horn-final.png) alternates correct
horned text and deliberately plain-u controls. It uses native Expose pixels,
both polarities, Bold and Bold Italic. The wider
[language ladder](../review-native-BoldItalic-light.png) includes 12–32px.
The [direct Bold comparison](../bold-02-03.png) demonstrates a less dominant
@ while retaining its inner eye; no general aesthetic win is inferred.

Claude questioned possible clipping in the 42px standalone Greek accent row.
The compositor for that proof pastes each complete glyph mask and asserts
that the whole mask fits the image. Inspection found no image-edge clipping;
these accent-only glyphs occupy a small fraction of the em. An additional
[220px proof with baselines](../greek-spacing-signs.png) makes their full
shapes explicit. It was added after the frozen round-3 review and is not
represented as independently reviewed. The [native Greek sheet](../greek-native-BoldItalic.png)
also includes capital breathing clusters and every added standalone sign.

## Limits retained

The reviewers differ on how much Vietnamese horn/stack detail survives at
12px. Treat 12px, and sometimes 14px, as a weak case for distinguishing these
small marks. Their agreement concerns the demonstrated 16–18px controls;
it does not establish every string or subpixel origin as equally legible.

The [multiline stress proof](../multiline-BoldItalic-light.png) shows crowding
at the retained 1.19em line box. **1.45em is the demonstrated starting point
for stacked-accent passages**, with adjustment for actual content. Matching
V2's line metrics does not eliminate that layout requirement.

Core Cyrillic coverage is explicitly defined in the family README; neither
all extended Cyrillic nor an optical-size axis is included. Default I/l
ambiguity remains a deliberate family choice; `ss01` offers distinct forms.
No native-language specialist or physical-device photo pass has been
completed. The bench had no verified camera setup, and the connected phone
was in another active hardware-testing lane. Those follow-ups are recorded
in the repository issue `20260914-exposure-original-03-device-and-language-review`.

Mechanical evidence is separate: [validation](../validation.json),
[source checks](../source-validation.json),
[standalone rebuild](../portable-build-check.json) and
[FontBakery summary](../fontbakery-summary.json). They do not turn the model
reviews into measured human reading-performance evidence. V2 remains embedded.
