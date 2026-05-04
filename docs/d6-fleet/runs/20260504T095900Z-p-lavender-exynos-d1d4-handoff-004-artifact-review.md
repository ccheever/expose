# P-LAVENDER Exynos D1/D4 Handoff 004 Artifact Review

Time: 2026-05-04T09:59:00Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: reviewed host artifact; phone run not started by this review

## Purpose

`handoff-003` restored ADB marker evidence but still stopped before boot
completion and exposed no `/dev/dri` node. Its retained markers showed only
`46/73` module loads and no real DRM card, while stock Lavender loads a much
wider PMIC, battery, panel, and Exynos display sequence before Android is fully
up.

`handoff-004` keeps the same reversible safety shape as H003 but changes the
module list to a stock-order early-display closure: the first 204 entries from
`vendor_boot_16k-modules.load` through `panel-gs-staea.ko`, plus
`panel-boe-nt37290.ko` as an extra embedded panel module.

This artifact is not a D6 proof and does not authorize metadata/userdata
writes.

## Artifact

- Probe `init_boot.img`:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-004/init_boot.img`
- Probe `init_boot.img` SHA-256:
  `779643dc91211fe6279212afda1c98b1e38df81300b192e7fedd2ff15a78e95a`
- Stock restore `init_boot.img`:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img`
- Stock restore SHA-256:
  `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`
- Review directory:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-004/review`

## Build Shape

- Wrapper mode: `expose-init-poll-handoff-with-build-prop`
- Stage0 dwell: 10 seconds
- Ramdisk marker: `ro.bootimage.build.id=CP1A.260405.LAVD1D4H004`
- Boot-prop status marker enabled under `ro.bootimage.expose.*`
- Stock `/init` preserved as `/init.expose-stock`
- Storage and UFS driver diagnostics enabled
- Exynos display driver diagnostics enabled
- Display supplier-bind diagnostics disabled
- Pre-keyboard status capture enabled
- Module load list: 205 entries
- Module list source: stock `vendor_boot_16k-modules.load` entries 1-204 plus
  `panel-boe-nt37290.ko`
- USB role forcing, USB driver bind, USB gadget control, payload, durable
  evidence, and metadata/rootfs writes disabled

## Static Review

Checks:

```text
stock_init_backup_matches=yes
embedded_module_list_matches_plan=yes
extra_panel_module_embedded=yes
display_supplier_bind_diag=disabled
ro.bootimage.build.id=CP1A.260405.LAVD1D4H004
```

Key hashes:

```text
2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea  stock init_boot.img
779643dc91211fe6279212afda1c98b1e38df81300b192e7fedd2ff15a78e95a  reviewed probe init_boot.img
35e7b8cf1f718298a178cde1b5a09d08f156c893cda12b53c87d1f6af045a363  probe /init
4eac6e1bab2b9eb1406df58ecefb6d8ae757756f3b395c2f138021a7225c286e  probe /init.expose-stock
b52c8c52aab42626d73c900cfec1c92f23d98776d9a3fc5cdad8c25c9f8b2d56  probe build.prop
ef4f8e677877138d0e553e9d759f0f73a2e1b561da6e4cfdc1f68a0b9563e5fe  probe module list
a46abd872239adeaa71bed0f0b9863e75bfd99c24837f786d7d99770c593d777  embedded panel-boe-nt37290.ko
```

AVB review:

- Stock `init_boot.img`: `Algorithm: SHA256_RSA4096`, rollback index
  `1775347200`, partition `init_boot`
- Probe `init_boot.img`: `Algorithm: NONE`, rollback index `1775347200`,
  partition `init_boot`, image size `8388608` bytes

## Phone Run Gate

If run, H004 may only use the existing reversible Lavender path: flash active
`init_boot`, temporarily boot the already-qualified common/GKI `boot.img`,
capture early `ro.bootimage.expose.*`, restore stock `init_boot_b`, and verify
stock Android. No powered hub, USB role forcing, payload, or metadata/rootfs
write is approved.

Positive signal: ADB evidence returns and shows materially better display
state, such as a DRM card, panel marker, or a reduced PMIC/display supplier
failure set.

Negative signal: no USB before evidence, the same no-boot-completion/no-DRM
marker set as H003, wrong serial/product, or stock restore failure.
