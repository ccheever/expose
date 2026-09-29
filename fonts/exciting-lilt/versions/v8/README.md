# Exciting Lilt v8 — preserved drawing

The complete **0.008** candidate is frozen here before the v9 colon, fence,
j and mathematics pass: TTF, OTF, WOFF2, editable UFO, license, build and
validation reports, FontBakery output, and visual evidence. The exact drawing
source is in [source/build.py](source/build.py) and
[source/terminals.py](source/terminals.py). All original files are covered by
[archive-manifest.json](archive-manifest.json).

[TTF](ExcitingLilt-Bold.ttf) · [v8 specimen](specimen.png) ·
[v7/v8 comparison](drawing-review-v8.png) · [original v8 README](README-original-v8.md) ·
[current candidate](../../README.md)

The source came from commit `60954d781f64c99cd105eb98b10281a3bd3bdbdb`
(its Lilt drawing files are unchanged since `b4c267f0`).
From the repository root, rebuild into a separate directory:

```sh
.venv/fonts/bin/python fonts/exciting-lilt/versions/v8/rebuild.py --out /tmp/exciting-lilt-v8-rebuild
```

The helper sets the frozen source's repository license path without changing
its bytes. The command reproduces the archived TTF, OTF, WOFF2, and UFO exactly.
The live `scripts/fonts/exciting_lilt/review_v8.py` targets these frozen fonts.
Run it with `--out` to check the six review artifacts in a separate directory:
the images and `drawing-review-v8.json` reproduce byte for byte. The one line
that differs is `harness_sha256` in `coherence-at-size-v8.json`, because the
font harness binary was rebuilt after v8 with small-text fitting (`f38e9f35`).
That fitting is opt-in per job, so the unfitted renders are pixel-identical.
The HTML and original README are source snapshots whose relative links
describe their original repository location; the images and links above are
the standalone historical proofs.

Supporting text in the proofs is **Exposure Sans V2, a modified version of
Inter** by Rasmus Andersson and The Inter Project Authors, copyright (c) 2016
The Inter Project Authors, SIL Open Font License 1.1. Lilt is original drawing
under the included MIT license. This archive records a candidate, not product
selection or owner approval.
