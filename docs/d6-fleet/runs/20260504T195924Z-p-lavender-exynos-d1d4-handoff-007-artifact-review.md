# P-LAVENDER Exynos D1/D4 Handoff 007 Artifact Review

Time: 2026-05-04T19:59:24Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: reviewed host artifact; phone run not started by this review

## Purpose

H006 is the first narrow follow-up to H005's retained negative: it keeps the
evidence-retaining module closure and adds only the stock I2C controller
modules `i2c-exynos5.ko` and `i2c-acpm.ko`. H007 keeps that same module list
but improves the retained marker channel before spending another phone cycle.

The new diagnostic records `ro.bootimage.expose.modkeys`, a compact read-only
summary of key module load status for the Lavender I2C/TCPC/USB/display chain:

- `ie`: `i2c-exynos5.ko`
- `ia`: `i2c-acpm.ko`
- `tc`: `tcpci_max77759.ko`
- `up`: `usb_psy.ko`
- `ph`: `phy-exynos-usbdrd-eusb-super.ko`
- `dw`: `dwc3-exynos-usb.ko`
- `xd`: `exynos-drm.ko`
- `gc`: `gs-drm-connector.ko`
- `gp`: `gs-panel.ko`
- `ps`: `panel-gs-staea.ko`
- `pb`: `panel-boe-nt37290.ko`

Values are `1` for loaded, `2` for already present/`EEXIST`, negative errno for
failure, and `-99` if the named module was never reached by the list. This
should make an unchanged H006-style no-boot-completion result actionable: the
next run can distinguish missing files, dependency failures, already-loaded
drivers, and successful module insertion without relying only on the truncated
generic failure sample.

This artifact is not a D6 proof and does not authorize metadata/userdata
writes.

## Artifact

- Probe `init_boot.img`:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-007/init_boot.img`
- Probe `init_boot.img` SHA-256:
  `a8c2b71051d267723d46d63b4c368e62140fb45d45997a739936990056c91a3c`
- Stock restore `init_boot.img`:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img`
- Stock restore SHA-256:
  `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`
- Review directory:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-007/review`

## Build Shape

- Wrapper mode: `expose-init-poll-handoff-with-build-prop`
- Stage0 dwell: 10 seconds
- Ramdisk marker: `ro.bootimage.build.id=CP1A.260405.LAVD1D4H007`
- Boot-prop status marker enabled under `ro.bootimage.expose.*`; compact
  status value version is `expose-v16`
- Stock `/init` preserved as `/init.expose-stock`
- Storage and UFS driver diagnostics enabled
- Exynos display driver diagnostics enabled, including the H005 `stallion`
  read-only supplier diagnostics
- New key-module status diagnostic enabled as `ro.bootimage.expose.modkeys`
- Display supplier-bind diagnostics disabled
- Pre-keyboard status capture enabled
- Module load list: same 75-entry H006 list
- Module list SHA-256:
  `c3719cdf652f9f4a852a7ba23a0d398e80dda16acb7a250e6e97779d8edacd95`
- Extra ramdisk module: `panel-boe-nt37290.ko`
- USB role forcing, USB driver bind, USB gadget control, payload, durable
  evidence, and metadata/rootfs writes disabled

## Static Review

Checks:

```text
stock_init_backup_matches_h006=yes
embedded_module_list_matches_plan=yes
extra_panel_module_embedded=yes
i2c_modules_added=yes
display_supplier_bind_diag=disabled
stallion_supplier_diag=present
key_module_status_diag=present
bootprop_value_version=expose-v16
ro.bootimage.build.id=CP1A.260405.LAVD1D4H007
```

Counts:

```text
module_list_count=75
h006_module_list_count=75
module_list_matches_h006=yes
extra_module_count=1
root_lib_modules_count=0
root_extra_modules_count=1
```

Key hashes:

```text
2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea  stock init_boot.img
a8c2b71051d267723d46d63b4c368e62140fb45d45997a739936990056c91a3c  reviewed probe init_boot.img
673a93518eb8ccceffeafea27e41c6733ac3d3f92f3fec4a7df95af1304d8e71  probe /init
4eac6e1bab2b9eb1406df58ecefb6d8ae757756f3b395c2f138021a7225c286e  probe /init.expose-stock
aa10ee8aa8027aed0622f75156689f6731a911c840de316b783e06c2c3611405  probe build.prop
c3719cdf652f9f4a852a7ba23a0d398e80dda16acb7a250e6e97779d8edacd95  probe module list
a46abd872239adeaa71bed0f0b9863e75bfd99c24837f786d7d99770c593d777  embedded panel-boe-nt37290.ko
dbbfb968e463772c496e7e28a0913f3bcad8f137c2d732c69a1b32473a3ede6a  H007 expose-init.c source
```

AVB review:

- Stock `init_boot.img`: `Algorithm: SHA256_RSA4096`, rollback index
  `1775347200`, partition `init_boot`, image size `8388608` bytes
- Probe `init_boot.img`: `Algorithm: NONE`, rollback index `1775347200`,
  partition `init_boot`, image size `8388608` bytes

## Phone Run Gate

No H007 phone run was started because P-GREEN currently holds the shared
build-machine ADB/fastboot and `pixel-destructive-write` claims for an active
attended run. If run later, H007 may only use the existing reversible Lavender
path: flash active `init_boot`, temporarily boot the already-qualified
common/GKI `boot.img`, capture early `ro.bootimage.expose.*`, restore stock
`init_boot_b`, set active slot `b` if needed, and verify stock Android. No
powered hub, USB role forcing, payload, supplier bind, or metadata/rootfs write
is approved.

Positive signal: compared with H005, the retained markers should show whether
`stali2c6`, `staltcpcb`, `stalrole`, `stalphb`, `staldwc3b`, `stalusbb`,
`stalpanelb`, or `stalcard0` advance, and `modkeys` should explain whether the
key modules loaded, already existed, or failed.

Negative signal: no USB before evidence, no retained marker, unchanged H005
bind state with key-module failures, wrong serial/product, or stock restore
failure.

## D6 Status

This host artifact closes no D6 gate. Lavender still lacks built-in display
text, physical keyboard input, an on-screen shell loop, rootfs write/readback,
reboot/power-cycle persistence, and non-operator reproduction.
