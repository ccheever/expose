# Phone Control Rig — Contractor Job Description

This file contains the applicant-facing job listing and internal reviewer
notes for hiring a freelance hardware maker to build Phone Control Rigs
based on [LLP 0131](../llp/0131-device-control-rig-workstream.plan.md).
For public posts, use the section from **Build 8 device-control fixtures**
through **How to apply**; do not include the internal context section.

LLP 0131 started as a one- or two-rig plan. This job description is the
current hiring scope: eight rigs, using the same core technical design,
with separately priced optional USB-C handoff/instrumentation and
touchscreen-actuation proposals.

---

## Build 8 device-control fixtures (4 Nothing-default + 4 Pixel-default, ~$15–22K base)

I'm hiring a hardware maker to build **eight small, fixed mechanical
rigs** that let a host computer remotely operate Android phones for
low-level operating system bring-up. This is a small-batch build of a
specified design: camera capture, physical button actuation, and
host-controlled USB re-enumeration. Repeatability, tidy wiring, and clear
handoff docs matter more than inventing a novel mechanism.

The base build includes only safe legacy USB re-enumeration. I also want
serious applicants to price, or at least design for, an optional **USB-C
keyboard handoff / instrumentation module**. That module is important for
future work because some tests need the phone to move repeatably between a
build/control host and a powered hub with a USB keyboard. If you are not
comfortable designing safe USB-C switching, still leave mechanical space,
mounting holes, strain relief, and a documented cable path so the module
can be added later without rebuilding the camera/button fixture.

The split is **4 Nothing-default rigs** and **4 Pixel-default rigs**.
"Default" means the installed cradle at handoff, the label, and the final
checkout photo. It is not a hardware fork. All eight rigs are mechanically
identical, and each ships with both cradle inserts so any rig can run
either phone shape via a 30-second cradle swap.

### What it is

A flat plate (~120 × 200 mm) that holds one Android phone in a fixed
cradle, with:

- A **USB UVC webcam on a lockable arm** pointing at the screen, plus
  dimmable fill/ring light. Capture is host-side; the rig does not handle
  image data. The camera/lighting must produce readable saved images of
  small bootloader/recovery-style text without autofocus hunting. Capture
  should work through standard host tools such as `ffmpeg`, not a
  vendor-only capture app. Focus may be locked with whatever UVC/vendor
  tool is appropriate; document the exact procedure.
- **3 micro-servos** pressing power, vol-up, and vol-down through silicone
  tips, driven by a **Raspberry Pi Pico (RP2040)** that exposes one
  USB-CDC serial endpoint to the host. SG90s are fine if they reliably
  press through the silicone tip; if not, use a metal-gear servo in the
  same form factor (~3 kg-cm). Either is in budget. Servo throw must be
  mechanically limited so the tips cannot hit the screen or overdrive the
  side buttons. **Servos must be powered from a dedicated 5V/2A+ rail
  (USB-PD trigger or DC barrel jack)**, not from the Pico's USB rail.
- A **host-controlled legacy USB re-enumeration path** so the host can
  make the phone disappear and reappear as a USB device. The default part
  is a Yepkit YKUSH3 or equivalent switchable USB hub, mounted and cabled
  as part of the rig. The switch/hub is a separate USB device controlled
  by a host helper script; it is not driven by the Pico.
- The USB switching requirement is **legacy USB2 re-enumeration only**.
  This is not a USB-C detach/attach simulator, not a CC-line interposer,
  and not a Power Delivery test tool. A switchable hub may cycle ordinary
  downstream VBUS/data as part of the re-enumeration path; do not claim
  that proves USB-C attach, role, CC, or PD behavior. The exact power/data
  topology must be documented and explicitly approved before phones are
  connected. No custom USB-C cable hacks or exposed backpower paths.
