# LLP 0136: Most Plausible Nothing Phone Launch Attempt

**Type:** Research
**Status:** Draft
**Systems:** Product, Boot, Display, Telephony, Camera, Power, Distribution, Operations, Legal
**Author:** Charlie Cheever / Claude / Codex
**Date:** 2026-05-03
**Revised:** 2026-07-25
**Related:** LLP 0058, LLP 0059, LLP 0083, LLP 0091, LLP 0103, LLP 0104, LLP 0107, LLP 0113, LLP 0118, LLP 0120, LLP 0122, LLP 0125, LLP 0126, LLP 0128, LLP 0129, LLP 0132, LLP 0133, LLP 0134, LLP 0135, LLP 0141, LLP 0144, docs/d6-on-device-shell-demo.md, docs/nothing-phone-4a-pro-display-path-decision.md, docs/nothing-phone-usb-host-static-findings.md, docs/nothing-rootfs-target-decision.md

> **Direction reconciliation (2026-07-25; Active LLP 0141):** The device,
> launch-channel, and subsystem-risk research below remains useful. Its
> app-platform premise is revised: Exact is the primary UI/app foundation,
> Exact Native is the preferred no-JavaScript system-UI substrate to
> investigate under Draft LLP 0144, and Expo/React Native is a conditional
> compatibility tier only for releases that activate and prove that claim.

## Why this document exists

Across the repo we have detailed plans for individual gates: D6 (LLP 0120),
the Pink Windows recovery path (LLP 0113), the rootfs target (the Nothing
rootfs decision doc), the vendor-HAL learning workstreams (LLP 0128 / LLP
0129 / LLP 0132 / LLP 0133), and the device fleet (LLP 0107). What we do
*not* have is a single document that says, end-to-end, what the most
plausible attempt to *launch* Expose on a Nothing Phone actually looks like.

This LLP is that document. It is intentionally a Research document, not a
Plan or Decision. The path it sketches is a long shot at the 2026-05-04
snapshot; the point of writing it down is to keep one coherent picture of the
best attempt we can currently describe, so individual workstreams can be
evaluated against whether they advance that picture or not.

When the picture changes — a workstream walls, a partnership opens, an
upstream driver lands, a chipset choice is forced by hardware availability —
this document should be revised in place rather than tombstoned. The role
is "best current synthesis," not "frozen plan."

## Current thesis (2026-05-04)

The best launch attempt is **Nothing-family Qualcomm first**, with the current
Nothing Phone (4a) Pro as the concrete developer and learning device. That is
not the same as saying the retail launch SKU must be this exact 2026-Q1 phone.
The commercial SKU may need to move to a successor if D6, modem, power, camera,
and legal work push the calendar into 2028-2029. What should transfer is the
architecture: unlockable Nothing hardware, Qualcomm `SM7750`-family bring-up,
MSM DRM/SDE, Adreno/Mesa, QMI/QRTR modem work, and a recovery/install posture
the project can explain honestly.

The most plausible first public shape is **hybrid**: a small controlled batch
of pre-flashed developer/reference devices plus a flashable ROM for owners of
the same hardware. Pure self-install is the fastest engineering path but leaves
firmware and support claims weak. Pure pre-load is the strongest product shape
but depends on an OEM/reseller and licensed firmware path that does not exist
yet.

Three facts dominate prioritization:

1. D6 is necessary but only proves ownership of the hardware path; it says
   nothing about being a phone.
2. The post-D6 product risk is the modem/power/camera trio from LLP 0091, not
   further polish of the demo path.
3. A launch that cannot explain firmware redistribution, emergency calling,
   carrier limits, and recovery is not a launch; it is a research drop.

The path most likely to work is therefore not "finish D6, then start product."
It is: finish D6 while starting low-risk stock-oracle and business-path work
that can answer the post-D6 blockers earlier. The phone should not run risky
post-D6 payloads before D6, but the repo can still collect stock baselines,
write installer/firmware tooling, build test harnesses, and start relationship
discovery.

## What "launch" means in this document

A *launch* on a Nothing Phone is one of:

1. **Self-install ROM.** A downloadable, signed Expose image that an
   end-user can flash onto a retail Nothing Phone (4a) Pro (or successor
   `FroggerPro`-class device), via a documented procedure that does not
   require service tooling, EDL programmers, or a Windows host.
2. **Pre-loaded device.** Expose ships from the factory or from an authorized
   reseller, on hardware that is either Nothing-branded or Nothing-derived,
   with carrier-acceptable telephony behavior and an honest commercial
   support story.
3. **Hybrid: developer device + flashable ROM.** Expose provides a small
   batch of pre-flashed devices (sold direct or through a partner) plus a
   flashable image for users who already own the same hardware.

All three options produce a phone someone can use as their primary device.
None of them is "an internal demo" — D6 (LLP 0120) is that. Launch is
strictly downstream of D6, but the shape of D6 constrains launch: the native
boot, display, input, storage, and recovery architecture that wins D6 becomes
the first launch-candidate architecture, even if the eventual commercial SKU
moves to a successor device.

The minimum bar depends on the launch channel:

