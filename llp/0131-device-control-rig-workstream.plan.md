# LLP 0131: Device Control Rig Workstream

**Type:** Plan
**Status:** Draft
**Systems:** Hardware, Tooling, Operations, Device Support, Recovery
**Author:** Charlie Cheever / Claude
**Date:** 2026-05-01
**Revised:** 2026-05-04
**Related:** LLP 0107, LLP 0114, LLP 0116, LLP 0120, LLP 0123, LLP 0126, LLP 0129, LLP 0130, LLP 0132, docs/run-capsule.template.yaml, docs/nothing-phone-4a-pro-pink-windows-bench.md, docs/pixel-display-path-decision.md

## Summary

This LLP defines a small physical rig — a "device KVM" — that gives an agent two capabilities the existing toolchain cannot cover:

1. **Visual screen capture** of the phone in *any* state, including states where `adb` and `fastboot` cannot help (boot animation, bootloader/fastboot UI, recovery, EDL, brick screens, no-handoff payload UI).
2. **Physical button control** for power, volume-up, and volume-down — including chord holds (e.g. `power + vol-down` for fastboot entry, long-hold force power-off) — without a human in the loop.

Two additional capabilities make the rig actually useful for our workflow:

3. **USB switching where safe** so the agent can force USB2 re-enumeration or, with a CC-aware interposer, simulate cable detach/attach on the phone's primary USB-C port.
4. **Deterministic, agent-friendly control protocol** over a single USB serial port from the host that owns the phone.
5. **Optional D6 USB handoff instrumentation** so a rig can repeatedly move the phone between the build/control host and the powered hub/keyboard topology, timestamp that transition, and observe whether the phone actually becomes a USB host/source and enumerates HID input.

The rig is per-phone-shaped but mechanically generic. The same design covers Nothing Phone (4a) Pro (Pink, Silver, Clear) and Pixel 10 Pro XL with only a 3D-printed cradle swap. It is complementary to LLP 0129 (Cynthion) and LLP 0132 (USB daemon trace oracle): Cynthion observes the *bus*; the trace oracle observes stock software ordering; this rig observes and drives the *human surfaces*. Together they collapse the "phone did nothing" failure space and give LLP 0130 a concrete path for promoting some attended runs to semi-attended.

## Why This Matters

Most of the recent D4/D6 evidence loss (LLP 0120, LLP 0123, the Pixel after-DRM and Nothing typec-phy runs) ends the same way:

- a payload runs;
- stage0 either succeeds, fails silently, or visibly hangs;
- `adb`/`fastboot` is unreachable because the device is in a state we put it in;
- we have to physically walk to the device to read the screen and press a button combination to recover;
- the recovery is recorded as "operator pressed power + vol-down for 10 s, observed bootloader screen at ~12 s" — narrative, not capture.

This costs us in three ways:

1. **Latency.** Every probe that lands the phone in a non-`adb` state requires a human round-trip even when the agent is fully driving the build/probe pipeline.
2. **Coverage.** Tests that *would* be useful — e.g. "does stage0 reach the D4 keyboard prompt within 8 s of cold boot from charged state?" — are not run because there is no automated way to capture the answer.
3. **Evidence quality.** Operator-narrated screen state is the weakest evidence we collect. A timestamped image at T+8.0 s is far better than "I think the display lit up around 8 seconds."

The rig closes that loop. It does not need to be production-quality robotics; it
needs to be reliable enough that, after the relevant phase is validated for a
specific host and cradle, an agent can run a probe, capture screen state at
known intervals, drive recovery via buttons, and confirm recovery via screen
capture again without a human standing at the bench.

## Scope And Non-Goals

### In scope

