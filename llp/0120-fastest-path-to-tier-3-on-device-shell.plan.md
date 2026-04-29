# LLP 0120: Fastest Path to Tier 3 (On-Device Shell)

**Type:** Plan
**Status:** Draft
**Systems:** Boot, Stage0, Display, Storage, Input, Build, Recovery, Operations
**Author:** Charlie Cheever / Claude / Codex
**Date:** 2026-04-28
**Revised:** 2026-04-29
**Related:** LLP 0091, LLP 0104, LLP 0105, LLP 0107, LLP 0108, LLP 0110, LLP 0112, LLP 0113, LLP 0114, LLP 0116, LLP 0117, LLP 0118

## Summary

This plan defines the fastest path to a demoable on-device shell - "Tier 3" - on the current Nothing and Pixel fleet. The plan succeeds when **at least one device reaches Tier 3**, not when every lane converges.

> **Tier 3:** the phone boots from Expose-controlled code, an Expose-built kernel, and Expose-owned PID 1; text renders on the device's own display; a USB-attached keyboard types into an on-screen shell; files persist across reboots and power cycles; and the device can be recovered to stock Android by a documented procedure.

Tier 3 is intentionally below the reference-phone bar from LLP 0104. It is not a phone: no telephony, modem, audio, camera, sensors, accessibility, OTA, suspend/resume, or power claim. It is a proof that Expose can own real hardware from early boot through a persistent interactive shell.

The 2026-04-29 evidence changes the shape of this plan:

- **Nothing is now the lead lane.** LLP 0114 records source-built-kernel stage0 running as Expose-owned PID 1 from installed `boot_a`, handoff to stock Android, no-handoff bootloader-exit runs, and stock rollback on pink/silver/Clear.
- **Pixel is a valuable hedge, but not the current lead lane.** LLP 0116 records real `expose-init` PID 1 through the Pixel `init_boot` wrapper lane while a source-built common/GKI kernel is active. It also records that early Tensor storage is not visible yet: the minimal UFS module chain loads, but no real block parents appear before stock first-stage init.
- **Display remains the main unknown.** On current Android flagships the panel path is expected to involve vendor modules. An in-tree framebuffer console is the lucky case.
- **Durable no-handoff evidence/control is a first-class gate.** A no-stock-init demo cannot depend on Android logcat after handoff. The demo lane must have a same-boot evidence/control channel or an Expose-side persistent writer before it can be called repeatable.

## What Tier 3 Does And Does Not Mean

### Required

A successful Tier 3 run must demonstrate all of the following on one device:

1. An Expose-built kernel is active.
2. Expose-owned PID 1 runs and does not `execve` stock `/init` for the demo session.
3. The boot path is host-repeatable from a cold or bootloader start.
4. Text is visible on the phone's built-in display.
5. A physical USB-C keyboard produces characters in the on-screen shell.
6. The shell can write a file to an on-device rootfs.
7. The file survives `reboot` and at least one physical power cycle.
8. The exact image, source ref, partition layout, and recovery procedure are documented.
9. A non-operator can reproduce the demo from the documentation.

### Explicit allowances

The boot image itself may be host-supplied with `fastboot boot` or installed temporarily to `boot_a`/equivalent, depending on the lane. Tier 3 persistence is about the rootfs and user-visible files surviving power cycles, not about proving that the kernel image permanently replaces stock Android.

The device may be unlocked, AVB-disabled or AVB-bypassed, and physically cabled during the demo. The plan makes no boot-integrity, security, standby, or supportability claim.

### Explicit non-goals

Tier 3 does not include GPU acceleration, touch, Wi-Fi, telephony, modem, audio, camera, sensors, accessibility, package management, OTA, safe mode, or daily-driver behavior. Those remain post-D6 work under later LLPs.

## Current Evidence Baseline

### Nothing Phone (4a) Pro

Current useful facts from LLP 0107 and LLP 0114:

