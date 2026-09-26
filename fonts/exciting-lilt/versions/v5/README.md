# Exciting Lilt v5 — preserved drawing

The complete **0.005** candidate is frozen here before the v6 crossbar and
symbol pass: TTF, OTF, WOFF2, editable UFO, license, build and validation
reports, FontBakery output, and visual evidence. The exact drawing source is
in [source/build.py](source/build.py) and [source/terminals.py](source/terminals.py).
All original files are covered by [archive-manifest.json](archive-manifest.json).

[TTF](ExcitingLilt-Bold.ttf) · [v5 specimen](specimen.png) ·
[v4/v5 comparison](drawing-review-v5.png) · [original v5 README](README-original-v5.md) ·
[current candidate](../../README.md)

The source came from commit `73dd9ea60231e40f0ec7ba909e665b2bf71e5b3a`.
From the repository root, rebuild into a separate directory:

```sh
.venv/fonts/bin/python fonts/exciting-lilt/versions/v5/rebuild.py --out /tmp/exciting-lilt-v5-rebuild
```

The helper sets the frozen source's repository license path without changing
its bytes. The command reproduces the archived TTF, OTF, WOFF2, and UFO exactly.
The live `scripts/fonts/exciting_lilt/review_v5.py` targets these frozen fonts
and reproduces all six v5 review artifacts. The HTML and original README are
source snapshots whose relative links describe their original repository
location; the images and links above are the standalone historical proofs.

Supporting text in the proofs is **Exposure Sans V2, a modified version of
Inter** by Rasmus Andersson and The Inter Project Authors, copyright (c) 2016
The Inter Project Authors, SIL Open Font License 1.1. Lilt is original drawing
under the included MIT license. This archive records a candidate, not product
selection or owner approval.
