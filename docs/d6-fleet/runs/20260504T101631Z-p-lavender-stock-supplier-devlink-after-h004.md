# 20260504T101631Z P-LAVENDER Stock Supplier/Devlink Capture After H004

Lane: `P-LAVENDER`
Attention: unattended read-only
Status: completed
Classification: stock Android supplier/devlink inventory

## Purpose

Capture stock Pixel 10a supplier and devlink facts after the negative H004 run,
so the next Lavender artifact targets the real `stallion` dependency chain
instead of adding broad modules or inheriting Pixel 10 Pro XL supplier paths.

No flashing, rebooting, fastboot command, role write, driver bind, hub move, or
phone storage write was performed. All ADB reads were serial-pinned to
`5B281JEA315841`.

## Board And Locks

Temporary read-only claims were taken for:

- `build-machine-adb-server`
- `build-machine-usb-p-lavender`

Matching filesystem locks were created on `build-machine` under
`~/.expose/d6-fleet/locks/` and released after this note and the board update.

## Evidence

- Inventory bundle:
  `/home/ccheever/expose-build/firmware/pixel-10a/stock-readonly-inventory/20260504T101631Z-p-lavender-stock-supplier-devlink-after-h004`
- Hash manifest:
  `/home/ccheever/expose-build/firmware/pixel-10a/stock-readonly-inventory/20260504T101631Z-p-lavender-stock-supplier-devlink-after-h004/SHA256SUMS`

Bundle hashes:

```text
b6e4a50eee9dab994b5f85a28e978f41e4f9488a7f245fef58c827b71fe8dc18  basic.txt
889191d3bb52f716feb78d53c2d5b2cefae39677e938dbcb7aac00bc47ac0492  device-links-search.txt
3a99ece44c492e7b7660376ab29a1d303246ea43427b07df6fe9131d5aead8c3  getprop.txt
5a46a08f777067f884126a080a0f1bef4cf0fbc3c0670963985475fd86db3aae  platform-key-devices.txt
e326b8b2c6a7e8b05442c87e1875bc512f7b6e07213156e10b5ef90ce9b458c2  proc-modules.txt
d5c2b946c02ca7f9e9dd20de9faab631687fddc845b4b980c99b793f4297865e  spmi-devices.txt
6de67165c4f6fbd226910c1359c5698284b36fbeb47bfce2b22519b417cb9d4c  sys-class-devlink.txt
59f59bd6a6adedb0adc563b1e9c86ddcaf04e027ed6dbc98b7f7ca8a4bcf344d  sys-class-drm.txt
498b7672e7af06fad78c591d5b995b1528820cfaca5a7c1b1528ed7f1d0c99a8  sys-class-power-supply.txt
6ab52e50c1cf7af9fc67c80938bdaeaf356740c7b77aa5da282e2b86de2fecea  sys-class-typec.txt
0f4e2cabd936195c47fc7da67a623be71bcaae04c3464d83fc0b56776973aa10  sys-class-usb-role.txt
```

## Result

Stock Android remained healthy:

```text
adb_state=device
sys.boot_completed=1
ro.bootimage.build.id=CP1A.260405.005
slot_suffix=_b
fingerprint=google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys
```

The stock TCPC/USB supplier chain is I2C-based:

- `/sys/class/typec/port0` points to
  `/sys/devices/platform/108d0000.hsi2c/i2c-6/6-0025/typec/port0`.
- `/sys/class/usb_role/max77759tcpc@25-role-switch` points to
  `/sys/devices/platform/108d0000.hsi2c/i2c-6/6-0025/usb_role/max77759tcpc@25-role-switch`.
- `/sys/bus/i2c/drivers/max77759tcpc` exists; the device-tree path includes
  `/sys/firmware/devicetree/base/hsi2c@108D0000/max77759tcpc@25`.
- `/sys/class/devlink/i2c:i2c-max77759tcpc--usb_role:max77759tcpc@25-role-switch`
  links the TCPC driver to the USB role-switch consumer.
- Stock SPMI devices are baseband PMIC paths only; this capture found no
  `max77759tcpc` SPMI node.

The H003/H001 deferred sample maps to the same chain:

```text
/sys/bus/platform/devices/11100000.phy
driver=/sys/bus/platform/drivers/phy_exynos_usbdrd
supplier:i2c:6-0025 -> /sys/devices/virtual/devlink/i2c:6-0025--platform:11100000.phy
supplier:platform:15462a80.pd-hsi0 -> /sys/devices/virtual/devlink/platform:15462a80.pd-hsi0--platform:11100000.phy
consumer:platform:11210000.dwc3 -> /sys/devices/virtual/devlink/platform:11100000.phy--platform:11210000.dwc3
consumer:platform:11210000.usb -> /sys/devices/virtual/devlink/platform:11100000.phy--platform:11210000.usb
```

Stock DRM/display is fully present:

- `/sys/class/drm/card0` points to `/sys/devices/platform/exynos-drm/drm/card0`.
- Stock connectors include `card0-DSI-1`, `card0-DP-1`,
  `card0-Writeback-1`, `card0-Writeback-2`, and `renderD128`.
- `19440000.drmdsim` is bound to `exynos-dsim`.
- `19470000.drmdecon` and `19471000.drmdecon` are bound to `exynos-decon`.
- `exynos-drm` and `gs-drm-connector` are bound platform devices.
- The live MIPI-DSI panel path includes
  `/sys/bus/mipi-dsi/drivers/panel-gs-staea/19440000.drmdsim.0`.
- `ro.boot.primary_panel_drv=panel-google-staea.3580a040`.

## Interpretation

H004 made the failure worse by adding a broad stock-order PMIC/panel/display
module list, so the next H005 artifact should not widen the module set again.
The useful next discriminator is narrower: keep H003's evidence-retaining
module closure and add read-only `stallion` diagnostics for the I2C/devlink
TCPC supplier and Exynos DRM chain.

In particular, H005 should answer whether early stage0 has:

- `108d0000.hsi2c`, `i2c-6`, `6-0025`, and `max77759tcpc@25`;
- `i2c:6-0025--platform:11100000.phy` and related devlink class entries;
- bound `11100000.phy`, `11210000.dwc3`, and `11210000.usb`;
- bound `19440000.drmdsim`, `19470000.drmdecon`, `exynos-drm`,
  `gs-drm-connector`, and `panel-gs-staea`.

## D6 Status

This capture closes no D6 gate. Lavender still lacks built-in display text,
physical keyboard input, an on-screen shell loop, rootfs write/readback,
reboot/power-cycle persistence, and non-operator reproduction.
