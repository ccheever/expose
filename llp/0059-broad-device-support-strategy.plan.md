# LLP 0059: Broad Device Support Strategy

**Type:** Plan
**Status:** Draft
**Systems:** OS, Kernel, Hardware, Telephony, Camera, Graphics, Tooling
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0003, LLP 0011, LLP 0012, LLP 0018, LLP 0019, LLP 0054, LLP 0058

## Summary

Expose starts with two devices (Nothing Phone 4a Pro, Pixel 10 Pro XL). The long-term goal is to support most new Android phones. This document maps out what that path looks like: the SoC landscape, the six hard per-device subsystems, the architectural decisions that need to happen early to avoid painting ourselves into a corner, and a phased plan for going from 2 devices to broad support.

The core insight is that GPU and display scale well through open standards (Vulkan/Mesa, DRM/KMS). The real bottleneck is modems and cameras, which are the most proprietary and least standardized subsystems. The Android compat layer is not just an app compatibility story — it is a per-subsystem fallback that lets Expose ship on a device before every proprietary interface has been reverse-engineered.

## The SoC Landscape

Modern Android phones cluster around a small number of SoC families. Supporting "most new phones" means covering these:

| SoC Vendor | GPU Family | Mesa Driver | Modem | Approximate Market Share (new phones) |
|---|---|---|---|---|
| **Qualcomm Snapdragon** | Adreno | Turnip (mature) | QMI (proven, open) | ~35-40% globally, dominant in US/India flagships |
| **MediaTek Dimensity** | ARM Mali | PanVK (maturing) | proprietary IPC | ~35-40% globally, dominant in mid-range |
| **Samsung Exynos** | Xclipse (AMD RDNA) or Mali | RADV (desktop-mature) / PanVK | Shannon (proprietary) | ~10%, mostly Samsung phones in some regions |
| **Google Tensor** | Imagination PowerVR or Mali | emerging / PanVK | Shannon (proprietary) | ~5%, Pixel only |
| **Unisoc** | Mali | PanVK | minimal open support | ~10%, budget segment |

Three GPU driver families (Turnip, PanVK, RADV) cover roughly 90%+ of new phones. Modems, cameras, and TEEs are per-vendor and sometimes per-device.

## The Six Hard Problems

### 1. GPU Drivers — The easy part

The decision to use Vulkan via Mesa (LLP 0003) is the single best scaling decision in the project. Mesa already abstracts across GPU families:

- **Turnip** (Qualcomm Adreno) — mature, our starting point
- **PanVK** (ARM Mali) — maturing rapidly, covers MediaTek + Samsung + Unisoc
- **RADV** (AMD RDNA, used in Samsung Xclipse) — desktop-mature, mobile adaptation needed
- **PowerVR** (Imagination, used in Tensor G5) — emerging, Pixel 10 specific risk

**Scaling implications:** The compositor and rendering stack must never assume Adreno-specific Vulkan extensions. Code to the Vulkan 1.1 or 1.2 core spec. Test with Mesa's lavapipe (software Vulkan) as a baseline to catch accidental extension dependencies. When building the compositor (Step 3 in LLP 0058), resist the temptation to use Turnip-specific fast paths without an abstraction — every Turnip-specific path is a portability debt.

PanVK progress is the single most important external dependency for device scaling. MediaTek + Mali is roughly 40% of new Android phones. When PanVK reaches production quality, that unlocks the single biggest class of new devices.

### 2. Modems/Telephony — The real scaling bottleneck

This is where the pain is. The modem landscape:

| Vendor | Protocol | Open Driver Status |
|---|---|---|
| **Qualcomm** | QMI over QRTR | **Strong** — ModemManager works, VoLTE progressing |
| **MediaTek** | proprietary IPC | **Partial** — basic data in some devices, voice/SMS spotty |
| **Samsung Shannon** | proprietary IPC | **Minimal** — `shannon-ril` WIP, no proven open stack |