- Screen capture by external camera (USB UVC webcam pointed at the phone display).
- Button actuation for power, volume-up, volume-down, both single-press and chord-hold.
- Switched-USB control on the phone's primary USB-C port, limited to either legacy USB2 data switching or a validated CC-aware USB-C interposer.
- A D6 handoff module, if built, that routes the phone's USB-C connection between the build/control host and a powered hub/keyboard path with CC/VBUS/backpower behavior documented.
- Mounting, strain relief, and timestamp hooks for optional USB analyzers such as Cynthion, a USB-C power/PD meter, and a programmable HID keyboard.
- A single agent-facing serial control protocol covering all of the above.
- Physical mounts that keep the phone in fixed alignment relative to the camera, with replaceable cradles per device shape.
- Per-host integration: the rig lives on the host that owns the phone (LLP 0126), and is addressed through a stable serial-port name on that host.

### Out of scope

- Touch input on the screen. We are not building a robot finger that taps coordinates. This is safe for the current Pixel/Nothing recovery flows because the documented bootloader/recovery paths are power plus volume buttons; booted Android can still use `adb shell input`. If a future target requires touch for recovery, that is a separate workstream.
- Full USB-C Power Delivery protocol analysis in the base rig. That belongs to a dedicated PD analyzer. A D6 handoff module should still expose a safe place to insert one and should at least log VBUS voltage/current if practical.
- Bus-level USB observation in the base rig. That is LLP 0129 (Cynthion). The rig should, however, make Cynthion insertion mechanically and electrically practical in the keyboard leg.
- Screen capture via DP Alt Mode / USB-C video out. Pixel may support it; Nothing (4a) Pro almost certainly does not. Camera capture is uniformly available across both, in every device state, so we standardize on it.
- A production "lab" with N rigs and orchestration. We are building one rig that proves the design, then a second one if the first earns its keep.
- Replacing the human for actually unbricking a phone. The rig drives the human-surface controls; QFIL/EDL/`NothingFlashTool` workflows still need a human host for the recovery itself.

## Architecture

The rig is a fixed mechanical assembly with four subsystems. The camera and USB
enumeration watcher are host-side through the daemon; the button actuators and
any approved USB switch are driven by one microcontroller exposing one USB-CDC
serial endpoint to the host.

### Mechanical

- Aluminum or 3D-printed base plate, ~120 mm x 200 mm.
- Adjustable arm (gooseneck or articulated) carrying the camera 100–150 mm above the phone screen, perpendicular.
- Phone cradle: device-specific 3D-printed insert that locks the phone in a known position. Inserts are interchangeable; the actuator/camera geometry stays fixed.
- Diffuse LED ring or side-fill light around the camera to defeat OLED moiré and reflections without blowing out the highlights. White, ~5000 K, dimmable.
- Side-mounted actuator block aligned to the phone's right edge (power) and the volume-button edge (left for Pixel, varies for Nothing — the cradle handles the offset).

### Subsystem 1: Camera

- USB UVC webcam with manual focus and decent macro range. Reference: Logitech Brio 4K or equivalent. ~$100. Manual focus is non-negotiable; autofocus oscillates over OLED text.
- Connects directly to the host's USB, *not* through the microcontroller. Capture is host-side via `v4l2-ctl` / `ffmpeg` (Linux), `imagesnap` / `ffmpeg` (macOS), or `ffmpeg` with DirectShow (Windows).
- The rig's serial protocol exposes a `screenshot` command that the host-side daemon implements by triggering the host's local camera capture. This keeps image data off the microcontroller but still lets the agent issue a single uniform command.

### Subsystem 2: Button actuators

Three independent actuators: power, vol-up, vol-down. Two viable options, picked per-build:

- **Micro-solenoids (5 V or 12 V push-type, ~10 mm stroke).** Pros: instant action, mechanically simple. Cons: noisy, can hit hard, need a proper soft tip.
- **Micro-servos (SG90-class) with a printed cam.** Pros: gentler, controllable end-position. Cons: slower (~150 ms to engage), more parts.

Default to servos for the first build — gentler on the phone, and "press" timing of 50–150 ms is fine for everything we need. Each actuator carries a silicone or rubber tip so it meets the button face squarely without scratching.

Each actuator wires through a small driver (MOSFET for solenoids, direct PWM for servos) to a Raspberry Pi Pico or equivalent RP2040 board. The Pico exposes one USB-CDC serial endpoint; Linux/macOS should need no special driver, and Windows CDC behavior is verified in R0 before the Pink rig is built.

