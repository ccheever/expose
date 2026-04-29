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
- **Pixel is now a display-substrate co-lead candidate, but not a full D6 co-lead.** LLP 0116 records real `expose-init` PID 1 through the Pixel `init_boot` wrapper lane while a source-built common/GKI kernel is active. S0.P is passed: `3c400000.ufs` binds to `google-ufshcd`, real block devices appear, and `/dev/block/by-name` is stable before stock first-stage init after the documented Tensor module closure. The aggressive handoff-marker display series cleared the ICC/DC/DPU/DA9188/SLG/BMEA supplier chain, produced `/sys/class/drm/card0` and `/dev/dri/card0`, identified the primary KMS tuple `497:31:252:1344x2992:XR24`, and returned success from an atomic nonblocking target commit. Pixel still lags the Nothing lead lane on no-handoff evidence/control and physical visibility: no-handoff visible/ACM attempts were recoverable but retained no internal result and did not produce a useful ACM endpoint.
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
- Early Pixel storage is passed in the `init_boot` wrapper lane: after the documented Tensor UFS closure, `3c400000.ufs` binds to `google-ufshcd`, real block devices appear, and `/dev/block/by-name` is stable before stock first-stage init.
- The first Pixel D1b no-handoff/pre-keyboard phone run eventually returned to fastboot and was restored to stock Android, but did not retain usable display inventory or same-boot control evidence.
- The Pixel D1b handoff-marker display series now produces `/sys/class/drm/card0`, `/dev/dri/card0`, bound `vs-drm`, bound `dsi2host`, and the active `panel-gs-bmea` / `google_gs-mtea` panel before stock init.
- The Pixel KMS payload inventory selected connector `497`, encoder `468`, CRTC `31`, primary plane `252`, mode `1344x2992`, and format `XR24`; the targeted payload returned `target-atomic-child-nonblock` success with `errno=0`.
- Pixel no-handoff visible and ACM attempts using the proven tuple returned to fastboot and restored stock, but retained no `/data/local/tmp`, `/debug_ramdisk`, pmsg/pstore/logcat, or ACM evidence. A 600-second fastboot-return window is now the right default for this class of Pixel no-handoff probe.
- Pixel stock graphics are PowerVR-backed under Android; a maintainable Expose graphics path is separate from stock Android graphics.

Implication: Pixel is no longer blocked on early storage or on the primary DRM/KMS software path in the handoff-marker lane. It should be treated as a display-substrate co-lead candidate. It should not be treated as a complete D6 co-lead until either an attended no-handoff visible-hold run proves the panel, or a new no-handoff evidence/control channel proves the same state without handing off to stock Android.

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

Operational update, 2026-04-29 UTC: heavy builds for LLP 0120 should run on the Hetzner builders. The local `build-machine` remains a phone-side `fastboot`/`adb` and evidence-capture host, not the default compilation target. Nothing artifacts should prefer Builder 3 (`expose-builder-nothing`, currently reachable by pinned public-IP SSH until aliases/Tailscale are finished); phone runs still copy the resulting boot image back to the host physically attached to the device.

### B. Phone Throughput

1. **Keep Nothing pink/silver/Clear distinct.** Each run must record unit, serial, active slot, stock restore image, probe image SHA-256, and host. All three units are currently experiment-capable per LLP 0107 (2026-04-28).
2. **Maintain LLP 0107's replacement-hardware policy.** 0107 already orders replacements when the fleet would otherwise drop below two simultaneously usable units; this plan inherits that policy rather than introducing a new one. Recovery is expected to cost hours, so replacement inventory keeps the sprint moving.
3. **Treat a second Pixel 10 Pro XL as optional, not critical.** It still helps parallel Pixel module experiments, but the current Pixel blocker for D6 is display bind/probe completion, not a lack of identical hardware.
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

#### Pink/Windows Recovery And Installed-Mode Bench

Pink's D6 role is now deliberately narrower than "make Windows same-boot control work." Use the pink Windows bench for recovery readiness and installed-mode validation:

1. Keep the `NothingFlashTool` / `25111Pro` EDL path warm by preserving tool hashes, driver/USB evidence, readback/log directories, and the known stock `boot_a` / `init_boot_a` restore images.
2. Use `scripts/capture-nothing-phone-pink-windows-bench-state.ps1` for passive bench captures before risky Windows sessions and after service-tool or driver changes.
3. Prefer `scripts/run-nothing-phone-pink-windows-bench-session.ps1` for full sessions. It runs passive pre/post captures, invokes installed `boot_a` validation only with `-RunInstalledBootDrill`, and exports no-drill evidence unless that drill actually ran.
4. Use `scripts/run-nothing-phone-persistent-boot-a-handoff-drill.ps1` directly only for narrow installed `boot_a` flash/restore validation when a prepared probe image and stock restore image are already staged.
5. Use `scripts/export-nothing-phone-pink-windows-bench-evidence.ps1` when the Windows host and review host are not the same filesystem. Use `-NoDrill` for passive/no-flash exports so stale installed-mode drill evidence is not bundled by accident. The export manifest records the review mode and command template; keep raw readbacks opt-in because they may be large.
6. Use `scripts/review-nothing-phone-pink-windows-bench.sh` after copying Windows evidence back, either against the exported zip with `--zip` or against an extracted/copied evidence root, so a session is either `passed` or has named readiness gaps.
7. Do not spend time trying to make Pink/Windows same-boot ACM/HID/control endpoints work unless Clear fails as the D6 route or D6 must use installed `boot_a` on pink. Until then, endpoint work belongs on Clear/macOS/temporary `fastboot boot`.
8. Keep the operator runbook in `docs/nothing-phone-4a-pro-pink-windows-bench.md` current when the Windows bench procedure changes.

Bench result, 2026-04-29 UTC: the no-flash wrapper passed on Windows host `DESKTOP-L4B2E3H` for pink serial `003163628001520`. The copied-back zip `roms-etc/nothing-windows-evidence-zips/20260429T051935Z-pink-windows-bench-session.zip` has SHA-256 `92eadd3c03a809b5b9299d19208a379ee03500e4c2590c714e2f64dc62ba6ad5`; local review output `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T052410Z` passed with `gap_count=0`, `no_drill=yes`, and two validated passive captures. Both captures saw Android/ADB on serial `003163628001520`, stock `boot_a` / `init_boot_a` restore hashes matched, and the `NothingFlashTool` / `25111Pro` files were staged. No flash, reboot, EDL entry, or same-boot endpoint work occurred.

Installed-mode validation result, 2026-04-29 UTC: the wrapper reran `bootimg-persistent-boot-a-v0-data-marker-300-001-pink` on the same Windows host with probe SHA-256 `79b0b1147c1ff8ea735406316c841939a7b635c011512c59830abd00e639dcaf`. The run flashed `boot_a`, reached the expected bootloader-fastboot return, restored stock `boot_a`, and returned to stock Android. Copied-back zip `roms-etc/nothing-windows-evidence-zips/20260429T054711Z-bootimg-persistent-boot-a-v0-data-marker-300-001-pink.zip` has SHA-256 `d4fcc8f40d97af7f6468ee7255c25e4ecbc4c4b38033fb8f162a56f77bc17e5c`; local review output `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T054726Z` passed with `gap_count=0`, `no_drill=no`, two validated passive captures, `probe_fastboot_ok=True`, `restore_boot_ok=True`, and post-restore kernel back to `kleaf@build-host`. This strengthens Pink as an installed-mode D6 fallback, but it does not change the D6 gate status for display, keyboard input, or persistent rootfs.

Installed-mode DRM/KMS telemetry safety result, 2026-04-29 UTC: the wrapper installed `bootimg-persistent-boot-a-pink-drm-kms-props-001` on pink with probe SHA-256 `ce5f72f69877eaed0a39cca88cfe5962416e4cf7fe9d0d2b3dc76c424d21dff8`. The image was built for bootloader-fastboot exit, loaded the `msm_drm.ko` dependency-expanded stock-KMI path, and did not enable Pink/Windows same-boot USB control. The run flashed `boot_a`, reached expected bootloader fastboot, restored stock `boot_a`, and returned to Android. Copied-back zip `roms-etc/nothing-windows-evidence-zips/20260429T060738Z-bootimg-persistent-boot-a-pink-drm-kms-props-001.zip` has SHA-256 `e7f1d951ff049d967eb7617a969baab7dd7ba9f9df39a228cac36fb0b5857dc6`; local review output `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T060754Z` passed with `gap_count=0`. This proves the D3-class image is survivable in Pink installed mode, not that D3 advanced: no no-handoff `payload_drm*` telemetry survived into the copied-back Android logs after stock restore.

### P0. Pixel 10 Pro XL Stage0 Baseline (Complete, With Caveat)

Goal: prove Pixel can run Expose-owned PID 1 while an Expose-built kernel is active.

Status: complete through the `init_boot` wrapper lane per LLP 0116, not through the original built-in-initramfs entrypoint. This matters because future Pixel work should extend the proven `init_boot` strategy unless a later LLP deliberately reopens built-in-initramfs entry.

Carry forward:

1. Use runtime buildprop evidence for handoff probes.
2. Treat S0.P as cleared for the `init_boot` wrapper lane, but keep destructive writes gated behind an explicit writable-target/rootfs plan.
3. Do not treat stock Android graphics as Expose graphics.
4. Treat Pixel as a display-substrate co-lead candidate because the handoff-marker lane now produces `card0` and a successful KMS atomic target commit; do not treat it as a complete D6 co-lead until no-handoff visibility/evidence catches up.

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

Build-side tasks (D1a, starts immediately; heavy builds run on Hetzner per Pre-Sprint Action A):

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

Implementation note, 2026-04-29 UTC: the Clear/macOS temporary no-handoff D1b/D3/D4 setup probe is now codified as `NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS=1` plus `scripts/run-nothing-phone-clear-pre-keyboard-status-probe.sh`. It records display nodes, fb/DRM state, tty availability, USB role-switch paths, and a key/value status payload over either ACM or HID before any USB keyboard-role transition is attempted.

