# LLP 0011: Base System Selection

**Type:** Research
**Status:** Draft
**Systems:** OS, Kernel
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0005

## Summary

Analysis of base system options for Expose: postmarketOS (Alpine/musl), Debian/Ubuntu minimal (glibc), hybrid approaches, and alternative build systems. Focused on practical compatibility with our stack: Rust core, Hermes/React Native apps, Chromium, and Mesa/Vulkan GPU drivers.

## Target Hardware

- **Nothing Phone (4a) Pro** -- Snapdragon 7 Gen 4 (4nm), Adreno 722 GPU. postmarketOS supports Nothing Phone 1 and 2 at testing maturity; the 4a Pro has no port yet. Qualcomm's Turnip (Vulkan) driver in Mesa is the most mature mobile Vulkan driver available.
- **Pixel 10 Pro XL** -- Google Tensor G5, Imagination DXT-48-1536 GPU. Google posted mainline device trees for all three Pixel 10 variants to LKML in early 2026. These are barebones (boot to UART prompt via initramfs) and require an unreleased bootloader, but they signal genuine mainline intent. GPU driver situation is the risk: Imagination's PowerVR has emerging Mesa support (not as mature as Turnip).

## Option 1: postmarketOS (Alpine Linux base)

### What it gives you

postmarketOS provides a working mobile Linux stack: mainline or near-mainline kernels with device-specific patches, ModemManager for telephony, NetworkManager for Wi-Fi/cellular data, BlueZ for Bluetooth, libcamera (partial), IIO sensor framework, and pmbootstrap tooling for cross-compilation and image generation. As of February 2026 it supports ~723 devices and ships a generic mainline kernel. postmarketOS migrated from OpenRC to systemd in its v25.06 release, resolving a major historical limitation.

### The musl problem

Alpine uses musl libc. This is the single biggest issue for Expose's stack:

- **Chromium:** Has known build failures with musl (mksnapshot cross-build issues, V8 assumptions about glibc threading). Alpine ships Chromium but maintains significant patches. Shipping our own Chromium builds against musl would be ongoing maintenance burden.
- **Waydroid/Android compat (possible future consideration):** Android's Bionic libc runs inside the container, so the container itself is libc-agnostic. However, Waydroid's host-side tooling and LXC integration assume glibc. No existing Waydroid-on-Alpine deployment is documented. Android binary compatibility is not a current project goal, but if pursued in the future, musl would add friction.
- **Hermes:** Built with CMake/Ninja targeting standard C++14. No documented musl builds exist, but it depends on ICU (which does build against musl with patches). Likely buildable but untested path.
- **Rust toolchain:** Rust has a `aarch64-unknown-linux-musl` target. The Rust compiler and standard library work fine on musl. This is a non-issue.
- **Mesa/Vulkan:** Mesa builds against musl without major issues. Alpine ships Mesa packages. Non-issue.
- **General:** musl's default 128KB thread stack causes crashes in software expecting glibc's 8MB default. DNS resolution behaves differently. `dlopen` semantics differ. The gcompat shim exists but adds a compatibility layer on top of a compatibility layer.

Bottom line: Rust and Mesa are fine on musl. Chromium is painful on musl, and Waydroid would also be painful if Android compatibility is ever pursued. Since Expose ships Chromium as a core feature, musl creates friction in at least one of our most important subsystems. Android compatibility is a possible future consideration, not a current goal, but musl would make that path harder too.

### Package ecosystem

Alpine's apk repository is significantly smaller than Debian's. The base install is ~5MB (a strength for embedded, less relevant for a phone OS). apk lacks Debian's "recommends/suggests" dependency tiers. For an OS where we control most of the userland, the package ecosystem matters less -- but it affects developer experience (terminal users installing tools).

## Option 2: Debian/Ubuntu Minimal (debootstrap)

### What you get

glibc, systemd, apt with ~60,000+ packages, and the widest binary compatibility of any Linux base. Chromium, Hermes, and every other component in our stack builds and runs against glibc without patches.

### What you must build yourself

Everything postmarketOS provides for mobile: kernel configs and patches for target devices, device trees, firmware loading, modem integration, power management tuning, display pipeline setup, touch input calibration, and the image-building toolchain. This is months of work that postmarketOS has already done.

### systemd advantages

systemd gives us service management, udev (device hotplug), logind (session/seat management, critical for display and input), networkd/resolved, journald, and timer units. The v25.06 postmarketOS release acknowledged these were blockers: KDE and GNOME developers required systemd polyfills to function on OpenRC, and power management (sleep states, suspend/resume) was limited. For a mobile OS, systemd's `sleep` target, `inhibit` system, and cgroup-based resource management are genuinely useful.

### Kernel reuse

You can absolutely use postmarketOS kernel configs, device tree patches, and firmware handling on a Debian base. The kernel is independent of the userland libc. Many of postmarketOS's device-specific patches are upstreamed or maintained as clean patchsets in their pmaports repository. This is the most valuable part of their work.

## Option 3: Hybrid (postmarketOS kernel layer + custom userland)

### How much is kernel vs userland?

postmarketOS's value splits roughly:

