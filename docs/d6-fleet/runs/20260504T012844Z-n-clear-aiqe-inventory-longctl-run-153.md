# N-CLEAR AIQE Inventory Long-Control Run 153

Time: 2026-05-04T01:28:44Z
Lane: `N-CLEAR`
Agent: Codex N-CLEAR
Attention: unattended, this-Mac USB claimed
Result: negative DRM inventory; recovered to stock Android

## Goal

Run long-control artifact `bootimg-d6-clear-drm-rm69260-aiqe-inventory-longctl-acm-153` to give the durable RM69260 AIQE inventory more time than artifact `152`, while retaining the ACM status channel.

## Evidence

- Orchestrator evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T012844Z-d6-clear-drm-rm69260-aiqe-inventory-longctl-acm-153-nowrap-orchestrator`
- Boot-runner evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T012847Z-d6-clear-drm-rm69260-aiqe-inventory-longctl-acm-153-nowrap`
- Boot image: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-aiqe-inventory-longctl-acm-153/boot.img`
- Boot image SHA-256: `7d2db0f0694d1f8aea8609948e617d2814581d8447b1831045d4bf14f7e298c3`
- Baseline before probe: ADB state `device`, stock fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, bootloader `00324-PAKALA-1`, slot `_a`, bootloader state `unlocked`
- Pre-probe bootloader capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T012847Z-pre-d6-clear-drm-rm69260-aiqe-inventory-longctl-acm-153-nowrap-fastboot`
- Runner observed `saw_fastboot_handoff=yes` and returned `result=fastboot`
- Host serial monitor opened `/dev/cu.usbmodem2101` at `2026-05-04T01:30:39Z`
- The first `status` write returned `result=ok`
- ACM retained `10586` bytes and reached `EXPOSE stage0 tick=210 command=status|reboot|panic`
- Host USB monitor completed at `2026-05-04T01:35:05Z` with `serial_change_count=2`, `iousb_change_count=18`, `usbhostdevice_change_count=16`, and `snapshot_count=26`
- Post-probe bootloader capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T013413Z-post-d6-clear-drm-rm69260-aiqe-inventory-longctl-acm-153-nowrap-fastboot`
- Post-probe fastboot state: serial `00339362A001843`, product `FroggerPro`, `unlocked=yes`, slot `a`, non-userspace fastboot
- Serial-pinned recovery command: `fastboot -s 00339362A001843 reboot`
- Post-Android evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T013621Z-post-d6-clear-drm-rm69260-aiqe-inventory-longctl-acm-153-nowrap`
- Post-Android state: serial `00339362A001843`, stock fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, slot `_a`, `sys_boot_completed=1`, `verifiedbootstate=orange`, `flash_locked=0`

## Recovered Metadata

Run `153` did keep the payload alive through completion, but `/dev/dri/card0` never appeared:

```text
expose-clear-d3-aiqe-inventory-phase.txt: version=1,label=d3-clear-aiqe-inventory,phase=done
expose-clear-d3-aiqe-inventory-card0-wait.txt: phase=waiting waited_ms=60000 exists=0
expose-clear-d3-aiqe-inventory-panel-feature-drm.txt: result=failed step=open errno=2 waited=9 connector_props=0 crtc_props=0 report_bytes=123
expose-clear-d3-aiqe-inventory-plane-props.txt: result=failed errno=2 waited=2 plane=86
expose-clear-d3-aiqe-inventory-drm-target.txt: result=failed step=open errno=2 connectors=0 encoders=0 crtcs=0
expose-clear-d3-aiqe-inventory-panel-feature-aiqe.txt: hits=0 needle=AIQE scanned=328 lines=20
```

## Interpretation

Run `153` materially improved the ACM retention window versus run `152`: the status write succeeded, stage0 stayed observable through the full `210` ticks, and the payload wrote its durable completion markers. The failure was the build shape, not the evidence path: this artifact omitted the corrected RM69260 `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:` module request, so it reproduced the known generic built-in-initramfs failure where `/dev/dri/card0` is absent.

Do not use run `153` as the basis for a display-write candidate. Its value is that it proved the longer control window and durable readback are sufficient once the module closure is corrected.