### Subsystem 3: Switched USB

USB switching is useful, but it is the riskiest part of the rig because USB-C
attach and role state live on the CC pins, not just VBUS and D+/D-. R2 must not
ship a naive "VBUS plus D+/D- relay" and call it a cable reinsertion.

There are two acceptable R2 designs:

1. **Legacy USB2 re-enumeration only.** The rig switches USB2 D+/D- while CC and
   power remain stable through a known-safe adapter or hub topology. This can
   kick `adb`/`fastboot` enumeration, but it is not evidence of USB-C detach,
   attach, PD negotiation, or role switching.
2. **CC-aware USB-C interposer.** The rig uses an off-the-shelf USB-C switch,
   mux, or purpose-built interposer that handles CC1/CC2, orientation, VBUS
   rating, backpower prevention, ESD protection, and fail-open behavior. This
   is the only design allowed to claim "unplug/replug" or role-transition
   equivalence.

If the first build needs USB switching quickly, use design 1 and label every run
capsule accordingly. Do not use it for D4 Type-C/PD conclusions. If D4 needs
true detach/attach or source/sink role evidence, build design 2 and validate it
against a sacrificial USB-C device before putting a phone in the loop.

For D6, there is a third design target. It can be implemented in the first
hardware batch or left as a mechanically provisioned add-on, but the base plate
should reserve space and strain relief for it:

3. **D6 keyboard handoff module.** The rig routes the phone-side USB-C cable
   between two known paths: `control-host` and `powered-hub-keyboard`. The
   `control-host` path is the ordinary build host used for `adb`, `fastboot`,
   or `fastboot boot`. The `powered-hub-keyboard` path is a powered hub with a
   fixed keyboard and, optionally, a programmable HID device or Cynthion
   analyzer in-line. This design must be CC-aware or use an approved commercial
   USB-C switch/KVM/dock topology whose CC, orientation, VBUS, and backpower
   behavior are documented. It must fail open, avoid host-to-hub backfeed, and
   allow hub power cycling independent of phone button actuation.

The D6 handoff module is not allowed to claim "keyboard failed" unless it can
also say which layer was observed: phone stayed sink/device, VBUS/source was
absent, root hub never appeared, downstream hub never enumerated, HID interface
never appeared, or HID reports appeared but the payload did not consume them.
That distinction can come from a mix of phone-side sysfs, host-side logs,
screen text, Cynthion/Packetry traces, and a simple USB-C power/PD logger.

Useful commands after the design is chosen:

- `usb data off; usb data on` - re-enumerate USB2 data without changing CC or
  power, only in the legacy design.
- `usb detach 3000; usb attach` - full CC-aware detach/attach, only in the
  CC-aware design.
- `usb route control-host` - connect the phone to the build/control host.
- `usb route powered-hub-keyboard` - connect the phone to the powered hub and
  keyboard path.
- `hub power cycle 1000` - power-cycle only the downstream powered hub, if the
  D6 handoff module supports it.
- `usb observe` - report whatever the rig can directly observe: selected route,
  hub power state, VBUS voltage/current, analyzer presence, and timestamp of the
  last route change.

The phone's "real" host USB cable plugs into the rig's host-side connector; the
rig's phone-side USB-C plugs into the phone. The run capsule must state whether
the USB path is absent, legacy USB2-only, CC-aware detach/attach, or D6
keyboard handoff.

### Subsystem 3b: USB observation and programmable input

Cynthion is valuable, but it is not the switching element. Treat it as an
optional analyzer or fake-HID endpoint that sits on the `powered-hub-keyboard`
leg after the phone has actually become host/source.

Recommended rig provisions:

- A short, strain-relieved analyzer insertion point between the phone/handoff
  module and the downstream keyboard path.
- Room and power for Cynthion or another USB 2.0 high-speed analyzer, with the
  analyzer control port connected to the same host that records rig evidence.
- A very simple programmable HID keyboard option. This can be Cynthion via
  FaceDancer, a Pico/Teensy HID board, or another known-good HID device. The
  point is to type deterministic strings without relying on a human keyboard
  after enumeration is proven.
