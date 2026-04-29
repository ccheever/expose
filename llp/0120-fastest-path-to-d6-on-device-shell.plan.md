# LLP 0120: Fastest Path to D6 On-Device Shell

**Type:** Plan
**Status:** Draft
**Systems:** Boot, Stage0, Display, Storage, Input, Build, Recovery, Operations
**Author:** Charlie Cheever / Claude / Codex
**Date:** 2026-04-28
**Revised:** 2026-04-29
**Related:** LLP 0059, LLP 0091, LLP 0104, LLP 0105, LLP 0107, LLP 0108, LLP 0109, LLP 0110, LLP 0111, LLP 0112, LLP 0113, LLP 0114, LLP 0116, LLP 0117, LLP 0118, LLP 0122, LLP 0123, LLP 0124

## Summary

This plan defines the fastest path to a demoable on-device shell - **D6 On-Device Shell** - on the current Nothing and Pixel fleet. Earlier working notes called this local milestone "Tier 3"; this document uses **D6** to avoid collision with LLP 0059's device-support and camera tiers. **D6 is a milestone name, not a contiguous D1-D6 ladder; there is intentionally no D5 milestone in this plan.** The plan succeeds when **at least one device reaches D6**, not when every lane converges.

> **D6 On-Device Shell:** the phone boots from Expose-controlled code, an Expose-built kernel, and Expose-owned PID 1; text renders on the device's own display; a USB-attached keyboard types into an on-screen shell; files persist across reboots and power cycles; and the device can be recovered to stock Android by a documented procedure.

D6 is intentionally below the reference-phone bar from LLP 0104. It is not a phone: no telephony, modem, audio, camera, sensors, accessibility, OTA, suspend/resume, or power claim. It is a proof that Expose can own real hardware from early boot through a persistent interactive shell.

