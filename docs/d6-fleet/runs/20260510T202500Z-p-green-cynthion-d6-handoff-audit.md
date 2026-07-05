# 20260510T202500Z P-GREEN Cynthion D6 Handoff Audit

Lane: `P-GREEN`
Status: Cynthion diagnostic path improved; D6 incomplete
Audit: `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260510T202500Z-cynthion-handoff-audit.txt`

## Objective

Use Cynthion to get P-GREEN to D6, record what we learn, and ask the operator
only for necessary physical actions.

Concrete success criteria for D6 are the manifest/auditor gates:

```text
expose_kernel_active
expose_pid1
no_stock_init
host_repeatable_boot
built_in_display_text
keyboard_shell_input
rootfs_write_readback
reboot_persistence
power_cycle_persistence
image_source_partition_recovery_doc
non_operator_reproduction
evidence_control_transition
```

## Current Hardware State

P-GREEN remains stock Android on the build-machine direct USB path:

```text
63180DLCQ000AN device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang
fastboot devices: empty
```

Both Cynthions are in analyzer mode:

```text
mode=analyzer vendor=1d50 product_id=615b bus=3 address=22 serial=293784df30c460de product=-
mode=analyzer vendor=1d50 product_id=615b bus=7 address=17 serial=2a3a4adf30c460de product=-
```

Current physical topology should remain:

```text
P-GREEN phone: directly on build-machine USB
P-GREEN Cynthion CONTROL: build-machine
P-GREEN Cynthion TARGET C: this Mac
P-GREEN Cynthion TARGET A: Dell KB216 keyboard
```

## Prompt-To-Artifact Checklist

| Requirement | Current evidence | Status |
| --- | --- | --- |
| Use Cynthion on P-GREEN path | P-GREEN Cynthion `293784df30c460de` selected by helper; corrected Mac/Dell topology captures polling and LED traffic | Partial |
| Get P-GREEN to D6 | `audit_result=FAIL_D6_INCOMPLETE`, `gap_count=26` | Fail |
| Record findings | `docs/d6-fleet/runs/20260510T120000Z-p-green-headless-analyzer-baseline-attempt.md`, lane/board/operator log/LLP 0129 updates | Pass |
| Ask operator only when needed | Next physical action is one attended Dell keypress-correlation run | Pending |
| Keep phone safe while blocked | Phone left stock on direct build-machine ADB; no phone image run from Cynthion baseline | Pass |

## What We Learned

The original zero-packet captures were topology errors: `TARGET C` was empty.
With corrected wiring, Cynthion sees the Mac polling the Dell KB216 at low
speed.

Cynthion and the parser can see known nonzero traffic. Explicit Dell LED output
reports from macOS produce CRC-valid control OUT payloads (`02` then `00`) in
the pcap.

The original keypress captures were ambiguous because the low-speed bus could
suspend after idle. The enhanced wrapper now uses `--keep-awake-led`, which
keeps the bus active with periodic LED output traffic.

The current wrapper records four layers in one run:

```text
macOS session key events
parsed Dell HID element values
raw Dell HID input reports
Cynthion endpoint-1 interrupt-IN payloads
```

The latest synthetic-event smoke:

```text
/Users/ccheever/expose-build/cynthion/20260510T201109Z-p-green-dell-value-monitor-synthetic-event-smoke/correlation-classification.txt
classification=HOST_EVENT_ONLY_KEY_INPUT
event_monitor_keydowns=1
value_hid_nonzero_values=0
raw_hid_nonzero_reports=0
pcap_ep1_in_nonzero_payloads=0
ready_for_phone_cynthion_baseline=no
```

This proves the classifier does not mistake a generic macOS key event for USB
keyboard evidence.

## Remaining Blocker

We still have no operator-confirmed nonzero physical Dell key report in any
device-specific layer:

```text
parsed Dell HID value monitor: no nonzero values yet
raw Dell HID report monitor: no nonzero reports yet
Cynthion endpoint-1 pcap: no nonzero key payload yet
```

Until one known-host physical-key baseline passes, moving P-GREEN back through
the Cynthion phone-host topology would not produce interpretable D6 evidence.

Follow-up attended run:

```text
/Users/ccheever/expose-build/cynthion/20260510T204133Z-p-green-dell-physical-asdf-enhanced-correlation/correlation-classification.txt
classification=NO_KEYPRESS_OBSERVED_IDLE_POLLING
event_monitor_keydowns=0
value_hid_nonzero_values=0
raw_hid_nonzero_reports=0
pcap_ep1_in_nonzero_payloads=0
pcap_ep1_in_total=1215
ready_for_phone_cynthion_baseline=no
```

The run completed the full LED-keepalive capture window, so the remaining
question initially was whether the requested physical keys were typed inside
that exact window and whether text appeared on this Mac. A later lock-state
check found `mac_console_locked=Yes`, `mac_session_screen_locked=Yes`, and
`mac_session_screen_locked_time_epoch=1778445317`
(2026-05-10T20:35:17Z), before the 20:41Z run. Treat the 20:41Z run as
analyzer-alive idle evidence, not a clean physical typing baseline.

## D6 Audit Result

The current completion audit is still failing:

```text
audit_result=FAIL_D6_INCOMPLETE
gap_count=26
```

The post-physical-correlation audit is also failing:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260510T204300Z-physical-correlation-no-keypress-observed-audit.txt
audit_result=FAIL_D6_INCOMPLETE
gap_count=26
```

Missing requirements include Expose kernel/PID1/no-stock-init evidence,
repeatable boot, built-in display text, keyboard shell input, rootfs
write/readback, reboot/power-cycle persistence, recovery documentation,
non-operator reproduction, and evidence/control transition.

## Next Physical Action

When the operator is available, unlock this Mac, focus a visible non-secure
text field, verify one Dell keystroke appears, clear it, and rerun:

```text
./scripts/run-p-green-dell-physical-key-correlation-attended.sh --execute
```

During the window, type `asdfasdf` on the Dell keyboard and hold `a` for about
three seconds. The resulting `correlation-classification.txt` will decide
whether the physical key reached macOS events only, parsed Dell HID values, raw
Dell HID reports, Cynthion endpoint-1 packets, or none of them.

The attended launcher dry-run passed:

```text
./scripts/run-p-green-dell-physical-key-correlation-attended.sh --duration 5 --countdown 0 --label p-green-dell-attended-launcher-dryrun
p_green_attended_correlation_preflight=pass
dry-run: would write classification=/Users/ccheever/expose-build/cynthion/20260510T202844Z-p-green-dell-attended-launcher-dryrun/correlation-classification.txt
```
