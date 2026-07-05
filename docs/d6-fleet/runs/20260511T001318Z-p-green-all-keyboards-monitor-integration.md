# 20260511T001318Z P-GREEN All-Keyboards Monitor Integration

Lane: `P-GREEN`
Status: host-tooling improvement; no phone action

## Purpose

Add an all-keyboards macOS raw HID monitor to the P-GREEN Cynthion correlation
wrapper. The Dell-specific monitors and Cynthion pcaps have repeatedly shown
idle reports, while the operator reported visible input on this Mac. The next
attended run needs to distinguish Dell-through-Cynthion input from input that
arrives through another keyboard path.

## Changes

```text
scripts/mac-hid-all-keyboard-report-monitor.c
scripts/run-p-green-cynthion-keypress-correlation.sh
scripts/classify-p-green-cynthion-correlation-run.py
```

The wrapper now compiles and, on execute runs, starts:

```text
mac-hid-keyboard-report-monitor       # Dell raw input reports
mac-hid-keyboard-value-monitor        # Dell parsed HID values
mac-hid-all-keyboard-report-monitor   # all macOS keyboard raw reports
mac-key-event-monitor                 # session keydown timing
Cynthion pcap capture                 # endpoint-1 USB evidence
```

The classifier now has a dedicated branch:

```text
classification=OTHER_KEYBOARD_INPUT_NO_DELL_OR_PCAP
```

when the all-keyboards monitor sees nonzero input from a non-Dell keyboard
while the Dell-specific monitors and Cynthion endpoint-1 remain idle.

## Verification

```text
clang -Wall -Wextra -framework IOKit -framework CoreFoundation scripts/mac-hid-all-keyboard-report-monitor.c -o /tmp/mac-hid-all-keyboard-report-monitor
bash -n scripts/run-p-green-cynthion-keypress-correlation.sh scripts/run-p-green-dell-physical-key-correlation-attended.sh
python3 -m py_compile scripts/classify-p-green-cynthion-correlation-run.py
python3 scripts/classify-p-green-cynthion-correlation-run.py --self-test
./scripts/run-p-green-cynthion-keypress-correlation.sh --duration 1 --label p-green-all-keyboards-monitor-dryrun --keep-awake-led
/tmp/mac-hid-all-keyboard-report-monitor --timeout 2 --nonzero-only
./scripts/run-p-green-cynthion-keypress-correlation.sh --execute --duration 5 --label p-green-all-keyboards-integrated-idle-smoke --keep-awake-led
```

The wrapper dry-run compiled the full monitor stack without starting a Cynthion
capture or touching P-GREEN:

```text
all_keyboards_monitor=yes
dry-run: compiled all_keyboards_monitor=/Users/ccheever/expose-build/cynthion/20260511T001318Z-p-green-all-keyboards-monitor-dryrun/mac-hid-all-keyboard-report-monitor
dry-run: no Cynthion capture or monitor was started
```

The idle all-keyboards smoke showed the current macOS keyboard interfaces:

```text
selected index=0 vendor=0xffffffffffffffff product=0xffffffffffffffff location=0xaa usage_page=1 usage=6 max_input_report_size=65 name="Apple Internal Keyboard / Trackpad"
selected index=1 vendor=0x413c product=0x2113 location=0x100000 usage_page=1 usage=6 max_input_report_size=8 name="Dell KB216 Wired Keyboard"
all_keyboard_report_monitor_complete devices=2 events=68 printed=0 nonzero=0 nonzero_only=yes
device_summary index=0 ... events=0 printed=0 nonzero=0 name="Apple Internal Keyboard / Trackpad"
device_summary index=1 ... events=68 printed=0 nonzero=0 name="Dell KB216 Wired Keyboard"
```

This confirms the all-keyboards monitor can see the Dell idle reports and will
also report Apple-internal keyboard input if the next attended typing happens
on the wrong physical path.

The integrated idle smoke also passed:

```text
run_name=20260511T003930Z-p-green-all-keyboards-integrated-idle-smoke
monitor_rc=0
value_rc=0
all_keyboards_rc=0
event_rc=0
led_rc=0
capture_rc=0
all_keyboard_devices=2
all_keyboard_events=179
all_keyboard_nonzero_reports=0
all_keyboard_dell_nonzero_reports=0
all_keyboard_non_dell_nonzero_reports=0
pcap_ep1_in_total=201
pcap_ep1_in_nonzero_payloads=0
pcap_out_ep0_nonzero_payloads=6
classification=LOCKED_MAC_NO_KEYPRESS_OBSERVED
ready_for_phone_cynthion_baseline=no
```

That integrated run kept the Cynthion pcap alive for 4.93 seconds, captured
deliberate LED output reports, parsed the all-keyboards log into the classifier
output, and still produced only idle no-key evidence.

## D6 Impact

This is diagnostic tooling only. It does not satisfy any P-GREEN D6 gate. The
latest manifest-backed P-GREEN audit remains:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260511T004500Z-all-keyboards-tooling-still-incomplete-manifest-audit.txt
audit_result=FAIL_D6_INCOMPLETE
pass_count=5
gap_count=26
audit_rc=3
```

Do not move P-GREEN from the direct build-machine USB path or start a phone
image until the known-host Cynthion key-report baseline has real nonzero input
evidence or a clear explanation for the host-input/idle-HID gap.
