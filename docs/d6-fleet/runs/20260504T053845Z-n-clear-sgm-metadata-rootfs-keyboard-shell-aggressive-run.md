# 20260504T053845Z N-CLEAR SGM Metadata Rootfs Keyboard Shell Aggressive Run

Lane: `N-CLEAR`
Attention: attended / destructive
Status: complete / partial

## Capsule

- `lane_id`: `N-CLEAR`
- `attention_class`: attended, destructive metadata write
- `host`: this Mac for USB orchestration; Builder 2 `expose-builder-pixel` / `expose-builder-nothing-primary` for the boot image build
- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-002`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-002`
- `payload_rc`: `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`
- `rootfs_bundle`: `/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `local_rootfs_bundle`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `phone_persistent_write`: mounts `/dev/block/by-name/metadata` read-write and writes `/expose-metadata/d6`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Reason For Aggressive Run

The normal board guidance kept Clear rootfs work behind repeatable visible text.
Charlie explicitly asked to try the rootfs and keyboard path now. This run
therefore intentionally jumps to the SGM-primed Clear metadata-rootfs shell
candidate while retaining the hard safety boundaries: serial-pinned Clear only,
fresh board claims, no installed boot write, and documented recovery commands.

## Preconditions

1. Build the image on Builder 2 from an isolated clean checkout, not from the
   dirty default builder tree.
2. Copy the produced `boot.img` back to this Mac and verify SHA-256 before any
   phone command.
3. Confirm Clear is the only serial targeted:
   `00339362A001843`, expected fastboot product `FroggerPro`.
4. Claim `operator`, `this-mac-usb`, `powered-hub-keyboard`, and
   `metadata-destructive-write` on the fleet board.
5. Keep rollback commands ready:
   `fastboot -s 00339362A001843 reboot` and, if metadata poisoning blocks stock
   recovery, `fastboot -s 00339362A001843 erase metadata`.

## Expected Flow

1. Use `fastboot boot` only; do not flash `boot_a`, `init_boot`, `vendor_boot`,
   `metadata`, or `userdata`.
2. Stage0 mounts `/metadata`, copies the reviewed BusyBox/init seed into
   `/metadata/d6`, runs the SGM/RM69260 primer, then starts the foreground DRM
   keyboard shell.
3. Operator moves Clear to the powered keyboard hub during the shell window and
   types `STATUS`, `MARK CLEARD6`, `READMARK`, and `DONE`.
4. Stage0 exits to fastboot, then Clear is rebooted to stock Android.
5. Run `scripts/collect-nothing-d6-metadata-rootfs-evidence.sh --serial
   00339362A001843 --label n-clear-sgm-metadata-rootfs-keyboard-shell-002`
   from stock Android to read back `/metadata/d6`.

## Proof Target

Positive evidence requires all of:

- rootfs files survive under `/metadata/d6`, including `bin/busybox`, `init`,
  `rootfs-manifest.txt`, `phase.txt`, and shell transcript/result files;
- the shell transcript records keyboard input and the marker changes from the
  seed state to `MARK CLEARD6` evidence;
- Clear returns to stock Android, or serial-pinned fastboot recovery returns it
  to stock Android;
- any visible screen result or keyboard LED behavior is recorded by the operator.

## Disproof / Stop Conditions

- wrong serial, wrong product, or more than one unpinned fastboot target;
- build SHA cannot be verified after copy-back;
- fastboot boot upload fails before handoff;
- Clear does not return to ADB or fastboot within the recovery window;
- metadata readback is empty or unreadable after stock recovery.

## Build Result

Passed on Builder 2 from isolated clean checkout
`/home/ccheever/projects/expose-clean-nclear-d6-sgm-metadata-d1ede7a`.

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=no
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-002
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-002
boot_img_sha256=a8e33e6d4b9ca23c5315a58f4773dafa9840e41487fa3745348d8b52804364bb
manifest_sha256=2d06e877391b823dbe4c70057f9241e223d96762a3204643f7ca5659aa73cb48
stage0_payload_manifest_sha256=f484877f2c2cb1cddc89fe93225b36715307b5813b421f937e3653e5130fef07
d6_rootfs_manifest_sha256=7616564fe3d92d0b7521d5336fc6ada8f3fd7caced36d66753232b27f097dcd2
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-002 panic=30
```