- Three experiment-capable units exist: pink, silver, and Clear.
- The Windows `NothingFlashTool` + `25111Pro` path can recover the pink unit from Qualcomm `9008`.
- Non-persistent `fastboot boot` of source-built kernels has worked.
- Persistent `boot_a` source-kernel handoff has worked on silver and pink, with stock rollback in the same run.
- Persistent no-handoff `boot_a` with bootloader-exit has worked on Clear and pink.
- Stage0 on Nothing can load vendor modules, synthesize `/dev`, see `/dev/block/by-name`, mount metadata read-only, and run bounded control/payload loops.
- Durable no-handoff internals remain weak after stock restore. Logcat/pmsg recovery is not reliable enough by itself.

Implication: Nothing no longer needs a "prove PID 1 parity" precondition. Its next gates are no-handoff evidence/control, display, USB input, and writable rootfs.

### Pixel 10 Pro XL (`mustang`, Tensor G5)

Current useful facts from LLP 0108 and LLP 0116:

- `mustang` accepts a transient source-built common/GKI `boot.img` and returns to stock Android.
- Real shared `expose-init` has run as PID 1 through a Pixel `init_boot` wrapper while the source-built common/GKI kernel is active.
- The runtime buildprop evidence channel proves Pixel stage0 facts after handoff.
- Early Pixel storage is blocked: before stock first-stage init, stage0 currently sees only virtual block devices. Loading the minimal UFS module dependency chain succeeds but still produces no real block parent.
- Pixel stock graphics are PowerVR-backed under Android; a maintainable Expose graphics path is separate from stock Android graphics.

Implication: Pixel remains a good hedge for display and boot-chain learning, but it cannot be the fastest Tier 3 lane unless Tensor early-storage bring-up crosses its gate.

### Pixel 10a

Pixel 10a is a hedge only until the unit is in hand and its exact hardware identity is recorded. Treat any statement about its Tensor variant, panel reuse, or Path A probability as an assumption. It gets its own lane only after stock capture, stage0 smoke, and early-storage visibility are proven.

## Strategy

Five operating rules drive the sprint.

**1. Route toward the fastest complete lane, not the most interesting lane.** Nothing currently leads because stage0, persistent boot, rollback, and early storage visibility are ahead. Pixel work continues only where it can overtake or teach a reusable fact.

**2. Promote evidence/control to the same level as display and storage.** A no-handoff shell without a same-boot observation or control surface is not repeatable enough for Tier 3. This is not polish; it is the difference between "we saw it once" and "we can operate it."

**3. Answer display path first on every active lane.** Display is still the largest variance source. Until each lane is classified as Path A, B, or C, schedule estimates are fiction.

**4. Split storage into visibility, writable target, and rootfs.** Pixel has already shown why "format userdata" is not one step. Storage work must prove the device exists, then prove a safe writable target, then pivot/rootfs.

**5. Drop everything not on the D6 path.** Refactors, Tier 1 serial console polish, suspend, GPU acceleration, verified boot, telephony, modem, audio, camera, sensors, accessibility, OTA, and app platform work are out of scope for this sprint.

## Pre-Sprint Actions

These are throughput and risk investments. Do them before the sprint consumes phone sessions.

### A. Build Throughput

1. **Provision a cloud kernel builder.** Kleaf/Bazel and repeated Android kernel builds are too slow on a single local machine. A 32-core / 64GB class machine is enough. Hetzner dedicated or equivalent value hosts are preferred; large hyperscaler instances are acceptable when setup speed matters more than cost.
2. **Enable ccache/sccache where the build systems allow it.** The goal is not perfect caching; it is avoiding full rebuilds for one-line config or init changes.
3. **Pin stock firmware locally.** Cache the current Nothing stock firmware for all units, the Pixel 10 Pro XL CP1A factory image, and any Pixel 10a factory image once the unit arrives. Do not OTA-update sprint devices.
4. **Pre-build path-decision artifacts.** For every active device, prepare the candidate display/storage kernels and ramdisks before the phone-side D1/D2 sessions.

