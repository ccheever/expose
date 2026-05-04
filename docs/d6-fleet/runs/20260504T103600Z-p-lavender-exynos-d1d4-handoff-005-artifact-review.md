# P-LAVENDER Exynos D1/D4 Handoff 005 Artifact Review

Time: 2026-05-04T10:36:00Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: reviewed host artifact; phone run not started by this review

## Purpose

`handoff-004` broadened the module list and made the failure worse: Lavender
disappeared from USB before ADB evidence and recovered only after restoring
stock `init_boot_b` and setting slot `b` active. The stock supplier/devlink
capture after H004 showed that H003's useful deferred sample,
`11100000.phy_platform:_wait_for_supplier_max77759tcpc_25`, maps to the
`stallion` I2C TCPC path under `108d0000.hsi2c/i2c-6/6-0025`, not an SPMI
path.

`handoff-005` therefore restores H003's evidence-retaining 73-entry module
closure and changes only the read-only diagnostics. It adds compact stage0
markers and kmsg/pmsg summaries for the `stallion` I2C/devlink/Exynos DRM
chain: `108d0000.hsi2c`, `i2c-6`, `6-0025`, `max77759tcpc@25-role-switch`,
`11100000.phy`, `11210000.dwc3`, `11210000.usb`, `exynos-drm`,
`19440000.drmdsim`, `19470000.drmdecon`, `gs-drm-connector`, and
`panel-gs-staea`.

This artifact is not a D6 proof and does not authorize metadata/userdata
writes.

## Artifact

- Probe `init_boot.img`:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-005/init_boot.img`
- Probe `init_boot.img` SHA-256:
  `cd69ba88430a2d32cb2056b2143532d787217b8a1188e11569adb0cc3ef4b2e1`
- Stock restore `init_boot.img`:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img`
- Stock restore SHA-256:
  `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`
- Review directory:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-005/review`

## Build Shape

- Wrapper mode: `expose-init-poll-handoff-with-build-prop`
- Stage0 dwell: 10 seconds
- Ramdisk marker: `ro.bootimage.build.id=CP1A.260405.LAVD1D4H005`
- Boot-prop status marker enabled under `ro.bootimage.expose.*`; compact
  status value version is `expose-v15`
- Stock `/init` preserved as `/init.expose-stock`
- Storage and UFS driver diagnostics enabled
- Exynos display driver diagnostics enabled
- New read-only `stallion` supplier diagnostics enabled through the existing
  display diagnostic flag
- Display supplier-bind diagnostics disabled
- Pre-keyboard status capture enabled
- Module load list: 73-entry H003 closure, unchanged SHA-256
  `c7590f0b5955b23c08bcd672a2615b9b7be507091827d55bde20880d054d496f`
- Extra ramdisk module: `panel-boe-nt37290.ko`
- USB role forcing, USB driver bind, USB gadget control, payload, durable
  evidence, and metadata/rootfs writes disabled

## Static Review

Checks:

```text
stock_init_backup_matches=yes
embedded_module_list_matches_plan=yes
extra_panel_module_embedded=yes
display_supplier_bind_diag=disabled
stallion_supplier_diag=present
bootprop_value_version=expose-v15
ro.bootimage.build.id=CP1A.260405.LAVD1D4H005
```

Key hashes:

```text
2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea  stock init_boot.img
cd69ba88430a2d32cb2056b2143532d787217b8a1188e11569adb0cc3ef4b2e1  reviewed probe init_boot.img
a2ad81ab3a26b7c0d9a001cdfcebfc7bd0b65a37ba376faa6811715047d85e60  probe /init
4eac6e1bab2b9eb1406df58ecefb6d8ae757756f3b395c2f138021a7225c286e  probe /init.expose-stock
189a0af727ca750f0b3f12c274b28897d70eacfd087a333426a29618ac62b811  probe build.prop
c7590f0b5955b23c08bcd672a2615b9b7be507091827d55bde20880d054d496f  probe module list
a46abd872239adeaa71bed0f0b9863e75bfd99c24837f786d7d99770c593d777  embedded panel-boe-nt37290.ko
1a140ef57bbd842da4d185a56a88cc4a334f74eda2371f4a5b0b162e52a4649d  H005 expose-init.c source
```

AVB review:

- Stock `init_boot.img`: `Algorithm: SHA256_RSA4096`, rollback index
  `1775347200`, partition `init_boot`
- Probe `init_boot.img`: `Algorithm: NONE`, rollback index `1775347200`,
  partition `init_boot`, image size `8388608` bytes

## Phone Run Gate

If run, H005 may only use the existing reversible Lavender path: flash active
`init_boot`, temporarily boot the already-qualified common/GKI `boot.img`,
capture early `ro.bootimage.expose.*`, restore stock `init_boot_b`, set active
slot `b` if needed, and verify stock Android. No powered hub, USB role forcing,
payload, or metadata/rootfs write is approved.

Positive signal: ADB evidence returns as in H003 and the new `stal*` markers
show where the `stallion` TCPC/PHY/Exynos DRM chain exists or binds before
handoff.

Negative signal: no USB before evidence, the same no-boot-completion/no-DRM
marker set with no sharper `stal*` discriminator, wrong serial/product, or
stock restore failure.