## Phone Run Result

Partial success: metadata rootfs write/readback passed; keyboard shell/display
proof failed.

Primary phone run:

```text
runner=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T054411Z-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-002
pre_bootloader=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T054411Z-pre-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-002-fastboot
post_bootloader=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T055312Z-post-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-002-fastboot
result=fastboot
screen_observation=operator later reported transient rainbow EXPOSE D3, then no D6 shell display
operator_followup=2026-05-04T06:26:57Z transient rainbow EXPOSE D3 appeared for a moment
stock_recovery=passed
post_recovery_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
post_recovery_slot=_a
```

The boot image uploaded and handed off. Clear disappeared from Mac USB during
the keyboard-host window, then returned to fastboot at `2026-05-04T05:53:12Z`.
Serial-pinned `fastboot -s 00339362A001843 reboot` returned stock Android with
`sys.boot_completed=1`.

The first stock Android readback attempt failed because `shell` cannot list
`/metadata/d6`:

```text
collector=/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-metadata-rootfs-evidence/20260504T055356Z-n-clear-sgm-metadata-rootfs-keyboard-shell-002
result=FAIL
failure=Permission denied for /metadata and /metadata/d6 from uid=2000(shell)
```

The ACM readback image (`boot.img`
`0547eb8abc87edd3866c052ff9f70b2d321d0dc259cfb9495f011dfd42883288`) opened
`/dev/cu.usbmodem2101` but captured zero serial bytes, so it did not produce
readback data.

The durable readback image then mounted metadata from stage0 and copied
`/metadata/d6` summaries into stock-readable `/metadata/aconfig` files:

```text
durable_readback_boot_sha256=93da6813ba0c98e75953108852f8f3baf83ca1126d7ea09072b5edb0ca0ee848
durable_readback_runner=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T060718Z-d6-clear-metadata-rootfs-readback-durable-001
durable_readback_post_android=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T061010Z-d6-clear-metadata-rootfs-readback-durable-001-post-android
metadata_aconfig_patterns=expose-clear-d6-readback-*
post_android_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
post_android_slot=_a
```

Durable readback facts:

```text
phase=pre_shell
top_list=bin, init, init-readback.txt, marker.txt, rootfs-manifest.txt, rootfs-list-pre.txt, sgm-primer-target.txt, primer-cmd-dma.txt, plus pre-shell diagnostics
bin_list=busybox
rootfs_manifest=version=1,label=d6-clear-sgm-metadata-rootfs,target=/expose-metadata/d6,busybox=/expose-metadata/d6/bin/busybox,init=/expose-metadata/d6/init
marker=version=1,label=d6-clear-sgm-metadata-rootfs,phase=seed,operator_command=MARK_CLEARD6_expected
init_sha256=847aecff50fe9697e350c116352577d48dbd1a1814c4e8431cf90b589121ee9f
busybox_head=ELF64 aarch64 header present
primer_cmd_dma=Command triggered and successful at frame 0000
```

Interpretation:

- The metadata rootfs write succeeded and survived a reboot to stock Android.
- The keyboard shell did not complete: `phase.txt` stayed at `pre_shell`, the
  marker stayed at the seed value, and `shell-summary`, `shell-result`, and
  `shell-transcript` were not present in the readback bundle.
- The display path was not fully dead: operator follow-up reported a transient
  rainbow `EXPOSE D3` screen. That proves at least the primer-era visual path
  can flash on Clear in this image, but this is still not a D6 completion
  because `EXPOSE D6 SHELL`, keyboard input, and shell artifacts were absent.
- Clear is recovered to stock Android on slot `_a`; the D6 rootfs seed remains
  in `/metadata/d6` and the readback summaries remain in `/metadata/aconfig`.
