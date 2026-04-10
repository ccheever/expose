# LLP 0088: Non-Qualcomm Device Support Blockers

**Type:** Research
**Status:** Draft
**Systems:** Device Support, Telephony, Camera, Graphics, Distribution
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-10
**Related:** LLP 0002, LLP 0018, LLP 0019, LLP 0054, LLP 0058, LLP 0059

## Summary

Expose can scale beyond Qualcomm, but not by pretending the blockers are evenly distributed.

The major blockers for non-Qualcomm support are not primarily the compositor or the GPU API. They are:

1. **modems**
2. **camera ISP pipelines**
3. **power management maturity**
4. **carrier certification economics**

This document recommends solving the problem by decomposing "broader support" into explicit tracks:

- **technical viability** for non-Qualcomm devices
- **daily-driver viability** for community or supported tiers
- **commercial viability** for anything claiming broad carrier support

The practical answer is not "support most Android phones soon." It is:

- ship a strong Qualcomm-first product
- run one deliberate non-Qualcomm expansion program at a time
- use device tiers honestly
- treat certification as a separate business program rather than hiding it inside technical optimism

## Problem

The phrase "broad device support" compresses several very different problems into one slogan.

### GPU portability is only part of it

Mesa and Vulkan help a great deal:

- Turnip makes Qualcomm plausible
- PanVK may eventually unlock a large Mali class
- other open GPU paths may improve over time

But a device with a working GPU is still not a viable phone if:

- calls do not work reliably
- VoLTE is absent
- camera preview/capture are poor or missing
- suspend/resume burns battery
- carrier features fail in real networks

### Non-Qualcomm means at least three independent expansion problems

#### 1. MediaTek-class modem problem

Without a working MediaTek modem story, Expose remains effectively Qualcomm-centric.

#### 2. Non-Qualcomm camera problem

Without a workable camera pipeline beyond the current narrow target set, device support remains shallow even if the shell and apps run.

#### 3. Certification problem

Even if a community device works technically, that does not mean:

- VoLTE works on all carriers
- emergency calling is acceptable for a consumer claim
- the device belongs in a high-confidence supported tier

These are different kinds of support and should not be conflated.

## A more honest model

Expose should separate device ambition into three questions.

### Question A: Can Expose boot and render well on this SoC family?

This is mostly a kernel, display, touch, and GPU question.

### Question B: Can Expose be a real phone on this SoC family?

This requires:

- modem data
- calls
- SMS
- audio routing
- suspend/resume
- at least a minimally acceptable camera path

### Question C: Can Expose responsibly claim this family as broadly supported?

This requires:

- release-to-release maintenance confidence
- documented firmware/legal path
- carrier behavior that is not obviously broken
- a realistic maintainer and testing story

Most non-Qualcomm discussions fail by jumping from A to C.

## Where the real blockers live

### 1. Modems

The hardest strategic blocker is not GPU portability. It is modem portability.

Why:

- the modem path is safety- and trust-critical
- voice and data are mandatory for "phone" quality
- vendor protocols are often undocumented
- VoLTE is required in practice

For broader support, a non-Qualcomm modem story must exist in one of three forms:

1. native open driver path
2. vendor partnership/documentation path
3. tightly bounded compat fallback path

If none exists, the family is blocked regardless of how good the shell feels.

### 2. Cameras

Camera support is the second major blocker because camera quality is both:

- a systems integration problem
- a product perception problem

A technically functional but poor camera path can still make the phone feel unfinished.

For non-Qualcomm families, Expose needs at least a tiered answer:

- Tier 1: deep native camera
- Tier 2: acceptable native preview/capture
- Tier 3: compat fallback with explicit quality caveats

Without even Tier 2, broader support is mostly nominal.

### 3. Power and thermal tuning

Each new SoC family carries real power work:

- suspend/resume
- runtime PM
- thermal behavior
- modem sleep behavior

This is not accidental polish. It is what separates "boots and renders" from "can live in your pocket all day."

### 4. Certification and support claims

