# Review of LLP 0118: AI-Assisted Reverse Engineering of Vendor Binary Blobs

**Reviewer:** GPT-5 Codex
**Date:** 2026-04-28

## Overall Assessment

The draft has a useful central decomposition: AI helps most when the hard part is
understanding or integrating a blob, and helps much less when the wall is
regulatory, cryptographic, or contractual. That framing is worth keeping.

The weak spots are boundary-setting and evidence discipline. As written, the
document sometimes treats Android vendor blob integration as ordinary shim work,
without carrying forward the harder compat-layer constraints already recorded in
LLP 0059 and LLP 0019. It also omits a first-class legal/provenance wall, which
is especially risky for an LLP about AI-assisted reverse engineering.

## Findings

### 1. The recommended shim pattern understates Android HAL compatibility as a full subsystem

LLP 0118 says the dominant pattern should be to read a vendor blob's exported
interface, identify its ioctls/shared-memory/firmware expectations, and write a
Linux-native shim that satisfies those expectations "without depending on
Android's `init`, Binder, properties, logging, or service manager."

That is too simple for the modem and camera classes this LLP is trying to guide.
LLP 0019 already says vendor RIL libraries depend on Android logging,
properties, Binder/shared-memory paths, and often hardware-specific kernel
interfaces. LLP 0059 treats per-subsystem Android compatibility as a separate
future architecture: boot-critical, privileged, power-sensitive, tied to Android
HAL versions, and requiring its own RFC before Expose depends on it.

The practical risk is that readers come away thinking "AI can write the shim" is
the plan for camera/modem vendor HALs, when the real decision is one of three
different programs:

- native reimplementation against a documented or reverse-engineered protocol
- firmware/blob loading with a native host driver
- Android vendor-HAL compatibility through a constrained container or libhybris-like layer

Recommendation: split section 7.2 into those three categories and make "Android
vendor HAL compatibility" explicitly depend on the LLP 0059 future compat RFC.
For modem and camera, do not describe the work as just satisfying exported
interfaces unless the document also names the Binder, Bionic, property, init,
SELinux, audio, power, and version-matrix costs.

### 2. The blob decomposition is missing a legal/provenance wall

Section 1 decomposes the binary blob problem into comprehension, regulation,
cryptography, and integration. That misses the wall this project is most likely
to hit during AI-assisted RE: whether extracted firmware, tuning data,
decompiled-derived structures, generated protocol docs, and LLM-produced code
can be checked into the repo or shipped at all.

This matters because LLP 0118 recommends extracted vendor tuning data for camera
work, a reproducible Ghidra+MCP setup, an RE harness repo, and protocol document
templates. Those are useful ideas, but they need provenance rules. LLP 0059 and
LLP 0091 already treat firmware redistribution rights as a product constraint;
LLP 0118 should extend that into day-to-day RE workflow:

- what stays in a local evidence bundle only
- what can become an LLP protocol note
- what can become clean-room implementation code
- what must never be pasted into a model prompt or committed
- how a second implementer verifies behavior without seeing tainted material

Recommendation: add a fifth wall, "Provenance / redistribution / clean-room
safety," and make section 8's artifact-governance question a core requirement
rather than a future optional LLP.

### 3. The Pixel modem section states an assumption that the open questions still treat as unresolved

Section 5 lists the Pixel 10 Pro XL modem as Samsung Exynos 5400, then section 8
asks whether Tensor G5's modem is actually still Exynos 5400 or has shifted to
MediaTek. That makes the risk table read more settled than the evidence base.

This is load-bearing: the recommendation to deprioritize modem AI-RE, the Pixel
telephony risk assessment, and the comparison against Qualcomm all change if the
modem family is wrong. LLP 0019 currently assumes Exynos 5400, but LLP 0118 is a
newer research note and should not both repeat the assumption as a fact and flag
it as unresolved.

Recommendation: mark the Pixel modem row as "assumed Exynos 5400 per LLP 0019;
not yet revalidated for Tensor G5" and add a short evidence/confidence column for
the Pixel hardware facts. If the modem is unconfirmed, the "Pixel paradox" should
say the telephony risk is a current assumption, not a settled finding.

### 4. The postmarketOS precedent is misclassified as Halium/libhybris

Section 3.4 describes postmarketOS as running mainline Linux on hundreds of
phones "via the Halium/libhybris approach." That conflates two different
precedents. Halium is the Android-HAL compatibility lineage used by Ubuntu Touch,
Sailfish-like stacks, and related projects. postmarketOS is better treated as the
native/mobile-Linux baseline: Alpine userspace, device packages, firmware
extraction, downstream or mainline kernels depending on port maturity, and a
strong preference for mainlineable hardware enablement.

This is not just terminology. LLP 0118 is trying to decide whether Expose should
lean on native Linux drivers, extracted firmware, or Android HAL compatibility.
Using postmarketOS as the example for Halium/libhybris blurs the exact boundary
that LLP 0059 says must stay explicit.

Recommendation: rewrite the prior-art bullets as:

- postmarketOS: native Linux/mobile-mainline baseline and firmware extraction model
- Halium/Ubuntu Touch: Android HAL compatibility precedent
- Sailfish OS on Xperia: shipping hybrid stack using Android vendor pieces under a non-Android UX

### 5. The broader phone survey drops important caveats from LLP 0117

Section 6 calls Sony Xperia and Fairphone "friendlier territory" and later says
Sony Xperia and Fairphone are the "third reference device" candidates. That is
directionally reasonable, but it omits the strongest caveat from LLP 0117: Xperia
is only a serious flagship alternative if the post-unlock camera-key / image
quality penalty is empirically tolerable. LLP 0117 treats that single measurement
as the deciding fact for Sony.

The omission matters because this LLP is specifically about blobs and reverse
engineering. Sony's Open Devices story is good, but the post-unlock DRM/camera
tuning behavior is exactly the kind of proprietary blob dependency this document
should highlight, not smooth over.

Recommendation: either make section 6 explicitly subordinate to LLP 0117 for
reference-device selection, or import its caveats directly: Fairphone is the
leading second-Qualcomm abstraction test; Xperia is a serious alternative only
after a measured post-unlock camera evaluation; OnePlus 6T is a bench device, not
a product target.

## Suggestions

- Add `LLP 0059`, `LLP 0091`, `LLP 0104`, `LLP 0116`, and `LLP 0117` to
  `Related:`. The body already depends on those documents' planning boundaries.
- Replace "regulation" as the bucket for Widevine/DRM with a more precise
  "licensed service / contractual trust chain" label. Widevine is not the same
  kind of regulatory wall as cellular RF certification.
- Add confidence labels to hardware facts that are not directly verified in the
  repo, especially Pixel 10 modem, Pixel Wi-Fi/BT, Tensor audio DSP, and
  Nothing-specific camera tuning availability.
- For AI-RE tooling, require generated findings to be reproducible from pinned
  tool versions, blob hashes, prompt logs, and hardware traces. Otherwise the
  artifact will be hard to audit or re-run.
