# 20260510T120000Z P-GREEN Headless Analyzer Baseline Attempt

Lane: `P-GREEN`
Attention: Cynthion control / operator cable setup
Status: selected headless analyzer capture works; corrected Mac/Dell baseline produces low-speed polling, operator-confirmed host input, but only idle HID reports in pcap summaries

## Context

After P-GREEN was reacquired directly on build-machine ADB, Packetry was found
holding the P-GREEN analyzer interface. The leftover Packetry AppRun process
was closed so the selected headless analyzer helper could claim the P-GREEN
Cynthion by flash UID `293784df30c460de`.

## Helper Verification

Local syntax and parser checks passed:

```text
python3 -m py_compile scripts/cynthion-analyzer-headless-capture.py
python3 scripts/cynthion-analyzer-headless-capture.py self-test
```

The build-machine analyzer list selected the expected P-GREEN unit:

```text
mode=analyzer bus=3 address=10 serial=293784df30c460de hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
```

A two-second P-GREEN smoke capture succeeded:

```text
/home/ccheever/expose-build/cynthion/20260510T115800Z-p-green-headless-analyzer-smoke/p-green-analyzer-smoke.pcap
capture stopped packets=0
first_events:
  0ns Capture started at High Speed (480 Mbps)
```

This proves the helper can claim the selected P-GREEN analyzer and control
capture without Packetry. It does not prove any target-side USB traffic.

## Known-Keyboard Baseline Attempt

A 120-second capture was started for a normal host plus known keyboard baseline:

```text
/home/ccheever/expose-build/cynthion/20260510T120000Z-p-green-known-keyboard-headless-baseline/p-green-known-keyboard-headless-baseline.pcap
```

Result:

```text
capture stopped packets=0
first_events:
  0ns Capture started at High Speed (480 Mbps)
event_counts:
  1 Capture started at High Speed (480 Mbps)
```

Build-machine `lsusb` during the capture did not show a newly enumerated
keyboard beyond the existing JetKVM input devices, so if the baseline target
host was intended to be build-machine, the keyboard path did not enumerate
there either.

## Interpretation

The selected P-GREEN headless analyzer path is usable, but the known-keyboard
baseline is not established yet. The no-packet result should be interpreted as
a topology/setup negative, not as a phone finding:

- the baseline host may not have been connected to Cynthion `TARGET C`;
- the keyboard may not have been connected to Cynthion `TARGET A`;
- the wrong Cynthion may have been cabled; or
- the host side may not have supplied VBUS/attach during the capture.

Do not put P-GREEN into the Cynthion phone topology until a known host/keyboard
baseline produces attach/reset/descriptors or the physical reason for no packets
is understood.

## Target-C Power Retry

A second 120-second baseline capture used explicit target-host VBUS routing:

```text
/home/ccheever/expose-build/cynthion/20260510T120400Z-p-green-known-keyboard-headless-baseline-targetc-power/p-green-known-keyboard-headless-baseline-targetc-power.pcap
```

Command shape:

```text
python - capture --serial 293784df30c460de --duration 120 --power target-c --execute
```

Result:

```text
capture stopped packets=0
first_events:
  0ns Capture started at High Speed (480 Mbps)
event_counts:
  1 Capture started at High Speed (480 Mbps)
```

During that capture, build-machine `lsusb` still did not show a new keyboard
if build-machine was intended to be the normal host. The zero-packet result now
survives both default `--power preserve` and explicit `--power target-c`, so the
remaining blocker is the physical target-side wiring or target-host choice.

Operator clarified after the attempts that the P-GREEN Cynthion was wired as:

```text
CONTROL  = build machine
TARGET C = nothing connected
TARGET A = SteelSeries keyboard
```

That explains the zero-packet captures. `TARGET C` is the host-side port for
the analyzer topology, so with it empty the keyboard on `TARGET A` has no host
to enumerate it. The next baseline attempt should keep `CONTROL` on the build
machine, keep the keyboard on `TARGET A`, and connect `TARGET C` to a normal
USB host before capture starts.

## Corrected Mac/Dell Baseline

The operator later corrected the topology:

```text
CONTROL  = build machine
TARGET C = this Mac via USB-C
TARGET A = Dell white low-profile full-size keyboard
```

The SteelSeries keyboard is on the separate N-SILVER Cynthion, not on the
P-GREEN Cynthion.

