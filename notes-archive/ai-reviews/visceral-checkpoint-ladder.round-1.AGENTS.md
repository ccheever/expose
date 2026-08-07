# Review: LLP 0157 — The Visceral Checkpoint Ladder

**Reviewer:** Codex

**Date:** 2026-08-07

**Document reviewed:** `llp/0157-visceral-checkpoint-ladder.plan.md` at
Expose commit `3be0f9977a102f750e5c81323fba226110cbbaab`

## Overall assessment

Yes: the ladder remains a good product and sequencing idea. Its central bet
has now been validated three times. Real touch, real text, and felt haptics
created crisp human checkpoints while also forcing the implementation to
separate synthetic input from genuine ABS_MT input, software-complete haptic
writes from physical motion, and a stock control from an Exact-triggered
pulse. That is exactly the kind of epistemic improvement the Plan promised.

The current order is convincing through Glyph and the beginning of scrolling.
After that it should be treated as a prioritized backlog, not a credible
strict sequence. Rungs 5–13 mix product moments, platform prerequisites, and
long-term trophies; their costs and dependencies are still too uncertain to
justify a single linear ordering.

## Strengths

1. **The physical oracle is doing real work.** The haptics investigation is a
   strong validation of the method: machine-positive but unfelt paths were not
   accepted, zero-input windows were not confused with physical negatives,
   and the final result required machine and owner evidence in the same run.
2. **Small rungs reduce ambiguity.** Splitting tap from haptic feedback was the
   right choice. It let one subsystem succeed without disguising the other's
   failure.
3. **Glyph remains a sensible next trophy.** Its inventory is unusually mature,
   and the success condition is appropriately narrow: light something, then
   turn it off, without reproducing Nothing's animation stack.
4. **Camera, modem, and full GPU work are correctly deferred.** They are poor
   early sources of momentum relative to their cost.
5. **Governance is explicit.** Attended evidence and destructive persistence
   are correctly distinguished from routine reversible work.

## Concerns

### 1. Rung 4 is several rungs disguised as one

“Fling scroll at 120 Hz with real physics” combines continuous multitouch,
move-event routing, event coalescing, a live render loop, frame pacing, scroll
state, kinetic physics, and 120 Hz presentation. A failure would not have the
cheap diagnostic oracle the Plan says it values.

Split it into at least:

- **4a: direct manipulation.** A list follows a held finger continuously and
  visibly, first at a measured stable rate.
- **4b: release and coast.** The list continues with deterministic
  deceleration and stops correctly.
- **4c: 120 Hz proof**, only if 4a/4b are not already proven at 120 Hz.

Sixty-hertz correctness before 120-hertz performance would be a useful cheap
falsifier, not a retreat from the performance thesis.

### 2. The ladder mixes an experience track with a viability track

Glyph, scrolling, sound, and an app are sensory/product moments. Wi-Fi,
persistent boot, and suspend/wake are platform viability. A single list makes
it look as though one should stop while the other waits.

Keep the visceral ladder, but add a parallel **viability spine**:

1. reproducible known-good image construction and installed-build module
   closure;
2. persistent rootfs/cold boot;
3. power and thermal sanity without diagnostic rail forcing;
4. suspend/wake and state retention.

This spine can advance in parallel and impose gates before multi-week product
work. Suspend is strategically too important to remain merely rung 10 even if
its attended trophy stays there.

### 3. The known-good workaround is carrying too much weight

Starting from ACM-163 was unquestionably correct for touch and haptics. It also
revealed that the rung-1 build regression and the acknowledged module-archive
mismatch are now foundational debt. More features on the same noncredit image
line can demonstrate product ideas, but they do not improve reproducibility or
the claim boundary.

Before investing weeks in Wi-Fi, keyboard, or audio, add a consolidation gate:

- reproduce the known-good image from a clean documented build;
- fix or explicitly retire the initramfs regression path;
- acquire exact-build modules where the next rung depends on them; and
- decide when successful Silver diagnostics must transfer to the credited
  lane.

