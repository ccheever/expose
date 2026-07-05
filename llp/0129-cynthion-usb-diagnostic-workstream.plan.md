# LLP 0129: Cynthion USB Diagnostic Workstream

**Type:** Plan
**Status:** Active
**Systems:** USB, Input, Stage0, Device Support, Tooling, D6
**Author:** Charlie Cheever / Codex
**Date:** 2026-05-01
**Related:** LLP 0114, LLP 0116, LLP 0118, LLP 0120, LLP 0126, LLP 0128, LLP 0132, LLP 0133, docs/pixel-display-path-decision.md, docs/nothing-phone-4a-pro-display-path-decision.md

## Summary

This LLP defines how Expose will use the ordered Great Scott Gadgets Cynthion as a USB diagnostic tool for the D6 USB keyboard blocker.

Cynthion gives us two useful capabilities:

1. **USB 2.0 protocol analysis with Packetry:** observe the packet-level conversation between a target host and a target USB device.
2. **Programmable USB device emulation with Facedancer:** present a controlled, instrumented USB keyboard-like device to the phone and log exactly how far the phone gets through enumeration and HID polling.

The immediate goal is not to make Cynthion part of the final D6 demo. The goal is to turn "the keyboard did nothing" into a precise failure point: no VBUS/attach, no bus reset, no device descriptor request, no address assignment, no configuration, no HID report polling, no LED/output reports, or key reports sent but ignored by stage0.

For background on what the vendor HAL is and where bus-side observation fits among the static / trace-oracle / bus-side approaches, see [LLP 0133](./0133-vendor-hal-and-learning-the-dance.explainer.md).

## Why This Matters

The current D4 blocker is ambiguous. Pixel can reach the D4 display-first screens, and stock Android proves the same hub and keyboards work, but stage0 does not enumerate the hub keyboard. Nothing/Clear has stronger same-boot control, but it still needs a clean handoff from USB gadget mode to USB host keyboard mode.

Without a bus-side diagnostic, every negative run can mean too many different things:

- the phone never sourced VBUS;
- the phone stayed in USB device/gadget role;
- Type-C role switched but DWC3/xHCI never registered;
- the hub enumerated but the keyboard did not;
- HID descriptors were read but polling never started;
- key reports reached the kernel but evdev/stage0 did not consume them;
- the evidence channel disappeared before we captured the result.

Cynthion is valuable because it can answer the lower half of that stack from outside the phone.

## Boundaries

### Cynthion can help with

- Low-, full-, and high-speed USB 2.0 traffic capture between a phone-as-host and a keyboard/hub/device.
- Confirming whether enumeration starts and where it stops.
- Comparing stock Android hub attach against Expose stage0 hub attach.
- Emulating a very simple USB HID keyboard with deterministic descriptors and key reports.
- Logging Facedancer events on the control laptop while the phone is the target host.
- Using Cynthion LEDs/buttons as an operator-visible proof that bus reset, control requests, or HID polling happened.

### Cynthion should not be treated as

- A USB-C Power Delivery analyzer.
- A complete VBUS/current measurement tool.
- A replacement for stage0 logs, phone-side sysfs, or kernel traces.
- A final D6 keyboard by default. It is a diagnostic keyboard emulator. Once it proves the missing host path, a normal physical USB keyboard should still be used for the final D4/D6 claim unless LLP 0120 is explicitly revised.

If we need to prove CC/PD negotiation or exact VBUS/current behavior, use a separate USB-C/PD or power analyzer, or rely on phone-side Type-C and power-supply sysfs as secondary evidence.

## Sources And Tooling Baseline

Official documentation says:

- Cynthion host software installs with `pip install cynthion`; Linux also needs `cynthion setup` for udev rules; macOS needs Python and `libusb`.
- Cynthion ships with the USB Analyzer bitstream by default; `cynthion run analyzer` runs it and `cynthion flash analyzer` makes it default.
- Packetry is the USB 2.0 protocol analysis application used with Cynthion.
- Facedancer lets Cynthion emulate USB devices controlled from Python; `cynthion run facedancer` loads the Facedancer bitstream/firmware.
- The Cynthion keyboard-analysis tutorial uses CONTROL for the Packetry host, TARGET C toward the USB host, and TARGET A toward the target device.
- The Facedancer emulation tutorial uses CONTROL for the control laptop and TARGET C toward the target host.

References:

- https://cynthion.readthedocs.io/en/latest/getting_started.html
- https://cynthion.readthedocs.io/en/latest/getting_started_packetry.html
- https://cynthion.readthedocs.io/en/latest/getting_started_facedancer.html
- https://cynthion.readthedocs.io/en/latest/tutorials/usb_analysis.html
- https://cynthion.readthedocs.io/en/latest/tutorials/emulation.html
- https://packetry.readthedocs.io/en/latest/what_is_packetry.html

## Hardware And Cables

Minimum expected kit:

