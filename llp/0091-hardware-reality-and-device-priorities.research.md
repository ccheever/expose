# LLP 0091: Hardware Reality and Device Priorities

**Type:** Research
**Status:** Draft
**Systems:** Device Support, Telephony, Camera, Power Management, Distribution
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-10
**Related:** LLP 0017, LLP 0018, LLP 0019, LLP 0036, LLP 0058, LLP 0059, LLP 0087, LLP 0088, LLP 0089

## Summary

Expose is not mainly blocked by graphics ambition or app-framework ambition.

The main external blocker is hardware reality, and that problem splits into three different bars:

1. **Can the device boot and render?**
2. **Can the device behave like a real phone?**
3. **Can Expose responsibly claim the device as supported?**

Most device-planning mistakes come from treating these as one question.

The practical conclusion is:

- **Qualcomm-first is the correct product strategy**
- **modem + power + camera are the decisive subsystem trio**
- **firmware/legal path and carrier certification are product constraints, not cleanup work**
- **MediaTek is the strategic non-Qualcomm family**
- **Pixel/Tensor is a research target unless it clears explicit gates**
- **Android compat is acceptable only as a bounded subsystem fallback, never as the default device strategy**

## Problem

The repo already recognizes several hardware blockers: unlockable bootloaders, firmware blobs, modem portability, camera ISP support, suspend/resume maturity, and carrier certification.

What has been missing is a sharper classification of which of these are:

- existential for a single excellent shipping phone
- tolerable for v1 but existential for wider device support
- dangerous enough that they should constrain architecture and product claims immediately

Without that classification, the roadmap risks confusing:

- a **research device** with a **scale path**
- a **community-usable port** with a **supported product**
- a **temporary compat bridge** with a **sustainable architecture**

## The Three Bars

### Bar A: Boot and render

This is the bring-up bar:

- bootloader unlock works
- firmware can be extracted or supplied
- display, touch, Wi-Fi, and GPU function
- compositor runs acceptably

This is necessary, but it does not make a phone.

### Bar B: Real phone viability

This is the daily-driver bar:

- calls
- SMS
- data
- VoLTE
- wake-from-suspend for calls, alarms, and notifications
- reliable suspend/resume
- acceptable battery life
- minimally acceptable camera
- correct audio routing

If these do not work, the device is not a phone regardless of how good the shell feels.

### Bar C: Supported-product viability

This is the claim-making bar:

- documented firmware path
- release-to-release maintenance confidence
- honest carrier behavior expectations
- emergency-call confidence
- realistic testing and maintainer coverage
- certification plan for any serious commercial claim

Many community devices may clear Bar B without clearing Bar C. That is acceptable as long as Expose says so clearly.

## Blocker Classification

| Blocker | One excellent Reference phone | Broad device support | Supported/commercial claim | Why |
|---|---|---|---|---|
| **Unlockable bootloader** | **Existential** | **Existential** | **Existential** unless OEM-preloaded | No install path means no product path |
| **Firmware blob access** | **Existential** | **Existential** | **Existential** for turnkey images | GPU/modem/camera/Wi-Fi all depend on it |
| **Firmware redistribution rights** | Tolerable early | Important | **Existential** | Community install can extract blobs; polished shipping cannot rely on that forever |
| **Qualcomm modem path with VoLTE** | **Existential now** | Useful but not sufficient | **Existential** on Qualcomm devices | A phone without modern voice service is not a phone |
| **MediaTek modem path** | Tolerable for v1 | **Existential for scale** | Important | Without it, Expose remains effectively Qualcomm-centric |
| **Camera Tier 1 on the primary device** | **Existential** for flagship product quality | Not required everywhere | Important for Reference | Camera strongly affects whether the phone feels finished |
| **Camera Tier 2 on non-primary families** | Tolerable early | **Existential for meaningful expansion** | Important | Broad support without at least acceptable preview/capture is mostly nominal |
| **Suspend/resume and power tuning** | **Existential** | **Existential** | **Existential** | Battery life is product truth, not polish |
| **Carrier certification** | Tolerable for enthusiasts | Important | **Existential** for Supported/commercial tiers | Technical functionality is not the same as certifiable support |
| **Compat fallback** | Acceptable only as bounded exception | Potential bridge | Dangerous if default | If compat owns the device story, Expose becomes a shadow-Android host |

## What Is Truly Existential Right Now

Expose should treat the following as the immediate hard blockers for becoming a world-class phone on even one device:

### 1. Qualcomm telephony with VoLTE and emergency-call confidence

The modem path is the most important hardware blocker because it is both:

- safety-critical
- product-defining

The Nothing Phone path is attractive because Qualcomm QMI over QRTR is the one realistic open telephony base already visible in the Linux world.

That still leaves difficult work:

- firmware loading
- carrier-specific VoLTE validation
- call audio routing
- wake-from-suspend behavior
- emergency-call handling

Until this path works, Expose does not have a phone. It has a handheld Linux device.

### 2. Suspend/resume and battery life

Expose's design thesis depends on iOS-like discipline around background work and wake behavior, but the repo's own power research makes clear that Linux mobile still loses here because OS, SoC firmware, modem firmware, and drivers are not vertically integrated.

This means power is not a later optimization pass. It is part of device bring-up.

A device that boots, renders, and calls but cannot sleep reliably is not a serious mobile OS target.

