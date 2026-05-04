# 20260504T070911Z N-CLEAR SGM Metadata Rootfs Keyboard Shell Checkpoint 004

Lane: `N-CLEAR`
Attention: attended / destructive
Status: complete / partial

## Capsule

- `lane_id`: `N-CLEAR`
- `attention_class`: attended, destructive metadata write
- `host`: this Mac for USB orchestration; Builder 2 `expose-builder-pixel` / `expose-builder-nothing-primary` for the boot image build
- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-checkpoint-004`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-checkpoint-004`
- `payload_rc`: `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`
- `rootfs_bundle`: `/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `local_rootfs_bundle`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `phone_persistent_write`: mounts `/dev/block/by-name/metadata` read-write and writes `/expose-metadata/d6`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Delta From 003

This image keeps the 003 rootfs/SGM/display/echoed-line-editor shape, but adds
durable checkpoints inside `drm-keyboard-shell-session-nothing-ssusb-loop`
before and after each foreground DRM setup step. The checkpoints write
`/expose-metadata/d6/shell-display.txt`, which the existing durable readback
image copies to stock-readable
`/metadata/aconfig/expose-clear-d6-readback-shell-display.txt`.

The primary goal is to localize the `003` failure boundary. A positive D6 shell
is still possible, but a useful partial result is a final checkpoint naming the
last reached DRM wrapper step, such as `after_mode`, `after_buffer`,
`after_atomic_test`, `after_atomic_commit`, or `before_line_editor_loop`.

## Build Result

Passed on Builder 2 from isolated checkout
`/home/ccheever/projects/expose-clean-nclear-d6-sgm-metadata-d1ede7a` with the
local DRM-wrapper checkpoint patch applied.

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-checkpoint-004
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-checkpoint-004
boot_img_sha256=8b0c6074b107304fbad458bcfff25c5309e78b32787458358cf7e5d6345b992d
manifest_sha256=884ca83799f699969d027fc7a91eba6d90e5ebfad8ea925f766340321394b6fe
stage0_payload_manifest_sha256=b3b9b59214661d5e654f42b60ccc911bbc7d8fd898196bb8249678d099e28b4f
builtin_initramfs_manifest_sha256=73f2415af922d7a2cc09dbd123703572e3c57c1e17c3806ef21f3acad5f7f226
replacement_kernel_sha256=733c0c3e0d379b457e63a1e9db70eaca5838ab0a304b1f3a570b80bb10843c94
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-checkpoint-004 panic=30
```

## Expected Flow

1. Use `fastboot boot` only; do not flash `boot_a`, `init_boot`,
   `vendor_boot`, `metadata`, or `userdata`.
2. Stage0 mounts `/metadata`, refreshes the reviewed rootfs seed under
   `/metadata/d6`, runs the SGM/RM69260 primer, writes `phase=enter_shell`, then
   starts the foreground DRM keyboard shell.
3. The operator watches the display from the start. This run uses macOS `say`
   to announce when to observe and when to switch Clear to the powered keyboard
   hub.
4. If the D6 shell appears, operator types `STATUS`, `MARK CLEARD6`, `READMARK`,
   and `DONE`.
5. Stage0 exits to fastboot; Clear is rebooted to stock Android.
6. Run durable readback to copy `/metadata/d6` summaries into stock-readable
   `/metadata/aconfig`, then review `phase`, `shell-display`, transcript/result,
   and marker files.

## Proof Target

Positive evidence requires all of:

- visible `EXPOSE D6 SHELL` and prompt text that echoes typed keyboard strokes;
- rootfs files survive under `/metadata/d6`, including `bin/busybox`, `init`,
  `rootfs-manifest.txt`, `phase.txt`, and shell transcript/result files;
- transcript records typed commands and marker changes to `CLEARD6`;
- Clear returns to stock Android, or serial-pinned fastboot recovery returns it.

Useful partial evidence requires:

- durable `shell-display.txt` readback naming the last DRM wrapper checkpoint;
- Clear returns to stock Android, or serial-pinned fastboot recovery returns it.

## Disproof / Stop Conditions

- wrong serial, wrong product, or more than one unpinned fastboot target;
- `fastboot boot` upload fails before handoff;
- only the primer/wrong banner appears, such as transient `EXPOSE D3`, with no
  D6 shell prompt;
- screen remains black and readback lacks a DRM wrapper checkpoint;
- checkpoint reaches `before_line_editor_loop` but readback still lacks
  `shell-transcript.txt`;
- no echoed input, no marker update, no stock recovery, or recovery requires
  undocumented steps.

## Phone Run Result

Partial success: rootfs write/readback and recovery passed again, and the DRM
wrapper boundary was localized. The foreground keyboard-shell wrapper stopped
at `checkpoint=before_mode`, before the generic line editor opened input
devices.

Primary phone run:

```text
runner=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T070958Z-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-checkpoint-004
pre_bootloader=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T070958Z-pre-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-checkpoint-004-fastboot
post_bootloader=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T071900Z-post-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-checkpoint-004-fastboot
result=fastboot
stock_recovery=passed
post_recovery_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
post_recovery_slot=_a
```

The original durable readback image proved `shell-display.txt` existed in the
D6 rootfs top list, but did not copy it into `/metadata/aconfig`. A targeted
checkpoint readback artifact was built to recover it:

```text
checkpoint_readback_boot_sha256=8875e8e2a3caef5a7ddae63db34fbbedd29a087c18681865bd9c656d4acfb665
checkpoint_readback_runner=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T072752Z-d6-clear-metadata-rootfs-checkpoint-readback-durable-001-after-checkpoint-004
checkpoint_readback_post_android=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T073034Z-d6-clear-metadata-rootfs-checkpoint-readback-durable-001-after-checkpoint-004-post-android
checkpoint=before_mode
d6_phase=version=1,label=d6-clear-sgm-metadata-rootfs,phase=enter_shell
marker=version=1,label=d6-clear-sgm-metadata-rootfs,phase=seed,operator_command=MARK_CLEARD6_expected
absent=shell-line.txt, shell-result.txt, shell-summary.txt, shell-transcript.txt
```

Recovered checkpoint:

```text
version=1 label=d6-clear-sgm-metadata-rootfs-shell result=checkpoint checkpoint=before_mode card=/dev/dri/card0 step=mode errno=0 waited=0 connector=62 crtc=164 plane=86 target_mode=1260x2800 fb=0 fb_format=AB24 fb_method=- draw_count=0 draw_failed=0 draw_errno=0
```

Interpretation:

- The SGM/RM69260 primer still works: target atomic returned `result=ok`, and
  command-DMA triggered and completed at frame `0000`.
- The foreground DRM shell wrapper opened card0, read resources, set atomic
  caps, and reached mode lookup, then failed to advance past
  `drm_find_target_mode()`.
- The generic evdev line editor still did not start in the DRM-wrapper path.
  The next phone attempt should bypass the wrapper or add a mode-lookup timeout
  and smaller checkpoint inside `drm_find_target_mode()`.
