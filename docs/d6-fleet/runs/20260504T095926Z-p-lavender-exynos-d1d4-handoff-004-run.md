# P-LAVENDER Exynos D1/D4 Handoff 004 Run

Time: 2026-05-04T09:59:26Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: negative; no USB enumeration before evidence; stock restored

## Purpose

Run the reviewed `handoff-004` stock-order early-display closure. The artifact
kept the reversible H003 safety shape but expanded the module list to 205
entries from stock `vendor_boot_16k-modules.load` through `panel-gs-staea.ko`,
plus `panel-boe-nt37290.ko`.

No USB role forcing, USB gadget control, payload, durable evidence, or
metadata/rootfs write was enabled.

## Artifact

- Probe `init_boot.img`:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-004/init_boot.img`
- Probe SHA-256:
  `779643dc91211fe6279212afda1c98b1e38df81300b192e7fedd2ff15a78e95a`
- Module list SHA-256:
  `ef4f8e677877138d0e553e9d759f0f73a2e1b561da6e4cfdc1f68a0b9563e5fe`
- Module count: `205`
- Common/GKI `boot.img` SHA-256:
  `168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`
- Stock restore `init_boot.img` SHA-256:
  `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`

Run directory:

```text
/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T095926Z
```

## Result

The runner flashed `init_boot_b` and temp-booted the common/GKI image. The
bounded wait saw fastboot briefly, then the phone disappeared from ADB,
fastboot, and USB sysfs before any H004 marker evidence was captured:

```text
active_slot=b
init_boot_partition=init_boot_b
probe_init_boot_image_sha256=779643dc91211fe6279212afda1c98b1e38df81300b192e7fedd2ff15a78e95a
adb_wait_result=fastboot
adb_wait_fastboot_visible=yes
WARNING: Could not restore stock init_boot automatically because neither adb nor fastboot is reachable.
```

The operator recovered the phone to bootloader. Fastboot then reported
`current-slot: a`, indicating the bootloader had fallen back away from the
previously working `_b` slot after the H004 failure.

## Restore

First restore attempt failed before flashing because of a shell parsing bug in
the ad hoc restore command. The retry restored stock `init_boot_a`, but Android
did not return and the phone remained in fastboot on slot `a`.

Final recovery restored stock `init_boot_b`, set active slot `b`, and rebooted:

```text
restore_partition=init_boot_b
Setting current slot to 'b'                        OKAY
adb_seen=yes
boot_completed=1
ro_bootimage_build_id=CP1A.260405.005
ro_build_id=CP1A.260405.005
fingerprint=google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys
slot_suffix=_b
```

Restore logs:

```text
/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T095926Z/manual-stock-restore-20260504T100459Z.txt
/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T095926Z/manual-stock-restore-retry-20260504T100530Z.txt
/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T095926Z/manual-stock-restore-slot-b-20260504T100921Z.txt
```

## Conclusion

`handoff-004` is closed negative. Expanding to the broad stock-order
PMIC/panel/display closure made the failure mode worse than H003: no ADB
markers were retained, USB disappeared, and bootloader slot fallback occurred.

Do not repeat H004 unchanged. The next Lavender step should be host-only
analysis or a narrower reviewed artifact that preserves H003's evidence path
and avoids broad stock-order module expansion. D6 remains incomplete:

```text
audit_result=FAIL_D6_INCOMPLETE
pass_count=6
gap_count=25
```
