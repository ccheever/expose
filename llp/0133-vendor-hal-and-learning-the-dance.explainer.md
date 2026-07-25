# LLP 0133: The Vendor HAL And How Expose Is Learning The Dance

**Type:** Explainer
**Status:** Active
**Systems:** USB, Display, Stage0, Reverse Engineering, Architecture
**Author:** Charlie Cheever / Claude
**Date:** 2026-05-01
**Revised:** 2026-07-25
**Related:** LLP 0118, LLP 0120, LLP 0124, LLP 0128, LLP 0129, LLP 0130, LLP 0131, LLP 0132, LLP 0141, LLP 0142, LLP 0144, docs/pixel-display-path-decision.md, docs/nothing-phone-4a-pro-display-path-decision.md, docs/pixel-usb-host-static-findings.md, docs/nothing-phone-usb-host-static-findings.md

> **Authority note (2026-07-21, LLP 0137 acceptance):** During the window
> ending 2026-08-19, vendor-island execution is governed by LLP 0137's
> contingent island authorization (native disproof candidates first — the
> instrumented-stockcert oracle and passive bus-side capture — then Gates
> A–C), which replaces this document's standing trigger posture for that
> window. The three-way learning method described here remains current
> guidance.

> **Authority note (2026-07-25, LLP 0142 acceptance):** LLP 0142
> (Accepted) is the standing containment architecture. Its existence does
> **not** satisfy reopen trigger 3 below: vendor-island execution still
> requires an Accepted per-device Decision, and LLP 0142's hard redlines
> close several shapes this document leaves open (a shared Android runtime
> or service plane for multiple HALs; vendor code loaded into clean,
> adapter, or broker processes) — revisable only by an Accepted superseding
> architecture RFC. The three learning lanes below are `analysis`-zone work
> under LLP 0142's bench-operation and rights rules.

## Why this document exists

Expose is a new mobile OS. We are running it on production phones (Pixel 10 Pro XL, Nothing Phone 4a Pro). Those phones were designed to run Android. Most of the work in this project is about getting silicon to do what we want without using Android's machinery.

A lot of that work — almost all of the hardest parts so far — comes back to one concept: the **HAL**, and the **dance** the HAL knows how to do that we don't.

This document is for someone reading the repo cold and wondering why D3 (display) and D4 (USB keyboard input) have absorbed months of careful work. It explains what a HAL is, what "learning the dance" actually means, the three ways we are learning it, and why we don't just run the vendor HAL ourselves.

Glossary at the end.

## The stack on a phone

A modern smartphone, roughly top to bottom:

```text
[ Apps                                ]   "send a message"
[ OS / framework                      ]   "compositor, system UI, app runtime, lifecycle"
[ HAL  (vendor C/C++ services)        ]   "translate generic request to chip-specific magic"
[ Kernel + drivers (Linux)            ]   "talk to silicon over registers, SPMI, DMA"
[ Hardware (silicon)                  ]   "actually do the thing"
```

The boundary that matters for this project is between **the OS** and **the HAL**. In Android, the OS framework does not talk to silicon directly: it goes through the HAL, the HAL talks to the kernel, the kernel talks to silicon. Expose can bypass the HAL mechanically — stage0 writes sysfs and issues ioctls into the kernel directly, with no Android machinery in between. What we don't get for free by bypassing the HAL is the *policy* encoded in it: which writes in which order, gated on which reads, with which timing. The dance lives in that policy, not in the bypassable interfaces below it.

When we say "Expose," we own the top two layers: the primary app surface via
Exact and the framework-neutral OS layer (compositor, services, runtime, app
lifecycle). Draft LLP 0144 separately proposes where Exact Native should
provide system UI; that topology is not yet settled. An optional Expo/React
Native compatibility host can bind the same OS contracts when activated. The
bottom two layers — kernel and silicon — are inherited from the phone. The
middle layer — HAL — is the contested one. The vendor wrote one. Stock Android
uses it. We are trying not to.

## What the HAL actually is

