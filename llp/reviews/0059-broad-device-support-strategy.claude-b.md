# Review of LLP 0059: Broad Device Support Strategy

**Reviewer:** Claude (Opus 4.6, second review)
**Date:** 2026-04-08

---

## Overall Assessment

This is a competent scaling plan that correctly identifies the right bottlenecks (modems, cameras) and the right leverage point (Android compat as per-subsystem fallback). The SoC landscape table is useful, the tiered device support model is sensible, and the "what to prioritize now" list is mostly well-ordered.

But the document has a structural problem: it reads as if broad device support is an inevitable outcome of doing the right things early, when in reality it is far from certain and may not even be the right goal. The plan would benefit from being more honest about the tradeoffs, more precise about what "support" actually costs on an ongoing basis, and more skeptical of several of its own assumptions.

---

## What Is Good

**The Android-compat-as-per-subsystem-fallback insight is the strongest idea in the document.** Decomposing the compat layer so a device can use native rendering + native input + compat modem + compat camera is genuinely clever. It threads the needle between "we need everything native" (which does not scale) and "just run Android in a container" (which defeats the purpose of the OS). This should be elevated from a section of a scaling plan to its own architectural RFC, because it has deep implications for how the compat layer itself is designed (it needs per-subsystem granularity, not all-or-nothing containerization).

**The tier model is the right framework.** Four tiers with explicit quality bars prevent the "works on my machine" problem that plagues every Linux phone project. The table in the document is a good start.

**Correctly identifies PanVK as the single most important external dependency.** 40% of phones run Mali GPUs. Nothing Expose does internally matters for those devices until PanVK is production-ready.

---

## What Is Wrong or Concerning

### 1. The plan conflates "possible" with "achievable by this team"

There is no discussion of team size, funding, or organizational capacity anywhere in this document. Phases 3 and 4 describe the work of a 20-50 person engineering organization with dedicated kernel, driver, QA, and community management teams. If Expose is a small team (as the rest of the LLP corpus implies), Phase 4 is aspirational fiction. The document should be honest about what scale of organization each phase requires. Otherwise it creates false expectations and could lead to bad early decisions optimized for a future that never arrives.

At minimum: state the assumed team size for each phase. "Phase 2 assumes 3-5 full-time engineers focused on device bring-up" is the kind of grounding this plan needs.

### 2. The maintenance cost model is absent

The document estimates bring-up cost (3-5 months per SoC family, 2-4 weeks per device) but says nothing about ongoing maintenance cost. Every supported device is a perpetual tax:

- Kernel updates must be tested and potentially patched per device.
- Mesa driver updates can regress on specific GPUs.
- Modem firmware updates from carriers can break telephony.
- Security patches must be validated per device before release.
- Android compat layer updates can break per-device subsystem bridges.

Android OEMs solve this by having dedicated device teams. postmarketOS solves it by having low quality bars and volunteer maintainers who often disappear. What is Expose's answer? The tier model implies community maintainers handle Community and Basic tiers, but the document does not reckon with the fact that community maintainers are unreliable. When a Community tier device's sole maintainer stops contributing, what happens? Does the device get dropped from the compatibility database? Does it ship broken for a release? This is not a theoretical concern -- it is the defining problem of every community-maintained device support project.

**Recommendation:** Add a "maintenance budget" section that estimates ongoing cost per device per tier, and define explicit policies for what happens when a device's maintainer goes inactive (demotion after N releases without a test report, automatic removal from the build matrix, etc.).

### 3. The GKI proposal is under-analyzed

The document casually suggests transitioning to a GKI-style unified kernel at Phase 4 but does not engage with why Android needed GKI and whether those reasons apply to Expose.

Android needed GKI because OEMs were shipping ancient, heavily-patched kernels and never updating them. GKI forces a separation between the Google-maintained kernel core and vendor-specific modules so that kernel security patches can ship independently of vendor driver updates. This was a governance solution to an organizational problem (uncooperative OEMs), not primarily a technical scaling solution.

