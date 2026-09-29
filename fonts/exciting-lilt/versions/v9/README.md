# Exciting Lilt v9 — preserved drawing

The complete **0.009** candidate is frozen here before the v10 weight pass:
TTF, OTF, WOFF2, editable UFO, license, build and validation reports,
FontBakery output, and visual evidence. The exact drawing source is in
[source/build.py](source/build.py) and [source/terminals.py](source/terminals.py).
All original files are covered by [archive-manifest.json](archive-manifest.json).

[TTF](ExcitingLilt-Bold.ttf) · [v9 specimen](specimen.png) ·
[v8/v9 comparison](drawing-review-v9.png) · [original v9 README](README-original-v9.md) ·
[current candidate](../../README.md)

The source came from commit `8b12f7da3c7e360ec24e61a840b62fab66c9afd7`
(its Lilt drawing files are unchanged since `d33c662f`).
From the repository root, rebuild into a separate directory:

```sh
.venv/fonts/bin/python fonts/exciting-lilt/versions/v9/rebuild.py --out /tmp/exciting-lilt-v9-rebuild
```

The helper sets the frozen source's repository license path without changing
its bytes. The command reproduces the archived TTF, OTF, WOFF2, and UFO exactly.
The live `scripts/fonts/exciting_lilt/review_v9.py` targets these frozen fonts.
Run it with `--out` to check its six review artifacts in a separate directory:
the images and `drawing-review-v9.json` reproduce byte for byte. The one line
that differs is `harness_sha256` in `coherence-at-size-v9.json`, because the
shared font harness binary has been rebuilt since v9 was proofed.
The HTML and original README are source snapshots whose relative links
describe their original repository location; the images and links above are
the standalone historical proofs.

Supporting text in the proofs is **Exposure Sans V2, a modified version of
Inter** by Rasmus Andersson and The Inter Project Authors, copyright (c) 2016
The Inter Project Authors, SIL Open Font License 1.1. Lilt is original drawing
under the included MIT license. This archive records a candidate, not product
selection or owner approval.