### B. Phone Throughput

1. **Keep Nothing pink/silver/Clear distinct.** Each run must record unit, serial, active slot, stock restore image, probe image SHA-256, and host.
2. **Order or stage replacement hardware before the fleet drops below two usable Nothing units.** Recovery is expected to cost hours; replacement inventory keeps the sprint moving.
3. **Treat a second Pixel 10 Pro XL as optional, not critical.** It still helps parallel Pixel module experiments, but Pixel storage is currently blocked enough that buying more identical Pixel hardware is lower leverage than resolving the Tensor storage path.
4. **Bring Pixel 10a online only after stock capture.** Do not spend sprint schedule on assumptions about a device not yet characterized.
5. **Build a probe-automation harness.** It should queue image artifacts, run the `fastboot boot` or flash/restore cycle appropriate to the lane, capture evidence, and write a result directory. Human-attended sessions are for decisions and recovery, not repetitive probes.

### C. Same-Boot Evidence And Control

This is a precondition for a credible no-handoff demo.

Candidate channels:

1. **USB gadget control surface.** CDC ACM, NCM, or HID from stage0, depending on what the device can expose without stock init. This is attractive because it gives same-boot host access, but current Nothing UDC/role diagnostics show it is not yet trivial.
2. **Expose-side storage marker.** Once storage is visible, stage0 writes a marker and/or rootfs state that the next Expose boot can read. This is the most direct fit for Tier 3 persistence.
3. **Bootloader-exit transcript.** Useful for loop-breaker proof, but not enough by itself for shell/demo internals.
4. **Post-handoff Android buildprop/logcat.** Useful for handoff probes, but not sufficient for no-stock-init Tier 3.

Done when: the lead lane has at least one no-handoff run whose internal state can be observed or controlled without handing off to stock Android.

### D. Path B Preparation

1. **Inventory boot-chain module locations.** Inspect `vendor_kernel_boot`, `vendor_boot`, `vendor_dlkm`, `system_dlkm`, `init_boot` rc, `modules.load`, `modules.dep`, and `ueventd` inputs together. Do not assume display modules live in only one partition.
2. **Build dependency graphs before loading modules.** Random `insmod` order is a slow path.
3. **Treat stock tracing as a gated spike.** kprobes/ftrace/tracefs can accelerate reverse engineering only if the stock build exposes the needed privileges and tracepoints. It is not a guaranteed "capture every sysfs/ioctl/MMIO write" path.
4. **Keep LLP 0118 provenance boundaries.** Blob analysis may produce protocol notes and load orders; do not commit proprietary blobs, copied decompiler output, or tainted implementation details.

## Critical Path

The sprint runs multiple lanes, but the lead lane is the first one that can satisfy **display + input + persistent rootfs + evidence/control**.

```text
NOTHING LEAD LANE
  [N0 complete: source-built kernel + Expose PID 1 + rollback]
        |
  [E1.N: no-handoff evidence/control]
        |
  [D1.N: display path decision]
        |
  [D3.N: display up]
        |
  [D4.N: USB host/HID keyboard]
        |
  [S1.N: writable persistent rootfs]
        |
  [D6: Tier 3 demo]

PIXEL 10 PRO XL HEDGE
  [P0 complete: source common/GKI + init_boot PID 1]
        |
  [S0.P: Tensor real storage visibility] --> if blocked, opportunistic only
        |
  [D1.P/D3.P/D4.P/S1.P] --> can overtake only after S0.P clears

PIXEL 10a HEDGE
  [A0: stock capture + hardware identity + stage0 smoke]
        |
  [S0.A + D1.A] --> promote only if it beats the active lanes
```

Tracks do not wait on one another. A blocked lane is demoted to opportunistic when its next gate is not on the fastest path to D6.

