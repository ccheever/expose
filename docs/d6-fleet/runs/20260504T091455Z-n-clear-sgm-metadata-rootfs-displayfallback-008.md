# 20260504T091455Z N-CLEAR SGM Metadata Rootfs Display Fallback 008

Lane: `N-CLEAR`
Attention: attended / destructive
Status: staged / blocked by active N-PINK operator and powered-hub claim

## Capsule

- `lane_id`: `N-CLEAR`
- `attention_class`: attended, destructive metadata write
- `host`: this Mac for USB orchestration; Builder 2 `expose-builder-pixel` / `expose-builder-nothing-primary` for the boot image build
- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-displayfallback-008`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-displayfallback-008`
- `payload_rc`: `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`
- `rootfs_bundle`: `/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `local_rootfs_bundle`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `phone_persistent_write`: mounts `/dev/block/by-name/metadata` read-write and refreshes `/expose-metadata/d6`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Delta From 007

Run `007` proved the foreground shell wrapper reaches the generic line editor,
but its display path failed before shell display updates could be scanned out:
`shell-display.txt` reported `result=display_failed step=atomic_test errno=13`.

This artifact keeps the same metadata-rootfs shell route and host trace, but
changes the foreground DRM wrapper so a full connector atomic-test failure no
longer immediately drops to shell-only. The wrapper now tries, in order:

- existing full connector/CRTC/plane atomic test and commit;
- active-CRTC plane-only atomic test and commit;
- legacy `DRM_IOCTL_MODE_SETPLANE` commit;
- shell-only fallback with durable checkpoints if all display paths fail.

The successful fallback result names are `display_open_plane_only` and
`display_open_setplane`, and either enables the live shell display repaint path.

## Build Result

Passed on Builder 2 from isolated checkout
`/home/ccheever/projects/expose-clean-nclear-d6-sgm-metadata-d1ede7a` with the
local display fallback plus prior host-trace/modefix patches applied.

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
build_timestamp_utc=20260504T091455Z
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-displayfallback-008
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-displayfallback-008
boot_img_sha256=935ce368ffb019c470a81dabb27ad26322386c52c1c9994dc6b0fb556af2dd4b
builtin_initramfs_manifest_sha256=c882c70c58bd56c20e3ced8b29e7876d3260e55a87ed0c30991225901cbfd64c
replacement_kernel_sha256=b8f26c01578d3bd93840d2bec39d33ce575117caf0ff106f976c1af17838023f
payload_tool_sha256=16ad02d0b54f09bffb1deae7e2028eb2d23bc34cb3a74c8f652bc1541187b2ca
payload_rc_sha256=d31ecb413d2467dc53314fcd5dfb52668711fc36573f734ddd0c67f7ffa37feb
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-displayfallback-008 panic=30
```

Static AArch64 compile and the full image build passed. The payload warning is
the pre-existing `keyboard_shell_read_marker_value()` truncation warning.

Use the existing hosttrace readback artifact after any phone run:

```text
readback_artifact_label=bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002
readback_local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002
readback_boot_img_sha256=fa2fbb71aeab9d0dd7c589dbf036c7ecd821763b2884820484246a7955f3c8bd
```

## Expected Flow

1. Do not run while another lane holds `operator`, `this-mac-usb`,
   `powered-hub-keyboard`, `metadata-destructive-write`, or
   `nothing-destructive-write`.
2. Claim those resources and create matching filesystem locks under
   `~/.expose/d6-fleet/locks/`.
3. Use serial-pinned `fastboot boot` only; do not flash `boot_a`,
   `init_boot`, `vendor_boot`, `metadata`, or `userdata`.
4. Stage0 refreshes `/metadata/d6`, runs the SGM/RM69260 primer, writes
   `phase=enter_shell`, then starts the foreground DRM keyboard shell.
5. The operator watches from boot, moves Clear from this Mac to the powered
   keyboard hub when prompted, then types `STATUS`, `MARK CLEARD6`, `READMARK`,
   and `DONE` with Enter after each command, even if the screen is black.
6. Run durable readback with
   `bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002`
   and collect post-stock Android evidence.

## Proof Target

Positive D6 evidence requires visible `EXPOSE D6 SHELL`, echoed physical
keyboard commands, durable transcript/result files for the typed commands,
marker update to `CLEARD6`, rootfs persistence under `/metadata/d6`, and stock
Android or fastboot recovery.

Useful partial evidence for this run is narrower:

- `shell-display.txt` reports `display_open_plane_only` or
  `display_open_setplane`, proving the narrower display path can carry the live
  line-editor surface;
- or a later display checkpoint names exactly which fallback failed;
- `shell-host-trace.txt` still identifies whether the powered-hub switch
  produced downstream USB/HID/input/key events.

## Current Blocker

At staging time, `N-PINK` holds `operator`, `windows-bench-usb`,
`sacrificial-installed-boot`, and `powered-hub-keyboard` for an active attended
run until `2026-05-04T09:45:00Z`. This Clear run must wait for those claims to
release, then re-read the board and claim resources before any phone command.
