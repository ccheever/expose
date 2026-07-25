# LLP 0089: Android Compatibility Fallback Boundaries

**Type:** Research
**Status:** Draft
**Systems:** Android Compatibility, Device Support, Telephony, Camera, Power Management
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-10
**Related:** LLP 0002, LLP 0018, LLP 0019, LLP 0058, LLP 0059, LLP 0142

> **Authority note (2026-07-21, LLP 0137 acceptance):** LLP 0137's bounded
> display island for the Nothing 4a Pro (window ending 2026-08-19) is a named
> departure from this document's display-stays-native boundary. Codification
> into standing guidance remains conditional on the island proving viable, per
> this document, and requires the standing RFC LLP 0137 mandates.

> **Authority note (2026-07-25, LLP 0142 acceptance):** LLP 0142
> (Accepted) is that standing RFC. It adopts this document's tier-sensitive
> posture as binding ceilings (Reference: native-only critical backends;
> Tier 4 outside Supported and Reference; Community/Basic Tier 4 needs a
> distribution Decision) and refines the display boundary to
> ownership-vs-containment: a contained island behind a no-bypass broker is
> admissible only by Accepted per-device Decision, while vendor ownership of
> composition, input, lifecycle, or policy remains a hard redline.
> Behavioral-parity passes alone can never promote a Tier 4 backend to
> Supported.

## Summary

Android compatibility can help Expose bridge missing hardware support, but only if the boundary is explicit. Without that boundary, the compat layer expands from "useful fallback" into "shadow operating system," dragging memory, power, latency, and maintenance costs across the entire platform.

This document recommends a strict default:

- **native-first**
- **compat only behind explicit backend interfaces**
- **no compat ownership of core platform policy**
- **behavioral parity across native and compat backends for any app-visible API**

The most plausible near-term compat role is a **targeted subsystem fallback** for things like modem or camera on some non-reference devices. A compat-first device strategy should remain out of scope unless measurements later prove it is acceptable.

## Problem

The phrase "use Android compat as a fallback" sounds simple, but there are materially different architectures hiding inside it.

### Model 1: App-only compatibility

Android apps run in a container or guest environment. Core platform services remain native.

This is conceptually simple and relatively contained.

### Model 2: Targeted subsystem fallback

Native Expose remains in charge, but selected backends are supplied by an Android environment:

- modem backend
- camera backend

This is more invasive, but still bounded if the interfaces are explicit.

### Model 3: Compat-first device enablement

The Android environment becomes the default provider for major hardware services on many devices.

At that point Expose is no longer merely using compat. It is co-running another platform as a shadow hardware stack.

That is a qualitatively different strategy and should not be adopted accidentally.

## What must stay native

The following systems should remain native Expose responsibilities even if compat exists:

- compositor and display ownership
- input pipeline and gesture arbitration
- scheduler / QoS / policy orchestration
- permission and capability broker
- app lifecycle policy
- notification policy
- storage authority and package installation policy
- identity, keystore policy, and trust model

If compat starts owning these, Expose loses the very systems it is trying to differentiate on.

## What may plausibly sit behind a compat fallback

These are the most plausible candidates:

### 1. Modem backend

Pros:

- solves an otherwise blocking phone feature
- can be abstracted behind a telephony service

Risks:

- always-on memory cost
- suspend/resume coordination
- audio routing complexity
- emergency-call and carrier behavior

### 2. Camera backend

Pros:

- bridges missing ISP support
- can make a device "usable enough" faster

Risks:

- preview latency
- degraded camera UX integration
- duplicated media pipeline complexity

### 3. Potentially selected media or hardware accelerators later

This is possible in theory, but should not be assumed now.

## What should not be compat-owned

These should remain explicitly out of bounds:

- compositor rendering path
- system gestures
- display timing policy
- app sandbox and permission enforcement
- package install/update authority
- background execution policy
- lock screen and unlock policy

