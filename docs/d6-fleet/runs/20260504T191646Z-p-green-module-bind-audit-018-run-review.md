# P-GREEN Module/Bind Audit 018 Run Review

Time: 2026-05-04T19:28:30Z
Lane: P-GREEN
Attention: semi-attended
Classification: negative D4/D6 result; bind audit classified

## Summary

P-GREEN ran `p-green-pixel-usb-module-bind-audit-018-readonly` under current
board and build-machine lock claims. The runner flashed the temporary active
slot `init_boot_b`, booted the paired probe boot image, retained the 018
module/bind evidence, restored stock `init_boot_b`, and returned Green to stock
Android.

Operator observation was only the colored Google `G` logo. No Expose text was
observed, and keyboard LED changes were not observed. After Green was moved
back to the build-machine cable it was still on the `G` logo, so I asked for
manual recovery by holding Power+Volume Down. The runner then caught Green in
fastboot at poll second 233, restored stock `init_boot_b`, rebooted, and
captured postrestore Android evidence.

The retained evidence is not D4/D6 proof: no downstream USB device, no HID, no
external input, no real `usb_comm=true`, and no visible shell. It is a useful
negative: the stock-order closure produced `main-charger`, the MAX77759 TCPCI
bind, Type-C host/source state, xHCI/root-hub evidence, and the TCPC regmap
name, but no `gcpm` power-supply node and no TCPM debug log content.

## Evidence

- Local launcher summary:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-attended-local/20260504T191645Z/summary.txt`
- Wrapper summary:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T191646Z/summary.txt`
- Inner run summary:
  `/home/ccheever/expose-build/images/p-green-module-bind-audit-018-readonly-run-20260504T191646Z.summary.txt`
- Module-bind log:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T191646Z/module-bind-audit-018.log`
- Poll log:
  `/home/ccheever/expose-build/images/p-green-module-bind-audit-018-readonly-run-20260504T191646Z.poll.txt`
- Postrestore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T192124Z`
- Review output:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T191646Z/review.txt`

## Run Facts

```text
probe_init_boot_sha256=2cbc3573bb05594d8c0fc1dd4b1ad52c10478d5271830d0c919f470800a010a4
probe_boot_sha256=2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749
stock_init_boot_sha256=65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7
preflight_adb_state=device
preflight_product=mustang
active_slot=b
init_boot_partition=init_boot_b
fastboot_boot_probe_done=1
no_handoff_fastboot_return=1
fastboot_return_product=mustang
restore_stock_init_boot_begin=1
postrestore_adb_state=device
postrestore_boot_completed=1
postrestore_build_fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
postrestore_durable_stage0_marker_compact=version=1,label=pixel-d4-module-bind-audit-018,phase=done|
result=done
```

The poll log records the manual recovery return:

```text
probe-fastboot-return seconds=233 utc=20260504T192040Z
63180DLCQ000AN Realtek USB2.0 Finger Print Bridge
```

## Review Output

The reviewer needed two corrections before classification:

- `summary_value_from()` now uses the last matching summary key, because the
  wrapper summary records both a running and final `result=`.
- The classifier no longer counts the kernel command-line
  `tcpci_maxim.force_usb_comm_capable=1` as a runtime `usb_comm=true`, and no
  longer counts generic HID driver registration as external HID/input proof.
  The five absent broad inventory dumps are now soft omissions because the
  targeted retained files needed for classification are present.

```text
gcpm_present=no
tcpm_present=yes
max77759_bind_present=yes
typec_present=yes
xhci_present=yes
downstream=no
hid=no
input=no
tcpm_debug_log_present=no
tcpm_debug_usb_comm_true=no
usb_comm_true=no
tcpc_regmap_present=yes
tcpc_regmap_range_0_95=no
deferred_probe_listed=yes
dp_altmode_active=yes
verdict=BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN
pass_count=75
gap_count=0
result=PASS_018_BIND_AUDIT_CLASSIFIED
```

Key retained values:

```text
power-supply-t8: dc main-charger max77779fg tcpm-source-psy-spmi-max77759tcpc usb vimon
gcpm-online-t8: /sys/class/power_supply/gcpm/online open_errno=2
usb-online-t8: 0
tcpm-online-t8: 0
typec-data-t8: [host] device
typec-power-t8: [source] sink
typec-orientation-t8: reverse
role-c450-t8: none
role-tcpc-t8: /sys/class/usb_role/max77759tcpc-spmi@4-role-switch/role open_errno=2
debug-regmap-t8: spmi-max77759tcpc
regmap-spmi-tcpc-name-t8: max77759tcpc-spmi
usb-devices-t8/t28: empty
hidraw-t8/t28: empty
input-t8/t28: event0/input0 only
mode1-active-t8: yes
dp-enabled-t8: N
```

## Next

Do not repeat this exact 018 run or the MAX77759 force-path handoff. P-GREEN's
next useful work is host/source review of why the stock-order Pixel closure
registers `main-charger` and `tcpm-source-psy-spmi-max77759tcpc` but no `gcpm`
power supply, no TCPM debug log content, and no downstream/HID path. Destructive
Pixel metadata/rootfs work remains blocked until keyboard proof, target
sign-off, destructive-write claims, pre-write snapshots, and recovery evidence
exist.
