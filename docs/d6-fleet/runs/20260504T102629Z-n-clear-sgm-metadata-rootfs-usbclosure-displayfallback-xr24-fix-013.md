# 20260504T102629Z N-CLEAR SGM Metadata Rootfs USB Closure Display Fallback XR24 Fix 013

Lane: `N-CLEAR`
Attention: attended / destructive
Status: completed / partial / XR24 display negative / stock recovered

## Capsule

- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-013`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-013`
- `readback_artifact`: `bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Delta From 012

Run `012` was misbuilt with the default smoke-test `expose-rc`; it never ran
the D6 metadata-rootfs shell RC, so its readback only repeated stale `011`
metadata. Run `013` uses the correct
`expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`
and keeps the real D6 shell wrapper XR24 fix.

## Build Result

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
build_timestamp_utc=20260504T102622Z
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-013
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-013
boot_img_sha256=998bfda7df55dafe7b6e5e1fe2ef373cfde9a3502a878ec0e0c18909bf8cbd7b
builtin_initramfs_manifest_sha256=ee642d5fa27026723aa849990e059f9352e9ebd9ba8a0536842aaa2313cf80ac
replacement_kernel_sha256=c894c246743899d8ecb0ac16cb21f07bda0dcb6bc4b4e5ab309dbf520847eb02
payload_tool_sha256=5bee43b3064e15e4a0c5de9c4ed4b7702436f9887d978d23789bed4475717f48
payload_rc_sha256=d31ecb413d2467dc53314fcd5dfb52668711fc36573f734ddd0c67f7ffa37feb
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-kbd-xr24013
payload_rc=src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc
keyboard_shell_default_fb_format=XR24
```

## Proof Target

Positive D6 evidence requires visible `EXPOSE D6 SHELL`, echoed physical
keyboard commands, durable transcript/result files for the typed commands,
marker update to `CLEARD6`, rootfs persistence under `/metadata/d6`, and stock
Android or fastboot recovery. Since `011` already proved the keyboard and
marker command path, `013` tests whether the corrected XR24 D6 shell display
format makes the shell visible while preserving the same typed-command proof.

## Outcome

Run `013` used the correct D6 shell RC and the corrected XR24 default in the
D6 shell wrapper. It reached the D6 line editor and again proved downstream
USB/HID keyboard input, but the display still failed. The operator-visible D6
screen is therefore still blocked.

```text
primary_pre_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T102944Z-pre-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-013-fastboot
primary_post_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T103909Z-post-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-013-fastboot
readback_pre_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T103918Z-pre-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003-after-xr24-fix-013-fastboot
readback_post_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T104115Z-post-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003-after-xr24-fix-013-fastboot
post_readback_evidence=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T104157Z-d6-clear-xr24-fix-013-post-readback
stock_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
stock_slot=_a
```

The display evidence now confirms the intended XR24 path ran, but the same
permission failure remains:

```text
result=display_failed step=setplane_commit errno=13 connector=62 crtc=164 plane=86 target_mode=1260x2800 fb=256 fb_format=XR24 fb_method=addfb2-XR24 command_ret=0 command_errno=0 post_resources_ok=1 draw_count=1 draw_failed=0 draw_errno=0
```

Keyboard and host-side USB were still positive:

```text
command_count=3 command_successes=3 done_requested=1 key_events=43 input_dev_entries=9 open_devices=9 usb_counts=20/8/6 hidraw_entries=5 led_ok=9
native_drivers=1/1/1/1/1 typec=[host]_device/[source]_sink/-/empty xhci=1
```

The captured commands were `STATUS`, `MARK READ`, and `DONE`; the intended
`MARK CLEARD6` line was not captured in this run. Use `011` as the positive
`MARK CLEARD6` command proof and `013` as the corrected XR24 display-negative
proof.