Clear/macOS pre-keyboard result, 2026-04-29 UTC: artifact `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-d1b-prekeyboard-hid-002-clear/boot.img` (`sha256=c18fd964cd4615a92131adb02c9563d1bfa03f30d3b1d260bd17eb8820172e41`) completed a temporary no-handoff HID run on Clear serial `00339362A001843`; orchestrator evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T045828Z-bootimg-builtin-native-stage0-d1b-prekeyboard-hid-002-clear-orchestrator/`. The structured pre-keyboard status returned `drm=1`, `graphics=-1`, `dri=0`, `fb=0/0`, `card0=0/0`, `tty0=0/0`, `tty1=0/0`, `ttyGS0=0/0`, `role=2`, `ssusb_role=1/1`, `dwc3_role=1/0`, `udc=1`, and `usb=1/1 cfg=1`, with `drm_sample=version`, `graphics_sample=err2`, `dri_sample=-`. This confirms same-boot control is working before the keyboard-role transition, but D1b should now treat Clear's earliest no-handoff display state as DRM-class present without fbdev/VT and route the next display probe toward stock-KMI DRM bind completion or a tiny DRM renderer rather than fbcon.

Clear/macOS msmdrm follow-up, 2026-04-29 UTC: adjacent artifact `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-prekbd-hid-msmdrm-001/boot.img` (`sha256=9afa077edcb4774bd53cf0b5ab13049409d32537e74060361c4e96a4d582e2c1`) completed with orchestrator evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T050143Z-d6-clear-prekbd-hid-msmdrm-001-orchestrator/`. Its structured status returned `drm=11`, `graphics=-1`, `dri=1`, `fb=0/0`, `card0=1/1`, `tty0=0/0`, `tty1=0/0`, `ttyGS0=0/0`, `role=2`, `ssusb_role=1/1`, `dwc3_role=1/0`, `udc=1`, and `usb=1/1 cfg=1`, with DRM samples including `card0-sde-crtc-2` and `renderD128`. This upgrades the Clear D1b conclusion: MSM DRM can be present in no-handoff with `/dev/dri/card0` and a render node, but the phone still has no fbdev/VT console substrate, so D3 should target a DRM/KMS text renderer or an explicit fbdev-emulation follow-up rather than assuming `/dev/tty1`.

Clear/macOS DRM smoke result, 2026-04-29 UTC: artifact `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-smoke-hid-004/boot.img` (`sha256=e8f1b34b5ff9f4acae8ca8a274d910598afd2a96ae99957a703bef35a3d0d08a`) packaged `src/phase0/nothing-builtin-init/payload/expose-drm-smoke.rc` and the atomic-fallback `expose-tool`. Orchestrator evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T055619Z-d6-clear-drm-smoke-hid-004-orchestrator/`; post-Android evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T055759Z-d6-clear-drm-smoke-hid-004/`. The structured HID status still returned `drm=11`, `dri=1`, `card0=1/1`, `fb=0/0`, `tty0=0/0`, and `tty1=0/0`. The renderer opened `/dev/dri/card0`, reached the `5120x2560` mode, drew into a dumb XRGB8888 buffer, then failed legacy `DRM_IOCTL_MODE_SETCRTC` with `errno=22`; the atomic fallback reached `conn=33`, `crtc=166`, `plane=88`, and also failed with `errno=22`. Clear returned to Android with `sys.boot_completed=1`.

Clear/macOS instrumented DRM scan, 2026-04-29 UTC: artifact `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-smoke-hid-005/boot.img` (`sha256=e206f7cb7720cc8932a07f2c0c67c10c83080cb2e1209c790a25e077967aee2d`) broadened the D3 probe to connector/mode/CRTC/plane/property logging plus atomic `TEST_ONLY` candidates. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T061051Z-d6-clear-drm-smoke-hid-005-orchestrator/` and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T061233Z-d6-clear-drm-smoke-hid-005/`. The scan saw 3 connectors, 3 encoders, 4 CRTCs, connected connector `33`, primary plane `88` with `possible=0xf`, and both `XR24` and `AR24` support. It logged modes from `5120x2560` and `2160x5120` down to common fallback modes including `1920x1080`, `1366x768`, `1360x768`, `1280x800`, and `1280x768`; every observed atomic `TEST_ONLY` candidate still returned `errno=22`. This moves D3 past timing, node creation, and generic raw-KMS probing: the next display probe must change variables toward an MSM/DRM-client helper, Android/HWC-style private-property sequence, or a named panel/topology trigger rather than repeating generic modeset scans.

Silver/Linux D1 update, 2026-04-29 UTC: silver is now carrying the parallel build-machine lane for stock-artifact inventory, candidate kernel builds, and non-persistent Linux-side probes. The D1a stock-artifact inventory bundle is `/home/ccheever/expose-build/firmware/nothing-4a-pro/display-module-inventory/20260429T042448Z-d1a-silver-stock-artifact-inventory/`: normal `modules.load` has only 121 entries and does **not** include `msm_drm.ko` or `drm_display_helper.ko`, while `modules.load.recovery` does include the display/touch stack and an expanded 170-module candidate closure. A source-built `CONFIG_DRM_MSM=y` + fbcon/VT candidate boot image was built at `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1a-fbcon-msm-001-silver/boot.img` (`sha256=ccd05ce3df0d0cb374c0c3970bf65471a6200a2a24511b1853ebf409f3092b4b`), but the non-persistent silver probe returned to stock Android without the expected `/proc/version` marker (`kleaf@expose-d1a-fbcon-msm-001`). Treat that as **Path A not proven** and proceed as Path B-biased until a no-handoff module-closure probe proves otherwise. Keep all build-machine phone commands strictly pinned to silver serial `00339362A000940`; Pixel `58160DLCQ001ZL` is attached to the same host.

Silver/Linux D1b update, 2026-04-29 UTC: two non-persistent handoff probes converted the Path B assumption into a concrete constraint. The fbcon/VT/DRM-fbdev config artifact `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-vendor-display-closure-handoff-001-silver/` reached the expected source kernel (`kleaf@expose-d1b-vendor-display-001`) but loaded only 166/170 closure modules; `drm_display_helper.ko`, `msm_drm.ko`, `qti_amoled_ecm.ko`, and `goodix_fp.ko` failed with symbol-version or missing-symbol errors. The stock-KMI control artifact `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-vendor-display-closure-stockkmi-handoff-001-silver/` reached `kleaf@expose-d1b-stockkmi-display-001`, loaded 170/170 modules, and logged MSM DRM / SDE / DSI bind and `msm_drm 1.4.0` initialization. The next Nothing display probe should keep stock KMI, wait for DRM bind completion, capture `/dev/dri`/`/sys/class/drm`/`/sys/class/graphics` in no-handoff mode, and plan for a tiny DRM renderer rather than fbcon unless an ABI-preserving console config is found.

Silver/Linux no-handoff update, 2026-04-29 UTC: artifact `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-display-prekeyboard-acm-001-silver/boot.img` (`sha256=e8875de3729313556106ade0714683b5dc654833bdfaefd80eb3698947f303e9`) ran as a non-persistent no-handoff pre-keyboard probe on silver with strict serial pinning. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T051108Z-d1b-stockkmi-display-prekeyboard-acm-001-silver-linux-acm-orchestrator/` plus post-Android pmsg bundle `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T051252Z/`. The source stage0 marker was `kleaf@expose-d1b-prekbd-acm-001`; pmsg-retained status reported `drm=11`, `graphics=-1`, `dri=card0`, `fb0=0/0`, `tty0=0/0`, and `tty1=0/0` before USB control, with DRM samples including `card0-sde-crtc-2` and `renderD128`. USB role force then exposed `a600000.dwc3` and bound ACM; the build host enumerated `Expose Stage0 Console` on `/dev/ttyACM0` but user permissions blocked opening it. Treat silver as confirming the same D1b conclusion as Clear: DRM/KMS exists in no-handoff, fbdev/VT does not, and the next D3 probe should be a tiny DRM/KMS renderer. Separately fix Linux host ACM permissions or use pmsg/HID evidence for status.

Silver/Linux D3 renderer update, 2026-04-29 UTC: the tiny DRM/KMS renderer now exists in the stage0 payload and ran in the same stock-KMI no-handoff lane. The legacy-only artifact `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-smoke-acm-001-silver/boot.img` (`sha256=250b0b99a4d198e0b061da7f11539214cfe8896f7949a6d088ec472051d43070`) opened `/dev/dri/card0`, reached mode `5120x2560`, and failed `DRM_IOCTL_MODE_SETCRTC` with `errno=22`. The first atomic fallback artifact `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-smoke-atomic-acm-001-silver/boot.img` (`sha256=06e8ed7752b095d3a00cdca436120836fc9e28f6cd2c497578ecb5ab422c546f`) also failed atomic commit with `errno=22` for connector `33` at `5120x2560`. The diagnostic/driver-preferred artifact `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-target-nonblock-001-silver/boot.img` (`sha256=3ca9519a31ff70909bcda998088db48973009e65cf4b877f3afe022d89b551de`) produced post-Android pmsg evidence at `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T064014Z/`: active-plane-only updates still failed with `EINVAL`, but the full atomic path selected connector `62`, encoder `61`, CRTC `166`, primary plane `88`, mode `1080x2400x144vid_cmd`, `XR24`, passed atomic `TEST_ONLY`, and then returned `payload_drm_atomic_result req=3 test=0 nb=1 ret=0 errno=0` for the real nonblocking commit. Silver returned to Android on slot `_a` with verified boot `orange` and `sys_boot_completed=1`. This crosses the software KMS commit gate; D3 still needs physical visual confirmation and a bounded text loop before it can be treated as a usable operator display.

Silver/Linux SDE and panel debugfs update, 2026-04-29 UTC: the Linux ACM path is now good enough for live payload telemetry, and Silver has moved from generic KMS to the display power/DSI enable question. `bootimg-d1b-stockkmi-drm-postdebugfs-acm-010-silver` (`sha256=cffe8741e0f45ab559e0dcd245bc50afd17dcbaec45be63f809c944dfb131ed2`) retained the accepted target commit plus immediate SDE debugfs reads; the DRM core latched `fb=72` and a `1080x2400` plane box, while DSI stayed `connected/disabled/On/-`, backlight `actual_brightness` stayed `0`, and Android returned with `_sde_encoder_phys_cmd_handle_framedone_timeout`. The no-commit panel inventory `bootimg-d1b-stockkmi-drm-debugfs-panel-acm-011-silver` (`sha256=d67379016068b3e57d7ccb73baa998e69c7168ce94d1fb241bac87133aff5380`) found the useful read-only panel/SDE debugfs surface: panel `dump_info`, `dsi-ctrl-0`, `ulps_status`, `clk_gating_config`, `cmd_sched_params`, DSI PHY power/min-rate knobs, and SDE Cesta `debug_mode`/`status`. The expanded postdebugfs commit run `bootimg-d1b-stockkmi-drm-postdebugfs-expanded-acm-012-silver` (`sha256=61c5e0603d98e7b7db5e069cc62dc9ecb2111af3f0bcbff8106140a490655fb5`) repeated the accepted commit and then showed DSI-1 `num_bl_frames=0`, panel `ulps_status=N`, command scheduling still zeroed, and `sde_cesta_0/status` reporting `dsi0 en:0` with zero core-clock/bandwidth votes. Interpretation: the next D3 work is the missing Cesta/display power vote or DSI command-mode kickoff, not another KMS tuple, format, or modifier search.

Clear/macOS active-plane-only result, 2026-04-29 UTC: artifact `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-smoke-hid-009/boot.img` (`sha256=bc3b7f250dcb96305da2cb911502956d1f6af61efaa35feae872f63278b0248e`) corrected the Clear D3 smoke to use `DRM_IOCTL_MODE_GETCRTC` on active CRTC `166`, create a `1080x2400` dumb buffer, try legacy `SETPLANE` and atomic plane-only `TEST_ONLY` commits for `XR24` and `AR24`, and avoid connector `CRTC_ID`, CRTC `MODE_ID`, CRTC `ACTIVE`, `ALLOW_MODESET`, and connector-plane fallbacks. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T071413Z-d6-clear-drm-smoke-hid-009-orchestrator/`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T071416Z-d6-clear-drm-smoke-hid-009/`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T071552Z-d6-clear-drm-smoke-hid-009/`. HID control stayed healthy with 15 input reports plus `ack status` and `ack reboot`; Android returned on Clear serial `00339362A001843`, slot `_a`, verified boot `orange`, `sys_boot_completed=1`. Pmsg reported `payload_drm_active crtc=166 mode=1080x2400`, then both `XR24` and `AR24` on primary plane `88` failed legacy `SETPLANE` and atomic plane-only `TEST_ONLY` with `errno=22`, ending in `payload_drm_smoke_done result=failed step=plane_only method=none errno=22 mode=1080x2400`. This means D3 is not unlocked by active-plane-only updates. The next display move is to parse the `IN_FORMATS` blob and SDE plane/private properties for modifier or vendor constraint clues, not to spend more runs on connector/mode combinations.

