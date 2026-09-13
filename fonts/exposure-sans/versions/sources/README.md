# Pinned italic source

`ExposureSans-UpstreamItalic.ttf` is derived from **Inter**, © 2016 The Inter
Project Authors, created by Rasmus Andersson and contributors, under SIL OFL
1.1. Keep the adjacent [OFL.txt](OFL.txt) with this file.

This is the existing genuine italic from the local Exposure Sans source
build, copied from `fonts/exposure-sans/build/ExposureSansVariableItalic.ttf`
on 2026-09-12. It is pinned here because that generated build directory is
ignored and a fresh upstream checkout is not an immutable build input.
The exact upstream commit of that historical local build was not recorded;
the binary's SHA-256 is the reproducible input identity:

`4608fb1115171bb4298603b92f9fa8bcd9b6c433d0b569966e137cafd2448050`

The source is 909,812 bytes, with 2,903 glyphs and 2,816 cmap code points. It
contains Inter's italic outlines, variation data, and OpenType features;
it is not an electronically slanted upright. The V4 builder applies the same
proportional scale and source optical-size remapping used for upright V2,
then adds V4's spacing and caption treatment. No Apple font data is used.

The upright input is the preserved `../ExposureSans-V2.ttf`; its immutable
hash and this italic hash are checked before every V4 build. See
[the V4 notes](../V4.md) and `scripts/fonts/build_exposure_v4.py` in the repo.