1. Cynthion.
2. A control-host data cable from laptop to Cynthion CONTROL.
3. A target-host cable from phone or laptop host to Cynthion TARGET C.
4. A target-device cable or adapter from Cynthion TARGET A to a keyboard, hub, or known USB device.
5. Known-good USB-C OTG adapters and short cables for Pixel and Nothing.
6. The same powered hub and keyboards used in the current D4 runs.

Cynthion does not remove cable ambiguity. Every Cynthion result must record:

- control host;
- target host;
- target device;
- which Cynthion port was used for each side;
- cable/adapter/hub identity;
- whether the hub had external power;
- selected USB speed in Packetry when in analyzer mode.

## First Setup Checklist

Do this before connecting a phone:

1. Install host software on the laptop that will control Cynthion.
2. Connect only CONTROL to that laptop.
3. Run `cynthion info --force-offline` and save the output locally.
4. Run `cynthion update` only if the installed software reports an incompatible or stale firmware/bitstream.
5. Run analyzer mode with a normal laptop as target host and a normal keyboard as target device.
6. Capture a known-good keypress in Packetry and confirm enumeration plus interrupt transfers are visible.
7. Run Facedancer keyboard emulation against a normal laptop target host and confirm it can type into a focused text field.

Do not debug phone D4 with Cynthion until both analyzer mode and Facedancer mode work against a normal computer.

## Use Case A: Passive Capture Of A Known Keyboard

Purpose: learn what a successful keyboard attach looks like with our cables and target device.

Topology:

```text
Packetry laptop -> Cynthion CONTROL
Target host     -> Cynthion TARGET C
Keyboard/hub    -> Cynthion TARGET A
```

Run this first with a laptop target host, then with stock Android if the physical cabling works.

Expected successful capture:

1. attach/reset;
2. device descriptor request;
3. address assignment;
4. configuration descriptor request;
5. HID/report descriptor requests;
6. `SET_CONFIGURATION`;
7. periodic interrupt IN transfers;
8. key press and release reports.

Useful negative interpretations:

- no packets: wrong speed, wrong port/cable, target host did not see attach, or no VBUS/connection;
- reset but no descriptor request: host controller or device response problem;
- descriptors but no configuration: host rejected descriptor or policy failed;
- configured but no interrupt IN polling: HID driver/input layer did not bind;
- interrupt reports visible but phone screen counters do not move: phone kernel/evdev/stage0 input consumption is the problem, not USB enumeration.

## Use Case B: Stock Android Versus Stage0 Comparison

Purpose: compare the same physical topology under stock Android and Expose stage0.

Pixel priority:

1. Boot Pixel stock Android.
2. Use the known working powered hub and keyboard.
3. Capture the working stock attach with Cynthion if cabling allows the analyzer inline.
4. Record the Packetry file locally and write a clean summary: speed, VID/PID, descriptors seen, whether the hub enumerated, whether interrupt reports appear.
5. Run the current D4 screen-only or candidate stage0 image with the same Cynthion inline topology.
6. Compare the first divergence.

Nothing priority:

1. Use Clear/macOS or the current best Nothing D4 hostdiag route.
2. Capture the point where stage0 drops gadget control and requests host mode.
3. If no USB traffic appears after host switch, treat that as evidence for a role/VBUS/controller blocker, not a HID blocker.

This use case is most valuable when the only variable is stock Android versus stage0. If the Cynthion cabling forces a different hub or adapter, record that as a separate topology and do not over-interpret differences.

## Use Case C: Facedancer Diagnostic Keyboard

Purpose: remove normal keyboard/hub complexity and make the "keyboard" report what the phone did.

Topology:

```text
Control laptop -> Cynthion CONTROL
Phone host     -> Cynthion TARGET C
```

The first Facedancer device should be a conservative USB HID boot keyboard:

- low or full speed, depending on what Facedancer/Cynthion supports cleanly for the chosen script;
- one interface;
- boot keyboard protocol if feasible;
- simple report descriptor;
- deterministic key reports sent only after configuration;
- optional Caps Lock / Num Lock output report logging.

Milestones to log:

1. bus reset observed;
2. first control request observed;
3. `GET_DESCRIPTOR(Device)` observed;
4. `SET_ADDRESS` observed;
5. `GET_DESCRIPTOR(Configuration)` observed;
6. HID/report descriptor request observed;
7. `SET_CONFIGURATION` observed;
8. host starts polling interrupt IN endpoint;
9. host sends LED/output report after Caps Lock or Num Lock;
10. Facedancer sends key press/release reports.

Each milestone should be printed on the control laptop and, where practical, mirrored to Cynthion USER LEDs. LED output matters because phone D4 runs often lose the normal host-control channel.

Interpretation:

- If Facedancer sees no bus reset, phone-side host/VBUS/role bring-up is still below USB enumeration.
- If reset and descriptor requests happen, Type-C/host mode is alive and D4 should shift toward descriptor/HID policy or evdev/stage0.
- If Cynthion sends key reports but the phone screen does not change, inspect kernel HID binding, `/dev/input/event*`, and stage0 evdev selection.

