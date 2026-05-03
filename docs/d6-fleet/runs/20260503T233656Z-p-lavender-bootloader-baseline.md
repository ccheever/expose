# 20260503T233656Z P-LAVENDER Bootloader Baseline

Lane: `P-LAVENDER`
Attention: semi-attended
Status: queued; blocked while operator is away

## Capsule

- `lane_id`: `P-LAVENDER`
- `label`: `p-lavender-bootloader-baseline-001`
- `device`: Pixel 10a Lavender, serial `5B281JEA315841`, stock Android product `stallion`
- `host`: `build-machine`
- `topology`: existing build-machine USB connection; no hub, keyboard, cable movement, or screen observation planned
- `artifact`: none; stock Android to bootloader state capture only
- `writes`: none
- `timeout`: 10 minutes, with stop if fastboot does not appear within 60 seconds of reboot request
- `restore`: no flashing in this run; expected recovery is `fastboot -s 5B281JEA315841 reboot` back to stock Android
- `board_claims`: `build-machine-adb-server`, `build-machine-fastboot`, `build-machine-usb-p-lavender`
- `cross_lane_dependency`: P-GREEN/P-MUSTANG Pixel recovery behavior is only a hypothesis; this run captures Lavender's own bootloader facts
- `serial_pinning`: `adb -s 5B281JEA315841 ...`; `fastboot -s 5B281JEA315841 ...`
- `stop_conditions`: board/lock conflict, ADB serial absent, product not `stallion`, fastboot serial mismatch, userspace fastboot unexpectedly reached, no fastboot within timeout, or failure to return to stock Android
- `post_run_board_update`: update `docs/d6-fleet/lanes/p-lavender.md`, LLP 0135, and this run file with result; release all claims/locks

## Planned Commands

This run is intentionally not authorized while the operator is away unless the
operator explicitly accepts a semi-attended bootloader cycle for Lavender.

```sh
ssh build-machine
export ANDROID_SERIAL=5B281JEA315841
adb -s "$ANDROID_SERIAL" get-state
adb -s "$ANDROID_SERIAL" shell getprop ro.product.device
adb -s "$ANDROID_SERIAL" reboot bootloader

export FASTBOOT_SERIAL=5B281JEA315841
fastboot -s "$FASTBOOT_SERIAL" devices
fastboot -s "$FASTBOOT_SERIAL" getvar product
fastboot -s "$FASTBOOT_SERIAL" getvar serialno
fastboot -s "$FASTBOOT_SERIAL" getvar all
fastboot -s "$FASTBOOT_SERIAL" reboot
```

Expected evidence path:

```text
/home/ccheever/expose-build/firmware/pixel-10a/bootloader-state/<timestamp>-p-lavender-bootloader-baseline/
```

## Proof

- Fastboot reports serial `5B281JEA315841` and product `stallion`.
- `getvar all` records current slot, lock state, secure state, bootloader/baseband versions, userspace-fastboot state, and partition sizes.
- The phone returns to stock Android and reports `sys.boot_completed=1` with the same stock fingerprint captured in `p-lavender-stock-admission-001`.

## Disproof

- Any serial/product mismatch, no fastboot appearance, unexpected userspace fastboot, failure to return to Android, or operator-required recovery action.

## Result

Pending.
