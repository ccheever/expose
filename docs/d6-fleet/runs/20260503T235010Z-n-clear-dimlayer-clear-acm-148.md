# N-CLEAR Dim Layer Clear ACM 148

Time: 2026-05-03T23:50:10Z
Lane: `N-CLEAR`
Agent: Codex N-CLEAR
Attention: unattended
Result: negative, recovered to stock Android

## Goal

Test the source-backed stock `HWDeviceDRM::AddDimLayerIfNeeded` no-dim-layer side effect by adding CRTC `dim_layer_v1=0` to the known first-frame 120 Hz RM69260 foreground atomic request. A proof would be any retained built-in-display progress beyond the BL-scale `147` baseline: nonzero `num_bl_frames`, sustained VSYNC/FPS/frame count, command-DMA frame fields, or visible text. A disproof is an accepted/latching atomic with `dim_layer_v1=0` and the same dark counters.

## Artifact

- Label: `bootimg-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148`
- Local image: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148/boot.img`
- Builder image: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148/boot.img`
- `boot.img` sha256: `65d0da2309b7c4d1590e2ee95673efa8c2be5660b38be78478c87905173cff55`
- Payload tool source sha256: `6bde8bf7b4c04ff659e06919b00098bf4b582afafdb65fad66363e92fb02fda7`
- Payload RC source sha256: `434820237f28689bf7d4bcb915dafbefc7d5f653febce49b9ebe8bb6f69f81a2`
- Stage0 payload manifest sha256: `388d1f622e95fdb53d893039ee2b364708600461fd2e65773c2008ac86df2717`
- Source commit containing the RC: `1bd1681 phase0: add RM69260 dim layer clear payload`

## Claims

- Board claims: `this-mac-usb`
- Filesystem lock: `~/.expose/d6-fleet/locks/this-mac-usb.lock`
- Serial pinning: `ANDROID_SERIAL=00339362A001843`, `FASTBOOT_SERIAL=00339362A001843`
- No destructive rootfs write is authorized or attempted. The payload only uses the established metadata `/aconfig` evidence-writer path from the prior Clear display probes.

## Command Plan

1. Confirm Clear is visible as `00339362A001843`.
2. Run `scripts/run-nothing-phone-boot-probe.sh` with ACM monitoring enabled, final ACM `reboot`, and metadata pattern `expose-clear-d3-dimlayer-clear-*`.
3. If the runner exits in fastboot, use serial-pinned `fastboot reboot`, wait for stock Android, and collect post-Android evidence with the same metadata pattern.
4. Release the board claim and lock after the post-run board update.

## Expected Recovery

Temporary `fastboot boot` should return to fastboot or stock Android. Recovery command is serial-pinned `fastboot -s 00339362A001843 reboot`. If stock Android fails to return, leave the lock in place, preserve evidence, and do not start another phone action.

## Result

The source-backed CRTC `dim_layer_v1=0` side effect was accepted and latched into the first-frame 120 Hz foreground atomic request, but it did not start built-in-display scanout. Clear returned to stock Android on slot `_a` after a serial-pinned fastboot reboot.

## Evidence

- Orchestrator: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T235136Z-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148-nowrap-orchestrator`
- Runner bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T235136Z-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148-nowrap`
- Post-Android bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T235923Z-post-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148-nowrap`
- Durable target result: `/metadata-aconfig/expose-clear-d3-dimlayer-clear-drm-target.txt`
- macOS ACM monitor: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T235136Z-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148-nowrap-orchestrator/macos-acm-monitor-2`

Key retained facts:

- `payload_drm_atomic_dim_layer_clear_prop id=184 value=0`
- `result=ok step=atomic_foreground method=target-atomic-foreground-nonblock target_option=stock-mode120-firstframe-dimlayer-clear-real-compact`
- Target tuple: connector `62`, CRTC `164`, plane `86`, `fb=71`, `fb_format=AB24`, mode `1260x2800x120vid`, LP `0`, brightness `16383`, CRTC `idle_pc_state=1`, and `crtc_dim_layer_clear_set=1`
- During the live hold: RM `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, Cesta `client1:dsi0 en:1`, command-DMA line fields nonzero, but `num_bl_frames=0`, `VSYNC=0 AVR_STATUS=-61`, FPS `0.0 frame_count:0`, and command-DMA frame fields `0000`
- After the foreground fd closed: RM/Cesta released, `num_bl_frames=0`, `VSYNC=0 AVR_STATUS=-32`, FPS `0.0 frame_count:0`, and command-DMA frame fields still `0000`

Recovery facts:

- Runner summary: `saw_fastboot_handoff=yes`, `result=fastboot`
- Orchestrator summary: `runner_rc=2`, `fastboot_reboot_rc=0`, `adb_ready_after=yes`
- Post-Android summary: stock fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, slot `_a`, `sys_boot_completed=1`, `verifiedbootstate=orange`, `flash_locked=0`
- ACM control opened `/dev/cu.usbmodem2101` and wrote `status` and `reboot` successfully, but `serial_read_bytes=0`
- Board claim and local `this-mac-usb` filesystem lock were released after the post-run update.

## Interpretation

Close `dim_layer_v1=0` as accepted-but-insufficient on the Clear first-frame 120 branch. The probe confirms a stock `HWDeviceDRM::AddDimLayerIfNeeded` no-dim-layer side effect, but the D6 display blocker remains below accepted KMS, expected-present, early-wakeup, LP/brightness/idle-PC, connector BL scale, CRTC dim-layer clear, live RM/Cesta enablement, and command-DMA line activity. Do not repeat dim-layer-clear-only variants without a new source clue.