Clear/macOS focused IN_FORMATS/SDE property result, 2026-04-29 UTC: artifact `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-informats-hid-010/boot.img` (`sha256=159a39bb0f3df9b027e2f803454abf918517a75f019eb4fd7a66b0cdbcac4f47`) was built on Hetzner Builder 3 from `/home/ccheever/projects/expose` with the canonical Android clang prebuilt and copied back to the Mac for the attended Clear run. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T084852Z-d6-clear-drm-informats-hid-010-orchestrator/`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T084855Z-d6-clear-drm-informats-hid-010/`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T085033Z-d6-clear-drm-informats-hid-010/`. The payload ran the bounded `drm-visibility-diag d3-drm-informats /dev/dri/card0 8 /tmp/drm-informats.txt 62 166 88 0` path without programming connector, CRTC, or plane state. HID stayed healthy with 15 input reports plus `ack status` and `ack reboot`; the payload exited with status `0`; Android returned on Clear serial `00339362A001843`, slot `_a`, verified boot `orange`, `sys_boot_completed=1`. Pmsg/logcat retained connector `62` with `CRTC_ID=166`, CRTC `166` with `ACTIVE=1` and `MODE_ID=258`, primary plane `88` with `FB_ID=0` and zero CRTC/SRC geometry, and `IN_FORMATS` blob `89` with 48 formats and a single linear modifier (`mod=0x0`, mask `0xffffffffffff`) including `AR24` and `XR24`. This confirms that the 009 plane-only `EINVAL` is not a simple format/modifier miss; the remaining D3 question is the SDE/panel latch and enable sequence around the full target commit.

Clear/macOS target-child result, 2026-04-29 UTC: artifact `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-target-child-hid-001/boot.img` (`sha256=8ed5ee576a45901dc04cbcc3f5f468dae731fbca80b4c9f1379d44848e44028e`) was built on Hetzner Builder 3 (`expose-builder-nothing`) and copied back to the Mac for the attended Clear run. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T075013Z-d6-clear-drm-target-child-hid-001-r3-orchestrator/` and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T075153Z-d6-clear-drm-target-child-hid-001-r3/`. With `ANDROID_SERIAL` and `FASTBOOT_SERIAL` pinned to Clear `00339362A001843`, the target tuple passed foreground atomic `TEST_ONLY` (`req=1 test=1 nb=0 ret=0 errno=0`) and the forked real nonblocking commit returned immediately (`req=2 test=0 nb=1 ret=0 errno=0`, `payload_drm_target_child_result ret=0 errno=0 hold=45`). HID enumerated and accepted host commands, but the host received zero input reports. Clear returned to Android on slot `_a` with verified boot `orange` and `sys_boot_completed=1`. This repeats the full connector/CRTC/plane software KMS result in the preferred temporary Clear lane, but still does not prove physical visibility.

Clear/macOS target-commit diagnostics update, 2026-04-29 UTC: follow-up artifacts `bootimg-d6-clear-drm-target-child-hid-006` (`sha256=564177fddf45eae874de83ab75387cf8d4e0913c88d64d30dfa20cdbb22c9911`), `bootimg-d6-clear-drm-visibility-target-hid-007` (`sha256=0dff71277241276a70eca14dbaded369c3f4bd798c050976a6ebd478d92620dc`), `bootimg-d6-clear-drm-core-state-target-hid-009` (`sha256=c93eeca7314c315ce77ae08b4f2eb3a755112bf0328bd5f939b8a707d74eda83`), `bootimg-d6-clear-drm-child-post-state-hid-010` (`sha256=ee45d364e1b736a1041d6084998ab8d0d5d15b6d51d9bc1c1f23acee8b0e1361`), and `bootimg-d6-clear-drm-child-post-state-hid-011` (`sha256=8c78071c47821fcd269c7e82d8043ea892cb8637be84c23c390b78c2fa8e8aed`) keep the same connector `62` / CRTC `166` / plane `88` / `1080x2400` tuple. `-006` repeated the software result with `TEST_ONLY ret=0`, real child commit `ret=0`, and a 45 second hold. `-007` showed no backlight class entries at payload time, connector `62` already attached to CRTC `166`, CRTC `166` active with `MODE_ID=258`, plane `88` primary with `FB_ID=0` and zero geometry before commit, and an `IN_FORMATS` blob containing linear `XR24`/`AR24`; the target commit still returned `ret=0`. `-009` confirmed the pre-target core state (`fb=0`, zero plane geometry) before another successful target commit. `-010` added child-post state reads, but pmsg stopped immediately after the successful child atomic commit. `-011` added explicit checkpoints and HID attached; pmsg reached `payload_drm_target_child_commit_result ret=0 errno=0` and `payload_drm_target_child_post_step step=sleep_begin seconds=1`, then never reached `sleep_done`. Clear returned to Android, with Android-side crash/minidump traces and `sys.first.rescue_reboot=1`, but pstore/last-kmsg remained inaccessible. Interpretation: the accepted commit is now suspected to wedge or reboot the temporary stage0 environment before a one-second post-commit hold completes.

Clear/macOS visibility-post update, 2026-04-29 UTC: `bootimg-d6-clear-drm-visibility-post-hid-011` was built on Hetzner Builder 3 (`expose-builder-nothing`) from `/home/ccheever/projects/expose-codex-llp0120`, copied back to the Mac, and run with Clear serial pinning (`00339362A001843`). The artifact is `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-visibility-post-hid-011/boot.img` with `sha256=05dd44aa265a611a88dd4ba0396e002151d23586683f3bdf99a7f2e73be7e4de`; orchestrator evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T084554Z-d6-clear-drm-visibility-post-hid-011-orchestrator/` and post-Android evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T084734Z-d6-clear-drm-visibility-post-hid-011/`. HID enumerated and accepted two host commands, but `input_report_count=0`. Pmsg/logcat retained the key pre-state: `panel0-backlight` accepted a max-brightness write (`3276` to `8191`) while `actual_brightness` stayed `0`; `/sys/class/drm` showed `card0-DSI-1:connected/disabled/On/-`; connector `62` had `CRTC_ID=166`; CRTC `166` was `ACTIVE=1`; plane `88` was primary but still had `FB_ID=0` and zero CRTC/SRC geometry; `IN_FORMATS` reported 48 formats with one linear modifier including `XR24` and `AR24`. The target path again passed foreground `TEST_ONLY` and child real nonblocking commit with `ret=0`, then retained pmsg stopped at `payload_drm_target_child_post_step step=sleep_begin seconds=1`. This removes format/modifier as the likely blocker and points the next D3 probe at minimal post-commit latch evidence plus panel/backlight/connector enable state, not another broad DRM dump.

Clear/macOS visible-hold update, 2026-04-29 UTC: `bootimg-d6-clear-drm-visible-target-hid-012` was built on Hetzner Builder 3 from `/home/ccheever/projects/expose`, copied back to the Mac, and run with Clear serial pinning (`00339362A001843`). The artifact is `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-visible-target-hid-012/boot.img` with `sha256=e63a297dae94dc374759a5e6628a725668fd36c25701d9a67b52a706e5639a81`; evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T085411Z-d6-clear-drm-visible-target-hid-012-orchestrator/`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T085414Z-d6-clear-drm-visible-target-hid-012/`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T085550Z-d6-clear-drm-visible-target-hid-012/`. The payload disabled post-commit diagnostics and used the accepted connector `62` / CRTC `166` / plane `88` / `1080x2400` tuple as a 100 second visible hold candidate. Foreground `TEST_ONLY` and the child real nonblocking commit both returned `ret=0`; pmsg retained `payload_drm_target_child_commit_result ret=0 errno=0` and `payload_drm_target_child_result ret=0 errno=0 hold=100 post_diag=0`. HID attached and accepted two host reports but produced zero input reports after commit. Clear returned to Android on slot `_a` with verified boot `orange` and `sys.boot_completed=1`; Android retained `sys.first.rescue_reboot=1`, `vendor.nt_dump.last_dump=panic_log_2026-04-29-01-55-55`, and minidump extraction reported `restart_info = _sde_encoder_phys_cmd_handle_framedone_timeout`. Interpretation: D3 is blocked inside the SDE command-mode framedone path, not at generic KMS tuple selection. The next probe should target TE/vsync/frame-trigger, DSI command-mode kickoff, panel low-power state, topology/private SDE properties, and the minimal Android/HWC-style sequence needed before a standalone KMS client can present a frame.

