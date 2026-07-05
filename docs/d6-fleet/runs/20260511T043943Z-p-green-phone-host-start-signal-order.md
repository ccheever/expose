# 20260511T043943Z P-GREEN Phone-Host Start Signal Order

Lane: `P-GREEN`
Status: wrapper timing fix verified by read-only preflight; no capture run

## Purpose

Align the D6-relevant stock Android phone-host wrapper with the Diagnostic A
wrapper so the operator sees `capture_window=START` only after the Cynthion
capture process has been launched.

This matters because Diagnostic B asks the operator to move P-GREEN from the
direct build-machine cable to Cynthion TARGET C exactly at `capture_window=START`.
Printing that signal before capture startup risks missing the attach edge.

## Change

`scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh` now:

1. starts the headless Cynthion capture in the background,
2. waits one second,
3. prints `capture_window=START`.

Diagnostic A already used this ordering.

## Verification

```sh
bash -n scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh \
  scripts/run-p-green-cynthion-adb-inline-attended.sh \
  scripts/check-p-green-cynthion-readiness.sh \
  scripts/print-p-green-cynthion-operator-handoff.sh

./scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh --check-ready
```

Read-only preflight result:

```text
run_name=20260511T043943Z-p-green-stock-android-phone-side-dell-keyboard-attach
p_green_stock_android_cynthion_attach_preflight=pass
p_green_stock_android_cynthion_attach_ready=yes
pre_usb_move_identity=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
```

## Consequence

No D6 gate closed. The next Diagnostic B execute has a cleaner timing contract:
when `capture_window=START` appears, the operator can treat it as the point to
move the P-GREEN direct cable to Cynthion TARGET C.
