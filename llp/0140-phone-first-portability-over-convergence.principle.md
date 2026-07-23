# LLP 0140: Phone First, Portability Over Convergence

**Type:** Principle
**Status:** Draft
**Systems:** OS, Compositor, Input, App Lifecycle, Hardware, Security, Build
**Author:** Charlie Cheever / Claude
**Date:** 2026-07-22
**Revised:** 2026-07-22 (revision 2 — post round-1 dual-model review)
**Related:** LLP 0002, LLP 0004, LLP 0006, LLP 0007, LLP 0008, LLP 0009, LLP 0016, LLP 0017, LLP 0022, LLP 0032, LLP 0045, LLP 0059, LLP 0063, LLP 0068, LLP 0090, LLP 0099, LLP 0137, LLP 0138

## Summary

The principle, in one statement:

> **The phone is the near-term product. The shared product core stays portable across architectures and hardware capability sets, and host and VM targets validate that property continuously. Physical desktop products and phone convergence each require their own future Decision, and neither is assumed cheap.**

The motivation is a long-term product thesis: mobile and desktop operating systems being *different things* is an accident of history, not a law of nature. Expose should eventually be one OS that runs natively on phones and on desktop-class hardware, behaving appropriately differently per form factor — the **Chrome on Android vs Chrome on a laptop** model (one product, adapted), not iOS vs macOS. This document does not authorize desktop work; it establishes the direction and the small set of invariants (§Guardrails) that keep that door open cheaply while all effort stays on the phone.

Three commitments:

1. **Phone first.** All bring-up effort, scheduling, and hardware investment stays on the LLP 0138 lanes (the N-CLEAR device lane and the protected host product slice) until the reset window records its terminal outcome. Nothing here adds a workstream, a hardware target, or a milestone to that window.
2. **Portability over convergence.** When non-phone form factors happen, they happen by *running Expose natively on that hardware* (portability), not first by a phone driving an external monitor (convergence, the LLP 0099 scenario). Convergence is deferred until a native desktop presentation mode exists; the two share their hardest engineering.
3. **Keep the door open cheaply, now.** The guardrails below prevent phone-first decisions from welding the desktop door shut. Each is scoped to what actually binds today, with its enforcement stated.

Authority context: LLP 0016 is **Active**; LLP 0137 and 0138 are **Accepted**; LLP 0004, 0007, 0008, 0017, 0059, 0063, 0068, and 0099 are Draft working directions. Where this document cites a Draft, it cites a direction, not settled law. While this document is itself Draft, its guardrails are proposed direction; they bind only once it is Active, per LLP 0000's lifecycle.

## Definitions

- **Portability:** one OS, multiple device classes, separate installs. SteamOS on a Steam Deck and on a desktop tower. Chrome on your phone and your laptop.
- **Convergence:** one device transforming roles — the phone *becomes* the desktop when docked. Samsung DeX, Motorola Atrix, Ubuntu Touch. This is what LLP 0099 explores.

The two share most of their hard engineering: desktop window management, pointer-first input, lifecycle relaxation, per-display scale. They differ in dependencies. Wired convergence requires per-phone USB-C DisplayPort alt-mode bring-up — the same class of vendor-specific display work that is currently our hardest problem (the D3 gate) — though LLP 0099 also names a wireless-display fallback. Portability targets hardware whose Linux drivers already work, which removes the driver reverse-engineering that dominates phone bring-up. It does *not* reduce to "just a boot image": a real native desktop session still needs boot/install/recovery, session and seat integration, networking and audio wiring, power management, updates, and qualification. What portability buys is that none of that is reverse-engineering, and most of it is shared with the phone OS image. Neither path's remainder is trivial, and this document deliberately prices neither; it only fixes the *order*.

## Why the architecture already permits this

The load-bearing decisions point the right way, which is what makes the door cheap to hold open:

- **Mainline Linux destination, not AOSP** (LLP 0002, LLP 0039; affirmed as Active direction in LLP 0016): glibc + systemd, DRM/KMS + Mesa/Vulkan. On mainline-friendly PC hardware, the display/input/storage/GPU drivers that consume months of reverse-engineering on a phone are already done. (The LLP 0137 GKI/vendor-module substrate is an Accepted phone-lane bootstrap exception and does not change the destination — LLP 0137's own framing.)
- **The app layer has strong portability leverage — not automatic neutrality.** Expo app *source* (JS + flexbox-responsive layout) is ISA- and largely form-factor-neutral; compiled Hermes bytecode is a derived artifact correctly keyed per device class by LLP 0032, so multi-arch is a cache dimension, not a redesign. What remains real work: `.xpk` native-module ABI metadata and arch-discriminated package objects (open in LLP 0009), an app/window contract for resize and dynamic container metrics, and the long tail of apps that hardcode phone dimensions (LLP 0099's own caveat). Full Chromium is a committed direction (LLP 0016) and builds for every target ISA.
- **The compositor is ours** (LLP 0007/0008 Drafts): window management can be a per-session *policy* rather than a baked-in identity, and the current scene code already supports arbitrary, overlapping surface geometry. But single-display framing is real today — LLP 0007's pipeline diagrams one global scene graph for "the entire screen" into one framebuffer, and `RenderBackend::render` has no output identity — so multi-output is a **new requirement this principle registers** (guardrail 2), not an already-satisfied property. Likewise LLP 0006's text-rendering premise is high-DPI mobile panels; ordinary desktop monitors invalidate it, and that becomes a requirement when a desktop tier activates.
- **Input is separated by design, and the code is a single-pointer scaffold today.** `product/input` deliberately uses one logical vocabulary (`Key`, `PointerPhase`) with touch to feed the same boundary "later" (the crate's own words). Multi-touch, pointer identity, hover, wheel, and buttons are additive vocabulary still to come; the guardrail is that they extend this boundary rather than fork it.
- **The hardware seam is designed to generalize.** LLP 0059's per-device Rust backend traits + declarative `device.toml` are an *intended seam*, not implemented architecture — but the design describes a laptop, mini PC, or VM as naturally as a phone, and its current trait sketches simply omit desktop-relevant services (seat/output, lid/AC, suspend). Extending the inventory is planning work for trigger time, not a redesign.
- **The desktop door and the development-velocity path are the same door.** The host product slice already runs headless on x86 CI; `backend-window` (LLP 0138 Workstream C, Must scope) is the seed of a real host presentation path. Keeping the product core portable is not extra work on top of the reset — it *is* the reset's host workstream, done honestly.

## Guardrails

These are the operative content. Each states what binds now and how conformance is observed (§Enforcement). Scope: everything above the device/backend boundary — device support packages, kernels, and firmware legitimately specialize per target.

1. **No ISA assumptions above the device layer.** Product code stays clean for ARM64 + x86_64. Package and cache identities stay architecture-discriminated: LLP 0032's derived-artifact keys already carry device class; `.xpk` native objects and ABI metadata (LLP 0009 open question 4) must be resolved multi-arch-shaped. The ARM64-only minimum spec in LLP 0059 remains correct as a statement about *shipped devices*, not about the codebase.
2. **Presentation is a mode of one system, not a second system.** One compositor core, one session, one app-identity and security model across form factors; shell *surfaces* (launcher vs taskbar) and window policy may differ per mode — what SteamOS gets wrong is shipping a separate desktop environment, and "no second shell" means no second *session*, not no mode-specific UI. Multi-output is a registered requirement: output identity, topology and hotplug, per-display scale (including fractional and low-DPI), and surface-to-output assignment enter the scene model deliberately, and no new code path may assume exactly one display, one global scale factor, portrait orientation, or maximized-only surfaces. Support is claimed only when one- and two-output fixtures exist.
3. **Suspension is a power policy, not a system axiom — with precise semantics.** Visible windows are foreground. Non-visible apps remain suspended unless covered by a *declared execution class* (the LLP 0016/0017 model: apps declare what, the OS decides when). Power context (on battery vs plugged, phone vs laptop vs desktop) changes *budgets*, never *entitlement to ambient execution*. This refines Active LLP 0016 without amending it: phone behavior is unchanged. If a desktop tier ever wants ambient execution for minimized apps, that is an explicit amendment to LLP 0016, decided then — the default answer is no, because ambient desktop execution teaches developers to ship apps that feel broken on phones.
4. **Capability absence is first-class at stable boundaries.** Every stable capability boundary (modem, GPS, haptics, battery, camera, …) needs a coherent "not present" state surfaced through the SDK as a normal condition. App manifests may declare a capability *required* (a navigation app can require GPS) versus *optional*; "degrade gracefully" applies to optional capabilities, and required-capability apps are simply not offered on hardware that lacks them. No speculative traits: absence semantics are added when a boundary exists, not preemptively for hypothetical hardware.
5. **One security and update *semantics* across device classes; mechanisms may vary.** What binds: sandboxed app identity, capability enforcement, signed atomic activation with rollback, and honestly labeled degraded-assurance modes on every form factor — desktop must not become the ambiently-unsandboxed Expose. What does not bind: the exact update topology (classical A/B vs Virtual A/B vs snapshots — LLP 0068 deliberately keeps these open) and the exact escape-hatch structure. Active LLP 0016 and LLP 0045 define *distinct* trust paths (ordinary open distribution of signed apps, per-action expert overrides, persistent developer mode, separate recovery/unlocked-boot flows); those distinctions carry to every form factor unchanged.
6. **Form-factor context is runtime data above the device layer.** Product and policy behavior branches on independent runtime facts — output topology, input capabilities and current modality, power source, thermal state, posture — never on a compile-time "is a phone" flag and never on a single collapsed `phone|tablet|desktop` enum that would become the next baked-in assumption. (LLP 0063's interaction-mode signal is one such fact, and deliberately a coarse power hint — it is not the form-factor authority; the fuller context model is design work this principle registers.) Build-time selection of *components* — which backends compile into an image, per-SoC kernels, device packages — is normal and fine, provided selected components implement the same product interfaces and consume the same runtime policy vocabulary (this is exactly LLP 0138's host/phone portability contract).
7. **No essential operation depends exclusively on one input modality.** Everything essential is reachable via touch alone and via keyboard+pointer alone; semantic actions (the semantics tree that also serves agent introspection) are the common contract across presentation modes. This is an accessibility requirement on phones already; stating it here keeps it from being satisfied accidentally by touch-only assumptions.

### Enforcement

Guardrails that are asserted but never exercised rot. Per guardrail:

- **G1 — mechanical, now:** add `cargo check --workspace --target aarch64-unknown-linux-gnu` beside the existing x86_64 CI lane, and a `./dev check` lint denying `cfg(target_arch)` / form-factor cfg flags in `product/`. Both lock in currently-true properties (`product/` has zero arch conditionals today).
- **G2 — fixtures, when the scene format grows display parameters:** a two-output scenario, a landscape scenario, and a fractional-scale scenario join the golden fixture corpus (which LLP 0138's portability contract already runs against host and, later, phone backends). Until then, review-enforced.
- **G3, G5 — review-enforced:** these bind API and design shape, not yet code; the check is that lifecycle and update/security designs cite this section. G3 gains a fixture (capability-absence and suspension-policy scenarios) when the semantics/lifecycle slice grows far enough to express it.
- **G4 — fixture:** a "no modem / no battery / no GPS" capability fixture in the shared corpus once capability surfaces exist; manifest required-vs-optional lands with the manifest schema (LLP 0009 lineage).
- **G6 — mechanical, now:** the same cfg lint as G1; plus review: any new `phone|desktop`-style enum in product code is a flag.
- **G7 — review-enforced** until the semantics fixtures can assert action reachability per modality.

None of these gates phone work; the two mechanical checks are minutes of CI.

### The cost rule

When a portability generalization measurably harms phone latency, power, memory, binary size, security, or the dated milestone, **the phone wins** — consistent with LLP 0004 §1's measured-direct-path principle. The losing generalization is recorded as an explicit, dated exception in this document (so the desktop trigger inherits an honest debt list) rather than silently abandoned or silently paid for. Portability checks in CI get a capped time budget; if they exceed it, they move out of the merge gate before they slow the phone lane.

## Non-goals

- **Becoming a Linux distribution.** LLP 0004 §2's "Linux desktop compatibility is not a goal" stands. No X11, no distro package managers, no theming ecosystems. Expose on a desktop is Expose — Expo apps, web apps, Expose UI — on bigger hardware. Whether desktop mode later offers Wayland `xdg-shell` compatibility for native Linux apps is a real open question (raised in LLP 0099, with LLP 0007's Wayland-compatible path as the substrate context) — decided on its merits as a *feature*, the way Proton is a feature of SteamOS, not as an identity.
- **Broad hardware support.** When a desktop tier exists it is a strict, short hardware compatibility list — LLP 0059's economics price Supported-class targets at ~0.1–0.2 FTE each, perpetual, and the trigger-time Decision carries that cost explicitly — with best-effort community status elsewhere. No discrete-GPU, printer, or peripheral long-tail commitments.
- **Cross-ISA binary translation.** No Rosetta-style x86-on-ARM or ARM-on-x86 app translation; consistent with LLP 0099's scoping.
- **A Mac commitment.** Apple Silicon via the Asahi stack is plausible *because* of the Vulkan/DRM/Mesa bet, and the demo value is high — but it is experimental/best-effort, revisited only after a generic-PC target works.
- **Multi-user sessions.** Expose is a single-user OS on every form factor for now; desktop hardware does not reopen that by itself. If it is ever reopened, that is its own Decision.
- **A schedule commitment.** This document adds no work to the LLP 0138 window beyond the two CI checks above, and those are severable.

## Sequencing: the portability witness ladder

Portability is validated in order of increasing cost, each rung an *architecture witness*, none a product commitment:

1. **Headless host slice** (exists): deterministic golden-hash rendering on x86_64 CI — already the LLP 0138 protected workstream.
2. **Host window backend** (`backend-window`, LLP 0138 Workstream C Must scope): a real windowed presentation path on a developer machine. This rung is already authorized; nothing here changes its scope or timing.
3. **Bootable VM images** (QEMU/virtio, x86_64 *and* ARM64): the first "non-phone device" — proves boot, `device.toml`-for-a-non-phone, capability absence (G4), and both ISAs, at zero hardware and near-zero maintenance cost. Enters only when a governing Plan schedules it; not during the reset window.
4. **Physical PC/laptop**, and any desktop *product* tier: requires an **Accepted Decision** that names the target, the support tier, its LLP 0059-priced maintenance cost, and the first real user. (A candidate first user that keeps this honest: our own bench — kiosk dashboards and build monitors on the Minisforum-class boxes the lab already owns. Dogfood before product.)
5. **Convergence** (LLP 0099's dock mode): revisited only after a native desktop presentation mode exists. What remains at that point is real, not residue: per-phone DP alt-mode (or wireless display), audio routing across outputs, per-display window-state persistence, sustained-thermal policy on phone SoCs, and the undock transition.

**Trigger for rung 4:** LLP 0138's recorded terminal outcome, *plus* an explicit owner-accepted Decision. "D6 achieved" alone is insufficient — Accepted LLP 0137 scopes D6 as pre-Bar-A (no GPU, touch, Wi-Fi, telephony, or power), and LLP 0138 is explicit that D6 does not create a supported product. Desktop never outranks the reference phone by default; the Decision is where an owner would have to say otherwise.

**Deferred design work this principle registers** (owned by the governing Plans when they open): the multi-output/scale scene model (G2); the runtime context-fact model and its owners (G6); the app/window contract (resize, min/preferred size, dynamic container metrics, multi-instance, compatibility frame for phone-shaped apps); the desktop service inventory for the LLP 0059 seam; low-DPI text rendering (LLP 0006's premise scoped to phone panels); lifecycle execution classes for desktop-shaped work (terminal jobs, servers, downloads) within G3's semantics.

## Standing under LLP 0138

This document is a Principle that *constrains* design language during the reset; it adds no workstream, no hardware, and no milestone, and it leaves LLP 0138's two schedule-driving streams (N-CLEAR lane; protected host slice) exactly as Accepted. It is admissible under LLP 0138's paused-work rules on that basis (it is not a speculative feature RFC; it is the anti-speculation fence around one). The two CI checks in §Enforcement are the only concrete work it proposes during the window, and they are severable if the owner judges otherwise.

## Relationship to LLP 0004

LLP 0004 §2 says "optimize for our hardware — we target specific devices." That stands; this principle changes *which devices may someday be on the list*, not the philosophy. A reference desktop box would be "our hardware" in exactly the same sense as N-CLEAR. The tension with §2's tight phone co-design is managed by G6 (tuning lives in device packages and runtime policy, not in assumptions above the device layer) and by §The cost rule (when generality and phone performance conflict, phone wins, visibly).

## Open questions

1. What is the desktop tier's *product* hypothesis — first a bench appliance (dogfood), a developer workstation (the LLP 0090 terminal/Studio story), or a consumer SKU? The Chrome analogy asserts one product; who wants the second form factor first, and what evidence would justify it?
2. What exactly must "one OS" share across form factors — image, kernel config, APIs, app identity, compositor core, session state — and where is divergence allowed? (G2/G5 fix parts of this; the full boundary is unwritten.)
3. Wayland/`xdg-shell` compatibility in desktop mode: killer feature (the "Proton of Expose") or identity dilution? (From LLP 0099; LLP 0007 supplies the substrate context.)
4. What is the per-display scale/density model, and when does the scene format grow output identity and display parameters? (G2's fixture trigger.)
5. What are the desktop-shaped lifecycle execution classes (terminal jobs, servers, long downloads), and what rights does each hold per power context, within G3's visible-is-foreground rule?
6. Which capabilities may apps require outright versus must treat as optional (G4), and what does the store/launcher do with required-capability mismatches?
7. Who owns each runtime context fact in G6 (topology, modality, power, thermal, posture), and what arbitrates conflicts — extending or paralleling LLP 0063/0072's arbitration pattern?
8. When rung 4 fires, does desktop bring-up live as a revision of LLP 0059 (whose device-package structure is phone-shaped: firmware extraction, DT overlays) or as a new Plan with a parallel x86/UEFI package shape?