LLP 0019's design (Rust telephony service wrapping ModemManager) is correct — it provides a clean internal API that can swap backends. But the architecture should also accommodate a **modem escape hatch**: running the Android telephony stack inside the compat container for devices where no open modem driver exists.

This is not a hack. It is how Expose ships on MediaTek and Samsung-modem devices within a year or two instead of five. The Rust telephony service should be designed so it can source its implementation from either ModemManager *or* a bridge to the Android compat layer's telephony, and the rest of the OS does not know the difference.

**VoLTE is non-negotiable.** Carriers are shutting down 2G/3G networks globally. Without VoLTE, voice calls will not work on most networks by 2027-2028. ModemManager's VoLTE support is hardware-specific and must be validated early on each new modem.

### 3. Camera/ISP — The hardest per-device work

Each SoC has a different ISP (Image Signal Processor), and camera quality depends on device-specific tuning:

| SoC | ISP | libcamera Status |
|---|---|---|
| Qualcomm Spectra | Spectra 580/680/etc. | Partial pipeline handler, active work |
| MediaTek | proprietary ISP | No libcamera pipeline handler |
| Samsung | proprietary ISP | No libcamera pipeline handler |
| Google Tensor | co-designed with Samsung | No libcamera pipeline handler |

LLP 0018's "thin, device-specific HAL" approach is right for 2 devices but will not scale to dozens. Camera support should be thought of in tiers:

- **Tier 1 (flagship experience):** Full ISP integration via libcamera, computational photography pipeline, per-device tuning. Reserved for reference devices where the core team invests deep effort. This is the 2-device experience being built now.
- **Tier 2 (good enough):** libcamera with a working pipeline handler, basic viewfinder + capture, no advanced computational photography. Acceptable for supported and community-ported devices where a libcamera pipeline handler exists.
- **Tier 3 (fallback):** Camera runs inside the Android compat container. Not great, but it works. This is how Expose ships camera on 100 devices without 100 ISP integrations.

The camera readiness service (LLP 0018) should be designed to route to either a native libcamera backend or a bridge to an Android compat camera. Do not hardwire it to only the native path.

### 4. Display, Touch, Sensors — Manageable

These are the most standardized subsystems and scale well:

- **Display:** DRM/KMS is the universal Linux display framework. Panel-specific DSI parameters vary per device but the driver infrastructure is shared. Main work per device is extracting display timings from the stock device tree.
- **Touch:** A handful of controller families (Goodix, Focaltech, Synaptics, Novatek) cover most phones. Drivers are upstream or nearly so.
- **Sensors:** The IIO (Industrial I/O) subsystem handles accelerometer, gyroscope, magnetometer, ALS, and proximity. Fairly standardized across devices.
- **WiFi/BT:** ath10k/ath11k/ath12k (Qualcomm), mt76 (MediaTek), and a few others. Firmware blobs are required but drivers are upstream.

These subsystems do not require special architectural decisions for scaling. The main investment is making firmware extraction and device tree patching systematic through build tooling.

### 5. Security/TEE — Per-vendor but deferrable

Each SoC vendor has its own TEE (Qualcomm QTEE, Google Trusty, Samsung TEE). LLP 0012's per-device adapter pattern is correct.

The `ExposeKeystore` service should define a Rust trait interface that per-device adapters implement. When adding a new SoC family, the keystore adapter is one of the required deliverables. This does not need to be perfect for the first 2 devices — just make sure the API surface is clean enough that adding a third adapter does not require redesigning the interface.

### 6. Per-Device Feel Tuning — The quality differentiator

LLP 0054 is where Expose can match Apple's quality philosophy at scale. But the current plan assumes human tuning per device, which does not scale beyond reference devices.

Three mechanisms address this:

**Self-calibration at first boot.** The device should measure its own digitizer latency, display response curve, haptic actuator characteristics, and audio latency, then select from a library of tuning profiles or interpolate between them. Human tuning is reserved for reference devices; self-calibration covers community-ported devices. This is listed as an open question in LLP 0054 — it should become a core requirement for the scaling plan.

