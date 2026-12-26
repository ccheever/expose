# LLP 0039: Kernel Foundation Rationale

**Type:** Research
**Status:** Draft
**Systems:** OS, Kernel, Security
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-12-26
**Related:** LLP 0002, LLP 0004, LLP 0011, LLP 0016, LLP 0060, LLP 0115, LLP 0142

> **Version scope (2026-12-26).** The Linux recommendation covers the
> original Expose implementation. [Expose2-Astra](./0170-expose2-astra.decision.md)
> takes on the driver, graphics and isolation work identified here as the
> cost of writing our own kernel.

> **Authority note (2026-07-21, LLP 0137 acceptance):** This document's
> caution against depending on proprietary out-of-tree modules is exceptioned,
> for the window ending 2026-08-19, for the Nothing 4a Pro Tier 3 bootstrap
> substrate — under the pinned Stock-KMI kernel-module contract (fail-closed
> load, autoload seal, provenance) of LLP 0137. The upstream-oriented end
> state is unchanged.

> **Authority note (2026-07-25, LLP 0142 acceptance):** The dated
> exception above is superseded by a standing graded regime: under LLP 0142
> (Accepted), Tier 3 stock-KMI modules are admissible on any device only
> through an Accepted per-device admission Decision with KMI/ABI evidence, a
> content-addressed gravity ratchet, and fail-closed load rules; firmware
> blobs are measured Ledger B entries behind an affirmative pre-action
> rights determination, not merely "a separate compromise." This document's
> upstream-oriented recommendation remains the Tier 1 target state.

## Summary

This document records the rationale for using **mainline Linux** as Expose's kernel foundation rather than XNU, FreeBSD, or another BSD. The short answer is that Linux is the only option that simultaneously gives us target-device viability, a real mobile driver ecosystem, Binder, modern Linux sandboxing primitives, and Mesa/Vulkan momentum. Linux also leaves the door open for potential future Android compatibility, though that is not a current project goal.

The parallel question of whether **HarmonyOS/OpenHarmony** would be a better starting point is handled separately in LLP 0115. The short version is no: HarmonyOS 5/NEXT is effectively Huawei-only at the phone level, OpenHarmony's third-party hardware story concentrates on Rockchip SBCs, MCU/IoT silicon, and Chinese smart-home/industrial gear rather than modern phone-class ARM64, and Expose's fleet has no OpenHarmony bring-up path. Switching bases would not remove driver work; it would only move that work further from where it compounds.

XNU and the BSDs are still worth studying. XNU is a useful example of a hybrid kernel paired with a ruthlessly integrated product stack. FreeBSD in particular has strong ideas around capabilities and compartmentalization that should influence Expose's security model. But those systems are useful mainly as sources of ideas, not as the execution substrate for the first several years of the project.

## The Question

When people ask "why not use the open-source part of iOS?" they are usually asking two different questions:

1. Would XNU or BSD give us a technically better kernel architecture?
2. Would switching away from Linux make Expose more elegant, more open, or more iOS-like?

The first question deserves a serious answer. The second usually overestimates how much of a phone's quality comes from the kernel itself.

## What XNU Would Actually Give Us

XNU is a **hybrid kernel**. It combines:

- **Mach** for tasks, threads, virtual memory, and port-based IPC
- **BSD** layers for POSIX processes, filesystems, sockets, and familiar Unix behavior
- **Apple kernel/userland interfaces** that support the rest of Darwin and, above that, Apple's private platform frameworks

Real advantages of XNU:

- **Proven mobile pedigree.** It has shipped on iPhone-class hardware for many years.
- **Strong IPC model.** Mach ports and messages are a coherent kernel-level capability/IPC mechanism.
- **Good VM and scheduling history.** Apple has invested heavily here over decades.
- **Tight vertical integration.** Apple tunes XNU together with its drivers, frameworks, power policy, and hardware.

But what XNU does **not** give us is the thing people usually want from iOS:

- it does not give us CoreAnimation, UIKit, SwiftUI, BackBoard, SpringBoard, IOKit userland integrations, or Apple's app lifecycle rules
- it does not give us Apple's camera stack, modem stack, GPU driver quality, or power tuning
- it does not give us Apple-quality drivers for Snapdragon, Tensor, Qualcomm modems, or Android-oriented boot chains

The useful parts of iPhone performance and polish are overwhelmingly in the **whole Apple stack**, not in the fact that the kernel is XNU.

## Why Apple Used XNU Instead Of Linux

Apple did not freshly choose XNU over Linux for the iPhone in the abstract. The more important fact is that Apple already had **NeXTSTEP -> Mac OS X -> Darwin/XNU** as its system lineage.

That lineage gave Apple:

- a kernel and userland they already controlled
- a Unix base they could evolve privately
- permissive licensing for large parts of the stack
- continuity across Mac, iPhone, iPad, watch, and TV products

So the real historical answer is:

- Apple used XNU because it already owned a Darwin-based platform it could extend
- Apple could keep the most valuable layers proprietary
- Apple did not need Linux's hardware ecosystem because Apple controlled the hardware

That is almost the opposite of Expose's situation. Expose is targeting **non-Apple mobile hardware** whose bring-up knowledge, drivers, and vendor investment overwhelmingly sit in the Linux world.

## What A BSD Would Give Us

The BSD family, especially FreeBSD, has real strengths:

- **Coherent base system culture.** Kernel and core userland are developed more as a whole than in the Linux distribution model.
- **Permissive licensing.** Easier to mix with proprietary code.
- **Clean compartmentalization ideas.** FreeBSD's **jails** and **Capsicum** are especially relevant.
- **Strong reputation in networking and systems engineering.**
- **Smaller conceptual surface** in some areas than a typical Linux + distro stack.

