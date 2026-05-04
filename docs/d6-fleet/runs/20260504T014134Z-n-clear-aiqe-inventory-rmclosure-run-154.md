# N-CLEAR RM-Closure AIQE Inventory Run 154

Time: 2026-05-04T01:41:34Z
Lane: `N-CLEAR`
Agent: Codex N-CLEAR
Attention: unattended, this-Mac USB claimed
Result: full DRM panel-feature inventory recovered; no D6 display proof

## Goal

Run artifact `bootimg-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154`
with the corrected RM69260 module closure and long ACM/control window, then
recover the live panel-feature inventory through `/metadata/aconfig`.

## Evidence

- Orchestrator evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T014134Z-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154-nowrap-orchestrator`
- Boot-runner evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T014137Z-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154-nowrap`
- Boot image: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154/boot.img`
- Baseline before probe: ADB state `device`, stock fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, bootloader `00324-PAKALA-1`, slot `_a`, bootloader state `unlocked`
- Pre-probe bootloader capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T014137Z-pre-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154-nowrap-fastboot`
- Runner observed `saw_fastboot_handoff=yes` and returned `result=fastboot`
- Host serial monitor opened `/dev/cu.usbmodem2101` at `2026-05-04T01:42:12Z`
- The first `status` write returned `result=ok`
- ACM retained `13774` bytes and reached `EXPOSE stage0 tick=260 command=status|reboot|panic`
- Post-probe bootloader capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T014637Z-post-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154-nowrap-fastboot`
- Post-Android evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T014938Z-post-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154-nowrap`
- Post-Android state: serial `00339362A001843`, stock fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, slot `_a`, `sys_boot_completed=1`, `verifiedbootstate=orange`, `flash_locked=0`

## Recovered Metadata

The post-Android evidence recovered these `/metadata/aconfig` files:

```text
expose-clear-d3-aiqe-inventory-card0-wait.txt
expose-clear-d3-aiqe-inventory-drm-target.txt
expose-clear-d3-aiqe-inventory-kmsg-aiqe.txt
expose-clear-d3-aiqe-inventory-kmsg-atomic.txt
expose-clear-d3-aiqe-inventory-kmsg-panel-feature.txt
expose-clear-d3-aiqe-inventory-kmsg-payload-done.txt
expose-clear-d3-aiqe-inventory-panel-feature-aiqe.txt
expose-clear-d3-aiqe-inventory-panel-feature-drm.txt
expose-clear-d3-aiqe-inventory-phase.txt
expose-clear-d3-aiqe-inventory-plane-props.txt
```

Key markers:

```text
expose-clear-d3-aiqe-inventory-phase.txt:
version=1,label=d3-clear-aiqe-inventory,phase=done

expose-clear-d3-aiqe-inventory-card0-wait.txt:
label=wait_card0
path=/dev/dri/card0
phase=found
waited_ms=0
exists=1

expose-clear-d3-aiqe-inventory-panel-feature-aiqe.txt:
hits=0 needle=AIQE scanned=51328 lines=405
```

The full panel-feature report is `51328` bytes and begins:

```text
label=d3-drm-rm69260-panel-feature-inv result=ok step=done card=/dev/dri/card0 errno=0 waited=0 connector=62 connector_props=30 crtc=164 crtc_props=60 report_ready=1 report_bytes=51123 report_truncated=0
```

The diagnostic atomic test-only target also completed:

```text
label=d3-drm-rm69260-panel-feature-testonly result=ok step=atomic_test_only_done method=target-atomic-test-only card=/dev/dri/card0 errno=0 main_test_only=1 post_min=1 post_debugfs_cmd_dma=1 lp=0 crtc_idle_pc_state=2 brightness=16383 waited=0 connectors=3 encoders=3 crtcs=4 connector=62 encoder=61 crtc=164 plane=86 fb=63 fb_format=AB24 mode=1260x2800 mode_name=1260x2800x120vid
```

## Interpretation

Run `154` is the first recovered Clear AIQE/panel-feature inventory with the
RM69260 DRM device available. It proves the corrected module closure, long ACM
window, durable readback, and stock recovery path are sufficient for live DRM
property inventory on Clear.

It does not prove D6. No built-in text was observed, no physical keyboard shell
input was exercised, no rootfs write/readback or reboot/power-cycle persistence
was attempted, and the recovered AIQE scan found zero literal `AIQE` matches.
The useful next step is to analyze the recovered connector/CRTC properties and
source names for a real live property/blob candidate rather than assuming an
`AIQE`-named knob exists.

## Recovery

Recovered. Clear returned to stock Android on serial `00339362A001843`, slot
`_a`, with `sys.boot_completed=1`. The N-CLEAR `this-mac-usb` lock was released
after recovery and documentation update.