**Parameter inheritance.** Define a hierarchy: SoC family defaults, then device family defaults, then device-specific overrides. A new Snapdragon 8 Gen 4 phone starts with Snapdragon 8 family defaults and only needs per-device overrides for things that actually differ (display panel response, haptic motor characteristics, etc.).

**Bundle format.** A structured format (TOML or similar) per device, stored in a well-known directory, loadable at boot. The format should be extensible so new parameter domains can be added without breaking existing bundles.

## Architectural Decisions to Make Early

These are cheap to get right now and expensive to fix later.

### Device support package structure

Device-specific code should be organized in the repo in a predictable structure. Something like:

```
devices/
  qualcomm/                           # SoC family
    common/                           # Shared across Qualcomm devices
      kernel-config-fragment
      gpu-firmware-manifest
      modem-config
    nothing-phone-4a-pro/             # Specific device
      device-tree-overlay
      display-timings
      camera-sensor-config
      feel-parameters.toml
      firmware-manifest
    oneplus-13/
      ...
  tensor/
    common/
    pixel-10-pro-xl/
      ...
  mediatek/
    common/
    ...
```

This makes it obvious what is shared versus per-device, and lets you see at a glance how much work a new device requires.

### Hardware abstraction trait interfaces

Define Rust trait interfaces for the subsystems that vary per device:

- `ModemBackend` — implementations for QMI, Shannon, MediaTek, or Android-compat-bridge
- `CameraBackend` — implementations for libcamera-native or Android-compat-bridge
- `KeystoreBackend` — implementations for QTEE, Trusty, generic TEE
- `HapticBackend` — actuator-specific amplitude/frequency mapping

These do not need full implementations yet. But having the traits defined early means the Pixel 10 port (Step 27 in LLP 0058) tests whether the abstraction actually works before it has been committed to across 50 devices.

### Build system that scales

The current approach (custom scripts for Nothing Phone) is correct for Phase 1 but will not scale to 20+ device images. LLP 0011 dismissed Yocto/OpenEmbedded as overkill, but it is exactly the right tool for "dozens of hardware targets with per-device image customization." The project does not need to adopt Yocto now, but build artifacts (kernel config fragments, device tree overlays, firmware manifests, rootfs overlays) should be structured in a way that a future Yocto layer can consume them.

**Generic Kernel Image (GKI) approach.** Android solved the kernel scaling problem with GKI — one kernel binary with broad device support compiled in, device-specific behavior via loadable modules and device tree. Consider whether Expose should eventually move from "stripped kernel for exactly two devices" (the current LLP 0011 philosophy) to "one Expose kernel image that boots on all supported devices." This is a major shift but it is how you go from 10 to 100 devices without maintaining 100 kernel configs.

### Android compat as a per-subsystem fallback

The Waydroid/Android compat layer (Step 16 in LLP 0058) should be designed as a per-subsystem bridge, not all-or-nothing. A device might run:

- Native GPU rendering (Mesa/Vulkan)
- Native display and input (DRM/KMS, libinput)
- Native compositor, gesture recognition, scroll physics
- Android-compat modem (for devices without open modem drivers)
- Android-compat camera (for devices without libcamera ISP support)

This is how Expose supports 50 devices in year 2 instead of 5. The parts that matter most for feel (rendering, touch, gestures, scrolling) are all native. The parts that are most proprietary (modem, camera) fall back to the compat layer where needed.

A phone running Expose with native compositor + native input + Android-compat modem + Android-compat camera is still a dramatically better experience than stock Android for the things Expose cares about most.

## Device Compatibility Tiers

Define what "supported" means at different levels:

