# Review of LLP 0059: Broad Device Support Strategy

**Reviewer:** Claude (Opus 4.6, fresh session)
**Date:** 2026-04-08

## Overall Assessment

The document is well-structured and the core thesis is sound: GPU/display scale through open standards, modems/cameras are the real bottleneck, and the Android compat layer is a per-subsystem fallback, not just an app story. The phased roadmap is realistic and the prioritization of "cheap now, expensive later" decisions is good.

That said, there are several significant blind spots and a few areas where the plan is either too optimistic or underspecified.

## Issues

### 1. The per-subsystem compat bridge is the most important idea and the least explored

The document's strongest insight — that modem and camera can run in the compat layer while compositor/input/GPU are native — is treated as obvious. It isn't. This is architecturally very different from running Waydroid for apps:

- The Android container would need to start at boot, not lazily when an Android app launches. That means paying the memory and power cost of a running Android runtime always, even if no Android apps are installed.
- The container needs elevated privileges: access to `/dev/modem`, camera device nodes, audio hardware for call routing. This conflicts with the container's security posture.
- Call audio routing: an incoming call arrives via the compat-layer modem, but audio needs to route through the native PipeWire stack to the earpiece. That cross-boundary audio path has latency and reliability implications.
- Camera viewfinder latency: LLP 0018 goes to great lengths to achieve direct ISP-to-compositor buffer paths. A compat-layer camera adds buffer copies and process hops that undermine that work.

This is essentially the Halium/Ubuntu Touch architecture, which works but has been a persistent source of bugs and performance issues in those projects. The document should either (a) acknowledge these challenges and flag them as Phase 2 engineering work, or (b) sketch the bridge architecture enough to show it's tractable.

### 2. Missing: bootloader unlock as a hard constraint

The document implicitly assumes all target devices have unlockable bootloaders. Many Android phones — especially carrier-locked devices in the US, many Xiaomi/Oppo/Vivo variants in certain regions, and some Samsung models — have permanently locked bootloaders. This isn't just a fringe issue; it eliminates a meaningful percentage of the addressable device base. The minimum hardware spec (open question #4) should include "unlockable bootloader" as a non-negotiable requirement, and the document should acknowledge that this limits the addressable market.

### 3. Missing: firmware blob licensing and redistribution

The firmware extraction scripts (in `scripts/`) pull blobs from stock Android images. The document doesn't address whether Expose can legally redistribute these blobs in pre-built device images. Most firmware blobs (GPU, modem, WiFi, DSP) are licensed from the SoC vendor to the OEM, not to downstream redistributors. This means:

- Pre-built Expose images may need to ship without firmware, with a first-boot step that extracts blobs from a stock Android image the user provides.
- Or Expose needs its own firmware redistribution agreements with Qualcomm, MediaTek, etc.
- This significantly affects the user experience for community-tier devices and should be called out.

### 4. Missing: display form factor diversity

Modern Android phones have notches, punch-hole cameras, under-display cameras, rounded display corners, foldable inner/outer screens, and flip phone configurations. The compositor and UI framework need to handle safe areas, display cutouts, and screen folding events. This isn't just a driver issue — it's a framework issue. The device support package should include display geometry metadata (cutout position, corner radii, fold axis) and the compositor needs to consume it. This is absent from the "Display, Touch, Sensors — Manageable" assessment.

### 5. Power management deserves its own section in "The Six Hard Problems"

The document covers six per-device challenges but omits power management, which varies significantly per SoC: Qualcomm uses RPMH (Resource Power Manager Hardware), MediaTek uses SCPSYS, Samsung/Tensor has its own power domain hierarchy. CPU frequency scaling, GPU power states, modem sleep, and suspend/resume behavior are all SoC-specific. LLP 0017 covers this but it isn't reflected in the scaling plan. Getting acceptable battery life on a new SoC family is often 2-4 weeks of tuning on top of the basic bring-up.

### 6. Audio codec diversity is understated

Section 4 groups audio under "Manageable" alongside WiFi/BT and sensors. Audio codec routing is actually one of the more painful per-device tasks. Each phone has a different codec (Qualcomm WCD938x, Cirrus Logic CS35Lxx, Realtek, etc.) with a different routing topology. UCM (Use Case Manager) profiles are per-device. Getting earpiece + speaker + headphone + Bluetooth routing right for calls is significant per-device work — easily a week, and it's a blocker for telephony. This should move from "manageable" to a callout in the modem/telephony section or get its own mention.