A 120-second auto-speed capture with `--power target-c` still produced zero
packets:

```text
/home/ccheever/expose-build/cynthion/20260510T120900Z-p-green-dell-keyboard-mac-host-baseline/p-green-dell-keyboard-mac-host-baseline.pcap
capture stopped packets=0
first_events:
  0ns Capture started at High Speed (480 Mbps)
```

This is a speed-selection negative, not a physical no-traffic result. Repeating
with `--speed full --power target-c` captured the low-speed keyboard path:

```text
/home/ccheever/expose-build/cynthion/20260510T121200Z-p-green-dell-keyboard-mac-host-fullspeed/p-green-dell-keyboard-mac-host-fullspeed.pcap
capture stopped packets=20529
first_events:
  0ns Capture started at Low Speed (1.5 Mbps)
  183ns Low Speed idle state detected
  2700ns Device attached at Low Speed
event_counts:
  1 Capture started at Low Speed (1.5 Mbps)
  1 Device attached at Low Speed
  1 Low Speed idle state detected
  89996 Low Speed keepalive detected
```

Parsing the raw USB packet pcap showed host polling and DATA responses, but
all keyboard reports were idle:

```text
pid_counts: IN=8438 NAK=4785 ACK=3653 DATA0=1827 DATA1=1826
data_reports=3653 unique_reports=1
unique_report=0000000000000000
nonzero_reports=0
```

Three explicit keypress/hold captures also stayed idle-only:

```text
/home/ccheever/expose-build/cynthion/20260510T121500Z-p-green-dell-keypress-mac-host-fullspeed/p-green-dell-keypress-mac-host-fullspeed.pcap
/home/ccheever/expose-build/cynthion/20260510T121700Z-p-green-dell-keyhold-mac-host-fullspeed/p-green-dell-keyhold-mac-host-fullspeed.pcap
/home/ccheever/expose-build/cynthion/20260510T123000Z-p-green-dell-explicit-a-hold-mac-host-fullspeed/p-green-dell-explicit-a-hold-mac-host-fullspeed.pcap
```

The last explicit `A` hold capture produced:

```text
capture stopped packets=10255
pid_counts:
  IN 4215
  NAK 2390
  ACK 1825
  DATA0 913
  DATA1 912
data_payload_count=1825 unique=1
unique_payload=0000000000000000
nonzero_count=0
```

A later 60-second explicit `asdf` capture after restoring analyzer mode also
showed only idle interrupt-IN keyboard reports:

```text
/home/ccheever/expose-build/cynthion/20260510T124200Z-p-green-dell-explicit-asdf-mac-host-fullspeed/p-green-dell-explicit-asdf-mac-host-fullspeed.pcap
capture stopped packets=12598
event_counts:
  1 Bus entered suspend
  1 Capture started at Low Speed (1.5 Mbps)
  1 Device attached at Low Speed
  1 Low Speed idle state detected
  55168 Low Speed keepalive detected
```

The packet summary had one nonzero DATA packet, but context shows it was a
control transfer setup, not a key report:

```text
48.511650450 SETUP  2d01e8
48.511676433 DATA0  c321090002000001009d70  # bmRequestType=0x21, bRequest=0x09, SET_REPORT
48.511745083 ACK    d2
48.515650183 IN     698158
48.515676166 DATA1  4b0000000000000000bff4  # interrupt-IN idle keyboard report
48.515744816 ACK    d2
```

The interrupt-IN reports on the polling endpoint remained
`0000000000000000`. The operator later confirmed that typing on the Dell
keyboard does input text onto this Mac, so the known host/keyboard path is
functionally valid. The remaining gap is now between host-visible key input and
the raw pcap summaries, not a dead keyboard topology.

A repeatable raw USB 2.0 pcap summarizer was added as:

```text
scripts/summarize-cynthion-usb2-pcap.py
```

Running it on the explicit `asdf` pcap preserved the earlier result with
endpoint context:

```text
records=12598 duration_s=55.152756050
token_counts:
  IN addr=1 endpoint=1 count=3448
  IN addr=1 endpoint=2 count=1724
crc_status:
  token_crc5 valid=5178 invalid=0
  data_crc16 valid=2242 invalid=0
data_payloads_by_token:
  IN addr=1 endpoint=1 unique=1 total=2238
    0000000000000000 count=2238
nonzero_data_payloads=1
  t=48.511650450 token=SETUP addr=1 endpoint=0 data_pid=DATA0 payload=2109000200000100
```

