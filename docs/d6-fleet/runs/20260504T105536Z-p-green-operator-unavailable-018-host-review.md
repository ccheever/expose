# P-GREEN Operator-Unavailable 018 Host Review

Time: 2026-05-04T10:55:36Z
Lane: P-GREEN
Attention: host-only review
Classification: no phone command, no `adb`, no `fastboot`, no `say`

## Context

The operator went offline for sleep and explicitly said they cannot observe a
screen, swap cables, press buttons, or perform other physical actions until
they return. That makes P-GREEN 018 ineligible to run now: the wrapper and
capsule intentionally require an attended move from the build-machine direct
USB cable to the powered keyboard hub after `fastboot boot`, plus a later move
back for restore/recovery.

No P-GREEN phone command was run from this note. The shared board still shows
other active operator/hub work, so P-GREEN remains queued behind LLP 0134
resource and priority discipline.

## Host-Only Finding

The next useful P-GREEN phone run remains
`p-green-pixel-usb-module-bind-audit-018-readonly`, not the destructive D6
metadata-rootfs shell wrapper.

The current 018 image is already using the stock-order GCPM/charger module
closure that older static notes identified as missing from the earlier Pixel
stage0 USB list. The embedded module list includes the PMIC/SPMI, charger,
`google-bms`, `google-charger`, `google-cpm`, TCPCI/MAX77759, role-switch, PHY,
DWC3, xHCI-sideband, and `aoc_usb_driver` pieces needed for the audit to answer
whether the `gcpm`/TCPC bind chain is present in the Expose boot.

Therefore the useful 018 review question is not "should we add
google-charger"; it is:

- whether `gcpm`, `usb`, and `tcpm-source-psy-spmi-max77759tcpc` power-supply
  entries appear;
- whether the MAX77759 TCPC driver, regmap metadata, and TCPM debugfs log are
  present;
- whether the TCPM log records mux/role/orientation transitions or an explicit
  `usb_comm capable` false/true state;
- whether the DWC3/xHCI/root-hub state is fully present but still stops before
  downstream hub/HID/input.

If 018 shows a missing `gcpm`, missing TCPC regmap, missing TCPM debugfs log, or
deferred-probe chain, the next Pixel variable should target that missing bind
point. If 018 shows the full chain present with the same no-downstream/no-HID
split, the next variable should move past PMIC/charger presence and focus on
DWC3 DRD role-switch state, `desired_role`, DisplayPort altmode deferral, or a
supplier/waiting-for-supplier issue.

## Current Gate

Do not run P-GREEN 018 unattended while the operator is asleep. The safe next
P-GREEN actions are host-only review, board monitoring, and artifact/script
checks. Execution still requires fresh P-GREEN board rows and build-machine
locks for:

```text
operator
build-machine-adb-server
build-machine-fastboot
build-machine-usb-p-green
powered-hub-keyboard
pixel-destructive-write
```

The local attended launcher remains the preferred way to run it once the
operator returns:

```text
./scripts/run-p-green-module-bind-audit-018-attended-local.sh --execute
```