Expose's situation is different. Expose controls its own kernel and does not have uncooperative OEM partners shipping their own forks. The real question is: does Expose benefit from compiling one kernel binary with all drivers versus maintaining per-SoC-family kernel configs? The answer is not obvious:

- A unified kernel binary is larger and slower to boot (more drivers to probe).
- Module loading adds complexity (which modules for which device? initramfs must be device-aware).
- A unified kernel requires that all supported device drivers are compatible with the same kernel version at the same time. This is hard when different SoC vendors upstream at different rates.

The stripped-kernel-per-device approach from LLP 0011 may actually scale better than the document assumes, especially with proper build tooling (kernel config fragments per device, layered on top of a common base config). This is worth analyzing rather than assuming GKI is the inevitable endpoint.

### 4. The self-calibration idea is vague and probably harder than stated

The document proposes that devices can "measure their own digitizer latency, display response curve, haptic actuator characteristics, and audio latency" at first boot. This sounds elegant but raises hard questions:

- **Digitizer latency:** How do you measure touch-to-event latency without external instrumentation? The device cannot measure its own input latency from within -- you need an external reference (high-speed camera + known touch input, or a hardware latency tester). You can measure relative characteristics (jitter, sample rate, filtering behavior) but not absolute latency.
- **Display response curve:** Measuring pixel response times requires a photodiode or similar external sensor. The ambient light sensor is too slow and poorly positioned to measure panel response.
- **Haptic actuator characteristics:** You can drive the actuator at different amplitudes and frequencies, but characterizing the actual physical output (force, displacement, frequency response) requires an accelerometer measurement during actuation. The phone's own accelerometer might work for this, which is clever, but the measurement would be noisy and device-orientation-dependent.

The document should distinguish between "parameters that can be auto-detected" (screen resolution, refresh rate, touch sample rate, number of cameras) and "parameters that require measurement" (latency, response curves, haptic feel) and "parameters that require human judgment" (spring constants, gesture thresholds, what feels good). Self-calibration can handle the first category. The second requires at least some instrumented testing. The third requires a human.

For community devices, a more realistic approach than self-calibration might be: ship with conservative defaults that work acceptably everywhere, and let community maintainers submit tuned parameter bundles through a structured process. The "parameter inheritance" idea (SoC family defaults, device family defaults, device overrides) is the right mechanism for this.

### 5. The MediaTek modem question deserves a stronger position

Open question 3 asks whether Expose should invest in reverse-engineering MediaTek modem protocols. The document frames this as optional. It is not optional if Expose is serious about Phase 3+.

The Android-compat modem fallback is described as the scaling solution, but it comes with costs the document does not acknowledge:

- The Android compat container must be running for phone calls to work. This means the compat container is not optional on MediaTek devices -- it is a boot-critical system dependency. This changes the container's security and reliability requirements dramatically.
- Battery life. Running a containerized Android telephony stack alongside native Expose is not free. Modems interact with the CPU power management system (sleep states, wakeup sources). If the modem is managed by the compat container, the compat container must participate in system power management, which makes suspend/resume more complex.
- Latency for incoming calls. If an incoming call arrives while the compat container's telephony stack is in a reduced state, call setup latency may be worse than native.
- Updates. When MediaTek releases modem firmware updates (often required for carrier certification), the compat container must track the right version of the Android telephony stack for that firmware. This is a per-device, per-carrier compatibility matrix.

The document should be clearer that the compat modem fallback is a transitional strategy with real costs, not a permanent solution. And it should state plainly: without either native MediaTek modem support or a reliable compat fallback, Expose cannot support 40% of the phone market. That dependency should be a top-level risk, not an open question.

### 6. Camera Tier 3 (compat fallback) may not actually work well

The document asserts that running the camera inside the Android compat container is a viable fallback. But this conflicts with LLP 0018's core argument: camera quality depends on tight integration between the ISP, compositor, and app lifecycle. The zero-copy ISP-to-compositor buffer path, pre-warming via gesture detection, and direct scene graph integration are all impossible when the camera runs inside a container.