## Milestones

### N0. Nothing Source-Kernel Stage0 Baseline (Complete)

Goal: prove that Nothing can run Expose-controlled PID 1 under a source-built kernel and recover to stock.

Status: complete per LLP 0114. Persistent `boot_a` handoff and no-handoff bootloader-exit runs exist on the Nothing fleet, including pink and silver handoff rollback and pink/Clear no-handoff loop-breaker runs.

Carry forward:

1. Keep using pink as the default primary unit by accumulated recovery state.
2. Keep silver and Clear available as parallel experiment units.
3. Preserve write-set evidence for every persistent boot-chain write.

### P0. Pixel 10 Pro XL Stage0 Baseline (Complete, With Caveat)

Goal: prove Pixel can run Expose-owned PID 1 while an Expose-built kernel is active.

Status: complete through the `init_boot` wrapper lane per LLP 0116, not through the original built-in-initramfs entrypoint. This matters because future Pixel work should extend the proven `init_boot` strategy unless a later LLP deliberately reopens built-in-initramfs entry.

Carry forward:

1. Use runtime buildprop evidence for handoff probes.
2. Do not claim Pixel early-storage readiness until S0.P clears.
3. Do not treat stock Android graphics as Expose graphics.

### A0. Pixel 10a Admission Gate

Goal: decide whether Pixel 10a deserves an active sprint lane.

Tasks:

1. Capture stock Android, bootloader, partition, display, and input facts.
2. Record exact device codename, SoC/board platform, stock build, slots, factory image, and recovery path.
3. Run the smallest Pixel stage0 smoke using the proven Pixel wrapper approach, adjusted only as needed for the actual device.
4. Run early storage visibility and display path inventory before promoting the lane.

Done when: Pixel 10a has the same minimum evidence baseline as Pixel 10 Pro XL P0, or is explicitly parked.

### E1. No-Handoff Evidence/Control Surface (Lead Lane)

Goal: make no-stock-init sessions observable and/or controllable while they are still running.

Tasks:

1. Pick the lead lane for E1. Default: Nothing, because it already has no-handoff `boot_a` runs and early storage visibility.
2. Implement one same-boot surface:
   - USB gadget control surface if UDC/role work reaches a usable state.
   - Expose-side persistent marker/rootfs writer if storage is visible enough.
   - Another documented channel that does not require stock Android handoff.
3. Record both positive and negative evidence in a reproducible result directory.
4. Update the lead lane's runner so a no-handoff run emits machine-readable status.

Done when: a no-handoff run can prove its own internal state without relying on post-handoff Android log retention.

### D1. Display Path Decision (All Active Lanes)

Goal: classify each active device's display path.

Decision categories:

- **Path A: in-tree display path.** Kernel configs plus in-tree driver are enough to expose a usable fbcon/DRM console. This is the lucky case.
- **Path B: vendor module path.** Display requires stock modules, firmware, init ordering, or userspace-provided setup. This is the expected case on current flagships.
- **Path C: bootloader framebuffer path.** No DRM path is immediately viable, but a simplefb/simpledrm-style handoff framebuffer may be usable for a text demo.
- **Path R: reject/park.** No credible display route inside the time budget.

Build-machine tasks:

1. Identify panel, display controller, bridge, touch, and GPU/display module names from stock artifacts and device tree.
2. Inspect `vendor_kernel_boot`, `vendor_boot`, `vendor_dlkm`, `system_dlkm`, module lists, `modules.dep`, first-stage rc, and uevent rules.
3. Build candidate kernels with the relevant console configs: `CONFIG_DRM_FBDEV_EMULATION=y`, `CONFIG_FRAMEBUFFER_CONSOLE=y`, `CONFIG_VT=y`, `CONFIG_VT_CONSOLE=y`, and lane-specific panel/display options.
4. Prepare a module load order for Path B before the phone session starts.