Clear/macOS postmin latch update, 2026-04-29 UTC: `bootimg-d6-clear-drm-postmin-hid-013` was rebuilt on Hetzner Builder 3 (`expose-builder-nothing`) from `/home/ccheever/projects/expose-codex-llp0120` with Android clang `11368308` / `r510928`, copied back to the Mac, and run with Clear serial pinning (`00339362A001843`). The artifact is `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-postmin-hid-013/boot.img` with `sha256=d1721f02741746e25b0e86c85083d787069d0f9d90b30f7b61f5f8acd5d095b4`; evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T091829Z-d6-clear-drm-postmin-hid-013-orchestrator/`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T091832Z-d6-clear-drm-postmin-hid-013/`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T092009Z-d6-clear-drm-postmin-hid-013/`. The foreground `TEST_ONLY` still returned through the accepted path; the child real nonblocking commit returned `ret=0` and immediately latched the DRM state (`conn_crtc=166 active=1 mode=63 fb=72 plane_crtc=166`, `box=0,0,1080,2400`, `src=0,0,70778880,157286400`). DSI and backlight still did not enable: `card0-DSI-1` remained `connected/disabled/On/-`, and `panel0-backlight` remained `brightness=8191 actual_brightness=0 bl_power=0`. Pmsg reached `payload_drm_target_child_post_min_done` and `payload_drm_target_child_result ret=0 errno=0 hold=20 post_diag=0 post_min=1`; Android again retained `vendor.restart_reason=[_sde_encoder_phys_cmd_handle_framedone_timeout]`, `sys.first.rescue_reboot=1`, and minidump extraction created `panic_log_2026-04-29-02-20-15`. Interpretation: the target KMS state latches before the timeout, so the next D3 work is below generic DRM properties: SDE command-mode framedone, TE/vsync/frame-trigger, DSI kickoff, panel enable/low-power exit, or Android/HWC private topology sequencing.

Clear/macOS SDE debugfs update, 2026-04-29 UTC: Builder 2 (`expose-builder-pixel`, now the target of logical alias `expose-builder-nothing-primary`) is usable for Nothing builds and produced `bootimg-d6-clear-drm-debugfs-sde-hid-015` from `/home/ccheever/projects/expose` with Android clang `11368308` / `r510928`; the copied-back artifact is `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-debugfs-sde-hid-015/boot.img` with `sha256=066ee4801c7cfc7787bdd265f07747607abfde33c95f302b7900662a5c17b348`. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T093755Z-d6-clear-drm-debugfs-sde-hid-015-orchestrator/`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T093758Z-d6-clear-drm-debugfs-sde-hid-015/`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T093924Z-d6-clear-drm-debugfs-sde-hid-015/`. The payload did not submit a KMS commit; HID stayed healthy with `input_report_count=18`, and Clear returned to Android. Debugfs now names the useful SDE/DSI surface: `/sys/kernel/debug/dri/0/debug` includes `evtlog_dump`, `hw_fence_status`, `rm_status`, `dump`, `dump_mode`, `enable`, `core_irq`, `core_perf`, `dsi0_ctrl_reg`, `dsi0_phy_reg`, and `disp_cc_reg`; `/sys/kernel/debug/dri/0/DSI-1` includes `esd_status_interval`, `num_bl_frames`, `output_bpc`, `rx_cmd`, `tx_cmd`, and `vrr_range`. Pre-commit DRM state remained `conn_crtc=166 active=1 mode=258 fb=0 plane_crtc=166` with zero plane box. The next crash-path payload should read a tiny subset (`evtlog_dump`, `rm_status`, `hw_fence_status`, `dsi0_ctrl_reg`, `disp_cc_reg`) immediately after the accepted commit and before any sleep.

Clear/macOS debugfs discovery update, 2026-04-29 UTC: `bootimg-d6-clear-drm-debugfs-discovery-hid-014` (`sha256=9136345120b52b3caab54035cc8664aa5325a2da049f76eee58f8e6617ccaa6f`) ran a non-commit debugfs inventory on Clear. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T092534Z-d6-clear-drm-debugfs-discovery-hid-014-orchestrator/`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T092537Z-d6-clear-drm-debugfs-discovery-hid-014/`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T092714Z-d6-clear-drm-debugfs-discovery-hid-014/`. Debugfs was already mounted; `/sys/kernel/debug/dri` exposed `0` and `128`; `/sys/kernel/debug/dri/0` reported 34 entries including `DSI-1`, `clients`, and `crtc-0` through `crtc-2`; `/sys/kernel/debug/dri/0/debug` reported 48 entries with useful SDE hooks including `core_irq`, `core_perf`, `dbg_ctrl`, `disp_cc_reg`, `dsi0_ctrl_off`, and `dsi0_ctrl_reg`. The card name was `msm_drm dev=ae00000.qcom,mdss_mdp`. HID stayed healthy with 15 input reports and Clear returned to Android. A broader expanded attempt, `bootimg-d6-clear-drm-debugfs-expanded-hid-015` (`sha256=5ae70354b23ea16a1701420f6b0b6d973f38c8042f4e2551293c2bd5bf957d88`), returned cleanly but retained only early pmsg lines before payload output, so the next crash-path probe must read a small selected debugfs set rather than dumping broad directories.

Clear/macOS postdebugfs update, 2026-04-29 UTC: Builder 3 produced `bootimg-d6-clear-drm-postdebugfs-hid-016` (`sha256=e2a0444cd3fa2f3fdced61a316e8cfd2e14b66df251b68aac23815218ed8e2a0`) with Android clang `11368308` / `r510928` and ramoops/pmsg enabled. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T095624Z-d6-clear-drm-postdebugfs-hid-016-orchestrator/`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T095627Z-d6-clear-drm-postdebugfs-hid-016/`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T095804Z-d6-clear-drm-postdebugfs-hid-016/`. The payload attempted selected SDE debugfs reads after the accepted target commit, but retained pmsg reached only target resources, the `1080x2400x144vid_cmd` mode selection, and `payload_drm_target_step step=buffer`; no `TEST_ONLY`, child commit, or selected post-commit debugfs lines survived. Android returned on slot `_a` with `sys_boot_completed=1`, while `vendor.restart_reason` and minidump extraction again named `_sde_encoder_phys_cmd_handle_framedone_timeout` (`panic_log_2026-04-29-02-58-10`). A corrected retained-pmsg no-commit control, `bootimg-d6-clear-drm-debugfs-panic-hid-016` (`sha256=64e23acbfdaef8ccbb3b7d20bf45e01f0f21a876321b5a1ce23823480a90ec0d`), deliberately exited through sysrq crash and retained the full debugfs inventory, including `evtlog_dump`, `hw_fence_status`, `dsi0_ctrl_reg`, `dsi0_phy_reg`, DSI `rx_cmd`/`tx_cmd`, and pre-commit `conn_crtc=166 active=1 mode=258 fb=0 plane_crtc=166`. The next crash-path payload should be quieter than `postdebugfs-hid-016`: one post-commit SDE file or register window first, then expand only after that marker survives.