- A **USB expansion area** on the base plate: leave room, mounting holes,
  cable exits, and strain relief for an optional USB-C handoff module,
  powered hub/keyboard path, inline USB-C power/PD meter, and/or USB
  analyzer such as Cynthion. This provision is part of the base build even
  if you do not bid the optional USB-C module.
- A **3D-printed cradle insert per phone shape**: one for Nothing Phone
  (4a) Pro, one for Pixel 10 Pro XL. Inserts are interchangeable; the
  actuator and camera geometry stays fixed. Cradle swap should take ~30
  seconds without realigning the camera or actuator block.

All eight rigs are mechanically identical and standalone: each has its own
Pico, camera, USB switch/hub, lighting, cabling, and physical rig label.
I can provide dimensions, photos, cases, dummy shells, or loaner/stand-in
phones as needed; you do not need to already own the target phones.

### Scope (deliverables)

1. **8× assembled rigs**, each with: base, lockable camera arm,
   manual-focus-capable UVC webcam (Logitech Brio 4K / MX Brio or
   approved equivalent), Pi Pico, 3× servos (SG90 or metal-gear
   equivalent), USB switch/hub (YKUSH3 default unless we approve an
   alternative), ring light, **both cradle inserts** (Nothing 4a Pro +
   Pixel 10 Pro XL), tidy strain-relieved wiring, and clear labels
   (`rig-001` through `rig-008` or similar).
2. **3D-printed cradles** for Nothing (4a) Pro and Pixel 10 Pro XL: 8 of
   each insert, 16 total. Deliver the printed inserts, STLs, and editable
   source files in Onshape / Fusion / FreeCAD. Use PETG/ABS/ASA or a
   similarly durable material unless we approve otherwise. Do not print
   the full batch of 16 inserts until the first Nothing and Pixel fit
   checks are explicitly approved. I need the right to modify and reprint
   the cradle files for internal use after handoff.
3. **Pi Pico firmware** in C / Arduino or MicroPython exposing a
   line-oriented serial protocol:
   - Every command returns `OK` or `ERR <reason>`. For `press`, `OK`
     should mean the actuator(s) completed the timed press and released.
   - `id` returns a unique rig identity string and includes
     `usb=legacy-data`. Put a unique serial number in firmware; if your
     firmware stack can set a unique USB-CDC descriptor serial, do that
     too. Do not hardcode phone serials.
   - `press <button> <ms>` and `press <button>+<button> <ms>` support
     timed single-button and chord holds. Button names are `power`,
     `volup`, and `voldown`.
   - `release all` always releases all actuators. `status` reports
     actuator state, configured safe positions, watchdog state, firmware
     version, and uptime.
   - Reject any chord containing all three buttons unless the command
     includes an explicit `unsafe` token, e.g.
     `press power+volup+voldown 1000 unsafe`.
   - Reject any press/chord duration over 30 s. If USB disconnects or the
     firmware watchdog trips while any actuator is engaged, release all
     actuators within 5 s. Document the expected client behavior; it is OK
     if the host script must keep the serial port open until `OK`.
4. **Host-side helper scripts / documented CLI paths** for:
   - `usb data off` / `usb data on` against the chosen hub/switch. This
     can call the vendor tool directly. The command name stays `usb data`
     for compatibility, but the README must state exactly what the chosen
     hub/switch does to downstream data and VBUS.
   - One repeatable saved-image capture command for the camera, suitable
     for acceptance photos.

   You do not need to build the final host daemon, run-integrated
   screenshot pipeline, `adb`, `fastboot`, or lab automation. Document
   which OSes you personally tested and the expected tool path for Linux,
   macOS, and Windows where known.
5. **Short README / handoff folder** containing: pinout, schematic (PDF or
   KiCad/EasyEDA project), mechanical alignment notes, servo calibration
   procedure, cradle-swap verification procedure with a concrete tolerance
   (for example, calibration photo of screen + actuator-tip alignment),
   USB topology diagram, power-rail diagram (servo power, Pico power, and
   how phone charging behaves during USB cycling), base-plate USB expansion
   area dimensions and mounting pattern, BOM with vendor links, camera
   focus-lock procedure, build/flash instructions, serial-number
   provisioning steps, and photos of the finished rigs.