Phone-side tasks:

5. Boot into the lead no-handoff/evidence mode.
6. Capture `/sys/class/drm`, `/sys/class/graphics`, `/dev/fb0`, kernel messages if available, module load results, and physical screen state.
7. For Path C, run a 2-3 day bounded simplefb/simpledrm spike only if bootloader framebuffer facts are concrete enough to test.

Done when: each active lane has `docs/<device>-display-path-decision.md` with the path, evidence, next action, and time budget.

### S0. Early Storage Visibility (Per Lane)

Goal: prove the kernel/stage0 can see real persistent block storage before stock Android runs.

Nothing status: likely passed for the current stage0 purposes. Stage0 sees `/dev/block/by-name`, can mount metadata read-only, and can run bounded storage/control probes. It still needs a writable-rootfs target decision.

Pixel 10 Pro XL status: blocked. Current evidence shows only virtual block devices before stock first-stage init, even after loading the minimal UFS module dependency chain.

Pixel S0.P tasks:

1. Inventory stock `vendor_boot` and `vendor_kernel_boot` storage setup, including bootconfig, first-stage rc, ueventd, module lists, and device-tree dependencies.
2. Inspect UFS platform-device and driver-bind state: whether `/sys/bus/platform/devices/3c400000.ufs` exists, whether a driver is registered and bound, and whether kmsg reports probe deferral or missing resources.
3. Test the smallest additional dependency or init-trigger needed to make a real block parent appear.
4. Do not start Pixel writable-rootfs work until real storage visibility is proven in no-handoff or equivalent stage0.

Done when: the lane sees real block storage and stable partition identities before stock init.

### D2. Common No-Handoff Shell Substrate

Goal: create the userspace shape that D3/D4/S1 will run on.

Do not add a new `STAGE0_STAY_ALIVE` concept unless existing modes prove insufficient. The current codebase already has the right primitives: `POLL_NO_HANDOFF`, `EXIT_BOOTLOADER`, durable evidence flags, data markers, explicit `/dev`, storage/control probes, USB control probes, and payload support. The work is to package those primitives coherently for Tier 3.

Tasks:

1. Build a static BusyBox or equivalent minimal shell payload for AArch64.
2. Mount `/proc`, `/sys`, `/dev`, `/dev/pts`, and `/tmp` in a no-handoff session.
3. Spawn a shell on the active console once display exists.
4. Keep a bootloader-exit or other recovery escape for persistent no-handoff images until D6 is stable.
5. Share the source where that remains clean, but allow a sprint-internal lane fork if shared conditionals start hiding device-specific reality.

Done when: the lead lane can boot no-handoff, set up the substrate, expose status through E1, and either remain alive for the demo or exit to a documented recovery surface.

### D3. Display Up (Per Lane)

Goal: show text on the phone's own display.

Path-specific work:

- **Path A:** enable console configs and in-tree panel/display drivers; start `getty` or `setsid sh </dev/tty1 >/dev/tty1 2>&1`.
- **Path B:** load the minimum stock module set in dependency order; satisfy firmware, regulator, bridge, panel, and display-controller ordering; attach fbcon once `/dev/fb0` or an equivalent console surface appears.
- **Path C:** configure simplefb/simpledrm from a bootloader-initialized framebuffer. Kill the spike after 2-3 days if no text appears.

Routing rule: if one lane reaches Path A/C while another is stuck in Path B, concentrate operator time on the faster lane.

Done when: a shell prompt or equivalent text is visible on the device display under Expose-owned PID 1.

### D4. USB Host + HID Keyboard

Goal: a physical USB-C keyboard types into the on-screen shell.

Tasks:

1. Prove the device can switch USB-C role to host in no-handoff mode.
2. Record the required Type-C/PD, VBUS, mux, regulator, DWC3/xHCI, and role-switch modules or sysfs writes.
3. Verify `CONFIG_USB_HID=y`, `CONFIG_HID_GENERIC=y`, `CONFIG_INPUT_EVDEV=y`, and keyboard input support.
4. Confirm the active VT receives HID keyboard input. If not, add a tiny evdev-to-console bridge.
5. Allow a powered USB-C hub as a demo dependency if VBUS sourcing is the blocker, but document it explicitly.

Done when: keyboard input produces characters in the on-screen shell.

### S1. Writable Persistent Rootfs

Goal: files written from the on-screen shell survive reboot and physical power cycle.

Prerequisite: S0 must be passed on the chosen lane.

Tasks:

1. Choose the storage target deliberately. `userdata` is the likely target, but the plan must record partition identity, slot behavior, wipe cost, recovery path, and why AVB/dm-verity is not invalidated in a way that blocks recovery.
2. Serialize the first destructive write per device family. One unit goes first; recovery is verified before replicating.
3. Create an ext4 or similarly boring rootfs.
4. Boot into it with `switch_root`/`pivot_root` or a simpler bind/chroot approach if that gets D6 faster without lying about persistence.
5. Persist BusyBox, init scripts, and a marker file.
6. Reboot and power cycle. Verify the marker from the Expose shell, not only from stock Android.

Nothing-specific note: Nothing is the likely S1 lead because stage0 already sees block partitions. The main unknown is safe writable target selection, not storage visibility.

Pixel-specific note: Pixel S1 is blocked until S0.P. Do not spend Pixel time formatting or pivoting until real Tensor storage exists in stage0.

Done when: writing a file from the on-screen shell, rebooting, power-cycling, and reading it back from the Expose shell succeeds.

### D6. Tier 3 Demo

Goal: one repeatable, witnessable demo on one device.

Tasks:

1. Freeze the winning lane's artifacts: source ref, kernel config, module list, boot image, rootfs image/partition recipe, and recovery image.
2. Write `docs/tier3-demo.md` with exact steps from stock/recovery baseline to demo and back.
3. Capture a video showing boot trigger, Expose PID 1/no-stock-init state, visible display text, keyboard input, persistence write, reboot/power-cycle, and persisted readback.
4. Have someone other than the operator reproduce the demo from the doc.
5. Record the status of every non-winning lane: Dn reached, current blocker, and whether it remains active.

Done when: the reproducibility doc, video, build recipe, and recovery procedure all exist and the demo has been independently repeated.

## Track Inventory

### Nothing Phone (4a) Pro

Role: lead lane.

Strengths:

- source-built kernel path has crossed persistent and temporary boot gates
- Expose PID 1 and no-handoff loop-breaker have run from installed `boot_a`
- stock rollback has been exercised
- early storage visibility is much better than Pixel's current state
- Qualcomm/Adreno family remains strategically closer to the reference-phone path than Tensor

Risks:

- display path is still unknown and may be vendor-module heavy
- USB host/role switching is not yet solved
- durable no-handoff evidence/control needs improvement
- EDL recovery costs hours and Windows coordination

Default routing: spend the majority of Tier 3 operator time here until a hard display/input/rootfs wall appears.

### Pixel 10 Pro XL

Role: hedge and research lane.

Strengths:

- source-built common/GKI kernel can boot transiently
- `init_boot` wrapper can run real `expose-init` as PID 1
- durable buildprop evidence works for handoff probes
- Pixel tooling and factory-image path are reproducible

Risks:

- early Tensor storage is currently blocked
- display path likely involves PowerVR/vendor complexity
- stock Android graphics do not imply Expose-native graphics
- additional identical Pixel hardware does not solve the S0.P gate

Default routing: continue build-machine and tightly bounded hardware probes for S0.P and D1.P. Demote to opportunistic if S0.P does not move.

### Pixel 10a

Role: possible hedge after arrival.

Strengths:

- may reuse older or simpler components
- could differ enough from `mustang` to change display/storage odds

