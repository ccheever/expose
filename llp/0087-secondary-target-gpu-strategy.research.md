# LLP 0087: Secondary Target GPU Strategy

**Type:** Research
**Status:** Draft
**Systems:** Graphics, Hardware, Device Support
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-10
**Revised:** 2026-04-11
**Related:** LLP 0002, LLP 0003, LLP 0010, LLP 0011, LLP 0016, LLP 0058, LLP 0059

## Summary

Expose's current primary GPU story is clear: Qualcomm + Mesa Turnip on the Nothing Phone path. The unresolved question is what to do about a secondary target whose open Vulkan path is materially riskier.

This document recommends splitting the problem into three classes:

1. **Primary shipping target** — must meet the full v1 bar.
2. **Secondary validation target** — used to prove Expose's graphics abstractions are not secretly Qualcomm-specific.
3. **Research target** — interesting hardware that should not block the product plan until it passes explicit gates.

The practical recommendation is:

- keep the Nothing Phone / Turnip path as the only assumed shipping graphics path until a second device proves itself
- treat the current Pixel/Tensor-class path as a **research target**, not a schedule assumption, unless it passes a concrete open-driver gate
- use the open Vulkan gate to decide which non-primary device deserves continued research investment
- promote an official **secondary validation target** only after that device clears all three gates below, even if that ends up being a different device than the current Pixel target

## Problem

Expose wants more than one device target for good reasons:

- avoid overfitting the compositor and runtime to one GPU stack
- prove the architecture survives another driver family
- make later device expansion less speculative

But those are not sufficient reasons to build the product plan around a blocked or immature GPU path.

Right now the risk is asymmetric:

- **Nothing Phone / Turnip** is a realistic bring-up path with the strongest open mobile Vulkan story available.
- **Pixel/Tensor-class secondary hardware** has a materially weaker and less proven open Vulkan path.

If Expose treats both devices as equivalent roadmap commitments, the secondary target can distort core decisions:

- compositor choices get influenced by the weakest driver path
- product milestones slip for reasons unrelated to the main target
- the repo starts carrying "temporary" accommodations for hardware that never actually becomes daily-drivable

This is a planning problem, not just a driver problem.

## What success actually requires

A device should not count as an official secondary graphics target merely because `vulkaninfo` runs or a triangle demo appears. The minimum bar is higher.

### Gate 1: Open Vulkan viability

Required:

- `vulkaninfo` works on the target kernel/userspace stack
- simple Vulkan demo renders correctly
- Skia/Vulkan basic rendering works
- compositor can present repeatedly without corruption, GPU hangs, or fatal leaks

### Gate 2: Compositor viability

Required:

- stable 60Hz composition on target hardware
- interactive shell primitives work: touch, drag, list scroll, keyboard, home gesture
- suspend/resume and display re-init do not wedge the GPU path
- thermals remain within an acceptable envelope on benchmark loops

### Gate 3: Product viability

Required:

- LLP 0010 golden interactions are good enough to learn from, not just "it boots"
- the driver path is maintainable release-to-release
- the device does not require architectural concessions that degrade the primary path

Until all three gates pass, the device is a **research target**.

## Candidate strategies

### Strategy A: Keep the current Pixel/Tensor target as a hard requirement

Pros:

- forces Expose to validate a second device family early
- avoids accidental Qualcomm-only assumptions

Cons:

- lets an immature GPU path hold the entire schedule hostage
- encourages premature compromise in the compositor and rendering stack
- may still fail after months of effort, wasting the critical path

### Strategy B: Use a proprietary GPU blob on the secondary target

Pros:

- may get pixels on screen faster
- could validate higher-level architecture even if the open path lags

Cons:

- changes the meaning of the validation: now you are validating Expose plus a vendor blob
- weakens the project's open-stack story
- risks depending on distribution- or licensing-hostile components
- often produces a dead-end path that is hard to maintain or upstream

This can be useful as a **feasibility probe**, but it should not become the assumed product answer without an explicit separate decision.

### Strategy C: Demote the current Pixel/Tensor path to research and pick the first second device that passes the open gate

Pros:

- preserves the product schedule
- still keeps pressure on Expose to prove a second GPU family
- aligns the secondary target with actual evidence rather than aspiration

Cons:

- means the "secondary target" may change
- can feel less tidy politically than keeping a named flagship device in the plan

This is the most pragmatic option.

### Strategy D: Ship v1 on one GPU family and defer second-family validation

Pros:

- maximizes focus
- avoids fake diversification

Cons:

- increases risk that abstractions silently assume Turnip/Qualcomm behavior
- pushes cross-family surprises later

This is acceptable only if the code is written with discipline and the benchmark suite catches regressions early.

## Recommended path

### 1. Split "secondary target" into two concepts

- **Secondary validation target:** the second device Expose uses to validate generality.
- **Research target:** any interesting but blocked device whose feasibility is still uncertain.