Clear/macOS corrected postdebugfs update, 2026-04-29 UTC: Builder 2 rebuilt the quieter same-label `bootimg-d6-clear-drm-postdebugfs-hid-016` artifact from `/home/ccheever/projects/expose`; the copied-back image at `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-postdebugfs-hid-016/boot.img` now has `sha256=a2f3a8d043c2ffa01edf880754d337ea57d4f464945e2f0935864e28f2c9834b`. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T100729Z-d6-clear-drm-postdebugfs-hid-016-orchestrator/`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T100732Z-d6-clear-drm-postdebugfs-hid-016/`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T100911Z-d6-clear-drm-postdebugfs-hid-016/`. This run retained the intended post-commit evidence: `TEST_ONLY` returned `ret=0`, the child real nonblocking commit returned `ret=0`, the plane box latched to `0,0,1080,2400`, and all five immediate post-commit debugfs reads completed before `payload_drm_target_child_post_min_sleep_begin`. The SDE resource-manager snapshot showed allocated LM/DSPP/DS/CTL/pingpong resources, `evtlog_dump` and `hw_fence_status` were two-byte reads, `dsi0_ctrl_reg` remained readable/nonzero, and the retained `disp_cc_reg` window was effectively zero beyond the first register row. Clear returned to Android on slot `_a` with `sys_boot_completed=1`; Android again retained `vendor.restart_reason=[_sde_encoder_phys_cmd_handle_framedone_timeout]` and `panic_log_2026-04-29-03-09-15`. Interpretation: evidence retention is no longer the blocker. The display engine accepts and latches the frame, but the command-mode panel path still never reports framedone, so the next D3 probe should target TE/vsync/frame-trigger and panel/DSI kickoff sequencing rather than more generic DRM enumeration.

Clear/macOS panel/DSI sequencing update, 2026-04-29 UTC: `bootimg-d6-clear-drm-debugfs-panel-read-hid-018` (`sha256=aa6790b90bb3c720271c9945fb67662fcc14c15c829df5357ce7d62d8b5185f0`) ran a no-commit panel debugfs inventory and returned cleanly with HID `input_report_count=13`; it identified `/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd` and read-only command-mode panel/DSI knobs including `ulps_status`, `clk_gating_config`, `cmd_sched_params`, `dsi-phy-0_allow_phy_power_off`, DSI `num_bl_frames`/`rx_cmd`/`tx_cmd`, and `sde_cesta_0/status`. `bootimg-d6-clear-drm-postdebugfs-panel-hid-019` (`sha256=a725712d20cd7b2ff07a57c9e3b9642976660ecfc4687471792ce831253efa23`) then ran the same accepted commit path and retained post-commit panel state before the framedone timeout: real child commit `ret=0`, plane box `0,0,1080,2400`, DSI sysfs still disabled, `num_bl_frames=0`, `ulps_status=N`, `clk_gating_config=0`, `cmd_sched_params` start/width `0/0`, panel `dump_info` identifying `vtdr6130 amoled cmd mode dsi visionox panel with DSC`, `dsi-phy-0_allow_phy_power_off=Y`, and SDE-Cesta `client1:dsi0 en:0` with zero core-clock/bandwidth votes. Android returned on `_a` and again recorded `_sde_encoder_phys_cmd_handle_framedone_timeout` (`panic_log_2026-04-29-03-39-18`). Interpretation: the panel is known and not in ULPS, but the accepted commit never enables DSI0/Cesta votes or frame count; next D3 move is a single controlled runtime sequencing nudge, probably disabling DSI PHY power-off gating before the commit, not another enumeration.

Clear/macOS PHY-gating nudge update, 2026-04-29 UTC: `bootimg-d6-clear-drm-postdebugfs-panel-phy-on-hid-020` (`sha256=e74c5a001e3c30263c200cc108626598af0bafc8b2b607b13e14d456b6bd83c1`) proved the runtime debugfs write path but did not improve display bring-up. The payload read `dsi-phy-0_allow_phy_power_off=Y`, wrote `N`, and read back `N`; Clear returned to Android on `_a` with `sys_boot_completed=1`. Retained pmsg then stopped at `payload_drm_target_step step=buffer`, before the `TEST_ONLY`, child commit, and postdebugfs markers that survived in `-019`; Android again recorded `_sde_encoder_phys_cmd_handle_framedone_timeout` (`panic_log_2026-04-29-03-56-14`). Interpretation: PHY power-off gating is not the missing D3 sequence and should not be retested as the next move; move to Cesta/display power votes, TE/vsync/frame-trigger, DSI command-mode kickoff, or topology/private SDE/HWC sequencing.

Clear/macOS DSI-controller status update, 2026-04-29 UTC: `bootimg-d6-clear-drm-debugfs-dsi-ctrl-status-hid-021` (`sha256=afd07564552995339d50556ecfe89a200360caf54260937867e7729851590700`) repeated Silver's no-commit DSI controller status read on the lead Clear lane and returned cleanly on `_a` with `sys_boot_completed=1`. With an 8 second payload dispatch delay, HID carried 42 input reports / 2688 bytes of payload telemetry. The DSI controller was still completely idle before any target commit: `CTRL_ENGINE=OFF`, `VIDEO_ENGINE=OFF`, `COMMAND_ENGINE=OFF`, `BYTE_CLK=0`, `PIXEL_CLK=0`, `ESC_CLK=0`, `cmd_dma_stats` zeroed, `enable_cmd_dma_stats=N`, Cesta `client1:dsi0 en:0` with zero votes, and DRM pre-state `conn_crtc=166 active=1 mode=258 fb=0 plane_crtc=166 box=0`. A separate `bootimg-d6-clear-drm-postdebugfs-mini-hidmark-021` run returned to Android but never got UDC/HID or payload execution (`udc=0`, `device_found_count=0`) and ended as a sysrq-triggered crash, so it is an evidence-channel datapoint, not a D3 display datapoint. Silver then completed the command-DMA-stats commit probe in `bootimg-d1b-stockkmi-drm-postdebugfs-cmd-dma-acm-016-silver`: DSI clocks turned on after the accepted commit, but command-DMA, command engine, Cesta votes, and frame count stayed idle. Silver `bootimg-d1b-stockkmi-drm-ft-posted-acm-017-silver` (`sha256=e50973c1836e1b9ad970f1099bdfaca7748ba18cfb3886dd83b04f22a8eb1a62`) then set connector `frame_trigger_mode=2 posted_start`; TEST_ONLY and the real nonblocking commit still returned `0`, but command-DMA, command engine, Cesta votes, and frame count again stayed idle. Silver `bootimg-d1b-stockkmi-drm-ft-serialize-acm-018-silver` (`sha256=3df32cf3d012dc1ae010666b2743a5e758b914ebb05fdf39a6e1bbd0dbf0cfa7`) set connector `frame_trigger_mode=1 serialize_frame_trigger`; it also returned `0`, came back to Android, and left command-DMA, command engine, Cesta votes, and frame count idle. Silver `bootimg-d1b-stockkmi-drm-dsc-enabled-acm-019-silver` (`sha256=7398575bc70dfb85ca5b4c454e8740d818fafe166c13716961206ea8d96239d9`) set connector `dsc_mode=1`; it also returned `0` and left command-DMA, command engine, Cesta votes, and frame count idle. Next commit-side probes should move to source-informed topology and pre-kickoff/Cesta/TE sequencing rather than more generic KMS or single-property display-mode attempts.

Pixel D1a/D1b update, 2026-04-29 UTC: `docs/pixel-display-path-decision.md` now records the Pixel stock-artifact and stock-Android display/input inventory. Under LLP 0120's D1 namespace, Pixel is **Path B for display-driver locality**: stock uses a vendor-module DRM/KMS path with Verisilicon `vs_drm` on `card0`, Google panel/connector helpers, MIPI DSI/CDPHY helpers, `drm_g2d` on `card1`, and PowerVR `pvrsrvkm` on `card2` / `renderD128`. The active panel identity is `google-mtea` / `BMEA-A0D-00`, mapping through the `panel-gs-bmea.ko` alias set. The stock console substrate is DRM/KMS only: `/sys/class/drm` and `/dev/dri` exist, while `/sys/class/graphics`, `/dev/fb0`, `/dev/tty0`, and `/dev/tty1` are absent. This resolves the LLP 0120/0124 naming clash for D1a.P: the D1 verdict is 0120 Path B, while LLP 0124's proprietary PowerVR Path B remains a separate graphics-stack research option and is not approved by this inventory. The Pixel no-handoff/pre-keyboard wrapper gap is closed at build time and the no-handoff recovery path has repeated. The earlier no-handoff ACM attempts returned to fastboot and restored stock but did not produce a useful ACM endpoint or retained markers, so reliable no-handoff evidence/control remains the Pixel D6 gap.

Pixel display-substrate update, 2026-04-29 UTC: the later handoff-marker series materially changes the Pixel lane. `pixel-d1b-display-da9188-gpio-bmea-slg-handoff-props-001` (`sha256=9a51407d81bebf1cea3807ed7be52752f3d538c527e96d92ccf589be232502a1`) produced `/sys/class/drm/card0`, `/dev/dri/card0`, bound `vs-drm`, bound `dsi2host`, the `panel-gs-bmea` / `google_gs-mtea` panel, DA9188 GPIO, and SLG core/regulator/GPIO with zero module failures. `pixel-d1b-display-card0-inventory-control-handoff-props-002` (`sha256=a4e5ad41b6e8bc0eac5cedf4e399c0c76486ec827450ccb2aa9c4ab7c311d710`) selected connector `497`, encoder `468`, CRTC `31`, primary plane `252`, mode `1344x2992`, and `XR24`; `pixel-d1b-display-card0-target-postmin-handoff-props-001` (`sha256=1002911f46be9fdc5ce492406ed7663fa8dba7f345b12211ce4afb38a2f32901`) returned `target-atomic-child-nonblock` success with `errno=0`. Pixel is therefore a display-substrate co-lead candidate, but not D6-complete. The no-handoff visible and ACM variants were recoverable and restored stock, but retained no `/data/local/tmp`, `/debug_ramdisk`, pmsg/pstore/logcat, or ACM evidence.

Done when: each active lane has `docs/<device>-display-path-decision.md` with the path, console substrate, evidence, next action, and time budget. The document must distinguish stock-artifact inference from no-handoff phone evidence.

### S0. Early Storage Visibility (Per Lane)

Goal: prove the kernel/stage0 can see real persistent block storage before stock Android runs.

Nothing status: likely passed for the current stage0 purposes. Stage0 sees `/dev/block/by-name`, can mount metadata read-only, and can run bounded storage/control probes. It still needs a writable-rootfs target decision.

Pixel 10 Pro XL status: passed for S0.P in the proven `init_boot` wrapper lane. The platform-device/driver-bind diagnostic in `docs/pixel-s0p-platform-device-diagnostic.md` first narrowed the blocker to `da9189_buck_13s`; bounded follow-ups added `da9188-regulator.ko`, `rst-cpm.ko`, and `clk-cpm.ko`, after which `3c400000.ufs` bound to `google-ufshcd`, `realblk=93`, and `/dev/block/by-name` exposed 88 stable partition identities before stock first-stage init. A read-only storage/control pass then proved boot/init_boot/vendor_boot header reads, logical-partition metadata magic at `super`, read-only metadata mount, and a 4-second no-payload control loop.

Pixel S0.P tasks:

1. Inventory stock `vendor_boot` and `vendor_kernel_boot` storage setup, including bootconfig, first-stage rc, ueventd, module lists, and device-tree dependencies.
2. Inspect UFS platform-device and driver-bind state: whether `/sys/bus/platform/devices/3c400000.ufs` exists, whether a driver is registered and bound, and whether kmsg reports probe deferral or missing resources. Status: done; see `docs/pixel-s0p-platform-device-diagnostic.md`.
3. Test the smallest additional dependency or init-trigger needed to make a real block parent appear. Status: done; the minimal proven closure is `goog-mba-cpm-iface.ko`, `rst-cpm.ko`, `clk-cpm.ko`, `da9188-core.ko`, `da9188-regulator.ko`, `google_ip_idle_notifier.ko`, `ufs.ko`, plus the already-required Trusty/GSA/systrace/sbb support modules.
4. Do not start Pixel writable-rootfs work until real storage visibility is proven in no-handoff or equivalent stage0. Status: the visibility gate is now proven, but writable-rootfs remains separately gated on a target/recovery decision.
5. Stop-loss gate. Status: not parked; the named supplier path produced concrete forward movement and then S0.P success. Pixel remains a hedge/research lane rather than the default D6 lane.

Done when: the lane sees real block storage and stable partition identities before stock init. Pixel 10 Pro XL now meets this in the `init_boot` wrapper lane; Nothing already met it for the current stage0 purposes.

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

Current Nothing status: the stock-KMI DRM/KMS path first crossed the real nonblocking atomic-commit gate on the fallback VTD/R6130 surface (`connector 62` / `CRTC 166` / `plane 88` at `1080x2400`) after `TEST_ONLY` succeeded. That fallback path is not D3 complete: the real commit latches DRM state but DSI/frame/backlight remain dark or enter framedone timeout. Silver `bootimg-d1b-stockkmi-drm-panel-selector-inventory-acm-020-silver` then showed that stage0 bootargs/bootconfig select RM69260 BOE while no-handoff DRM/debugfs exposed VTD/R6130. The key 2026-04-29 Silver correction is `bootimg-d1b-stockkmi-drm-panel-param-ofnode-acm-024-silver` (`sha256=013c8dd2ac5c5cd71950709b5fe69ffe3a7d3b8d9c9de2cd30f37afd2214074e`): stage0 now preserves `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:` when calling `finit_module`, and no-handoff DRM exposes the stock RM69260 `1260x2800` video-mode panel. Silver `bootimg-d1b-stockkmi-drm-rm69260-postmin-acm-025-silver` (`sha256=b89c8704c9d02d2946ff79652788c607172def3faa5315ca5fb3778df86ecd33`) and Clear `bootimg-d6-clear-drm-rm69260-postmin-hid-035` (`sha256=bfcf28add73ccaafbb4046c2f9a9fd929c20aaeb95293f9859da6152d08665e8`) then used corrected connector `62`, CRTC `164`, primary plane `86`, and `1260x2800`; atomic `TEST_ONLY` and real nonblocking commits returned `0`, the framebuffer latched, DSI-1 became `enabled`, RM `CTRL_ENGINE` and `VIDEO_ENGINE` turned `ON`, and command-DMA stats moved. Clear `bootimg-d6-clear-drm-rm69260-observe-hid-036` (`sha256=445b5fb181c905155036623cc9d0527fd2173e179f4b388fe595b0bbcecacdd4`) held that corrected state through the `s75` sample with HID control intact and Android return. Clean Clear `bootimg-d6-clear-drm-rm69260-brightness-hid-038` (`sha256=820460c0599645b31cdcd590b2ed6ffc3533c7f616dcb6fe1273ca84b3bc6d80`, built on `expose-builder-pixel`) proved connector brightness property `78` accepts `16383` with both atomic requests returning `0`, but `actual_brightness` remained `0`. Clear `bootimg-d6-clear-drm-rm69260-debugfs-discovery-hid-038` (`sha256=7d6b11aa589bff617d83ebad388986ee57ac2e91dcbcf8dfdaee86a0dadf0610`) then mapped the correct-panel debugfs/sysfs surface without a commit: DSI connector `tx_cmd`/`rx_cmd` exist, RM panel `parser`/scheduling/ULPS/PHY controls exist, backlight is `bl_ctrl_dcs` with min `10` and max `16383`, and pre-commit `actual_brightness` is still `0`. Module inspection plus phone evidence now refine the command path: short `rx_cmd` reads in `bootimg-d6-clear-drm-rm69260-dcs-brightness-hid-039` (`sha256=6a95f8869254984b6e833106c7f287b06d7a06a44675d695b4353a3b00fa4434`) failed early with `EINVAL`, while the full-packet DCS brightness transmit in `bootimg-d6-clear-drm-rm69260-dcs-brightness-tx-hid-039` (`sha256=f3b9608b3d53f601dde749997ba69ebb4174a7734c8db4176ba9eb6e8c85528b`) succeeded (`last_cmd_tx_sts=0x1` means transfer return `0`) but still left `actual_brightness=0` and `num_bl_frames=0`. AMOLED observe runs through `042` held the same stable but dark RM state. `bootimg-d6-clear-drm-rm69260-sysfs-backlight-hid-042` (`sha256=8bf55c936cab56f1d2a27930c6a58a30001fafbeaeccb328db43a99bbde4a855`) is not a backlight datapoint because it was built with the generic pre-keyboard wrapper and never packaged/bound the display module closure; `/dev/dri/card0`, RM69260 debugfs, `panel0-backlight`, and `DSI-1/tx_cmd` were all absent. This is still not D3 because no visual proof exists; the active Clear D3 step is now to rebuild/run the sysfs-backlight payload through `scripts/run-nothing-phone-clear-drm-smoke-probe.sh`, then exercise `/sys/class/backlight/panel0-backlight/{bl_power,brightness}` after the known-good RM69260 KMS commit and compare it with the known-good full-packet DCS brightness transmit.

Clear AMOLED-extra validation update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-amoled-observe-hid-042` (`sha256=afa37ef33e2b8f597fe84a833ad7109b484a3d9bee8a0149b4e9e006e01ae280`, built on `build-machine`) is the decisive module-closure datapoint. Its expanded module order included `qcom-amoled-regulator.ko`, `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`, `qti_amoled_ecm.ko`, `hwmon.ko`, and `panel_event_notifier.ko`; the payload then proved `qcom_amoled_regulator`, `qti_amoled_ecm`, `hwmon`, `panel_event_notifier`, and `msm_drm` were present under `/sys/module`. The corrected RM tuple still accepted `TEST_ONLY` and real commits, DSI-1 stayed enabled, RM `CTRL_ENGINE`/`VIDEO_ENGINE` stayed `ON`, and DRM core state stayed latched through `s75`, but `actual_brightness` remained `0`. Full-packet DCS brightness transmit follow-up `d6-clear-drm-rm69260-dcs-brightness-tx-hid-040b` repeated the same negative as `039`: `last_cmd_tx_sts=0x1`, `actual_brightness=0`, and `num_bl_frames=0`. Therefore missing AMOLED companion modules are ruled out for the current dark-panel failure. The next Clear D3 image is `bootimg-d6-clear-drm-rm69260-sysfs-backlight-amoled-hid-043`, which must run the sysfs-backlight payload with the same RM/AMOLED closure as `042`; if it remains dark, inspect stock `sgm38120` regulator/rail module coverage because stock Android logs show `sgm38120` regulator activity after return while the current stage0 closure does not include an obvious SGM38120 module.