| Channel | Minimum bar |
| --- | --- |
| Community self-install | LLP 0091 Bar A + Bar B, the LLP 0059 Community tier test bar, user-supplied or licensed firmware path, named carrier limitations, and no unsupported commercial claims |
| Hybrid developer/reference batch | Community self-install bar plus controlled hardware inventory, recovery/rollback support, an OTA story, explicit warranty/RMA terms, and documented emergency-call behavior |
| Supported/pre-loaded product | Hybrid bar plus OEM/reseller agreement, firmware redistribution or preload rights, carrier-certification plan, security review, release maintenance, and legal review for launch markets |

Supported-tier carrier certification is therefore not required for a Community
launch, but emergency-call behavior, VoLTE on at least one carrier in each
claimed market, and a documented firmware/legal posture are required for any
public launch that asks people to use the device as their primary phone.

## Why Nothing Phone (4a) Pro is the correct launch target

The hardware-strategy work in LLP 0091 already ranked the candidate paths.
What this section adds is why, as of 2026-05-04, **the Nothing Phone (4a) Pro
specifically** is the most plausible launch-candidate device, given everything
we have learned through D6 work.

**Bootloader and recovery.** Bootloader unlock is supported and has been
exercised on three units (pink, silver, Clear) per LLP 0107. The unlock
flow requires Developer Options + USB debugging + the OEM-unlock toggle,
plus a device-side prompt confirmation; whether a cool-down or unlock
allowlist applies on this specific SKU has not been characterized in the
repo and should be checked before any launch-program commitment. The Pink
unit took an EDL brick and was recovered via the documented
`NothingFlashTool` / `25111Pro` path (LLP 0113). The
operator now has a recovery substrate — the EDL path, stock images cached
locally, slot-aware service-tool procedure — that no other candidate device
has.

**SoC openness.** Qualcomm `SM7750` (`sun` board) sits in the same family
that has the most open-source upstream traction of any modern mobile SoC
class. `CONFIG_ARCH_QCOM` + `CONFIG_DRM_MSM` + Adreno via Mesa Turnip is a
realistic graphics stack (LLP 0122). Qualcomm modems use QMI over QRTR,
which has the only credible open mobile telephony base (LLP 0091).

**Panel, touch, GPU all match the open-stack story.** RM69260 AMOLED
(120 Hz / 1260x2800 / Flexible_AMOLED), FocalTech SPI touch, Adreno GPU.
The pieces are visible in stock kernel logs and dtbo strings. There is no
bridging chip, no exotic display controller, no novel input bus.

**Modem path is upstream-shaped.** Qualcomm QMI/QRTR is in mainline; vendor
modem firmware loads via standard `vendor/firmware_mnt` paths. The remaining
work is large but not architecturally novel: VoLTE provisioning, audio
routing, wake-from-suspend on incoming-call paths, emergency-call
verification.

**The competition.**
- *Pixel 10 Pro XL* (Tensor G5) is more bring-up-friendly in some ways
  (Google publishes most kernel sources) but PowerVR graphics are
  proprietary, the modem is Shannon, and Tensor TEE differences add legal
  and architectural risk (LLP 0091, LLP 0124).
- *Pixel 10a* (`stallion`, Tensor G4) is now a documented admission lane, but
  it inherits the same Tensor-family modem, graphics, and TEE risks and has
  not shown a launch-relevant advantage over the Nothing path (LLP 0134,
  LLP 0135).
- *MediaTek devices* are the strategic scale answer but currently lack the
  open driver story and carrier validation work.
- *PostmarketOS-friendly community devices* (OnePlus 6, Pixel 3a, etc.)
  are too old to launch a new mobile OS on with a straight face.

The conclusion stands: Nothing 4a Pro as the launch-candidate developer
device, Nothing-family successor as the likely commercial escape hatch if the
calendar slips, MediaTek for Phase-3 expansion, Pixel as parked research per
LLP 0091.

A refresh of this conclusion is owed when one of the following changes:
Nothing announces a 4a-Pro successor with materially different SoC or
bootloader policy; Qualcomm changes carrier-firmware redistribution terms;
Nothing's OEM-unlock cool-down policy or unlock allowlist changes; or a
MediaTek device demonstrates a documented unlock path plus open Mali/PanVK
plus QMI-class modem accessibility.

## Current evidence baseline (2026-05-04)

What we actually have on Nothing 4a Pro hardware in this snapshot:

**Boot and stage0 (LLP 0114, LLP 0107).**
- Three experiment-capable units (pink, silver, Clear) all unlocked.
- Source-built kernel + Expose-owned PID 1 has run as `fastboot boot`
  (non-persistent) on all three.
- Persistent `boot_a` source-kernel handoff has been flashed and rolled
  back cleanly on silver and pink.
- Persistent no-handoff `boot_a` with bootloader-exit has run on Clear
  and pink.
- Stage0 can synthesize `/dev`, load vendor modules, see
  `/dev/block/by-name`, mount `metadata` read-only, run bounded control
  loops.

**Same-boot evidence/control (LLP 0114, E1).**
- Clear/macOS has same-boot ACM and HID command/ACK control in the
  temporary `fastboot boot` path.
- Pink/Windows has installed-`boot_a` no-handoff execution survival but no
  same-boot host endpoint.
- Silver has Linux-side ACM and is the active display-telemetry lane.

**Recovery (LLP 0113).**
- Pink EDL recovery via `NothingFlashTool` + `25111Pro` is proven.
- Stock images for the current build family are cached locally.
- The Windows bench has documented passive and installed-mode wrappers.