Risks:

- not characterized yet
- exact SoC, panel, storage, and boot-chain behavior are unknown

Default routing: run A0, then decide.

## Risk Register

**R1 - Display Path B consumes the sprint.** Vendor display modules may require firmware, userspace setup, KMI alignment, or undocumented init ordering. *Mitigation:* classify every lane early; use strict per-attempt budgets; route to the first Path A/C or fastest Path B lane.

**R2 - Pixel storage remains blocked.** Tensor stage0 currently has no real block parents. *Mitigation:* treat S0.P as a gate. No Pixel writable-rootfs work starts until S0.P clears. If Nothing progresses, Pixel becomes opportunistic.

**R3 - No-handoff evidence is too weak.** A demo that cannot report same-boot state is not reproducible. *Mitigation:* E1 is mandatory before D6. Prefer USB control or Expose-side persistent state over post-handoff Android logs.

**R4 - USB host/HID takes longer than expected.** Type-C role, VBUS, controller modules, and HID input may require stock init side effects. *Mitigation:* run USB role diagnostics before D3 finishes; allow a powered hub; use evdev bridge if VT routing fails.

**R5 - Persistent storage write damages recovery.** Formatting or writing the wrong partition can make recovery slower or destroy useful baselines. *Mitigation:* serialize first destructive writes, record write scope, preserve stock images, and verify rollback before replication.

**R6 - A Nothing unit bricks.** Recovery costs hours to days. *Mitigation:* keep at least two usable Nothing units or order replacements; do not perform a new persistent operation on multiple units in parallel.

**R7 - Operator throughput binds.** Phone sessions still serialize on one human even with cloud builds. *Mitigation:* automate routine probes, batch attended sessions, and demote slow lanes quickly.

**R8 - Shared `expose-init.c` becomes misleading.** Device-specific behavior may accumulate until a shared file obscures real constraints. *Mitigation:* allow a sprint-internal fork when conditionals exceed the value of sharing; reconcile after D6 under a separate LLP.

**R9 - KMI/module mismatch blocks Path B.** Vendor modules may load but fail to bind, or signature/protected-export policy may reject dependencies. *Mitigation:* match stock KMI where possible; record module signatures and protected-export policy; use diagnostic relaxations only when explicitly labeled.

**R10 - Stock tracing is unavailable.** User builds may not allow the desired kprobe/ftrace visibility. *Mitigation:* make tracing a bounded spike, not a dependency. Fall back to static module/dependency analysis and black-box probes.

**R11 - Scope creep after display works.** Networking, touch, graphics acceleration, and audio will be tempting. *Mitigation:* D6 ends at text display, USB keyboard, and persistence. Anything else gets a later LLP.

**R12 - Firmware updates invalidate assumptions.** Google or Nothing may ship updates mid-sprint. *Mitigation:* pin firmware and do not OTA-update sprint devices.

**R13 - Demo contract drifts.** "Cold start", "persistent", and "boot from our code" can be interpreted loosely. *Mitigation:* D6 doc must state whether the boot image is `fastboot boot` or temporarily flashed, what persists, and what recovery resets.

## Coordination With Other LLPs

- **LLP 0114 (Nothing temporary/persistent boot probe plan):** current source of truth for Nothing stage0 evidence. This plan consumes its results and moves the next work to display/input/rootfs rather than extending 0114's boot ladder.
- **LLP 0116 (Pixel stage0 portability):** current source of truth for Pixel PID 1, evidence, and Tensor storage blockers. This plan should not reopen the built-in-initramfs path unless 0116 does first.
- **LLP 0107 (Nothing fleet):** governs unit identity, fleet posture, and persistent-write evidence discipline.
- **LLP 0112 (Nothing evidence bundle):** still applies to persistent partition writes and probe records.
- **LLP 0113 (Pink recovery field guide):** recovery path for pink and the model for Nothing EDL discipline.
- **LLP 0104 (reference phone exit criteria):** unaffected. Tier 3 is below Bar A and far below Bar B.
- **LLP 0091 (hardware reality):** keeps Pixel/Tensor in research posture unless it clears explicit gates.
- **LLP 0118 (AI-assisted vendor blob RE):** applies to Path B module/blob analysis and provenance boundaries.
- **LLP 0117 (alternative reference candidates):** becomes relevant if all current lanes hit display/storage hard walls.

