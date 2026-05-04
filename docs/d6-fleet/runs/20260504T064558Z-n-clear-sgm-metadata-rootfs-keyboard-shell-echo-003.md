# 20260504T064558Z N-CLEAR SGM Metadata Rootfs Keyboard Shell Echo 003

Lane: `N-CLEAR`
Attention: attended / destructive
Status: complete / partial

## Capsule

- `lane_id`: `N-CLEAR`
- `attention_class`: attended, destructive metadata write
- `host`: this Mac for USB orchestration; Builder 2 `expose-builder-pixel` / `expose-builder-nothing-primary` for the boot image build
- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-echo-003`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-echo-003`
- `payload_rc`: `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`
- `rootfs_bundle`: `/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `local_rootfs_bundle`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `phone_persistent_write`: mounts `/dev/block/by-name/metadata` read-write and writes `/expose-metadata/d6`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Delta From 002

This image keeps the 002 rootfs/SGM/display shape that already wrote and read
back `/metadata/d6`, but makes the D6 shell a real echoed line editor:

- the screen shows `EXPOSE D6 SHELL` and `expose:/ # <typed text>`;
- each printable key updates the visible prompt, Backspace deletes, and Enter
  submits a line;
- `STATUS`, `MARK <token>`, `READMARK`, and `DONE` update `RESULT`;
- `shell-transcript.txt` is written as soon as the C loop starts, then rewritten
  after every key event;
- `phase.txt` is set to `enter_shell` immediately before the shell command, so a
  readback without transcript separates command-boundary failure from loop-entry
  failure.

## Build Result

Passed on Builder 2 from isolated checkout
`/home/ccheever/projects/expose-clean-nclear-d6-sgm-metadata-d1ede7a` with the
local D6 echo patch applied.

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-echo-003
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-echo-003
boot_img_sha256=8a7077fa2316b057c18a4ee8b0ea45117179033bd73772a35e012023620ebce8
manifest_sha256=533d9b3fd97649df4147e2289114b48cf4295e2ea9266de294c520a8c965014d
stage0_payload_manifest_sha256=d68156421024238ee20be71cb94fe2dab8dbf68b202758631f0ea412a3ee1f84
builtin_initramfs_manifest_sha256=b4c5d2cab6b6adcc04c214bb661bec70b95301da4399c63029939e4f4d0c58c1
replacement_kernel_sha256=30d55b7be8784eec59c9266641cc3a07215a130ab470e4d449d6716f8bb7dc8e
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-echo-003 panic=30
```

## Expected Flow

1. Use `fastboot boot` only; do not flash `boot_a`, `init_boot`,
   `vendor_boot`, `metadata`, or `userdata`.
2. Stage0 mounts `/metadata`, copies the reviewed rootfs seed into
   `/metadata/d6`, runs the SGM/RM69260 primer, writes `phase=enter_shell`, then
   starts the foreground DRM keyboard shell.
3. Operator moves Clear to the powered keyboard hub during the shell window and
   types `STATUS`, `MARK CLEARD6`, `READMARK`, and `DONE`.
4. Stage0 exits to fastboot; Clear is rebooted to stock Android.
5. Run durable readback to copy `/metadata/d6` summaries into stock-readable
   `/metadata/aconfig`, then review `phase`, `shell-transcript`, `shell-result`,
   and marker files.

## Proof Target

Positive evidence requires all of:

- visible `EXPOSE D6 SHELL` and prompt text that echoes typed keyboard strokes;
- rootfs files survive under `/metadata/d6`, including `bin/busybox`, `init`,
  `rootfs-manifest.txt`, `phase.txt`, and shell transcript/result files;
- transcript records typed commands and marker changes to `CLEARD6`;
- Clear returns to stock Android, or serial-pinned fastboot recovery returns it.

## Disproof / Stop Conditions

- wrong serial, wrong product, or more than one unpinned fastboot target;
- `fastboot boot` upload fails before handoff;
- only the primer/wrong banner appears, such as transient `EXPOSE D3`, with no
  D6 shell prompt;
- screen remains black and readback lacks `phase=enter_shell`;
- readback has `phase=enter_shell` but no loop-entry transcript;
- no echoed input, no marker update, no stock recovery, or recovery requires
  undocumented steps.

## Phone Run Result

Partial success: rootfs write/readback and recovery passed again; the D6 echoed
line editor did not start.

Primary phone run:

```text
runner=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T064701Z-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-echo-003
pre_bootloader=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T064701Z-pre-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-echo-003-fastboot
post_bootloader=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T065603Z-post-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-echo-003-fastboot
result=fastboot
screen_observation=not reported yet in thread
stock_recovery=passed
post_recovery_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
post_recovery_slot=_a
```

Durable readback:

```text
durable_readback_boot_sha256=93da6813ba0c98e75953108852f8f3baf83ca1126d7ea09072b5edb0ca0ee848
durable_readback_runner=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T065647Z-d6-clear-metadata-rootfs-readback-durable-001-after-echo-003
durable_readback_post_android=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T065935Z-d6-clear-metadata-rootfs-readback-durable-001-after-echo-003-post-android
metadata_aconfig_patterns=expose-clear-d6-readback-*
post_android_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
post_android_slot=_a
```

Durable readback facts:

```text
d6_phase=version=1,label=d6-clear-sgm-metadata-rootfs,phase=enter_shell
readback_phase=version=1,label=d6-clear-metadata-rootfs-readback-durable,phase=done
top_list=bin, init, marker.txt, rootfs-manifest.txt, phase.txt, primer diagnostics, pre-shell diagnostics
absent=shell-transcript.txt, shell-summary.txt, shell-result.txt, shell-display.txt, marker-post-shell.txt, post-shell diagnostics
marker=version=1,label=d6-clear-sgm-metadata-rootfs,phase=seed,operator_command=MARK_CLEARD6_expected
primer_cmd_dma=Command triggered and successful at frame 0000
```

Interpretation:

- The metadata-rootfs seed and SGM/RM69260 primer still work and survive stock
  recovery.
- The run moved the failure boundary forward from `phase=pre_shell` to
  `phase=enter_shell`; the RC reached the `drm-keyboard-shell...` command.
- The generic echoed line-editor loop did not start, because it writes
  `shell-transcript.txt` before opening input devices and that file is absent.
- The likely stuck point is inside the DRM keyboard-shell wrapper before it calls
  `cmd_keyboard_shell_host_action_loop`: wait/open failure would fall through to
  the generic loop, so the next debug target is the foreground DRM setup/commit
  path used by `drm-keyboard-shell-session-nothing-ssusb-loop`.