- A real physical keyboard remains in the topology. The fake keyboard removes
  variability; it does not replace the final D6 proof that a normal USB-C
  keyboard path can produce characters.
- All USB observations should be timestamped against screenshot captures and
  payload logs. "Switch happened at T+60.2 s, VBUS rose at T+60.5 s, root hub
  appeared at T+61.1 s, HID descriptor at T+61.8 s, screen counter changed at
  T+62.0 s" is the target evidence shape.

If the first contractor cannot build the handoff module safely, still require
the base rig to leave physical room, mounting holes, cable exits, and a wiring
diagram so the module can be added without replacing the camera/button fixture.

### Subsystem 4: Microcontroller and protocol

- RP2040 (Pi Pico). USB-CDC over the Pico's native USB. No external USB-serial adapter needed.
- Single firmware exposes a line-oriented ASCII protocol. Each command is one line; each response is one or more lines terminated by `OK` or `ERR <reason>`.

Example session:

```text
> id
rig=expose-rig-001 fw=0.1.0 actuators=power,volup,voldown usb=legacy-data
OK
> press power 100
OK
> press power+voldown 3000
OK
> usb data off
OK
> usb data on
OK
> status
power=released volup=released voldown=released usb_data=on usb_mode=legacy uptime_ms=482113
OK
```

Screenshot is host-side, not Pico-side, but the host's daemon presents it as if it were one of the rig's verbs:

```text
> screenshot
path=/var/lib/expose-rig/captures/20260501T184422Z.jpg sha256=...
OK
```

The daemon also owns host enumeration waits. The Pico cannot know whether macOS,
Linux, or Windows has reacquired `adb`, `fastboot`, a UVC camera, or a Cynthion
process. The daemon should therefore expose verbs such as:

```text
> wait_usb fastboot 30000
state=present serial=00339362A000940 elapsed_ms=8421
OK
```

Without a `wait_usb` or equivalent host-side watcher, agents will fall back to
fragile `sleep N` gaps after relay actions. R2 is not complete until the daemon
can wait for device-present, device-gone, `adb`, and `fastboot` states on the
host that owns the phone.

## Per-Device Notes

The mechanical cradle and the actuator-arm offsets differ per device. The rest of the rig is identical.

### Nothing Phone (4a) Pro (Pink / Silver / Clear, all `A069P` / `FroggerPro`)

- Three units, identical chassis, three colors. One cradle insert covers all three.
- Bootloader entry: `power + vol-down`, held from cold boot.
- Recovery entry: `power + vol-up`, held from cold boot.
- EDL `9008` recovery is host-driven (LLP 0113 / Windows bench) — the rig does not need a special button combo for it.
- Pink lives on the Windows bench; the rig must work over Windows USB-CDC. R0 verifies that `usbser` is sufficient on `DESKTOP-L4B2E3H` before Pink rig hardware is replicated.
- Silver and Clear can share one rig if it lives on `build-machine` / this Mac; the cradle is the same physical insert.

### Pixel 10 Pro XL (`mustang`, Tensor G5)

- Single unit (`58160DLCQ001ZL`), attached to `build-machine`.
- Bootloader entry: `power + vol-down`, held from cold boot.
- Recovery entry: navigate from bootloader, no separate chord.
- Pixel has DP Alt Mode and could in principle stream a clean digital screen capture — but only when booted far enough to negotiate it. The whole point of this rig is to capture the states where that negotiation has not happened. Stay on camera capture; do not bifurcate.

### Cradle interchange

Each cradle is a printed shell with:

- a recess matching the phone outline;
- aligned holes/slots that bring the actuator tips to the power and volume buttons at known offsets;
- a fixed clearance window over the screen so the camera always sees the same rectangle;
- a routed channel for the rig's phone-side USB-C cable to enter from the bottom edge.

Cradle swap is a 30-second operation: lift, swap insert, drop the next phone in. The actuators do not move; only the insert geometry changes.

## Agent Workflow

The rig is meant to be addressed the same way the agent already addresses `adb` and `fastboot`: the host that owns the phone also owns the rig, and the rig is identified by a serial-port path plus the phone serial it is currently cradling.