Silver panel-selection update, 2026-04-29 UTC: `bootimg-d1b-stockkmi-drm-panel-ofnode-inventory-acm-021-silver` (`sha256=a513485515fd363d7f25bded319efe2a081c0ff405b0a15c6c61d636048dc9cf`) and `bootimg-d1b-stockkmi-drm-panel-dt-property-inventory-acm-022-silver` (`sha256=cdb50dbc4e9ecd230a8494a2ad8b661e36f303c8a2cee3b1f3dd03f8c7728ea4`) proved both panel families are present in firmware DT but the stage0 DRM bind was exposing VTD/R6130. `bootimg-d1b-stockkmi-drm-topology-lock-acm-023-silver` (`sha256=fc5010bf4820f41fbad4e33698891a3a2d0d8c39fe8d59b49f6a4255d6d8622c`) showed topology reserve-lock does not fix that fallback surface. Static analysis then found the missing link: `msm_drm.dsi_display0` is a module parameter, and stage0 was loading `msm_drm.ko` with an empty option string. `bootimg-d1b-stockkmi-drm-panel-param-ofnode-acm-024-silver` (`sha256=013c8dd2ac5c5cd71950709b5fe69ffe3a7d3b8d9c9de2cd30f37afd2214074e`) preserves that module option and exposes the RM69260 debugfs node, `1260x2800` modes, connector `62`, CRTC `164`, and primary plane `86`. `bootimg-d1b-stockkmi-drm-rm69260-postmin-acm-025-silver` then proves the corrected target accepts and applies a full atomic commit, including DSI/video-engine bring-up. This moves the next D3 step from KMS acceptance to visibility and brightness closure on the correct panel.

Clear/macOS panel-selection update, 2026-04-29 UTC: `bootimg-d6-clear-drm-platform-dsi-hid-032` (`sha256=55c7c469e3c3d08170cba4b721148d7600678c571cda197c1e1466d1671c877a`) corrected the DSI platform-driver assumption on Clear: primary/secondary DSI display devices bind under `msm-dsi-display`, DSI controllers bind under `drm_dsi_ctrl`, and the mipi-dsi bus remains empty. It still exposed VTD/R6130 debugfs while RM69260 debugfs was absent. `bootimg-d6-clear-drm-panel-dt-props-hid-033` (`sha256=43f9c4572c54dee3da37044f89d901662df72b23b5b99f7fb3390806b22eb87a`) then completed a clean read-only DT-property inventory over HID: RM69260 is the BOE `dsi_video_mode` `1260x2800` node, VTD/R6130 is the Visionox `dsi_cmd_mode` `1080x2400` node, and stock Android still binds RM69260 at `1260x2800` after return. `bootimg-d6-clear-drm-selector-link-hid-034` (`sha256=13f7247465775517e7d84c6508fd76a60cfdb98c02fa097b9213ca690499a8e2`) explained the mismatch: `/proc/cmdline` carried the RM selector, but live `/sys/module/msm_drm/parameters/dsi_display0` and `dsi_display1` were blank. With the module-loader fix applied, Clear `035` and `036` now match Silver's corrected RM69260 surface and accepted target commit. Clear/macOS remains the lead same-boot D6 lane.

Clear/macOS command-DMA/frame-trigger update, 2026-04-29 UTC: the lead Clear lane split the frame-trigger variants while it was still on the fallback VTD/R6130 surface. Baseline `bootimg-d6-clear-drm-postdebugfs-cmd-dma-hid-023` (`sha256=8a4b733b8477e0a44b23dd458e64c8f5059e6945414eb502cb5436f583b50a38`) repeated the accepted full commit and turned the DSI controller/command engine/clocks on, but command-DMA counters, DSI frame count, Cesta `dsi0 en`, and actual brightness stayed at zero before Android recorded `_sde_encoder_phys_cmd_handle_framedone_timeout`. `bootimg-d6-clear-drm-ft-posted-cmd-dma-hid-025` (`sha256=dc92c4d2e6173ec45e6f41d7ad21c62a3d11a805a7d41f0d1753643a4d2a24c9`) and delayed `bootimg-d6-clear-drm-ft-posted-cmd-dma-delay-hid-026` (`sha256=88f2bc27b6a915155494e6febf9ecacd237277472f37926c87ca02551840de86`) show that connector `frame_trigger_mode=2 posted_start` avoids the immediate framedone reboot, preserves HID ACK/reboot control, and leaves `COMMAND_ENGINE=ON` with DSI clocks on, but still does not move command-DMA, frame count, backlight actual brightness, or Cesta core/bandwidth votes. The longer `bootimg-d6-clear-drm-ft-posted-observe-hidmark-026` (`sha256=c99f1769dcde35189ae109f18dccf33a4ccace794e2e9d3a09918422b9fe2aad`) held that stable-but-black state through roughly 80 seconds with DRM core state still latched. `bootimg-d6-clear-drm-dsc-ft-posted-observe-hidmark-027` (`sha256=673f858e1a7634e75f7017089abc0d0c11c0b4a09eb391f19e3116e9335938f6`) set connector `dsc_mode=1` together with posted-start; TEST_ONLY and the real nonblocking commit still returned `0`, but command-DMA counters, DSI frame count, actual brightness, and Cesta core/bandwidth votes remained at zero through the 80 second sample window, and Android reported no new kernel-panic reboot. `bootimg-d6-clear-drm-ft-serialize-cmd-dma-delay-hid-027` (`sha256=bf5b6d4c9a4ad0bd26bd8ac8e2b8b1d7b79e6a1b26bdd564a34369d2d2d02660`) shows connector `frame_trigger_mode=1 serialize_frame_trigger` is not useful on Clear: the commit returned `0`, then HID lost the tail/reboot ACK and Android recorded `_sde_encoder_phys_cmd_handle_framedone_timeout` with `panic_log_2026-04-29-05-04-17`. Keep Clear/macOS temporary `fastboot boot` as the lead D6 path, but now work from the corrected RM69260 surface; Pink/Windows should stay focused on recovery/installed-mode validation unless Clear fails or installed `boot_a` becomes required.

Done when: a shell prompt or equivalent text is visible on the device display under Expose-owned PID 1.

Clear backlight and panel-feature validation update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-sysfs-backlight-amoled-hid-043` (`sha256=b440eefcb5358dd2fd63ac6d6d1e26195d18987dc025382966514aa783e3b3ed`, payload RC `sha256=70afe6ebcabe5e9f888397bacfe8b93195c43365f7009f7457f3ff7bb8bb8107`, payload tool `sha256=c8dae2df7e3ab6b1994e05c9fa32b7909fd4449517e06a07de1ef7b8a0da4024`) ran the sysfs-backlight payload with the RM/AMOLED closure and clean Android return (`20260429T151701Z-...-orchestrator`, `20260429T151704Z-...`, `20260429T152006Z-...`). Its KMS `TEST_ONLY` and real nonblocking commit returned `0`; DSI-1 stayed `enabled`; RM `CTRL_ENGINE`/`VIDEO_ENGINE` stayed `ON`; `bl_power=0`; and sysfs writes latched `brightness=8191` then `16383`, but `actual_brightness=0`, `num_bl_frames=0`, and the follow-up full-packet DCS tx only changed `last_cmd_tx_sts` to `0x1`. Stock Android after return showed `sgm38120-regulator.ko` probe and rail toggles, so `bootimg-d6-clear-drm-rm69260-sysfs-backlight-sgm-hid-045` (`sha256=abe0185620b5642a55014ed6dc0beaf0b039886bfd8756b8f657811b4ffd7586`, payload RC `sha256=34db0bac7d24192d6e642e534d9656462cb63d364e93b68b79490b587058491b`, payload tool `sha256=c8dae2df7e3ab6b1994e05c9fa32b7909fd4449517e06a07de1ef7b8a0da4024`) added `sgm38120-regulator.ko` immediately after `qcom-amoled-regulator.ko` and before `msm_drm.ko` in the expanded module order (`line 144`); evidence (`20260429T152725Z-...-orchestrator`, `20260429T152728Z-...`, `20260429T153029Z-...`) repeated the same stable but dark result, with regulator-summary reads available but no brightness or frame movement. A panel-specific `lcm_debug` run, `bootimg-d6-clear-drm-rm69260-lcm-debug-hid-045` (`sha256=ecc3b3187d6a33c391361b55b80abc793ba26a7cd40c4c2f28f57f603994a434`, payload RC currently `sha256=15daa5bd74cd3c77e2f0d8b2b45087ceeb3954e3f8c2b2f92bbc45fd9bc37f87`), then wrote `/sys/panel_feature/lcm_debug` commands `w,0x02 0x53 0x2c` and `w,0x03 0x51 0x3f 0xff`; evidence (`20260429T153321Z-...-orchestrator`, `20260429T153324Z-...`, `20260429T153454Z-...`) shows DSI tx accepted (`last_cmd_tx_sts=0x1`) and DRM core stayed latched at `0,0,1260,2800`, but `actual_brightness=0`, `brightness` remained `6553`, and `num_bl_frames=0`. Interpretation: generic connector/sysfs/DCS brightness, AMOLED companion modules, SGM38120 regulator presence, and Nothing `panel_feature/lcm_debug` brightness writes are all insufficient; the next D3 work should target panel power/rail enablement and the driver's exact display-on/backlight sequence rather than repeating brightness writes.

Clear RM69260 display-on sequence update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-regulator-backlight-fullregs-hid-046` (`sha256=5b42401f0c49afef0d8c08c81e51800f23a8e5e094f21c3268da84c1416fbec9`) and `bootimg-d6-clear-drm-rm69260-regulator-backlight-i2cgeni-hid-047` (`sha256=e7b794c872c330deab6447af2e19da11fdd655e3b7c48dd74066c4a11ecbf624`) repeated the corrected RM KMS/backlight path with expanded regulator/full-register and I2C/GENI evidence, clean HID control, and clean Android return; both still left `actual_brightness=0` and `num_bl_frames=0`. `bootimg-d6-clear-drm-rm69260-vid-on-sequence-hid-047` (`sha256=67cee761f0f0c09e57c71f13723f6545547e6029ef7546a1b20e48e069d6f6e3`, payload RC `sha256=53e781e3881cd5ae13aa249839df04be6114c5495dc290caaec7f908f5fea0b0`) then replayed the 48 DT-extracted RM69260 `timing@0` `vid-on-commands` packets after the known-good KMS commit. Evidence is `20260429T160901Z-d6-clear-drm-rm69260-vid-on-sequence-hid-047-orchestrator`, `20260429T160904Z-d6-clear-drm-rm69260-vid-on-sequence-hid-047`, and `20260429T161206Z-d6-clear-drm-rm69260-vid-on-sequence-hid-047`; host HID saw `input_report_count=113`, `send_report_count=2`, and `device_found_count=1`, and Android returned on slot `_a` with `sys_boot_completed=1`. The atomic TEST_ONLY and real commits returned `0`, DSI-1 stayed `enabled`, RM `CTRL_ENGINE`/`VIDEO_ENGINE` stayed `ON`, and the DT sequence completed with `last_cmd_tx_sts=0x1`, but `actual_brightness=0` and `num_bl_frames=0` persisted through the hold. This supersedes the earlier sysfs-backlight next-step note: command delivery, display-on, and brightness packet acceptance are now proven insufficient, so the lead Clear D3 work should pivot to SDE/Cesta/power-vote/frame-kickoff state and DRM/SDE private-property constraints on the corrected RM69260 video-mode surface.

