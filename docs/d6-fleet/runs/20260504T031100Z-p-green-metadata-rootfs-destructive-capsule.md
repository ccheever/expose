# 20260504T031100Z P-GREEN Metadata Rootfs Destructive Capsule

Lane: `P-GREEN`
Attention: attended
Status: blocked
Classification: first Pixel metadata-rootfs write candidate; destructive

## Purpose

Prepare the later P-GREEN D6 rootfs shell run so the storage step is ready if
the Green MAX77759/direct-role route proves physical USB keyboard input.

This capsule must not be run now. It writes `/expose-metadata/d6` on the Pixel
`metadata` partition and therefore consumes the fleet destructive-write gate
unless `docs/d6-fleet/decisions.md` first records a clean earlier destructive
write recovery.

## Blockers

- Green is currently ADB-ready on the build-machine direct cable as of
  `docs/d6-fleet/runs/20260504T093845Z-p-green-passive-transport-check.md`.
- P-GREEN post-restore stock Android and unlocked bootloader recaptures passed
  in qualification-chain run
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs/20260504T042157Z/summary.txt`.
- P-GREEN qualification smoke passed after those recaptures with
  `result=PASS_QUALIFICATION_SMOKE`.
- The attended MAX77759/direct-role handoff has not yet proven downstream
  keyboard/HID/input on Green.
- `docs/pixel-rootfs-target-decision.md` still lacks Charlie's sign-off.
- `docs/d6-fleet/decisions.md` records no clean first destructive-write
  recovery.

## Host-Only Build

The host-only Pixel D6 shell wrapper build completed on `build-machine`. No
ADB command, fastboot command, flash, boot, restore, or metadata write was
performed.

```text
label=p-green-d6-metadata-rootfs-shell-directrole-001
output_dir=/home/ccheever/expose-build/images/p-green-d6-metadata-rootfs-shell-directrole-001
init_boot_img=/home/ccheever/expose-build/images/p-green-d6-metadata-rootfs-shell-directrole-001/init_boot.img
init_boot_img_sha256=d70a424c299e031d483a9ef021ffa81f6e45ee0795d402b02fcec20da8ef5c3b
build_log_sha256=7737fb35623b568fc361fe67b66f10449578aa58f25890dba6d71c7f7689e391
sha256sums_sha256=1fd510182334252b87c78bd7ed41c972a37cfb8d36b8cfb8f77f8c9c3c4a744a
payload_tool_sha256=cbf2d4cb0819eaae93f571d78179e31103635e37cca2e856e3ca50434c5d5fa3
payload_rc_sha256=9211567e3ea37eb6224d774295d0316a4a1a6163d0a7b1dcad14fb564bf524b6
rootfs_busybox_sha256=78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9
rootfs_init_sha256=aee49e9bc1f77630787d7e6507bc77f537b067df4ea11afb033ebf25f40458ac
extra_firmware_list_sha256=35d9d660ede92275b3a82f0d82e04540025e0b4a6e407970281f3738238fff04
paired_max77759_boot_img=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img
paired_max77759_boot_img_sha256=2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749
stock_init_boot_img=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img
stock_init_boot_img_sha256=65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7
rootfs_bundle=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit
rootfs_bundle_tar_sha256=07e4a7636e1c9859a8b9309386b010efe669e6e35870985d35c52e42ba5ec695
```

The wrapper embeds `/expose-d6-rootfs/bin/busybox` and
`/expose-d6-rootfs/init`, then the payload copies them into
`/expose-metadata/d6` after mounting `/dev/block/by-name/metadata` read-write.

## Payload

Source payload:

```text
src/phase0/nothing-builtin-init/payload/expose-drm-pixel-card0-keyboard-shell-d6-metadata-rootfs-target.rc
```

The payload uses the new Pixel direct-role shell command:

```text
drm-keyboard-shell-session-pixel-direct-role-host-loop d6-p-green-metadata-rootfs-shell /dev/dri/card0 20 480 10 1 /expose-metadata/d6/shell-summary.txt /expose-metadata/d6/shell-line.txt /expose-metadata/d6/shell-result.txt /expose-metadata/d6/shell-transcript.txt /expose-metadata/d6/marker.txt /expose-metadata/d6/shell-display.txt 497 31 252 1344 2992
```

That keeps the Pixel direct-role host path active while the on-screen shell
accepts `STATUS`, `MARK`, `READMARK`, and `DONE`. It is paired with the
MAX77759 patched boot image because P-MUSTANG 017 showed direct role/root hubs
without downstream keyboard enumeration; Green still needs the data-switch
variable to make this useful.

## Required Claims

Before staging or running this image, reread the board and claim:

```text
operator
build-machine-adb-server
build-machine-fastboot
build-machine-usb-p-green
powered-hub-keyboard
metadata-destructive-write
pixel-destructive-write
```

If `docs/d6-fleet/decisions.md` later records a clean first destructive-write
recovery, the board may drop `metadata-destructive-write` and keep the
Pixel-family destructive claim. Until then, claim both.

## Pre-Write Snapshot

Capture fresh Green-specific post-restore/pre-write evidence. Do not reuse the
locked bootloader baseline or Porcelain evidence as the write baseline.

Suggested build-machine sequence after transport returns:

```sh
cd /home/ccheever/projects/expose-p-green-main

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
scripts/recapture-p-green-post-restore-state.sh --execute

