# 20260504T014100Z P-GREEN MAX77759 Handoff Wrapper

Lane: `P-GREEN`
Attention: unattended preparation / attended execution
Status: ready, build-machine dry-run blocked by missing qualification PASS
Classification: script added; no phone write in verification

## Purpose

Package the future P-GREEN MAX77759 USB data-switch handoff behind explicit
gates so the risky run cannot start from stale host state.

The wrapper refuses to run unless:

- the latest or specified P-GREEN qualification-chain summary reports
  `result=PASS_QUALIFICATION_SMOKE`;
- the Green MAX77759 `init_boot.img`, paired `boot.img`, and stock
  `init_boot.img` hashes match the handoff capsule; and
- `--execute --attended-hub-ack` is passed during an operator-present powered
  hub/keyboard window.

## Script

Path:

```text
scripts/run-p-green-max77759-handoff.sh
```

Execution still requires board claims for:

```text
operator
build-machine-adb-server
build-machine-fastboot
build-machine-usb-p-green
powered-hub-keyboard
```

## Verification

Syntax check:

```sh
bash -n scripts/run-p-green-max77759-handoff.sh
```

Build-machine snapshot refresh:

```text
snapshot=/home/ccheever/projects/expose-p-green-main-20260504T014200Z
link=/home/ccheever/projects/expose-p-green-main
```

Verified dry-run while Green has no passing qualification smoke:

```text
run=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-max77759-handoff-runs/20260504T014237Z
result=BLOCKED_GATES_INCOMPLETE
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
gate_gap_count=1
probe_init_boot_status=pass
probe_boot_status=pass
stock_init_boot_status=pass
```

## Operator Command

After post-restore recapture and qualification smoke pass, and with the
operator ready to move Green to the powered hub/keyboard:

```sh
cd /home/ccheever/projects/expose-p-green-main

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
./scripts/run-p-green-max77759-handoff.sh --execute --attended-hub-ack
```

The operator move remains mandatory during the payload switch window.

## Result

Ready as a guarded wrapper only. It does not unblock the phone run while Green
is MTP-only or while the qualification-chain result is not
`PASS_QUALIFICATION_SMOKE`.