**Persistence (rootfs decision doc).**
- `metadata` partition (64 MiB on Clear) is approved as the D6 rootfs
  target.
- BusyBox + init + marker fits inside the metadata budget with margin.
- Rollback recipe (`fastboot erase metadata`) is documented and exercises
  a path Android itself uses in normal flows.
- Pre-write baseline captured 2026-05-03; D6 rootfs bundle staged
  2026-05-03; first Clear destructive metadata-rootfs write/readback passed
  2026-05-04. Durable stage0 readback proved `/metadata/d6` retained
  `bin/busybox`, `init`, the manifest, marker seed, and pre-shell diagnostics
  through stock recovery. This is not yet S1/D6 complete because the marker was
  not written from a visible Expose shell and no shell transcript/result files
  were present.
- Clear echo retry `003` on 2026-05-04 improved the failure localization:
  retained `phase.txt` reached `phase=enter_shell`, proving the RC reached the
  `drm-keyboard-shell...` command boundary, but durable readback still lacked
  `shell-transcript`, `shell-summary`, `shell-result`, marker update, and
  post-shell diagnostics. The generic evdev line editor did not start.
- Clear checkpoint `004` and shell-only `005` on 2026-05-04 split that blocker
  into two smaller launch-relevant risks. `004` recovered `shell-display.txt`
  with `checkpoint=before_mode`, proving the foreground DRM keyboard-shell
  wrapper stops inside mode lookup before it calls the line editor. `005`
  bypassed that wrapper and reached `phase=after_shell` with a durable
  `shell-transcript` and `shell-summary`, but captured `key_events=0`,
  `usb_counts=0/0/0`, `hidraw_entries=0`, no commands, and no marker update
  after the operator saw transient multicolor `EXPOSE D3` followed by a black
  screen.

**Display (Nothing display-path-decision doc, LLP 0120, LLP 0133).**
- Stock-KMI module closure (170 modules) loads cleanly under stage0.
- MSM DRM/SDE/DSI paths initialize; accepted commits reach SDE kickoff,
  DSI command DMA completion, vblank IRQ/callback, CRTC frame-event work,
  fence signaling, and encoder commit completion.
- A long list of generic KMS, brightness, DCS, SGM rail, ROI, transfer-time,
  idle-PC, autorefresh, all-plane null-prune, panel-feature, reset, and
  stock-fence variants has been ruled insufficient.
- Multiple transient rainbow observations across pink (image `060c`)
  and silver (`068`, `075`, `082/083`, `097`), plus Clear operator follow-up
  reporting a transient rainbow `EXPOSE D3` during the first metadata-rootfs
  keyboard-shell attempt; none yet stable or reproducible on demand.
- Active hypothesis: the missing piece is now below generic KMS/DCS/SGM
  state — likely a stock SDM display-power, refresh, panel-feature,
  frame-event, or RM69260 video-engine side effect after the accepted DRM
  latch.

**USB host / keyboard (Nothing USB-host static-findings doc, LLP 0128).**
- Stage0 reaches `port0`/partner enumeration, UCSI source PSY, DWC3, UDC,
  same-boot HID gadget, and the direct `a600000.ssusb-role-switch` path.
- The public Type-C `data_role=host` path still reaches `ucsi_dr_swap` and
  fails with `ECOMM`; gadget unbind alone does not fix that path.
- The direct `a600000.ssusb-role-switch=host` path is now proven
  controller-authoritative: it creates xHCI/root hubs, and under the manual
  powered-hub topology stage0 has enumerated downstream keyboards, synthesized
  `/dev/input` event nodes, captured real evdev key events, and triggered a
  stage0 action from an `A,S,D,ENTER` sequence.
- Remaining D4 work is same-lane integration: keep the display stack alive
  while switching to keyboard topology, replace fixed key-sequence triggers
  with an actual visible text input that echoes keystrokes, run shell semantics
  from committed lines, and preserve evidence/rootfs state across recovery. It
  is no longer just "make UCSI `data_role=host` succeed."

**Telephony, audio, camera, sensors, suspend/resume:** untouched. Not
attempted yet because D6 has not been reached.

## The remaining hard problems

Honest catalog. Each entry is what would have to be true on launch day
that is not true in this snapshot.

### D6-blockers (weeks)

These are problems whose solutions are visible from the current evidence
baseline.

**D3 (display).** RM69260 panel must produce a stable visible frame from
Expose-controlled code. Current strongest hypothesis from LLP 0120 / LLP
0133: the remaining latch is below generic KMS and below the already-proven
DCS/rail/kickoff/fence paths; the next useful work is source/stock-informed
testing of one named display-power, refresh, panel-feature, frame-event, or
video-engine side effect at a time. Estimated cost: 4-12 weeks of focused
work, gated on one of three things landing — source/static review naming the
missing side effect, trace-oracle producing an ordered replay, or an MIPI DSI /
panel power-rail logic-analyzer rig giving bus-side ground truth similar to
what Cynthion gives for USB.

