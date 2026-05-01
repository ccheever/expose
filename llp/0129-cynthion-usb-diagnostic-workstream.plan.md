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

