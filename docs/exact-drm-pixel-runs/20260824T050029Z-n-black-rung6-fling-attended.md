# N-BLACK rung 6: physical fling physics and elastic return

**Date:** 2026-08-24 UTC
**Device:** N-BLACK (`003383658003733`, Nothing Phone (4a) Pro Black 12/256,
stock `2603231635`), Bones USB `2-1.2`
**Image:** `bootimg-exactphone-n-black-rung6-fling-from-acm163-007`, `boot.img`
SHA-256 `4833ace5dae448ff1aee739ac25ef110ff91e09e7de92520fc90a1d639f9ce52`
**Evidence:** `/Users/ccheever/n-black-rung6-007/runs/20260824T050029Z`
on Bones
**Result:** LLP 0157 rung 6 passed; exact stock restored
**Credit ceiling:** `stage0-noncredit` / `noncredit-diagnostic`; not LLP 0137
item 12, LLP 0147 `DeveloperPixelProof`, or LLP 0151 on-device credit

## Result

The owner physically pulled down and released, then performed short, medium,
and long upward flicks before tapping DONE. The retained machine gate records
17 accepted downs, 71 moves, 17 ups, 13 physical fling begins, 632 post-release
frames, 13 settles, five nonzero coast distances, 29 overscroll stretches, and
eight spring-backs. The direct-scroll transaction and attended DONE completion
both passed.

The owner answered yes to visible coast/deceleration/stable stops, yes to
distinct short-versus-long behavior, and yes to elastic return, adding: “will
still need to tweak it but the basics are there.” The black screen occurred
only after DONE as the bounded candidate tore down; it was not the earlier
whole-viewport translation failure.

The accepted image captures release velocity before the DRM proof of the Up
frame and composites clipped row/text layers at a persistent display offset.
The background, viewport, and DONE control remain fixed even at the far scroll
bound. The run ended on exact stock build `2603231635`, slot `_a`, with
`sys.boot_completed=1`.

Key retained SHA-256 values:

- `acm.log`: `362bfb65c37965c802d6a20a81f4dc0737012c0d24e1ea6415bc98bd2a530d50`
- `review.txt`: `447bbe751322ea7abc4794adc0a78c72c1c72c4781314508243c416f8eccc8a4`
- `preflight.txt`: `13f963293ecd862731d90304df61bd2bd3180050524055914b96a87329bd4a3f`
- `postflight.txt`: `e546a8676264848e65c968ef2aca3b91a1f75317359df9ac64a3016ea284f159`
- `owner-observation.txt`: `d7484f86e79a1e974733914c999ac004fa2cb5ec0224892aa701ee5a341f593a`