### 3. Camera quality on the primary device

The camera stack should not be confused with a checkbox feature.

For a flagship-feeling product, the primary device needs:

- fast preview startup
- stable preview feel
- fast capture feedback
- acceptable photo output

The bar for secondary and community devices can be lower, but the primary reference phone needs a camera story strong enough that the device does not feel unfinished next to stock Android or iPhone.

## What Is Tolerable Early

The following limitations are acceptable in early Expose as long as they are made explicit:

### 1. Qualcomm-first scope

A narrow Qualcomm-first product is not a strategic failure. It is the only credible way to produce a strong first phone while the modem and camera situation on other families remains immature.

This should be treated as a product choice, not an apology.

### 2. User-supplied firmware on community devices

For enthusiasts and early adopters, extracting blobs from stock Android is acceptable friction. It is not acceptable forever for polished Supported-tier devices, but it is not a reason to delay a credible early community story.

### 3. Lack of carrier certification on Community and Basic tiers

The repo is correct to separate technical viability from commercial claims. A community device can be useful without implying universal carrier confidence.

The important rule is honesty:

- do not imply universal VoLTE success
- document per-device carrier limitations
- do not promote a device to Supported without a real maintenance and validation story

## What Is Strategically Existential For Scale, But Not For V1

### 1. A MediaTek-class modem and camera story

If Expose wants to be more than a Qualcomm-specialist platform, MediaTek is the real scale question.

Why:

- market share is large
- Mali/PanVK has broad potential leverage
- success there unlocks many more real devices than solving one difficult Pixel/Tensor path

Therefore:

- **Pixel/Tensor is a useful research target**
- **MediaTek is the strategic non-Qualcomm expansion target**

Those are not the same thing.

### 2. Firmware rights and OEM relationships

Long-term Supported-tier scale requires:

- licensed firmware redistribution or preload agreements
- earlier hardware access
- documentation for modem, power, and camera edges
- certification cooperation

This is not required to prove the first phone, but it is required to escape enthusiast-only distribution.

## What Should Be Treated As A Dangerous Distraction

### 1. Letting Pixel/Tensor drive product architecture

Pixel/Tensor currently combines:

- weaker open GPU certainty
- Shannon modem risk
- non-trivial TEE differences

That makes it a good research stressor and a bad schedule anchor.

If Pixel/Tensor clears its gates, good. If not, it should be parked without distorting the primary plan.

### 2. Treating compat as a general answer

Compat can be useful for:

- one blocked modem backend
- one blocked camera backend
- one clearly bounded community-tier path

Compat should not become:

- the default modem strategy
- the default camera strategy
- a silent policy authority over lifecycle, permissions, or display behavior

Once that happens, Expose is co-running another operating system as its hardware layer.

### 3. Talking about broad support before maintenance math exists

The maintenance estimates in LLP 0059 are already enough to kill vague optimism. Supported fleets consume ongoing people, test devices, and release discipline. Device count without maintenance capacity is negative progress.

## Recommended Attack Order

### Phase 1: Win one Qualcomm phone deeply

Priority order:

1. Nothing Phone bring-up to shell, display, touch, GPU
2. Qualcomm modem path with VoLTE
3. Audio routing for calls
4. Suspend/resume and wake-source reliability
5. Battery life to daily-driver baseline
6. Primary-device camera to strong Reference quality

This is the minimum stack that turns "interesting OS" into "credible phone."

### Phase 2: Lock abstraction boundaries before scaling

While still focused on one device:

- define `ModemBackend`, `CameraBackend`, `AudioRoutingBackend`, `KeystoreBackend`
- write behavioral-conformance tests for any backend allowed to vary by device
- keep compositor, lifecycle, permissions, and package policy native

This is the point where Expose can still prevent device-specific hacks from leaking into platform contracts.

### Phase 3: Run exactly one strategic non-Qualcomm expansion program

If Expose expands beyond Qualcomm, the first serious family should be MediaTek-class hardware unless new evidence clearly overturns that choice.

That expansion should clear a written bar:

- calls
- VoLTE
- SMS
- data
- suspend/resume
- acceptable battery
- basic camera

If it does not clear the bar, it stays experimental.

### Phase 4: Add certification and firmware rights as explicit programs

Only once Expose has:

- one excellent Reference phone
- one serious second-family expansion result

should it invest deeply in:

- carrier certification
- firmware redistribution rights
- OEM partnerships
- larger Supported-tier promises

## Bottom Line

Expose is not blocked by lack of ideas about how a better phone should feel.

It is blocked by the small set of hardware problems that define whether a device is actually a phone:

- modem
- power
- camera
- firmware/legal path
- certification

The sharpest strategy is therefore:

- **ship an excellent Qualcomm-first phone**
- **treat Pixel/Tensor as research unless it proves otherwise**
- **treat MediaTek as the real scale target**
- **use compat only as a bounded escape hatch**
- **keep product claims narrower than technical ambition**

That is the path most likely to produce both a great first device and a credible long-term platform.

## Open Questions

1. Which exact Nothing Phone milestones should define "credible phone" before any second-family work gets more budget?
2. Which MediaTek-class device gives the best leverage-to-effort ratio for the first real expansion program?
3. What concrete battery-life and wake-reliability bar should separate Reference from merely Community-usable?
4. What is the minimum certification and carrier-validation bar required before Expose uses the word "supported" in end-user language?