**HAL = Hardware Abstraction Layer.** It is a layer of code, written by the chip vendor (Qualcomm, Google for Pixel's Tensor pieces, MediaTek, Samsung for Exynos, etc.), whose job is to make the OS portable.

A HAL on Android is a set of userspace services — programs running with elevated privileges — that expose a stable interface to the OS above and translate every call into chip-specific operations below.

Some examples on the phones we have:

- **Display HAL.** On Qualcomm-based phones (the Nothing 4a Pro), Qualcomm provides a stack called **SDM** (Snapdragon Display Manager) — libraries `libsdmcore.so`, `libsdmdal.so`, `libsdedrm.so`, and a service `vendor.qti.hardware.display.composer-service`. When Android's SurfaceFlinger says "show this frame," it eventually reaches SDM, which decides exactly which DRM atomic-commit shape, which panel features to enable, what fences to request, and what order to do them in. The kernel then turns that into MIPI DSI commands and pixel data.
- **USB HAL.** On Nothing it is `vendor/bin/hw/android.hardware.usb-service.qti`. When Android decides "this should be host mode now," the USB HAL writes specific values to specific `/sys/class/typec` files in a specific order, while reading other files to know when it's safe to proceed. On Pixel it is the `vendor.usb` HAL service backed by Google's role-switch, PHY, and eUSB2-repeater modules wrapping Qualcomm USB controller IP, plus Maxim PMIC drivers for Type-C and Power Delivery.
- **Audio HAL, camera HAL, sensor HAL, modem HAL, fingerprint HAL, NFC HAL...** Every functional area of the phone has one.

Two things matter about this:

1. **The HAL is not the kernel driver.** The kernel driver knows how to write registers. The HAL knows the *policy* — when to write which registers, in what order, after which preconditions, with which retries. The driver is mechanical. The HAL is intentional.
2. **The HAL is where the chip vendor's IP lives.** Most of the value the vendor adds — power management, partner negotiation, panel-specific tuning — is policy code in the HAL, not register sequences in the driver. That's why it tends to be a closed-source binary, while the kernel driver is more often open or upstreamed.

## Why phones need a HAL at all

A laptop runs the same Linux kernel on Intel and AMD with mostly the same userspace. It works because PC hardware has converged on standard interfaces: PCIe, ACPI, NVMe, USB-PD with a generic Type-C controller, a generic GPU PCI device. The kernel can drive most things directly, with at most a small firmware blob.

Phone silicon hasn't converged. A USB-C port on a Pixel and a USB-C port on a Nothing 4a Pro look the same to the user, but the actual controller-and-policy stack underneath is different in dozens of small ways: different power-delivery negotiator, different role-switch chain, different multiplexer chip, different mux-supplier ordering, different rules for when VBUS may be sourced, different shapes of PD-partner state.

Android's solution to this problem was to define stable HAL interfaces and require each chip vendor to implement them. The OS calls a generic interface (`switchRole`, `setPowerRole`); the HAL turns it into the right chip-specific dance.

Without a HAL, you have to know each chip's dance directly. With Expose targeting only a couple of phones today, that's tractable but expensive. With Expose targeting many phones tomorrow, it would not be.

## What "the dance" actually means

It is not poetry. It is a specific, ordered, conditional sequence of operations that the HAL performs, where:

- some steps are sysfs writes,
- some are sysfs reads that gate the next step,
- some are ioctls into a device node,
- some are property updates that other services react to,
- some are uevents the kernel emits and userspace listens for,
- some are binder/HIDL calls into other HALs,
- some are sleeps or polls waiting for an asynchronous condition,
- and the order between these matters.

A concrete example: switching the USB-C port on a Nothing 4a Pro from USB device mode (where the phone is acting like a USB peripheral, e.g. for ADB or MTP) into USB host mode (where the phone is acting like a computer with a keyboard plugged in).

The dance, partially understood and reconstructed from upstream source plus stock binary strings:

1. Detect that a partner has been attached. (Type-C cable plugged into something.)
2. Read `/sys/class/typec/port0-partner/supports_usb_power_delivery`.
3. If yes, read `/sys/class/typec/port0/power_operation_mode` to confirm USB-PD.
4. Verify gadget side has cleanly torn down: configfs UDC empty, soft_connect cleared, no in-flight transfers.
5. Tell the kernel via the public Type-C class to swap data role: write `host` to `/sys/class/typec/port0/data_role`.
6. The kernel routes that into UCSI's `dr_swap` operation, which sends a `UCSI_SET_UOR` command over PMIC GLINK to the ADSP, which negotiates the role swap with the partner via PD messages on the Type-C CC channel.
7. The kernel waits for a connector-change completion event from the PPM.
8. On success, the role switches in the Type-C class, the role-switch chain propagates (`a600000.ssusb-role-switch`, etc.), DWC3 transitions to host mode, an xHCI child platform device is created and bound, root hubs appear, the hub enumerates, the keyboard enumerates, the HID layer attaches, evdev opens.
9. Caps Lock LED can now be controlled. Key reports flow.

That is the dance. Each step has preconditions. Step 6 is where stage0 currently fails on Nothing — `UCSI_SET_UOR` returns `ECOMM` from the partner/PPM layer because something earlier in the dance was wrong, even though steps 1–5 looked right from sysfs.

The HAL knows which preconditions matter. We are trying to find that out.

## Why we can't just talk to silicon

The instinct of someone new to the problem is: "the kernel exposes sysfs files. Write to them. What's hard?" We tried that. Two months of evidence in `docs/nothing-phone-usb-host-static-findings.md` and `docs/pixel-usb-host-static-findings.md` says it is not enough.

Three reasons.

1. **The kernel rejects writes that don't match its internal state.** Writing `host` to `data_role` is rejected with `ECOMM` if the UCSI partner state isn't right. Writing `1` to `vm_request_state` is accepted in a null commit but poisons the next framebuffer commit. The kernel is not a passive register interface; it has its own state machine that mirrors the silicon's, and our writes can be no-ops, errors, or worse.
2. **The right answer is a sequence, not a value.** Many writes individually accept and produce nothing. Several SDM operations — null commit, idle-PC disable, DEMURA reset, fence requests, downstream event subscription — were each accepted in stage0 and each was insufficient. Stock Android does them together, in order, and *that* produces a frame.
3. **Some preconditions are invisible from sysfs.** They live in another userspace process, or in property service, or in a binder reply, or in a uevent the kernel emits that the HAL listens for. Stage0 does not run those processes, so it does not satisfy those preconditions, so the dance breaks at a step we can't see.

In other words: the silicon will only do the thing if you ask it correctly, and "correctly" is defined by the HAL.

## Three ways to learn the dance

Expose has three active workstreams aimed at learning the dance without inheriting the HAL.

### 1. Static decompile of the HAL ([LLP 0128](./0128-usb-host-static-decompile-workstream.plan.md))

Pull the HAL binary and its libraries out of the stock partition (treated as local-only tainted artifacts per [LLP 0118](./0118-ai-assisted-vendor-blob-reverse-engineering.research.md) — never committed to the repo). Read its strings, its symbols, and its open-source upstream counterpart — Qualcomm publishes a public USB HAL on CodeLinaro that closely matches the Nothing binary; Google publishes much of its driver source on AOSP. Match the binary's behavior to the public source where possible. Decompile only the proprietary residue.

Outputs: clean named-side-effect catalogs. Sysfs paths to write, ioctl numbers to issue, properties to set. Each candidate gets a hypothesis, a payload-delta description, a proof signal, and a disproof signal.

What this is good at: identifying *what* the HAL does in named ops.
What this is bad at: identifying timing, ordering, and conditional reads that don't show up in symbols.

### 2. Bus-side observation ([LLP 0129](./0129-cynthion-usb-diagnostic-workstream.plan.md))

Put a USB protocol analyzer (Cynthion) between the phone and the keyboard. Watch what packets actually go over the wire when stock Android successfully enumerates the keyboard. When Expose stage0 fails, watch where on the wire it stops.

Outputs: bus-side ground truth. We can tell whether the failure is "no VBUS" vs "no reset" vs "no descriptor request" vs "no HID polling" vs "HID reports flow but stage0 ignores them." That converts ambiguous negatives into specific failure points.

What this is good at: removing ambiguity below the kernel.
What this is bad at: telling you anything about state inside the phone.

There is no display-side equivalent yet. We may eventually need an MIPI DSI sniffer or at least a logic analyzer on panel power-rail and command-lane GPIOs to get the same disambiguation for D3.

### 3. Runtime trace oracle ([LLP 0132](./0132-usb-daemon-trace-oracle-workstream.plan.md))

Boot stock Android with maximum tracing on. Watch the HAL run live, step by step, while it does the dance successfully. Capture every sysfs read, every sysfs write, every ioctl, every property change, every binder call, every uevent the HAL reacts to, in monotonic order. Decode that into a clean ordered action list. Replay the deterministic part of the action list from stage0 with no Android scaffolding underneath.

This is the same pattern that the SDM display work used implicitly — capture stock state, decode it, replay the named pieces — but extended to **runtime behavior** rather than only static binary inspection.

Outputs: the dance, with timestamps and dependencies. Not what the HAL *might* do, but what it *did* do under known conditions.

What this is good at: ordering, timing, conditional reads, hidden writes.
What this is bad at: actions that key off in-process state we cannot reproduce (in-memory variables, retries, event-handler callbacks).

### Why all three

None of the three is sufficient alone. Static decompile says what's named. Bus-side says what made it to the wire. Runtime trace says what order and timing. Combine them and the dance gets bounded: a candidate from static decompile is confirmed when the trace shows the HAL actually performs that action in the success path, and Cynthion shows the bus-side packet that results.

## Why we don't just run the vendor HAL

Easiest path to a working keyboard: copy `android.hardware.usb-service.qti` out of the stock partition, run it inside Expose, talk to it over its existing IPC interface. Done. This is the current workstream posture, not a closed architectural decision. The reasons we have chosen against the runtime-HAL path so far:

- **The HAL is not a single binary.** It expects an Android-shaped runtime around it: `init`, `servicemanager`, `hwservicemanager`, `vndbinder`, the property service, `ueventd`, bionic libc, `libcutils`/`liblog`/`libbase`/`libutils`/`libhidlbase`/`libbinder_ndk`, SELinux contexts. Pulling in the daemon means pulling in an Android-shaped system underneath. That is most of what Halium / Ubuntu Touch / Sailfish do — they reuse the Android HAL stack with a different UI on top. (postmarketOS is a different precedent, on mainline Linux with native drivers and no Android HAL services; that is closer to where Expose is trying to go, though we are not adopting their distribution model.) Going down the runtime-HAL path puts Expose in the Halium-shaped category by default.
- **Versioning fragility.** Vendor OTAs change the HAL binary, its libraries, its `.rc` triggers, and its expected SELinux labels. Pinning the HAL means missing security updates; not pinning means OTAs can break us.
- **Multiplied across vendors.** Pixel, Nothing, future MediaTek, future Exynos — each has its own HAL with its own dependencies. We do the integration once per family, forever.
- **Performance and introspection cost.** Charlie's stated preference is performance over shipping speed. Binder + hwservicemanager + property service + bionic + selinuxfs are not free in RAM, boot time, or attack surface. The agent-introspection direction also gets harder when half the surface is opaque vendor IPC.
- **It hides the answer.** If owning USB host policy is part of being a real OS, running the HAL means we never learn the dance — we just keep paying its tax.

So we accept slower progress in exchange for owning the policy long-term. This is a deliberate current trade-off. The runtime-HAL option would be worth reopening — and would deserve its own Decision/RFC LLP — if any of the following changes:

- All three learning workstreams (LLP 0128 static decompile, LLP 0129 Cynthion bus-side, LLP 0132 trace oracle) exhaust their candidate lists without producing a working keyboard replay on either phone family.
- A hard D6 deadline arrives that the learning path cannot meet, and a runtime-HAL fallback is the difference between shipping and not.
- A clean isolation mechanism emerges that lets a vendor daemon run without pulling in the rest of the Android userspace — for example, a small sandboxed runtime that satisfies the daemon's dependencies but is not part of Expose proper.

Until one of those triggers fires: stay on the learning path, treat the cost as deliberate.

## The SDM example: what learning the dance looks like when it goes well

[`docs/nothing-phone-4a-pro-display-path-decision.md`](../docs/nothing-phone-4a-pro-display-path-decision.md) is the public log. Roughly:

1. **Stock oracle.** Capture stock Android display state: panel mode, topology, ROI, layers, the SDM `CWB_TARGET` table. Filed at `expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/...`.
2. **Static decode of `libsdmdal` / `libsdedrm`.** Identify named operations: `HWDeviceDRM::NullCommit` (a pre-null modeset shape), `HWPeripheralDRM::PowerOn` (writes `vm_request_state=1` and `idle_pc_state=1`), `DRMPanelFeatureMgr::ResetPanelFeatures` (resolves to SPR + DEMURA pair for our panel, mask `0x3`), op codes `0x40` (`RETIRE_FENCE`), `0x48` (concurrent-writeback teardown), `0x64` (connector brightness).
3. **Replay each named op as an isolated stage0 payload.** Each accepts cleanly. Trace shows commits, fences signal, vblank fires, `sde_crtc_frame_event_work` runs.
4. **None of them lights the panel.** Every named SDM op so far is *accepted-but-insufficient*. That's a real result, not a failure: it tells us the missing piece is between or beyond these named ops, in the connective tissue.
5. **Active investigation.** Likely candidates: combined-bundle commits (do several of these together in one atomic transaction, not individually), display-power side effects, panel-side sequences (RM69260 video engine still off after kernel commits), or runtime trace of stock at the commit-to-scanout boundary.

What this proves is that the method produces bounded, reviewable knowledge and steadily narrows the unknowns. We have replayed roughly a dozen specific HAL behaviors from stage0 with no `libsdmcore.so` loaded; each one accepts cleanly, none has produced visible scanout yet. The display path has not crossed the finish line — D3 is still open. But we know with specificity what the dance looks like, which named side effects are individually insufficient, and where the next probe should target. That is a strictly stronger position than starting over, and the remaining unknowns are smaller and more specific each week.

## The USB example: where we are now

USB is roughly two months behind display in terms of progress, but moving along the same arc. The snapshot below is current as of 2026-05-01; for the live picture, read the static findings docs and LLP 0128.

- **Static targets identified.** Public Type-C class, UCSI swap path, PMIC GLINK transport, MAX77779 PMIC SPMI stack, DWC3 host transition, role-switch chain, eUSB2 repeater, xHCI registration. Two findings docs (`docs/pixel-usb-host-static-findings.md` and `docs/nothing-phone-usb-host-static-findings.md`) maintain candidate lists.
- **Nothing prerequisites validated through run 178.** eUSB2 PHY supplier set, ADSP/CDSP firmware staging, and PMIC RPMSG readiness all confirmed. Run 163 reaches a stable pre-role baseline (`port0`/partner, UCSI source PSY, DWC3, same-boot HID gadget — all from stage0). Run 177 confirms the stock HAL gate inputs are present (`supports_usb_power_delivery=yes`, `power_operation_mode=usb_power_delivery`).
- **Stuck on UCSI role swap; gadget unbind alone does not unblock it.** `data_role=host` reaches `ucsi_dr_swap` and is rejected with `ECOMM`. Run 178 unbound the stage0 HID gadget before the public-class write; the gadget UDC went empty, and the role swap still failed with `ECOMM` and no xHCI child appeared. The static findings note's conclusion: the next useful work is stock-ordering / static analysis of the UCSI swap path or a different physical topology — not more sysfs role-write variants from the Mac-only cable. The dance is broken upstream of the visible write.
- **Cynthion ordered.** Bus-side disambiguation is the next big step. Without it, every negative result is multiply-ambiguous.
- **Trace-oracle proposed.** [LLP 0132](./0132-usb-daemon-trace-oracle-workstream.plan.md) extends the SDM playbook to runtime trace.
- **Pixel candidates pending.** DisplayPort altmode clear and the missing MAX77779 PMIC SPMI stack are the strongest untested candidates and may move things on Pixel without needing the full trace-oracle effort.

Honest read: bounded but not unblocked. We know which two or three boxes the answer is probably in. Forward motion depends on at least one of four things landing: Cynthion arriving and producing bus-side ground truth, the Pixel candidates paying off, the trace-oracle work producing a clean replay, or a different physical topology on Nothing — specifically a real downstream hub plus keyboard present *before* the role swap, per the static findings doc's own conclusion that role writes against the current Mac-only topology have hit a structural ceiling.

## The longer view

Eventually, if Expose is real, we own the dance for every chipset we run on. That means a small Expose-native equivalent of the HAL — call it the **Expose Hardware Layer** or whatever — written by us, generic across vendors where possible, vendor-specific where necessary, and small enough to be auditable.

The plan to get there is roughly:

1. **Now (D3 / D6):** learn the dance for one panel and one keyboard on one phone. Brute-force, manual, every step examined. The point is not the keyboard; it is the *muscle memory* of how to learn a HAL behavior cleanly.
2. **Soon (D6 → D9):** abstract the bring-up patterns into reusable Expose-layer code. The second phone family teaches us which parts of the first phone's bring-up were generic and which were vendor-specific. The vendor-specific parts get small adapters.
3. **Later (post-D6):** new phones go from "weeks of work" to "days." We lean on upstream kernel drivers where they exist; we ship narrow adapters for vendor-specific policy where they don't; we run trace-oracle captures against any new vendor HAL we encounter to bootstrap the adapter quickly.
4. **Long-term:** new chip families (MediaTek, future Exynos, anything else we might try) cost real engineering but are no longer existential, because the toolchain — static decompile, bus-side observation, trace-oracle, replay-into-stage0, evidence channels, candidate format — is reusable.

That is what "owning the dance" buys us: not avoidance of vendor work, but a repeatable, auditable, performant way of doing it, that doesn't drag along the rest of someone else's OS.

## Glossary

- **HAL** — Hardware Abstraction Layer. Vendor-written userspace code that translates OS calls into chip-specific actions.
- **SDM** — Snapdragon Display Manager. Qualcomm's display HAL. Libraries `libsdmcore.so`, `libsdmdal.so`, `libsdedrm.so`. Service `vendor.qti.hardware.display.composer-service`. Not to be confused with Snapdragon SoC names like SDM865.
- **DRM / KMS** — Linux kernel's Direct Rendering Manager / Kernel Mode-Setting interface. The kernel-side display API the HAL drives.
- **MIPI DSI** — Mobile Industry Processor Interface, Display Serial Interface. The wire protocol between the SoC and the panel.
- **DWC3** — DesignWare USB 3 controller, the IP block handling the USB-C SuperSpeed lanes on most Qualcomm and Tensor SoCs.
- **xHCI** — eXtensible Host Controller Interface. The USB host controller standard. `xhci-hcd.6.auto` etc. is what shows up when host mode comes alive.
- **UCSI** — USB Type-C Connector System Software Interface. A standard interface between OS and a Type-C controller. `UCSI_SET_UOR` is the data-role-swap command.
- **PMIC GLINK** — Qualcomm's RPMSG-based IPC between the application processor and the ADSP (audio DSP), which handles power, charging, and Type-C state on behalf of the PMIC firmware. UCSI commands and PD policy traffic ride this channel.
- **PPM** — Platform Policy Manager. Per the UCSI specification, the firmware on the platform controller side (on Qualcomm: typically running on the ADSP, reached via PMIC GLINK) that mediates between the OS Policy Manager and the Type-C controller. The thing that returned `ECOMM` to our role swap.
- **RM69260** — The DDIC (display driver IC) on the Nothing 4a Pro panel. Has its own command set and power states, separate from the SoC.
- **DDIC** — Display Driver IC. The chip on the panel itself, between the MIPI DSI lanes and the actual pixels.
- **MAX77759 / MAX77779** — Maxim PMIC families used on Pixel for USB-PD / charger / Type-C control.
- **FSA4480** — A Type-C audio/USB mux chip used on Nothing.
- **eUSB2** — Embedded USB 2.0 PHY interface, plus a repeater chip that bridges it to the external Type-C connector.
- **AOSP** — Android Open Source Project. The public Android source tree.
- **CodeLinaro** — Qualcomm's public source repository, including its open-source HAL counterparts (`vendor/qcom/opensource/usb`, `hardware/qcom/display`, etc.).
- **stage0** — Expose's earliest userspace: a tiny init that runs before any compositor or runtime, used for D-tier bring-up evidence and probes.
- **D-tier** — Expose's milestone numbering. D3 = first frame on the panel. D4 = first input. D6 = on-device shell. See LLP 0120.
- **The dance** — the specific ordered, conditional sequence of operations that the vendor HAL performs to bring some hardware function alive. Not a literal phrase; a name for the thing we're learning.
