# P-LAVENDER Exynos D1/D4 Handoff 006 Artifact Review

Time: 2026-05-04T11:01:46Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: reviewed host artifact; phone run not started by this review

## Purpose

`handoff-005` preserved H003's evidence-retaining module closure and added
read-only `stallion` I2C/devlink/Exynos DRM diagnostics. The phone run retained
markers but still missed early `i2c-6`, TCPC, role switch, PHY, DWC3, USB,
panel, and `card0` binds. A later ADB sysfs capture before restore showed those
I2C/TCPC/role paths existed by the time Android userspace was reachable, so the
next discriminator should test a narrow early module/order gap rather than
repeat H005 unchanged or return to H004's broad 205-module list.

The host-side stock module inventory shows `i2c-exynos5.ko` and `i2c-acpm.ko`
in the factory `vendor_boot_16k` module load order. H003/H005's 73-entry list
omitted both. `handoff-006` is therefore H005 plus exactly those two I2C
controller modules, inserted after `max77779_contaminant.ko` and before the
later Exynos display/charger modules. The H005 source and read-only marker set
are unchanged.

This artifact is not a D6 proof and does not authorize metadata/userdata
writes.

## Artifact

- Probe `init_boot.img`:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-006/init_boot.img`
- Probe `init_boot.img` SHA-256:
  `dfd8ed1a672284be62749972480ed88a923c903d146abeaa932e8611b31b4451`
- Stock restore `init_boot.img`:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img`
- Stock restore SHA-256:
  `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`
- Review directory:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-006/review`

## Build Shape

- Wrapper mode: `expose-init-poll-handoff-with-build-prop`
- Stage0 dwell: 10 seconds
- Ramdisk marker: `ro.bootimage.build.id=CP1A.260405.LAVD1D4H006`
- Boot-prop status marker enabled under `ro.bootimage.expose.*`; compact
  status value version is `expose-v15`
- Stock `/init` preserved as `/init.expose-stock`
- Storage and UFS driver diagnostics enabled
- Exynos display driver diagnostics enabled, including the H005 `stallion`
  read-only supplier diagnostics
- Display supplier-bind diagnostics disabled
- Pre-keyboard status capture enabled
- Module load list: 75 entries, H005's 73-entry closure plus
  `i2c-exynos5.ko` and `i2c-acpm.ko`
- Module list SHA-256:
  `c3719cdf652f9f4a852a7ba23a0d398e80dda16acb7a250e6e97779d8edacd95`
- Extra ramdisk module: `panel-boe-nt37290.ko`
- USB role forcing, USB driver bind, USB gadget control, payload, durable
  evidence, and metadata/rootfs writes disabled

Inserted module order:

```text
45 max777x9_contaminant.ko
46 max77759_contaminant.ko
47 max77779_contaminant.ko
48 i2c-exynos5.ko
49 i2c-acpm.ko
50 exynos_devfreq.ko
```

## Static Review

Checks:

```text
stock_init_backup_matches_h005=yes
embedded_module_list_matches_plan=yes
extra_panel_module_embedded=yes
i2c_modules_added=yes
display_supplier_bind_diag=disabled
stallion_supplier_diag=present
bootprop_value_version=expose-v15
ro.bootimage.build.id=CP1A.260405.LAVD1D4H006
```

Counts:

```text
module_list_count=75
h005_module_list_count=73
added_modules=i2c-acpm.ko,i2c-exynos5.ko
extra_module_count=1
root_lib_modules_count=0
root_extra_modules_count=1
```

Key hashes:

```text
2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea  stock init_boot.img
dfd8ed1a672284be62749972480ed88a923c903d146abeaa932e8611b31b4451  reviewed probe init_boot.img
c14608cfb1659a2293039b23c81d262f78a4192dade8606741668df544e49e0b  probe /init
4eac6e1bab2b9eb1406df58ecefb6d8ae757756f3b395c2f138021a7225c286e  probe /init.expose-stock
936cef2bc5747a7c2bb47131ad44f0dd3af6d0f593341a96f2143b153a2b1813  probe build.prop
c3719cdf652f9f4a852a7ba23a0d398e80dda16acb7a250e6e97779d8edacd95  probe module list
a46abd872239adeaa71bed0f0b9863e75bfd99c24837f786d7d99770c593d777  embedded panel-boe-nt37290.ko
1a140ef57bbd842da4d185a56a88cc4a334f74eda2371f4a5b0b162e52a4649d  H006 expose-init.c source
```

AVB review:

- Stock `init_boot.img`: `Algorithm: SHA256_RSA4096`, rollback index
  `1775347200`, partition `init_boot`, image size `8388608` bytes
- Probe `init_boot.img`: `Algorithm: NONE`, rollback index `1775347200`,
  partition `init_boot`, image size `8388608` bytes

## Phone Run Gate

No H006 phone run was started because the operator is unavailable/asleep and
the lane should avoid unattended device writes or recovery-sensitive boot
cycles. If run later, H006 may only use the existing reversible Lavender path:
flash active `init_boot`, temporarily boot the already-qualified common/GKI
`boot.img`, capture early `ro.bootimage.expose.*`, restore stock
`init_boot_b`, set active slot `b` if needed, and verify stock Android. No
powered hub, USB role forcing, payload, supplier bind, or metadata/rootfs write
is approved.

Positive signal: compared with H005, the retained markers should show whether
early `stali2c6`, `staltcpcb`, `stalrole`, `stalphb`, `staldwc3b`, `stalusbb`,
`stalpanelb`, or `stalcard0` advance when the stock I2C controller modules are
loaded in stage0.

Negative signal: no USB before evidence, no retained marker, unchanged H005
bind state, wrong serial/product, or stock restore failure.

## D6 Status

This host artifact closes no D6 gate. Lavender still lacks built-in display
text, physical keyboard input, an on-screen shell loop, rootfs write/readback,
reboot/power-cycle persistence, and non-operator reproduction.
