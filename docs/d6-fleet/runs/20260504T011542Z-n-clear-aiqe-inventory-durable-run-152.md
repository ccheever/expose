# N-CLEAR Durable AIQE Inventory Run 152

Time: 2026-05-04T01:15:42Z
Lane: `N-CLEAR`
Agent: Codex N-CLEAR
Attention: unattended, this-Mac USB claimed
Result: negative AIQE inventory; recovered to stock Android

## Goal

Run staged durable artifact `bootimg-d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152` on Clear to recover the RM69260 AIQE panel-feature report through `/metadata/aconfig` even if ACM output or final control writes fail.

## Evidence

- Orchestrator evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T011542Z-d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152-nowrap-orchestrator`
- Boot image: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152/boot.img`
- Baseline before probe: ADB state `device`, stock fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, bootloader `00324-PAKALA-1`, slot `_a`, bootloader state `unlocked`
- Pre-probe bootloader capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T011545Z-pre-d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152-nowrap-fastboot`
- Runner observed `saw_fastboot_handoff=yes` and returned `result=fastboot`
- Host serial monitor opened `/dev/cu.usbmodem2101` at `2026-05-04T01:16:21Z`; the first `status` write returned `result=ok`
- ACM output retained 2,225 bytes, including `EXPOSE ack command=status tick=4` and stage0 ticks through `tick=45`
- Final `reboot` write returned `result=failed` with `Device not configured` after the device dropped back to fastboot
- Host USB monitor completed with `serial_change_count=2`, `iousb_change_count=15`, `usbhostdevice_change_count=15`, and `snapshot_count=23`
- Post-probe bootloader capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T011711Z-post-d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152-nowrap-fastboot`
- Serial-pinned recovery command: `fastboot -s 00339362A001843 reboot`
- Post-Android evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T012053Z-post-d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152-nowrap`
- Post-Android state: serial `00339362A001843`, stock fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, slot `_a`, `sys_boot_completed=1`, `verifiedbootstate=orange`, `flash_locked=0`

## Recovered Metadata

Only two durable files were recovered:

```text
expose-clear-d3-aiqe-inventory-phase.txt
expose-clear-d3-aiqe-inventory-card0-wait.txt
```

Their contents were:

```text
version=1,label=d3-clear-aiqe-inventory,phase=start
label=wait_card0
path=/dev/dri/card0
phase=waiting
waited_ms=3000
exists=0
```

No `panel-feature-drm`, `panel-feature-aiqe`, `plane-props`, `drm-target`, or kmsg inventory files were recovered.

## Interpretation

Artifact `152` fixed the run-151 observability gap enough to prove ACM status control and durable `/metadata/aconfig` readback, but it was built with a too-short `STAGE0_CONTROL_SECONDS=8` control window. The payload was killed while still in its early `/dev/dri/card0` wait, so the recovered `waited_ms=3000 exists=0` marker is primarily a payload-lifetime failure, not a complete DRM readiness result. This run does not answer whether `SDE_DSPP_AIQE_AI_SCALER_V1` is a live feature-resource/blob and should not be used as the basis for a display-write candidate.

The next Clear AIQE attempt should first keep the payload alive long enough to finish, then ensure the same RM69260 DRM module closure used by prior foreground probes is active before reading panel-feature data.

## Recovery

Recovered. Clear reappeared in fastboot as serial `00339362A001843`; a serial-pinned `fastboot reboot` returned it to stock Android on slot `_a` with `sys.boot_completed=1`.