If a device requires compat for these to function, it does not fit Expose's architecture.

## Candidate strategies

### Strategy A: App-only compat

Pros:

- smallest surface
- least interference with core platform design

Cons:

- does not solve modem/camera blockers

### Strategy B: Targeted subsystem fallback

Pros:

- solves specific hardware blockers while preserving Expose's core identity
- maps cleanly onto backend traits and device manifests

Cons:

- still adds meaningful complexity
- requires disciplined boundary enforcement

This is the recommended strategy if compat is pursued.

### Strategy C: Compat-first device strategy

Pros:

- may unlock more devices faster on paper

Cons:

- likely permanent memory and power tax
- turns suspend/resume into a cross-system negotiation problem
- weakens the meaning of "native-first"
- creates a large maintenance matrix across Android versions and vendor HALs

This should be treated as a separate major architecture proposal, not an extension of the fallback idea.

## Recommended boundary

### 1. Native-first is the default

Reference and Supported devices should plan around native backends first.

### 2. Compat fallback is allowed only behind explicit traits

Examples:

- `ModemBackend`
- `CameraBackend`
- `AudioRoutingBackend` only if required to bridge a compat modem path cleanly

The rest of the system talks to these traits, not to the compat container directly.
Those traits need conformance tests that enforce behavioral parity, not just matching method signatures.

### 3. The compat container must not become a silent policy authority

Native Expose services remain authoritative for:

- permission decisions
- lifecycle decisions
- UI timing and presentation
- package and storage policy

### 4. Fallback is tier-sensitive

Plausible policy:

- **Reference:** native-only for critical subsystems
- **Supported:** native-first, compat fallback only by explicit exception and only if the backend passes behavioral-parity tests
- **Community:** compat fallbacks allowed where bounded and documented, but app-visible semantics must still match the native contract
- **Basic:** compat-heavy paths may be acceptable if the device is clearly labeled rough, but any capability that exists must still follow the same API and lifecycle semantics

## The measurements required before any decision

Compat fallback should not move from theory to policy without hard measurements.

Minimum required measurements:

### Modem fallback

- steady-state RAM overhead
- idle battery impact
- suspend/resume reliability
- incoming call latency
- outgoing call setup latency
- audio routing correctness and glitch rate

### Camera fallback

- preview latency
- shutter-to-feedback latency
- memory overhead
- battery impact during preview
- background-to-foreground camera startup behavior

### System-wide

- effect on LLP 0010 golden interactions
- crash isolation behavior
- Android-version and vendor-HAL maintenance burden
- backend conformance against the native contract: permission semantics, lifecycle transitions, error surface, and event ordering

## How to solve it in practice

### Immediate actions

1. Keep LLP 0059's current native-first stance.
2. Define which backend traits are allowed to have compat implementations and write the behavioral contract for each.
3. Define conformance tests for every compat-capable trait before implementation begins.
4. For each candidate compat backend, define a measurement plan before implementation begins.

### Medium-term actions

1. Prototype one bounded compat backend where the native path is blocked.
2. Measure its real cost.
3. Decide whether the result is acceptable for:
   - research only
   - community tier
   - supported tier
   only if it also passes the behavioral-parity suite.

### Long-term actions

1. If compat proves viable in a bounded role, codify the allowed boundary in a real RFC.
2. If compat repeatedly exceeds power, memory, latency, or behavioral-parity budgets, stop treating it as a general fallback strategy.

## What this document does not decide

This document does not decide:

- whether Android app compatibility itself should ship
- which exact container or guest technology Expose should use
- whether any specific modem or camera backend should be implemented first

It establishes that the boundary must be explicit before any of those choices are safe.

## Open questions

1. Which single subsystem would produce the most value from a compat fallback prototype?
2. What RAM and battery budget would make a compat backend acceptable for Community but not Supported devices?
3. Can Expose build a bridge architecture that preserves native power and lifecycle authority without becoming fragile?
