# 20260504T100045Z N-CLEAR SGM Metadata Rootfs USB Closure Display Fallback XR24 011

Lane: `N-CLEAR`
Attention: attended / destructive
Status: completed / partial / keyboard path proven / stock recovered

## Capsule

- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-011`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-011`
- `payload_rc`: `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`
- `readback_artifact`: `bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003`
- `rootfs_bundle`: `/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Delta From 010

Run `010` improved the USB host side from no role files/root hubs to native
role drivers present, Type-C `host`/`source`, xHCI present, and root hubs
present, but still had no downstream hub/HID/key events. Its display fallback
reached `SETPLANE` with `fb_format=AB24` and failed with `errno=13`, while the
same boot's visible D3 primer continued to use XR24. Run `011` therefore keeps
the 010 USB closure and display fallbacks, but defaults the D6 shell framebuffer
to XR24 and falls back to AB24 only if XR24 is unsupported. Readback `003`
also raises the copied host-trace cap to 256 KiB.

## Build Result

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
build_timestamp_utc=20260504T095417Z
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-011
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-011
boot_img_sha256=55ec4ffbb148649268572c8e7f0d0355fad314b1e482e8e64920619fbf18cc2d
builtin_initramfs_manifest_sha256=ee4fc7513314be4ff6cbdfcc7e48e064144094dbae3b3dccc125e7119ceb62b4
replacement_kernel_sha256=623ffdffa3e8a37f9d004e541efccccd31fb2a9062a355079d6e370f40fbd5cd
payload_tool_sha256=599d9871bc85815f9f18c28ec1e200d4d2a6319b890a96c94e0016f8fa7f75a4
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-kbd-xr24011
keyboard_shell_default_fb_format=XR24
keyboard_shell_host_trace_capacity=262144
```

## Readback 003

```text
artifact_label=bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003
probe_label=d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003
build_timestamp_utc=20260504T095614Z
boot_img_sha256=209c0fcaff5375eef0470a9fb1ce8b10de9c80333235d3ef21718fca512b0825
builtin_initramfs_manifest_sha256=ae4d6d06561359874bd554313e1d6dd1c9196fc7042929ac76a9218321598e18
replacement_kernel_sha256=7d8f0540b3ade7b5ccbca6d9432e9d107881b1550e5d202b84aa2ea753259c98
payload_tool_sha256=599d9871bc85815f9f18c28ec1e200d4d2a6319b890a96c94e0016f8fa7f75a4
payload_rc_sha256=96069442096bfcd957b12e18d45d01a48892d1fb44f9f0d8496ce078792f239d
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-rdbk003
readback_shell_host_trace_cap=262144
```

## Expected Flow

1. Use serial-pinned `fastboot boot` only.
2. When prompted, the operator moves Clear from this Mac to the powered
   keyboard hub.
3. The operator types `STATUS`, `MARK CLEARD6`, `READMARK`, and `DONE`, with
   Enter after each command, even if the screen remains black.
4. Move Clear back to this Mac for fastboot recapture if it has not returned
   automatically after the typed-command window.
5. Run readback `003`, reboot stock Android, and collect post-stock evidence.

## Proof Target

Positive D6 evidence requires visible `EXPOSE D6 SHELL`, echoed physical
keyboard commands, durable transcript/result files for the typed commands,
marker update to `CLEARD6`, rootfs persistence under `/metadata/d6`, and stock
Android or fastboot recovery.

Useful partial evidence is `fb_format=XR24` reaching `display_open`,
`display_open_plane_only`, or `display_open_setplane`, plus any downstream
USB/HID/key-event movement in `shell-host-current.txt` or the full-size
`shell-host-trace.txt`.

## Outcome

Run `011` proved the D6 keyboard transport and command loop on Clear. The
operator reported `EXPOSE D3` rendered normally, then the screen went black;
the keyboard LEDs flashed during the hub window. After moving Clear back to
the Mac and using the bootloader recovery chord, the runner captured fastboot
and readback `003` completed. Clear then returned to stock Android on slot
`_a`.

```text
primary_pre_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T100330Z-pre-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-011-fastboot
primary_post_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T100726Z-post-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-011-fastboot
readback_pre_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T100737Z-pre-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003-after-xr24-011-fastboot
readback_post_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T100934Z-post-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003-after-xr24-011-fastboot
post_readback_evidence=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T101015Z-d6-clear-xr24-011-post-readback
stock_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
stock_slot=_a
```

The proof-positive input evidence is in the checkpoint readback files:

```text
shell_summary=result=ok command_count=4 command_successes=4 done_requested=1 key_events=67 input_dev_entries=9 open_devices=9 usb_counts=20/8/6 hidraw_entries=5
shell_host_current=elapsed=22 role_writes=1 host_write_counts=1/1 native_drivers=1/1/1/1/1 typec=[host]_device/[source]_sink/-/empty xhci=1 key_events=67 led_ok=9 command_count=4 command_successes=4 done_requested=1
checkpoint_marker=value=CLEARD6 line=MARK CLEARD6 elapsed=17 key_events=39 usb_counts=20/8/6 hidraw_entries=5
```

The transcript captured all requested lines: `STATUS`, `MARK CLEARD6`,
`READMARK`, and `DONE`. The shell display remained negative and the intended
XR24 test did not actually reach the D6 shell wrapper; `shell-display.txt`
still showed `fb_format=AB24` and `setplane_commit errno=13`. That led to the
source fix staged in `012`/`013`.