## Use Case D: Differential Descriptor Experiments

Purpose: determine whether the phone stage0 host path is sensitive to descriptor shape.

After Use Case C works against a laptop, try a small matrix against the phone:

1. Boot keyboard only.
2. Normal HID keyboard with report protocol.
3. Keyboard with a known stock-keyboard VID/PID but clearly synthetic serial/manufacturer strings.
4. Keyboard with no NKRO, no media keys, no mouse interface.
5. If the phone accepts one descriptor but not another, keep the simplest accepted descriptor for future D4 tests.

Do not let descriptor fuzzing become open-ended. The useful output is either a descriptor that enumerates or a clear indication that enumeration fails before descriptors matter.

## Use Case E: Packetry Evidence For Static Work

LLP 0128 owns the static/decompile workstream. Cynthion captures should feed it with precise runtime facts:

- exact order of stock Android enumeration;
- whether `xhci-hcd.6.auto` appears before or after bus reset;
- whether a powered hub or direct device changes the failure point;
- whether stock Android issues any unusual class/vendor requests to the keyboard or hub;
- whether stage0 gets as far as a standard USB request sequence.

Static findings should then feed back into Cynthion runs. For example, if static work suggests a missing VBUS/source action, the Cynthion success criterion is not "keyboard works" but "bus reset and descriptor request now appear."

## Artifact Handling

Cynthion captures can contain typed keystrokes and device identifiers. Store raw Packetry/pcap captures under a local evidence root such as:

```text
~/expose-build/cynthion/YYYYMMDDTHHMMSSZ-<device>-<scenario>/
```

Commit only clean summaries unless a capture is explicitly known to contain no sensitive data and is small enough to be worth checking in. A clean summary should record:

- device lane and unit;
- host and cabling topology;
- Cynthion mode and bitstream;
- Packetry/Cynthion/Facedancer versions;
- target device VID/PID/speed;
- first successful USB milestone;
- first missing USB milestone;
- any key/HID reports observed;
- linked stage0 artifact and run summary when applicable.

## Headless Analyzer Helper

Packetry is still the preferred viewer and decoder, but Packetry 0.5.0's
normal capture path is GUI-first. Its hidden `--test-cynthion` path is a
hardware-in-the-loop self-test: it refuses multiple attached Cynthions and uses
the analyzer's AUX test device, so it is not the fleet capture workflow.

When the build-machine has more than one Cynthion attached, use
`scripts/cynthion-analyzer-headless-capture.py` for selected analyzer setup or
short headless captures. The helper must:

- identify the analyzer by flash UID, bus/address, or both;
- dry-run by default and require `capture --execute` before it sends analyzer
  start/stop control requests;
- default to `--power preserve`, so it does not enable or switch target power
  unless the operator explicitly asks for a named power source;
- write raw USB packets as `LINKTYPE_USB_2_0` pcap files that Packetry can
  open later;
- print first analyzer events and event counts to stdout for quick triage.

The helper also has an `aux-test` subcommand for the Packetry-style analyzer
AUX self-test path. It is guarded by the same dry-run default and requires
`aux-test --execute` before it sends analyzer start/stop or AUX-device setup
requests. Treat this as a hardware-path diagnostic only: if the selected
analyzer's AUX test device does not enumerate, the result says the AUX
self-test wiring is not available; it does not validate phone, keyboard, or
target-side interpretation.

Use this helper to remove GUI/selection ambiguity, not to bypass the baseline
rules. A phone-side interpretation still requires the known-good analyzer
baseline with a normal host plus known keyboard, and the target-side topology
must be recorded just like a Packetry GUI run.