## Estimates

These estimates start from the 2026-04-29 evidence baseline.

- **Lucky Nothing case:** display has a simple console path or a tractable vendor-module path; storage target is straightforward; USB host works with a powered hub if needed. First D6 in **3-6 weeks**.
- **Likely case:** Nothing display is Path B, USB host needs real role work, and rootfs write discipline costs time. First D6 in **6-12 weeks**.
- **Pixel-overturn case:** Pixel 10a or Pixel 10 Pro XL unexpectedly clears storage and display faster than Nothing. First D6 in **5-10 weeks** after the relevant S0/D1 gates pass.
- **Bad case:** all active lanes hit display Path B walls or no-handoff input/storage walls. First D6 in **2-4 months**, or descope to a documented lower-tier demo.

The hedge's value is no longer "maybe any device is Path A" in the abstract. Its value is that Nothing leads on storage/boot today, while Pixel may still surprise on display or future hardware variants. Route by evidence, not device preference.

## What This Plan Drops

For the duration of the sprint, do not work on:

- the LLP 0116 refactor gate
- broad shared-stage0 cleanup beyond what the winning lane needs
- USB serial as a deliverable
- GPU acceleration or compositor work
- touch input
- Wi-Fi or networking
- suspend/wake/power management
- verified boot, AVB integration, or dm-verity
- telephony, modem, audio, camera, sensors, accessibility
- OTA or self-update infrastructure
- polished evidence bundles for non-critical failed probes

## Deliverables

The sprint produces:

1. A working Tier 3 demo on at least one device.
2. `docs/tier3-demo.md` with exact reproduction and recovery steps.
3. A demo video.
4. A sprint writeup covering the PID 1 progression, the multi-device routing decisions, the display/storage path chosen, and what was learned.
5. Path notes for the non-winning lanes, especially any Path B display or Tensor storage findings.

## Done When

The plan ends when one of the following is recorded:

1. **Tier 3 achieved.** One device reaches D6. The repo has `docs/tier3-demo.md`, a video, build/recovery artifacts, and a short status for every other lane.
2. **All lanes hit hard walls.** Every active device is blocked on display, no-handoff evidence/control, USB input, or persistent storage. The repo records the evidence and the next plan, likely a lower-tier demo or LLP 0117 device pivot.
3. **Plan superseded.** A later LLP narrows the target, changes the primary device, or replaces the sprint. This LLP is then marked `Superseded` or `Tombstoned` per LLP 0000.

## Open Questions

1. Which Nothing unit should be the D6 lead once E1 is solved: pink by accumulated recovery state, or the unit with the cleanest display/storage path?
2. What exact same-boot no-handoff evidence/control channel will win: USB gadget, Expose-side storage writer, or another mechanism?
3. Does the Nothing display path require vendor modules, and if so which partition and load order own them?
4. Can Nothing source-built stage0 switch USB-C into host mode without stock init/userspace side effects?
5. What writable partition/rootfs shape gives Nothing persistence with the least recovery risk?
6. What missing Tensor storage dependency prevents real UFS block parents from appearing before stock first-stage init?
7. Does Pixel 10a have materially different storage/display behavior from Pixel 10 Pro XL?
8. If only Pixel reaches display first but Nothing reaches storage first, which lane actually minimizes time to D6?
9. When D6 succeeds, should the next LLP continue toward Bar A on the same device or pivot immediately to reference-phone-critical subsystems?
