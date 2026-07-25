# LLP 0059: Broad Device Support Strategy

**Type:** Plan
**Status:** Draft
**Systems:** OS, Kernel, Hardware, Telephony, Camera, Graphics, Tooling
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-11
**Related:** LLP 0002, LLP 0003, LLP 0011, LLP 0012, LLP 0017, LLP 0018, LLP 0019, LLP 0054, LLP 0058, LLP 0088, LLP 0089, LLP 0142

> **Authority note (2026-07-21, LLP 0137 acceptance):** The single
> display-island spike LLP 0137 authorizes for the Nothing 4a Pro (window
> ending 2026-08-19) is a named, dated departure from this Plan's
> display-stays-native recommendation, not an instantiation of this Plan's
> compat model (which excludes GPU/display/touch from compat defaults). The
> formal per-device Decision requirement is LLP 0137's own stricter rule.
> Promoting any island to standing architecture requires the RFC this Plan
> says such a strategy would warrant.

> **Authority note (2026-07-25, LLP 0142 acceptance):** LLP 0142
> (Accepted) is that RFC. Binding ceilings now apply over this Plan's tier
> table: Tier 4 vendor islands are outside Supported and Reference
> eligibility, Reference critical backends are native-only, and
> Community/Basic use of Tier 4 needs a per-device distribution Decision — a
> tier-suite pass alone never suffices. Non-clean dependencies must be exact
> and wildcard-free with Accepted admission authority, so the porting
> scaffold's "everything set to compat except GPU/display/touch" default is
> void: ports start clean and admit exact backends per device.

## Summary

Expose starts with one primary bring-up device (Nothing Phone 4a Pro) and one bounded non-primary research track. The current secondary candidate is Pixel 10 Pro XL, but it is not a guaranteed supported device unless it clears LLP 0087's gates. The planning assumption should be a **small number of deeply supported devices plus opportunistic community ports**, not near-term support for most new Android phones. This document maps out what wider support would require: the SoC landscape, the hard per-device subsystems, the architectural decisions that need to happen early, and a phased plan for going from a strong primary path plus one bounded secondary effort to a broader but still economically realistic ecosystem.

The core insight is that GPU and display scale well through open standards (Vulkan/Mesa, DRM/KMS). The real bottleneck is modems and cameras, which are the most proprietary and least standardized subsystems. If Android compatibility is pursued in the future, the Android compat layer could potentially serve as a per-subsystem fallback — letting Expose ship on a device before every proprietary interface has been reverse-engineered. This possible per-subsystem compat strategy would warrant its own architectural RFC and its own dedicated implementation plan if and when the compat layer itself is designed.

The plan is designed to deliver value at every phase. Even if Expose never advances past Phase 2 (a handful of devices done extremely well), the architecture should be sound and the product should be excellent. Phases 3 and 4 are opportunities, not requirements.

## Prerequisites

Before discussing device scaling, two hard constraints limit which devices can run Expose at all:

**Unlockable bootloader.** Expose must flash a custom kernel and root filesystem. Devices with permanently locked bootloaders — carrier-locked phones in the US, many Xiaomi/Oppo/Vivo variants in certain regions, some Samsung models — cannot run Expose regardless of hardware support. This is a non-negotiable prerequisite that eliminates a meaningful portion of the installed base. Device selection at every phase should prioritize phones and manufacturers with a strong bootloader unlock story (Google Pixel, Nothing, OnePlus, most Xiaomi global variants).

**Firmware blob availability.** GPU, modem, WiFi, DSP, and camera firmware are proprietary blobs licensed from SoC vendors to OEMs. Expose almost certainly cannot redistribute these blobs in pre-built images without its own licensing agreements. This means either:

- Users extract firmware from their stock Android installation at Expose install time (the LineageOS/postmarketOS model). This works but adds friction to the install process.
- Expose negotiates redistribution agreements with SoC vendors. This is feasible for Reference/Supported tier devices where vendor partnerships exist, unlikely for Community tier.
- A hybrid: Reference/Supported images ship with licensed firmware; Community images require user-supplied firmware.

The install experience for community devices will inherently be rougher than for reference devices. The install tooling should make firmware extraction as painless as possible.

## The SoC Landscape

Modern Android phones cluster around a small number of SoC families. Any serious attempt at wider support eventually runs into these:

| SoC Vendor | GPU Family | Mesa Driver | Modem | Market Position |
|---|---|---|---|---|
| **Qualcomm Snapdragon** | Adreno | Turnip (mature) | QMI (proven, open) | ~35-40% globally, dominant in US/India flagships |
| **MediaTek Dimensity** | ARM Mali | PanVK (maturing) | proprietary IPC | ~35-40% globally, dominant in mid-range |
| **Samsung Exynos** | Xclipse (AMD RDNA) or Mali | RADV (desktop-mature) / PanVK | Shannon (proprietary) | ~10%, Samsung phones in some regions |
| **Google Tensor** | Imagination PowerVR or Mali | emerging / PanVK | Shannon (proprietary) | ~5%, Pixel only (effectively a Samsung Exynos variant with different GPU IP) |
| **Unisoc** | Mali | PanVK | minimal open support | ~10%, concentrated in sub-$100 devices likely below Expose's hardware floor |