### 7. The per-device timeline estimates may be optimistic

"2-4 weeks for a new device within a supported family" assumes peripheral drivers (display panel, touch controller, camera sensor) work without issues. In practice, even within the same SoC family, different phones use different display panels (with different DSI init sequences), touch controllers, camera sensors, and board layouts. The Snapdragon 8 Gen 3 in a Samsung Galaxy S24 and a OnePlus 12 share the SoC but differ in nearly every peripheral. 4-8 weeks is more realistic for a same-family device with all subsystems working.

### 8. Missing: the OTA/update story

Scaling to 50+ devices means shipping updates to 50+ device configurations. The update pipeline, per-device testing matrix, and rollback story become major engineering investments. The document mentions "OTA updates" once (in LLP 0058 Step 24) but doesn't address how the update system scales. Does every device get its own update channel? Does a release block on all Reference + Supported devices passing? What happens when a kernel update breaks one device but not others? This ties into the build system and tier discussions but deserves explicit treatment.

### 9. Vulkan version floor needs to be specific

The document says "code to Vulkan 1.1 or 1.2 core spec." These are meaningfully different — VK_KHR_timeline_semaphore and VK_EXT_descriptor_indexing are optional in 1.1 but core in 1.2. Pick one as the floor (probably Vulkan 1.1, since older Mali GPUs may not support 1.2) and document which extensions are required vs. have fallback paths. This is a decision that affects every line of compositor code written from Step 3 onward.

## Suggestions

### 10. Novel idea: declarative device manifest

Instead of hardcoding which subsystems use native vs. compat backends, the device support package should include a manifest:

```toml
[backends]
gpu = "native-mesa-turnip"
modem = "compat-android"
camera = "native-libcamera"
keystore = "native-qtee"
haptics = "native"
audio-codec = "native-ucm"
```

The system reads this at boot and wires up the right backends. This makes it explicit per device, allows gradual migration (change `modem = "compat-android"` to `modem = "native-qmi"` when the driver is ready), and gives community porters a clear checklist of what they need to implement.

### 11. Novel idea: structured device porting workflow

Rather than just a guide document, define device porting as a partially-automated workflow:

1. Run a diagnostic tool on stock Android that captures device tree, display parameters, touch controller ID, sensor list, modem model, camera sensor IDs, audio codec, firmware blob inventory.
2. Feed the output to `expose-device-init`, which generates a skeleton device support package with the device tree overlay, firmware manifest, and a default backend manifest (everything set to compat except GPU/display/touch).
3. The porter iterates: switch subsystems from compat to native one at a time, validating each.

This dramatically lowers the barrier for community ports and ensures consistency across device packages.

### 12. Reference Android Treble

Android's Project Treble (framework/vendor split with stable HAL interfaces) was designed to solve exactly the device scaling problem. Expose is building a similar architecture — OS framework vs. device-specific backends. Treble's lessons are relevant: what worked (stable interfaces reduced OEM update lag), what didn't (the vendor partition is still a mess, GSI images barely work on most devices). A brief "lessons from Treble" section would strengthen the document.

### 13. Community governance model

Phase 3 depends heavily on community device porters. The document needs to address: Who decides when a port moves between tiers? What happens when a maintainer disappears? Who owns the CI infrastructure? What's the process for accepting a new device into the repo? postmarketOS has a well-defined process for this (device pages, testing maturity levels, maintainer requirements) that's worth studying.

## Summary

The document's strategic framing is strong — the insight that compat-layer-per-subsystem is the scaling accelerator is correct and important. The phased roadmap is realistic. The main gaps are: (1) the compat bridge architecture needs much more detail, (2) several practical constraints (bootloader lock, firmware licensing, display diversity, audio codecs, power management) are either missing or understated, and (3) the community/governance dimension of Phase 3-4 is absent. The per-device timeline estimates are likely 2x optimistic for same-family devices.

None of these are reasons to reject the plan. They're reasons to expand a few sections and add a couple more open questions before accepting it.
