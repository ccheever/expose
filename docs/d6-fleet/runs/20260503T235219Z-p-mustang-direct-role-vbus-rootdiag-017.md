# 20260503T235219Z P-MUSTANG Direct-Role VBUS Rootdiag 017

Lane: `P-MUSTANG`
Attention: attended
Status: split, recovered
Capsule: `docs/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait-capsule.yaml`

## Run

- Label: `pixel-d4-direct-role-vbus-rootdiag-017-attended-wait-run-20260503T235219Z`
- Device: Pixel 10 Pro XL Porcelain, serial `58160DLCQ001ZL`
- Host: `build-machine`
- Required operator action: move Porcelain from the build-machine USB cable to the powered hub/keyboard during the 60-second switch window, observe display/keyboard response, then return it for recovery or use Power+Volume Down if needed.
- Claimed resources: `operator`, `build-machine-adb-server`, `build-machine-fastboot`, `build-machine-usb-p-mustang`, `powered-hub-keyboard`
- Probe image: `/home/ccheever/expose-build/images/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait/init_boot.img`
- Probe image sha256: `33196a28b57941c008741551d1f77c8f82923988cba9f2d5a7d82f275b8e3558`
- Common/GKI boot image sha256: `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`
- Stock restore image sha256: `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`

## Operator Timeline

- `2026-05-03T23:52:19Z`: board resources claimed for the attended run.
- `2026-05-03T23:54:46Z`: runner started; preflight saw stock Android, slot `_b`, `sys.boot_completed=1`.
- `2026-05-03T23:56Z`: `adb reboot bootloader` did not expose fastboot promptly; operator used Power+Volume Down while the phone stayed on the build-machine cable. The runner then saw bootloader fastboot, flashed probe `init_boot_b`, and issued `fastboot boot`.
- `2026-05-03T23:57:45Z`: operator was told to move Porcelain to the powered hub/keyboard.
- `2026-05-04T00:01:56Z`: operator was told to move Porcelain back to the build-machine cable.
- `2026-05-04T00:03Z`: runner still had no transport; operator used Power+Volume Down again, saw bootloader, and the runner restored stock `init_boot_b`.
- `2026-05-04T00:05:14Z`: post-restore evidence capture started from stock Android.

## Evidence

- Runner summary:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait-run-20260503T235219Z/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait-run-20260503T235219Z.summary.txt`
- Runner summary sha256:
  `f6bbb6bb94ea2c4ab20cd945455f69b27149ba75565eb9b7fd7ff74a3f5dbc58`
- Poll log sha256:
  `f3bb06146c03b0f8cec7baa3c3af958e1781bbff7b44caf40b340caa254c2925`
- Post-restore evidence bundle:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z`
- Evidence summary sha256:
  `3f97207b8b26db2d69e3ab71dca39b2fec670a356af08cc0ac107adceccc81cf`
- Manual retained 017 aconfig bundle:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z/aconfig`
- Aconfig SHA256SUMS sha256:
  `b951a4bfb373adb6c1124f96bc539f593bf8a237a45c4ab9ddf5c78e9a0b6672`
- Analyzer output:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z/analysis-pixel-017.txt`
- Analyzer output sha256:
  `b96ec6cea3ded0082ddfa3c48870be5ca69a9583857b331ac8af901f7af1e957`

## Result

The retained marker completed and 69 run-specific
`expose-pixel-d4-017-*.txt` files were manually pulled from
`/metadata/aconfig` after the stock restore. The default collector retained the
marker but did not copy the glob, so the manual aconfig bundle is load-bearing
for this run.

The direct-role write path still works. Pre-role `c450` and `desired_role` were
`device`; by t+60 both were `host`. Type-C orientation was `normal`, but the
Type-C current roles stayed `host [device]` and `source [sink]`, so TCPM still
considered the partner device/sink even while the direct Google role switch had
moved DWC3 into host mode.

DWC3/xHCI host creation also worked. `c400000.dwc3` had `xhci-hcd.3.auto`,
kernel logs registered USB bus 1 and USB bus 2, `/sys/bus/usb/devices` showed
`usb1`, `usb2`, `1-0:1.0`, and `2-0:1.0`, and both root hubs were authorized.

The missing step is still downstream USB connect. There was no `1-1` or `2-1`
descriptor, no HID or hidraw device, and input remained at the built-in
`event0`/`input0` baseline. The kmsg USB capture did not contain a positive
`usb_comm capable true` transition.

Recovery succeeded. The runner restored stock `init_boot_b`, rebooted, and
captured stock Android with `sys.boot_completed=1`, active slot `_b`, and
fingerprint
`google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`.

## Classification

`SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW`

This is not D4/D6 progress, but it sharply names the Pixel USB split. Do not
repeat more P-MUSTANG userspace role ladders. The next risky variable should
move to P-GREEN after admission, unlock/restore proof, and qualification:
source-backed MAX77759 USB data-switch enablement through the TCPCI driver path,
with the same retained evidence shape as 017.
