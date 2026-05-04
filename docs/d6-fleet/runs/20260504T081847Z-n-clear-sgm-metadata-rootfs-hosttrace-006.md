# 20260504T081847Z N-CLEAR SGM Metadata Rootfs Hosttrace 006

Lane: `N-CLEAR`
Attention: attended / destructive
Status: staged / blocked by active N-PINK operator and powered-hub claim

## Capsule

- `lane_id`: `N-CLEAR`
- `attention_class`: attended, destructive metadata write
- `host`: this Mac for USB orchestration; Builder 2 `expose-builder-pixel` / `expose-builder-nothing-primary` for the boot image build
- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-hosttrace-006`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-hosttrace-006`
- `payload_rc`: `src/phase0/nothing-builtin-init/payload/expose-keyboard-shell-d6-clear-sgm-metadata-rootfs-shellonly-target.rc`
- `rootfs_bundle`: `/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `local_rootfs_bundle`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `phone_persistent_write`: mounts `/dev/block/by-name/metadata` read-write and refreshes `/expose-metadata/d6`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Delta From 005

Shell-only `005` proved the generic line editor entered and wrote durable
post-shell evidence, but retained only a final summary and pre/post sysfs
snapshots. It did not prove whether the powered-hub keyboard was absent, late,
or invisible to the line editor.

This artifact keeps the `005` rootfs seed, SGM/RM69260 primer, and direct
`keyboard-shell-session-nothing-ssusb-loop` path, but adds two durable files
written from the line-editor loop:

- `/expose-metadata/d6/shell-host-current.txt`: latest per-second host/input
  state.
- `/expose-metadata/d6/shell-host-trace.txt`: accumulated per-second timeline
  of role writes, Type-C, SSUSB/DWC3, xHCI, USB device counts, HID, input node
  counts, open event devices, LED writes, key events, and command progress.

The readback payloads were updated to copy those files into
`/metadata/aconfig` for stock-readable review.

## Build Result

Passed on Builder 2 from isolated checkout
`/home/ccheever/projects/expose-clean-nclear-d6-sgm-metadata-d1ede7a` with the
local host-trace patch applied.

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-hosttrace-006
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-hosttrace-006
boot_img_sha256=c5fa0ca4641eb10ad13877c51ebff67edfa16b3712299f709830ea8d6708cb99
builtin_initramfs_manifest_sha256=3e879a28f9e535fb4afaf61f7eca71c1be85cd96fe6c6589aec7babb70a64e0e
replacement_kernel_sha256=5169ce78d03915eb663411ee6dd2f1660d1d5e43422b5df7d9993fea35fc54bc
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-hosttrace-006 panic=30
```

Local AArch64 static compile of `expose-tool.c` passed on the builder before
the full image build. The only payload warning was the pre-existing
`keyboard_shell_read_marker_value()` truncation warning.

Updated readback artifact:

```text
readback_artifact_label=bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002
readback_builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002
readback_local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002
readback_boot_img_sha256=fa2fbb71aeab9d0dd7c589dbf036c7ecd821763b2884820484246a7955f3c8bd
readback_builtin_initramfs_manifest_sha256=2569a064d8806a1a32a08b3c06b0e557e23d0552e972d47e7ab280c664a4cff9
readback_replacement_kernel_sha256=20f8c7addda8dd9d063618a4e79e4a6a22215949ba4f28c4d3b2444075550ef9
readback_boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002 panic=30
```

## Expected Flow

1. Do not run while `N-PINK` holds `operator` or `powered-hub-keyboard`.
2. Claim `operator`, `this-mac-usb`, `powered-hub-keyboard`,
   `metadata-destructive-write`, and `nothing-destructive-write`; create
   matching filesystem locks under `~/.expose/d6-fleet/locks/`.
3. Use serial-pinned `fastboot boot` only; do not flash `boot_a`,
   `init_boot`, `vendor_boot`, `metadata`, or `userdata`.
4. Stage0 refreshes `/metadata/d6`, runs the SGM/RM69260 primer, writes
   `phase=enter_shell_shell_only`, then starts the generic keyboard shell.
5. The operator watches the display from the start. This run uses macOS `say`
   only to announce when to observe, when to switch Clear to the powered
   keyboard hub, and what to type.
6. After the hub switch, operator types `STATUS`, `MARK CLEARD6`, `READMARK`,
   and `DONE`, pressing Enter after each command, even if the screen is black.
7. Stage0 exits to fastboot; Clear is rebooted to stock Android.
8. Run durable readback using
   `bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002`
   and review `shell-host-current.txt`, `shell-host-trace.txt`, shell
   transcript/result/summary, marker, and post-shell files.

## Proof Target

Positive D6 evidence still requires visible shell text plus echoed physical
keyboard commands. A useful partial result for this host-trace run is narrower:

- `shell-host-trace.txt` shows SSUSB role/source state and xHCI/HID/input
  transition timing across the Mac-to-hub switch;
- if no key events are captured, the trace says whether the phone had no
  downstream USB device, no HID, no input event node, or an open input device
  with no events;
- rootfs files and host-trace files survive under `/metadata/d6`;
- Clear returns to stock Android, or serial-pinned fastboot recovery returns it.

## Current Blocker

At staging time, the board records `N-PINK` holding `operator` and
`powered-hub-keyboard` for an active attended run until
`2026-05-04T09:30:00Z`. This Clear run must wait for that claim to release or
for the board owner to explicitly hand off the resources.