**D4 integration (keyboard + display + shell).** Raw USB-host keyboard input
is no longer the main unknown on Clear: the `ssusb` path has reached xHCI,
keyboard HID/input enumeration, evdev events, and key-triggered stage0 control.
The blocker is combining that path with stable display and shell semantics on
one lane, then preserving enough evidence after the USB-C port stops being the
same-boot gadget-control link. The best next D6 shot should not be another
magic command chord. It should implement a tiny visible line editor or terminal
surface: show `EXPOSE D6 SHELL`, show a prompt, echo printable USB-keyboard
characters as they arrive, support Backspace and Enter, execute a small command
set (`STATUS`, `MARK <token>`, `READMARK`, `DONE`), and persist
`shell-transcript`, `shell-summary`, `shell-result`, marker, and phase files to
the D6 rootfs. A fixed trigger that changes a marker but never echoes typed
characters is useful D4 evidence, not the D6 launch-candidate path. Estimated
cost: 1-4 weeks after D3 is stable; longer if the display path and keyboard
topology fight over power, timing, or module state.

Clear `004`/`005` means the next best-shot implementation is one step more
specific again: do not rebuild either the same foreground DRM shell or the same
shell-only handoff unchanged. Add a timeout or inner checkpoint around DRM mode
lookup, and add shell-only USB-host diagnostics that survive readback across the
Mac-to-hub switch: `typec`, `ssusb`, `xhci`, `hid`, `input`, and kmsg snapshots
once per second. The launch-candidate D6 path now has to prove both that the
foreground display wrapper reaches a drawable state and that the physical
keyboard remains enumerated when the phone leaves the Mac gadget/control role.

**S1b (persistent rootfs).** Not actually a blocker — the metadata target is
approved, staged, and already used for durable stage0 evidence. The D6-grade
write/readback/power-cycle proof becomes a 1-3 day exercise once D3 + D4
converge on one lane.

### Bar-B blockers (months to a year)

These are the existential phone subsystems from LLP 0091 that no current
LLP describes work on. They must work by launch day.

**Modem and telephony.** Qualcomm QMI/QRTR is the right base, but real-world
work includes: vendor modem firmware loading (`vendor/firmware_mnt`),
QMI service plumbing for voice/SMS/data, VoLTE provisioning per carrier
(IMS APN, SIP profile, codecs), call audio routing through the audio HAL
or its replacement, wake-from-suspend on incoming RINGs, and emergency-call
behavior. Estimated cost: 6-12 months once D6 lands and a dedicated modem
workstream begins. The biggest unknowns are carrier-specific VoLTE quirks
that are only learnable by trying every major carrier; "VoLTE works" on
T-Mobile means very little for Verizon.

**Suspend/resume and battery life.** This is the discipline LLP 0091 calls
out as the single most likely failure mode for a Linux mobile device. The
work splits into kernel suspend reliability, modem wake-source behavior,
display panel deep-sleep, sensor-hub low-power paths, and Expose's own
lifecycle policy applied honestly. Estimated cost: continuous from D6
forward; an acceptable launch bar (24+ hour standby with calls/SMS active)
likely takes 4-9 months.

**Camera.** This is the subsystem most likely to make Expose feel
unfinished even if everything else works. Qualcomm camera ISP is one of
the least-open vendor surfaces; libcamera + open ISP work is real but slow.
Rough sketch: launch with stock-quality preview + capture from at least
the main rear camera, accept missing computational photography, accept
that Pro/RAW modes are post-launch, accept that telephoto/macro/depth may
be out of scope. Estimated cost: 6-12 months once D6 lands; this is the
candidate most likely to push launch right.

**Audio.** Voice call audio routing alone is a multi-month subsystem
because the audio HAL on Qualcomm wraps a large vendor stack. Music
playback through speakers/headphones is easier; call audio is the hard
part. Estimated cost: 3-6 months.

**Wi-Fi and Bluetooth.** Stock uses `qca_cld3` plus `btqca`. The path is
known but not yet exercised by Expose. Estimated cost: 1-3 months for
stable Wi-Fi + BLE; Wi-Fi calling adds modem-coupled complexity.

**Sensors and biometrics.** Goodix UDFPS fingerprint, ambient light, prox,
accelerometer, gyro, magnetometer, etc. Most are standard once the sensor
HAL replacement is built; UDFPS is the hard one. Estimated cost: 2-4
months for the easy sensors; UDFPS may be a 3-6 month sub-project.

**NFC, USB-C alt modes, IR (if present), haptics.** Smaller subsystems but
each adds weeks.

### Launch-enabling work that should start before D6

These do not claim D6 and should not steal the D6 critical path, but they
increase the chance that D6 turns into a phone program instead of a dead-end
demo.

**Stock-oracle capture for phone subsystems.** Before Expose can drive modem,
camera, audio, and suspend directly, capture what stock Android does on the
same hardware:

- modem firmware filenames, remoteproc state, QRTR/QMI service inventory, IMS
  APN/registration state, data-call traces, and carrier-specific logs;
- call-audio routing state during speaker, earpiece, headset, Bluetooth, and
  emergency-call attempts;
- camera sensor IDs, stream configs, HAL-visible formats, tuning-file hashes,
  preview startup timing, capture timing, and power state transitions;
- suspend/resume current draw, wake sources, alarm wake, incoming-call wake,
  display-off drain, and overnight standby baseline;
- Wi-Fi/BT firmware filenames, board data, regulatory state, association logs,
  and BLE pairing behavior.