Clear RM69260 rail/probe-order update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-i2cgeni-vid-on-hid-048` (`sha256=78612e7c35b1c76d4ed2f1cad4a15f989d9be73552ec0ff39c78ededc9dc39e8`) combined `msm_gpi.ko`, `i2c-msm-geni.ko`, AW/SGM/AMOLED regulator modules, the corrected RM KMS commit, the DT `vid-on-commands`, sysfs brightness, and full-packet DCS brightness. It cleanly returned to Android (`20260429T162032Z-...-orchestrator`, `20260429T162035Z-...`, `20260429T162335Z-...`) and proved the important I2C change: both `0-0028` AW37004 and `0-0035` SGM38120 enumerate in stage0, AW is bound to `/sys/bus/i2c/drivers/aw37004`, but SGM still lacks a driver symlink. The follow-up bind diagnostic `bootimg-d6-clear-drm-rm69260-i2cgeni-rails-vidon-bind-hid-048` (`sha256=c46b9f1e046d911e212d3da03b3c7256c17d06a6c40da4f4a1632fe81fb6675d`, evidence `20260429T162702Z-...-orchestrator`, `20260429T162705Z-...`, `20260429T163016Z-...`) showed forced qcom-amoled bind fails with `EINVAL`, forced AW bind fails with `EBUSY` because it is already bound, and forced SGM bind fails with `EAGAIN`; one second later qcom-amoled and SGM are still unbound. Its kmsg sample shows `qcom-amoled-regulator` failing probe with `amoled_parse_dt: Unknown peripheral type 0x0` / "Failed to parse DT params". The same run still reaches a latched `1260x2800` DRM state, DSI-1 `enabled`, RM `CTRL_ENGINE`/`VIDEO_ENGINE` `ON`, accepted DT/DCS command tx (`last_cmd_tx_sts=0x1`), and Cesta `dsi0 en:1` with bandwidth/core-clock votes, but `actual_brightness=0` and `num_bl_frames=0`. Therefore Cesta vote absence is no longer the lead blocker.

Clear SGM38120 bind diagnostic update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-sgm38120-binddiag-hid-049` (`sha256=8979c3882dc468ca554faa229f91d79f33257937bd5ea15b49ee05cbace5c445`, payload RC `sha256=364aff60d920c4bf736ea2ba57c20907bf1f0ecb1019e978e65e144148b5628e`, evidence `20260429T164855Z-...-orchestrator`, `20260429T164858Z-...`, `20260429T165208Z-...`) narrowed that rail blocker. The SGM node is present and `okay` at `0-0035`, advertises `sunshine,sgm38120`, and has `irq-gpios`, `reset-gpios`, `vin12`, `vin34`, `vin5`, `vin6`, `vin7`, and `SGM_L1M` through `SGM_L7M` regulator children. Three manual SGM binds over roughly nine seconds still returned `EAGAIN`, with no native `RESET GPIO` or `chip_id` logs before handoff. Stock Android then bound the same device on the same boot, logged reset GPIO `720`, `chip_id 0xd9`, and LDO setup. Stock Android also logs the qcom-amoled `-22` parse failure before successful SGM probe, so qcom-amoled is now a lower-confidence root cause. The next Clear D3 work is a cleaner delayed rail-bind probe: avoid `sgm38120` in payload labels/probe tags, extend the pre-handoff bind window, capture GPIO/pinctrl state for GPIO 720 and the SGM DT phandles, and only then re-run the known-good RM69260 KMS liveness sample.

Clear RM69260 Cesta/SGM closure update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-sde-cesta-props-hid-048b` (`sha256=77fa49cf4aa5bcabb744ef5938b1c40b2a8729a4f4bdbafbc0e3c20c22e95664`, payload RC `sha256=d9b9b6949ece8991d1055be559f1b05568e32b53cb44a0d61adf11480b38a86b`, evidence `20260429T163407Z-...-orchestrator`, `20260429T163710Z-...`) proved the corrected RM KMS commit already drives Cesta for DSI: after the commit, `client1:dsi0 en:1`, `pwr_override:1`, `vote_state:1`, `aoss_cp_level:4`, core clock `660000000`, and bandwidth `14200000000` were present while `actual_brightness=0` and `num_bl_frames=0` stayed dark. The subsequent pinctrl closure `bootimg-d6-clear-drm-rm69260-sgm-deferred-hid-049` (`sha256=7653537d16b3f7ac504d1a5ca5d1ed97e7c790cb4deff124b1676d0847d2040c`, payload RC `sha256=926fdfc3bbfd7e348e6f0c668ad8cfb98375950e531a932ac90fcae8f4a3b442`, evidence `20260429T165558Z-...-orchestrator`, `20260429T165922Z-...`) added `pinctrl-spmi-gpio.ko` and `pinctrl-spmi-mpp.ko`; stage0 then saw both modules, SGM was already bound at `0-0035` with `DRIVER=sgm38120`, and manual SGM bind attempts changed from `EAGAIN` to expected `EBUSY`. The same run still latched the `1260x2800` RM target commit with DSI-1 enabled, RM `CTRL_ENGINE`/`VIDEO_ENGINE` on, Cesta votes present, and accepted DSI command tx, but `actual_brightness=0` and `num_bl_frames=0` persisted. Interpretation: SPMI pinctrl fixed the SGM rail probe dependency, and Cesta vote absence is ruled out; the active Clear D3 blocker is now downstream frame/backlight latch on the corrected RM video-mode surface. Keep Pink/Windows on recovery and installed-mode validation unless Clear fails or installed `boot_a` becomes required.

Clear RM69260 frame-trigger closure update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-ft-posted-pinctrl-hid-050` (`sha256=006683d6e622888239ca689bbcd37007157df26aba369be4b5c897c1243e5587`, payload RC `sha256=d01bdf7429fe45e17e5faacbd083775183f03984326f59264382c9ffe10bb5b0`, payload tool `sha256=7f797f8cbaba36d2be10c6ba3bee911e1625443094ebb9c461beac2e40c808d4`) carried the SPMI pinctrl/SGM closure into an RM `ft-posted-cmd-dma` test. The valid pinned run is `20260429T171817Z-d6-clear-drm-rm69260-ft-posted-pinctrl-hid-050b-orchestrator`, with post-Android evidence `20260429T172155Z-d6-clear-drm-rm69260-ft-posted-pinctrl-hid-050b`; an earlier unpinned `050` attempt overlapped another wrapper and is not a payload result. HID stayed healthy (`input_report_count=106`, `send_report_count=2`, `device_found_count=1`) and Android returned cleanly, but the payload failed before the real commit: `payload_drm_atomic_frame_trigger_prop_failed conn=62 errno=2`, then `payload_drm_target_done result=failed step=atomic_test method=none pending=0 errno=2`. Stage0 still showed `pinctrl-spmi-gpio.ko`, `pinctrl-spmi-mpp.ko`, and SGM bound with `DRIVER=sgm38120`; because the atomic test failed, RM engines, Cesta votes, `actual_brightness`, and `num_bl_frames` all stayed at zero/off. Interpretation: `frame_trigger_mode` belongs to the fallback connector family and is not present on corrected RM connector `62`, so fallback VTD/R6130 frame-trigger results are not transferable to the RM69260 video-mode surface. Next RM-specific tests should use properties present on connector `62`, such as `dsc_mode`, `topology_control`, and connector `brightness`, rather than retrying frame-trigger variants.

Clear RM69260 DSC property update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-dsc-enabled-pinctrl-hid-051` (`sha256=05896b36c44b806269ce2ebda00a2b601d85ee696da52a80fedb6fec9a40ebb5`, payload RC `sha256=0161e8a0ecd223f3402c36b45eaeb87a17fc90c17f90aa5fc38b02c97bf2741a`, payload tool `sha256=7f797f8cbaba36d2be10c6ba3bee911e1625443094ebb9c461beac2e40c808d4`, evidence `20260429T173404Z-...-orchestrator`, `20260429T173742Z-...`) set connector `62` `dsc_mode=1` with the same SPMI pinctrl/SGM module closure. HID control was clean (`input_report_count=157`, `send_report_count=2`, `device_found_count=1`) and Android returned on Clear with `sys_boot_completed=1`. Stage0 saw `pinctrl-spmi-gpio.ko`, `pinctrl-spmi-mpp.ko`, and SGM bound at `0-0035` with `DRIVER=sgm38120`; the DRM target logged `payload_drm_atomic_dsc_prop id=74 value=1`, foreground `TEST_ONLY ret=0`, child real nonblocking commit `ret=0`, and `payload_drm_target_done result=ok step=atomic_child method=target-atomic-child-nonblock errno=0`. The commit still held RM `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, Cesta `client1:dsi0 en:1` with core clock `660000000` and bandwidth `14200000000`, and command-DMA success lines, but `actual_brightness=0` and `num_bl_frames=0` persisted through s0, s5, and s25 with `payload_done failures=0`. Interpretation: explicit DSC mode does not unlock the downstream frame/backlight latch. The next RM property move is `topology_control`, starting with `topology-reserve-lock-cmd-dma`.

