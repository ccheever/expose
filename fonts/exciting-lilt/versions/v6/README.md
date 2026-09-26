# Exciting Lilt v6 — preserved drawing

The complete **0.006** candidate is frozen here before the v7 spacing, e, f
and coverage pass: TTF, OTF, WOFF2, editable UFO, license, build and
validation reports, FontBakery output, and visual evidence. The exact drawing
source is in [source/build.py](source/build.py) and
[source/terminals.py](source/terminals.py). All original files are covered by
[archive-manifest.json](archive-manifest.json).

[TTF](ExcitingLilt-Bold.ttf) · [v6 specimen](specimen.png) ·
[v5/v6 comparison](drawing-review-v6.png) · [original v6 README](README-original-v6.md) ·
[current candidate](../../README.md)

The source came from commit `69dc378b3c42fd72857be59b369c7158eb8d617a`.
From the repository root, rebuild into a separate directory:

```sh
.venv/fonts/bin/python fonts/exciting-lilt/versions/v6/rebuild.py --out /tmp/exciting-lilt-v6-rebuild
```

The helper sets the frozen source's repository license path without changing
its bytes. The command reproduces the archived TTF, OTF, WOFF2, and UFO exactly.
The live `scripts/fonts/exciting_lilt/review_v6.py` targets these frozen fonts
and reproduces its v6 review artifacts. The HTML and original README are
source snapshots whose relative links describe their original repository
location; the images and links above are the standalone historical proofs.

Supporting text in the proofs is **Exposure Sans V2, a modified version of
Inter** by Rasmus Andersson and The Inter Project Authors, copyright (c) 2016
The Inter Project Authors, SIL Open Font License 1.1. Lilt is original drawing
under the included MIT license. This archive records a candidate, not product
selection or owner approval.