2026-05-10 fleet note: on the P-GREEN Cynthion (`r1.4`,
`293784df30c460de` / `X2ENFJ2MGJJVCIBAEA3FUGQN74`), the selected headless
analyzer path can capture a Mac polling a Dell KB216 keyboard at low speed.
The operator confirmed that the Dell keyboard can input text into that Mac, but
raw pcap summaries still show only CRC-valid idle 8-byte interrupt-IN reports
in the available captures. `scripts/summarize-cynthion-usb2-pcap.py` now
records this token/data-payload and CRC summary repeatably and should be used
before interpreting a headless capture as key-report evidence. macOS reports
the Dell interface as a boot keyboard with `MaxInputReportSize=8`, so endpoint
1 is the expected key-report path. A direct macOS HID LED-output report,
generated by `scripts/mac-hid-set-keyboard-led.c`, produced known nonzero
host-to-device control traffic in the analyzer pcap, so the remaining gap is
specifically physical keydown device-to-host interrupt-IN evidence. The same
`scripts/mac-hid-keyboard-report-monitor.c` can now monitor the Dell interface
from macOS with `--nonzero-only` during the next coordinated capture to prove
whether physical keydown reports reached the host in the same window. A first
60-second coordinated run (`20260510T134730Z-p-green-dell-physical-asdf-correlation`)
observed no nonzero Dell reports in the macOS monitor and only idle endpoint-1
reports in the pcap before low-speed bus suspend; this remains pending operator
confirmation that physical keypresses happened inside that window.
`scripts/mac-key-event-monitor.c` and the wrapper's `--keep-awake-led` mode now
add a macOS key-event timestamp stream and periodic LED output reports. The
key-event monitor uses a session event tap because a synthetic self-test showed
the lower HID event tap did not observe `osascript` keypresses, while the
session tap did. The
`20260510T193934Z-p-green-dell-enhanced-idle-keepawake-smoke` run kept the pcap
active for 7.904 seconds, captured deliberate `02`/`00` LED output payloads,
and still saw only endpoint-1 idle reports.
`scripts/classify-p-green-cynthion-correlation-run.py` now classifies each
wrapper run across macOS key events, parsed Dell HID element values, raw Dell
HID reports, and Cynthion endpoint-1 payloads; the integrated idle smoke
classified as
`NO_KEYPRESS_OBSERVED_IDLE_POLLING` with
`ready_for_phone_cynthion_baseline=no`. A synthetic-event integrated wrapper
run classified as `HOST_EVENT_ONLY_KEY_INPUT`, proving the classifier does not
treat macOS synthetic events as USB keyboard proof. The later value-monitor
synthetic smoke kept the same classification with Dell HID values and raw
reports both zero. The same
unit can hand off to Apollo, but the installed Cynthion 0.2.4 Rev1D4
`facedancer.bit` failed to configure with `bitstream provides data past the
device's SRAM array / fffffff8`. An older Cynthion 0.2.2 Rev1D4 Facedancer
bitstream configures on the same unit, but Mac-host enumeration stops after
device/string/configuration descriptor reads and never reaches
`SET_CONFIGURATION` or interrupt polling, even with a conservative
boot-keyboard descriptor. The local descriptor dump for the diagnostic keyboard
is internally consistent for one boot-keyboard HID interface with interrupt-IN
endpoint `0x83`, `wMaxPacketSize=8`, and `bInterval=10`; the Facedancer block
is therefore not explained by a simple malformed configuration descriptor.
Analyzer restore worked after each test. Treat these findings as host-tooling
or baseline status, not as phone-side D6 evidence.
The first enhanced attended physical-key run
(`20260510T204133Z-p-green-dell-physical-asdf-enhanced-correlation`) completed
a 29.94-second LED-keepalive capture with endpoint-1 polling present, but still
classified as `NO_KEYPRESS_OBSERVED_IDLE_POLLING`: session keydowns, parsed
Dell HID values, raw Dell HID reports, and endpoint-1 nonzero IN payloads were
all zero. A follow-up host check found the Mac console locked since
2026-05-10T20:35:17Z, before the capture, so this run is not a clean physical
typing baseline. The attended launcher now records macOS lock state and blocks
`--execute` while locked unless `--allow-locked` is explicitly supplied. Before
any phone-side Cynthion run, repeat the attended baseline with the Mac unlocked
and a visible non-secure text field focused. The correlation classifier now
emits `LOCKED_MAC_NO_KEYPRESS_OBSERVED` for locked captures that have no
keypress evidence, keeping those runs out of the ready-for-phone baseline path.
It also exposes `--self-test`, which covers the locked no-key branch, the
positive key-report branch, host-event-only input, and idle polling. A later
locked-override repeat
(`20260510T224312Z-p-green-dell-physical-asdf-enhanced-correlation`) was run
because the operator reported that the Dell keyboard could type into the Mac
while the private lock fields still reported locked. Hardware preflight passed
with `--allow-locked`, and the wrappers now record `mac_console_user`,
`mac_frontmost_app`, and `mac_lock_signal_conflict`. That run still classified
as `LOCKED_MAC_NO_KEYPRESS_OBSERVED`, with zero session keydowns, zero parsed
Dell HID changes, zero raw Dell HID nonzero reports, zero nonzero endpoint-1
input payloads, and deliberate LED output traffic present. This keeps the next
required step unchanged: a visibly focused, non-secure text-field baseline with
operator-confirmed typing during the capture window. The wrapper now also runs
`mac-hid-all-keyboard-report-monitor.c`, an all-keyboards raw HID observer, and
the classifier can emit `OTHER_KEYBOARD_INPUT_NO_DELL_OR_PCAP` if a non-Dell
keyboard produces raw input while the Dell-specific monitors and Cynthion pcap
stay idle. A two-second idle smoke found Apple Internal Keyboard / Trackpad and
Dell KB216 interfaces, with the Dell producing only zero reports. A 5s
integrated idle smoke verified the all-keyboards log flows into the classifier
beside the Dell monitors, Cynthion pcap, session event monitor, and LED
keepalive. This makes the next attended baseline able to distinguish
wrong-keyboard typing from a true Dell/Cynthion input-path failure.
The unlocked 2026-05-11T02:07Z repeat
(`20260511T020718Z-p-green-dell-physical-asdf-enhanced-correlation`) passed
that baseline. The classifier returned `KEY_REPORT_BASELINE_PASS` and
`ready_for_phone_cynthion_baseline=yes`; Dell raw HID had 98 nonzero reports,
parsed Dell HID values had 27 nonzero changes, all-keyboards saw 98 nonzero
Dell reports and zero non-Dell reports, session events saw 23 keydowns, and
the Cynthion pcap had 98 nonzero endpoint-1 input payloads. The pcap payloads
included boot-keyboard `a/s/d/f` reports. This validates the P-GREEN Cynthion
known-host analyzer path and moves the workstream from laptop-host baseline
debugging to a planned stock Android phone-side keyboard attach. It still does
not satisfy LLP 0120 D6 gates by itself.
The first stock Android phone-side attach series
(`20260511T021328Z-p-green-stock-android-phone-side-dell-keyboard-attach`) put
P-GREEN stock Android on Cynthion TARGET C with the Dell keyboard on TARGET A
for 90-second captures, then restored P-GREEN to build-machine ADB. Initial
attach, USB-C re-seat/orientation, and analyzer `--power preserve` variants all
had `records=0`. Interpret this as a below-enumeration physical/role/VBUS
result, not a HID-layer result. The next phone-side attempt should change only
one remaining physical variable at a time, such as cable/adapter choice into
TARGET C, attach timing, or a known OTG hub/adapter that stock Android already
accepts. The attended wrapper
`scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh` now
codifies that loop: preflight P-GREEN ADB and the selected analyzer, capture
with a named `--changed-variable`, summarize the pcap, and require P-GREEN to
return to build-machine ADB before the run is considered cleanly closed. Its
default analyzer speed is `full`, matching the passing Mac/Dell baseline rather
than silently repeating the stock Android `auto`/high-speed zero-packet setting.
Follow-up hardening at `2026-05-11T03:42Z` made this wrapper poll direct ADB
during the capture window. It now records `physical_transition_observed` and
labels a missed move as `phone_host_result=NO_PHYSICAL_TRANSITION_OBSERVED`,
separate from `phone_host_result=ZERO_PACKET_AFTER_PHONE_MOVE` when the phone
really left the direct cable but still produced no captured bus traffic.