Market share numbers are approximate and vary significantly by region and quarter. MediaTek has recently exceeded Qualcomm in global SoC shipments. Tensor is not a truly independent SoC family for planning purposes — it shares Samsung's modem and much of its SoC architecture.

Three GPU driver families (Turnip, PanVK, RADV) cover roughly 90%+ of new phones. Modems, cameras, and TEEs are per-vendor and sometimes per-device.

## The Hard Per-Device Problems

### 1. GPU Drivers — The easy part

The decision to use Vulkan via Mesa (LLP 0003) is the single best scaling decision in the project. Mesa already abstracts across GPU families:

- **Turnip** (Qualcomm Adreno) — mature, our starting point
- **PanVK** (ARM Mali) — maturing rapidly, covers MediaTek + Samsung + Unisoc
- **RADV** (AMD RDNA, used in Samsung Xclipse) — desktop-mature, mobile adaptation needed
- **PowerVR** (Imagination, used in some Tensor generations) — emerging, Pixel-specific risk

**Vulkan version floor: 1.1.** Vulkan 1.1 is the minimum, not 1.2. Older Mali GPUs may not support 1.2, and requiring it would exclude devices unnecessarily. Features that are core in 1.2 but optional in 1.1 (timeline semaphores, descriptor indexing) should have fallback paths if used. The compositor must never assume Adreno-specific extensions — code to Vulkan 1.1 core. Test with Mesa's lavapipe (software Vulkan) as a baseline to catch accidental extension dependencies.

PanVK progress is the single most important external dependency for wider support. MediaTek + Mali is roughly 40% of new Android phones. If PanVK reaches production quality, that unlocks the single biggest class of additional devices.

### 2. Modems/Telephony — The real scaling bottleneck

The modem landscape:

| Vendor | Protocol | Open Driver Status |
|---|---|---|
| **Qualcomm** | QMI over QRTR | **Strong** — ModemManager works, VoLTE progressing |
| **MediaTek** | proprietary IPC | **Partial** — basic data in some devices, voice/SMS spotty |
| **Samsung Shannon** | proprietary IPC | **Minimal** — `shannon-ril` WIP, no proven open stack |

LLP 0019's design (Rust telephony service wrapping ModemManager) is correct — it provides a clean internal API that can swap backends. If Android compatibility is pursued in the future, the architecture could also accommodate an Android-compat modem backend for devices where no open modem driver exists. See the "Per-Subsystem Compat Bridge Architecture" section below for the possible architectural implications.

**MediaTek modems are not optional for broader support.** MediaTek is roughly 40% of the market. Without a native MediaTek modem driver, Expose remains a Qualcomm-centric platform with only selective expansion elsewhere. This is a top-level risk, not an open question. If Android compatibility is pursued in the future, a compat modem fallback could serve as an interim path, but native driver support or vendor partnerships remain the preferred long-term approach.

**VoLTE is non-negotiable.** Carriers are shutting down 2G/3G networks globally. Without VoLTE, voice calls will not work on most networks by 2027-2028. ModemManager's VoLTE support is hardware-specific and must be validated early on each new modem.

**Carrier certification.** Selling a phone OS commercially requires carrier certification for VoLTE, VoWiFi, and emergency calling (E911/112) in most markets. This is per-device, per-carrier, and typically requires submitting the device for testing. Reference tier devices with OEM partnerships may achieve carrier certification. Community tier devices almost certainly will not, meaning VoLTE may not work on all carriers even if the modem driver is functional. This is a business constraint, not a technical one, but it limits what "supported" means in practice.

### 3. Camera/ISP — The hardest per-device work

Each SoC has a different ISP (Image Signal Processor), and camera quality depends on device-specific tuning:

| SoC | ISP | libcamera Status |
|---|---|---|
| Qualcomm Spectra | Spectra 580/680/etc. | Partial pipeline handler, active work |
| MediaTek | proprietary ISP | No libcamera pipeline handler |
| Samsung | proprietary ISP | No libcamera pipeline handler |
| Google Tensor | co-designed with Samsung | No libcamera pipeline handler |

LLP 0018's "thin, device-specific HAL" approach is right for 2 devices but will not scale to dozens. Camera support should be thought of in tiers:

- **Tier 1 (flagship experience):** Full ISP integration via libcamera, computational photography pipeline, per-device tuning. Reserved for Reference devices where the core team invests deep effort. This is the 2-device experience being built now.
- **Tier 2 (good enough):** libcamera with a working pipeline handler, basic viewfinder + capture, no advanced computational photography. Acceptable for Supported and Community devices where a libcamera pipeline handler exists.
- **Tier 3 (fallback):** If Android compatibility is pursued, camera could run inside the Android compat container.

**Tier 3 honesty:** If pursued, a compat-layer camera would likely produce a worse experience than the stock Android camera on the same device, not just "not great." Containerization would add buffer copies and process hops on top of the standard Android camera pipeline. LLP 0018's zero-copy ISP-to-compositor buffer path, gesture-triggered pre-warming, and direct native compositor integration would all be impossible through the compat bridge. For devices where only Tier 3 camera is available, the pragmatic approach may be to launch the stock Android camera app inside the compat container rather than bridging camera functionality into a native Expose camera app. Photos taken in the Android app should appear in Expose's gallery. This is worse from a UX integration standpoint but probably produces better actual photos.

