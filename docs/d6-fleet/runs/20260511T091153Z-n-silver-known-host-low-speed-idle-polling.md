# 20260511T091153Z N-SILVER Known-Host Low-Speed Idle Polling

Lane: `N-SILVER`
Result: invalid known-host baseline; endpoint polling present, no key data

## Capture

The guarded low-speed rerun was started after the operator said `go`:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --execute \
  --capture-speed low \
  --confirm-topology n-silver-known-host-topology-ready \
  --label n-silver-known-host-low-speed-keypress-baseline
```

Run artifacts:

```text
run_name=20260511T090835Z-n-silver-known-host-low-speed-keypress-baseline
local_run_dir=/Users/ccheever/expose-build/cynthion/20260511T090835Z-n-silver-known-host-low-speed-keypress-baseline
remote_run_dir=/home/ccheever/expose-build/cynthion/20260511T090835Z-n-silver-known-host-low-speed-keypress-baseline
```

## Result

The run did not observe any key data:

```text
classification=NO_KEYPRESS_OBSERVED_IDLE_POLLING
classification_note=Endpoint-1 polling was present, but no keypress data appeared in event, Dell HID value, raw HID, or pcap logs.
ready_for_phone_cynthion_baseline=no
all_keyboard_events=0
event_monitor_keydowns=0
pcap_ep1_in_polls=30007
pcap_ep1_in_total=0
pcap_ep1_in_nonzero_payloads=0
pcap_nonzero_data_payloads=0
```

The Cynthion capture saw stable low-speed endpoint polling:

```text
records=330076 duration_s=30.000534850
pid_counts:
  IN 150035
  NAK 150034
token_counts:
  IN addr=1 endpoint=1 count=30007
  IN addr=1 endpoint=2 count=30007
  IN addr=1 endpoint=3 count=30007
  IN addr=1 endpoint=4 count=30007
  IN addr=1 endpoint=5 count=30007
crc_status:
  token_crc5 valid=150035 invalid=0
  data_crc16 valid=0 invalid=0
data_payloads_by_token:
nonzero_data_payloads=0
```

The macOS all-keyboards and event monitors also saw zero key events during the
30-second window:

```text
all_keyboard_report_monitor_complete devices=3 events=0 printed=0 nonzero=0 nonzero_only=yes
event_monitor_complete events=0 printed=0 keydown_only=yes
```

The operator later reported typing the sequence, but that report arrived after
the capture had already exited. Treat this as a timing miss or wrong input
surface, not as keyboard-path proof.

## Tooling Correction

The first low-speed classification incorrectly said endpoint-1 polling was
absent because the classifier only counted DATA payload sections, not token
poll rows. `scripts/classify-p-green-cynthion-correlation-run.py` now records
`pcap_ep1_in_polls` from `token_counts` and classifies this run as
`NO_KEYPRESS_OBSERVED_IDLE_POLLING`.

Validation:

```text
python3 scripts/classify-p-green-cynthion-correlation-run.py --self-test
python3 scripts/classify-p-green-cynthion-correlation-run.py /Users/ccheever/expose-build/cynthion/20260511T090835Z-n-silver-known-host-low-speed-keypress-baseline
```

Next attempt should keep low-speed capture but use a longer capture window, and
the operator should type only after seeing `capture_window=START` in the chat.