2026-05-11 N-SILVER ADB/device-mode note: the topology that recovered Silver
ADB through Cynthion was `CONTROL -> build-machine`, `TARGET C -> build-machine`,
and `TARGET A -> N-SILVER`. That is the inverse problem from a phone-host
keyboard capture: the build machine is the USB host and Silver is the Android
USB device. It is valid evidence that the Cynthion path can pass N-SILVER ADB,
but it must not be interpreted as a phone-host keyboard or HID result. The
selected N-SILVER analyzer (`2a3a4adf30c460de`) listed analyzer protocol `0`
in this state, and the current selected headless helper refused capture/AUX
dry-runs with `analyzer gateware is older than this helper supports: protocol
0`. Resolve or explicitly account for that helper/gateware mismatch before
using N-SILVER for analyzer captures.
Follow-up at `2026-05-11T02:30Z` restored the N-SILVER Cynthion to analyzer
protocol `1` by selecting hardware serial `ZQOKKKKMGJJVCIBAEA3FSOQN74` and
running the analyzer bitstream. The P-GREEN Cynthion was restored as well.
Fresh N-SILVER capture/AUX dry-runs were guarded, and a power-preserving
capture during serial-pinned `adb -s 00339362A000940 get-state` recorded live
bus tokens. This closes the protocol-0 helper mismatch for the current
bitstream, but it still proves only the ADB/device-mode inline path, not
phone-host keyboard/HID behavior.
Follow-up at `2026-05-11T02:42Z` added
`scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh` for
the first N-SILVER stock Android phone-host attach attempt. The wrapper starts
from the stable pass-through topology (`CONTROL -> build-machine`,
`TARGET C -> build-machine`, `TARGET A -> N-SILVER`), records the one physical
variable changed during the run, captures only under `--execute`, and requires
restoring that pass-through topology afterward. Its readiness and dry-run
passed, including an operator-confirmed pre-capture check. This wrapper can
produce attach/enumeration evidence for the phone-host path, but if the capture
reaches HID key-report interpretation, a same-analyzer known-host keyboard
baseline remains required before treating those reports as strong D6 input
proof.
Follow-up at `2026-05-11T03:12Z` added
`scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh` for
that same-analyzer known-host baseline. It keeps the phone as separate
build-machine ADB evidence, puts this Mac on TARGET C and the known keyboard on
TARGET A, serial-selects the N-SILVER analyzer, and reuses the Mac HID/event
correlation helper. Its dry-run selected the N-SILVER analyzer, saw N-SILVER
ADB on the build machine, compiled the local monitors, and did not start a
capture.
Follow-up at `2026-05-11T03:45Z` removed a naming footgun from that reuse: the
shared Mac/Cynthion correlation helper now accepts neutral `CYNTHION_SERIAL`
and keeps `P_GREEN_CYNTHION_SERIAL` only as a backward-compatible fallback. The
N-SILVER wrapper uses the neutral name and dry-ran with
`cynthion_serial=2a3a4adf30c460de`, but the Mac remained locked, so attended
execution still requires operator unlock/focus plus physical TARGET C/TARGET A
setup.
Follow-up at `2026-05-11T04:27Z` made the N-SILVER known-host wrapper print
machine-readable capture/restore topology fields. Normal readiness blocked
again on Mac lock state, while a check-only `--allow-locked` validation
confirmed analyzer `2a3a4adf30c460de`, N-SILVER ADB `device`, and the
topology fields without starting capture. Follow-up at `2026-05-11T04:32Z`
added `scripts/print-n-silver-cynthion-operator-handoff.sh`, a read-only
operator handoff generator for the N-SILVER known-host baseline. The generated
packet records the exact physical topology, command, success/invalid signals,
restore state, current Mac-lock blocker, and N-SILVER D6 audit status; it does
not start a capture or run phone commands.
Follow-up at `2026-05-11T04:52Z` added a local execute confirmation guard to
the N-SILVER known-host wrapper. `--execute` now requires
`--confirm-topology n-silver-known-host-topology-ready`, and the wrapper exits
before Cynthion, ADB, fastboot, capture, or phone access if that token is
missing. This keeps the stable restored pass-through topology from being
captured accidentally as if it were the known-host baseline. The handoff
generator and compact status summarizer now surface the required token.
Follow-up at `2026-05-11T05:15Z` added
`scripts/watch-n-silver-known-host-readiness.sh`, a no-capture readiness
watcher for unattended waits. It only invokes the known-host wrapper with
`--check-ready`, records `safe_mode=check_ready_only`, `execute_used=no`, and
`topology_confirm_used=no`, and stops when the safe readiness gate reaches the
operator-confirmed execute state. The fixture test makes a fake runner fail if
the watcher ever passes `--execute` or `--confirm-topology`. A live one-poll
run remained blocked at Mac lock/focus. This watcher is a handoff/readiness
artifact only; it is not keyboard, phone-host, or D6 evidence.
Follow-up at `2026-05-11T05:20Z` added
`scripts/summarize-n-silver-known-host-readiness-watch.sh`, a read-only compact
status surface for the latest readiness-watch summary. It reads only existing
summary files and does not run ADB, fastboot, Cynthion capture, Packetry,
bitstream switches, phone commands, or the readiness wrapper itself.
Follow-up at `2026-05-11T06:39Z` added an active-watch duplicate guard to the
same N-SILVER readiness watcher. A second concurrent launch exits as
`already_running` with rc `4` before polling. A foreground one-poll run still
reported `BLOCKED_MAC_LOCKED`; detached watcher launches from the API execution
environment were reaped before they wrote summaries, so long unattended
readiness watches should be started from a normal durable shell. This remains a
handoff/readiness surface only, not Cynthion capture, keyboard, phone-host, or
D6 evidence.