A follow-up live 90-second capture was then started while asking the operator
to type `asdfasdf` and hold `a` on the Dell keyboard:

```text
/home/ccheever/expose-build/cynthion/20260510T131800Z-p-green-dell-live-asdf-hold-mac-host-fullspeed/p-green-dell-live-asdf-hold-mac-host-fullspeed.pcap
/home/ccheever/expose-build/cynthion/20260510T131800Z-p-green-dell-live-asdf-hold-mac-host-fullspeed/pcap-summary.txt
capture stopped packets=20528
event_counts:
  1 Capture started at Low Speed (1.5 Mbps)
  89997 Low Speed keepalive detected
```

The summarizer reported:

```text
records=20528 duration_s=89.983618550
token_counts:
  IN addr=1 endpoint=1 count=5625
  IN addr=1 endpoint=2 count=2812
crc_status:
  token_crc5 valid=8437 invalid=0
  data_crc16 valid=3654 invalid=0
data_payloads_by_token:
  IN addr=1 endpoint=1 unique=1 total=3654
    0000000000000000 count=3654
nonzero_data_payloads=0
```

The follow-up capture still needs operator confirmation that the requested
keypresses happened inside that exact 90-second window. If yes, the analyzer
path or raw USB 2.0 decoding is missing the host-visible key data despite
capturing the polling schedule. If not, repeat a tightly coordinated capture.

macOS HID state confirms endpoint 1 is the keyboard report path:

```text
Interface 0: bInterfaceSubClass=1, bInterfaceProtocol=1, MaxInputReportSize=8,
BootProtocol=1, ReportInterval=16000, Product="Dell KB216 Wired Keyboard"
Interface 1: bInterfaceSubClass=0, bInterfaceProtocol=0, MaxInputReportSize=4
```

The interface-0 report descriptor is a boot-keyboard-style 8-byte input report,
so a physical `a`/`s`/`d`/`f` keydown should appear as a nonzero endpoint-1
DATA payload if it occurs inside a correctly captured window.

A software-triggered Caps Lock attempt on this Mac also produced an idle-only
capture:

```text
/home/ccheever/expose-build/cynthion/20260510T132900Z-p-green-dell-synthetic-capslock-mac-host-fullspeed/p-green-dell-synthetic-capslock-mac-host-fullspeed.pcap
/home/ccheever/expose-build/cynthion/20260510T132900Z-p-green-dell-synthetic-capslock-mac-host-fullspeed/pcap-summary.txt
records=6836 duration_s=29.952883400
crc_status:
  token_crc5 valid=2810 invalid=0
  data_crc16 valid=1216 invalid=0
data_payloads_by_token:
  IN addr=1 endpoint=1 unique=1 total=1216
    0000000000000000 count=1216
nonzero_data_payloads=0
```

This does not prove a keyboard-input negative because macOS may not send a real
USB LED update for a synthetic event, but it confirms the analyzer path remains
stable and CRC-valid during a host-generated input attempt.

A direct macOS HID output-report tool was added as:

```text
scripts/mac-hid-set-keyboard-led.c
```

Compiling and running it against the Dell KB216 succeeded:

```text
clang -Wall -Wextra -framework IOKit -framework CoreFoundation scripts/mac-hid-set-keyboard-led.c -o /tmp/mac-hid-set-keyboard-led
/tmp/mac-hid-set-keyboard-led --vendor 0x413c --product 0x2113 --location 0x100000 --value 0x02 --restore 0x00 --delay-ms 500
selected vendor=0x413c product=0x2113 location=0x100000 usage_page=1 usage=6
set_report value=0x02 result=0x0
restore_report value=0x00 result=0x0
```

Capturing that explicit LED report produced known nonzero host-to-device
traffic:

```text
/home/ccheever/expose-build/cynthion/20260510T134100Z-p-green-dell-explicit-led-report-mac-host-fullspeed/p-green-dell-explicit-led-report-mac-host-fullspeed.pcap
/home/ccheever/expose-build/cynthion/20260510T134100Z-p-green-dell-explicit-led-report-mac-host-fullspeed/pcap-summary.txt
records=4584 duration_s=19.967930950
crc_status:
  token_crc5 valid=1883 invalid=0
  data_crc16 valid=818 invalid=0
data_payloads_by_token:
  IN addr=1 endpoint=1 unique=1 total=810
    0000000000000000 count=810
  OUT addr=1 endpoint=0 unique=2 total=4
    02 count=2
    00 count=2
  SETUP addr=1 endpoint=0 unique=1 total=2
    2109000200000100 count=2
nonzero_data_payloads=4
  t=8.067446183 token=OUT addr=1 endpoint=0 data_pid=DATA1 payload=02 raw=4b02c17e
  t=8.067518800 token=OUT addr=1 endpoint=0 data_pid=DATA1 payload=02 raw=4b02c17e
```

Interpretation: the headless analyzer and pcap summarizer can observe
nonzero, CRC-valid control data through the current Mac/Dell topology. The
remaining unknown is narrower: physical keyboard keydowns have not yet been
captured as nonzero device-to-host interrupt-IN reports on endpoint 1.

A host-side HID report monitor was added for the next coordinated attended
capture:

```text
scripts/mac-hid-keyboard-report-monitor.c
```

Compilation and idle verification:

```text
clang -Wall -Wextra -framework IOKit -framework CoreFoundation scripts/mac-hid-keyboard-report-monitor.c -o /tmp/mac-hid-keyboard-report-monitor
/tmp/mac-hid-keyboard-report-monitor --vendor 0x413c --product 0x2113 --location 0x100000 --timeout 2 --nonzero-only
selected vendor=0x413c product=0x2113 location=0x100000 usage_page=1 usage=6 max_input_report_size=8 timeout_s=2
monitor_complete events=62 printed=0 nonzero_only=yes
```

The monitor receives the same 8-byte Dell keyboard reports that macOS sees. In
`--nonzero-only` mode it suppresses idle reports, so a future physical keypress
window can prove, independently of Cynthion, whether Dell keydown reports
actually reached the Mac during the analyzer capture.

The coordinated capture wrapper is:

```text
scripts/run-p-green-cynthion-keypress-correlation.sh
```

It compiles the macOS HID monitor, starts a selected P-GREEN Cynthion capture
on build-machine, runs the local Dell HID monitor for the same duration, then
writes local and remote summaries. A dry-run verified the command wiring, and a
six-second idle smoke test completed successfully:

```text
./scripts/run-p-green-cynthion-keypress-correlation.sh --execute --duration 6 --label p-green-dell-keypress-correlation-idle-smoke
run_name=20260510T134228Z-p-green-dell-keypress-correlation-idle-smoke
monitor_rc=0
capture_rc=0
```

Evidence:

```text
/Users/ccheever/expose-build/cynthion/20260510T134228Z-p-green-dell-keypress-correlation-idle-smoke/run-summary.txt
/Users/ccheever/expose-build/cynthion/20260510T134228Z-p-green-dell-keypress-correlation-idle-smoke/mac-hid-keyboard-report-monitor.log
/Users/ccheever/expose-build/cynthion/20260510T134228Z-p-green-dell-keypress-correlation-idle-smoke/pcap-summary.txt
/home/ccheever/expose-build/cynthion/20260510T134228Z-p-green-dell-keypress-correlation-idle-smoke/p-green-dell-keypress-correlation-idle-smoke.pcap
```

The idle smoke result was:

```text
monitor_complete events=207 printed=0 nonzero_only=yes
records=1350 duration_s=5.904989517
crc_status:
  token_crc5 valid=555 invalid=0
  data_crc16 valid=240 invalid=0
data_payloads_by_token:
  IN addr=1 endpoint=1 unique=1 total=240
    0000000000000000 count=240
nonzero_data_payloads=0
```

A first attended physical-key correlation attempt was then run with the same
wrapper:

```text
./scripts/run-p-green-cynthion-keypress-correlation.sh --execute --duration 60 --label p-green-dell-physical-asdf-correlation
run_name=20260510T134730Z-p-green-dell-physical-asdf-correlation
monitor_rc=0
capture_rc=0
```

Evidence:

```text
/Users/ccheever/expose-build/cynthion/20260510T134730Z-p-green-dell-physical-asdf-correlation/run-summary.txt
/Users/ccheever/expose-build/cynthion/20260510T134730Z-p-green-dell-physical-asdf-correlation/mac-hid-keyboard-report-monitor.log
/Users/ccheever/expose-build/cynthion/20260510T134730Z-p-green-dell-physical-asdf-correlation/capture.log
/Users/ccheever/expose-build/cynthion/20260510T134730Z-p-green-dell-physical-asdf-correlation/pcap-summary.txt
/home/ccheever/expose-build/cynthion/20260510T134730Z-p-green-dell-physical-asdf-correlation/p-green-dell-physical-asdf-correlation.pcap
```

Result:

```text
monitor_complete events=81 printed=0 nonzero_only=yes
records=679 duration_s=2.960004700
event_counts:
  1 Bus entered suspend
  1 Capture started at Low Speed (1.5 Mbps)
  2989 Low Speed keepalive detected
data_payloads_by_token:
  IN addr=1 endpoint=1 unique=1 total=121
    0000000000000000 count=121
nonzero_data_payloads=0
```

The Cynthion pcap contains only the first roughly three seconds of low-speed
polling before the Mac suspended the idle bus. The macOS Dell HID monitor ran
for the requested 60 seconds and did not print any nonzero report. This is
still pending operator timing confirmation: if the Dell `asdf` and hold
happened inside this window and text appeared on the Mac, the contradiction is
now host-side too, not just pcap-side. If the operator missed the window, rerun
this exact wrapper before changing hardware.

A shorter local-only raw-report monitor was also run against the same Dell
interface:

```text
/tmp/mac-hid-keyboard-report-monitor-live --vendor 0x413c --product 0x2113 --location 0x100000 --timeout 20
selected vendor=0x413c product=0x2113 location=0x100000 usage_page=1 usage=6 max_input_report_size=8 timeout_s=20
monitor_complete events=221 printed=221 nonzero_only=no
```

All printed reports in that local-only monitor were
`0000000000000000`. This reinforces the same open question: we need one
operator-confirmed keypress inside the monitor window, or a second known-good
keyboard/cable, before treating the P-GREEN analyzer path as proven bad.

The wrapper was then enhanced with a macOS CGEvent key monitor and an optional
LED-output keepawake pulse:

```text
scripts/mac-key-event-monitor.c
./scripts/run-p-green-cynthion-keypress-correlation.sh --execute --duration 8 --label p-green-dell-enhanced-idle-keepawake-smoke --keep-awake-led
run_name=20260510T193934Z-p-green-dell-enhanced-idle-keepawake-smoke
monitor_rc=0
event_rc=0
led_rc=0
capture_rc=0
```

Evidence:

```text
/Users/ccheever/expose-build/cynthion/20260510T193934Z-p-green-dell-enhanced-idle-keepawake-smoke/run-summary.txt
/Users/ccheever/expose-build/cynthion/20260510T193934Z-p-green-dell-enhanced-idle-keepawake-smoke/mac-hid-keyboard-report-monitor.log
/Users/ccheever/expose-build/cynthion/20260510T193934Z-p-green-dell-enhanced-idle-keepawake-smoke/mac-key-event-monitor.log
/Users/ccheever/expose-build/cynthion/20260510T193934Z-p-green-dell-enhanced-idle-keepawake-smoke/mac-hid-led-keepawake.log
/home/ccheever/expose-build/cynthion/20260510T193934Z-p-green-dell-enhanced-idle-keepawake-smoke/p-green-dell-enhanced-idle-keepawake-smoke.pcap
```

Result:

```text
monitor_complete events=298 printed=0 nonzero_only=yes
selected_tap=hid timeout_s=8 keydown_only=yes
event_monitor_complete events=0 printed=0 keydown_only=yes
records=1992 duration_s=7.904030150
data_payloads_by_token:
  IN addr=1 endpoint=1 unique=1 total=322
    0000000000000000 count=322
  OUT addr=1 endpoint=0 unique=2 total=24
    02 count=12
    00 count=12
  SETUP addr=1 endpoint=0 unique=1 total=12
    2109000200000100 count=12
nonzero_data_payloads=24
```

This smoke proves the improved attended command can avoid the early bus-suspend
problem while recording both host key events and raw HID reports. The next
operator run should use:

```text
./scripts/run-p-green-dell-physical-key-correlation-attended.sh --execute
```

The wrapper now also runs:

```text
scripts/classify-p-green-cynthion-correlation-run.py
```