| Tier | What Works | Who Maintains | Quality Bar | Example |
|---|---|---|---|---|
| **Reference** | Everything, tuned to perfection, benchmarked against golden interactions | Core team | Subjectively comparable to iOS | Nothing Phone 4a Pro, Pixel 10 |
| **Supported** | All core features, tested each release, device-specific tuning | Core team + vendor partner | Reliable daily driver | Future flagship partnerships |
| **Community** | Core features work, some subsystems via compat layer, community-tuned parameters | Community maintainers | Functional daily driver with known gaps | Enthusiast-ported devices |
| **Basic** | Boots, display + touch + WiFi work, heavy compat layer use | Community, best-effort | Usable but rough edges | New / experimental ports |

Apple has 1 tier (they make the hardware). Android effectively has 2 (Google devices, OEM devices). Expose should plan for 4 from the start, even if only the Reference tier exists for the first year. Defining tiers early sets expectations for what quality bar a device port must meet before it is listed as "supported."

## Phased Roadmap

### Phase 1: Foundation (current — 2 devices)

This is Steps 0-27 in LLP 0058. The key output is not just "it works on 2 phones" — it is clean abstraction boundaries that were tested by porting from device 1 to device 2. Step 27 (Pixel 10 port) is the most important architectural validation in the project. Every place where the port requires restructuring generic code reveals a missing abstraction.

Deliverables for scaling:
- [ ] Device support package directory structure established
- [ ] Rust trait interfaces defined for modem, camera, keystore, haptics backends
- [ ] Parameter bundle format defined (LLP 0054)
- [ ] Compositor verified to work on two different GPU families (Turnip, PanVK or PowerVR)
- [ ] Telephony service verified to work with ModemManager and at least one fallback path

### Phase 2: SoC family expansion (3-10 devices)

Pick 2-3 more devices that each prove something new:

- **Another Snapdragon phone** (e.g. OnePlus 13 or Samsung Galaxy with Snapdragon) — validates that Qualcomm support generalizes beyond Nothing Phone. Should be substantially less work than the Nothing Phone bring-up if the abstractions are right.
- **A MediaTek Dimensity device** — first new GPU family (Mali / PanVK), first new modem family (MediaTek proprietary, likely using Android-compat modem fallback initially).
- **A Samsung Galaxy with Exynos** — tests Xclipse/RDNA GPU (RADV) + Shannon modem. If the Android-compat modem fallback works for Pixel 10's Shannon, it should work here too.