2026-05-11 P-GREEN device-mode diagnostic note: after comparing the N-SILVER
topology with P-GREEN's D6-relevant phone-host topology, a P-GREEN wrapper was
added as `scripts/run-p-green-cynthion-adb-inline-attended.sh`. It mimics the
N-SILVER direction (`CONTROL -> build-machine`, `TARGET C -> build-machine`,
`TARGET A -> P-GREEN`) and records whether P-GREEN ADB appears through the
Cynthion inline path. This is useful for separating inline cable/Cynthion
issues from phone-host Type-C/VBUS/role issues, but it is explicitly not D6
keyboard evidence because P-GREEN is acting as a USB device, not the USB host.
The first two executes at `2026-05-11T03:10Z` and `2026-05-11T03:12Z` never
observed P-GREEN leaving direct build-machine ADB path `usb:4-2`; treat those
as missed physical-transition attempts, not an inline Cynthion failure. The
same `2026-05-11T03:42Z` hardening now makes this wrapper print live
`still_direct_adb` hints, record `physical_transition_observed`, and classify
that case as `diagnostic_result=NO_PHYSICAL_TRANSITION_OBSERVED`.
Follow-up at `2026-05-11T03:59Z` extended the P-GREEN readiness checker to
record the direct ADB USB sysfs identity before a move. The current direct
path is `usb:4-2` / `/sys/bus/usb/devices/4-2`, `18d1:4ee7`, `Google Pixel 10
Pro XL`, serial `63180DLCQ000AN`, speed `5000`. Future attended moves should
make that identity disappear before interpreting Cynthion capture results.
Follow-up at `2026-05-11T04:21Z` added machine-readable Diagnostic A/B
`move_from`, `move_to`, success, invalid, and zero-packet signal fields to the
readiness output so the operator handoff can be generated from evidence instead
of prose.
Follow-up at `2026-05-11T04:24Z` added
`scripts/print-p-green-cynthion-operator-handoff.sh`, which generates
read-only Markdown handoff packets from that readiness output for Diagnostic A
and Diagnostic B. The latest packets name the direct P-GREEN USB identity,
destination Cynthion target port, command, success signal, invalid signal, and
current D6 audit status; they do not start capture or run phone commands.
Follow-up at `2026-05-11T04:32Z` split the readiness fields so Diagnostic B
has its own preflight and physical-topology requirements in the status output,
and the handoff generator reads the selected diagnostic's fields. This keeps
the optional device-mode inline check from being accidentally treated as the
D6-relevant phone-host topology.
Follow-up at `2026-05-11T04:36Z` added those selected topology requirements
to the generated handoff packet body under `Before Starting`, so the operator
can confirm the pre-capture wiring before the capture window opens.
Follow-up at `2026-05-11T04:39Z` aligned the P-GREEN stock Android
phone-host wrapper with the device-mode wrapper by launching the Cynthion
capture process before printing `capture_window=START`. The operator move
signal should now occur after capture startup for both Diagnostic A and
Diagnostic B.
Follow-up at `2026-05-11T04:42Z` added selected diagnostic move/restore
timing fields to the readiness output and generated handoff packets. The
packet now states to move only after `capture_window=START` and restore to
direct build-machine USB/ADB after `capture_window=END`.
Follow-up at `2026-05-11T04:46Z` refreshed the P-GREEN D6 completion audit
with the reviewed rootfs bundle mirrored locally. The audit remains incomplete:
the bundle review passes, but the remaining on-phone display, keyboard,
kernel/PID1, persistence, recovery, reproduction, and evidence-control gates
are still gaps. The P-GREEN audit wrapper now labels its objective
`p_green_single_device_d6`, while the shared P-MUSTANG default remains
`porcelain_single_device_d6`.
Follow-up at `2026-05-11T04:55Z` refreshed the read-only P-GREEN readiness and
Diagnostic A/B handoff packets after the N-SILVER topology comparison.
P-GREEN remained direct ADB on `usb:4-2`, analyzer `293784df30c460de` remained
present, both diagnostic preflights were ready, and D6 stayed incomplete with
25 gaps. This records the current recommendation: run Diagnostic A first only
to isolate device-mode inline Cynthion behavior; continue to treat Diagnostic
B as the D6-relevant phone-host keyboard path.
Follow-up at `2026-05-11T05:00Z` added explicit execute confirmation guards to
both P-GREEN attended wrappers. Diagnostic A now requires
`--confirm-topology p-green-diagnostic-a-topology-ready`; Diagnostic B requires
`--confirm-topology p-green-diagnostic-b-topology-ready`. Missing confirmation
exits locally before lock acquisition, remote checks, or capture startup, and
the generated handoff packets surface the required token.
Follow-up at `2026-05-11T05:08Z` reran the P-GREEN D6 completion audit after
that guard. It still returned `FAIL_D6_INCOMPLETE`, `pass_count=6`, and
`gap_count=25`; the guard improves the next Cynthion run's safety but does not
satisfy display, keyboard shell input, rootfs readback, persistence, recovery,
reproduction, or evidence-control D6 gates.
Follow-up at `2026-05-11T05:16Z` recorded the operator-facing consequence of
the N-SILVER topology comparison. The build-machine-on-CONTROL-and-TARGET-C
layout is advantageous because Linux is both Cynthion control host and USB host
for an Android device-mode pass-through test. P-GREEN should mimic it only as
Diagnostic A to isolate Cynthion/cable/device-mode behavior; it remains the
inverse role from D6, where P-GREEN must be the USB host on TARGET C and the
Dell keyboard must be the device on TARGET A.
Follow-up at `2026-05-11T06:21Z` clarified the P-GREEN run card after a
waiting-state readiness recheck. `diagnostic_a_preflight_ready=yes` and the
topology confirmation token are explicitly software/start guards, not proof
that the bench is physically wired. The token should be used only after the
operator checks CONTROL, TARGET C, TARGET A, and P-GREEN direct USB/ADB cable
state; P-GREEN still moves to TARGET A only after the wrapper prints
`capture_window=START`.
Follow-up at `2026-05-11T07:31Z` made that distinction machine-readable in the
P-GREEN readiness checker and handoff generator. Diagnostic A and B now emit
`preflight_scope=software_only` and `physical_topology_confirmed=no` until an
attended wrapper is started from an operator-confirmed topology. The refreshed
handoff packets surface those fields before the cable move instructions.
Follow-up at `2026-05-11T07:39Z` added
`scripts/summarize-p-green-cynthion-handoff-status.sh`, a read-only compact
status helper for the latest generated P-GREEN Diagnostic A/B handoff packet.
It reports the same expected-negative state without probing hardware:
software preflight is ready, but `physical_topology_confirmed=no`, so the next
action remains operator topology confirmation rather than capture startup.
Follow-up at `2026-05-11T07:46Z` refreshed the live P-GREEN readiness and
generated handoff packets. P-GREEN remained direct ADB on `usb:4-2`, the
selected Cynthion remained visible in analyzer mode, no local lock was present,
and both Diagnostic A and B still reported software-only preflight readiness
with `physical_topology_confirmed=no`. This did not run capture or move
cables; it only refreshed the operator packet paths.
Follow-up at `2026-05-11T08:11Z` reran the P-GREEN D6 completion audit and
refreshed the Diagnostic A/B handoff packets again. The audit remained
`FAIL_D6_INCOMPLETE` with `pass_count=6` and `gap_count=25`; the missing gates
are still the on-phone D6 proof items rather than Cynthion handoff mechanics.
The refreshed handoffs continue to report `physical_topology_confirmed=no`.
Follow-up at `2026-05-11T08:18Z` fixed stale Diagnostic A dry-run wording that
still described TARGET A as P-GREEN before capture. The wrapper now keeps the
pre-capture topology and capture-window move separate in dry-run output and
run summaries, and a static test guards that operator-facing text. This matters
because two earlier Diagnostic A executes were invalid missed-move attempts.
Follow-up at `2026-05-11T08:32Z` ran the guarded P-GREEN Diagnostic A execute
after operator topology confirmation. The capture started and the operator was
prompted after `capture_window=START`, but the direct ADB poll still saw
P-GREEN on `usb:4-2` for the full capture window. The wrapper classified the
run as `diagnostic_result=NO_PHYSICAL_TRANSITION_OBSERVED`, with
`physical_transition_observed=no`, `inline_adb_seen=no`, and `records=0`.
P-GREEN restored to direct build-machine ADB and the selected analyzer stayed
visible. This is another missed or wrong-cable transition, not evidence that
the P-GREEN inline Cynthion path failed. The next repeat needs positive
physical identification of the P-GREEN direct cable corresponding to Linux
path `usb:4-2` before the capture starts.

