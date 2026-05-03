# 20260503T223738Z P-MUSTANG Stock-Role Durable 016

Lane: `P-MUSTANG`
Attention: attended
Status: negative, recovered

## Run

- Label: `pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z`
- Device: Pixel 10 Pro XL Porcelain, serial `58160DLCQ001ZL`
- Host: `build-machine`
- Initial state: stock Android, slot `_b`, `sys.boot_completed=1`
- Probe image: `/home/ccheever/expose-build/images/pixel-d4-card0-stockrole-durable-nohandoff-016/init_boot.img`
- Probe image sha256: `51d9af1a2548b669b1c4431db64aafee5b058c532e5f780f11210aec1e47cb9e`
- Common/GKI boot image sha256: `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`
- Stock restore image sha256: `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`

## Evidence

- Summary:
  `/home/ccheever/expose-build/images/pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z/pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z.summary.txt`
- Summary sha256:
  `65d0350c4a46f8c67d38052a4dd46f1df93c19e7b737051a48adf06c876ce7ec`
- Poll log sha256:
  `dbef1e92548419e6c9f057bd5fc763aca17b7fa88599c8ce42d36e97b3107b5b`
- Post-restore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T224820Z`
- Manual retained 016 bundle:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T224820Z/durable-016-manual`
- Manual retained 016 bundle index sha256:
  `cd63fbe4e3283df236d9cf1457106a9b62ee78f9a6570bb1dd37a3e2108ffd01`

## Result

The retained marker was
`version=1,label=pixel-d4-stockrole-durable-016,phase=done`. The payload reached
the Pixel display/KMS target successfully:
`target_option=typec-stock-role-display-first`, `result=ok`, and
`step=atomic_child`.

The powered hub was again visible electrically. Before attach,
`port0-partner/supports_usb_power_delivery` returned `open_errno=2`; after the
hub window it was `yes`. `tcpm` changed from offline to online, with
`tcpm_voltage=5000000` and `tcpm_current=3000000`.

The stock Type-C source/host trigger did not produce host mode. The post-hub
Type-C role files still read `host [device]` and `source [sink]`. The c450 and
eUSB role switches were `device`, and `desired_role` was `device`.
`c400000.dwc3` still exposed `gadget.0`/`udc` and no `xhci-hcd.*.auto` child.
`/sys/bus/usb/devices` and `/sys/class/hidraw` were empty, and input stayed at
the built-in baseline `event0/input0`. Descriptor probes for `1-1` returned
`open_errno=2`.

Recovery required one host-side nudge because Pixel returned to stock Android
instead of fastboot during the primary wait. It was serial-pinned into
bootloader with `adb reboot bootloader`, the runner restored stock
`init_boot_b`, and a final `fastboot reboot` returned it to stock Android with
`sys.boot_completed=1` and fingerprint
`google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`.

## Classification

This is a useful negative, not D4/D6 progress. It closes the unchanged
`typec-stock-role-display-first` path under a powered-hub/keyboard topology with
durable evidence. The next Pixel candidate needs a different host-role trigger,
a kernel/source-backed TCPC/VBUS/xHCI change, or a hardware switching route.
