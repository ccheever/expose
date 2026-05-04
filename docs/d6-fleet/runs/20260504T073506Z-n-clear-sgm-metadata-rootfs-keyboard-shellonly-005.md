# 20260504T073506Z N-CLEAR SGM Metadata Rootfs Keyboard Shellonly 005

Lane: `N-CLEAR`
Attention: attended / destructive
Status: complete / partial

## Capsule

- `lane_id`: `N-CLEAR`
- `attention_class`: attended, destructive metadata write
- `host`: this Mac for USB orchestration; Builder 2 `expose-builder-pixel` / `expose-builder-nothing-primary` for the boot image build
- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-shellonly-005`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-shellonly-005`
- `payload_rc`: `src/phase0/nothing-builtin-init/payload/expose-keyboard-shell-d6-clear-sgm-metadata-rootfs-shellonly-target.rc`
- `rootfs_bundle`: `/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `local_rootfs_bundle`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `phone_persistent_write`: mounts `/dev/block/by-name/metadata` read-write and writes `/expose-metadata/d6`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Delta From 004

Checkpoint `004` stopped at `checkpoint=before_mode` inside the foreground DRM
keyboard-shell wrapper, before the generic line editor opened input devices.
This run keeps the same rootfs seed, SGM force modules, RM69260 primer, and
Nothing SSUSB host-role keyboard path, but deliberately bypasses the foreground
DRM wrapper and calls `keyboard-shell-session-nothing-ssusb-loop` directly.

The screen may stay black. The proof target is the persisted transcript,
result, summary, marker update, and post-shell files under `/metadata/d6`.

## Build Result

Passed on Builder 2 from isolated checkout
`/home/ccheever/projects/expose-clean-nclear-d6-sgm-metadata-d1ede7a`.

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-shellonly-005
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-shellonly-005
boot_img_sha256=3eb691f0fb6f0e8212dba771e2f4a61063a6a7fbc2d00605f589314f70e3dfc1
manifest_sha256=e34bef59185d44e9edff6a922a8cb7b957f11e504d2ee439fccf5ed59ae652ab
stage0_payload_manifest_sha256=c581c427b99e25c8356c87c840976997b7b8d97b37272a66b0dc51d4a0dccbab
builtin_initramfs_manifest_sha256=1e558d789fbd292f112165914444e4d811b1d99b4748a616058cebe497a952ab
replacement_kernel_sha256=ded70549a7ce1962e094f5ec814266a810d83510b242314106af07e7c5d970b8
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-shellonly-005 panic=30
```

## Expected Flow

1. Use `fastboot boot` only; do not flash `boot_a`, `init_boot`,
   `vendor_boot`, `metadata`, or `userdata`.
2. Stage0 mounts `/metadata`, refreshes the reviewed rootfs seed under
   `/metadata/d6`, runs the SGM/RM69260 primer, writes
   `phase=enter_shell_shell_only`, then starts the generic keyboard shell.
3. The operator watches the display from the start. This run uses macOS `say`
   to announce when to observe and when to switch Clear to the powered keyboard
   hub.
4. After the hub switch, operator types `STATUS`, `MARK CLEARD6`, `READMARK`,
   and `DONE`, pressing Enter after each command, even if the screen is black.
5. Stage0 exits to fastboot; Clear is rebooted to stock Android.
6. Run durable readback and review shell transcript/result/summary, marker, and
   post-shell files.

## Proof Target

Positive shell-only evidence requires all of:

- `shell-transcript.txt` records the line editor entry and typed commands;
- `shell-result.txt` records `STATUS`, `MARK CLEARD6`, `READMARK`, and `DONE`
  outcomes;
- `marker.txt` and `marker-post-shell.txt` show the operator-updated marker;
- rootfs files survive under `/metadata/d6`;
- Clear returns to stock Android, or serial-pinned fastboot recovery returns it.

Screen evidence is still useful but not required for this shell-only proof.

## Phone Run Result

Partial success: the shell-only generic line editor entered and the rootfs
post-shell path completed, but no physical keyboard events were captured.

Operator-visible screen observation:

```text
screen_observation=EXPOSE D3 with a multicolor background appeared briefly, then the screen went black
```

Primary phone run:

```text
runner=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T073554Z-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-shellonly-005
pre_bootloader=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T073554Z-pre-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-shellonly-005-fastboot
result=unknown
result_detail=timed_out_waiting_for_android_or_fastboot
manual_recovery=passed via direct-Mac USB and power-button reboot
post_recovery_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
post_recovery_slot=_a
```

Targeted checkpoint readback:

```text
checkpoint_readback_boot_sha256=8875e8e2a3caef5a7ddae63db34fbbedd29a087c18681865bd9c656d4acfb665
checkpoint_readback_runner=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T074931Z-d6-clear-metadata-rootfs-checkpoint-readback-durable-001-after-shellonly-005
checkpoint_readback_post_android=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T075215Z-d6-clear-metadata-rootfs-checkpoint-readback-durable-001-after-shellonly-005-post-android
d6_phase=version=1,label=d6-clear-sgm-metadata-rootfs-shellonly,phase=after_shell
shell_display=version=1,label=d6-clear-sgm-metadata-rootfs-shellonly,result=display_bypassed,reason=checkpoint_004_stopped_before_mode
marker=version=1,label=d6-clear-sgm-metadata-rootfs-shellonly,phase=seed,operator_command=MARK_CLEARD6_expected
```

Shell summary:

```text
result=ok
session_mode=1
command_executed=0
command_attempted=0
command_count=0
command_successes=0
done_requested=0
key_events=0
sys_events=1
input_sys_entries=1
input_dev_entries=1
open_devices=1
host_write_seq=351
host_write_counts=1/0
host_write_errno=2
usb_counts=0/0/0
hidraw_entries=0
```

Transcript:

```text
version=1 label=d6-clear-sgm-metadata-rootfs-shellonly action=stage0-keyboard-shell-transcript phase=entered_loop session_mode=1 max_commands=8
```

Interpretation:

- The D6 metadata rootfs and post-shell evidence path are working: the run
  advanced to `phase=after_shell`, created `shell-summary.txt` and
  `shell-transcript.txt`, and retained post-shell directory evidence.
- The line editor entered, but the phone did not see physical keyboard events
  after the Mac-to-powered-hub switch. No `STATUS`, `MARK`, `READMARK`, or
  `DONE` command was attempted, and the marker stayed at its seed value.
- The next useful Clear work is USB-host/input instrumentation for the
  shell-only phase: preserve `typec`, `ssusb`, `xhci`, `hid`, `input`, and
  kmsg post-state in the readback, then decide whether the hub switch timing,
  missing role path, or missing xHCI/HID enumeration is the active blocker.
