# LLP 0155: Current Flagship Hardware, and Who Expose Is For

**Type:** Decision
**Status:** Active
**Systems:** Product, Positioning, Hardware, Device Fleet, Bring-Up
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-04
**Related:** LLP 0016, LLP 0059, LLP 0104, LLP 0117, LLP 0126, LLP 0133, LLP 0134, LLP 0138, LLP 0140, LLP 0151

## Summary

Two linked commitments, both stated by Charlie on 2026-08-04:

1. **Expose is for people who want an outstanding phone and do not want to be
   in the Apple ecosystem — mostly because they want more control over their
   own device.** Not people making a point of independence. Not people
   optimizing for cheap.
2. **Expose runs on the newest, most exciting Android hardware, and gets there
   quickly.** In Charlie's words: the project is only worth doing if we can do
   this. When the Pixel 11 ships, it immediately replaces the Pixel 10 Pro XL
   as the Pixel device we focus on — even if that is annoying.

## Who we are for

The target user already has good options and is choosing against them. They
would happily buy an iPhone on the merits and are declining for a reason —
usually that they want more say over what their phone does, what runs on it,
and what leaves it. They expect the hardware and the experience to be
excellent. Control is the reason they are shopping, not the product itself.

Two adjacent audiences that Expose is **not** primarily built for:

- **The independence-as-statement audience.** People for whom the point is
  that the software is free, and who will accept a worse phone to make that
  point. Their needs are real and Expose will often serve them incidentally,
  but they are not who the product is designed around, and their tolerance for
  rough edges must not be used to justify rough edges.
- **The cheapest-possible audience.** People choosing on price. Serving them
  pulls toward old and low-end hardware, which is the opposite of the
  commitment above.

This is a positioning statement, not a market-size estimate. It exists so that
future trade-offs — which device, how much polish, which corner to cut — get
resolved against a specific person rather than an average of everyone.

## Why hardware currency is a product requirement

An alternative OS that runs only on last year's phone reads as a hobby
project, whatever its technical quality. The audience above will not switch
to a worse-feeling device, and "it works great, on a phone from 14 months ago"
is a worse-feeling device to them. Being current is not a convenience or a
marketing preference; it is part of the thing being sold.

The practical consequence is more demanding than it sounds. Roughly a
flagship generation per vendor per year means the acceptable bring-up cost for
a new flagship is **months, not many months** — and it has to overlap the
device's commercial life, not follow it.

## The Pixel 11 call

Google's Made by Google event is **2026-08-12**, with devices on sale
**2026-08-20**: Pixel 11, 11 Pro, 11 Pro XL, and 11 Pro Fold, on the new
**Tensor G6**.

When it ships, the Pixel 11 Pro XL becomes the Pixel lane's focus device. The
Pixel 10 Pro XL (`Porcelain`, `Green` per LLP 0126) is not discarded — it
becomes a portability and regression witness, which is a genuinely useful role
under LLP 0140 — but it stops being the thing we are trying to make good.

The cost is acknowledged rather than minimized. A new Tensor generation means
a new display, touch, and GPU driver stack, and the LLP 0116 and LLP 0124
Pixel findings partially reset. Charlie accepted that cost explicitly.

The Nothing lane is unaffected in the near term. Nothing has confirmed no
flagship for 2026; the Phone (4a) Pro from March 2026 remains the current
a-series part, so `N-CLEAR` stays current hardware on its own terms.

> **Sequencing clarified 2026-08-05.** Charlie: "right now Nothing Phone is our
> primary target. if we can get things to work we'll look at pixel." Nothing is
> primary; Pixel is sequenced behind it. This does not weaken the commitment
> above, and the two are compatible today for a specific reason worth stating
> so it is not rediscovered as a contradiction: the Nothing 4a Pro **is**
> current hardware, with no successor expected before roughly March 2027. If
> that stops being true — a Nothing successor ships, or the Nothing lane runs
> long enough that the 4a Pro ages out — "Nothing primary" and "newest exciting
> hardware" start pulling against each other, and this Decision's commitment is
> the one that governs. Charlie also deferred investigating Pixel 11 purchasing
> and bootloader-unlock status until after the 2026-08-12 announcement.

## What this actually changes

The real consequence is not which phone sits on the bench. It is that
**bring-up speed becomes a first-class product requirement.**

If bringing up a new flagship costs six months, Expose can never be on current
hardware, and by the commitment above the project is not worth doing. So the
work that makes the second device cheap — the reusable hardware layer sketched
in LLP 0133's "longer view," the portable-core invariants of LLP 0140, the
abstractions that let Exact reach a panel through generic Linux interfaces —
stops being architectural hygiene and becomes the thing that decides whether
there is a product.

Concretely, when a bring-up problem can be solved either by a device-specific
fix or by a generalizable one at comparable cost, this Decision prefers the
generalizable one, and the difference in cost that justifies the
device-specific shortcut is smaller than it was yesterday.

The 2026-08-04 D3 result is a useful early data point in both directions. The
Exact-to-DRM/KMS chain that lit the RM69260 is generic Linux graphics and
should largely carry to a new device. The two findings that unblocked it — an
unloaded i2c module and a bad emission oracle — were entirely device-specific
and cost roughly 150 experiments to locate. Cutting that second number is the
work this Decision is really about.

## Tensions recorded, not resolved

- **Against single-lane focus.** LLP 0138 and LLP 0151 concentrate effort on
  one credited lane. Chasing a new flagship each year pulls the other way.
  This Decision states the destination; it does not authorize splitting
  attention today, and LLP 0151's credited-pixel boundary still names
  `N-CLEAR` alone.
- **Against Qualcomm concentration.** LLP 0059 prefers the Qualcomm/Adreno
  path, where Mesa support is mature. Tensor is a Samsung-derived SoC with
  PowerVR graphics — a harder target on the merits. "Newest and most exciting"
  and "cheapest to bring up" are not the same axis, and this Decision picks
  the first.
- **Bootloader unlock is a standing existential dependency.** Every commitment
  here assumes the current flagship can be unlocked. That should be verified
  per generation rather than assumed; if a generation closes it, this Decision
  needs revisiting rather than reinterpreting.

## What this does not do

It does not authorize purchasing, flashing, or any device action. It does not
change the credited-pixel boundary, any evidence contract, or any safety gate.
It does not retire the Nothing lane, change LLP 0104's bars, or reorder the
LLP 0136 launch ladder. It sets who the product is for and what hardware it
has to run on.

## Status

`Active` records Charlie's decision. This is a direct owner Decision recorded
by an agent as editor under LLP 0151's rule for agent-recorded Decisions; the
source authority is Charlie's product-direction instruction in the retained
project conversation on 2026-08-04.
