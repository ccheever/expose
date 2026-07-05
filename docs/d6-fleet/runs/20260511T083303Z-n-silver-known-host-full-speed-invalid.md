# 20260511T083303Z N-SILVER Known-Host Full-Speed Invalid

Lane: `N-SILVER`
Result: invalid known-host baseline; low-speed rerun prepared

## Capture

The guarded known-host capture was started after the operator said `go`:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --execute \
  --confirm-topology n-silver-known-host-topology-ready \
  --label n-silver-dell-known-host-keypress-baseline
```

Run artifacts:

```text
run_name=20260511T082858Z-n-silver-dell-known-host-keypress-baseline
local_run_dir=/Users/ccheever/expose-build/cynthion/20260511T082858Z-n-silver-dell-known-host-keypress-baseline
remote_run_dir=/home/ccheever/expose-build/cynthion/20260511T082858Z-n-silver-dell-known-host-keypress-baseline
```

The wrapper exited nonzero because the classification did not satisfy the
known-host baseline.

## Result

Classification:

```text
classification=OTHER_KEYBOARD_INPUT_NO_DELL_OR_PCAP
classification_note=macOS saw nonzero raw HID reports from a non-Dell keyboard path, while Dell HID and Cynthion endpoint-1 remained idle.
ready_for_phone_cynthion_baseline=no
capture_rc=0
monitor_rc=1
value_rc=1
all_keyboards_rc=0
event_rc=0
pcap_ep1_in_total=0
pcap_ep1_in_nonzero_payloads=0
all_keyboard_nonzero_reports=22
all_keyboard_non_dell_nonzero_reports=22
```

The all-keyboards macOS monitor saw a `SteelSeries Apex 3 TKL` and the Apple
internal keyboard:

```text
selected index=0 vendor=0x1038 product=0x1622 location=0x1100000 usage_page=1 usage=6 max_input_report_size=8 name="SteelSeries Apex 3 TKL"
selected index=1 vendor=0x1038 product=0x1622 location=0x1100000 usage_page=1 usage=6 max_input_report_size=32 name="SteelSeries Apex 3 TKL"
selected index=2 vendor=0xffffffffffffffff product=0xffffffffffffffff location=0xaa usage_page=1 usage=6 max_input_report_size=65 name="Apple Internal Keyboard / Trackpad"
```

The Cynthion capture itself started as a low-speed bus even though the shared
correlation helper had hard-coded `--speed full`:

```text
capture starting speed=full duration_s=30.000 output=/home/ccheever/expose-build/cynthion/20260511T082858Z-n-silver-dell-known-host-keypress-baseline/n-silver-dell-known-host-keypress-baseline.pcap
first_events:
  0ns Capture started at Low Speed (1.5 Mbps)
```

The pcap summary had no decoded endpoint-1 interrupt-IN keyboard reports:

```text
pcap_ep1_in_total=0
pcap_ep1_in_nonzero_payloads=0
token_counts:
  OUT addr=127 endpoint=15 count=1
crc_status:
  token_crc5 valid=0 invalid=1
  data_crc16 valid=0 invalid=43
```

Interpretation: this run proves that macOS received keyboard input during the
window, but it does not prove that the N-SILVER Cynthion observed the TARGET A
keyboard path. It is not acceptable as the same-analyzer known-host baseline.

## Follow-Up

Updated the shared known-host correlation helper to accept
`--capture-speed auto|low|full|high`; the N-SILVER wrapper forwards the option.
Also updated the classifier to count endpoint-1 IN reports at any USB address,
not only address `1`.

Validation:

```text
bash -n scripts/run-p-green-cynthion-keypress-correlation.sh scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh
python3 scripts/classify-p-green-cynthion-correlation-run.py --self-test
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --check-ready --capture-speed low --label n-silver-known-host-pre-execute-ready-low-speed
```

The low-speed readiness check passed with N-SILVER ADB `device`, both
Cynthions in analyzer mode, Mac unlocked, and
`n_silver_known_host_keypress_baseline_ready=yes`.

Next guarded rerun:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --execute \
  --capture-speed low \
  --confirm-topology n-silver-known-host-topology-ready \
  --label n-silver-known-host-low-speed-keypress-baseline
```

For that rerun, the operator should use the physical keyboard on Cynthion
TARGET A, not the chat/input keyboard path.
