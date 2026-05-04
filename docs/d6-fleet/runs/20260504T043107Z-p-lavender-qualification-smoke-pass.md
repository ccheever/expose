# 20260504T043107Z P-LAVENDER Qualification Smoke PASS

Lane: `P-LAVENDER`
Attention: semi-attended wrapper already completed
Status: completed; qualification PASS
Classification: post-restore recapture and guarded qualification smoke

## Purpose

Record that Pixel 10a Lavender moved past the post-restore transport blocker.
The restored phone was recaptured as stock Android and unlocked bootloader,
then ran the guarded `stallion` common/GKI plus `init_boot` qualification
smoke and returned to stock Android.

This is not a D6 proof. It only admits Lavender to a future reversible
Pixel 10a-specific next gate.

## Evidence

- Qualification chain:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-qualification-chain-runs/20260504T043107Z`
- Chain summary:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-qualification-chain-runs/20260504T043107Z/summary.txt`
- Smoke review:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-qualification-chain-runs/20260504T043107Z/qualification-smoke-review.log`
- Post-restore recapture:
  `/home/ccheever/expose-build/firmware/pixel-10a/post-restore-recapture-runs/20260504T043108Z`
- Stock Android recapture:
  `/home/ccheever/expose-build/firmware/pixel-10a/stock-state/20260504T043112Z-p-lavender-post-restore-stock`
- Bootloader recapture:
  `/home/ccheever/expose-build/firmware/pixel-10a/bootloader-state/20260504T043113Z-p-lavender-post-restore-unlocked`

## Result

```text
result=PASS_QUALIFICATION_SMOKE
recapture_result=PASS_STOCK_AND_BOOTLOADER_RECAPTURED
smoke_review_result=PASS
```

The recapture review passed with `pass_count=35`, `gap_count=0`. It confirmed
serial `5B281JEA315841`, product `stallion`, unlocked bootloader state,
current slot `b`, non-slotted `metadata`, and
`partition-size:metadata=0x4000000`.

The smoke review passed with `pass_count=46`, `gap_count=0`. The wrapper:

- captured active slot `b`;
- flashed the probe wrapper to `init_boot_b`;
- fastboot-booted the source-built common/GKI boot image;
- retained early and late smoke evidence;
- restored stock `init_boot_b`;
- rebooted to stock Android with ADB `device`.

Key hashes:

```text
boot.img probe=168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2
init_boot.img probe=71def6cff76f862913aa66ca51843c72b1344dacf8e5b2feff14b9f606ef3b07
init_boot.img stock=2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea
```

Post-restore stock Android reports:

```text
serial=5B281JEA315841
product=stallion
platform=zumapro
build=CP1A.260405.005
fingerprint=google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys
android_slot=_b
bootloader_unlocked=1
verifiedbootstate=orange
```

## D6 Status

Lavender remains D6-incomplete. This pass does not prove no-handoff display
text, physical keyboard input, an on-screen shell loop, metadata rootfs
write/readback, reboot or power-cycle persistence, or non-operator
reproduction.

The next useful work is a Pixel 10a-specific reversible D1/D4 capsule based on
`stallion` stock facts. Do not copy `mustang` display, USB, or MAX77759
assumptions into this lane.