This work is mostly read-only on stock Android. It can run while D3/D4 continue
because it produces oracles for the subsystems that will otherwise start from a
cold blank after D6.

**Firmware path as installer work, not legal hand-waving.** Build the
user-supplied firmware flow early: stock-image detection, blob manifest by hash,
local extraction, provenance audit, and a dry-run installer that refuses unknown
builds. If an OEM/license path later opens, this tooling still helps verify
what is being shipped. If it does not open, the Community launch path has a
real installation story instead of a paragraph.

**One-market carrier wedge.** Pick one initial market and one primary network
profile for first phone validation. A launch claim of "VoLTE and emergency
calling work on every major carrier" is too broad for v1; a launch claim of
"validated on this carrier/profile, other carriers unsupported or experimental"
is survivable if the installer and product page say it plainly. The chosen
carrier should drive the first modem, IMS, emergency-call, and wake-from-suspend
test matrix.

**Reference-device lab before public users.** Treat five to ten identical
Nothing units as a small hardware CI fleet before any public image. At minimum
the lab should run boot, display smoke, keyboard/input smoke, metadata/rootfs
readback, OTA update/rollback, suspend overnight, Wi-Fi reconnect, and one
carrier call/data smoke on every release candidate. This is the earliest
practical version of LLP 0059's tier-test idea.

**Device-acquisition runway.** The current fleet is three units (LLP 0107).
Both the lab fleet above and any pre-flashed developer batch require buying
more units — likely the same `12 GB / 256 GB FroggerPro` SKU for partition
and stock-image compatibility. Retail availability of a 2026-Q1 Nothing SKU
will degrade before the realistic launch window; the project should know
how it would buy 50-200 units (direct from Nothing, regional resellers,
secondary market) and at what point that buy must commit. This is also
what makes Hedge C (OEM/reseller path) a procurement question, not only
a firmware-rights question.

**Successor portability discipline.** Every Nothing 4a Pro artifact that
matters after D6 should say whether it is device-unique, Nothing-family,
Qualcomm-family, or generic Linux/Expose. The launch path becomes much more
likely if the work can move to a successor without rediscovering display,
USB-C, modem loading, installer, and recovery from scratch.

**OEM/reseller discovery before commitment.** The pre-D6 ask is not "please
ship Expose." It is discovery: confirm unlock policy, ask what firmware/preload
arrangements are even possible, learn whether a developer-device batch could
exist, understand successor timing, and identify which claims Nothing would
never allow. That information changes engineering priorities even if no deal
exists yet.

### Bar-C blockers (legal, regulatory, commercial)

These are the things that turn "a phone that works" into "a phone someone
can ship and you can buy."

**Firmware redistribution rights.** LLP 0091's hard problem. Without a
license to redistribute the Qualcomm modem firmware, Wi-Fi/BT firmware,
and DSP firmware, Expose cannot ship a turnkey ROM. The user-extracts
model works for community / enthusiast distribution but not for retail.
Plausible paths:
1. **Negotiate with Nothing.** They already have the Qualcomm firmware
   redistribution rights and ship them on retail devices. An OEM
   relationship that lets Expose ship images compatible with their
   firmware partition (without bundling) is the most plausible path.
2. **Negotiate with Qualcomm directly.** Significantly harder; Qualcomm
   typically licenses through OEMs.
3. **User-supplied firmware install model.** A documented procedure where
   the user dumps stock firmware to a host, the Expose installer pulls
   firmware from that dump and writes Expose alongside. Acceptable for
   enthusiast launch; not acceptable for "buy a phone, it has Expose."

**Bootloader unlock policy.** Nothing currently allows OEM unlock on the
4a Pro SKU we are working with. The exact policy (cool-down period,
allowlist, region restrictions) is not characterized in the repo and
should be pinned before any launch-program commitment. A launch path that
depends on unlock should have a contingency for unlock policy changes
mid-program — the industry trend has been tighter unlock policies, not
looser.

**FCC / carrier RF certification.** A device sold with Expose pre-loaded
inherits the host hardware's existing certification *if and only if* the
modem firmware and RF behavior are unchanged. As long as Expose loads the
same vendor modem firmware unchanged and the calibration partitions
(`modemst1`, `modemst2`, `fsg`, `persist`) are preserved, this is a
defensible position. As soon as Expose modifies modem behavior, the
certification position weakens.

**Emergency call legal posture.** US E911, EU 112, and equivalent in other
markets require specific behaviors (location reporting, retry on call
failure, call-while-locked). Failing these is a regulatory and product
liability problem. This needs explicit work and validation, not "the modem
is good so emergency calls probably work."

**Carrier certification.** US carriers have voluntary device certification
programs (e.g., T-Mobile Device Certification). Without certification, a
device may work on the network but is not officially supported. Launch
without certification is acceptable for Community/Basic tier (LLP 0091)
but limits commercial claims.

**Privacy disclosures, data handling, app-store legal.** Not a hardware
problem but mandatory at launch. Out of scope for this document; covered
by LLP 0083 (app store) and successors.

### Distribution / install (months)

The mechanism by which an end user gets Expose onto their phone.

**Self-install ROM model.**
- Documented unlock + flash procedure with strong recovery guarantees.
- Signed Expose image that AVB can verify against an
  `avb_custom_key`-installed key, with a documented rollback-index policy
  so OTA updates and recovery images interact predictably with verified
  boot.