The boot image itself may be supplied per-session through `fastboot boot` or installed temporarily to `boot_a`/equivalent - only the rootfs and on-device files must persist. See [Explicit allowances](#explicit-allowances) for the full carve-out and what it does and does not commit to.

**No-handoff** means the demo session does not `execve` stock `/init`; Expose-owned PID 1 remains in control for the session being demonstrated.

Evidence timestamps in this document use UTC unless a host-local timezone is explicitly named.

The 2026-04-29 UTC evidence changes the shape of this plan:

- **Nothing is now the lead lane.** LLP 0114 records source-built-kernel stage0 running as Expose-owned PID 1 from installed `boot_a` across the Nothing fleet. Two persistent variants have run: persistent handoff with stock rollback on silver and pink, and persistent no-handoff with bootloader-exit on Clear and pink. Silver has not yet demonstrated persistent no-handoff, so it is not interchangeable with Clear or pink for that mode.
- **Clear/macOS currently owns same-boot control in the temporary boot path.** LLP 0114 records operational ACM and HID same-boot command/ACK control on Clear from macOS through M10 `fastboot boot` probes. Pink/Windows has proven survivable installed-`boot_a` no-handoff execution, but did not produce a usable host endpoint on that host. Treat same-boot control as a named unit+host+boot-mode capability, not a generic property of every Nothing unit.
- **Pixel is a valuable hedge, but not the current lead lane.** LLP 0116 records real `expose-init` PID 1 through the Pixel `init_boot` wrapper lane while a source-built common/GKI kernel is active. It also records that early Tensor storage is not visible yet: the minimal UFS module chain loads (`modload=9, modfail=0`) but no real block parents appear before stock first-stage init (`realblk=0`, `virtblk=32`). The named next storage diagnostic in 0116 - direct inspection of UFS platform-device existence and driver-bind state - has not yet been run; that diagnostic is the gate, not a foregone conclusion.
- **Display remains the main unknown, but not unstudied.** On current Android flagships the panel path is expected to involve vendor modules; an in-tree framebuffer console is the lucky case. LLP 0114 stage0 runs have not yet observed `/sys/class/graphics` populated under current module loads, and LLP 0122 already captures the Nothing panel ID (`qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`), the FocalTech SPI touch chip, and the Adreno GPU family. D1 starts from this baseline rather than from zero on Nothing; the Pixel side starts from LLP 0108 plus LLP 0124's PowerVR analysis, with the panel/controller/bridge inventory as D1a.P's first deliverable.
- **USB roles are now a first-class planning constraint.** Same-boot USB gadget control and USB-host keyboard input use opposite USB-C roles on a single-port phone unless a specific dock/dual-channel topology is proven. D6 must say how evidence/control survives or hands off when the demo switches to physical keyboard input.

## What D6 Does And Does Not Mean

### Required

A successful D6 run must demonstrate all of the following on one device:

1. An Expose-built kernel is active.
2. Expose-owned PID 1 runs and does not `execve` stock `/init` for the demo session.
3. The boot path is host-repeatable from a cold or bootloader start.
4. Text is visible on the phone's built-in display.
5. A physical USB-C keyboard produces characters in the on-screen shell.
6. The shell can write a file to an on-device rootfs.
7. The file survives `reboot` and at least one physical power cycle.
8. The exact image, source ref, partition layout, and recovery procedure are documented.
9. A non-operator can reproduce the demo from the documentation.
10. The demo recipe records how no-handoff state is observed or controlled before, during, or after the USB keyboard phase.

### Explicit allowances

The boot image itself may be host-supplied with `fastboot boot` or installed temporarily to `boot_a`/equivalent, depending on the lane. D6 persistence is about the rootfs and user-visible files surviving power cycles, not about proving that the kernel image permanently replaces stock Android. If the winning lane uses `fastboot boot`, the power-cycle proof is: power off, re-enter the documented Expose boot path from host or bootloader, reach Expose PID 1 again, and read the persisted file from the Expose shell.

The device may be unlocked, AVB-disabled or AVB-bypassed, and physically cabled during the demo. The plan makes no boot-integrity, security, standby, or supportability claim.

### Explicit non-goals

D6 does not include GPU acceleration, touch, Wi-Fi, telephony, modem, audio, camera, sensors, accessibility, package management, OTA, safe mode, or daily-driver behavior. Those remain post-D6 work under later LLPs.

## Current Evidence Baseline

### Nothing Phone (4a) Pro

Current useful facts from LLP 0107 and LLP 0114:

- Three experiment-capable units exist: pink, silver, and Clear.
- The Windows `NothingFlashTool` + `25111Pro` path can recover the pink unit from Qualcomm `9008`.
- Non-persistent `fastboot boot` of source-built kernels has worked.
- Persistent `boot_a` source-kernel handoff has worked on silver and pink, with stock rollback in the same run.
- Persistent no-handoff `boot_a` with bootloader-exit has worked on Clear and pink.
- Stage0 on Nothing can load vendor modules, synthesize `/dev`, see `/dev/block/by-name`, mount metadata read-only, and run bounded control/payload loops.
- Clear/macOS now has two operational same-boot control paths in the temporary `fastboot boot` M10 path: ACM serial command/ACK and framed HID command/ACK.
- Pink/Windows has not yet produced a usable same-boot host endpoint even though its no-handoff `boot_a` execution and stock rollback are survivable.
- Durable no-handoff internals remain weak after stock restore. Logcat/pmsg recovery is not reliable enough by itself.

Implication: Nothing no longer needs a "prove PID 1 parity" precondition. Its next gates are display classification, unit/host/boot-mode routing for same-boot control, USB-host keyboard input, and writable rootfs. Clear/macOS/temporary `fastboot boot` is the current default for E1-style control; pink remains the most experienced recovery unit, not automatically the D6 unit.

### Pixel 10 Pro XL (`mustang`, Tensor G5)

Current useful facts from LLP 0108 and LLP 0116:

- `mustang` accepts a transient source-built common/GKI `boot.img` and returns to stock Android.
- Real shared `expose-init` has run as PID 1 through a Pixel `init_boot` wrapper while the source-built common/GKI kernel is active.
- The runtime buildprop evidence channel proves Pixel stage0 facts after handoff.
- Early Pixel storage is blocked: before stock first-stage init, stage0 currently sees only virtual block devices. Loading the minimal UFS module dependency chain succeeds but still produces no real block parent.
- Pixel stock graphics are PowerVR-backed under Android; a maintainable Expose graphics path is separate from stock Android graphics.

Implication: Pixel remains a good hedge for display and boot-chain learning, but it cannot be the fastest D6 lane unless Tensor early-storage bring-up crosses its gate.

### Pixel 10a

Pixel 10a is a hedge only until the unit is in hand and its exact hardware identity is recorded. Treat any statement about its Tensor variant, panel reuse, or Path A probability as an assumption. It gets its own lane only after stock capture, functional restore proof, stage0 smoke, and early-storage visibility are proven.

## Strategy

Six operating rules drive the sprint.

**1. Route toward the fastest complete lane, not the most interesting lane.** Nothing currently leads because stage0, persistent boot, rollback, and early storage visibility are ahead. Pixel work continues only where it can overtake or teach a reusable fact. LLP 0117 (alternative reference candidates) defines the explicit pivot framework if every active lane hard-walls; reach for it deliberately when this plan's Done-When clause 2 fires, rather than improvising under deadline.

**2. Promote evidence/control to the same level as display and storage.** A no-handoff shell without a same-boot observation/control surface or an Expose-side persistent writer is not repeatable enough for D6. Clear/macOS has crossed the same-boot control gate; the remaining planning problem is carrying that evidence discipline into whichever unit actually wins display/input/rootfs.

**3. Answer display path first on every active lane.** Display is still the largest variance source. The build-machine/stock-artifact half of D1 starts immediately and does not wait for E1 hardening; only phone-side no-handoff display proof depends on the lead lane's evidence/control surface.

**4. Split storage into visibility, writable target, and rootfs.** Pixel has already shown why "format userdata" is not one step. Storage work must prove the device exists, then prove a safe writable target, then pivot/rootfs. On lanes where S0 is already passed, the non-destructive rootfs target decision starts immediately and runs in parallel with display/input work; only the destructive write and final readback wait for the shell.

**5. Drop everything not on the D6 path.** Refactors, general serial console polish, suspend, GPU acceleration, verified boot, telephony, modem, audio, camera, sensors, accessibility, OTA, and app platform work are out of scope for this sprint.

**6. Do not compose partial lanes into a fake D6.** If one lane reaches display/input while another reaches storage, choose the single lane with the shortest credible remaining path to all D6 requirements. Do not split the demo across devices or treat cross-lane facts as a completed system. If the remaining work estimate is ambiguous, prefer the lane with recovery and evidence/control already proven in the same boot mode needed for the demo.

## Pre-Sprint Actions

These are throughput and risk investments. Do them before the sprint consumes phone sessions.

### A. Build Throughput

1. **Provision a cloud kernel builder.** Kleaf/Bazel and repeated Android kernel builds are too slow on a single local machine. A 32-core / 64GB class machine is enough. Hetzner dedicated or equivalent value hosts are preferred; large hyperscaler instances are acceptable when setup speed matters more than cost.
2. **Enable ccache/sccache where the build systems allow it.** The goal is not perfect caching; it is avoiding full rebuilds for one-line config or init changes.
3. **Pin stock firmware locally.** Cache the current Nothing stock firmware for all units, the Pixel 10 Pro XL CP1A factory image, and any Pixel 10a factory image once the unit arrives. Do not OTA-update sprint devices.
4. **Pre-build path-decision artifacts.** For every active device, prepare the candidate display/storage kernels and ramdisks before the phone-side D1/D2 sessions.

### B. Phone Throughput

1. **Keep Nothing pink/silver/Clear distinct.** Each run must record unit, serial, active slot, stock restore image, probe image SHA-256, and host. All three units are currently experiment-capable per LLP 0107 (2026-04-28).
2. **Maintain LLP 0107's replacement-hardware policy.** 0107 already orders replacements when the fleet would otherwise drop below two simultaneously usable units; this plan inherits that policy rather than introducing a new one. Recovery is expected to cost hours, so replacement inventory keeps the sprint moving.
3. **Treat a second Pixel 10 Pro XL as optional, not critical.** It still helps parallel Pixel module experiments, but Pixel storage is currently blocked enough that buying more identical Pixel hardware is lower leverage than resolving the Tensor storage path.
4. **Bring Pixel 10a online only after stock capture and restore proof.** Do not spend sprint schedule on assumptions about a device not yet characterized or recoverable.
5. **Build a probe-automation harness.** It should queue image artifacts, run the `fastboot boot` or flash/restore cycle appropriate to the lane, capture evidence, and write a result directory. Human-attended sessions are for decisions and recovery, not repetitive probes. Size this before starting; if scope grows past a few days of build-machine work, spin it out into its own LLP rather than letting it grow inside this plan.
6. **Schedule the non-operator reproduction slot early.** Before the final demo doc freezes, identify who will reproduce it and reserve bench time with the same required host OS, cable, hub/keyboard, stock images, and recovery path. If the team cannot staff that slot, record the gap as a D6 blocker rather than silently downgrading the requirement.

### C. Same-Boot Evidence And Control

This is a precondition for a credible no-handoff demo.

Candidate channels:

1. **USB gadget control surface.** CDC ACM or HID from stage0. Current status: Clear/macOS has passed with ACM and HID command/ACK in the temporary `fastboot boot` M10 path; pink/Windows has not produced a host endpoint. This is enough to operate Clear temporary no-handoff runs, but it is not automatically compatible with installed `boot_a` no-handoff or the later USB-host keyboard phase.
2. **Expose-side storage marker or writer.** Once storage is visible, stage0 writes a marker and/or rootfs state that the next Expose boot can read. This is the most direct fit for D6 persistence and the cleanest way to keep evidence after the USB-C port switches into host mode for a keyboard.
3. **Bootloader-exit transcript.** Useful for loop-breaker proof, but not enough by itself for shell/demo internals.
4. **Post-handoff Android buildprop/logcat.** Useful for handoff probes, but not sufficient for no-stock-init D6.

Done when: the named lead unit+host+boot-mode route has at least one no-handoff run whose internal state can be observed or controlled without handing off to stock Android, and the plan records how that evidence/control path transitions when D4 uses the USB-C port for host keyboard input.

### D. Path B Preparation

1. **Inventory boot-chain module locations.** Inspect `vendor_kernel_boot`, `vendor_boot`, `vendor_dlkm`, `system_dlkm`, `init_boot` rc, `modules.load`, `modules.dep`, and `ueventd` inputs together. Do not assume display modules live in only one partition.
2. **Build dependency graphs before loading modules.** Random `insmod` order is a slow path.
3. **Treat stock tracing as a gated spike.** kprobes/ftrace/tracefs can accelerate reverse engineering only if the stock build exposes the needed privileges and tracepoints. It is not a guaranteed "capture every sysfs/ioctl/MMIO write" path.
4. **Keep LLP 0118 provenance boundaries.** Blob analysis may produce protocol notes and load orders; do not commit proprietary blobs, copied decompiler output, or tainted implementation details.

## Critical Path

The sprint runs multiple lanes, but the lead lane is the first one that can satisfy **display + input + persistent rootfs + evidence/control**. D1 has a build-machine classification half that starts immediately for all active lanes; it does not wait for E1. Phone-side no-handoff display proof uses whichever named unit+host+boot-mode route has the strongest evidence/control.

```text
NOTHING LEAD LANE
  [N0 complete: source-built kernel + Expose PID 1 + rollback]
        |                         \
  [D1a.N: stock-artifact display]  [S1a.N: rootfs target decision, no destructive write]
        |                         /
  [E1.N: no-handoff evidence/control on a named unit+host+boot-mode route]
        |
  [D1b.N: phone-side display path decision] --> if Path R, route operator time to Pixel/10a
        |
  [D3.N: display up]            --> if Path B walls within budget, demote to opportunistic
        |
  [D4.N: USB host/HID keyboard + evidence transition]
        |
  [S1b.N: writable persistent rootfs proof]
        |
  [D6: On-Device Shell demo]

PIXEL 10 PRO XL HEDGE
  [P0 complete: source common/GKI + init_boot PID 1]
        |
  [S0.P: Tensor real storage visibility] --> if blocked, opportunistic only
        |
  [D1.P/D3.P/D4.P/S1a.P/S1b.P] --> can overtake only after S0.P clears

PIXEL 10a HEDGE
  [A0: stock capture + hardware identity + restore proof + stage0 smoke + inventory]
        |
  [S0.A + D1.A] --> promote only if restore is proven and it beats active lanes
```

Tracks do not wait on one another. A blocked lane is demoted to opportunistic when its next gate is not on the fastest path to D6 — this applies to Nothing as much as to Pixel. Nothing leads on current evidence, not on a guarantee that its remaining gates will not wall.

## Milestones

Milestone prefixes are local work labels, not a formal taxonomy. `N*` is Nothing baseline work, `P*` is Pixel 10 Pro XL baseline work, `A*` is Pixel 10a admission work, `E*` is evidence/control work, `S*` is storage work, and `D*` is demo-facing display/input/substrate work plus the final named D6 target.

### N0. Nothing Source-Kernel Stage0 Baseline (Complete)

Goal: prove that Nothing can run Expose-controlled PID 1 under a source-built kernel and recover to stock.

Status: complete per LLP 0114. Persistent `boot_a` handoff and no-handoff bootloader-exit runs exist on the Nothing fleet, including pink and silver handoff rollback and pink/Clear no-handoff loop-breaker runs.

Carry forward:

1. Keep using pink as the default recovery-heavy experiment unit by accumulated recovery state.
2. Use Clear/macOS/temporary-`fastboot boot` as the default same-boot control route until another unit+host+boot-mode route matches its ACM/HID evidence.
3. Keep silver and Clear available as parallel experiment units.
4. Preserve write-set evidence for every persistent boot-chain write.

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

1. Capture stock Android, bootloader, partition, display, and input facts before unlocking where stock access allows it.
2. Record exact device codename, SoC/board platform, stock build, slots, factory image, and recovery path.
3. Unlock the bootloader, record the userdata wipe boundary, slot-health changes, and post-unlock bootloader facts, then re-capture the minimal Android baseline needed for probes.
4. Prove the recovery path on the actual unit from an unlocked/research posture, either through Android Flash Tool or the local factory-image restore flow. If this cannot be proven, Pixel 10a remains planning-only.
5. Run the smallest Pixel stage0 smoke using the proven Pixel `init_boot` wrapper approach, adjusted only as needed for the actual device.
6. Inventory candidate display modules and storage parents from stock artifacts. This is inventory only - the full S0.A and D1.A gates run only if the lane is admitted.

Done when: stock baseline + hardware identity + bootloader unlock + proven restore + stage0 smoke + module/storage inventory exist, or the lane is parked with reasoning.

### E1. No-Handoff Evidence/Control Surface (Lead Lane)

Goal: make no-stock-init sessions observable and/or controllable while they are still running.

Current status: Clear/macOS has passed E1 with ACM and HID command/ACK control in the temporary `fastboot boot` M10 path. Pink/Windows has passed survivable installed-`boot_a` no-handoff execution but has not produced a usable same-boot host endpoint. E1 is therefore a named **unit + host + boot mode** route, not a generic "Nothing is solved" property.

Tasks:

1. Treat Clear/macOS/temporary-`fastboot boot` as the current passing route for no-handoff control. Replicate on pink/Windows or installed `boot_a` only if the D6 lane needs that unit, host, or boot mode.
2. Do not blend temporary E1 control with installed-`boot_a` no-handoff evidence unless the D6 recipe explicitly chooses the temporary boot mode. If the demo installs to `boot_a`, rerun E1 in that installed mode or add the Expose-side persistent writer before claiming D6.
3. Harden the winning channel only to the minimum needed for repeated D6 probe work: unambiguous command framing, a structured `status` response, host-side success semantics for command-induced disconnects, and a reproducible result directory. Broader USB protocol/tooling polish is post-D6.
4. Decide the D4 evidence transition before claiming D6:
   - keep USB gadget control as the setup/control surface, then switch USB-C to host mode and rely on visible shell + persistent rootfs readback for the demo proof;
   - or add an Expose-side persistent writer that remains valid after USB role switch;
   - or prove a dock/dual-channel topology that supports both control and keyboard input.
5. If the eventual display winner is not the E1-winning route, re-run E1 on that unit+host+boot-mode route or add the persistent writer before D6.
6. Update the lead lane's runner so a no-handoff run emits machine-readable status.

Done when: a named unit+host+boot-mode route can prove no-handoff internal state without relying on post-handoff Android log retention, and the D6 recipe names the evidence path that survives or replaces USB gadget control during the keyboard phase.

### D1. Display Path Decision (All Active Lanes)

Goal: classify each active device's display path.

Decision categories:

- **Path A: in-tree display path.** Kernel configs plus in-tree drivers are enough to expose either a usable fbcon/VT console or a display surface that Expose can drive with a tiny terminal renderer. This is the lucky case.
- **Path B: vendor module path.** Display requires stock modules, firmware, init ordering, or userspace-provided setup. This is the expected case on current flagships.
- **Path C: bootloader framebuffer path.** No DRM path is immediately viable, but a simplefb/simpledrm-style handoff framebuffer may be usable for a text demo.
- **Path R: reject/park.** No credible display route inside the time budget.

**Pixel naming-clash warning.** D1's Path A/B/C/R categories are about *display-driver locality* on the active SoC. LLP 0124 §8 separately defines four PowerVR *graphics-stack architecture* options also labelled A/B/C/D (open Linux PowerVR, proprietary blob under shims, Android substrate reuse, software fallback). The two namespaces collide on Pixel. Before D1.P emits a verdict, `docs/pixel-display-path-decision.md` must explicitly map the chosen 0120 D1 path against the relevant 0124 stack option and call out which namespace each label refers to. D1.N (Nothing/Adreno) does not need this mapping because Adreno is in-tree on mainline.

Build-machine tasks (D1a, starts immediately):

1. Identify panel, display controller, bridge, touch, and GPU/display module names from stock artifacts and device tree.
   - **Nothing baseline (D1a.N):** start from LLP 0122. It already captures panel `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`, FocalTech SPI touch (`fts_ts`), Adreno GPU (Turnip-class), Qualcomm SDE/MSM DRM initialization, successful DSI PHY/controller probes, and the split boot-chain partition layout (`boot`, `init_boot`, `vendor_boot`, `dtbo`, `super`). Extend this inventory with module locations and `modules.dep` chains; do not restart from raw stock artifacts.
   - **Pixel baseline (D1a.P):** start from LLP 0108 stock observations and LLP 0124's PowerVR graphics-stack analysis. 0108 captures display geometry and input devices but does not yet inventory panel name, display controller, bridge, or module locations - producing that Pixel inventory is D1a.P's first deliverable, not an assumed starting point.
2. Inspect `vendor_kernel_boot`, `vendor_boot`, `vendor_dlkm`, `system_dlkm`, module lists, `modules.dep`, first-stage rc, and uevent rules.
3. Build candidate kernels with the relevant console configs: `CONFIG_DRM_FBDEV_EMULATION=y`, `CONFIG_FRAMEBUFFER_CONSOLE=y`, `CONFIG_VT=y`, `CONFIG_VT_CONSOLE=y`, and lane-specific panel/display options.
4. Prepare a module load order for Path B before the phone session starts.
5. Classify the console substrate separately from the display substrate: fbcon+VT, DRM fbdev emulation without VT, simpledrm/simplefb, or raw framebuffer/DRM surface that needs a tiny Expose terminal renderer. D3 cannot assume `/dev/tty1` exists just because pixels are available.

Phone-side tasks (D1b, after the lane has a usable evidence/control route):

6. Boot into the lead no-handoff/evidence mode.
7. Capture `/sys/class/drm`, `/sys/class/graphics`, `/dev/fb0`, `/dev/dri`, `/dev/tty0`/`/dev/tty1` if present, kernel messages if available, module load results, and physical screen state.
8. For Path C, run a 2-3 day bounded simplefb/simpledrm spike only if bootloader framebuffer facts are concrete enough to test.

Done when: each active lane has `docs/<device>-display-path-decision.md` with the path, console substrate, evidence, next action, and time budget. The document must distinguish stock-artifact inference from no-handoff phone evidence.

### S0. Early Storage Visibility (Per Lane)

Goal: prove the kernel/stage0 can see real persistent block storage before stock Android runs.

Nothing status: likely passed for the current stage0 purposes. Stage0 sees `/dev/block/by-name`, can mount metadata read-only, and can run bounded storage/control probes. It still needs a writable-rootfs target decision.

Pixel 10 Pro XL status: blocked. Current evidence shows only virtual block devices before stock first-stage init, even after loading the minimal UFS module dependency chain.

Pixel S0.P tasks:

1. Inventory stock `vendor_boot` and `vendor_kernel_boot` storage setup, including bootconfig, first-stage rc, ueventd, module lists, and device-tree dependencies.
2. Inspect UFS platform-device and driver-bind state: whether `/sys/bus/platform/devices/3c400000.ufs` exists, whether a driver is registered and bound, and whether kmsg reports probe deferral or missing resources.
3. Test the smallest additional dependency or init-trigger needed to make a real block parent appear.
4. Do not start Pixel writable-rootfs work until real storage visibility is proven in no-handoff or equivalent stage0.
5. Stop-loss gate. The platform-device/driver-bind diagnostic in step 2 has not yet been run; it is a gate, not a foregone conclusion. After running it, evaluate three possible outcomes:
   - **Concrete next trigger surfaces** (probe deferral, missing module dependency, missing ueventd rule, missing vendor-ramdisk dependency, missing bootconfig flag, or unbound driver with a named cause): Pixel S0.P continues with that trigger as its target.
   - **No next trigger and no probe-deferral signal** after a bounded follow-up: park Pixel for D6 until Nothing hard-walls on display/input/rootfs or a new Pixel hardware variant clears A0 with better storage evidence.
   - **Ambiguous result** (driver-bind state captured but signal unclear): time-box one additional probe, then park if still ambiguous.
   Document the outcome and the gate decision in `docs/pixel-s0p-platform-device-diagnostic.md` either way, so the parking decision is auditable.

Done when: the lane sees real block storage and stable partition identities before stock init.

### D2. Common No-Handoff Shell Substrate

Goal: create the userspace shape that D3/D4/S1 will run on.

Reuse what stage0 already has. The current codebase carries enough primitives - bounded no-handoff dwell, bootloader-exit, durable evidence flags, data markers, explicit `/dev`, storage/control probes, USB control probes, and payload support - to package a D6 substrate without inventing a new long-lived no-handoff mode. If experience inside this milestone shows a new mode is actually required, raise it as a separate Decision LLP rather than adding it as a sprint side-effect.

Tasks:

1. Build a static BusyBox or equivalent minimal shell payload for AArch64.
2. Mount `/proc`, `/sys`, `/dev`, `/dev/pts`, and `/tmp` in a no-handoff session.
3. Spawn a shell on the active console once display exists, or wire the shell to a tiny terminal renderer if the lane has pixels but no usable VT/fbcon path.
4. Keep a bootloader-exit or other recovery escape for persistent no-handoff images until D6 is stable.
5. Share the source where that remains clean, but allow a sprint-internal lane fork when a change is only meaningful for one SoC/boot mode or when a second device-specific conditional would obscure the default path. The current file name is Nothing-specific, but the policy is still "clear lane fork over misleading shared conditionals."

Done when: the lead lane can boot no-handoff, set up the substrate, expose status through E1, and either remain alive for the demo or exit to a documented recovery surface.

### D3. Display Up (Per Lane)

Goal: show text on the phone's own display.

Path-specific work:

- **Path A:** enable console configs and in-tree panel/display drivers; if VT/fbcon works, start `getty` or `setsid sh </dev/tty1 >/dev/tty1 2>&1`; if only a raw display surface works, use a tiny terminal renderer rather than pretending a kernel console exists.
- **Path B:** load the minimum stock module set in dependency order; satisfy firmware, regulator, bridge, panel, and display-controller ordering; attach fbcon once `/dev/fb0` plus VT exists, or feed the shell through a tiny terminal renderer on the first stable framebuffer/DRM surface.
- **Path C:** configure simplefb/simpledrm from a bootloader-initialized framebuffer. Kill the spike after 2-3 days if no text appears.

Routing rule: if one lane reaches Path A/C while another is stuck in Path B, concentrate operator time on the faster lane.

Stop-loss: the display decision doc must carry a per-lane Path B budget before phone work starts. If a Path B attempt cannot name the next module/order/firmware dependency after the budgeted probes, demote that lane to opportunistic and route operator time elsewhere.

Done when: a shell prompt or equivalent text is visible on the device display under Expose-owned PID 1.

### D4. USB Host + HID Keyboard

Goal: a physical USB-C keyboard types into the on-screen shell.

This is deliberately separate from E1. E1's best current path is USB gadget control, where the phone is a USB device. D4 needs the phone to act as a USB host for a physical keyboard unless a specific dock or dual-channel topology proves otherwise. The D6 recipe must make this role transition explicit rather than assuming both can happen at the same time on one port.

Tasks:

1. Choose and document the physical topology: direct keyboard, powered USB-C hub, dock, or another explicit arrangement.
2. Prove the device can switch USB-C role to host in no-handoff mode.
3. Record the required Type-C/PD, VBUS, mux, regulator, DWC3/xHCI, and role-switch modules or sysfs writes.
4. Verify `CONFIG_USB_HID=y`, `CONFIG_HID_GENERIC=y`, `CONFIG_INPUT_EVDEV=y`, and keyboard input support.
5. Confirm the active VT or Expose terminal renderer receives HID keyboard input. If not, add a tiny evdev-to-shell bridge.
6. If switching from E1 USB gadget control to host keyboard disconnects the evidence channel, record a structured E1 status immediately before the switch and then require an on-screen self-proof after the switch: kernel build ID, PID 1 identity, no stock `/init` handoff, mounted rootfs target, and persisted marker readback. If that is not good enough for repeatability, add the Expose-side writer before D6.
7. Allow a powered USB-C hub as a demo dependency if VBUS sourcing is the blocker, but document it explicitly.
8. Stop-loss: if USB-host role work cannot identify a named missing VBUS/controller/role-switch/module dependency after the planned diagnostics, park D4 on that lane rather than turning it into an open-ended USB subsystem bring-up.

Done when: keyboard input produces characters in the on-screen shell and the post-role-switch self-proof is visible or persisted through the chosen D6 evidence path.

### S1. Writable Persistent Rootfs

Goal: files written from the on-screen shell survive reboot and physical power cycle.

S1 has two halves:

- **S1a: rootfs target decision.** Starts as soon as S0 passes on a lane and runs in parallel with D1/D3/D4. No destructive write happens in S1a.
- **S1b: destructive write and persistence proof.** Waits for the chosen lane's shell/display/input path, then proves persistence from the Expose shell.

Prerequisites:

- S0 must be passed on the chosen lane before S1a.
- D3/D4 must be far enough along to verify persistence from the Expose shell before S1b is claimed complete.
- LLP 0112 applies to reversible probe-bundle shape only. S1 persistent writes are governed by LLP 0107's persistent-write evidence discipline plus the S1 rootfs target decision record below.

S1a tasks:

1. Write `docs/<device>-rootfs-target-decision.md` before the first destructive write. It must record partition identity, slot behavior, wipe cost, recovery path, whether stock Android `userdata` is intentionally sacrificed or preserved, FBE/metadata interactions, dm-verity/AVB implications, and the exact rollback/reset procedure.
2. For Nothing, the decision record must map the exact recovery target through LLP 0113's known ambiguity: service-tool `Slot A`/`Slot B` labels, Android `_a`/`_b` partition names, and UFS boot LUN selection are not fully understood. Before formatting `userdata` or any other target, record how that exact target is recovered, not just a generic "use the service tool" path.
3. Choose the storage target deliberately. `userdata` is the likely target, but it is not approved until the rootfs target decision exists.
4. Stop-loss: if the exact target/recovery mapping cannot be made concrete for a lane, do not destructively write that lane. Either pick a different storage target, route to another lane, or record a lower-scope partial demo.

S1b tasks:

5. Serialize the first destructive write per device family. One unit goes first; recovery is verified before replicating.
6. Create an ext4 or similarly boring rootfs.
7. Boot into it with `switch_root`/`pivot_root` or a simpler bind/chroot approach if that gets D6 faster without lying about persistence.
8. Persist BusyBox, init scripts, and a marker file.
9. Reboot and power cycle. If the boot image is host-supplied, re-enter the documented Expose boot path after the power cycle before checking the marker.
10. Verify the marker from the Expose shell, not only from stock Android.

Nothing-specific note: writable-target selection is the unknown, not storage visibility (see N0 carry-forward).

Pixel-specific note: Pixel S1 is gated on S0.P; do not start Pixel S1 work until S0.P clears.

Done when: writing a file from the on-screen shell, rebooting, power-cycling, re-entering the documented Expose boot path if needed, and reading it back from the Expose shell succeeds.

### D6. On-Device Shell Demo

Goal: one repeatable, witnessable demo on one device.

Tasks:

1. Freeze the winning lane's artifacts: source ref, kernel config, module list, boot image, rootfs image/partition recipe, and recovery image.
2. Write `docs/d6-on-device-shell-demo.md` with exact steps from stock/recovery baseline to demo and back, including host OS, cable, hub/keyboard, boot mode (`fastboot boot` vs installed `boot_a`), active slot, stock restore image, cloud builder/source inputs, and recovery route.
3. Record the final E1/D4 evidence transition: same-boot gadget setup, Expose-side writer, dual-channel topology, or the explicit reason visible shell + persistent readback is sufficient for this demo.
4. Capture a video showing boot trigger, Expose PID 1/no-stock-init state, kernel build ID, visible display text, keyboard input, mounted rootfs target, persistence write, reboot/power-cycle, re-entry through the documented Expose boot path, and persisted readback.
5. Have someone other than the operator reproduce the demo from the doc under the documented environment contract.
6. Record the status of every non-winning lane: Dn reached, current blocker, and whether it remains active.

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

Default routing: spend the majority of D6 operator time here until a hard display/input/rootfs wall appears.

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

Default routing: continue build-machine and tightly bounded hardware probes for S0.P and D1.P. Demote to opportunistic if the platform-device/driver-bind diagnostic does not reveal a concrete next storage trigger.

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

**R1 - Display Path B consumes the sprint.** Vendor display modules may require firmware, userspace setup, KMI alignment, or undocumented init ordering. *Mitigation:* classify every lane early; require each display decision doc to name a Path B budget and next dependency before phone work; route to the first Path A/C or fastest Path B lane. If the budget expires without a named next dependency, demote the lane to opportunistic.

**R2 - Pixel storage remains blocked.** Tensor stage0 currently has no real block parents even after the minimal UFS module chain loads. *Mitigation:* treat S0.P as a gate with stop-loss. No Pixel writable-rootfs work starts until S0.P clears; if the platform-device/driver-bind diagnostic does not expose a specific next trigger, park Pixel for D6 unless Nothing hard-walls.

**R3 - Evidence/control is unit-specific, boot-mode-specific, or incompatible with the keyboard phase.** Clear/macOS has same-boot control in the temporary `fastboot boot` M10 path, but pink/Windows does not, installed `boot_a` has not proven the same host endpoint, and USB gadget control conflicts with USB-host keyboard input on a single-port phone. *Mitigation:* E1 records a named unit+host+boot-mode route; D4 must record the transition to keyboard mode and either use S1 persistent readback, an Expose-side writer, or a proven dual-channel topology.

**R4 - USB host/HID takes longer than expected.** Type-C role, VBUS, controller modules, and HID input may require stock init side effects. The surface is partially mapped, not unknown: LLP 0114 has identified the Qualcomm USB role-switch sysfs paths (`/sys/class/usb_role/a600000.ssusb-role-switch/role`, `/sys/class/usb_role/a600000.dwc3-role-switch/role`) and observed `udc=1` after EUD-preload modules load on Nothing, so D4 starts with named entry points rather than a blank canvas. *Mitigation:* run USB host diagnostics before D3 finishes; reuse the 0114 sysfs probes rather than rediscovering them; choose the physical topology explicitly; allow a powered hub; use an evdev bridge if VT routing fails.

**R5 - Persistent storage write damages recovery.** Formatting or writing the wrong partition can make recovery slower, destroy useful baselines, or leave stock Android unrecoverable without an avoidable wipe. On Nothing, LLP 0113 shows the service-tool slot labels, `_a`/`_b` partition names, and UFS boot LUN selection are not fully mapped. *Mitigation:* require a rootfs target decision record with exact target/recovery mapping before the first destructive write, serialize first writes, preserve stock images, and verify rollback before replication.

**R6 - A Nothing unit bricks.** Recovery costs hours to days. *Mitigation:* keep at least two usable Nothing units or order replacements; do not perform a new persistent operation on multiple units in parallel.

**R7 - Operator throughput binds.** Phone sessions still serialize on one human even with cloud builds. *Mitigation:* automate routine probes, batch attended sessions, and demote slow lanes quickly.

**R8 - Shared `expose-init.c` becomes misleading.** Device-specific behavior may accumulate until a shared file obscures real constraints. *Mitigation:* allow a sprint-internal fork when a change is only meaningful for one SoC/boot mode or when a second device-specific conditional would obscure the default path; reconcile after D6 under a separate LLP.

**R9 - KMI/module mismatch blocks Path B.** Vendor modules may load but fail to bind, or signature/protected-export policy may reject dependencies. *Mitigation:* match stock KMI where possible; record module signatures and protected-export policy; use diagnostic relaxations only when explicitly labeled.

**R10 - Stock tracing is unavailable.** User builds may not allow the desired kprobe/ftrace visibility. *Mitigation:* make tracing a bounded spike, not a dependency. Fall back to static module/dependency analysis and black-box probes.

**R11 - Scope creep after display works.** Networking, including SSH-style evidence channels over USB or Wi-Fi, touch, graphics acceleration, and audio will be tempting. *Mitigation:* D6 ends at text display, USB keyboard, and persistence. Evidence-channel networking is also out of scope unless a later LLP explicitly replaces the D6 evidence plan.

**R12 - Firmware updates invalidate assumptions.** Google or Nothing may ship updates mid-sprint. *Mitigation:* pin firmware and do not OTA-update sprint devices.

**R13 - Demo contract drifts.** "Cold start", "persistent", and "boot from our code" can be interpreted loosely. *Mitigation:* D6 doc must state whether the boot image is `fastboot boot` or temporarily flashed, what persists, how the post-power-cycle Expose boot path is re-entered, and what recovery resets.

**R14 - Path B provenance boundaries get blurred.** Vendor module/blob analysis can accidentally create tainted implementation artifacts or copied proprietary material. *Mitigation:* apply LLP 0118 during D1/Path B work; keep blobs and copied decompiler output out of the repo; record only clean module inventories, load orders, protocol notes, and independently written code.

**R15 - Persistent-write evidence improvised under pressure.** LLP 0112 is scoped to reversible probes; S1's destructive partition writes need their own auditable record. Improvising one mid-write loses the audit trail that 0112 was designed to produce. *Mitigation:* govern S1 writes through LLP 0107's persistent-write evidence discipline and `docs/<device>-rootfs-target-decision.md`, reusing 0112's self-contained bundle shape where helpful without pretending 0112 already covers persistent flash incidents.

**R16 - Inventory baselines (0108, 0122) decay during the sprint.** The longer the sprint runs, the more likely the stock-artifact inventory drifts from what the candidate kernels actually need. *Mitigation:* freeze stock firmware locally (already in pre-sprint A.3), tie each D1/S0/D3/S1 artifact to a recorded inventory snapshot, and re-validate inventory only when a kernel/module probe contradicts it.

## Coordination With Other LLPs

### Active sources of truth

- **LLP 0114 (Nothing temporary/persistent boot probe plan):** current source of truth for Nothing stage0 evidence (PID 1, persistent boot variants, ACM/HID same-boot control in the temporary M10 path, sysfs probes including USB role-switch paths and the absent `/sys/class/graphics`). This plan consumes its results and moves the next work to display/input/rootfs rather than extending 0114's boot ladder.
- **LLP 0116 (Pixel stage0 portability):** current source of truth for Pixel PID 1, the proven `init_boot` wrapper entrypoint, runtime buildprop evidence, and the Tensor early-storage blocker. This plan should not reopen the built-in-initramfs path unless 0116 does first.
- **LLP 0107 (Nothing fleet):** governs unit identity, fleet posture, replacement-hardware policy, and persistent-write evidence discipline. This plan inherits 0107's policy rather than redefining it.
- **LLP 0122 (Nothing 4a Pro initial stock findings):** D1a.N's display/touch/GPU/partition-layout inventory baseline. Extend rather than restart.

### Inputs and dependencies

- **LLP 0108 (Pixel 10 Pro XL initial stock findings):** Pixel-side display/input/storage observations. D1a.P consults this; missing panel/controller/module inventory is D1a.P's first deliverable.
- **LLP 0109 (Nothing Phone Windows read-only validation):** validates the `25111Pro` programmer that 0113's pink recovery relies on. Precondition for confident persistent-write work.
- **LLP 0111 (Nothing Phone phase0 script and artifact audit):** documents the canonical stock-kernel runner and probe-image discriminators. E1 hardening and D2 substrate work should reuse 0111's runner contract rather than reinventing it.
- **LLP 0112 (Nothing evidence bundle):** applies to *reversible* probe records as written. S1 should reuse its self-contained bundle shape where helpful, but persistent/destructive writes are governed by LLP 0107 discipline plus `docs/<device>-rootfs-target-decision.md`; 0112 explicitly does not define persistent flash incidents.
- **LLP 0113 (Pink recovery field guide):** recovery path for pink and the operational model for Nothing EDL discipline.
- **LLP 0118 (AI-assisted vendor blob RE):** applies to Path B module/blob analysis and provenance boundaries. Note: 0118 does not yet supply a Nothing or Pixel module-map; D1a.N/D1a.P will produce the inventory inside 0118's provenance rules.
- **LLP 0124 (Pixel graphics stack paths):** owns the Pixel/PowerVR display path question. This plan does not pre-commit Pixel D3.P to any of 0124's options; it requires that D1.P consult 0124 and that `docs/pixel-display-path-decision.md` resolve the A/B/C/D vs A/B/C/R naming clash explicitly (see D1).

### Posture references

- **LLP 0091 (hardware reality):** keeps Pixel/Tensor in research posture unless it clears explicit gates. Last revised 2026-04-10; the S0.P storage blocker observed in 0116 aligns with this posture and does not change it.
- **LLP 0104 (reference phone exit criteria):** unaffected. D6 is intentionally narrower than Bar A: it includes display and keyboard but not GPU/compositor or touch, and it omits all of Bar B. "Below" the bar is colloquial; technically D6 is orthogonal-and-narrower, not a strict subset.
- **LLP 0117 (alternative reference candidates):** the explicit pivot framework if every active lane hard-walls. See Strategy rule 1; reach for it deliberately when Done-When clause 2 fires.
- **LLP 0105 (Pixel 10 Pro XL parallel bring-up):** original Pixel bring-up framing; superseded in execution by 0116's portability workstream.

### Superseded or pending supersession

- **LLP 0110 (Nothing two-week bring-up plan):** predecessor sprint plan, scope substantially absorbed by this plan. 0110 should be marked `Superseded by LLP 0120` as a follow-up; until that lands, treat this plan as the operating sprint plan.
- **LLP 0123 (Nothing silver-unit safe bring-up):** superseded historical checklist. Current silver/Clear experiment posture is governed by LLP 0107 and execution evidence in LLP 0114.

## Estimates

These estimates start from the 2026-04-29 UTC evidence baseline. They are not anchored to historical sprint velocity from N0 or P0; treat them as bounds, not predictions, and re-estimate after D1a classifies the active display paths and the winning unit's E1/D4 transition is known. The percentages are planning priors for resourcing, not forecasts.

- **Lucky Nothing case (~15%):** display has a simple console path or a tractable vendor-module path; storage target is straightforward; Clear/macOS-style control remains usable for setup, and USB host works with a powered hub if needed. First D6 in **3-6 weeks**.
- **Likely case (~50%):** Nothing display is Path B, USB host needs real role work, the E1-to-D4 evidence transition needs an Expose-side writer, and rootfs write discipline costs time. First D6 in **6-12 weeks**.
- **Pixel-overturn case (~10%):** Pixel 10a or Pixel 10 Pro XL unexpectedly clears storage and display faster than Nothing. First D6 in **5-10 weeks** after the relevant S0/D1 gates pass.
- **Bad case (~25%):** all active lanes hit display Path B walls or no-handoff input/storage walls. First D6 in **2-4 months**, or descope to a documented lower-scope demo.

The hedge's value is no longer "maybe any device is Path A" in the abstract. Its value is that Nothing leads on storage/boot today, while Pixel may still surprise on display or future hardware variants. Route by evidence, not device preference.

## What This Plan Drops

For the duration of the sprint, do not work on:

- the LLP 0116 refactor gate
- broad shared-stage0 cleanup beyond what the winning lane needs
- polished general USB serial as a product deliverable; sprint-internal ACM/HID control remains in scope for E1
- GPU acceleration or compositor work
- touch input
- Wi-Fi or networking, including SSH-style evidence channels
- suspend/wake/power management
- verified boot, AVB integration, or dm-verity
- telephony, modem, audio, camera, sensors, accessibility
- OTA or self-update infrastructure
- polish on non-critical failed-probe evidence bundles; still record the bare result, input artifact, and cause-of-failure note when known

## Deliverables

The sprint produces:

1. A working D6 On-Device Shell demo on at least one device.
2. `docs/d6-on-device-shell-demo.md` with exact reproduction and recovery steps.
3. A demo video.
4. A sprint writeup covering the PID 1 progression, the multi-device routing decisions, the display/storage path chosen, and what was learned.
5. Path notes for the non-winning lanes, especially any Path B display or Tensor storage findings.

## Done When

The plan ends when one of the following is recorded:

1. **D6 achieved.** One device reaches D6. The repo has `docs/d6-on-device-shell-demo.md`, a video, build/recovery artifacts, and a short status for every other lane.
2. **All lanes hit hard walls.** Every active device is blocked on display, no-handoff evidence/control, USB input, or persistent storage. The repo records the evidence and the next plan, likely a lower-scope demo or LLP 0117 device pivot.
3. **Partial demo recorded and intentionally descoped.** A lane reaches a meaningful subset such as display+keyboard without safe persistence, or persistence without display/input, and the repo records the exact achieved level, missing D6 requirement, evidence, and a follow-up plan. This is not D6; it is an explicit lower-scope outcome.
4. **Plan superseded.** A later LLP narrows the target, changes the primary device, or replaces the sprint. This LLP is then marked `Superseded` or `Tombstoned` per LLP 0000.

## Open Questions

1. Clear/macOS/temporary `fastboot boot` currently wins same-boot control, while pink has the deepest recovery history. What display/input/rootfs evidence would justify making pink, silver, or Clear the final D6 unit, and in which boot mode?
2. What exact D6 evidence transition will win: USB gadget setup followed by keyboard-mode visible/persistent proof, Expose-side storage writer, or a proven dual-channel dock/topology?
3. Does the Nothing display path require vendor modules, and if so which partition and load order own them?
4. Can Nothing source-built stage0 switch USB-C into host mode without stock init/userspace side effects?
5. What writable partition/rootfs shape gives Nothing persistence with the least recovery risk?
6. What missing Tensor storage dependency prevents real UFS block parents from appearing before stock first-stage init?
7. Does Pixel 10a have materially different storage/display behavior from Pixel 10 Pro XL?
8. If only Pixel reaches display first but Nothing reaches storage first, which single lane has the shortest credible remaining path under Strategy rule 6?
9. When D6 succeeds, should the next LLP continue toward Bar A on the same device or pivot immediately to reference-phone-critical subsystems?
10. When the Pixel platform-device/driver-bind diagnostic runs, will it surface a probe-deferral signal, an unbound driver with a named cause, or no signal at all? The S0.P stop-loss decision branches on this answer.
11. Does LLP 0108's existing Pixel inventory already cover panel/controller/bridge/module locations, or is producing that inventory a non-trivial D1a.P deliverable that shifts the Pixel timeline?
12. If 0114's `/sys/class/graphics` empty observation reflects pre-module state rather than a hard kernel limitation, what minimum module load is required before D1b can fairly classify Nothing as Path A vs Path B?
