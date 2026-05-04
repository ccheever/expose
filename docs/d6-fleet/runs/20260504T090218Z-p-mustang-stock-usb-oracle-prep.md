# 20260504T090218Z P-MUSTANG Stock USB Oracle Prep

Lane: `P-MUSTANG`
Attention: unattended prep / read-only execution when claimed
Status: prepared; execution blocked until claims and locks align
Classification: stock Android USB/Type-C bind oracle

## Purpose

Answer the current Porcelain question without reopening a closed Pixel phone
probe. P-MUSTANG is blocked for D4/D6 because Porcelain 017 and Green's
reviewed MAX77759 handoff both reached host/root-hub-style evidence but never
showed downstream hub enumeration, HID/input, or positive `usb_comm=true`.

The useful remaining role for Porcelain is a controlled stock Android oracle:
when P-MUSTANG owns the build-machine ADB and per-device USB claims, capture
Porcelain's normal Android Type-C, USB role, power, module, driver bind,
HID/input, and relevant kernel/log state. That gives future Green 018-style
module/bind evidence a stock baseline to compare against, without flashing,
booting Expose, writing roles, or moving cables.

## Artifact

- Script: `scripts/capture-p-mustang-stock-usb-oracle.sh`
- Output root:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state`
- Stable symlink after any run:
  `latest-p-mustang-stock-usb-oracle`
- Serial: `58160DLCQ001ZL`
- Expected product: `mustang`
- Expected fingerprint:
  `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`

The script defaults to dry-run. `--execute` requires both:

- board claims `build-machine-adb-server` and `build-machine-usb-p-mustang`
  assigned to `P-MUSTANG`; and
- shared lock owners for the same resources with `lane=P-MUSTANG`.

It checks those gates before requiring or running `adb`.

## Current Coordination State

The live board had no P-MUSTANG build-machine claim, and the latest
build-machine lock read showed active P-LAVENDER owners for shared
build-machine resources during the Lavender Exynos D1/D4 run. Therefore the
prepared oracle must not execute yet.

Local dry-run verification stopped before ADB:

```text
result=DRY_RUN_BLOCKED_CLAIMS_OR_LOCKS
gate_gap_count=4
board_build-machine-adb-server_lane=-
board_build-machine-usb-p-mustang_lane=-
lock_build-machine-adb-server_lane=missing
lock_build-machine-usb-p-mustang_lane=missing
```

Local guarded `--execute` also stopped before ADB with exit `2` for the same
reason.

## Verification

```sh
bash -n scripts/capture-p-mustang-stock-usb-oracle.sh
scripts/capture-p-mustang-stock-usb-oracle.sh --help
scripts/capture-p-mustang-stock-usb-oracle.sh
scripts/capture-p-mustang-stock-usb-oracle.sh --execute
```

Synthetic board/lock alignment also returned:

```text
result=DRY_RUN_READY_FOR_EXECUTE
gate_gap_count=0
```

The dry-run summary was written locally at:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260504T090405Z-p-mustang-stock-usb-oracle/summary.txt
```

No Porcelain phone command was run during this prep.

## Result

Prepared, not executed. This does not change the D4/D6 blocker. It gives the
P-MUSTANG lane a useful controlled-evidence task for the next free build-machine
ADB window, and keeps Porcelain out of the closed role-ladder/MAX77759 repeat
loop.