and writes `correlation-classification.txt` in each local run directory. An
integrated idle smoke verified the classifier path:

```text
./scripts/run-p-green-cynthion-keypress-correlation.sh --execute --duration 5 --label p-green-dell-classifier-integrated-idle-smoke --keep-awake-led
run_name=20260510T195525Z-p-green-dell-classifier-integrated-idle-smoke
classification=NO_KEYPRESS_OBSERVED_IDLE_POLLING
ready_for_phone_cynthion_baseline=no
pcap_ep1_in_total=203
pcap_ep1_in_nonzero_payloads=0
pcap_out_ep0_nonzero_payloads=8
```

Evidence:

```text
/Users/ccheever/expose-build/cynthion/20260510T195525Z-p-green-dell-classifier-integrated-idle-smoke/correlation-classification.txt
/Users/ccheever/expose-build/cynthion/20260510T195525Z-p-green-dell-classifier-integrated-idle-smoke/run-summary.txt
/home/ccheever/expose-build/cynthion/20260510T195525Z-p-green-dell-classifier-integrated-idle-smoke/p-green-dell-classifier-integrated-idle-smoke.pcap
```

A synthetic macOS key-event self-test showed why the wrapper should use the
session event tap instead of the lower HID event tap for the operator timing
signal:

```text
/Users/ccheever/expose-build/cynthion/20260510T195930Z-p-green-key-event-monitor-synthetic-selftest/mac-key-event-monitor.log
selected_tap=hid timeout_s=5 keydown_only=yes
event_monitor_complete events=0 printed=0 keydown_only=yes

/Users/ccheever/expose-build/cynthion/20260510T200109Z-p-green-key-event-monitor-session-synthetic-selftest/mac-key-event-monitor.log
selected_tap=session timeout_s=5 keydown_only=yes
event=1 time=1778443270.789720 type=keydown keycode=12 autorepeat=0 flags=0x0
event_monitor_complete events=2 printed=1 keydown_only=yes
```

The wrapper now invokes `mac-key-event-monitor` with `--tap session`. The
event monitor is not device-specific; it proves that macOS received a keydown
during the window. The raw Dell HID monitor and Cynthion endpoint-1 pcap
summary remain the device-specific key-report evidence.

An integrated wrapper run with a synthetic macOS keypress confirmed this
classification boundary:

```text
./scripts/run-p-green-cynthion-keypress-correlation.sh --execute --duration 6 --label p-green-dell-synthetic-event-classifier-smoke --keep-awake-led
run_name=20260510T200400Z-p-green-dell-synthetic-event-classifier-smoke
classification=HOST_EVENT_ONLY_KEY_INPUT
ready_for_phone_cynthion_baseline=no
event_monitor_keydowns=1
raw_hid_nonzero_reports=0
pcap_ep1_in_nonzero_payloads=0
```

Evidence:

```text
/Users/ccheever/expose-build/cynthion/20260510T200400Z-p-green-dell-synthetic-event-classifier-smoke/correlation-classification.txt
/Users/ccheever/expose-build/cynthion/20260510T200400Z-p-green-dell-synthetic-event-classifier-smoke/mac-key-event-monitor.log
/home/ccheever/expose-build/cynthion/20260510T200400Z-p-green-dell-synthetic-event-classifier-smoke/p-green-dell-synthetic-event-classifier-smoke.pcap
```

This is not USB keyboard evidence, but it verifies that the next attended
physical-key run will distinguish "the Mac saw a keydown" from "the Dell
device emitted a raw HID report" and from "Cynthion captured a nonzero
endpoint-1 payload."

The wrapper was then extended with a parsed Dell HID element-value monitor:

```text
scripts/mac-hid-keyboard-value-monitor.c
```

An integrated idle smoke verified that the raw-report monitor, value monitor,
session key-event monitor, LED keepawake, analyzer capture, pcap summarizer,
and classifier can all run together:

```text
./scripts/run-p-green-cynthion-keypress-correlation.sh --execute --duration 5 --label p-green-dell-value-monitor-integrated-idle-smoke --keep-awake-led
run_name=20260510T200848Z-p-green-dell-value-monitor-integrated-idle-smoke
classification=NO_KEYPRESS_OBSERVED_IDLE_POLLING
value_hid_values=0
value_hid_nonzero_values=0
raw_hid_events=198
pcap_ep1_in_total=201
pcap_ep1_in_nonzero_payloads=0
```

