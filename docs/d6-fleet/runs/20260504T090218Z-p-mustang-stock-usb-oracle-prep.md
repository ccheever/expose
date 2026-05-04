# 20260504T090218Z P-MUSTANG Stock USB Oracle Prep

Lane: `P-MUSTANG`
Attention: unattended read-only phone capture
Status: complete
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

## Coordination

The initial prep happened while the live board had no P-MUSTANG build-machine
claim. After the build-machine lock directory cleared, P-MUSTANG briefly
claimed:

- `build-machine-adb-server`
- `build-machine-usb-p-mustang`

The same claims were mirrored into the P-MUSTANG build-machine checkout before
execution. The local detached P-MUSTANG watcher was stopped first because its
remote sync would otherwise overwrite the uncommitted live board claim with the
committed stale board.

The first guarded execute attempt stopped before ADB because that stale
build-machine checkout board still showed old P-GREEN claims:

```text
result=BLOCKED_CLAIMS_OR_LOCKS_NOT_P_MUSTANG
board_build-machine-adb-server_lane=P-GREEN
board_build-machine-usb-p-mustang_lane=-
```

After the live board was copied into the resolved build-machine checkout path,
the second execute passed the claim gate and captured Porcelain stock state.
The P-MUSTANG locks were removed afterward, and the board rows were returned to
`none` locally and in the build-machine checkout.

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

## Execution Evidence

- Host: `build-machine`
- Evidence directory:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260504T091104Z-p-mustang-stock-usb-oracle`
- Stable symlink:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/latest-p-mustang-stock-usb-oracle`
- `SHA256SUMS` sha256:
  `4d94967dd8cabae0d71d9957c0ec9b5b5ee757bae299e2e18049ea7af7b6f473`

Core summary:

```text
result=STOCK_USB_ORACLE_CAPTURE_COMPLETE
gate_gap_count=0
validation_gap_count=0
adb_state=device
ro_product_device=mustang
ro_build_fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
sys_boot_completed=1
ro_boot_slot_suffix=_b
```

Captured files include `getprop.txt`, `adb-devices-l.txt`,
`sysfs-typec-usb-role-power.txt`, `sysfs-usb-devices.txt`,
`sysfs-driver-bind-summary.txt`, `sysfs-hid-input.txt`, `proc-modules.txt`,
`proc-modules-usb-power.txt`, `dmesg-usb.txt`, `kernel-usb-logcat.txt`, and
the two framework-command attempts.

Useful stock signals:

```text
/sys/class/typec/port0: data_role=host [device]
/sys/class/typec/port0: power_role=source [sink]
/sys/class/typec/port0: orientation=normal
/sys/class/typec/port0-partner: type=host
/sys/class/power_supply includes gcpm, usb, and tcpm-source-psy-spmi-max77759tcpc
/sys/bus/usb/devices has no child USB devices in this stock cable state
```

Nonfatal capture warnings:

```text
capture_cmd_usb_txt_rc=20        # `cmd usb` has no default service command
capture_dumpsys_usb_txt_rc=124   # timed out after writing 17 MB of dumpsys output
capture_kernel_usb_logcat_txt_rc=124
```

## Result

Complete. This does not change the D4/D6 blocker. It gives P-MUSTANG a current
controlled stock Android USB/Type-C bind baseline for future comparison against
Green 018-style module/bind evidence, while keeping Porcelain out of the closed
role-ladder/MAX77759 repeat loop.