## Phone Safety Rules

Before any phone run, re-read LLP 0126 and identify the physical host and serial. Do not run unqualified `adb` or `fastboot` on `build-machine`, where Pixel and Nothing may both be visible.

Cynthion does not authorize riskier flashing. It is a diagnostic tool layered on top of the existing D4 route:

- Pixel remains no destructive writable-rootfs work until its persistence/recovery decision exists.
- Nothing persistent installed-mode work remains governed by existing Pink/Clear/Silver recovery rules.
- If a Cynthion topology requires unusual power injection, stop and document the proposed wiring before connecting a phone.

## Integration With D4 Payloads

The best Cynthion result is a bounded next payload action:

- "no reset appears" -> test a named VBUS/source/role action;
- "reset appears but no descriptors" -> test DWC3/xHCI/device connection handling;
- "descriptors/configuration complete but no polling" -> test HID driver/input binding;
- "polling and key reports complete but no screen change" -> test evdev selection and stage0 input loop;
- "normal keyboard fails but Facedancer keyboard works" -> simplify the final D4 keyboard topology or reproduce the descriptor shape with a real keyboard/microcontroller;
- "stock Android works inline but stage0 does not" -> compare the exact first divergence with LLP 0128 static findings.

Do not make more than one phone-side change per Cynthion-informed run unless the capture proves the actions are inseparable.

