# Exposure Sans Original 05

A new candidate in the quiet original sans family. It smooths the heavy
`s/S` and `§`, draws a short foot on the default upright `l`, and moves the
capital `Ľ` caron into the space above its arm. The previous
[Original 04](../original-04/README.md) sources and binaries are preserved.
This is an original drawing under the [MIT license](LICENSE.txt), with no
third-party font outlines in its source or build.

[Download the family and editable sources](ExposureSansOriginal-05.zip) ·
[Curves](curves-04-05.png) · [Italic curves](curves-italic-04-05.png) ·
[Character distinctions](distinctions-04-05.png) · [Reading](reading-04-05.png) ·
[Native upright](native-04-05.png) · [Native italic](native-italic-04-05.png)

## Drawing changes

**Curved pockets in the heavier weights.** Bold `s/S` had internal shelves
and tiny direction reversals that became conspicuous in ordinary words such
as “Settings,” “Messages,” and “System status.” The new curves replace those
corners with rounded transitions. Regular's `s/S/§` drawings, outer bounds,
advances and mark anchors stay put; the Bold correction interpolates into
Medium and Semibold. The same revision reaches italic, accented and Cyrillic
forms, including the separately drawn cedilla bodies. `§` receives the same
cleanup in its upper/lower pockets and central counter. Ink area changes by
about 1.2–1.9% in the five heavy bodies, a local redistribution rather than
a new overall weight.

**An inset capital caron.** `Ľ` previously placed its mark beyond the end of
the horizontal arm and added 97/118 units to the Regular/Bold advance. The
mark now sits beside the stem above the arm, and `Ľ` has `L`'s advance in all
styles. The mark itself is unchanged. Uppercase accent attachment follows
`L`, and NFC/NFD spellings shape equivalently.

**A restrained default upright lowercase l.** A 64-unit curved return makes
`l` more distinct from `I` in “Illinois,” “Illiana,” and ordinary identifiers.
It is shorter than the pre-existing alternate. Upright `ĺ/ļ/ľ/ł/ŀ/ḷ/ḹ` inherit
the body or receive the same drawing, with their appropriate spacing. The
default `l` advance changes from 250 to 282 in Regular and 294 to 330 in Bold.
Text containing it can therefore set slightly wider. The side-caron form
already needs more room for its mark and keeps its existing advance.

The existing `ss01` feature still maps `I → I.ss01` (barred capital I) and
`l → l.ss01` (the longer footed lowercase alternate). Both alternate drawings
are unchanged. Italic already uses that footed `l` body by default and keeps
its existing drawing and spacing.

## Use and scope

Eight static styles are available as TTF, OTF and WOFF2: Regular, Medium,
Semibold, Bold and the four matching italics. Separate upright and italic
variable TTF/WOFF2 files cover `wght` 400–700. The family is named
**Exposure Sans Original 05**, version **0.005**, so it coexists with 04.

```css
@font-face {
  font-family: "Exposure Original 05";
  src: url("ExposureSansOriginal05-Variable.woff2") format("woff2");
  font-weight: 400 700;
  font-style: normal;
}
@font-face {
  font-family: "Exposure Original 05";
  src: url("ExposureSansOriginal05-Italic-Variable.woff2") format("woff2");
  font-weight: 400 700;
  font-style: italic;
}
```

All styles retain 1,093 mapped characters: Latin/Vietnamese, modern and
polytonic Greek, and the documented core Cyrillic set. X-height 535, capitals
710, ascenders 734, the 953/−237/0 hhea/typo line metrics, kerning, features,
and 2,640-unit tabular clocks are unchanged. Static TTFs are autohinted;
variable files are unhinted. The product renderer ignores those hints.

## Evidence

- [Source checks](source-validation.json) exercise integer geometry,
  compatible masters, detached accent clearance, the inset caron, inherited
  bodies and the absence of direction reversals in the heavy `s/S` pockets.
- [Revision audit](revision-validation.json) identifies every direct edit and
  composite descendant, confirms 04 source preservation, and checks that
  other glyphs, kerning, groups, feature code and alternate drawings stay fixed.
- [Full validation](validation.json) covers all 28 binaries, coverage,
  canonical normalization, mark stacks, Serbian/Macedonian localized forms,
  1,440 tabular times and 169 tabular pairs per style, 26 variable outline
  instances and 13,312 counter renders, including the revised `§` counter.
- [Webfont equivalence](webfont-validation.json) checks that all ten WOFF2
  files retain their TTF's exact outline coordinates, advances, names, layout
  and variation data, including both variable families.
- [Portable build check](portable-build-check.json) records all 28 files
  rebuilding byte for byte from the four authoritative UFO masters and two
  designspaces in an extracted-package layout outside the repository.
- [Proof metadata](comparison-04-05.json) records font/harness hashes and 192
  native renderer comparisons at 12, 14, 16 and 18px in both polarities.
- [FontBakery](fontbakery-summary.json) reports the same counts as 04:
  TTF 490 passes/20 warnings, OTF 418/8, variable 154/3. All 18 failures are
  the repository-pinned tool's version freshness check. There are no
  font-data failures or errors; the soft-hyphen, side-caron and contour-count
  warnings remain visible in the complete reports.

These are qualitative drawing judgments and engineering checks. They do not
establish faster reading, native-reader approval or physical-device
acceptance. The product continues to embed its existing font; this candidate
does not accept or promote the Draft font RFC.

## Sources and reproduction

The [four UFO masters and two designspaces](sources/) are authoritative.
[derive_from_04.py](../../../scripts/fonts/exposure_original_v5/derive_from_04.py)
records the one-time drawing derivation in [derivation-report.json](derivation-report.json).
Rerunning it overwrites the 05 UFOs; normal rebuilds only read them.

```sh
.venv/fonts/bin/python scripts/fonts/exposure_original_v5/source_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v5/revision_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v5/build.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v5/validate.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v5/compare_04_05.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v5/fontbakery_check.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v5/package.py
```

The archive includes the compiler and exact dependency versions. See
[REBUILD.md](REBUILD.md) for the standalone build.