A matching synthetic-event smoke verified that generic macOS key events still
do not get mistaken for Dell USB evidence when the value monitor is present:

```text
./scripts/run-p-green-cynthion-keypress-correlation.sh --execute --duration 6 --label p-green-dell-value-monitor-synthetic-event-smoke --keep-awake-led
run_name=20260510T201109Z-p-green-dell-value-monitor-synthetic-event-smoke
classification=HOST_EVENT_ONLY_KEY_INPUT
event_monitor_keydowns=1
value_hid_nonzero_values=0
raw_hid_nonzero_reports=0
pcap_ep1_in_nonzero_payloads=0
ready_for_phone_cynthion_baseline=no
```

Evidence:

```text
/Users/ccheever/expose-build/cynthion/20260510T200848Z-p-green-dell-value-monitor-integrated-idle-smoke/correlation-classification.txt
/Users/ccheever/expose-build/cynthion/20260510T201109Z-p-green-dell-value-monitor-synthetic-event-smoke/correlation-classification.txt
/home/ccheever/expose-build/cynthion/20260510T201109Z-p-green-dell-value-monitor-synthetic-event-smoke/p-green-dell-value-monitor-synthetic-event-smoke.pcap
```

macOS sees the device through the P-GREEN Cynthion path as:

```text
USB Product Name = Dell KB216 Wired Keyboard
idVendor = 16700   # 0x413c
idProduct = 8467   # 0x2113
UsbLinkSpeed = 1500000
locationID = 1048576
```

Interpretation: the corrected analyzer topology is no longer a no-packet
blocker. The P-GREEN Cynthion can observe a normal Mac polling the Dell
keyboard at low speed. The analyzer/parser also sees known nonzero
host-to-device HID LED output traffic. The remaining baseline gap is narrower:
no captured keypress report has shown nonzero device-to-host HID bytes yet,
and the host-side Dell raw-report monitor has also only observed zero reports
so far. That can mean the wrong physical keyboard was pressed, the keypress was
missed outside the capture window, macOS raw-report monitoring is not exposing
the physical keydown path, the Dell keyboard path is not generating key-down
reports in this setup, or the capture/parser is missing a non-standard report
shape. It is not evidence about P-GREEN phone behavior.

## Facedancer Baseline Attempt

The selected-run helper successfully handed the P-GREEN Cynthion from analyzer
mode to Apollo by hardware serial:

```text
selected analyzer bus=3 address=10 flash_uid=293784df30c460de
Apollo handoff complete: bus=3 address=11 serial=X2ENFJ2MGJJVCIBAEA3FUGQN74
```

Loading the installed Cynthion `facedancer.bit` for hardware revision `r1.4`
failed before any host-side Facedancer keyboard test could run:

```text
OSError: Failed to execute last command! (bitstream provides data past the device's SRAM array / fffffff8)
```

The board was restored to the analyzer bitstream immediately afterward:

```text
using existing Apollo Debugger bus=3 address=11 serial=X2ENFJ2MGJJVCIBAEA3FUGQN74
ran analyzer on selected Cynthion
mode=analyzer vendor=1d50 product_id=615b bus=3 address=12 serial=293784df30c460de product=-
```

Asset inspection showed:

```text
cynthion==0.2.4
facedancer==3.1.2
apollo_fpga==1.1.1
detected_version=(1, 4)
analyzer.bit=CynthionPlatformRev1D4/analyzer.bit size=236414
facedancer.bit=CynthionPlatformRev1D4/facedancer.bit size=397055
```

Interpretation: Facedancer is blocked by the installed Rev1D4 bitstream or
programmer compatibility, not by the target Mac and not by P-GREEN. Do not run
phone-side Facedancer tests until a laptop-host Facedancer baseline works.

### Alternate Facedancer Asset Check

The installed packages are already the latest PyPI releases:

```text
cynthion 0.2.4
apollo-fpga 1.1.1
facedancer 3.1.2
```

Older Cynthion wheels were inspected without modifying the active venv. The
0.2.3 Rev1D4 `facedancer.bit` is identical to 0.2.4, while 0.2.2 and 0.2.0
carry different Rev1D4 Facedancer bitstreams.

The 0.2.2 Rev1D4 Facedancer bitstream was extracted under:

```text
/home/ccheever/expose-build/tools/cynthion-alt-assets/cynthion-0.2.2/
```

Loading only that 0.2.2 bitstream on the selected P-GREEN Cynthion succeeded:

```text
handoff analyzer bus=3 address=14 flash_uid=293784df30c460de
apollo bus=3 address=15 serial=X2ENFJ2MGJJVCIBAEA3FUGQN74
detected_version (1, 4)
trying_alt_facedancer .../CynthionPlatformRev1D4/facedancer.bit 398000
alt_facedancer_configured
```

The board then listed as Moondancer/Facedancer:

```text
mode=moondancer bus=3 address=16 serial=293784df30c460de product=Facedancer interface_subclasses=0x20,0x00
```

A no-typing Mac-host enumeration run with the 0.2.2 gateware and the previously
flashed 0.2.4 Moondancer firmware reached only descriptor requests:

```text
/home/ccheever/expose-build/cynthion/20260510T123800Z-p-green-facedancer-022-gateware-mac-host-enumeration/
bus_reset
GET_DESCRIPTOR(Device)
GET_DESCRIPTOR(String)
GET_DESCRIPTOR(Configuration)
```

Pairing the 0.2.2 Moondancer firmware with the 0.2.2 bitstream produced the
same descriptor-stage-only result:

```text
/home/ccheever/expose-build/cynthion/20260510T123400Z-p-green-facedancer-022-firmware-gateware-mac-host-enumeration/
bus_reset
GET_DESCRIPTOR(Device)
GET_DESCRIPTOR(String)
GET_DESCRIPTOR(Configuration)
```

The diagnostic keyboard helper was then tightened to a conservative boot
keyboard interface (`bInterfaceSubClass=1`, `bInterfaceProtocol=1`, 8-byte
interrupt report, standard boot-keyboard report descriptor). That also reached
only descriptor requests:

```text
/home/ccheever/expose-build/cynthion/20260510T123900Z-p-green-facedancer-boot-keyboard-mac-host-enumeration/
/home/ccheever/expose-build/cynthion/20260510T124000Z-p-green-facedancer-boot-keyboard-verbose/
bus_reset
GET_DESCRIPTOR(Device)
GET_DESCRIPTOR(String)
GET_DESCRIPTOR(Configuration)
missing: SET_CONFIGURATION
missing: HID report descriptor request
missing: interrupt IN polling
```

After these tests, the selected P-GREEN Cynthion was restored to the standard
installed Cynthion 0.2.4 Moondancer firmware and the installed analyzer
bitstream:

```text
standard_firmware_restored_and_analyzer_running
mode=analyzer vendor=1d50 product_id=615b bus=3 address=22 serial=293784df30c460de product=-
```

Interpretation: the Facedancer split is now narrower. The current 0.2.4 Rev1D4
Facedancer bitstream does not configure on this P-GREEN Cynthion, while the
older 0.2.2 Rev1D4 Facedancer bitstream does configure. However, with either
stock or boot-keyboard descriptors, the Mac target host stops after reading the
configuration descriptor and never configures the emulated keyboard. That keeps
phone-side Facedancer blocked until the laptop-host enumeration reaches
`SET_CONFIGURATION` and interrupt polling.

The diagnostic Facedancer helper now has a descriptor dry-run:

```text
python - descriptors < scripts/cynthion-facedancer-keyboard-diagnostic.py
```

It prints the boot-keyboard emulation as:

```text
device: len=18 hex=12010002000000400b615346000001020301
configuration[0]: len=34 hex=090222000101008032090400000103010100092111010001223f000705830308000a
  @000 len=9 type=0x02 090222000101008032
  @009 len=9 type=0x04 090400000103010100
  @018 len=9 type=0x21 092111010001223f00
  @027 len=7 type=0x05 0705830308000a
interface[0:0]/requestable[type=0x22,number=0]: len=63 hex=05010906a101050719e029e71500250175019508810295017508810195057501050819012905910295017503910195067508150025650507190029658100c0
```

That descriptor set is internally consistent for one boot-keyboard HID
interface with one interrupt-IN endpoint `0x83`, `wMaxPacketSize=8`, and
`bInterval=10`. Mac-host Facedancer stopping before `SET_CONFIGURATION` is
therefore not explained by a simple malformed configuration descriptor.