6. **Source code in a repo I can clone** (GitHub fine; private invite
   acceptable) for firmware and helper scripts. Deliver under MIT or a
   similar permissive license; you can keep a copy for your portfolio.
7. **Per-rig checkout sheet** listing rig ID, default cradle, firmware
   version, camera/focus check, button-actuation check, USB re-enumeration
   check, watchdog check, and any known deviations.

### Acceptance criteria

There are two acceptance layers:

- **Contractor-side checkout before shipping:** performed with a supplied
  or approved Android test phone, a target-phone case/dummy shell for fit,
  a calibration target, or a simple physical button test jig where
  appropriate.
- **Final target-phone acceptance at handoff:** performed against our
  actual Nothing Phone (4a) Pro and Pixel 10 Pro XL units. This catches
  target-specific cradle and button-tolerance issues.

For contractor-side checkout, each rig should pass:

- `id` returns a unique-per-rig identity string over USB-CDC and reports
  `usb=legacy-data`.
- The camera helper produces saved JPGs where small high-contrast phone
  text or a provided calibration target is readable from the file alone.
  Final bootloader/recovery readability is checked on our actual phones at
  handoff.
- All three actuators (`power`, `volup`, `voldown`) move cleanly through
  their calibrated stroke, press a real phone button or physical test
  switch, and cannot overtravel into the screen or chassis.
- On the first reviewed rig, a two-button chord hold (for example,
  `press power+voldown 8000`) is demonstrated on an actual Android phone
  that supports that combo, using a target insert or approved temporary
  test insert if needed. The remaining rigs must pass the same
  electrical/servo motion checks and match the frozen mechanical geometry.
- A three-button chord is rejected unless explicitly marked `unsafe`.
- `usb data off` / `usb data on` is observable on the host via `lsusb`,
  `ioreg`, Device Manager, or the chosen hub's own tool: the attached
  device disappears and reappears as a USB device. This is only a legacy
  USB re-enumeration test; no one should claim it proves USB-C
  detach/attach, CC behavior, or PD behavior.
- The approved USB topology is safe: no exposed backpower path, no
  improvised USB-C wiring, and documented behavior for whether phone
  charging is interrupted during a data cycle.
- The watchdog and `release all` behavior pass the documented test.
- Cradle inserts swap in under 30 seconds without moving the camera arm or
  actuator block, and the verification photo stays within the stated
  framing/alignment tolerance.
- A completed checkout sheet exists for the rig.

Acceptance is per-rig. We'll batch acceptance into checkpoints so a defect
found on rig 3 can be rolled into rigs 4–8 before they're built.

Final target-phone acceptance happens at handoff. Include one normal
fit-tuning loop after the first target-phone review: if a cradle is
slightly off or an actuator misses our specific units, reprint/rework the
affected parts once and re-test at no extra labor cost. Beyond one normal
revision cycle, further changes are billed at your hourly rate.

**Warranty:** 30 days from handoff for workmanship defects or early
hardware failures under normal use, such as a failed solder joint, dead
Pico, or failed servo. You provide the replacement part and shipping; I
install field-replaceable parts unless we agree the rig needs to come back
to you. Consumables such as silicone tips are excluded.

### Materials & money

- **Materials at cost (~$420 per rig, ~$3.4K total for 8 rigs before
  shipping/tax).** I prefer to ship parts directly to your address from
  Amazon / Adafruit / Yepkit so there's no out-of-pocket on your side;
  you send me the BOM and I order. If you'd rather order yourself, I'll
  wire you the approved materials budget upfront and you forward receipts.
- **Labor target: ~$11.5–18.5K for the batch** (about $1.4–2.3K per rig
  on average). Small-batch economies of scale apply: the first unit costs
  more than the copies. Open to T&M ($60–100/hr) or fixed-price.
