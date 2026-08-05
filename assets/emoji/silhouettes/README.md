# Core 100 silhouettes

Per-glyph silhouettes for the Exposure Emoji Core 100, per
[LLP 0095](../../../llp/0095-exposure-emoji.rfc.md) and
[LLP 0161](../../../llp/0161-emoji-kit-tournament-and-silhouette-selection.plan.md).
Geometry and role tags only — **no colour, no gradients, no shading, ever**. The
material comes from `../reference/paint-kit-v1.svg` and is applied by the build.

## Two kinds of file, and why

| File | What it is |
|---|---|
| `face-kit.svg` | The shared feature library: heads, eye sets, brows, mouths (with full interiors), overlays, face hands. This is the highest-value artifact in the directory. |
| `emoji_<id>.svg` | One glyph. Faces are **compositions** — a handful of `<use href="#prim"/>` against the kit, plus at most one transform. Non-faces carry their geometry inline. |
| `index.json` | Per glyph: manifest id, priority rank, which primitives it composes, per-glyph notes. It references the manifest rather than duplicating it. |

**A face glyph will not render on its own in a browser.** That is deliberate, not
a bug: LLP 0095 specifies the head as *literally one asset* referenced by every
face rather than duplicated ~120 times, which is `PaintColrGlyph` in COLRv1 and
`<use>` here. External `<use>` references are blocked by browsers, so the build
inlines the kit. Use the tools below rather than opening the files directly.

## Tools

All in `../tools/`:

```
python3 build_core100.py      # composition table -> emoji_*.svg + index.json
python3 check_silhouettes.py  # hard-rule + budget + bbox gates
python3 build_sheet.py        # -> ../reference/core100-sheet.html
python3 probe.py OUT.html primitive[+head][@tx,ty,scale] ...   # inspect one primitive
python3 kit_sheet.py OUT.html # every primitive on a head
```

`build_core100.py` holds the composition table. Editing a face means editing one
line there, not editing an SVG.

## Budget interpretation

silhouette-v1 caps a glyph at 12 elements. For composed faces that is applied to
the **composition** (max observed: 6 `<use>`). The expanded element count is also
checked and reported; max observed is 10, so both readings pass.