Clear RM69260 topology and plane-constraint update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-topology-lock-pinctrl-hid-052` (`sha256=6432089555e96a8fb05cb637f0139bbfc5c7581ace083d541f0a23cdf89f025c`, evidence `20260429T175248Z-...-orchestrator`, `20260429T175252Z-...`, `20260429T175628Z-...`) accepted both the foreground atomic test and real commit with SPMI pinctrl/SGM present, but repeated the same dark result: RM clocks and command-DMA success were visible, while `actual_brightness=0` and `num_bl_frames=0` persisted through s25. A corrected active-CRTC plane-only smoke, `bootimg-d6-clear-drm-rm69260-plane-only-hid-049f` (`sha256=5726efd5895624a4827b428701876276e3538787309ccc6061bad3cd6bbb840e`, evidence `20260429T181045Z-...-orchestrator`, `20260429T181048Z-...`, `20260429T181409Z-...`), used current CRTC `164`, current mode `1260x2800`, primary plane `86`, and a 1080x2400 dumb buffer without connector/CRTC property writes or `ALLOW_MODESET`; legacy `SETPLANE` and atomic plane-only `TEST_ONLY` both failed `EINVAL` for `XR24` and `AR24`. The focused property diagnostic `bootimg-d6-clear-drm-rm69260-plane-props-hid-050` (`sha256=4fdc2d1cbb2b75f2e76d2fe514c61f37ef8bfeb2625bccaf37d648f609c39e5d`, evidence `20260429T182147Z-...-orchestrator`, `20260429T182150Z-...`, `20260429T182510Z-...`) ruled out the easy format/modifier answer: plane `86` advertises 48 formats, one linear modifier, and both `XR24` and `AR24`; its selected private properties were neutral. The important state-coupling clue is that a new DRM-master view sees connector `62` `CRTC_ID=0` while CRTC `164` remains active and plane `86` still reports `CRTC_ID=164`. The next D3 work should not spend more runs on unsupported plane-only shortcuts.

Clear RM69260 no-modeset and brightness closure, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-current-no-modeset-hid-053` (`sha256=06a5d9a2fcf13197ddc9629ff980df8eaa893e13a4ad158573c43343e909a084`, evidence `20260429T182827Z-...-orchestrator`, `20260429T182830Z-...`, `20260429T183152Z-...`) explicitly restated connector `62`, CRTC `164`, plane `86`, mode `1260x2800`, and the current framebuffer geometry without `DRM_MODE_ATOMIC_ALLOW_MODESET`; the atomic `TEST_ONLY` failed `EINVAL`, so the RM path requires an allowed modeset to rebind the connector/CRTC under our stage0 DRM master. `bootimg-d6-clear-drm-rm69260-brightness-hid-054` (`sha256=879d6f709a6a3cad1ff72f99259c215d12510c475b95d3be0169102cd36d19db`, evidence `20260429T183440Z-...-orchestrator`, `20260429T183443Z-...`, `20260429T183814Z-...`) then repeated the allowed full target with connector/sysfs brightness at `16383`: `TEST_ONLY ret=0`, real commit `ret=0`, framebuffer `fb=71` latched on connector `62`/CRTC `164`/plane `86`, DSI-1 became `enabled`, RM byte clock was `170035200`, Cesta votes were present, and command-DMA success lines were present. The exported brightness value latched, but `num_bl_frames=0` persisted through s0, s5, and s25. Interpretation: D3 is no longer blocked by basic KMS acceptance, pixel format, modifier, private plane defaults, SGM binding, Cesta votes, DSC/topology toggles, or exported brightness values. The active Clear lane should now target the downstream DSI/panel/backlight latch path with concise regulator/panel-state probes rather than more connector/mode combinations.

Clear RM69260 tracefs/static backlight correction, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-tracefs-discovery-hid-056` (`sha256=813ab2fa48693943118299125e6f2b2cf861ccac1c8e0c22e5acc66dcb229b35`, payload RC `sha256=ffa94de2de897a94693c9538a97f9e225d366cda76fae74b20c4b27a0bcecb28`, evidence `20260429T192720Z-...-orchestrator`, `20260429T192723Z-...`, `20260429T192900Z-...`) mounted tracefs at `/sys/kernel/tracing` and `/sys/kernel/debug/tracing`, but the stock user build exposes only the `nop` tracer: `set_ftrace_filter` is absent and writes to tracer controls return `EINVAL`. Do not spend more Clear boots trying ftrace until the kernel/tracing surface changes. Static inspection of stock `msm_drm.ko` also shows `sde_backlight_device_get_brightness()` always returns zero, so `/sys/class/backlight/panel0-backlight/actual_brightness=0` is no longer a useful hardware-light signal. The useful negative is now attended darkness plus `num_bl_frames=0`; the next Clear D3 probe should compare regulator consumers/enable counts and SGM LDO enable order around the accepted RM commit, not chase ftrace or more brightness writes.

Silver/Linux corrected-init registration and visible-frame update, 2026-04-29 UTC: `bootimg-d1b-stockkmi-drm-rm69260-display-registration-diag-acm-045-silver` (`sha256=334ce42d24685226ada8e65444a39d1eed153cab0ca62309a39cb623bc2e41ba`, evidence `20260429T190810Z-...`) was a useful ACM/rail proof but not a valid DRM-registration negative: it was built from an older native init that treated `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:` as a literal filename, so `msm_drm` never loaded and `/dev/dri/card0` disappeared while AW37004 and SGM38120 were already bound. The corrected-source rerun `bootimg-d1b-stockkmi-drm-rm69260-display-registration-diag-acm-046-silver` (`sha256=f3bb3dd507aef05e80a14ff6b8542e15bba90c65b128571e3fed8692e94cfbdd`, replacement kernel `sha256=fc870cd8dce7c31c39eeef15d4d7821a4ddc1c67cd46f2288ce2bcfeea43633c`, evidence `20260429T192143Z-...`) restored the module-option parser and proved the valid registration surface: `/sys/module/msm_drm/parameters/dsi_display0` read back the RM selector, `/dev/dri/card0`, `card0-DSI-1`, DRM debugfs, and RM panel debugfs existed, AW/SGM were bound, MDSS MDP linked to `msm_drm`, primary DSI linked to `msm-dsi-display`, and Android returned over ACM with `monitor_rc=0`. `bootimg-d1b-stockkmi-drm-rm69260-i2cgeni-rails-vid-on-fixedinit-acm-047-silver` (`sha256=aab4d7ef7fe1826a75365078f84f1f0ee466252dddeb784a15a260508c1abe64`, replacement kernel `sha256=3fd87b72a46a4e09aaa3fa2db35f1cf58fd37548e7f6c500f7c655717b9f7a48`, payload RC `sha256=5e45c59b0f5f75aea27f55af64c8093717816e698cfa9c1e6926abb966173d98`, evidence `20260429T194204Z-...`) then reran the visible-frame/vid-on path from corrected init: AW/SGM stayed bound, atomic `TEST_ONLY` and real nonblocking commits returned `0` on connector `62`/CRTC `164`/plane `86`, DSI-1 became `enabled`, RM `CTRL_ENGINE`/`VIDEO_ENGINE` turned `ON`, command-DMA stats reported successful command lines, DT sleep-out/display-on and raw `513fff` brightness tx succeeded, and Cesta `client1:dsi0` votes were present. The blocker persisted exactly: `brightness=16383` but `actual_brightness=0` and `num_bl_frames=0` through `s6`. Therefore the earlier fixed-rail Silver runs that lost `card0` should be treated as old-init artifacts, while the corrected Silver lane now matches Clear: the next D3 work is downstream DSI/panel/backlight latch tracing, not KMS selection, rail binding, Cesta votes, or kernel config changes.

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

Default routing: spend the majority of D6 operator time on Nothing until a hard display/input/rootfs wall appears, but keep roles distinct: Clear/macOS/temporary `fastboot boot` owns same-boot control for now, while Pink/Windows owns recovery readiness and installed-mode `boot_a` validation.

### Pixel 10 Pro XL

Role: hedge and research lane.

Strengths:

- source-built common/GKI kernel can boot transiently
- `init_boot` wrapper can run real `expose-init` as PID 1
- durable buildprop evidence works for handoff probes
- early Tensor storage now works with a documented Pixel-specific module closure
- Pixel tooling and factory-image path are reproducible

Risks:

- Pixel writable-rootfs target/recovery mapping is still undecided
- display path is vendor-module DRM/KMS; the handoff-marker lane now exposes `card0` and accepts a target atomic commit, but no-handoff physical visibility is not proven
- Linux build-host ACM/HID evidence remains weak on Pixel no-handoff; the latest ACM no-handoff attempt ended `result=no_device`
- stock Android graphics do not imply Expose-native graphics

Default routing: Pixel S0.P is no longer blocked, D1a.P has a Path B stock inventory, and the handoff-marker lane now has `card0` plus a successful KMS target commit. Treat Pixel as a display-substrate co-lead candidate, but keep Nothing as the D6 lead lane because Nothing has stronger no-handoff evidence/control. Do not start destructive Pixel rootfs work until a separate target/recovery decision exists. Do not repeat unattended Pixel no-handoff visible/ACM runs unchanged; the next useful Pixel move is either an attended visible-hold observation with the proven `497:31:252:1344x2992:XR24` tuple or a new retained/live no-handoff evidence channel. Future Pixel builds belong on the Hetzner builders; `build-machine` remains the attached-phone orchestration host.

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

**R2 - Pixel storage no longer blocks S0.P, but Pixel persistence can still damage recovery.** Tensor UFS now binds in stage0 with the documented module closure and read-only metadata mount works, but writable-rootfs target mapping has not been made concrete. *Mitigation:* do not treat S0.P success as write approval. Require a Pixel-specific rootfs target/recovery decision before any destructive write, and keep Pixel as a hedge until display/input and persistence risks are also mapped.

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
6. Which Pixel rootfs target, if any, has an acceptable recovery map now that Tensor UFS stage0 visibility is proven?
7. Does Pixel 10a have materially different storage/display behavior from Pixel 10 Pro XL?
8. If only Pixel reaches display first but Nothing reaches storage first, which single lane has the shortest credible remaining path under Strategy rule 6?
9. When D6 succeeds, should the next LLP continue toward Bar A on the same device or pivot immediately to reference-phone-critical subsystems?
10. What is the lowest-friction Pixel evidence channel for the next D1b run: Linux HID/ACM permissions, macOS HID monitoring, or a retained Android-visible marker?
11. Can Pixel's proven `card0` / KMS target commit be made physically visible under no-handoff, and what retained/live evidence channel should replace the failed ACM/data-marker routes?
12. If 0114's `/sys/class/graphics` empty observation reflects pre-module state rather than a hard kernel limitation, what minimum module load is required before D1b can fairly classify Nothing as Path A vs Path B?