FASTBOOT_SERIAL=63180DLCQ000AN fastboot -s 63180DLCQ000AN getvar all \
  > /home/ccheever/expose-build/firmware/pixel-10-pro-xl/prewrite/p-green-d6-metadata-fastboot-getvar-all.txt 2>&1
FASTBOOT_SERIAL=63180DLCQ000AN fastboot -s 63180DLCQ000AN getvar partition-size:metadata \
  > /home/ccheever/expose-build/firmware/pixel-10-pro-xl/prewrite/p-green-d6-metadata-partition-size.txt 2>&1
```

The pre-write result must record serial `63180DLCQ000AN`, product `mustang`,
active slot, unlocked bootloader state, stock fingerprint
`CP1A.260405.005`, `/dev/block/by-name`, `/proc/partitions`, and
`partition-size:metadata`.

## Future Runner

Only after all blockers clear, the likely run shape is the existing Pixel D1b
runner with this `init_boot.img`, the MAX77759 patched `boot.img`, and an
operator hub/keyboard move during the shell window:

```sh
cd /home/ccheever/projects/expose-p-green-main

LABEL=p-green-d6-metadata-rootfs-shell-directrole-001-run-$(date -u +%Y%m%dT%H%M%SZ)
SUMMARY_PATH=/home/ccheever/expose-build/images/$LABEL.summary.txt

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
PIXEL_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
PROBE_LABEL="$LABEL" \
PROBE_INIT_BOOT_IMAGE=/home/ccheever/expose-build/images/p-green-d6-metadata-rootfs-shell-directrole-001/init_boot.img \
EXPECTED_PROBE_INIT_BOOT_SHA256=d70a424c299e031d483a9ef021ffa81f6e45ee0795d402b02fcec20da8ef5c3b \
PROBE_BOOT_IMAGE=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img \
EXPECTED_PROBE_BOOT_SHA256=2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749 \
STOCK_INIT_BOOT_IMAGE=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img \
SUMMARY_PATH="$SUMMARY_PATH" \
POLL_LOG_PATH="${SUMMARY_PATH%.summary.txt}.poll.txt" \
WAIT_FOR_FASTBOOT_RETURN_SECONDS=1500 \
RECOVERY_WATCH_AFTER_TIMEOUT_SECONDS=600 \
USB_POLL_INTERVAL_SECONDS=5 \
./scripts/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh
```

When the built-in screen shows `EXPOSE D6 SHELL`, type:

```text
STATUS
MARK GREEND6
READMARK
DONE
```

## Proof

Positive proof for this destructive S1/rootfs step requires:

- Camera or direct observation evidence of `EXPOSE D6 SHELL` and the typed
  command sequence on Green's built-in display.
- `MARK GREEND6` and `READMARK` visibly succeed on-screen.
- The payload copies `busybox` and `init` into `/expose-metadata/d6`.
- The payload writes shell transcript, marker, phase, kmsg, and rootfs-list
  files under `/expose-metadata/d6`.
- The wrapper observes the expected fastboot return and restores stock
  `init_boot`.
- A later Expose boot reads `/expose-metadata/d6/marker.txt` after reboot and
  physical power cycle.

This still does not complete D6 unless the same P-GREEN route also proves
reboot and physical power-cycle persistence, documents recovery, and passes
non-operator reproduction.

## Recovery

Primary rollback if metadata breaks Android boot or setup:

```sh
fastboot -s 63180DLCQ000AN erase metadata
fastboot -s 63180DLCQ000AN flash init_boot_b /home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img
fastboot -s 63180DLCQ000AN reboot
```

If the active slot is not `b`, use the captured active slot. Fallback recovery
is the serial-pinned official CP1A.260405.005 factory restore flow with wipe.

## Result

Blocked but materially staged. The Pixel direct-role visible shell command and
the P-GREEN D6 metadata-rootfs shell `init_boot` wrapper now exist as host-only
artifacts. Green is no longer transport-blocked, but the destructive rootfs
route remains blocked on Pixel keyboard proof, rootfs-target sign-off, first
destructive-write policy, fresh pre-write capture, and board claims.
