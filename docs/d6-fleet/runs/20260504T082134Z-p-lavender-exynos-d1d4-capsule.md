# 20260504T082134Z P-LAVENDER Exynos D1/D4 Capsule

Lane: `P-LAVENDER`
Attention: blocked-prepared; no phone run authorized
Status: host-side capsule prepared
Classification: Pixel 10a display/USB next-gate planning

## Purpose

Prepare the first P-LAVENDER next-gate shape after the qualification pass. The
capsule is intentionally Pixel 10a-specific: it uses the stock
`stallion`/Exynos display and USB inventory instead of borrowing the
`mustang` Pixel 10 Pro XL module list or the now-reviewed-negative P-GREEN
MAX77759 force path.

This document does not authorize a phone command. It records the inputs that a
future reversible D1/D4 build must consume before the board may queue any
semi-attended or attended Lavender run.

## Host Module Inventory

The official `CP1A.260405.005` factory image was already staged on
`build-machine`. A host-only inventory extracted module lists and selected
module hashes from:

- `vendor_kernel_boot.img`
- `vendor_boot.img` 16K vendor ramdisk
- `vendor_dlkm.img`
- `system_dlkm.img`

Inventory path:

```text
/home/ccheever/expose-build/firmware/pixel-10a/stallion-cp1a-module-inventory/20260504T082134Z-p-lavender-exynos-display-usb-module-inventory
```

Summary:

```text
lane=P-LAVENDER
serial=5B281JEA315841
product=stallion
source_factory=CP1A.260405.005
phone_commands=none
vendor_kernel_boot_module_count=218
vendor_boot_16k_module_count=317
selected_module_entries=52
selected_module_hashes=52
selected_dep_files=8
```

Factory image hashes:

```text
boot.img=1ceccc8279e2c35e470eaffeecf98f77e8c5f6a08d9eaf31a008a473d4406b2e
init_boot.img=2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea
vendor_boot.img=606f2688e91d4ae1060c2153edd8143c8317d29f4ce091d0c9ebbaf64bb66620
vendor_kernel_boot.img=0b9ec91dfaf85a4ccdf2e6a8c6544e354f93a212e9a13b1095ea291c9803b7a9
vendor_dlkm.img=52d8d62160c14290df7e4f4f111e3ada20c7b5a56f7c33b44b9fd501c0a59097
system_dlkm.img=b53beb93eea11a756c59f08517fea9742268886d7473d11cb868e7875827786c
```

Selected module hash manifest:

```text
/home/ccheever/expose-build/firmware/pixel-10a/stallion-cp1a-module-inventory/20260504T082134Z-p-lavender-exynos-display-usb-module-inventory/selected-module-sha256.txt
```

The selected module set includes:

```text
drm_display_helper.ko
exynos-drm.ko
exynos-drm-audio.ko
gs-drm-connector.ko
gs-panel.ko
panel-common.ko
panel-gs-staea.ko
panel-boe-nt37290.ko
panel-samsung-drv.ko
phy-exynos-mipi.ko
phy-exynos-mipi-dsim.ko
xhci-exynos.ko
dwc3-exynos-usb.ko
phy-exynos-usbdrd-eusb-super.ko
xhci-goog-dma.ko
tcpci_max77759.ko
max77759_helper.ko
max77759-charger.ko
bc_max77759.ko
google_tcpci_shim.ko
google-cpm.ko
google-charger.ko
google-bms.ko
usb_psy.ko
aoc_usb_driver.ko
eusb_repeater.ko
```

## Capsule Preconditions

A future phone run must stop unless all of these are true:

- Board claims exist for `build-machine-adb-server`,
  `build-machine-fastboot`, and `build-machine-usb-p-lavender`; if keyboard
  observation is part of the run, the board must also claim `operator` and
  `powered-hub-keyboard`.
- Matching filesystem locks exist on `build-machine`.
- Every command is serial-pinned to `5B281JEA315841`.
- Fastboot product, when used, is `stallion`.
- The latest accepted restore proof remains
  `docs/d6-fleet/runs/20260504T004408Z-p-lavender-stock-restore-proof.md`.
- Post-restore recapture and qualification smoke remain accepted as
  `PASS_STOCK_AND_BOOTLOADER_RECAPTURED` and `PASS_QUALIFICATION_SMOKE`.
- The build consumes the exact `stallion` image and module hashes from this
  capsule or a newer successor capsule.
- The run is reversible and restores stock `init_boot_b` before completion.

## Candidate Shape

The next build should be a reversible no-handoff D1/D4 diagnostic, not a
metadata-rootfs write. It should:

- preserve the already reviewed source-built common/GKI boot candidate unless
  a new candidate is documented with hashes;
- use a Pixel 10a `init_boot` wrapper derived from stock
  `CP1A.260405.005`;
- stage only the selected Exynos display/USB module closure needed for
  observation;
- capture early and late `/proc/modules`, `/sys/class/drm`,
  `/sys/class/typec`, `/sys/class/usb_role`, `/sys/class/udc`,
  `/sys/bus/usb/devices`, `/sys/class/hidraw`, `/sys/class/input`,
  `dmesg`, and wrapper progress;
- treat visible `EXPOSE` text on `card0-DSI-1` as a D1/D3 proof signal;
- treat downstream hub, HID, and input enumeration as D4 proof signals;
- restore stock `init_boot_b` and return to stock Android.

## Explicit Non-Goals

- No metadata write.
- No userdata or super write.
- No destructive Pixel storage claim.
- No `mustang`/BMEA display assumptions.
- No P-GREEN MAX77759 replay unless a newer source review names a different
  Pixel 10a-specific variable and proof signal.

## Current Blocker

The host inventory and capsule are prepared, but no phone run is queued. The
next useful unattended task is to convert this capsule into a reviewed
Pixel 10a build artifact that proves its embedded module list, selected module
hashes, stock restore hash, stop conditions, and evidence collectors before
any board claim asks the operator to touch Lavender.
