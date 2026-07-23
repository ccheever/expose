# LLP 0140: Phone First, Portability Over Convergence

**Type:** Principle
**Status:** Draft
**Systems:** OS, Compositor, Input, App Lifecycle, Hardware Abstraction, Build
**Author:** Charlie Cheever / Claude
**Date:** 2026-07-22
**Related:** LLP 0002, LLP 0004, LLP 0017, LLP 0059, LLP 0063, LLP 0090, LLP 0099, LLP 0137

## Summary

Expose is a phone OS first. But mobile and desktop operating systems being *different things* is an accident of history, not a law of nature — iOS/macOS and Android/ChromeOS each split the world in ways their vendors now spend enormous effort papering over. Expose should be one OS that runs natively on phones and on desktop-class hardware (anything that runs mainline Linux, opportunistically including Macs), behaving appropriately differently per form factor. The model is **Chrome on Android vs Chrome on a laptop** — one product, adapted — not iOS vs macOS.

This principle establishes three things:

1. **Phone first.** The phone is the product. All bring-up effort, scheduling, and hardware investment stays on the phone lane until the current milestones (LLP 0138) land. Desktop support must never gate or slow phone work.
2. **Portability over convergence.** When desktop happens, it happens by *booting Expose on desktop hardware* (portability), not first by a phone driving an external monitor (convergence, the LLP 0099 scenario). Convergence comes later, mostly for free, on top of the same desktop windowing mode.
3. **Keep the door open cheaply, now.** A small set of invariants (§Guardrails) prevents phone-first decisions from welding the desktop door shut. These are the operative content of this document: they cost little today and are expensive to retrofit.

## Definitions

- **Portability:** one OS, multiple device classes, separate installs. SteamOS on a Steam Deck and on a desktop tower. Chrome on your phone and your laptop.
- **Convergence:** one device transforming roles — the phone *becomes* the desktop when docked. Samsung DeX, Motorola Atrix, Ubuntu Touch. This is what LLP 0099 explores.

The two share most of their hard engineering (desktop window management, pointer input, lifecycle relaxation) but differ in dependencies: convergence requires per-phone USB-C DisplayPort alt-mode bring-up — the same class of vendor-specific display work that is currently our hardest problem (the D3 gate) — while portability needs only a boot image for hardware whose Linux drivers already work.

## Why the architecture already permits this

The load-bearing decisions all happen to point the right way, which is why the door is cheap to hold open:

- **Mainline Linux, not AOSP** (LLP 0002, LLP 0039): glibc + systemd, DRM/KMS + Mesa/Vulkan. On a generic x86 or ARM64 PC, the display, input, storage, and GPU drivers that consume months of reverse-engineering on a phone are already done. (The LLP 0137 GKI/vendor-module substrate is a phone-lane bootstrap exception and does not change the destination.)
- **App layer is ISA- and form-factor-neutral by construction:** Hermes bytecode doesn't care about x86 vs ARM64; Expo apps are flexbox-responsive; full Chromium ships everywhere. The app ecosystem mostly already doesn't know what device class it's on.
- **The compositor is ours** (LLP 0008): window management can be a per-session *policy* rather than a baked-in identity. No portrait or single-display assumption exists in the compositor RFCs today.
- **Input is already separated:** `product/input` uses one vocabulary (`Key`, `PointerPhase`) covering mouse and touch, per LLP 0099's guardrail.
- **Hardware abstraction generalizes:** the LLP 0059 model — Rust backend traits selected by a declarative `device.toml` — describes a laptop or mini PC as naturally as a phone; a desktop support package is mostly null backends.

A secondary motivation: the host product slice already runs headless on x86 CI, and `backend-window` is its planned real-display target. The desktop door and the development-velocity path are the same door.

## Guardrails (the invariants that keep the door open)

These bind current work. Each is cheap now and expensive to retrofit.

