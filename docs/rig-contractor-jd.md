# Phone Control Rig — Contractor Job Description

A self-contained job description for hiring a freelance hardware maker to
build the Phone Control Rigs specified in
[LLP 0131](../llp/0131-device-control-rig-workstream.plan.md). Paste this
into Hackaday Jobs, Upwork, an Expo network post, or hand directly to a
maker.

---

## Phone Control Rig — 2-rig build, ~2 weeks, ~$2–3K labor each

I'm hiring someone to build **two small, fixed mechanical rigs** that let a
host computer remotely operate Android phones for low-level operating
system bring-up. The design is done and the parts budget is set — I need
someone competent and tidy to build it.

### What it is

A flat plate (~120 × 200 mm) that holds an Android phone in a fixed
cradle, with:

- A **USB webcam on a gooseneck arm** pointing at the screen (host-side
  capture; the rig does not handle image data).
- **3 micro-servos** pressing power, vol-up, and vol-down through silicone
  tips, driven by a **Raspberry Pi Pico (RP2040)** that exposes one
  USB-CDC serial endpoint to the host.
- A **Yepkit YKUSH3 software-switchable USB hub** in the data path so the
  host can toggle the phone's USB connection programmatically.
- A **3D-printed cradle insert per phone shape** — one for Nothing Phone
  (4a) Pro, one for Pixel 10 Pro XL. Inserts are interchangeable; the
  actuator and camera geometry stays fixed. Cradle swap is ~30 seconds.

Both rigs are mechanically identical; they live on different host
machines.

### Scope (deliverables)

1. **2× assembled rigs**, each with: base, gooseneck arm, webcam (Logitech
   MX Brio), Pi Pico, 3× SG90 servos, YKUSH3, ring light, both cradle
   inserts, all wiring tidy and labeled.
2. **3D-printed cradles** for Nothing (4a) Pro and Pixel 10 Pro XL — STLs
   delivered alongside the printed parts, source files in
   Onshape / Fusion / FreeCAD (your choice; source files included).
3. **Pi Pico firmware** in C / Arduino or MicroPython exposing a
   line-oriented serial protocol with these verbs:
   - `id` → returns rig identity string
   - `press <button> <ms>` and `press <button>+<button> <ms>` for chord
     holds
   - `usb data off` / `usb data on` (drives YKUSH3 over its USB protocol;
     a small host-side daemon wrapper is acceptable if cleaner — flag
     the choice early)
   - `release all`, `status`
   - Hardcoded watchdog: any single press > 30 s, or host disconnect
     > 5 s, releases all actuators.
4. **Short README** in the delivered handoff folder: pinout, mechanical
   alignment notes, how to recalibrate servo throw, BOM with vendor
   links, and a photo of the finished rig.

I will provide the parts budget upfront (~$420 per rig in materials,
~$840 for both rigs); buy from Amazon / Adafruit / Yepkit. No exotic
sourcing required.

### Out of scope

- Touch input on the screen (no robot finger).
- USB-C Power Delivery / CC-line interposing — legacy USB2 data
  switching is fine for this build.
- Anything past camera + buttons + USB toggle.

### Skills

- 3D mechanical design and printing (FDM is fine).
- Soldering through-hole boards, perfboard wiring.
- Embedded firmware on the Raspberry Pi Pico.
- Comfortable with USB-CDC and a small line-oriented serial protocol.

### Timeline & budget

- **2 weeks** from kickoff. Rig 1 delivered in ~10 days; Rig 2 a few
  days later.
- **$2–3K labor per rig** + materials at cost. Open to T&M
  ($60–100 / hr) or fixed-price.
- Bay Area / LA preferred for in-person handoff; remote-only is OK if
  you ship the rigs assembled.

### How to apply

Reply with:

1. A similar fixture or rig you have built — one photo and two
   sentences describing it.
2. Your firmware approach for the Pico — C or MicroPython, and why.
3. Your hourly rate or fixed-price quote for the two-rig build.

---

## Internal context (do not send to applicants)

- The rig design lives in
  [LLP 0131 — Device Control Rig Workstream](../llp/0131-device-control-rig-workstream.plan.md).
  Use that as the authoritative spec when reviewing applicant proposals.
- Phasing: applicants are being asked to deliver R0 + R1 + R3 of the LLP
  (camera, buttons, both cradles). R2 (USB switching) is included as a
  drop-in YKUSH3 with a thin protocol verb; the LLP's full CC-aware
  interposer design is explicitly out of scope.
- Rig 1 lives on `build-machine` (Linux) and serves the Silver Nothing
  and Pixel 10 Pro XL via cradle swap.
- Rig 2 lives on the Windows bench (`DESKTOP-L4B2E3H`) and serves the
  Pink Nothing.
- A possible Rig 3 for the Mac / Clear unit is deferred until Clear
  physically lands here.
- After kickoff, point the contractor at LLP 0131 sections "Architecture",
  "Per-Device Notes", and "Safety And Failure Modes". Do not give them
  full repo access; their work product is mechanical, electronic, and
  firmware only, with no touch on the OS bring-up code paths.
