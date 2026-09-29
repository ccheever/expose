# Exciting Black v18

Install `Exciting-Black-v18.ttf` for desktop use. Use the WOFF2 for the web;
declare weight **900**, normal style, and `font-synthesis: none`. This release
keeps the Exciting Black family and PostScript names; use one installed revision
at a time. The comparison gives each version a separate CSS family alias.

The editable sources are in `Exciting-v18-sources.zip`. The v17 font and all of
its editable sources are preserved in `Exciting-v17-sources.zip`, verified by
`preserved-v17.json`. Lilt is a different face.

## Rebuild

Unzip into a new directory. The archived paths start at the repository root.
Python 3.9.6 and the pinned packages in `requirements-v18.txt` were used for
this release. The source manifest lists the SHA-256 of each archived file.

```sh
python3 -m venv .venv/fonts
.venv/fonts/bin/python -m pip install -r fonts/exciting/handoff/requirements-v18.txt
.venv/fonts/bin/python scripts/fonts/exciting/build_exciting.py all --id v18-rebuild
```

The resulting `fonts/exciting/build/v18-rebuild/Exciting-Regular.ttf` uses a
legacy intermediate filename; its internal name is **Exciting Black**,
`Version 0.180`. Compare its SHA-256 with `release-v18.json` alongside this
package (or `MANIFEST-v18.json` inside the archive). The generated UFO also
reproduces the archived `Exciting-Black.ufo` file for file.

Full native validation additionally requires the repository's Rust font
harness. Run the current checks listed in `fonts/exciting/README.md` from a
repository checkout. The source archive rebuilds the font without a Rust build.

## Use

Use at **17 logical pixels or larger**, for the rationed display roles in
LLP 0159. Use Exposure Sans for supporting copy and secondary actions. Choose
fallback for the whole string when Exciting does not cover its shaped text.
The font covers Latin-1 (except the default-ignorable soft hyphen), Latin
Extended-A, Romanian comma-below letters, selected dashes, arrows and symbols,
and 14 combining marks; this is not complete world-language coverage.

Native kerning is on by default. Display tracking is 0 through 24 logical
pixels, interpolates to −0.03em at 64, then stays there. Apply tracking between
shaped clusters, keeping combining marks attached.

Default `calt` now chooses capital forms from context: a raised colon after two
capitals or figures ("WARNING:", "ERROR 404:"), raised `¡ ¿` before an all-caps
word, a centred middle dot between capitals, and a wider word space between
capital words. Text keeps its text forms ("Note:", "¡Hola!"). Fences and
guillemets stay on the explicit `case` feature, because a one-sided context
could pair a raised parenthesis with a lowered one. `case` also applies the new
forms to a whole run. U+2010 and U+2011 map to the hyphen and U+2015 to the em
dash, so "Wi‑Fi" written with a non-breaking hyphen stays in Exciting.

Normal encoded glyphs fit the font's line metrics. Unusual combinations below
descenders and extra combining stacks can exceed them: reserve line height for
the actual ink and avoid clipping the text container.

Owner preference, physical-device review, native-language review and any
commissioned designer handoff remain separate from the automated release gates.

## Validation notes

All hard gates pass. FontBakery's side-caron check asks for visual review
because these outlines are decomposed; the ď/ľ/ť/Ľ proofs and shaping checks
cover their intended placement. Its tool-version check is the existing explicit
harness exemption, not a font failure. The unhinted 17-device-pixel e counter
is a 7px² advisory against the 8px² target; the required native vertical-fit
floor passes at 11px², and every fitted counter minimum matches or exceeds
v17's. [Full gate report](gates-full-v18.json), [raw FontBakery output](fontbakery-v18.txt)
and [validation](validation-v18.json) retain these details.
