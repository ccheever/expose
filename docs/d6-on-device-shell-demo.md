# D6: On-Device Shell Demo — Reproduction And Recovery

**Status:** Stub (placeholder; body completed when the winning lane is locked)
**Required by:** LLP 0120 §D6 deliverables 2
**Author:** Charlie Cheever / Claude
**Date:** 2026-05-02
**Related:** LLP 0107, LLP 0113, LLP 0120, LLP 0126, LLP 0128, LLP 0130, `docs/nothing-rootfs-target-decision.md`

This document is the operator-facing recipe for the D6 demo. It is
intentionally a stub today: the winning lane (display path, USB topology,
specific unit, and boot mode) is not yet locked. Section headers are pinned
now so each section can be filled in as the corresponding gate closes,
without waiting for D6 to land before the demo doc exists.

When this document is complete it must let a non-operator reproduce the demo
end-to-end from a stock-baseline phone.

## Demo Contract

What "D6 achieved" means on the day of the demo. Mirror LLP 0120 §"What D6
Does And Does Not Mean" §"Required" so the contract is local to this doc.

TBD when winning lane is locked. Must enumerate:

- Expose-built kernel active.
- Expose-owned PID 1, no `execve` of stock `/init` for the demo session.
- Boot path host-repeatable from cold or bootloader start.
- Visible text on the built-in display.
- Physical USB-C keyboard producing per-keystroke echoed characters in the
  on-screen shell.
- File written from the shell to on-device rootfs.
- File survives `reboot` and at least one physical power cycle.
- Exact image, source ref, partition layout, recovery procedure documented
  here.
- Non-operator reproduction completed.
- Evidence/control transition through the USB-host keyboard phase recorded.

Explicit non-goals: GPU acceleration, touch, Wi-Fi, telephony, modem, audio,
camera, sensors, accessibility, package management, OTA, safe mode, daily
driver. These remain post-D6.

## Environment Contract

Pin the exact bench needed to reproduce.

TBD when winning lane is locked. Must record:

- **Device unit:** name (Clear / silver / pink / Pixel 10 Pro XL), serial,
  active slot at start, stock baseline image hash.
- **Host:** physical machine name, OS version, USB controller, attached
  cables. Cross-reference LLP 0126.
- **Cable:** vendor, length, cable spec (USB-C 3.x, full-feature vs
  charge-only).
- **Hub:** vendor, model, powered/unpowered, upstream port count.
- **Keyboard:** vendor, model, USB or USB-C, HID compliance class.
- **Cloud builder:** Hetzner builder name and SSH access path per LLP 0126.
- **Source ref:** repo commit hash for kernel, initramfs payload, expose-tool,
  and any RC files in the boot image.

## Pre-Demo State

The exact stock-baseline state the device must be in before starting the demo.

TBD. Must record:

- Verified boot state (`orange`, `veritymode=enforcing`, etc).
- ADB visibility from stock Android.
- Fastboot reachability.
- Pre-demo `getprop` fingerprint and `fastboot getvar all` output paths.
- Pre-demo metadata partition snapshot path (per `nothing-rootfs-target-decision.md`).
- Pre-demo recovery image staging confirmed.

## Boot Mode And Image

Whether the demo uses `fastboot boot` or installed `boot_a`, with the exact
image path and hash.

TBD. Must record:

- Boot mode: `fastboot boot` (default per LLP 0120 §"Explicit allowances")
  or installed `boot_a`.
- Image path on host.
- Image SHA-256.
- Replacement kernel SHA-256, build ID.
- Initramfs manifest SHA-256.
- Stage0 payload manifest SHA-256.
- Native init SHA-256 and configuration flags (`native_init_usb_role_force`,
  etc).

## Reproduction Steps

The end-to-end recipe a non-operator follows from stock baseline to demo and
back to stock baseline.

TBD. Must enumerate:

1. Confirm pre-demo state per "Pre-Demo State" above.
2. Stage the demo image on the host.
3. Reboot to bootloader.
4. Issue the documented boot command (`fastboot boot ...`).
5. Move to the powered hub / keyboard topology at the documented handoff
   point.
6. Confirm visible text on the built-in display matches the documented
   anchor.
7. Type the documented key sequence on the physical keyboard.
8. Confirm each printable key is echoed on the on-screen input, Backspace
   visibly edits the line, and Enter commits the line.
9. Run the documented shell commands to write the marker file:
   `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`.
10. Reboot.
11. Re-enter the documented Expose boot path.
12. Read the marker back from the Expose shell.
13. Power off; physical power cycle.
14. Re-enter the documented Expose boot path.
15. Read the marker back from the Expose shell again.
16. Reboot to stock Android.
17. Confirm post-demo state per "Post-Demo State" below.

## Evidence / Control Transition

How the same-boot evidence/control surface (E1) transitions when the USB-C
port switches from gadget control to host keyboard.

TBD. Must record one of:

- USB gadget setup followed by keyboard-mode visible/persistent proof.
- Expose-side storage writer that captures the post-switch state.
- Proven dual-channel dock/topology that maintains both control and host.

Each of those records the structured E1 status captured immediately before
the role switch and the post-switch on-screen self-proof: kernel build ID,
PID 1 identity, no stock `/init` handoff, mounted rootfs target, persisted
marker readback.

## Post-Demo State

The state the device must end in after the demo, and the recovery steps if it
does not.

TBD. Must record:

- Expected end state: stock Android on the documented slot, FBE userdata
  wipe acknowledged per `nothing-rootfs-target-decision.md`.
- Verification: post-demo `getprop` matches baseline; metadata partition
  reaches expected post-erase shape.
- Recovery steps if the device is in fastboot, EDL, or any non-baseline
  state. Cross-reference LLP 0113.

## Recovery Procedure

Exact steps to return the device to stock baseline if the demo is interrupted
or fails at any step.

TBD. Must enumerate:

1. From running Expose shell: documented exit-to-bootloader command.
2. From bootloader: `fastboot erase metadata` plus any other documented
   resets.
3. From Pink/Windows EDL state: `NothingFlashTool` / `25111Pro` path per
   LLP 0113 §"What To Do From Each State".
4. Recovery image staging: paths and SHA-256 hashes that must already be on
   the host before starting the demo.

## Per-Lane Status

Per LLP 0120 §D6 deliverable 6: status of every non-winning lane.

TBD. Must enumerate, for each of Nothing-Clear, Nothing-silver, Nothing-pink,
Pixel 10 Pro XL, and Pixel 10a (if active):

- D-level reached (D1 / D3 / D4 / S1 / D6).
- Current blocker.
- Whether the lane remains active under a successor LLP.

## Demo Video

Path to the recorded demo video and a short shot list mapped to the
reproduction steps above.

TBD.

## Non-Operator Reproduction Record

Per LLP 0120 §"Pre-Sprint Actions" B.6, the non-operator reproduction must
be scheduled and recorded.

TBD. Must record:

- Non-operator name.
- Reproduction date.
- Host used (must match the environment contract).
- Result: pass / fail / partial, with the failing step if any.
- Any deviation from the reproduction steps and the reason.