- An installer that runs on macOS / Linux / Windows and walks the user
  through it.
- Pre-flight check that verifies stock build, slot, free space, and
  battery level before any destructive action.
- Recovery image bundled with the installer in case of mid-flash failure.
- A Web-based onboarding flow that walks first-time users through what
  they're about to do.
- A return-to-stock path that re-flashes the original Nothing factory
  images and clears the custom AVB key, so users can reverse the install
  without service tooling.

**Pre-loaded device model.**
- Either Nothing OEM agreement, or a partner reseller, or a small batch
  built and flashed in-house.
- Inventory, fulfillment, returns, RMA all become operational problems.
- Carrier activation on US/EU/other carriers must be validated per
  market.

**Hybrid model.**
- Charlie's stated bias toward performance-and-quality over shipping-speed
  argues for a small pre-loaded launch (200-2000 units) that demonstrates
  the product, paired with a flashable ROM for the broader audience.

### Ecosystem (parallel track)

What needs to exist for Expose to be a real product, separate from the
device bring-up:

- **App platform.** The Exact kernel/protocol, Expose Exact renderer host,
  Exact bindings over framework-neutral service contracts, app bundle format,
  app trust / developer identity, and app distribution. Draft LLP 0144
  proposes Exact Native as the preferred no-JavaScript system-UI producer
  model; it is not yet an accepted shell topology. Expo SDK adapters and the
  RN host are conditional compatibility work only for a release that
  activates and claims that tier. Covered by LLPs 0002, 0009, 0016, 0020,
  0083, 0141, and 0144. Substantially Expose's home turf.
- **System apps.** Phone, Messages, Browser, Camera, Photos, Settings,
  Maps, Email, etc. LLP 0036 plans this. Each is its own multi-month
  effort.
- **Cloud services.** Identity, sync, backup, AI model hosting,
  notification fanout. LLP 0101 covers federation strategy. Significant
  infrastructure work but well-understood shape.
- **AI assistant.** Expose-hosted cloud model if that remains the product
  direction; on-device fallback strategy; integration with agent introspection
  (LLP 0023, LLP 0069).
- **Built-in apps shipped on day one.** A launch device with no clock,
  no calculator, no calendar, no maps does not look like a serious phone.
  LLP 0036's plan must be at least partially realized.

## The plausible launch ladder

Each rung gates the next. None is optional for a real launch.

The rungs are maturity gates, not exclusive scheduling buckets. Work from later
rungs should start as soon as it can produce evidence without increasing D6
risk. In particular, modem, power, camera, firmware, installer, and OEM
discovery should overlap the D6 and Rung-1 periods wherever they can be done
from stock-oracle captures, host-side tooling, or low-risk Expose probes.

### Rung 0: D6 (2026-05-04 → ~3 months out)

Already specified by LLP 0120. Must reach: Expose-owned PID 1, visible
text on the panel, actual echoed USB-keyboard text input, persistent rootfs,
documented recovery, non-operator reproduction. Currently blocked on D3
display + D4 same-lane keyboard/display/shell integration.

### Rung 1: Daily-driver substrate (D6 + 3-9 months)

A single Nothing 4a Pro that the project team can use as their primary
device for non-cellular tasks. Includes:
- Stable display + touch (D3 + D2-equivalent for FocalTech SPI touch).
- Wi-Fi for connectivity.
- Audio playback.
- Browser, basic apps, settings, lock screen, notifications.
- Charging + reasonable suspend (battery lasts a workday with screen-off
  idle).

This rung is what proves Expose is an OS, not a demo. It does not yet
include calls, SMS, or camera quality, but it is the substrate everything
else attaches to.

### Rung 2: Phone (Rung 1 + 6-12 months)

The device behaves as a phone in LLP 0091's Bar B sense:
- Voice calls (carrier 1, then carrier 2+).
- VoLTE on at least one major carrier per launch market.
- SMS, MMS.
- Cellular data.
- Wake-from-suspend for incoming calls and alarms.
- Emergency-call behavior validated.
- Fingerprint unlock.
- Camera with acceptable preview + capture (not yet flagship-class).
- Battery life acceptable for a daily driver.

This rung is when Expose can plausibly be someone's only phone. It is
also when carrier validation becomes mandatory work, not a future
problem.

### Rung 3: Launch-quality build (Rung 2 + 3-6 months)

Polish, hardening, and the things you have to do once but that always
take longer than expected:
- Camera quality close enough to stock that the device does not feel
  unfinished.
- Suspend/resume reliability that doesn't lose calls.
- Bug bash on the apps shipping on day one.
- OTA update path proven end-to-end (LLP 0068).
- Backup and restore flows (LLP 0080).
- Accessibility floor (LLP 0071).
- Localization for at least the launch markets.
- Paid security review of the boot chain, identity stack, and signing
  infrastructure.
- A regression test suite that runs on the actual hardware in CI.

### Rung 4: Distribution + legal (Rung 3 + 1-3 months in parallel)

