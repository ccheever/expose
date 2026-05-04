# P-LAVENDER Exynos D1/D4 Handoff 003 Run

Time: 2026-05-04T09:48:38Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: partial ADB marker evidence; no boot completion; stock restored

## Purpose

Run the reviewed `handoff-003` artifact as an evidence-retaining discriminator.
It restores the `handoff-001` 73-entry module closure that preserved ADB marker
evidence, while keeping display supplier-bind diagnostics, USB role forcing,
payloads, and metadata/rootfs writes disabled.

## Artifact

- Probe `init_boot.img`:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-003/init_boot.img`
- Probe SHA-256:
  `9ab0b0d4dbf5940f665bc5eb15c036927c3ce912e6b6f55a758132959fe81a52`
- Common/GKI `boot.img` SHA-256:
  `168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`
- Stock restore `init_boot.img` SHA-256:
  `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`

Run directory:

```text
/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T094838Z
```

## Result

The bounded runner flashed active `init_boot_b` and temp-booted the common/GKI
image. Its first ADB wait returned `adb_wait_result=fastboot` and the trap could
not immediately restore stock because neither ADB nor fastboot was reachable at
that instant. Shortly afterward Lavender returned as ADB `device`, still under
the H003 boot image:

```text
ro.bootimage.build.id=CP1A.260405.LAVD1D4H003
ro.build.id=CP1A.260405.005
ro.boot.slot_suffix=_b
sys.boot_completed=
```

Post-run capture:

```text
/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T094838Z/post-run-adb-capture-20260504T095007Z
```

Selected retained markers:

```text
ro.bootimage.expose.stage0=1
ro.bootimage.expose.mode=poll_handoff
ro.bootimage.expose.poll=10
ro.bootimage.expose.modreq=73
ro.bootimage.expose.modload=46
ro.bootimage.expose.modfail=51
ro.bootimage.expose.modexist=195
ro.bootimage.expose.dispdiag=1
ro.bootimage.expose.dispdefdrm=1
ro.bootimage.expose.dispdefsample=drmdecon_
ro.bootimage.expose.dispcard0=0
ro.bootimage.expose.disppanel=0
ro.bootimage.expose.dispbinda=0
ro.bootimage.expose.prekbd=1
ro.bootimage.expose.prekbddrm=1
ro.bootimage.expose.prekbddrmsample=version
ro.bootimage.expose.ufsdiag=1
ro.bootimage.expose.ufsdefsample=17000000.aoc_platform:_wait_for_supplier_LDO5S
```

`/dev/dri` was absent in the H003 boot. This is not a D6 display proof.

## Restore

Manual stock restore used serial-pinned ADB to enter bootloader, confirmed
fastboot product `stallion` and current slot `b`, flashed stock `init_boot_b`,
and rebooted.

Restore log:

```text
/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T094838Z/manual-stock-restore-20260504T095037Z.txt
```

Post-restore result:

```text
boot_completed=1
ro_bootimage_build_id=CP1A.260405.005
ro_build_id=CP1A.260405.005
fingerprint=google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys
slot_suffix=_b
```

## Conclusion

`handoff-003` disproves the broad-closure no-USB hypothesis: restoring the
`handoff-001` module closure brought back ADB marker evidence, so the
`handoff-002` no-USB failure most likely came from trimming foundational early
platform dependencies. The run still does not reach Android boot completion and
does not create a DRM device node, so D6 remains incomplete.

Next Lavender-only probe should keep H003's no-role/no-payload/no-metadata
shape but expand toward stock module load order around PMIC, battery, panel,
and display dependencies instead of repeating H003 unchanged.