1. **No ISA assumptions in product code.** `product/` and everything above the device layer stays clean for ARM64 + x86_64 (Rust/LLVM makes this nearly free; Hermes bytecode is neutral). The ARM64-only minimum spec in LLP 0059 remains correct for *devices we ship on*, but is a device-tier statement, not a codebase assumption. Native modules in `.xpk` packages should be architected so multi-arch builds are a packaging change, not a redesign.
2. **Window management is a mode, not an identity.** The compositor must treat fullscreen/split-screen phone presentation as one window-management policy among several within *one* compositor and one session — never a separate shell. (SteamOS's worst wart is that its desktop mode is a different environment bolted alongside gamescope; we can do better because the compositor is ours.) Concretely: no code path may assume exactly one display, portrait orientation, or that surfaces are always maximized.
3. **Suspension is a power policy, not an invariant.** The iOS-style lifecycle (LLP 0017) is the correct *policy for phones on battery*, not a system axiom. Lifecycle APIs must keep background work **declared** (the app states what it needs; the OS grants a budget) rather than ambient, so a permissive plugged-in-desktop policy and an aggressive phone policy are the same API with different budgets. This guards against the trap where desktop-lenient execution teaches developers to build apps that feel broken on phones.
4. **Capability absence is first-class.** Every LLP 0059 backend trait needs a coherent "not present" story (no modem, no battery, no GPS, no haptics), surfaced through the Expo SDK availability patterns as a normal condition, not an error path. Apps written for Expose must degrade gracefully on hardware that lacks phone capabilities — and vice versa.
5. **One security and update model across device classes.** Immutable base image + sandboxed apps + one explicit dev-mode escape hatch (the SteamOS posture, already aligned with LLP 0090's first-class terminal), and A/B image updates everywhere. Desktop must not become the "unsandboxed version" of Expose.
6. **Interaction mode is an input to the system, not a build flag.** The compositor-driven interaction signal (LLP 0063) generalizes: touch-first vs pointer-first, on-battery vs plugged-in are runtime signals that policy layers consume. Nothing should compile-time-branch on "is a phone."

## Non-goals (anti-scope)

Portability is *not*:

- **Becoming a Linux distribution.** LLP 0004 §2's "Linux desktop compatibility is not a goal" stands. We do not adopt X11, desktop D-Bus conventions, distro package managers, or theming ecosystems to placate desktop-Linux expectations. Expose on a desktop is Expose — Expo apps, web apps, Expose UI — on bigger hardware. (Whether desktop mode later offers Wayland `xdg-shell` compatibility for native Linux apps is a real and open question — LLP 0007/0099 — decided on its merits as a *feature*, the way Proton is a feature of SteamOS, not as an identity.)
- **Broad hardware support.** When a desktop tier exists, it is a strict, short hardware compatibility list (on the order of one mini PC and one laptop), best-effort everywhere else. No discrete-GPU, printer, or peripheral long-tail commitments.
- **x86 app emulation.** No Rosetta-style translation; consistent with LLP 0099's scoping.
- **A Mac commitment.** Apple Silicon via the Asahi stack is plausible *because* we bet on Vulkan/DRM/Mesa, and the demo value is high — but it is opportunistic tier-3, revisited only after a generic-PC target works.
- **A schedule commitment.** Nothing in this document adds work to the LLP 0138 window beyond the guardrails above, which largely restate decisions already made (input separation, arbitrary surface sizes) or constrain designs not yet hardened (lifecycle APIs).

## Sequencing

- **Now (phone-first period):** the guardrails bind design work; `backend-window` gets implemented as already planned (it doubles as the seed of the desktop presentation path); no new hardware targets.
- **Trigger for the next step:** D6 shipping on the phone lane, or an explicit decision that the product layer needs a bootable non-phone display target for development velocity. Then: a single reference desktop bring-up plan (Minisforum-class box or a mainline-friendly laptop), a QEMU/x86_64 VM image for CI, and a revision of LLP 0059's spec table to name device classes.
- **After a desktop mode exists:** revisit LLP 0099's convergence scenario, which by then reduces to per-phone DP alt-mode bring-up plus dock ergonomics.
- **Deferred design work this principle creates:** lifecycle-as-power-policy design (before more lifecycle API hardens); the Wayland/`xdg-shell` decision; device-class definitions (phone / laptop / desktop / VM, and eventually tablet, which sits between the first two).

## Relationship to LLP 0004

LLP 0004 §2 says "optimize for our hardware — we target specific devices." That remains true; this principle changes *which devices may someday be on the list*, not the philosophy. A reference desktop box is "our hardware" in exactly the same sense as N-CLEAR. The tension to manage is §2's tight phone-hardware co-design (compositor tuned to a specific display/SoC) — guardrail 6 is how: tuning lives in device support packages and runtime policy, not in assumptions above the device layer.

## Open questions

1. Wayland/`xdg-shell` compatibility in desktop mode: killer feature (the "Proton" of Expose) or identity dilution? (Carried from LLP 0007/0099.)
2. Laptop-specific expectations (lid/suspend behavior, Wi-Fi roaming, battery UI) — which are device-class policy vs new subsystem work?
3. When does x86_64 enter CI as a first-class build target for the OS image (as opposed to the host product slice, which already runs on x86)?
4. Does the tablet form factor get its own interaction mode, or is it the phone mode with relaxed layout?