A typical agent-driven session for the silver Nothing on `build-machine`:

```sh
ssh build-machine
export ANDROID_SERIAL=00339362A000940
export FASTBOOT_SERIAL=00339362A000940
export EXPOSE_RIG=/dev/serial/by-id/usb-Pico-rig-silver-001

# Boot phone into fastboot from cold.
expose-rig "$EXPOSE_RIG" press power+voldown 3000
sleep 3
expose-rig "$EXPOSE_RIG" screenshot > /tmp/fastboot-entry.jpg
fastboot -s "$FASTBOOT_SERIAL" devices

# Run the probe payload, capture screen at intervals.
fastboot -s "$FASTBOOT_SERIAL" boot probe.img
last=0
for t in 2 5 8 12; do
  sleep $((t - last))
  expose-rig "$EXPOSE_RIG" screenshot > /tmp/payload-t${t}.jpg
  last=$t
done

# Force-recover: long power hold, then bootloader entry.
expose-rig "$EXPOSE_RIG" press power 12000
sleep 3
expose-rig "$EXPOSE_RIG" usb detach 3000
expose-rig "$EXPOSE_RIG" wait_usb gone 10000
expose-rig "$EXPOSE_RIG" usb attach
expose-rig "$EXPOSE_RIG" press power+voldown 3000
expose-rig "$EXPOSE_RIG" wait_usb fastboot 30000
```

The agent can execute this end-to-end only after the relevant rig phases are
validated for that host, device, cradle, and USB-switch design. Captures land in
a known directory and are referenced from evidence files the same way `dmesg` or
`fastboot getvar` outputs are today.

## Bill Of Materials (per rig)

Approximate, USD, sourced consumer-grade:

| Item | Notes | Cost |
|---|---|---:|
| Logitech Brio 4K (or equivalent UVC webcam) | Manual focus required | $100 |
| Camera arm / gooseneck mount | Magnetic base preferred | $20 |
| LED ring light, dimmable | ~5000 K, USB powered | $15 |
| Raspberry Pi Pico (RP2040) | USB-CDC native | $5 |
| 3 x SG90 micro-servos | One per button | $10 |
| Servo cams + silicone tips | Printed + cut | $5 |
| USB2 data switch or CC-aware USB-C interposer | R2 design choice; naive relay is not acceptable for USB-C detach | $20-80 |
| Optional D6 handoff module | CC-aware route to control host or powered hub/keyboard; analyzer-ready | TBD |
| Optional USB analyzer / fake HID | Cynthion or simple programmable HID; not required for base R0/R1 | TBD |
| Optional USB-C power/PD logger | Inline voltage/current/role evidence for handoff runs | TBD |
| USB-C cables, short, known-good | One host-side, one phone-side | $15 |
| Aluminum or printed base + cradle | Per-device cradle inserts printed | $20 |
| Misc wiring, screws, perfboard | | $10 |
| **Total** | | **~$220-280** |

Two rigs (one for `build-machine`, one for the Windows bench) covers the entire current fleet. A third for this Mac when the Clear unit is attached is optional.

## Implementation Phases

### Phase R0: Camera and host-enumeration proof

- One USB webcam on a gooseneck, pointed at the silver Nothing on `build-machine`.
- Host-side capture script that returns a JPG path on demand.
- Run one existing D4 probe end-to-end and confirm the camera captures the same screens an operator would have read.
- Hard readability bar: from saved JPGs alone, without looking at the phone, the operator must correctly transcribe every bootloader, fastboot, recovery, and payload-screen string currently used as a proof or recovery signal. If OCR is used, the acceptance test is recovery of the exact expected strings for the known bootloader/fastboot screen plus the probe label.
- Host prerequisite: plug a bare RP2040/Pico into `build-machine`, this Mac, and the Windows bench (`DESKTOP-L4B2E3H`) and confirm USB-CDC enumeration plus line echo before ordering or building the Windows/Pink rig.
- Topology paper check: before printing the first base, decide whether this mechanical design is one phone slot with swappable cradles or a multi-slot fixture. Default remains one Pico per rig and one phone slot per rig unless the paper check shows a two-slot base would not compromise camera/button alignment.
- Goal: prove the screen-capture path and host USB-CDC substrate are good enough before spending on actuators. If the camera cannot meet the hard readability bar, the rig is not viable as designed and the lighting/optics need a redesign before continuing.