- **Kernel + device support (~40% of value):** Kernel configs, device trees, firmware, boot chain. This is hardware-specific, libc-independent, and directly reusable.
- **Mobile middleware (~30%):** ModemManager integration, ofono, power management scripts, display/touch setup. Mostly portable between bases.
- **Userland + packaging (~30%):** Alpine/apk packaging, musl-specific patches, BusyBox coreutils, OpenRC/systemd service files. This is what you'd replace.

### Precedent

Mobian (Debian-based mobile Linux) borrows kernel work from postmarketOS and other sources while running a Debian userland. Droidian does something similar but closer to Android's kernel. The pattern of "take the kernel/device layer, build your own userland" is well-established in mobile Linux.

### Recommended hybrid approach

1. Use postmarketOS pmaports for kernel configs, device trees, and firmware packaging.
2. Build a glibc-based minimal rootfs (debootstrap or custom).
3. Use systemd as init.
4. Pull mobile middleware (ModemManager, BlueZ, etc.) from upstream, not from Alpine packages.
5. Build Expose-specific userland (compositor, Hermes runtime, system services) in Rust per LLP 0005.

This gets the device support work for free while avoiding the musl compatibility tax.

## Option 4: Alternative Bases

### Buildroot

Minimal, generates a complete root filesystem from source. Good for appliance-like devices with a fixed software set. Downsides: no runtime package manager (problematic for a phone where users install apps and devs want a terminal), rebuild-the-world workflow for changes. Better suited for the early boot/firmware layer than the full OS.

### Yocto/OpenEmbedded

Industrial-strength build system, extremely configurable, used by automotive and IoT. Supports glibc or musl. Downsides: steep learning curve, slow initial builds (hours, 50GB+ disk), and overkill for a project that will have its own app distribution model. Worth considering only if Expose eventually needs to support dozens of hardware targets with per-device image customization.

### Void Linux

Offers both musl and glibc flavors with runit init. Smaller community and package set than Debian. runit is simpler than systemd but lacks logind, udev integration, and power management features we need. No clear advantage over Debian for our use case.

### NixOS

Reproducible builds are appealing for OS image generation. But NixOS's functional package model adds complexity to the runtime environment (symlink farms, `/nix/store` paths). Mobile resource constraints and the need for a conventional filesystem layout make this a poor fit as a base, though Nix could be used as a build tool for reproducible image generation on top of a conventional rootfs.

## Decision

**From scratch: glibc + systemd, no postmarketOS dependency.**

postmarketOS was initially considered as a time-saver for device support, but for our specific target devices it doesn't help much — neither the Nothing Phone (4a) Pro nor the Pixel 10 Pro XL has a postmarketOS port. The musl libc compatibility tax (especially Chromium) is too high. Going from scratch lets us learn the hardware deeply, optimize for exactly two devices, and pursue vendor relationships.

**Nothing Phone (4a) Pro is device #1** due to the stronger GPU driver story (Qualcomm Adreno / Mesa Turnip).

### From-scratch effort estimate (per device)

| Work | Effort | Notes |
|------|--------|-------|
| Kernel + device tree + boot chain | 2-4 weeks | Faster for Pixel 10 (Google's upstream DTS) |
| Display + touch input | 1-2 weeks | Drivers exist, mostly config |
| Wi-Fi + Bluetooth | 1-2 weeks | Firmware extraction + driver config |
| Cellular modem / telephony | 2-4 weeks | Hardest piece after GPU |
| Audio | 1-2 weeks | Codec routing is fiddly |
| Camera | 4-8 weeks | ISP bring-up is notoriously painful |
| Sensors / GPS / NFC | 1-2 weeks | Usually straightforward via IIO |
| GPU / Vulkan validation | 2-4 weeks | Mesa driver testing + tuning |
| Image build pipeline | 1-2 weeks | One-time tooling |

**Total: ~3-5 months per device** for a small team. Display + touch + Wi-Fi come first (weeks), telephony and camera come last (months).

### Opportunities vs postmarketOS

Going from scratch on two devices gives us advantages postmarketOS can't have:

1. **Deep power management tuning** — hand-tune CPU governor, GPU power states, modem sleep for exact SoCs
2. **Fast boot** — skip device detection, go straight to compositor
3. **Vendor relationships** — talk to Nothing and Google directly for firmware docs, ISP details, power management interfaces
4. **GPU driver investment** — contribute to Mesa's Turnip driver for specific performance wins on our hardware
5. **Stripped kernel** — only enable drivers for our two devices, smaller and faster
6. **Camera quality** — camera is where Linux phones are weakest; dedicated effort + vendor cooperation could dramatically exceed the state of the art

## Open Questions

1. **Pixel 10 GPU driver.** The Imagination DXT-48-1536 GPU has no mature open-source Vulkan driver in Mesa. Options: wait for Mesa PowerVR support, use a proprietary blob, or defer Pixel 10 until the driver situation improves. This is independent of base system choice.
2. **Image build tooling.** Should we use Buildroot, Yocto, or custom scripts for generating flashable images? All three are viable for producing minimal glibc/systemd root filesystems.
3. **Contributing upstream.** Kernel and driver work we do for the Nothing Phone (4a) Pro should be upstreamed to mainline Linux where possible. Good citizenship and reduces our maintenance burden.
