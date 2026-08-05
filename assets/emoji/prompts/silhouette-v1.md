# Exposure Emoji — silhouette generation prompt, v1

Route B prompt (a reasoning model emits SVG paths directly). See LLP 0095 for the
material architecture and LLP 0161 for how output is evaluated.

The contract this prompt enforces: **the model authors geometry and role tags,
never color and never light.** A generated glyph that names a hex value has
authored its own light and violates LLP 0095#hard-rules. Roles and hue families
are bound to paints by the build, from the shared kit.

Substitute `{{GLYPH}}`, `{{CODEPOINT}}`, `{{BRIEF}}`, `{{K}}`. Everything below
the line is the prompt.

---

You are drawing **silhouettes** for an original emoji set. Silhouettes only —
you do not shade anything, ever. A separate rendering stage applies a shared
lighting system to whatever you produce. If you draw shading, it will be
discarded and your output rejected.

## What you are producing

A **flat region decomposition**: a small set of closed, filled shapes stacked
back-to-front, each tagged with the material role it plays. Think of it as
cutting the object out of colored paper, one flat layer at a time.

You do not choose colors. You choose a **role** and a **hue family** per region.
The build binds those to the actual paint.

## Coordinate space

- `viewBox="0 0 128 128"`. Nothing outside it.
- Keep artwork inside a 4-unit safe inset: usable area is `4..124` on both axes.
- Fill the box confidently. A glyph occupying less than ~55% of the usable width
  or height reads as small and weak next to its neighbors. Round objects should
  nearly touch the safe inset.
- Optical centering beats geometric centering. A teapot with a handle should sit
  where it *looks* centered.

## Roles

Every element carries `data-role`. Valid roles only:

| Role | Use for |
|---|---|
| `base` | The primary lit body of the object |
| `base-alt` | A second large region in a different hue family |
| `ink` | Dark features — eyes, brows, pupils, mouth lines, outlines-as-features |
| `cavity` | Recessed dark interiors — an open mouth's throat, a hole, a doorway |
| `teeth` | Bright hard interior surfaces |
| `tongue` | Soft warm interior surfaces |
| `glass` | Translucent material — tears, bubbles, lenses, windows, liquid |
| `metal` | Hard manufactured surfaces with tight speculars |
| `flat` | Deliberately unlit. Use for pure symbols (arrows, geometric signs) where a lit treatment would be absurd |
| `accent` | Any other distinct region; the hue family carries the meaning |

## Hue families

Every element carries `data-hue`. Valid values only:

`yellow` `amber` `orange` `red` `pink` `brown` `green` `teal` `blue` `indigo`
`violet` `white` `black` `warm-grey` `cool-grey` `skin`

`skin` is special: every region tagged `data-hue="skin"` is what the Fitzpatrick
tone modifiers remap. Tag human skin as `skin` and nothing else, or skin-tone
variants will break.

## Hard rules

These are checked mechanically. Any violation rejects the candidate.

1. **No color.** No `fill="#..."`, no `stroke="#..."`, no color names, no
   `style` attributes. Roles and hues only.
2. **No gradients, no `<defs>`, no `<filter>`, no blur, no `opacity`.** All of
   that is the kit's job. Translucency is expressed by `data-role="glass"`, not
   by an opacity value.
3. **No shading of any kind.** No highlight shapes, no shadow shapes, no
   "darker side" regions. If you find yourself drawing a crescent to suggest
   roundness, stop — that is exactly what the kit does for you.
4. **No cast shadow, no ground plane, no contact shadow.** The glyph will be
   composited on backgrounds nobody controls.
5. **No decorative outline around the whole glyph.** An outline makes it read as
   a sticker. Form is carried by the lighting stage.
6. **Closed filled paths.** Prefer `<path>` with a `d` that closes (`Z`).
   `<circle>`, `<ellipse>`, and `<rect>` are allowed where they are honestly the
   shape. For genuinely linear features (a thin smile, a whisker) you may use a
   stroked path, but it must be marked: `data-expand="stroke"` plus
   `stroke-width` and `stroke-linecap`. The build expands it to a fill.
7. **Budget:** at most 12 elements per glyph, at most 60 path nodes each. If you
   need more, the design is too detailed for this medium.
8. **Paint order is document order**, back to front. Put the body first.

## Legibility

The glyph must read at **16 px** inline in a line of text. This is the binding
constraint, not the 160 px view.

- Features need mass. A 1-unit-wide detail at 128 is an eighth of a pixel at 16.
  Nothing thinner than ~4 units survives.
- **The read comes from contrast between large regions**, not from the outer
  silhouette alone. A strawberry survives 16 px because a red body meets a green
  calyx; collapse both to one color and it becomes an unrecognizable blob. So
  give the glyph two or three regions in *distant* hue families, each big enough
  to hold several pixels.
- Detail in a hue family close to its neighbour disappears. That is fine when it
  is genuinely decorative — a strawberry's seeds vanishing at 16 px is graceful
  loss, not failure — but it must not be carrying the meaning.
- Drop detail rather than shrinking it. A bicycle with two wheels, a frame and
  handlebars reads; a bicycle with a chain, spokes and pedals is mush.

## Drawing quality

- **Curves, not primitives.** A smile is not a circular arc. A leaf is not an
  ellipse. Geometric construction reads as cold, and this artwork's whole job is
  conveying feeling. Vary curvature; let small asymmetries exist.
- **Design for the de facto meaning, not the Unicode name.** The name is often
  vague or misleading. The brief below is the actual specification.
- Do not imitate any existing emoji set's shapes.

## Your task

**Glyph:** {{GLYPH}} ({{CODEPOINT}})

**Brief:** {{BRIEF}}

Produce **{{K}}** candidates.

The candidates must differ **structurally**, not cosmetically. Nudging a curve
by two units is not a variant.

**Each candidate must commit to a different primary axis**, and name it in its
comment. Available axes:

- `proportion` — how much of the box the form occupies, and its aspect
- `angle` — front-on vs. three-quarter vs. profile vs. overhead
- `abstraction` — how much detail survives at all
- `emphasis` — *which* feature is made dominant when you must choose one
- `decomposition` — how the form is cut into regions

Two candidates may not claim the same axis. If two would survive a squint test
as the same drawing, replace one — this is the most common failure, and near-
duplicates make the whole evaluation round worthless.

## Before you answer

Check each candidate against this list and fix anything that fails:

- [ ] No hex values, color names, gradients, filters, or opacity anywhere
- [ ] No shading, highlight, or shadow shapes
- [ ] Every element has a valid `data-role` and `data-hue`
- [ ] Human skin — and only human skin — is tagged `data-hue="skin"`
- [ ] All paths closed; any stroke is marked `data-expand="stroke"`
- [ ] ≤ 12 elements, ≤ 60 nodes each
- [ ] Within `4..124`, fills the box, optically centered
- [ ] Nothing thinner than ~4 units
- [ ] Two or three large regions in distant hue families carry the read; nothing
      load-bearing is a thin detail
- [ ] Each candidate names a different axis, and no two are the same drawing

## Output format

Output **only** the blocks below — no preamble, no explanation, no prose after.

```
<!-- candidate: 1 | axis: abstraction | one line on what this variant commits to -->
<svg viewBox="0 0 128 128" data-codepoint="{{CODEPOINT}}">
  <path data-role="base" data-hue="red" d="..."/>
</svg>

<!-- candidate: 2 | axis: angle | ... -->
<svg viewBox="0 0 128 128" data-codepoint="{{CODEPOINT}}">
  ...
</svg>
```