### Phase R1: Buttons

- Add the Pico + 3 servos + the firmware skeleton.
- Cradle for Nothing (4a) Pro printed first (3 phones share it).
- Validate `press power 100`, `press power 12000`, and `press power+voldown 3000` against the silver unit.
- Goal: reproduce the bootloader-entry recovery the human currently does, end-to-end from an agent shell.

### Phase R2: Switched USB

- Choose either the legacy USB2 data-only design or the CC-aware USB-C interposer design from Subsystem 3. Record the choice in the rig ID and run capsule.
- Validate the switch path against a sacrificial USB-C device or ordinary laptop peripheral before connecting a phone.
- Validate only the claims the chosen design actually supports: USB2 re-enumeration for the legacy design; detach/attach and role-sensitive behavior only for the CC-aware design.
- Confirm the host daemon can wait for device-gone, device-present, `adb`, and `fastboot` events after switch actions. R2 is not complete if follow-up commands rely on fixed sleeps.

### Phase R2b: D6 keyboard handoff module

- Add or validate the `control-host` / `powered-hub-keyboard` route switch.
- Validate against sacrificial USB-C devices first: a laptop/host as device,
  a phone that is not part of the D6 fleet if available, then the sacrificial
  lane phone named in the board.
- Add a powered hub, fixed keyboard, hub power-cycle control, and optional
  programmable HID.
- Add Cynthion or another analyzer insertion point if available. The rig can
  pass R2b without Cynthion only if it logs enough phone-side and power-side
  state to distinguish "never became host/source" from "host/source but no HID."
- Acceptance: a known USB host routed to the hub enumerates the keyboard; the
  same host routed through the analyzer/fake-HID path sees deterministic HID
  reports; switching back to `control-host` reacquires the expected host-side
  USB device; all route changes are timestamped with screenshots.

### Phase R3: Pixel cradle

- Print the Pixel 10 Pro XL cradle.
- Validate the same R1/R2 capabilities against the Pixel.

### Phase R4: Second rig for the Windows bench

- Replicate hardware only after R0's bare-Pico Windows CDC test passes. Validate against the pink Nothing under Windows and confirm the host-side daemon runs under Windows.

### Phase R5: Integration into evidence pipeline

- Standardize where captures land (`/var/lib/expose-rig/captures/...` or repo-relative artifact dir).
- Add a small wrapper that the existing probe scripts can call: "capture screen at T+0/T+2/T+5/T+8/T+12 s and stash under the run's evidence dir."
- Add the minimum viable host daemon: serial command wrapper, screenshot capture, host USB enumeration watcher, run-log writer, and evidence-directory integration. Budget 1-2 focused implementation days for the first useful version.
- Update LLP 0126 with rig serial/port info per host.

Each phase is independently useful. R0 alone gives us hands-off screen evidence during operator-driven runs. R1 alone gives us hands-off recovery. The full chain only matters once we want fully agent-driven probe sessions.

## Safety And Failure Modes

- **Stuck actuator.** A servo that fails in the engaged position must not be able to hold a button indefinitely. Firmware enforces a hard ceiling — any single press request over 30 s is rejected; an emergency `release all` is always honored; the watchdog releases all actuators if the host disconnects for more than 5 s.
- **Force-press damage.** Servo throw is mechanically limited by the cradle geometry; the actuator cannot reach the screen. Tip material is silicone, not metal.
- **Accidental factory reset.** Some chord holds (notably `power + vol-up + vol-down`) can trigger destructive flows. The protocol allows arbitrary chord syntax but the firmware refuses any chord that includes all three buttons simultaneously unless an explicit `unsafe` flag is set in the same command. The agent never sets it without an explicit reason recorded in the run log.
- **USB switching during writes.** Cutting data mid-`fastboot flash` or mid-EDL transfer corrupts state. The agent protocol does not block this — that is the host's responsibility — but the rig records every USB-state change with a timestamp in its own log so post-hoc evidence shows whether a relay actuation overlapped a write.
- **USB backpower / role conflict.** The D6 handoff path must not connect a
  powered hub, build host, and phone in a way that lets one source backfeed
  another. The safe states are explicit route selections, not passive Y-cables.
  Any design that cannot explain CC, VBUS, shield/ground, ESD, and fail-open
  behavior is rejected before a phone is connected.