Today, the Pixel/Tensor path belongs in the second category unless and until it passes the gate.

### 2. Make the gate explicit and time-boxed

Do not let the secondary path remain a vague "parallel effort" indefinitely.

Recommended rule:

- allocate a bounded Gate 1 feasibility window
- run the Gate 1 validation matrix first
- at the end, assign one of three states:
  - `Advance` — continue as the active non-primary research candidate and invest in Gate 2 work
  - `Park` — keep findings, but do not schedule around the device
  - `Drop for now` — archive the findings and revisit later

Only devices that later clear Gate 2 and Gate 3 become official **secondary validation targets**.

### 3. Prefer a broader-relevance second family over a more glamorous but narrower one

If Expose wants maximum leverage from a second device, the best secondary validation target is not necessarily the most prestigious phone. It is the device whose GPU family most improves future coverage.

In practice that means:

- a working Mali/PanVK path may be more strategically useful than a one-off difficult Pixel GPU path
- a second Qualcomm device is still useful for abstraction and integration validation, but it is weaker evidence for broader support

### 3a. Current premium fallback ladder if Pixel/Tensor stalls

If the current Pixel/Tensor research path returns `Park` or `Drop for now`, Expose should not leave the slot conceptually occupied forever. The most realistic premium fallback is currently a **OnePlus** device:

- **OnePlus 11** is the highest-confidence premium replacement candidate from public evidence. Official LineageOS device, install, and build documentation exists today, which strongly suggests a tractable unlock/recovery/custom-OS workflow.
- **OnePlus 13** is the more desirable current-hardware fallback -- better long-term product fit, better "cool phone" factor, still Snapdragon/Adreno -- but as of 2026-04-11 the public alt-OS evidence found during this research is thinner than for OnePlus 11. It is a sensible successor candidate, not the safer bring-up bet.
- **Fairphone 5 and PinePhone** remain useful as Linux experimentation devices, but they do not satisfy the same product-fit goal. They should not replace the Pixel/Tensor slot merely because they are easier to justify from an openness standpoint.

This fallback ladder does **not** solve the cross-family-validation problem. A OnePlus replacement is still Qualcomm/Adreno, so it mainly validates that Expose's abstractions generalize beyond the specific Nothing Phone board. That is still materially better than letting a blocked Pixel path distort the schedule indefinitely.

### 4. Do not let the secondary target rewrite the primary architecture

The primary path should remain:

- Vulkan
- Skia-backed app rendering
- LLP 0008 layer/surface compositor v1
- standard DRM/Mesa GPU model

If a blocked secondary device cannot run that architecture acceptably, the first answer should be to demote the device, not to destabilize the whole stack.

## How to solve it in practice

### Immediate actions

1. Define the exact GPU feasibility matrix in LLP 0058 Step 0b terms as a Gate 1 screen, with later promotion criteria tied to LLP 0010 interactions rather than one-off demos.
2. Record one official state for the current Pixel/Tensor path after the Gate 1 window: `Advance`, `Park`, or `Drop for now`.
3. If it does not advance, nominate a replacement candidate for second-family validation rather than leaving the slot conceptually occupied forever. Today the default premium fallback candidate should be OnePlus -- OnePlus 11 first if confidence matters most, OnePlus 13 if hardware desirability matters more and the project is willing to absorb more bring-up uncertainty.

### Medium-term actions

1. Run the same compositor + benchmark harness on both the primary path and the secondary candidate.
2. Track which failures are:
   - driver maturity failures
   - Expose abstraction failures
   - device-integration failures
3. Promote a second-family device only once Expose learns something stable from it release-to-release.

### Long-term actions

1. Use the second-family validation target to drive API and compositor portability tests.
2. Keep research targets alive only if they are likely to produce real future leverage.

## What this document does not decide

This document does not decide:

- whether Expose should ever accept proprietary GPU blobs on specific devices
- which exact non-primary device should become the permanent secondary validation target
- whether Pixel/Tensor hardware will eventually become first-class

Those depend on actual feasibility data, not wording.

## Open questions

1. Is there a realistic open Vulkan path for the current Pixel/Tensor-class target within the project's timeline?
2. If not, which second-family device gives Expose the most leverage for the least product risk?
3. Should Expose ever allow a proprietary GPU path for research-only bring-up, and if so, under what explicit restrictions?

## Sources

- [OnePlus 11 device page - LineageOS](https://wiki.lineageos.org/devices/salami/)
- [OnePlus 11 install guide - LineageOS](https://wiki.lineageos.org/devices/salami/install/)
- [OnePlus 13 specs - OnePlus North America](https://www.oneplus.com/us/13/specs)
- [OnePlus 11 specs - OnePlus](https://www.oneplus.com/us_es/11/specs)
- [ASUS bootloader unlock tool discontinuation statement (2026-01-13)](https://zentalk.asus.com/t5/zenfone-10/release-bootloader-unlock-tool-discontinuation-products-eol/td-p/500937)