A camera running in the compat container will have:
- Higher viewfinder latency (buffer copies across the container boundary).
- No pre-warming integration with Expose's gesture system.
- No integration with Expose's computational photography pipeline (if one exists).
- Potentially broken or degraded multi-camera support.

This may produce a camera experience worse than stock Android on the same device, because it has the overhead of containerization on top of the standard Android camera pipeline. The document should acknowledge that Tier 3 camera is likely to be poor, not just "not great." Users who care about camera quality will not accept it. This is important because camera quality is one of the top 3 reasons people choose phones.

The pragmatic answer might be: for devices without native camera support, the camera app should simply launch the Android camera app inside the compat container rather than trying to bridge camera functionality. Let the user take photos in the Android app and have them appear in Expose's gallery. This is worse from a UX integration standpoint but probably produces better actual photos.

### 7. No discussion of carrier certification

This is a significant blind spot. Selling a phone or phone OS commercially requires carrier certification in most markets. Carriers test VoLTE, VoWiFi, emergency calling (E911/112), and various network behaviors. This certification is per-device, per-carrier, and typically requires the OEM to submit the device for testing.

For the Reference and Supported tiers, who handles carrier certification? If Expose does not have carrier relationships, devices running Expose may not be certified for VoLTE/VoWiFi on major carriers, which means degraded or non-functional voice calling regardless of whether the modem driver works. This is a business/organizational problem, not a technical one, but the scaling plan should acknowledge it.

Community-tier devices will almost certainly never be carrier-certified. The document should state this limitation explicitly.

### 8. Power management is mentioned only in passing

The document treats power management as part of "display, touch, sensors -- manageable," but power management is one of the hardest problems in mobile Linux. It is not just about individual subsystem drivers -- it is about system-level coordination:

- Suspend/resume must work reliably on every supported device.
- Wakeup sources (modem, touch, RTC, USB) must be configured per device.
- Runtime PM for individual subsystems (GPU, ISP, modem, sensors) must be tuned.
- Thermal throttling policies are per-SoC and often per-device (different thermal designs).

postmarketOS devices are notorious for poor battery life compared to Android, even when all hardware works, because system-level power management integration is incomplete. The scaling plan should include power management as one of the "six hard problems" or at least acknowledge it as a significant per-device effort.

---

## Alternative Approaches Worth Considering

### Device partnerships instead of breadth

Instead of trying to support "most new phones," consider a strategy closer to what Apple does: support a small number of devices extremely well. Partner with 1-2 OEMs (Nothing is already the first target) to produce phones that ship with Expose as the stock OS, or as an officially supported alternative. This trades breadth for depth and eliminates most of the scaling problems in this document.

The counterargument is that breadth drives adoption. But for a new OS, quality on a few devices is probably a stronger adoption driver than mediocre support on many devices. No one switched to iOS because it supported many phones. They switched because the experience on the one phone was exceptional.

If this feels too conservative, a middle path: officially support 5-10 flagship devices with Reference or Supported quality, and let the community handle everything else. Phase 2 in the current plan but as the steady state, not as a stepping stone to Phase 4.

### Treat the compat layer as the primary modem/camera stack, not a fallback

The document frames native modem/camera as the goal and compat as the fallback. What if the framing were reversed? What if Expose's official position were: modems and cameras run via the Android compat layer on all devices, and native drivers are a performance optimization applied to Reference devices?

This changes the engineering priorities. Instead of building native modem and camera stacks and then also building compat bridges, you build the compat bridges first and make them excellent. Native drivers become an optimization for devices where the team has deep investment, not a prerequisite for device support.

This might sound defeatist, but it aligns with the document's own insight: the parts that matter most for Expose's differentiation (rendering, touch, gestures, scrolling) are all native. Modems and cameras are commodity infrastructure that users expect to work but do not associate with OS quality. Making the compat path first-class rather than a fallback might be more honest about where Expose adds value.

### Kernel: consider per-SoC-family rather than per-device or unified