The camera readiness service (LLP 0018) should be designed to be extensible. If Android compatibility is pursued in the future, it could route to either a native libcamera backend or a compat bridge. Do not hardwire it to only a single backend path.

For Reference-tier devices, "camera support" must include **camera feel**, not just image capture. Bring-up should measure and tune preview startup latency, preview frame stability, shutter feedback timing, and capture-to-gallery smoothness in addition to raw photo quality.

### 4. Power Management — Per-SoC and non-trivial

Power management is one of the hardest problems in mobile Linux and varies significantly per SoC. It is not just about individual subsystem drivers — it is about system-level coordination:

- **Power domain architectures differ.** Qualcomm uses RPMH (Resource Power Manager Hardware), MediaTek uses SCPSYS, Samsung/Tensor has its own power domain hierarchy. Each requires different kernel drivers and configuration.
- **Suspend/resume must work reliably** on every supported device. This is the biggest gap in Linux mobile (acknowledged in LLP 0017). Wake sources (modem, touch, RTC, USB) must be configured per device.
- **Runtime PM** for individual subsystems (GPU, ISP, modem, sensors) must be tuned per SoC.
- **Thermal throttling** policies are per-SoC and often per-device (different thermal designs and cooling solutions).

postmarketOS devices are notorious for poor battery life compared to stock Android, even when all hardware works, because system-level power management integration is incomplete. Getting acceptable battery life on a new SoC family is typically 2-4 weeks of tuning on top of basic driver bring-up.

### 5. Audio Routing — Per-device and blocking for telephony

Each phone has a different audio codec (Qualcomm WCD938x, Cirrus Logic CS35Lxx, Realtek, etc.) with a different routing topology. UCM (Use Case Manager) profiles are per-device and define how audio is routed between earpiece, speaker, headphones, Bluetooth, and USB-C audio.

Getting audio routing right — especially for phone calls, where earpiece routing must work — is significant per-device work, easily a week, and it is a blocker for telephony. If calls don't sound right through the earpiece, the device isn't daily-drivable. PipeWire's mobile maturity is also a factor: codec/DSP integration and power management are still maturing for mobile use cases.

The device support package (see below) should include per-device UCM profiles as first-class artifacts.

### 6. Display, Touch, Sensors, WiFi/BT — Manageable

These are the most standardized subsystems and scale well through existing Linux infrastructure:

- **Display:** DRM/KMS is the universal Linux display framework. Panel-specific DSI parameters vary per device but the driver infrastructure is shared. Main work per device is extracting display timings from the stock device tree.
- **Touch:** A handful of controller families (Goodix, Focaltech, Synaptics, Novatek) cover most phones. Drivers are upstream or nearly so.
- **Sensors:** The IIO (Industrial I/O) subsystem handles accelerometer, gyroscope, magnetometer, ALS, and proximity. Fairly standardized across devices.
- **WiFi/BT:** ath10k/ath11k/ath12k (Qualcomm), mt76 (MediaTek), and a few others. Firmware blobs are required but drivers are upstream.

**Display form factor diversity** is a framework concern beyond drivers. Modern Android phones have notches, punch-hole cameras, under-display cameras, rounded display corners, foldable inner/outer screens, and flip phone configurations. The compositor and UI framework must handle safe areas, display cutouts, and screen folding events. The device support package should include display geometry metadata (cutout position and shape, corner radii, fold axis if applicable), and the compositor must consume it. This is not just a driver issue — it affects layout, gesture recognition edge zones, and status bar placement.

### 7. Security/TEE — Per-vendor but deferrable

Each SoC vendor has its own TEE (Qualcomm QTEE, Google Trusty, Samsung TEE). LLP 0012's per-device adapter pattern is correct.

The `ExposeKeystore` service should define a Rust trait interface that per-device adapters implement. When adding a new SoC family, the keystore adapter is one of the required deliverables. This does not need to be perfect for the first 2 devices — just make sure the API surface is clean enough that adding a third adapter does not require redesigning the interface.

### 8. Per-Device Feel Tuning — The quality differentiator

LLP 0054 is where Expose can match Apple's quality philosophy at scale. But the current plan assumes human tuning per device, which does not scale beyond Reference devices.

Three mechanisms address this at different tiers:

**Parameter inheritance.** Define a hierarchy: SoC family defaults, then device family defaults, then device-specific overrides. A new Snapdragon 8 Gen 4 phone starts with Snapdragon 8 family defaults and only needs per-device overrides for things that actually differ (display panel response, haptic motor characteristics, etc.). This is the primary scaling mechanism and should be implemented in Phase 1.

**Auto-detection at first boot.** Some parameters can be detected by the device itself: screen resolution, refresh rate, touch sample rate, number of cameras, available sensors. These are objective facts, not tuning parameters. The system should detect them and select the appropriate parameter bundle automatically.