- **False keyboard conclusions.** A failed D6 handoff run must say what failed.
  "Keyboard did not work" is not enough. The evidence must distinguish route
  selection, power/source role, root-hub creation, downstream hub enumeration,
  HID enumeration, and payload event consumption as separate layers.
- **Camera blocking or drifting off the screen.** The camera arm is on a gooseneck and can be moved; its position is not mechanically enforced. Each session starts with a reference screenshot of the empty cradle or known bootloader screen and compares framing against a stored reference. If screenshots are blank, blurred, or shifted outside tolerance, the agent reports the drift rather than retrying blindly.
- **Cradle mismatch.** A Pixel placed in a Nothing cradle would put the actuators on the wrong buttons. The agent's pre-run check should always: (a) confirm the rig's reported `id` matches the device-cradle pairing the run expects, and (b) take one screenshot before any actuation and confirm the visible UI matches the expected device.

## Open Questions

1. **Which R2 switch design is actually needed?** If current work only needs host re-enumeration, legacy USB2 data switching is enough and safer. If the work needs attach/role/PD claims, build the CC-aware interposer and validate it separately.
2. **Should the first contractor build R2b or only provision for it?** D6 would
   benefit from the handoff module now, but a bad USB-C switch is worse than no
   switch. If the contractor is strong mechanically but weak on USB-C, require
   the base rig to reserve space and contract the handoff module separately.
3. **Should the rig integrate with Cynthion?** Both are USB devices on the same host. They are independent today and probably should stay that way, but LLP 0132 may need synchronized "screenshot at scenario boundary" or "screenshot at bus reset" triggers.
4. **One rig per device or one rig with swappable cradles?** Default plan above is one rig with swappable cradles, because it is cheaper and the cradle swap is fast. R0 includes a paper check before the mechanical base freezes; later contention can still justify a second rig.
5. **Touch input later?** If we ever need to script taps in the bootloader UI on a phone whose volume rocker is dead, a single solenoid-driven stylus could be added. Defer until that need is real.

## Relationship To Other LLPs

- **LLP 0126 (Machine and Device Landscape).** This rig lives on the same hosts that own the phones. Adding a rig to a host means adding a serial-port stanza to LLP 0126 and noting which cradle is currently installed.
- **LLP 0129 (Cynthion USB Diagnostic Workstream).** Bus-side observation; complementary. Cynthion answers "did the host send a SETUP packet?"; this rig answers "what was on the screen 200 ms after we held power+vol-down?"
- **LLP 0130 (Pre-Cynthion D4 Work Queue).** The rig is the concrete instrumentation that can promote some 0130 attended runs to semi-attended. Promotion is not automatic; the run capsule must name the validated rig phase and the exact recovery/observation path it replaces.
- **LLP 0132 (USB Daemon Trace Oracle Workstream).** The rig provides precise scenario-boundary automation for `hub_attach`, `key_press`, and recovery captures. Until the rig exists, those scenarios remain attended because they require cable movement, keypresses, or visual confirmation.
- **LLP 0120 (Fastest Path to D6 On-Device Shell).** Most of the runs that motivate this rig are the D4 keyboard / display / no-handoff probes that LLP 0120 sequences.
- **LLP 0123 (Silver Safe Bring-Up).** Silver is the natural first phone for the rig because it is the lowest-stakes target on the most controllable host (`build-machine`).
- **LLP 0107 / LLP 0114.** Nothing fleet identity and pink-unit operations; the rig changes nothing about identity, only adds a new accessory per host.