### 4. Later ordering has false precision

The “week” and “weeks” estimates for keyboard, Wi-Fi, and sound are not yet
comparable. Each can hide a vendor-firmware or policy dependency. Re-estimate
the remaining ladder after Glyph and again after direct manipulation instead
of preserving the original order by inertia.

In particular, sound may be a better visceral checkpoint than Wi-Fi if basic
PCM proves cheap. Conversely, an on-screen keyboard may be much larger than
“week” once focus, selection, composing, and text editing are included.

### 5. Some success conditions need sharpening

- “Device is on the network” is machine-useful but not very visceral. Prefer a
  changing network value visibly rendered in Exact.
- “Something that feels like a real app” is a scope magnet. Name the actual
  surface and its pass condition before starting it.
- The open-questions list is stale: the haptics and Glyph identity questions
  are now answered and should move to a resolved-findings section.
- Glyph's “days after inventory” wording is stale because inventory is done;
  the exact-build module acquisition is now the named readiness variable.

## Recommended revision

Keep Glyph next. Then use this provisional experience sequence:

1. Glyph lights and returns to off.
2. A list tracks a held finger continuously.
3. Release produces deterministic fling/deceleration.
4. Prove the same interaction at measured 120 Hz.
5. Re-estimate sound, local text entry, and Wi-Fi from fresh evidence.
6. Build one named app-like surface; use networking only if that surface needs
   it.

Run the viability spine in parallel, with a hard consolidation review before
starting any estimated multi-week rung. Keep camera and modem last.

## Process improvements

Two additions would make the ladder materially stronger:

1. Give every rung three evidence columns: **machine chain**, **human oracle**,
   and **likely false-positive trap**. For touch these were ABS_MT → Exact →
   frame, visible count, and synthetic activation. For haptics they were Exact
   commit → RTP start/stop, felt click, and stock-control/no-input confusion.
2. Estimate **attended runs**, not only elapsed engineering time. Owner presence
   is the scarce resource. Each rung should state how many attended decisions
   it expects and what must be host-validated before requesting one.

A small “readiness card” per rung—lineage, prerequisites, bounded mutation,
abort condition, machine proof, physical proof—would also prevent another
case where several iterations target code that never executes.

## Open questions

1. Is this primarily a momentum ladder or the shortest route to a usable daily
   device? The answer determines how early persistence and suspend move.
2. May Glyph proceed as another Silver noncredit diagnostic, or should exact
   `2601281407` module closure be a gate?
3. Should scrolling prove correctness at 60 Hz before performance at 120 Hz?
4. What specific surface will define “feels like a real app”?
5. Is basic speaker PCM likely cheap enough to move ahead of Wi-Fi?
6. At what point must the ACM-163 lineage be rebuilt reproducibly rather than
   extended again?

## Verdict

Keep the Plan and keep Glyph next. Revise the middle: split scrolling, add a
parallel viability spine, install a reproducibility/claim-boundary gate before
multi-week work, and re-estimate after the next two physical checkpoints.

## Owner direction and disposition — 2026-08-07

Charlie accepted that independent work can proceed in parallel but chose one
owner-facing track for personal focus rather than a separate viability spine.
Product moments and platform-viability work therefore share one prioritized
todo list. The first incomplete item is the default focus, while blocked or
lower-leverage items may be skipped and independent items may advance in
parallel. Evidence and status return to the same list.

The revision adopts the review's substantive middle changes within that
single-track model: scrolling is split into direct manipulation, fling, and a
separate measured-120-Hz checkpoint; clean build reproduction is an early
rung; persistence, power/thermal sanity, and suspend/wake are mixed into the
main ordering; later success conditions are narrower; and the list is to be
re-estimated after every one or two physical checkpoints. The proposal for a
second owner-facing viability spine is intentionally not adopted because its
coordination cost would work against the owner's focus model.