**What cannot be self-calibrated.** Many parameters that affect feel cannot be measured by the device without external instrumentation:

- *Digitizer latency:* Absolute touch-to-event latency requires an external reference (high-speed camera + known touch input). The device can measure relative characteristics (jitter, sample rate) but not absolute latency.
- *Display response curve:* Pixel response times require a photodiode or similar sensor. The ambient light sensor is too slow and poorly positioned.
- *Haptic feel:* The phone's own accelerometer might measure actuator response during actuation (clever, worth trying), but the measurement would be noisy and orientation-dependent. Haptic *feel* parameters (what feels good) require human judgment regardless.

For Community tier devices, the realistic approach is: ship with conservative defaults from the SoC family parameter bundle, let community maintainers submit tuned parameters through a structured process with evidence (benchmark traces, side-by-side evaluation notes). Human tuning is reserved for Reference and Supported tiers.

**Bundle format.** A structured format (TOML) per device, stored in a well-known directory, loadable at boot. The format should be extensible so new parameter domains can be added without breaking existing bundles.

## Per-Subsystem Compat Bridge Architecture (Possible Future Approach)

If Android binary compatibility is pursued in the future, one possible approach would be to use the Android compat layer as a per-subsystem fallback — native rendering + native input + compat modem + compat camera. This is architecturally complex and deserves honest treatment.

### How it differs from app compat

Waydroid for app compatibility is a lazy, unprivileged container: it starts when the user launches an Android app and has no special access to hardware. A per-subsystem compat bridge is fundamentally different:

- **Boot-critical.** If the modem runs in the compat container, the container must start at boot — not lazily. The phone cannot make or receive calls until the container is up. This means paying the memory and power cost of a running Android runtime at all times, even if no Android apps are installed.
- **Elevated privileges.** The container needs access to modem device nodes, camera device nodes, and audio hardware for call routing. This conflicts with the container's security posture and requires careful privilege scoping.
- **Cross-boundary audio.** An incoming call arrives via the compat-layer modem, but audio must route through the native PipeWire stack to the earpiece. This cross-boundary audio path has latency and reliability implications. A PipeWire-to-AudioFlinger bridge (or vice versa) must exist and work reliably.
- **Camera viewfinder latency.** A compat-layer camera adds buffer copies and process hops that undermine LLP 0018's zero-copy ISP-to-compositor path.

### Precedent: Halium/Ubuntu Touch

This architecture is essentially what Halium provides for Ubuntu Touch, Lomiri, and similar projects. It works but has been a persistent source of bugs and performance issues. Halium's experience teaches:

- The Android HAL version matters — the compat container must match the vendor HAL version shipped on the device's stock Android. This creates a per-device compatibility matrix.
- When Android versions change and vendors release new modem firmware requiring the new telephony stack, the compat container must be updated. This is ongoing maintenance, not a one-time integration.
- Suspend/resume interaction between the compat container and the native system is fragile. The container must participate in system power management.

### Design implications

Any future compat layer should be designed with per-subsystem granularity from the start. A device backend manifest (see below) declares which subsystems use native vs. compat backends. The system reads this at boot and wires up the right backends.

**Important boundary:** this document does **not** adopt a compat-first device strategy. Native backends remain the primary path for Reference and Supported devices. If Android compatibility is pursued, compat backends are fallback tools for specific subsystems or community ports until a dedicated RFC proves that a broader compat-heavy strategy is acceptable on memory, power, latency, and maintenance cost.

The backend manifest should still be designed to be extensible for future compat backends, but Expose should not plan around compat as the default modem/camera stack without separate evidence and a separate architectural decision.

### What needs to be measured before committing

Before the per-subsystem compat strategy can be validated:

- What is the memory overhead of running a stripped Android container that only provides telephony + camera services? (Ideally under 300-400 MB.)
- What is the battery impact of the always-running container vs. native modem management?
- What is the call setup latency through the compat modem path vs. native?
- What is the camera viewfinder latency through the compat camera path?

These measurements should happen during an explicit future Android-compatibility spike or plan, not be assumed to fall out of the current LLP 0058 sequence.

## Architectural Decisions to Make Early

These are cheap to get right now and expensive to fix later.

### Device support package structure

Device-specific code should be organized in the repo in a predictable structure:

```
devices/
  qualcomm/                           # SoC family
    common/                           # Shared across Qualcomm devices
      kernel-config-fragment
      gpu-firmware-manifest
      modem-config
      feel-parameters.toml            # SoC family defaults
    nothing-phone-4a-pro/             # Specific device
      device.toml                     # Backend manifest (see below)
      device-tree-overlay
      display-timings
      display-geometry.toml           # Cutout position, corner radii
      camera-sensor-config
      feel-parameters.toml            # Device-specific overrides
      firmware-manifest
      ucm/                            # Audio codec routing profiles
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

### Declarative device backend manifest

Each device support package includes a `device.toml` that declares which subsystems use native vs. compat backends:

```toml
[device]
name = "Nothing Phone (4a) Pro"
soc = "qualcomm-snapdragon-7-gen-4"
codename = "nothing-4a-pro"