## Near-Term Plan When Cynthion Arrives

1. Bring up Cynthion on the local Mac first, then optionally on `build-machine`.
2. Capture a laptop-host + known-keyboard baseline in Packetry.
3. Run Facedancer keyboard emulation against a laptop and confirm typed output.
4. Capture stock Pixel Android with the known keyboard/hub if the inline topology is physically workable.
5. Run the Pixel D4 screen-only ladder or next D4 candidate with Cynthion inline or as Facedancer diagnostic keyboard.
6. Repeat the useful mode on Nothing/Clear once the Pixel workflow is proven.
7. Write a clean finding note and one candidate D4 payload delta.

## Stop-Loss

Stop using Cynthion for a lane when:

1. the phone physically cannot be cabled through Cynthion without changing the topology too much to interpret;
2. the failure is clearly above USB enumeration and better debugged inside stage0 evdev/shell code;
3. a simpler phone-side probe already gives the same answer;
4. another lane proves USB keyboard input with a normal keyboard.

## Done Criteria

This LLP is done when one of these is true:

1. Cynthion identifies the first missing USB milestone and that finding unlocks a D4 keyboard-input payload.
2. Cynthion proves that USB enumeration works and the remaining blocker is stage0 input consumption.
3. Cynthion proves that the active lane is blocked below USB enumeration, and LLP 0120/0128 route the next work to a named Type-C/VBUS/xHCI action.
4. Cynthion is ruled out as useful for the current topology, and the reason is recorded.
