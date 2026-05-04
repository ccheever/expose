# 20260504T081552Z P-LAVENDER Stock Exynos Display/USB Inventory

Lane: `P-LAVENDER`
Attention: unattended read-only
Status: completed
Classification: stock Android display/USB/module inventory

## Purpose

Capture stock Pixel 10a display and USB facts after the qualification pass, so
the next P-LAVENDER capsule is based on `stallion`/Exynos evidence rather than
Pixel 10 Pro XL `mustang` assumptions.

No flashing, rebooting, fastboot command, or phone storage write was performed.
All ADB reads were serial-pinned to `5B281JEA315841`.

## Board And Locks

Temporary claims were taken for:

- `build-machine-adb-server`
- `build-machine-usb-p-lavender`

Matching filesystem locks were created on `build-machine` under
`~/.expose/d6-fleet/locks/` and released after the capture.

## Evidence

- Inventory bundle:
  `/home/ccheever/expose-build/firmware/pixel-10a/stock-readonly-inventory/20260504T081552Z-p-lavender-stock-modules-display-usb`
- Summary:
  `/home/ccheever/expose-build/firmware/pixel-10a/stock-readonly-inventory/20260504T081552Z-p-lavender-stock-modules-display-usb/summary.txt`
- Hash manifest:
  `/home/ccheever/expose-build/firmware/pixel-10a/stock-readonly-inventory/20260504T081552Z-p-lavender-stock-modules-display-usb/SHA256SUMS`

## Result

```text
adb_state=device
serial=5B281JEA315841
product=stallion
build_fingerprint=google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys
vendor_module_count=57
```

Relevant live stock modules include:

```text
exynos_drm
drm_display_helper
gs_drm_connector
gs_panel
panel_gs_staea
panel_boe_nt37290
panel_samsung_*
phy_exynos_mipi
phy_exynos_mipi_dsim
xhci_exynos
dwc3_exynos_usb
phy_exynos_usbdrd_eusb_super
xhci_goog_dma
tcpci_max77759
max77759_helper
google_tcpci_shim
bc_max77759
usb_psy
google_cpm
google_charger
google_bms
ufs_exynos_gs
```

Display facts:

- `/sys/class/drm` includes `card0`, `card0-DSI-1`, `card0-DP-1`,
  `card0-Writeback-1`, `card0-Writeback-2`, and `renderD128`.
- Built-in display is `1080x2424`.
- Stock display product is `staea-00C-00`.
- Stock refresh rates include `120`, `60`, `40`, `30`, `24`, and `20`.

USB facts:

- `dumpsys usb` shows port0 connected as UFP, power sink, data device.
- Role combinations include source/host and sink/device.
- `can_change_mode=true`.
- `can_change_power_role=false`.
- `can_change_data_role=false`.
- USB HAL version is `20`.

## Interpretation

Lavender's stock surface is Exynos/Mali-oriented. The next probe should name
`exynos_drm`, `gs_panel`, `panel_gs_staea`, Exynos MIPI, Exynos DWC3/xHCI, and
Pixel 10a TCPM/MAX77759 pieces directly. It should not reuse a `mustang`/BMEA
module list, and Green's reviewed negative MAX77759 force-path result should
not be treated as a Lavender-positive candidate.

## D6 Status

This was read-only stock inventory. It adds exact next-capsule inputs but does
not prove D6 display text, keyboard input, shell loop, rootfs write/readback,
reboot or power-cycle persistence, or non-operator reproduction.