[backends]
gpu = "native-mesa-turnip"
modem = "native-qmi"
camera = "native-libcamera"
keystore = "native-qtee"
haptics = "native"
audio-codec = "native-ucm"

[display]
cutout = "punch-hole-center"
corner-radius-px = 48
refresh-rates = [60, 120]
```

The system reads this at boot and wires up the right backends. This allows gradual migration and gives community porters a clear checklist. If Android compatibility is pursued in the future, this manifest could also support compat backends (e.g., `modem = "compat-android"`), allowing a new port to start with compat fallbacks and progressively replace them with native drivers.

### Hardware abstraction trait interfaces

Define Rust trait interfaces for the subsystems that vary per device:

- `ModemBackend` — implementations for QMI, Shannon, MediaTek (and potentially an Android-compat-bridge in the future)
- `CameraBackend` — implementations for libcamera-native (and potentially an Android-compat-bridge in the future)
- `KeystoreBackend` — implementations for QTEE, Trusty, generic TEE
- `HapticBackend` — actuator-specific amplitude/frequency mapping
- `AudioRoutingBackend` — codec-specific routing via UCM or compat bridge

These do not need full implementations yet. But having the traits defined early means the first promoted non-primary validation port (Step 28 in LLP 0058, if a candidate clears LLP 0087) tests whether the abstractions actually work before they have been committed to across 50 devices.

### Kernel strategy: per-SoC-family, not unified

The original draft proposed a GKI-style unified kernel at scale. On reflection, this is likely wrong for Expose's situation.

Android needed GKI because uncooperative OEMs were shipping ancient, heavily-patched kernels. GKI forces a separation between Google's kernel core and vendor modules so security patches can ship independently. Expose does not have the uncooperative-OEM problem — it controls its own kernel.

A unified kernel binary is larger, slower to boot (more drivers to probe), and requires that all supported device drivers are compatible with the same kernel version simultaneously. This is hard when different SoC vendors upstream at different rates.

**Recommended: per-SoC-family kernels.** One kernel for all Snapdragon 8 Gen 4 devices, one for all Dimensity 9400 devices, etc. This captures most of the sharing benefit (devices on the same SoC share the vast majority of kernel code) without the bloat of a universal kernel. It aligns naturally with the device support package hierarchy. Implementation: a common base config, with per-SoC-family config fragments layered on top, and per-device config fragments for peripherals.

This scales to 50+ devices while preserving per-SoC optimization. If at some point the SoC families converge enough that a unified kernel becomes attractive, the config fragment approach makes that transition straightforward.

### Build system that scales

The current approach (custom scripts for Nothing Phone and a bounded non-primary research path) is correct for Phase 1 but will not scale to 20+ device images. Build artifacts (kernel config fragments, device tree overlays, firmware manifests, rootfs overlays) should be structured so that a future Yocto layer or equivalent can consume them. The transition to a proper multi-device build system should happen at the start of Phase 2, not Phase 4.

### Structured device porting workflow

Rather than only publishing a guide document, define device porting as a partially-automated workflow:

1. **Inventory.** Run a diagnostic tool on the stock Android device that captures: device tree, display parameters, touch controller ID, sensor list, modem model, camera sensor IDs, audio codec, firmware blob inventory.
2. **Scaffold.** Feed the output to `expose-device-init`, which generates a skeleton device support package: device tree overlay, firmware manifest, `device.toml` with everything set to compat except GPU/display/touch, SoC family feel parameters as defaults.
3. **Iterate.** The porter boots the skeleton image and progressively switches subsystems from compat to native, validating each.

This dramatically lowers the barrier for community ports and ensures consistency across device packages.

### Lessons from Android Treble

Android's Project Treble (framework/vendor split with stable HAL interfaces) was designed to solve the device scaling problem. Expose is building a similar architecture (OS framework vs. device-specific backends). Treble's lessons:

- **What worked:** Stable interfaces between framework and vendor code reduced OEM update lag. The separation of concerns is the right idea.
- **What didn't:** The vendor partition is still a mess. GSI (Generic System Image) barely works on most devices because vendors still violate the interface contracts. Stable interfaces only work if they are actually enforced.
- **Implication for Expose:** The Rust trait interfaces for device backends should have conformance tests. A backend implementation that passes the test suite is considered working. This prevents the "technically implements the interface but doesn't actually work" problem that plagues Treble.

## Device Compatibility Tiers

Define what "supported" means at different levels. Tiers should be defined by automated test suite, not just prose — a device passes the tier test suite or it does not.

| Tier | What Works | Who Maintains | Quality Bar | Test Suite |
|---|---|---|---|---|
| **Reference** | Everything, tuned to perfection, benchmarked against golden interactions | Core team | Subjectively comparable to iOS | Full golden interactions suite + feel evaluation |
| **Supported** | All core features, tested each release, device-specific tuning | Core team + vendor partner | Reliable daily driver | Core functionality suite + regression tests |
| **Community** | Core features work, some subsystems via compat layer, community-tuned parameters | Community maintainers | Functional daily driver with known gaps | Boot + connectivity + call + basic camera |
| **Basic** | Boots, display + touch + WiFi work, heavy compat layer use | Community, best-effort | Usable but rough edges | Boot + display + touch + WiFi |

**Tier promotion:** Moving a device from Basic to Community or Community to Supported requires passing the higher tier's test suite and having a committed maintainer. The test suite is the source of truth, not a human judgment call.

**Developer contract bar:** compat-backed devices may use different backend implementations, but app-visible behavior must remain consistent. A backend that matches the API shape while changing permission semantics, lifecycle ordering, or event behavior has not actually passed the tier bar.

**Maintainer disappearance:** When a Community or Basic tier device's sole maintainer is inactive for two consecutive releases without a test report, the device is demoted: Community drops to Basic, Basic is removed from the build matrix. This prevents shipping broken images. The device can be re-promoted when a new maintainer appears and passes the test suite.

**Carrier certification:** Reference and Supported tier devices may achieve carrier certification through OEM partnerships. Community and Basic tier devices will almost certainly not be carrier-certified. This means VoLTE/VoWiFi may not work on all carriers even if the modem driver is functional. This limitation should be documented per device.

## Maintenance Cost Model

Bring-up is a one-time cost. Maintenance is perpetual. Every supported device is an ongoing tax:

| Activity | Frequency | Who |
|---|---|---|
| Kernel updates: test, patch regressions per device | Each kernel bump | Core team (Reference/Supported), maintainer (Community) |
| Mesa driver updates: validate no GPU regressions | Each Mesa release | Core team |
| Compat container updates: track AOSP version changes | ~Annually | Core team |
| Modem firmware compat: validate after carrier updates | Ongoing | Core team (Reference), maintainer (Community) |
| Security patches: validate per device before release | Each release | Core team (Reference/Supported) |
| Feel parameter updates: re-tune after framework changes | As needed | Core team (Reference), maintainer (Community) |

**Estimated ongoing maintenance cost per tier:**

| Tier | Per-device maintenance | Notes |
|---|---|---|
| Reference | ~0.5 FTE ongoing | Continuous tuning, benchmarking, carrier certification |
| Supported | ~0.1-0.2 FTE ongoing | Test each release, address regressions |
| Community | ~0 core team FTE | Maintainer-driven, demotion policy handles abandonment |
| Basic | ~0 core team FTE | Best-effort, auto-removed if broken |

This means supporting 5 Reference + 10 Supported devices requires roughly 3.5-4.5 FTEs dedicated to device maintenance alone. This is a meaningful commitment and should inform how aggressively Expose expands the Supported tier.

## Near-Term Candidate Reality Check (April 2026 snapshot)

The current evidence supports several distinct roles rather than one undifferentiated "other phone" bucket:

- **Nothing Phone remains the primary reference target.** It still best matches the product ambition: modern Android-class hardware that people might actually want to daily-drive, with a Qualcomm/Adreno stack aligned to Expose's strongest open path.
- **OnePlus is the most realistic premium fallback family.** If Expose needs another phone that is both technically plausible and still feels like a desirable flagship-class device, OnePlus is the clearest near-term answer. It keeps Expose on the Qualcomm/Adreno path, preserves the "cool phone" bar better than Fairphone or PinePhone, and fits the bootloader-unlock requirement better than many Samsung or ASUS options.
- **OnePlus 11 is the safest currently-evidenced fallback.** Official LineageOS device, install, and build documentation exists today, which is the strongest public signal found in this research that unlocking, recovery, and custom-OS iteration are tractable on a premium recent OnePlus device. It is older than the OnePlus 13, but the public bring-up evidence is stronger.
- **OnePlus 13 is the aspirational premium fallback.** It is the more compelling hardware target -- Snapdragon 8 Elite, Adreno 830, large battery, current-flagship industrial design -- and it remains a sensible future Snapdragon validation device. But as of 2026-04-11, the public alt-OS evidence found during this research is thinner than for OnePlus 11. Treat it as promising, not as the better-proven bring-up choice.
- **Fairphone 5 and PinePhone are still useful for narrower goals.** They make sense if the immediate goal is "boot Linux quickly" or "have a known-open experimentation box." They are weaker if the goal is to shape Expose around hardware that feels like a modern premium consumer phone. This is a product-fit judgment, not a claim that those devices are technically uninteresting.
- **ASUS/ROG and many Samsung variants are weaker near-term bets.** The bootloader story is less stable. On 2026-01-13, an ASUS moderator stated that phones released after January 2024 would no longer actively receive the bootloader unlock tool. Samsung remains highly variant- and region-dependent for unlockability, which raises acquisition risk before technical work even starts.

**Phase 1 implication:** Keep Nothing Phone as the schedule-driving primary target. If the Pixel/Tensor path is parked or dropped and Expose wants a premium fallback rather than a bring-up-only box, nominate a OnePlus device first. Prefer **OnePlus 11** when optimizing for bring-up confidence; prefer **OnePlus 13** when optimizing for longer-lived hardware desirability.

Supporting references for this snapshot:

- [OnePlus 11 device page - LineageOS](https://wiki.lineageos.org/devices/salami/)
- [OnePlus 11 install guide - LineageOS](https://wiki.lineageos.org/devices/salami/install/)
- [OnePlus 11 specs - OnePlus](https://www.oneplus.com/us_es/11/specs)
- [OnePlus 13 specs - OnePlus North America](https://www.oneplus.com/us/13/specs)
- [ASUS bootloader unlock tool discontinuation statement (2026-01-13)](https://zentalk.asus.com/t5/zenfone-10/release-bootloader-unlock-tool-discontinuation-products-eol/td-p/500937)

## Phased Roadmap

### Phase 1: Foundation (current — primary device plus bounded secondary research)

**Assumed team:** 2-5 people total (not just device work).

This is Steps 0-27 in LLP 0058 plus the bounded secondary-candidate work in Step 0b. The key output is a strong primary path and explicit evidence about whether a non-primary device deserves deeper investment. If a candidate is later promoted into Step 28, that port becomes the first serious abstraction validation across device families. If no candidate is promoted yet, Phase 1 can still succeed as long as the repo records the blocked areas honestly.

Deliverables for scaling:
- [ ] Device support package directory structure established
- [ ] Rust trait interfaces defined for modem, camera, keystore, haptics, audio routing backends
- [ ] Declarative device backend manifest format defined (`device.toml`)
- [ ] Parameter bundle format defined with SoC family inheritance (LLP 0054)
- [ ] Display geometry metadata consumed by compositor (cutouts, corner radii)
- [ ] At least one non-primary candidate receives a written `Advance`, `Park`, or `Drop for now` result under LLP 0087's gates
- [ ] If a secondary validation target is promoted, the compositor is verified on two different GPU families
- [ ] Telephony service verified to work with ModemManager and at least one fallback path
- [ ] If Android compat is pursued: per-subsystem compat bridge overhead measured (memory, battery, latency)

### Phase 2: SoC family expansion (3-10 devices)

**Assumed team:** 5-10 people, with 2-3 focused on device bring-up.

Pick 2-3 more devices that each prove something new:

- **Another Snapdragon phone** (e.g. OnePlus 13 or Samsung Galaxy with Snapdragon) — validates that Qualcomm support generalizes beyond Nothing Phone. Should be substantially less work than the Nothing Phone bring-up if the abstractions are right. In practice, OnePlus should be the default premium Snapdragon family to try first: OnePlus 11 is the highest-confidence near-term bring-up candidate from publicly visible modding evidence; OnePlus 13 is the more compelling longer-lived flagship if Expose chooses to spend more risk budget for better hardware.
- **A MediaTek Dimensity device** — first new GPU family (Mali / PanVK), first new modem family, first new power management architecture (SCPSYS). This is the highest-value expansion target because it opens up ~40% of the market. MediaTek modem support (native or via future compat path) is a key challenge.
- **A Samsung Galaxy with Exynos** (if Exynos variant is available with unlockable bootloader) — tests Xclipse/RDNA GPU (RADV) + Shannon modem.

**Revised effort estimates.** Per-device effort within a supported SoC family, more honestly:

| Milestone | Effort |
|---|---|
| Boot to shell prompt | 1-2 weeks |
| Display + touch + WiFi working | 1-2 weeks |
| GPU validated, compositor running | 1-2 weeks |
| Audio routing, telephony (native or compat) | 2-4 weeks |
| Camera (native or compat) | 2-4 weeks |
| Power management tuned for acceptable battery life | 2-4 weeks |
| Feel parameter tuning | 1-2 weeks |
| **Total to daily-driver** | **6-12 weeks** |

For a new SoC family, add 2-4 months of kernel/driver work before the per-device clock starts.

Deliverables for scaling:
- [ ] At least one additional non-Qualcomm device path is validated to daily-driver level, or explicitly shown to be blocked on external dependencies
- [ ] Modem fallback strategy validated on a non-Qualcomm device (native driver or, if Android compat is pursued, compat bridge)
- [ ] Camera fallback strategy validated on a device without libcamera ISP support
- [ ] Build tooling produces images for 5+ devices from device support packages
- [ ] `expose-device-init` scaffolding tool works for generating skeleton device packages
- [ ] Per-SoC-family kernel configs with config fragment layering validated
- [ ] Tier test suites defined and automated

### Phase 3: Community enablement (10-50 devices)

**Assumed team:** 10-20 people, with dedicated device/kernel and community management.

Open device porting to the community:

- Publish a "how to port Expose to a new device" guide validated by someone not involved in writing it
- Release the `expose-device-init` scaffolding tool and firmware extraction tooling
- Define Community and Basic tier quality bars as automated test suites
- Set up a device compatibility database (structured data, not just a wiki)
- Establish CI that builds and smoke-tests images for all Supported+ devices on every commit
- Community devices build on community infrastructure (or periodic CI, not per-commit)
- Parameter inheritance from SoC family defaults is the primary feel strategy for community devices

Deliverables:
- [ ] At least 3 community-maintained device ports exist without core team involvement
- [ ] Device porting guide validated by an external contributor
- [ ] CI builds for all Reference + Supported devices on every commit
- [ ] Maintainer inactivity demotion policy enforced for at least one release cycle

### Phase 4: Wider ecosystem support (only if capacity and economics justify it)

**Assumed team:** 20-50 people, or equivalent through OEM partnerships and funded community program.

This phase requires a step change in organizational capacity. It is an opportunity, not an inevitability. At this scale, Expose is still more likely to have a small Reference/Supported set plus a larger community-maintained long tail than a uniformly high-quality fleet.

If this phase ever becomes real, it likely looks like:

- **Per-SoC-family kernels** with proper config fragment management
- **Multi-device build system** (Yocto or equivalent) producing images for all devices
- **Device farms** for automated testing on Reference and Supported tier physical hardware
- **OEM partnerships** for firmware documentation, pre-release hardware, carrier certification, and the Supported tier quality bar
- **Release trains** that do not block on one device's regression — tiers define which devices gate a release (Reference gates, Supported should-pass, Community best-effort)
- **Funded community program** — if Community tier is important, community maintainers need infrastructure support (CI resources, test devices, documentation)

**If Phase 4 never happens, the plan still works.** A small set of Reference/Supported devices done extremely well is a viable product. Nobody switched to iOS because it supported many phones — they switched because the experience on one phone was exceptional.

## What to Prioritize Now

In rough order of "cheapest to get right early, most expensive to fix later":

1. **Do not use Adreno-specific Vulkan extensions** in the compositor. Code to Vulkan 1.1 core.
2. **Define the Rust trait interfaces** for device-varying subsystems (modem, camera, keystore, haptics, audio routing) even if only one implementation exists.
3. **Design the telephony service** to accept either a ModemManager backend or an Android-compat-bridge backend, with behavioral-conformance tests shared across implementations.
4. **Design the camera service** to accept either a native libcamera backend or an Android-compat-bridge backend, with app-visible semantics kept consistent across backends.
5. **Establish the device support package directory structure** and the `device.toml` manifest format.
6. **Define the parameter bundle format** with SoC family inheritance (LLP 0054).
7. **Include display geometry metadata** (cutouts, corner radii) in the device package and consume it in the compositor.
8. **Contribute kernel and driver work upstream** to mainline Linux — every patch that lands upstream is maintenance Expose does not have to do.
9. **Track Mesa PanVK progress** — MediaTek + Mali is roughly 40% of new Android phones.

Things that can wait until Phase 2 or later:

- Multi-device build system (Phase 2 start)
- `expose-device-init` scaffolding tool (Phase 2)
- Per-SoC-family kernel config fragments (Phase 2, when the third SoC family is added)
- Automated tier test suites (Phase 2)
- OEM partnerships (when there is something to show)

## Minimum Hardware Spec

To avoid spending effort on hardware that cannot deliver the Expose experience:

| Requirement | Floor | Rationale |
|---|---|---|
| Architecture | ARM64 (AArch64) | No 32-bit support |
| GPU | Vulkan 1.1 capable | Compositor requirement |
| RAM | 6 GB | Chromium + compositor + modern app workloads, with optional compat overhead on some devices |
| Storage | 64 GB | OS + apps + compat layer |
| Bootloader | Unlockable | Non-negotiable for flashing |
| SoC vintage | ~2022 or newer | Realistic mainline kernel support horizon |

This effectively excludes Unisoc budget devices and very old phones, which is acceptable. Expose's value proposition is a better experience on capable hardware, not running on anything.

## Open Questions

1. **If Android compat is pursued, where is the fallback boundary?** The current direction is native-first with compat as a targeted fallback. The open question is not "should compat become the default," but rather which subsystems and tiers, if any, justify the fallback once its real memory, power, and latency costs are measured.
   See LLP 0089 for the boundary model and measurement gates.

2. **How much of self-calibration can replace human tuning?** Auto-detection handles objective facts (resolution, refresh rate, sensor list). Parameter inheritance from SoC family defaults handles most feel parameters. Human tuning is reserved for Reference/Supported devices. The remaining question is whether community maintainers can reliably submit tuned parameters through a structured process.

3. **How should Expose pursue the recommended MediaTek-first non-Qualcomm expansion track?** MediaTek is roughly 40% of the market, so the strategic direction is to treat it as the first serious non-Qualcomm family if Expose expands. The remaining question is execution: native reverse engineering, vendor partnership, or a bounded compat fallback as an interim bridge.
   See LLP 0088 for the broader non-Qualcomm expansion framing and why this is the strategic blocker.

4. **What is the per-subsystem compat bridge architecture?** If Android compat is pursued, this would need its own RFC. Key questions would include: container lifecycle management, privilege scoping, audio bridge design, power management integration, AOSP version tracking strategy.
   See LLP 0089 for the pre-RFC boundary and measurement model.

5. **What does the OTA update pipeline look like at 20+ devices?** Per-device update channels, per-SoC-family kernel updates, compat container AOSP version bumps, and the testing matrix before release all need design. This is a Phase 2 concern but should be sketched during Phase 1.

6. **How does the app developer experience differ across device tiers?** If some devices use compat camera and others use native camera, does the Expo camera API behave identically? If not, app developers must test on multiple tiers, which undermines the "write once" value proposition. The trait interfaces and tier test suites should enforce behavioral parity, not just API parity.
