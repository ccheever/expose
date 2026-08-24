# N-BLACK rung 12: physical on-screen keyboard text input

**Date:** 2026-08-24 UTC
**Device:** N-BLACK (`003383658003733`, Nothing Phone (4a) Pro Black 12/256,
stock `2603231635`), Bones USB `2-1.2`
**Image:** `bootimg-exactphone-n-black-rung12-text-input-from-acm163-001`,
`boot.img` SHA-256
`815d308232597082b5ddef64df43805aaaf42f1decbbd58702e38f3cb7bd6c3e`
**Evidence:** `/Users/ccheever/n-black-rung12-001/runs/20260824T052613Z`
on Bones
**Result:** LLP 0157 rung 12 passed; exact stock restored
**Credit ceiling:** `stage0-noncredit` / `noncredit-diagnostic`; not LLP 0137
item 12, LLP 0147 `DeveloperPixelProof`, or LLP 0151 on-device credit

## Result

The owner tapped the Exact field, used the touch keyboard to enter `ada`,
deleted the last `a`, entered it again, observed final `ada` stable, and tapped
DONE. The authenticated order gate reached step 6 with one focus, four
insertions, one deletion, final value `ada`, and DONE completion.

Each accepted action produced a strict DRM-proven frame. The retained sequence
records the keyboard shown and the caret visible at indices
`0 → 1 → 2 → 3 → 2 → 3`. The owner thought the caret was visible but could not
recall it with complete certainty; the frame evidence independently proves the
caret layer and its advancement. The owner directly confirmed visible final
`ada` and the successful deletion/reinsertion sequence.

The run ended on exact stock build `2603231635`, slot `_a`, with
`sys.boot_completed=1`. N-BLACK-CASE remained untouched.

## Follow-up

The owner reported that the orange host-owned DONE control obscures the compact
keyboard. That layout defect is tracked in
`issues/20260824-stage0-done-overlaps-text-keyboard.md`; it does not erase the
completed authenticated transaction.

Key retained SHA-256 values:

- `acm.log`: `0d0af98d0011f80009f7cea77c4f4df91d516382e3a68017fce3a5d32e1267e4`
- `review.txt`: `5175ba688d73102cd395bc5e93a62524f00bcea39484c8a890ea2ff0e89bb30e`
- `preflight.txt`: `fef9ce9b193fa8a83bbbdecad44c91f8a333daafe904f9922a5cbb252d05c951`
- `postflight.txt`: `e546a8676264848e65c968ef2aca3b91a1f75317359df9ac64a3016ea284f159`
- `owner-observation.txt`: `63cb8555b83c6378d53380c873a06ec360976bbff4f84f6edc29cd9e80b0ec98`
