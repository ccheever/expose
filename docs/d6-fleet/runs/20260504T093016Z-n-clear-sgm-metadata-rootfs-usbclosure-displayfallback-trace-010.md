# 20260504T093016Z N-CLEAR SGM Metadata Rootfs USB Closure Display Fallback Trace 010

Lane: `N-CLEAR`
Attention: attended / destructive
Status: completed / partial / stock recovered

## Capsule

- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-trace-010`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-trace-010`
- `payload_rc`: `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`
- `rootfs_bundle`: `/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Delta From 009

Artifact `010` is the `009` USB-closure plus display-fallback candidate with
one evidence-only source change: the durable shell host trace buffer is raised
from 64 KiB to 256 KiB. Run `007` truncated `shell-host-trace.txt` at 65,535
bytes, so this keeps later USB/HID/key samples if the D4-derived closure gets
farther during the attended hub window.

## Build Result

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
build_timestamp_utc=20260504T093016Z
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-trace-010
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-trace-010
boot_img_sha256=7ed91f555618f1623c2879539173f3eec8948cd9eb501bca76d09529b0deb65c
builtin_initramfs_manifest_sha256=413fa1156c5c734ddf151bc2f8826fcde4b798680eb7101765dc1df3b4ca3608
replacement_kernel_sha256=edd3f54b11aa6178e41913b00081d0d874fd46a2ea4fb70fd566c42c336da066
payload_tool_sha256=3330ae6121a1560eb94e90d488a28a343c5607ab99f3c766c689b0c9f255b05c
payload_rc_sha256=d31ecb413d2467dc53314fcd5dfb52668711fc36573f734ddd0c67f7ffa37feb
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-trace-010 panic=30
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-kbd-trace010
keyboard_shell_host_trace_capacity=262144
native_init_stage0_usb_control=1
native_init_stage0_usb_control_bind=1
native_init_stage0_usb_gadget_hid=1
stage0_payload_dispatch_delay_seconds=13
stage0_module_load_passes=4
vendor_module_load_entries=186
```

## Expected Flow

1. Claim `operator`, `this-mac-usb`, `powered-hub-keyboard`,
   `metadata-destructive-write`, and `nothing-destructive-write`.
2. Use serial-pinned `fastboot boot` only.
3. When prompted, the operator moves Clear from this Mac to the powered keyboard
   hub.
4. The operator types `STATUS`, `MARK CLEARD6`, `READMARK`, and `DONE`, with
   Enter after each command, even if the screen remains black.
5. Run durable readback with
   `bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002`
   and collect post-stock Android evidence.

## Proof Target

Positive D6 evidence requires visible `EXPOSE D6 SHELL`, echoed physical
keyboard commands, durable transcript/result files for the typed commands,
marker update to `CLEARD6`, rootfs persistence under `/metadata/d6`, and stock
Android or fastboot recovery.

Useful partial evidence is `display_open_plane_only` or `display_open_setplane`
in `shell-display.txt`, plus downstream USB/HID/key-event movement in
`shell-host-trace.txt`, `shell-host-current.txt`, or `shell-summary.txt`.

## Outcome

Primary temporary boot returned to fastboot after the attended powered-hub
window. The operator reported the screen showed `EXPOSE D3` and then went
black; they typed `STATUS`, `MARK CLEARD6`, `READMARK`, and `DONE`. The first
Mac recapture failed because the cable was loose; after reseating the cable,
Clear was visible in fastboot and recovered normally.

```text
primary_pre_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T093833Z-pre-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-trace-010-fastboot
primary_post_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T094659Z-post-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-trace-010-fastboot
readback_artifact=bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002
readback_sha256=fa2fbb71aeab9d0dd7c589dbf036c7ecd821763b2884820484246a7955f3c8bd
readback_pre_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T094738Z-pre-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002-after-usbclosure-displayfallback-trace-010-fastboot
readback_post_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T094935Z-post-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002-after-usbclosure-displayfallback-trace-010-fastboot
post_stock_evidence=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T095017Z-d6-clear-usbclosure-displayfallback-trace-010-post-readback
stock_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
stock_slot=_a
```

Readback proved the D6 rootfs seed still persisted, but the marker stayed at
the seed value:

```text
phase=seed,operator_command=MARK_CLEARD6_expected
```

The D6 shell still did not prove display or keyboard input. The recovered
`shell-display.txt` stopped at the line-editor boundary with the legacy
`SETPLANE` fallback denied:

```text
version=1 label=d6-clear-sgm-metadata-rootfs-shell result=checkpoint checkpoint=before_line_editor_loop card=/dev/dri/card0 step=setplane_commit errno=13 waited=0 connector=62 crtc=164 plane=86 target_mode=1260x2800 fb=256 fb_format=AB24 fb_method=addfb2-AB24 draw_count=1 draw_failed=0 draw_errno=0
```

The useful new evidence is USB closure progress. `shell-host-current.txt`
showed native SSUSB/DWC3/xHCI drivers present, role writes succeeding, Type-C
in `host`/`source`, and root hubs present, but still no downstream hub, HID,
key event, command, or marker update:

```text
elapsed=351 hold=360 host_delay_remaining=0 role_writes=1 host_write_seq=342 host_write_counts=1/1 host_write_errno=0 native_roles=host/-/-/host native_drivers=1/1/1/1/1 typec=[host]_device/source_[sink]/-/empty typec_entries=1 xhci=1 usb_counts=4/2/0 hidraw_entries=0 input_dev_entries=1 open_devices=1 key_events=0 led_ok=1 command_count=0 command_successes=0 done_requested=0 trace_truncated=0
```

Run `011` follows up with two source-only evidence changes: use the XR24
framebuffer format that the visible D3 primer uses, and update the readback
artifact to preserve the larger 256 KiB host trace instead of truncating the
copied evidence at 64 KiB.