- **Total base project: ~$15–22K** including materials, before
  shipping/tax. Touchscreen actuation, if awarded, is separate.
- **Payment milestones are for labor.** Proposed split: 25% on kickoff
  after BOM/topology approval, 25% after rig 1 checkout, 25% after rigs
  2–4 checkout, 25% on full handoff. Materials are reimbursed or purchased
  separately at cost. Adjustable if you have a strong preference.
- **Approvals turnaround:** I aim to respond within 24h on equivalent-part
  requests, BOM review, schematic review, and milestone sign-off. If I
  block you for more than 48h, the schedule extends. USB topology, first
  target-cradle fit, and batch-print approval require explicit sign-off.

### Optional bonus deliverable: touchscreen actuation

Outside the base scope, but actively wanted: **a touchscreen actuation
subsystem** that lets a rig perform single taps, and ideally swipes, at
host-specified screen coordinates on the cradled phone. Do not include
this in the base quote unless you are bidding it as a separate line item.

I expect touch to start as R&D, not as a surprise requirement on all 8
rigs. Useful bid shapes:

- **One-rig touch prototype:** roughly **+$5–15K** for the first working
  unit, depending on mechanism, accuracy, and reliability.
- **Production add-on for the fleet:** quote the prototype price plus the
  incremental per-rig parts/labor to roll it onto the other 7 rigs. Total
  fleet add-on (prototype + 7 production copies) can reach **~+$25K above
  the base build** if the result is reliable and cheap to replicate.

Please price touch separately as a prototype number and a fleet-rollout
number rather than blending it into the base eight-rig quote.

If you're interested, send a short proposal alongside your base bid
covering:

- The actuation principle (capacitive tip on a 2-axis gantry, pneumatic
  finger, conductive elastomer pad array, etc.).
- The accuracy you can realistically hit (target: ±2 mm at any screen
  coordinate, 95th percentile).