The non-engineering work that makes Rung 3 sellable:
- Signed installer for self-install ROM.
- Recovery/rollback documented for end users (not just operators).
- Privacy policy, ToS, data-handling docs.
- Firmware redistribution arrangement (or user-extract path documented).
- App developer agreement, payment processing, store launch.
- Marketing site, support docs, video walk-through.
- A support channel that responds to users when their phone breaks.
- Legal counsel review for FCC/CE/etc. positions.

### Rung 5: Launch (Rung 4 done; date becomes negotiable)

Either: ship the self-install image with a public announcement, or ship
the pre-loaded device with a real product page, or both.

## Total time-to-launch estimate

Adding the rungs honestly from the 2026-05-04 snapshot date:
- D6: 1-3 months from 2026-05-04.
- Rung 1: 3-9 months after D6.
- Rung 2: 6-12 months after Rung 1.
- Rung 3: 3-6 months after Rung 2.
- Rung 4: 1-3 months in parallel with Rung 3.

**Optimistic:** around June 2027 (D6 lands fast, modem/camera/power all go
well, OEM relationship lands, no carrier surprises). This is the "everything
we don't currently know goes our way" number.

**Realistic:** May 2028-May 2029. The carrier and camera work alone is
18+ months; modem certification and emergency-call validation alone is
6+ months. None of these have started.

**Pessimistic:** 2030-2031+, or never as a Nothing 4a Pro. The display
dance walls, or the modem/QMI work is harder than it looks, or carrier
certification is impossible without an OEM relationship, or Nothing
changes their unlock policy mid-program, or Qualcomm changes firmware
redistribution terms.

For comparison:
- iOS took ~2 years from start (2005) to launch (2007), with Apple's
  scale, hardware control, no carrier-firmware redistribution problem,
  and one carrier partner.
- Android took ~3 years from acquisition (2005) to first device (2008),
  with Google's scale and the HTC Dream OEM partnership.
- WebOS took ~2 years from Palm internal start (~2007) to launch (2009),
  with Palm's existing modem-stack and carrier relationships.
- KaiOS took years on top of an existing Firefox OS base.
- Sailfish / Ubuntu Touch / postmarketOS / Halium have been in flight for
  8-15 years and none has reached carrier-certified flagship-comparable
  launch.

The realistic number puts Expose at "comparable to Apple/Google starting
from scratch but without the OEM relationship or carrier-firmware
redistribution rights." That is consistent with "long shot but
not unreasonable."

## Long-shot honesty: what would kill this path

In rough order of probability:

1. **Display dance does not converge.** D3 walls because the SDM dance is
   too deeply tied to Android-userspace state we cannot reproduce. Fallback
   to a runtime-HAL approach (Halium-shaped, per LLP 0133) is technically
   available but rejected by the design philosophy; reaching for it means
   reopening the explainer and a new Decision LLP. Possibility weight:
   moderate.
2. **Modem firmware redistribution is unobtainable.** Without a license,
   the launch product cannot be "buy a phone, it works." User-extract
   model survives, but it is enthusiast-only. Possibility weight: high.
3. **Carrier certification is unattainable without OEM cover.** Even if
   modem firmware loads and VoLTE works, carriers may refuse to certify
   a device whose OS is not from their approved list. Self-install ROM
   on retail Nothing 4a Pros may inherit the existing certification; new
   pre-loaded devices may not. Possibility weight: high.
4. **Nothing changes their unlock policy.** Recent industry trend has been
   tighter unlock policies, not looser. If Nothing follows Samsung/Sony in
   restricting unlocks, the install path collapses. Possibility weight:
   moderate.
5. **Qualcomm changes firmware terms.** Same shape as (2) but more
   expensive. Possibility weight: low-moderate.
6. **A launch competitor emerges.** Something Linux-mobile-shaped reaches
   the same milestones first and consumes the available oxygen. Possibility
   weight: low.
7. **The Nothing 4a Pro reaches end-of-life before launch.** Hardware
   availability for a 24-36 month program built on a 2026-Q1 device is
   non-trivial. Possibility weight: high.

Item 7 is worth a beat: a 2026-Q1 device may not be in retail by 2028-2029.
The launch device may need to migrate mid-program to a Nothing 4a Pro
successor, ideally one that inherits enough of the hardware family that
the work transfers. This is one reason the bring-up work emphasizes
generic-Qualcomm paths (`SM7750` family, `qcom,sun` board, MSM DRM, QMI)
over device-unique ones — the work generalizes.

## Decision gates that improve the odds

These gates are intended to prevent the project from spending a year on a
path whose launch assumptions have already failed.

| Gate | If this is true | Then |
| --- | --- | --- |
| D3 display still lacks stable visible output after source-informed SDM side-effect tests, trace-oracle replay, and at least one bus-side panel/power observation path | The native display path is no longer just "one more run away" | Write a Decision LLP choosing among runtime-HAL fallback, successor-device pivot, or stopping the Nothing launch attempt |
| D6 lands, but no modem firmware load + QRTR/QMI service inventory appears under Expose within the first modem sprint | The Qualcomm telephony assumption is weaker than LLP 0091 expected | Re-scope launch to developer hardware until a modem backend Decision names native QMI, compat fallback, or abandon |
| Firmware extraction tooling cannot reliably identify and extract blobs from known stock builds | Community self-install is not launchable | Treat installer/firmware tooling as a launch blocker equal to modem/camera/power |
| No licensed firmware/preload/OEM path is visible by the time Rung 2 starts | Supported/pre-loaded launch is not credible yet | Keep the public plan at Community/hybrid only; do not imply turnkey retail distribution |
| Nothing successor timing or unlock policy remains unknown when Rung 1 becomes usable | The exact launch SKU risk is unpriced | Buy enough current units for the lab/dev batch or move successor admission ahead of polish work |
| Battery cannot hold a 24-hour standby profile with modem registered and calls/SMS wake-enabled | The device is not a primary phone | Block launch regardless of UI/camera quality |
| Camera cannot reach reliable main-camera preview and capture | The device will feel unfinished | Allow only a developer/community release, or explicitly defer launch until the camera backend clears a written minimum |
| Emergency-call behavior cannot be validated in the chosen launch market | The product liability risk is too high | Do not ask users to use the device as their primary phone in that market |

