# 20260503T235941Z P-GREEN Bootloader-State Reviewer

Lane: `P-GREEN`
Attention: unattended
Status: complete
Classification: host-side reviewer only

## Purpose

Add a reusable reviewer for P-GREEN Pixel 10 Pro XL bootloader-state captures.
The reviewer classifies the fastboot bundle facts needed before P-GREEN can
advance to unlock, restore proof, or Pixel metadata/rootfs work.

This does not touch a phone, claim board resources, reboot a device, unlock,
flash, erase, or authorize storage writes.

## Reviewer

Script:

```sh
scripts/review-pixel-10-pro-xl-bootloader-state.sh
```

Default expectations:

- Serial: `63180DLCQ000AN`
- Product: `mustang`
- Lock state: `unlocked=no` unless `EXPECTED_UNLOCKED=yes` is supplied
- Bootloader fastboot, not userspace fastbootd
- Required storage sizes: `metadata`, `userdata`, `super`, and the slotted
  boot-chain partitions used by the Pixel probe/restore lane

## Validation

`bash -n` passed.

A synthetic locked P-GREEN fixture returned:

- `pass_count=35`
- `gap_count=0`
- `result=PASS`

## Capsule Updates

- `docs/d6-fleet/runs/20260503T233302Z-p-green-bootloader-baseline.md`
  now runs the reviewer after the semi-attended read-only bootloader capture.
- `docs/d6-fleet/runs/20260503T234813Z-p-green-unlock-restore-proof.md`
  now reviews both the pre-unlock locked capture and the post-restore unlocked
  capture.
- The unlock capsule now leaves the pre-unlock capture in bootloader
  (`REBOOT_AFTER_CAPTURE=no`) before `fastboot flashing unlock`; the standalone
  baseline capsule still returns to Android.

## Gate Status

P-GREEN remains blocked on the actual semi-attended bootloader baseline,
attended unlock/restore proof, qualification smoke, and storage sign-off. This
only removes manual review ambiguity from those future operator-window steps.