Each new SoC family is roughly 3-5 months of work (per LLP 0011's estimates). Each new device within an already-supported family is roughly 2-4 weeks. This phase proves the device support package model works.

Deliverables for scaling:
- [ ] At least one device per major SoC family boots and is daily-drivable
- [ ] Android-compat modem fallback validated on a non-Qualcomm device
- [ ] Android-compat camera fallback validated on a device without libcamera ISP support
- [ ] Build tooling produces images for 5+ devices without per-device build scripts
- [ ] Self-calibration prototype: new device boots and measures its own hardware characteristics

### Phase 3: Community enablement (10-50 devices)

Open device porting to the community:

- Publish a "how to port Expose to a new device" guide covering kernel, device tree, firmware extraction, driver bring-up, parameter tuning, and the quality bar for each tier
- Release tooling for firmware extraction, device tree adaptation, and parameter tuning
- Define the Community and Basic tier quality bars formally
- Set up a device compatibility database (structured data, not just a wiki)
- Establish a CI pipeline that builds and smoke-tests images for all supported devices
- Self-calibration becomes the default path for community devices (human tuning reserved for Reference/Supported tiers)

Deliverables for scaling:
- [ ] At least 3 community-maintained device ports exist without core team involvement
- [ ] Device porting guide exists and is validated by someone who was not involved in writing it
- [ ] CI builds and smoke-tests images for all supported devices on every commit to main
- [ ] Self-calibration produces acceptable feel parameters on untested hardware

### Phase 4: Broad support (50+ devices)

At this scale, manual processes break down. Required:

- **GKI-style unified kernel** — one kernel binary that boots on all supported devices via device tree and loadable modules. Maintaining 50+ kernel configs is not sustainable.
- **Yocto or equivalent build system** — image generation for many device targets with per-device customization layers.
- **Device farms** — automated testing on physical hardware for Reference and Supported tier devices. Community tier devices tested by their maintainers.
- **OEM partnerships** — for firmware documentation, pre-release hardware, and the Supported tier quality bar. Vendor relationships (already identified as an advantage in LLP 0011) become essential at this scale.
- **Release trains** — a release process that does not block on one device's regression. Tiers define which devices gate a release.

## What to Prioritize Now

In rough order of "cheapest to get right early, most expensive to fix later":

1. **Do not use Adreno-specific Vulkan extensions** in the compositor. Code to Vulkan core.
2. **Define the Rust trait interfaces** for device-varying subsystems (modem, camera, keystore, haptics) even if only one implementation exists.
3. **Design the telephony service** to accept either a ModemManager backend or an Android-compat-bridge backend.
4. **Design the camera service** to accept either a native libcamera backend or an Android-compat-bridge backend.
5. **Establish the device support package directory structure** in the repo.
6. **Define the parameter bundle format** for per-device tuning (LLP 0054).
7. **Contribute kernel and driver work upstream** to mainline Linux — every patch that lands upstream is maintenance Expose does not have to do, and it makes future devices easier for everyone.
8. **Track Mesa PanVK progress** — MediaTek + Mali is roughly 40% of new Android phones. When PanVK reaches production quality, that unlocks the single biggest class of new devices.

Things that can wait until Phase 2 or later:

- GKI-style unified kernel (only matters at 10+ devices)
- Yocto build system (only matters at 10+ device images)
- Self-calibration (only matters at 10+ devices, though the architecture should accommodate it)
- OEM partnerships (only matter when there is something to show)

## Effort and Timeline Estimates

| Phase | Devices | Approximate Timeline | Key Dependency |
|---|---|---|---|
| Phase 1 | 2 (Nothing Phone, Pixel 10) | Current through initial daily-driver | GPU driver validation, React Native on compositor |
| Phase 2 | 3-10 | After Phase 1 daily-driver milestone | Mesa PanVK maturity for MediaTek/Mali |
| Phase 3 | 10-50 | ~1-2 years after Phase 2 starts | Community interest and porting tooling |
| Phase 4 | 50+ | ~2-4 years after Phase 2 starts | OEM partnerships, GKI kernel, build infrastructure |

Per LLP 0011's estimates, each new SoC family costs roughly 3-5 months, and each new device within a supported family costs roughly 2-4 weeks. The Android-compat fallback for modem and camera compresses the SoC family cost significantly — a new SoC family with compat modem and compat camera might be brought up in 4-6 weeks (kernel + display + touch + GPU), with native modem and camera following later if the open driver situation improves.

## Open Questions

1. **When should the GKI transition happen?** A single kernel binary simplifies everything but requires a different kernel maintenance philosophy. The right time is probably when the third SoC family is added.
2. **How much of self-calibration can replace human tuning?** For reference devices, probably very little — human taste matters. For community devices, probably 80-90% of parameters can be automatically derived.
3. **Should Expose invest in reverse-engineering MediaTek modem protocols?** MediaTek is roughly 40% of the market. The Android-compat modem fallback works, but a native driver would be a significant competitive advantage and contribution to the Linux mobile ecosystem.
4. **What is the minimum hardware spec?** At some point, old or very low-end hardware is not worth supporting. A floor (e.g. "Vulkan 1.1 capable GPU, 6+ GB RAM, 64-bit ARM") should be defined to avoid spending effort on hardware that cannot deliver the Expose experience.
5. **Should Expose pursue OEM partnerships early?** A partnership with a device manufacturer (like Nothing, already the first target) could provide firmware documentation, ISP details, and pre-release hardware access that dramatically reduces per-device bring-up cost. The tradeoff is that partnerships create obligations and influence priorities.