## Hedge strategy

Three hedges should run in parallel with the main Nothing path. Each is
relatively cheap and significantly de-risks one of the failure modes.

**Hedge A: Pixel 10 Pro XL / Pixel 10a, parked-research posture.** Per LLP
0091, LLP 0120, LLP 0134, and LLP 0135, Pixel work continues only where it
produces transferable knowledge or proves an Expose subsystem is generic.
Cost: occasional device sessions; one engineer's attention every few weeks.
Buys: a backup device class if Nothing walls catastrophically.

**Hedge B: MediaTek device admission.** Per LLP 0091, MediaTek is the
strategic non-Qualcomm scale answer. Identifying one specific MediaTek
device that clears unlock + open-driver + QMI-class-modem requirements is
a small research task. Cost: 1-2 weeks of focused research. Buys: a Phase-3
expansion target ready to start when D6 lands.

**Hedge C: OEM/reseller path.** Start with discovery before D6, then turn it
into a concrete developer-device or preload proposal only after D6 creates a
demoable artifact. This is a Charlie-led conversation, not an engineering task.
Cost: founder time. Buys: earlier answers on unlock policy, successor timing,
firmware/preload rights, and carrier-certification feasibility; if it works,
the Hedge A and B problems become less existential.

These hedges should not redefine the primary engineering lane without new
evidence. Hedge A and Hedge B prevent the launch plan from being a single
hardware-family bet. Hedge C is both a hedge and an input to the primary lane:
it can answer firmware, unlock-policy, successor-SKU, and certification
questions earlier than engineering can.

## Cross-references

- **LLP 0091** — the foundational hardware-reality classification. This
  document inherits its three-bar framework and Qualcomm-first conclusion.
- **LLP 0059** — the device support tier vocabulary. This document uses its
  Community/Supported/Reference distinction for launch-channel claims.
- **LLP 0120** — the D6 plan. Rung 0 of this document.
- **LLP 0126** — the host/device landscape. Any launch-relevant phone work
  has to preserve its serial-pinning and physical-host rules.
- **LLP 0107** — the Nothing fleet inventory. Determines which units this
  document can plan against.
- **LLP 0113** — the Pink recovery field guide. The recovery substrate any
  launch must inherit.
- **LLP 0118** — the reverse-engineering/provenance boundary. Launch raises
  the stakes from research legality to product redistribution posture.
- **LLP 0133** — the vendor-HAL explainer. Frames why D3 / D4 are taking
  the time they're taking and what would have to change for a runtime-HAL
  fallback.
- **LLP 0135** — Pixel 10a admission. Useful hedge evidence, not a launch
  target reversal.
- **LLP 0058** — the implementation sequence plan. This document is
  consistent with that sequence; the launch ladder above is a more
  honest estimate of the calendar.
- **LLP 0083** — app store and distribution. Distribution is one rung of
  this document but its detailed plan lives there.
- **LLP 0103** — recovery, factory reset, supportability. Rung 3-4
  preconditions live there.

## Open questions

1. Who owns the pre-D6 OEM/reseller discovery track, and what exact questions
   are safe to ask before there is a demoable D6 artifact?
2. Is there a US carrier whose VoLTE / IMS provisioning is most amenable
   to third-party OS work, and should that carrier drive Rung-2 modem
   priorities?
3. If the first public shape is hybrid, what is the sequence: developer batch
   first, flashable ROM first, or same-day release of both?
4. What exact firmware posture is acceptable for each channel: local
   extraction only, image-compatible-with-stock-firmware, licensed preload, or
   full redistribution?
5. **Direction resolved; evidence question remains.** Active LLP 0141 makes
   Exact the first phone's primary UI/app foundation; Draft LLP 0144 proposes
   Exact Native for system UI. Which representative Exact apps and, if that
   proposal is accepted, shell interactions constitute convincing launch
   evidence, and which supporting subsystems must therefore be
   flagship-quality?
6. What evidence should trigger successor admission ahead of more 4a Pro
   polish: retail availability, unlock-policy change, SoC continuity,
   display-panel similarity, or OEM access?
7. What is the project's tolerance for shipping with deliberately reduced
   capabilities at launch (no telephoto, no NFC, no Wi-Fi calling) in
   exchange for shipping at all?
8. Is there a legal/IP risk in the SDM static-decompile + replay pattern
   that becomes acute when the work moves from research to a shipping
   product? LLP 0118 covers the provenance rules during research; the
   launch-day posture may need its own decision.