Certification is not solvable by engineering alone.

For many devices, the honest answer will be:

- technically works
- community-usable
- not commercially certified

That is acceptable if it is reflected in tiers and messaging.

## Candidate solution paths

### Path A: Qualcomm-first for product, community-everything-else

Pros:

- highest focus
- lowest core-team surface area

Cons:

- risks stagnating into a Qualcomm-only platform
- pushes wider viability onto community goodwill alone

### Path B: One deliberate non-Qualcomm expansion track at a time

Pros:

- realistic
- forces clear success criteria
- teaches the team what truly generalizes

Cons:

- slower headline expansion
- requires disciplined prioritization

This is the recommended path.

### Path C: Compat-heavy broader support

Pros:

- can unlock devices faster
- may bridge over missing modem or camera drivers

Cons:

- memory, battery, latency, and maintenance costs may erase the value
- can produce many nominally supported devices with weak actual quality

This is only viable with a strict boundary and hard measurements. See LLP 0089.

### Path D: Vendor/OEM partnership led expansion

Pros:

- best path to certification
- better firmware/documentation access

Cons:

- depends on organizational leverage Expose may not yet have

This is the best long-term path for a high-confidence supported tier, but not a near-term assumption.

## Recommended path

### 1. Make Qualcomm-first explicit, not embarrassing

The strongest immediate product plan is:

- build an excellent Qualcomm-based experience first
- treat that as a product choice, not a temporary apology

### 2. Run one non-Qualcomm family as an explicit expansion program

For each new family, define gates:

- GPU/display viability
- daily-driver modem path
- minimally acceptable camera path
- suspend/resume and battery viability

If the family fails a gate, record it and stop pretending it is "almost there."

### 3. Separate technical tiers from commercial claims

Recommended interpretation:

- **Reference/Supported:** technical quality plus a serious maintenance/certification story
- **Community:** technically useful, not commercially guaranteed
- **Basic:** boots and runs, but not a product promise

This lets Expose expand without lying.

### 4. Treat MediaTek as the strategic non-Qualcomm priority

If Expose invests deeply in one non-Qualcomm family, the highest leverage target is likely MediaTek-class hardware because:

- market share is large
- Mali/PanVK has potential broader reach
- solving it unlocks more real devices than a one-off exotic target

### 5. Solve certification by narrowing claims, not hand-waving

For community and basic devices:

- do not imply universal carrier confidence
- document per-device limitations clearly

For supported devices:

- certification and carrier validation must be planned explicitly

## How to solve it in practice

### Immediate actions

1. Keep LLP 0059's planning assumption narrow: small Reference/Supported set plus community ports.
2. Choose exactly one MediaTek-class device as the first serious non-Qualcomm expansion target unless new evidence overturns the current priority.
3. Define a written gate for "phone-viable" on that family:
   - calls
   - VoLTE
   - SMS
   - data
   - suspend/resume
   - basic camera

### Medium-term actions

1. Build or validate one MediaTek-class modem path.
2. Build or validate one MediaTek-class camera Tier 2 path.
3. Measure real maintenance cost for that family over at least one release cycle.
4. Decide whether the family belongs in Supported, Community, or stays experimental.

### Long-term actions

1. If broader support remains a real goal, add vendor and carrier relationship work as first-class planning rather than an implicit future miracle.
2. Use trait interfaces and device manifests so family-specific work does not leak arbitrarily into the rest of the system.

## What this document does not decide

This document does not decide:

- which specific MediaTek-class device or program plan should lead the first non-Qualcomm expansion track
- the exact compat architecture for unsupported subsystems
- whether Expose should ever aim for true "most Android phones" support

It argues that those decisions need explicit gates and realistic tiering.

## Open questions

1. Which specific MediaTek-class device gives Expose the best leverage-to-effort ratio for the first non-Qualcomm expansion program?
2. Is the first viable MediaTek-class expansion more likely to come from native drivers or a bounded compat fallback?
3. What minimum carrier and certification bar should separate Supported from Community?
