# 20260504T101550Z N-CLEAR SGM Metadata Rootfs USB Closure Display Fallback XR24 Fix 012

Lane: `N-CLEAR`
Attention: attended / destructive
Status: completed / invalid artifact / stock recovered

## Capsule

- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-012`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-012`
- `readback_artifact`: `bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Delta From 011

Run `011` proved the D6 keyboard path: downstream USB devices appeared, HID
opened, 67 key events were captured, all four operator commands parsed, and
the marker command wrote `CLEARD6`. It still did not show `EXPOSE D6 SHELL`;
the shell display summary stayed on `fb_format=AB24` because the XR24 default
was applied to the older keyboard-command wrapper rather than the D6 shell
wrapper. Run `012` fixes that one initialization point so the D6 shell wrapper
starts with XR24 and falls back to AB24 only if XR24 is unsupported.

## Build Result

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
build_timestamp_utc=20260504T101306Z
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-012
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-012
boot_img_sha256=3308e9b2aa9c26a617271a037b367127867e46a79426532705b698083f7bf24b
builtin_initramfs_manifest_sha256=cd8ebddd7e93095974b96a37e9c5fc621e6e726fca8e85869e881e69d0912f9b
replacement_kernel_sha256=767817f488b6a88a02f902bbce23f5810942edefde319916bfc03d268ff2c76b
payload_tool_sha256=5bee43b3064e15e4a0c5de9c4ed4b7702436f9887d978d23789bed4475717f48
payload_rc_sha256=24f3fa552ba71081800945fd335d494b5a0b4adae43d05c3ba3fde5994326b82
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-kbd-xr24012
keyboard_shell_default_fb_format=XR24
```

## Proof Target

Positive D6 evidence requires visible `EXPOSE D6 SHELL`, echoed physical
keyboard commands, durable transcript/result files for the typed commands,
marker update to `CLEARD6`, rootfs persistence under `/metadata/d6`, and stock
Android or fastboot recovery. Since `011` proved keyboard input and marker
write, `012` is specifically testing whether the corrected XR24 shell display
format makes the D6 shell visible.

## Outcome

Run `012` is invalid for D6 display/input classification. The artifact was
misbuilt with the default smoke-test payload RC
(`src/phase0/nothing-builtin-init/payload/expose-rc`) instead of the Clear D6
shell RC. The runner saw `result=android` and returned Clear to stock Android;
no new D6 shell metadata was written. The follow-up readback only repeated
stale `011` checkpoint data, including `proc_version=...xr24011` in
`shell-result.txt`.

```text
primary_pre_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T101736Z-pre-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-012-fastboot
primary_post_android_evidence=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T102118Z-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-012
primary_post_bootloader_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T102124Z-post-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-012-fastboot
readback_pre_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T102212Z-pre-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003-after-xr24-fix-012-fastboot
readback_post_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T102419Z-post-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003-after-xr24-fix-012-fastboot
post_readback_evidence=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T102456Z-d6-clear-xr24-fix-012-post-readback
stock_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
stock_slot=_a
```

Corrective action was `013`: rebuild with
`STAGE0_PAYLOAD_RC=src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`.