The document presents a binary choice: per-device stripped kernels (current) or GKI-style unified kernel (Phase 4). A middle ground may be better: per-SoC-family kernels. One kernel for all Snapdragon 8 Gen 4 devices, one for all Dimensity 9400 devices, etc. This captures most of the sharing benefit (devices on the same SoC share the vast majority of kernel code) without the bloat of a truly universal kernel. It also aligns with the device support package hierarchy proposed in the document (devices/ -> qualcomm/ -> common/).

### Build a device compatibility test suite early

Rather than defining tiers by prose description, define them by automated test suite. A device passes the Reference test suite or it does not. A device passes the Community test suite or it does not. The test suite becomes the source of truth for tier membership, not a human judgment call.

This also helps community contributors: "port Expose to your phone and run the test suite" is a much clearer instruction than "make it work well enough for the Community tier."

---

## Specific Corrections and Nits

- The market share numbers in the SoC table ("~35-40% globally" for both Qualcomm and MediaTek) should cite a source. These numbers fluctuate significantly by quarter and region. As of late 2025, MediaTek actually exceeded Qualcomm in global smartphone SoC shipments. Getting this wrong could lead to misallocating effort.

- The document says Unisoc is "~10%" market share. This overstates it for the "new phones worth targeting" category. Unisoc's share is concentrated in very low-end devices (sub-$100) that likely cannot deliver the Expose experience. The document should either lower this estimate for the relevant segment or explicitly exclude Unisoc from the planning horizon.

- "Google Tensor" is listed as "~5%, Pixel only" but Tensor uses a Samsung-fabbed SoC with a variety of IP blocks (Samsung modem, Imagination or Mali GPU depending on generation). The document should clarify that Tensor is not really its own SoC family for planning purposes -- it is closer to a Samsung Exynos variant with a different GPU.

- The effort estimate "2-4 weeks" per new device within a supported SoC family is optimistic. This likely covers only "boots and displays something." Getting to "daily-drivable" (working calls, camera, Bluetooth audio, GPS, NFC) is more like 6-12 weeks per device even within a supported family, based on postmarketOS and LineageOS experience. The estimate should be qualified: "2-4 weeks to boot, 6-12 weeks to daily-driver status."

- The document does not mention audio routing at all. Audio routing (earpiece, speaker, headphones, Bluetooth, USB-C audio) is per-device and often painful on mobile Linux. It should be called out as a subsystem that requires per-device work, probably under the "manageable" category but explicitly listed.

---

## Key Open Questions the Document Should Add

1. **What is the actual compat container overhead?** The plan relies heavily on per-subsystem Android compat, but no one has built this. What is the memory overhead of running a stripped Android container that only provides telephony + camera? What is the battery impact? These numbers need to exist before committing to this as the scaling strategy.

2. **What happens when Android versions change?** The compat layer presumably tracks a specific AOSP version. When a new Android version ships and vendors release new modem firmware that requires the new telephony stack, the compat layer must be updated. How quickly? Who does this work? Is this a core team responsibility or does each device maintainer handle it?

3. **How does firmware licensing work at scale?** Most mobile firmware (GPU, modem, WiFi, BT) is redistributable only under restrictive vendor licenses. Can Expose legally distribute images containing Qualcomm modem firmware for 50 devices? LineageOS works around this by making users extract their own firmware. Does Expose plan to do the same? This has UX implications (users must have access to a stock ROM for their device to extract firmware).

4. **What is the relationship between device support breadth and app developer targeting?** Expo/React Native apps should work identically across devices if the OS abstraction is clean. But if some devices use compat camera and others use native camera, does the camera API behave identically? If not, app developers must test on multiple device tiers, which undermines the "write once" value proposition.

---

## Bottom Line

The document is a solid first draft of a scaling plan with one genuinely good architectural insight (per-subsystem compat fallback). But it needs to be more honest about costs, more skeptical of its own timeline, and more explicit about the organizational capacity required. The biggest risk is not technical -- it is that the plan describes Phase 4 as if it is the natural consequence of Phase 1-3, when in reality each phase transition requires a step change in team size, funding, and organizational maturity that may not happen. The plan should be written so that Expose succeeds even if it never gets past Phase 2.