These are meaningful advantages. They are part of why BSD derivatives show up in appliances, networking gear, storage systems, and consoles.

For Expose specifically, the most valuable BSD idea is **Capsicum**. Its model of voluntarily dropping ambient authority and operating only on explicitly delegated capabilities aligns well with Expose's desired security posture.

## Why Linux Still Wins

Linux wins here for brutally practical reasons:

### 1. Linux is where the mobile driver ecosystem is

Expose's initial devices are Android phones. Their bring-up story depends on:

- ARM64 SoC support
- Qualcomm or Tensor-adjacent platform support
- device trees
- display and touch drivers
- Wi-Fi, Bluetooth, and modem plumbing
- GPU drivers and Mesa integration
- camera and ISP work

That ecosystem exists on Linux. It barely exists elsewhere.

### 2. Linux is where the open mobile graphics work is

Expose depends on a serious open GPU story:

- Mesa
- Vulkan
- Turnip/Freedreno for Qualcomm-class devices
- dmabuf and related buffer-sharing paths

That stack is Linux-native. Recreating the same momentum on BSD or XNU would be a project-defining detour.

### 3. Linux preserves the option for future Android compatibility

Android binary compatibility is not a current project goal, but it remains a potential future benefit. If Expose ever pursues it, Linux already provides the necessary primitives:

- namespaces
- cgroups
- seccomp
- SELinux/AppArmor/Landlock
- Binder in mainline

On another kernel, that path would become dramatically harder or functionally a rewrite. Linux keeps the option open at no additional cost.

### 4. Linux is where the target-hardware community work already lands

Projects like postmarketOS, Mobian, Droidian, upstream LKML work, and Mesa driver work all compound in the Linux direction. Expose benefits from that ambient effort even if it builds a very custom userland on top.

### 5. Linux does not force a "Linux desktop" product

Using Linux does **not** mean building a conventional Linux phone stack. Expose can still reject standard Linux desktop conventions and build a tightly integrated system on top of the kernel and driver ecosystem. LLP 0004 already establishes that distinction.

## Licensing Implications Of Linux

Linux does create licensing constraints. They are real, but they are manageable.

### Kernel code is GPLv2-only

The Linux kernel as a whole is licensed under **GPL version 2 only**, not GPLv3. That matters if Expose distributes:

- a modified kernel
- in-tree kernel code
- kernel drivers merged into or tightly derived from Linux kernel code

In those cases, GPLv2 obligations apply to that kernel-side code and to the distribution of the modified kernel.

### The syscall boundary is the important line

The Linux kernel documentation explicitly treats the **syscall interface** as a boundary that does **not** extend GPL requirements to ordinary user-space programs that merely run on Linux or talk to Linux through its normal APIs.

For Expose, that means:

- the Expose userland does **not** need to be GPL just because it runs on Linux
- apps do **not** need to be GPL just because they run on Expose
- services that are separate user-space processes can still be MIT, Apache, proprietary, or mixed-license, subject to their own dependencies

This is the key reason Linux is compatible with Expose's goal of having an MIT-licensed or otherwise permissively licensed higher-level platform.

### Kernel modifications must be treated differently from userland

If Expose ships a modified Linux kernel, it should assume:

- kernel patches and Linux-derived kernel code must be published under GPL-compatible terms
- source availability obligations attach when shipping kernel binaries
- kernel-side code should be kept clearly separated from the rest of the stack in licensing and build pipelines

Practically, Expose should think in terms of:

- **kernel space:** GPL obligations
- **user space:** Expose's preferred project licenses

### Out-of-tree proprietary kernel modules are a bad fit

Linux technically has a long, contentious history around proprietary modules. The kernel docs describe how module loading interacts with `MODULE_LICENSE()` declarations and GPL-only exports, but this is not a stable foundation for Expose.

Even when a proprietary module is legally arguable, it is still usually bad for the project because it:

- weakens the openness story
- complicates redistribution and compliance
- makes kernel upgrades harder
- often blocks upstreaming
- creates support and debugging blind spots

So the project stance should be:

- prefer upstream or upstreamable kernel work
- avoid depending on proprietary out-of-tree kernel modules where possible
- treat unavoidable firmware blobs as a separate compromise, not as a desirable norm

### Linux's license is a tradeoff, not a blocker

The price of Linux is that the **kernel layer cannot be treated as a fully MIT project**. Some Expose code can be MIT, but Linux-derived kernel work will remain under GPL-compatible terms.

That is acceptable because the kernel is not where Expose expects to differentiate most sharply. Expose's real product identity lives higher in the stack:

- the compositor and graphics model
- the system service model
- the app/runtime model
- design, motion, and interaction quality
- security policy
- distribution and trust UX

## Recommendation

For Expose's first several years:

- **Use mainline Linux as the kernel foundation**
- **Keep the kernel layer thin, upstream-oriented, and clearly separated in licensing terms**
- **Borrow security ideas from FreeBSD/Capsicum**
- **Borrow product and systems-integration lessons from Apple**
- **Do not attempt to use XNU or a BSD as the execution substrate for v1 hardware**

If, many years later, a non-Linux kernel develops a real mobile driver ecosystem and a credible compatibility story for Expose's needs, the question can be reopened. Today it should not be.

## References

- Linux kernel licensing rules: https://docs.kernel.org/process/license-rules.html
- Linux kernel BPF licensing notes: https://docs.kernel.org/6.6/bpf/bpf_licensing.html
- GNU GPL FAQ: https://www.gnu.org/licenses/gpl-faq.en.html