- The protocol verbs you'd add (`tap <x> <y>`, `swipe <x1> <y1> <x2>
  <y2> <ms>`, etc.) and whether they live in Pico firmware or a host
  wrapper.
- A rough BOM-cost estimate per rig.
- Whether the touch subsystem is removable / retrofittable on the base
  rig later, or has to be designed in from day one.

The base build does **not** depend on touch. If touch is not your
specialty, just bid the base scope. Skipping touch does not hurt your
base-build bid.

### Optional bonus deliverable: USB-C keyboard handoff / instrumentation

Also outside the base scope, but likely more important than touch for
low-level phone bring-up: **a USB-C handoff module** that can route the
phone between:

- a build/control host path used for `adb`, `fastboot`, and probe booting;
  and
- a powered hub/keyboard path used when the phone is supposed to act as a
  USB host and receive physical keyboard input.

This is not the same as the base YKUSH-style USB re-enumeration path. The
handoff module must be safe for USB-C power/role behavior. A naive relay or
Y-cable that can backfeed a host, hub, or phone is not acceptable.

Useful bid shapes:

- **Design-for-later only:** included in the base build. Reserve physical
  space and cable exits, document the intended route, and make sure the
  camera/buttons/cradle will not need redesign when the USB-C module is
  added.
- **One-rig prototype:** a working handoff module on one rig, priced
  separately. It can use an approved commercial USB-C switch/KVM/dock,
  purpose-built interposer, or other safe topology if the CC, VBUS,
  orientation, ESD, and backpower behavior are documented.
- **Fleet rollout:** incremental price to add the proven handoff module to
  the other 7 rigs.

If you bid this, include:

- The switching topology and exact parts. State whether the design is
  true USB-C/CC-aware route switching, a commercial USB-C switch/KVM/dock
  integration, or something else.
- How the phone, build host, powered hub, keyboard, and optional analyzer
  are connected in each state. Include an ASCII diagram if possible.
- What protects against backpower and unsafe source/source connections.
- Whether cable orientation is fixed, selectable, or irrelevant to your
  design, and how the orientation is documented for repeatable runs.
- Whether the downstream hub can be power-cycled independently.
- What the host can command: for example `usb route control-host`,
  `usb route powered-hub-keyboard`, `hub power cycle`, and `usb observe`.
- What the rig can observe directly: selected route, hub power state,
  VBUS voltage/current, attached analyzer presence, timestamps, etc.
- Where an inline USB-C power/PD meter or analyzer can be inserted without
  recabling the fixture.
- Whether you can include or mount a simple programmable HID keyboard
  device. A Pico/Teensy HID board is fine; Cynthion/FaceDancer support is
  a bonus, not a base requirement.

Cynthion is useful as an analyzer or fake keyboard once the phone has
become USB host. It is not, by itself, the safe USB-C switching element.
If you know Cynthion, include how you would mechanically mount it and
route its control port; if you do not, just leave an analyzer insertion
point.

Acceptance for a USB-C handoff prototype would include:

- A known host routed through the powered hub enumerates a real keyboard.
- The same path can include the analyzer/fake-HID insertion point without
  changing the phone cradle or camera position.
- Switching back to the control-host path reacquires the expected USB
  device on the host.
- Hub power cycle is observable and does not backfeed the control host.
- All route changes are timestamped and can be correlated with a camera
  screenshot.
- The documentation clearly says what claims the design supports and does
  not support: USB2 re-enumeration, full USB-C detach/attach, power/role
  observation, downstream HID enumeration, etc.

### Out of scope

- USB-C Power Delivery analysis, CC-line interposing, or claims about true
  USB-C cable detach/attach in the **base** build. Legacy USB
  re-enumeration is the base target. A separately quoted USB-C handoff
  module may include CC-aware switching or a commercial USB-C switch/KVM
  topology if it is documented and explicitly approved.
- Bus-level USB capture, Cynthion integration, `adb` / `fastboot`
  automation, OS bring-up scripts, or the final lab daemon in the base
  build. Analyzer mounting/insertion points are requested; full analyzer
  integration is optional.
- Screen capture over USB-C video out. Use the camera for every phone
  state.
- Touchscreen actuation, unless separately awarded as the optional bonus
  deliverable above.

### Skills

- 3D mechanical design and printing; FDM is fine if the shipped parts are
  durable and repeatable.
- Soldering through-hole boards, perfboard wiring, and strain relief.
- Embedded firmware on the Raspberry Pi Pico.
- Comfortable with USB-CDC and a small line-oriented serial protocol.
- Comfortable sanity-checking USB hub/switch wiring and documenting what
  is, and is not, being switched.
- Comfortable repeating a settled design 8 times without quality drift.
- For the touch bonus: precision motion (linear actuators, gantries,
  hobby CNC) and capacitive-touchscreen-friendly tip design.

### Timeline

- **Target: ~3 weeks** from kickoff for the 8-rig base build after BOM,
  USB topology, and first cradle geometry are approved. If a realistic
  solo schedule is 4–5 weeks, still bid it and say so.
- **Checkpoints:** first rig around day 7 for design review before
  building the remaining 7; rigs 2–4 around day 14; rigs 5–8 around day
  21 if the 3-week schedule is realistic.
- Do not batch-print all 16 cradle inserts or lock the final cable
  topology before the first-rig review and explicit approvals.
- Bay Area / LA preferred for in-person handoff. Remote-only is OK if you
  ship the rigs assembled, insured, and packed to survive parcel/freight
  handling. Shipping is reimbursed at cost.
- Touch subsystem timeline is separate and negotiable.

### How to apply

Reply with:

1. A similar fixture or batch-build you have done: one photo of the
   **finished wiring** and two sentences describing what it did.
2. Your firmware approach for the Pico: C, Arduino, or MicroPython, and
   why.
3. Your proposed **power topology** in two or three sentences: where
   servo power comes from, how the phone is charged or not charged during
   USB re-enumeration, and what protects the Pico USB rail from servo
   current spikes. The USB switch itself is YKUSH3 unless you propose an
   equivalent.
4. Your hourly rate or fixed-price quote for the 8-rig base build, your
   expected timeline, and your preferred materials-purchase mechanic
   (you order, or I ship parts to you).
5. Which OSes you can personally test for the Pico, camera, and USB hub
   helper: Linux, macOS, Windows.
6. Optional: your proposal for the touchscreen actuation subsystem if you
   want to bid on it. Skip if not interested; it does not affect the base
   bid.
7. Optional: your proposal for the USB-C keyboard handoff /
   instrumentation subsystem, or a note saying you will only reserve
   space for it in the base build. Skip the implementation bid if USB-C
   switching is not your specialty.

---

## Internal context (do not send to applicants)

- The rig design lives in
  [LLP 0131 — Device Control Rig Workstream](../llp/0131-device-control-rig-workstream.plan.md).
  Use that as the authoritative spec when reviewing applicant proposals.
  The LLP's quantity and "touch is out of scope" language are superseded
  by this job description; its architecture, USB caveats, per-device
  notes, and safety sections still apply.
- Phasing: applicants are being asked to deliver R0 + R1 + R3 of the LLP
  (camera, buttons, both cradles) across eight copies. R2 is narrowed to
  legacy USB re-enumeration using an approved host-controlled hub/switch
  and a small helper script for the base build. R2b USB-C handoff is now
  an optional add-on request: prefer a serious one-rig prototype bid if
  the applicant has real USB-C/power experience; otherwise require
  design-for-later mechanical provisions on every base rig. The LLP's
  host daemon, `adb`/`fastboot` automation, and evidence pipeline
  integration remain explicitly out of scope.
- **Volume bump from 2 → 8 rigs is intentional.** It supports up to four
  concurrent default rigs per phone shape and gives flexibility to
  reassign any unit as a loaner/spare because every rig ships with both
  cradle inserts. It is not a promise that eight active benches already
  exist or that all 8 rigs are needed simultaneously on day one.
- Allocation: 4 rigs Nothing-default, 4 rigs Pixel-default; both cradles
  ship with every rig so any unit can host either phone via swap.
  Default-cradle assignment is a labeling/checkout convenience, not a
  hardware difference.
- Per-host placement: TBD — most likely 1 rig per active build/test host,
  with leftover rigs as cold spares or loaners. Do not commit applicants
  to specific hostnames.
- A possible Rig 3 for the Mac / Clear unit is now subsumed by the larger
  fleet.
- After kickoff, point the contractor at LLP 0131 sections "Architecture",
  "Per-Device Notes", and "Safety And Failure Modes". Do not give them
  full repo access; their work product is mechanical, electronic,
  firmware, USB-helper, and camera-capture-helper only, with no touch on
  the OS bring-up code paths.
- For acceptance criteria testing: send the contractor a $50–100 used
  Android or a loaner if needed so they can validate camera, button, and
  USB behavior before shipping. Also consider sending commercial cases or
  dummy shells for Nothing and Pixel fit checks before they print the
  batch. Final acceptance happens on our test units at handoff.
- **Touchscreen bonus:** actively wanted but not blocking. The base fleet
  ships regardless. If a serious touch proposal comes in, consider
  funding a one-rig prototype first ($5–15K), then deciding whether to
  roll it onto the remaining 7 once it works. The applicant-facing math
  should stay as prototype plus fleet-rollout budget, not a confusing
  per-rig bounty.
- **USB-C handoff bonus:** higher priority than touch for D6. The minimum
  base requirement is physical provision for later add-on. A strong bid
  should explain CC/VBUS/backpower behavior in plain terms and should not
  rely on custom USB-C cable hacks. Prefer commercial, documented
  switching/analyzer components over clever bare relays.
