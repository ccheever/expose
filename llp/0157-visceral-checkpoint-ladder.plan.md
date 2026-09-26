# LLP 0157: The Visceral Checkpoint Ladder

**Type:** Plan
**Status:** Active
**Systems:** Product, Input, Graphics, Audio, Haptics, Power, Storage, Networking, Telephony, Cellular, Device Support
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-04
**Revised:** 2026-09-26 (CPU text now fits small sizes vertically; 2026-09-12: CPU text applies run shaping; previous 2026-08-24 checkpoint: rungs 6 and 12 completed on N-BLACK; rung 17b connected an outgoing native T-Mobile VoLTE call; the runtime read-only WDS resolver now shares the Image-199 call and Image-210 audio lineages; a controlled stock warm-up expanded N-CLEAR's table from one internet profile to six and restored `ims` at index 2, but `linkloca` remained absent and the resolver failed closed; hold for the admin-profile contract decision before any armed acoustic attempt; N-BLACK-CASE stage 7b completed and exact stock was restored)
**Related:** LLP 0002, LLP 0003, LLP 0007, LLP 0014, LLP 0017, LLP 0019, LLP 0021, LLP 0034, LLP 0040, LLP 0066, LLP 0068, LLP 0104, LLP 0107, LLP 0113, LLP 0120, LLP 0122, LLP 0133, LLP 0136, LLP 0137, LLP 0141, LLP 0144, LLP 0151, LLP 0155, LLP 0156, LLP 0162, docs/nothing-rootfs-target-decision.md, docs/nothing-sensor-driver-map.md, docs/exact-drm-pixel-runs/20260805T011407Z-n-silver-exact-on-nothing-phone.md, docs/exact-drm-pixel-runs/20260806T212451Z-n-silver-real-touch-into-exact.md

## Summary

After Exact rendered `Count: 0` and `Count: 1` on the Nothing Phone's panel on
2026-08-04, Charlie set the sequencing method for what follows:

> Move through a series of viscerally fulfilling checkpoints that feel like
> magical moments on the journey, the way that getting Exact running enough to
> make pixels did.

This Plan records one owner-facing working track. It is a **prioritized todo
list, not a scope expansion or strict dependency chain** — every rung already
belongs to some existing LLP. The numbers are focus aids and stable handles,
not gates. The next incomplete rung is the default focus, but a blocked or
low-leverage rung may be skipped, and independent rungs may proceed in
parallel. Their status and evidence still return to this one list rather than
forming a second owner-facing roadmap.

The 2026-08-18 expansion adds explicit risk-retirement checkpoints that the
original visceral sequence omitted: untethered installation and trustworthy
updates, daily-driver idle and event wake, the hostile two-app platform
boundary, complete native phone-service discriminators, and Bluetooth/GNSS/
sensor bring-up. These additions still do not make this Plan the design owner
for those systems. A rung exercises the contract owned by its related LLP and
exposes an architectural wall early; it does not silently settle a Draft RFC.

The early structural finding remains valuable: getting `fts_ts` to bind and
feeding real evdev input into Exact unlocked tap, haptics-on-tap, and the
continuous-input work needed for scrolling. The revised track now deliberately
mixes those product moments with build reproducibility, persistence, power,
and suspend work so personal focus does not have to alternate between separate
plans.

**Rung 1 completed on 2026-08-06.** A real `fts_ts` ABS_MT contact from
N-SILVER reached the Exact-issued handler through Expose's input router and
exact-adapter, and the owner saw `Count: 0` become `Count: 1` under his finger.
The synthetic activation used by the earlier pixel run was not involved.

**Rung 1b completed on 2026-08-07.** Fourteen live `fts_ts` taps committed
through Exact, advanced Count 0 through Count 14, and each issued one bounded
stock-AAC-produced RT6010 RTP pulse. All 14 starts read active and all 14
explicit stops read idle; the owner felt the haptics.

**Rung 3 completed on 2026-08-08.** Thirty-three live `fts_ts` taps committed
through Exact on image 187; each produced the RT6010 pulse plus one bounded
whole-bank brightness-64 / 400 ms / zero-off Glyph sequence with per-pulse
readbacks. The owner reported the whole Glyph circle lighting on each
increment. Client `0x21` exists but did not bind; the visible ring lit from
`0x20` alone (`issues/20260808-glyph-0x21-client-unbound.md`).

**Rung 11 completed on 2026-08-17.** N-SILVER image 287 played a bounded
six-second 1 kHz tone through the physical speaker endpoint. A simultaneous
AAudio recording on bench-adjacent N-PINK captured the same 1 kHz line for
5.950 seconds: it rose from -109.55 dBFS in the preceding baseline to
-7.15 dBFS during the amp-on window, with zero clipped samples. N-SILVER then
returned to exact stock build `2601281407`, slot `_a`.

**Rung 15 completed on 2026-08-17.** N-PINK image `final021` repeated the
accepted nonce-bound Wi-Fi Count 0 through Count 3 interaction while Mesa
Turnip composed every frame on the Adreno 722 through KGSL. Four Vulkan
timestamp-query-plus-fence completions matched independently transformed CPU
references byte for byte; the strict KMS path completed each presentation by
out-fence, and N-PINK returned to stock build `2602042215`, slot `_a`.

**Rung 17 completed on 2026-08-17.** N-CLEAR image 095 brought up a native
Verizon bearer through QRTR/QMI, IPA, and `rmnet_data2`; three independently
validated HTTP echo results drove Exact through accepted `Count: 1`, `2`, and
`3` DRM commits. The temporary OS had no `wlan0` interface, every request was
bound to `rmnet_data2`, and N-CLEAR returned to stock build `2601281407`, slot
`_a`.

## Why sequence this way

This is not only morale management. The D3 history is an argument for it.

Roughly 150 experiments were spent on the display before two mundane findings
ended it: `i2c-msm-geni.ko` was never loaded, so the SGM38120 bias rails never
bound; and `num_bl_frames`, the workstream's headline signal, does not track
emission on this panel and read `0` while the panel was visibly lit. The
project was not blocked on a hard problem. It was blocked on an unmet
precondition it could not see and a measurement that could not answer the
question.

A checkpoint that a human can confirm from across the room — a finger moves
something, the phone buzzes, a light comes on, a sound plays — is immune to
that failure mode. You cannot spend 150 runs misinterpreting whether the phone
vibrated.

So the selection criteria for a rung are:

1. **Observable without instrumentation.** A person can tell whether it worked.
2. **Cheap oracle.** Failure is unambiguous and diagnosable in one run.
3. **Unlocks the next rung** or shares its unlock.
4. **Degrades honestly.** Partial success is visibly partial, not silently fake.

Under LLP 0155, bring-up speed is now a product requirement rather than a
preference. Rungs that shorten the diagnostic loop are therefore worth more
than their feature value alone.

## How to use the track

1. The first incomplete item is the default next focus, not a mandatory gate.
2. Skip an item when it is externally blocked, when a later item offers a
   cheaper discriminator, or when another item is ready for an attended run.
   Record the reason rather than silently changing priority.
3. Parallel work is welcome when it does not create device-ownership or merge
   conflicts. It advances items on this same list; there is no separate
   viability ladder to monitor.
4. A rung completes only against its own machine and physical evidence. Work
   on a later rung does not waive an earlier rung's acceptance boundary.
5. Re-estimate and reorder unfinished items after every one or two physical
   checkpoints. Cost labels are current bets, not commitments.
6. Ordering never broadens execution authority. Attended, destructive, and
   credited-device boundaries remain exactly where their governing LLPs put
   them.

## What is already built

Documented so the ladder is not re-estimated from zero.

The 2026-08-04 phone run drove the counter with a **synthesized** pointer
event (`tools/exact-native-host/src/main.rs:2018`):

```rust
let input = InputEvent::Pointer(PointerEvent {
    x: button.x + button.w / 2.0,
    y: button.y + button.h / 2.0,
    phase: PointerPhase::Down,
});
let intent = adapter.begin_pointer_activation(input)?;
```

Everything downstream of that constructor is real and ran on the phone:
`InputRouter::route` hit-tests against the live `Scene`
(`product/input/src/lib.rs`), the routed handler is cross-checked against the
handler Exact issued — a mismatch is a hard error — the action dispatches into
the Exact kernel, the kernel re-renders, and the frame goes through the same
strict `LinuxKernelDrm` contract that was not relaxed for hardware.

Also established: the Exact chain is **pure Rust, no JS VM**. `exact_kernel`
and `exact_native_worker` are Rust crates in a static
`aarch64-unknown-linux-musl` binary with no `PT_INTERP`. The Hermes/Fabric
path (`product/fabric-adapter`, `tools/hermes-fabric-gate`) is the LLP 0151
secondary compatibility option and was not involved.

Separately, stage0 has already enumerated USB keyboards, synthesized
`/dev/input` nodes, read real evdev events, and triggered actions from a key
sequence on N-CLEAR. The evdev consumer half is not new work.

## The ladder

Cost estimates are working estimates, not commitments. "Observable" is what a
person in the room sees.

| # | Rung | Observable | Cost | Governance |
| --- | --- | --- | --- | --- |
| 1 | Tap the counter with a real finger — **complete 2026-08-06** | Number increments under your thumb | complete | routine + attended run, N-SILVER |
| 1b | It clicks back — **complete 2026-08-07** | Device buzzes on the same tap | complete | routine + attended run |
| 2 | Real text, CPU-rasterized — **complete 2026-08-06** | Actual glyphs, not rectangles | complete | routine + owner observation |
| 3 | Glyph lights up — **complete 2026-08-08** | Nothing's Glyph visibly lights, then returns to off | complete | routine + attended run |
| 4 | Reproducible known-good build — **complete 2026-08-08** | A clean pinned build boots and repeats tap, text, and haptic proof | complete | routine + attended spot-check |
| 5 | Direct-manipulation scroll — **complete 2026-08-12** | A list continuously follows a held finger | complete (prove-sampled present, image 201: ~16–25 ms/frame, owner felt it track smoothly) | routine + attended run |
| 6 | Fling physics | Release coasts and decelerates to a stable stop | days–week | routine + attended run |
| 7 | Cold boot and persistent rootfs — **stage 7a complete 2026-08-12** (a marker written from the Expose surface survived a physical power cycle); **stage 7b complete 2026-08-23/24 UTC** on N-BLACK-CASE | Power on reaches Expose without the tether and state survives | 7a complete on N-SILVER; 7b candidate 012 reached the Expose list after a host-command-free physical power-off, USB disconnect, and power-on; exact stock restored | **LLP 0120 S1b; owner-authorized flash** |
| 7c | Trustworthy update and recovery | A good A/B update commits; a deliberately bad one rolls back with user data intact; recovery and factory reset work | high-risk, unstarted | **LLP 0068/0066; destructive writes separately authorized** |
| 8 | Measured 120 Hz interaction | The proven scroll path presents at measured 120 Hz | prove-sampled decoupling landed (image 201: ~16–25 ms ≈ 40–60 fps, ~7× over 193's ~157 ms); 120 Hz (8.3 ms) still needs the render/aarch64/dirty-rect follow-on | routine + attended run |
| 9 | Power and thermal sanity | An extended session is stable without diagnostic rail forcing | weeks | routine + attended run |
| 9b | Daily-driver standby | An overnight registered-idle run has acceptable drain and attributable wake reasons | high-risk, unstarted | routine measurement; no call credit |
| 10 | Suspend and wake | Screen off/on returns with state intact | weeks | routine + attended run |
| 10b | Event wake from idle | An incoming call, SMS, alarm, and notification each wake the right service and visible surface | high-risk, unstarted | telephony portions Bar B native-only; attended run |
| 11 | Sound | Audio plays from the speaker | weeks | routine + attended run |
| 12 | On-screen keyboard | You focus a field and type your name | week–weeks | routine + attended run |
| 13 | Wi-Fi with visible data — **complete 2026-08-17** | Exact renders a changing value fetched over Wi-Fi | complete | routine + attended run, N-PINK |
| 14 | One named real-app surface | Persistent state, touch, text, and live data work together | capstone | routine + attended run |
| 14b | Hostile two-app platform vertical | Two signed apps remain isolated through permission changes, lifecycle transitions, crashes, and reboot | high-risk architecture probe | LLP 0002/0021/0144; routine + attended shell observation |
| 15 | GPU-composited UI — **complete 2026-08-17** | The same accepted interaction is GPU-accelerated | complete | routine; N-PINK |
| 16 | Camera preview — **complete 2026-08-18** | A viewfinder frame | complete | Bar B native-only; N-CLEAR |
| 17 | Cellular data — **complete 2026-08-17** | With Wi-Fi disabled, Exact renders a changing value fetched over the modem | complete | **Bar B native-only**; N-CLEAR |
| 17b | Native VoLTE phone call | IMS registers; outgoing and incoming calls connect with working two-way audio while data remains usable | high-risk discovery now; polished moment later | **Bar B native-only**; see LLP 0019 |
| 17c | SMS | A native path sends and receives SMS, including receipt from idle | high-risk discovery | **Bar B native-only**; see LLP 0019 |
| 17d | Emergency-call readiness | The emergency route, UI, location inputs, failure behavior, and controlled validation plan are reviewable without an unauthorized live call | high-risk safety boundary | separate safety/carrier review; no casual live emergency call |
| 17e | Fleet-to-fleet native SMS | Two Expose phones (native stack, no Android) text each other back and forth — each sends to the other's number and natively receives and renders the reply | in progress (native send solved 2026-08-23; native receive is the new work) | **Bar B native-only**; two T-Mobile fleet phones; see LLP 0019 |
| 18 | Bluetooth headset | Pairing survives reboot and a headset carries media plus bidirectional call audio | high-risk device probe | routine + attended run |
| 19 | GNSS location | A cold-start native session obtains and visibly maps a real fix with recorded accuracy | high-risk device probe | routine + attended outdoor run |
| 20 | Core phone sensors | Proximity, ambient light, accelerometer, and gyro each stream real samples and recover after suspend | high-risk device probe | routine + attended run |

## Per-rung notes

### 1. Tappable counter with haptic feedback

Completed 2026-08-06 on N-SILVER. The exact-build `ft3683g.ko` registered
`fts_ts` on `spi8.0`, read chip ID `0x5672`, registered IRQ 227 and the DRM
panel notifier, and exposed protocol-B ABS_MT coordinates at
`/dev/input/event1`. `product/input-evdev` converted the physical contact into
an Expose `PointerEvent`; `product/exact-adapter` hit-tested it against the
live Exact-produced button; the host cross-checked the routed handler against
the handler Exact issued; and the receipt-gated Count:1 frame completed its
strict DRM out-fence. The owner observed the increment under his finger.

This run used the known-good `acm-163` kernel/root lineage, not the rung-1
image that dies while unpacking its initramfs before userspace. The decisive
telemetry was `touch=discovered device_name=fts_ts`, `touch=down
logical_x=184.000 logical_y=72.000`, Count:1 accepted, and
`execution=stage0-noncredit result=passed`. See
`docs/exact-drm-pixel-runs/20260806T212451Z-n-silver-real-touch-into-exact.md`.

The panel notification and resident touch firmware were sufficient for this
tap. The optional request for `focaltech_ts_fw_boe.bin` failed, but did not
prevent input. The mismatched display-module archive remains a claim boundary,
not a blocker to this N-SILVER developer result.

The haptics inventory is now complete enough for the first attended
discriminator. The selected actuator is an ICSense RT6010 at I2C address
`0x5f`, driven by `hapticdrv.ko`; it does not expose evdev force feedback. The
exact `2601281407` module is available. The same DT also describes a generic
QPNP vibrator-LDO fallback whose exact-build module exposes a kernel LED-class
brightness path. The image-172 attended result below proves that successful
writes to that fallback do not produce perceptible actuation on N-SILVER.

**The first rung 1b attended attempt did not reach the haptic action.** Image
171 armed the exact QPNP driver path, but the owner's first touch landed
outside the small Exact button. The old adapter treated that ordinary miss as
terminal, removed the frame, and therefore never issued a haptic write. The
absence of a felt buzz in that attempt is not a negative actuator result.

**The second rung 1b attended attempt physically rejected the QPNP
shortcut.** Image 172 installed both exact-build haptic modules. After and
only after each real tap committed through Exact, the host attempted one
bounded 20 ms QPNP LED-class pulse. It verified that the sysfs node belonged
to `leds_qpnp_vibrator_ldo`, required idle zero before arming, and observed
zero after every stop. Sixty-three taps committed and all 63 pulse writes
reported complete, but the owner felt no haptics. Machine success at the
sysfs boundary cannot overrule that physical negative. The intended RT6010
path was not commanded, so rung 1b remains incomplete and its next action is
the bounded native `hapticdrv` backend described in the driver findings.

The retry UI is a stage0 usability envelope around the unchanged Exact action
path: the complete 320×240 Exact frame is nearest-neighbor scaled 3× for the
phone; DRM commits have no pre-input hold; off-target pointer downs are
retryable and do not poison authenticated state; each accepted `fts_ts` tap
dispatches the currently issued Exact handler and must receive a fresh
authenticated counter projection; and the session stays live for five minutes.
An orange, explicitly host-owned `DONE` control at the bottom ends the attended
session without dispatching an Exact action. It is not represented as Exact UI
or evidence that Exact produced a second handler.

The attended stress run reached Count 63. The initial snapshot plus those 63
deltas filled the reviewed 64-frame replay ceiling; attempting Count 64 made
the overall diagnostic end failed even though the first 63 actions had each
committed. The acm-163-derived image-173 successor finishes orderly at that
ceiling. It also keeps one persistent evdev file and queues all pointer-downs
from a read batch,
instead of reopening `fts_ts` after every synchronous Exact/DRM transaction
and dropping extra downs. There is no intentional tap debounce.

The RT6010-native successor is now implemented and fail-closed. It binds the
exact installed-build 357-byte `haptic_config.bin`, the `2-005f` I2C identity,
`haptic_rt`/`hapticdrv`, the kernel-registered Richtap misc node, hardware-info
value 7, calibrated F0 range 1600–1800, idle `play=0`, conservative gain 32,
stock playlist 1, a 20 ms ceiling, explicit STOP, and stopped-state readback.
It can run that control sequence only after the same authenticated Exact
commit as the counter.
ACM-163-derived image 182 first armed that path without receiving input. Its
attended reuse then accepted ten real taps, reached Count 10, and completed ten
index/write/20 ms/STOP sequences with final `play=0`; the owner felt no click
or buzz. This physically rejects the implemented command sequence, not the
RT6010 hardware itself.

The next discriminator is below the UI and Exact boundaries. Exact-build
handler inspection established that `index_store` already installs the
six-byte stock playlist entry, selects play mode 1, and invokes GO; image 182's
kernel log records `play go enter` for each accepted tap. `play_store` is a
no-op, and `play_show` calls the hardware-backed status operation. The missing
evidence was an active-state sample, not another start command.

The bounded successor restores the exact DT-provided boot gain `0x0080` (128)
instead of image 182's conservative 32, with sysfs shadow readback. It keeps
stock index 1 and the 20 ms explicit STOP and fails closed unless hardware-
backed `play_show` is nonzero immediately after GO and zero after STOP. This is
a stock-configuration discriminator, not guessed waveform or duration tuning.
Rung 1b remains incomplete pending its attended physical result. See
`docs/exact-drm-pixel-runs/20260807T104320Z-n-silver-rt6010-native-haptic-attended.md`.
ACM-163-derived image 183, SHA-256 `794315c3...`, then crossed those machine
gates on 50 genuine taps: every action read active `play=1` after GO and
stopped `play=0` after 20 ms, but the owner felt no haptics. This physically
rejects the exact-DT-gain/index-1 path while leaving mechanical actuator motion
unproven. The next discriminator is a same-unit stock Android haptic-positive
control and a comparison with its bounded stock effect/driver transition; do
not guess higher gain, longer duration, or waveform bytes. See
`docs/exact-drm-pixel-runs/20260807T112308Z-n-silver-rt6010-stock-gain-attended.md`.
The first stock Android control attempt was unattended: three bounded 50 ms
one-shots were machine-reported finished, but the owner was not at the phone.
It must be repeated with a physical observer before it can select the next
branch.
The attended retry then selected the branch: Android completed three bounded
50 ms one-shots and the owner felt them. The actuator is healthy; the current
Expose playlist/GO command is the failed variable. A second felt stock pulse
was traced through the backend and rejected the tentative ordinary
duration/activate hypothesis. The actual path is AAC/Richtap: gain 127,
`RICHTAP_STREAM_MODE` `0x520a`, one 108-byte buffer followed by FINISHED,
stream mode `0x02`, GO, IRQ, and BEMF acquisition.

The exact stock AAC library and config were then run against a fake in-memory
Richtap node. Its bounded direct 50 ms path emitted one 100-byte
`RICHTAP_RTP_MODE` `0x5209` payload, SHA-256 `e2417861...`, without opening or
actuating hardware. This stock-generated payload is not claimed to be
byte-identical to the live service/SFDC trace's 108-byte stream. The next
ACM-163-derived image submits it only after an authenticated Exact tap, at
gain 127 with active readback, a 20 ms explicit STOP, and stopped readback.
Continue to forbid the five-second `activate=101` diagnostic. See
`docs/exact-drm-pixel-runs/20260807T114936Z-n-silver-stock-haptic-backend-trace.md`.

ACM-163-derived image 184 failed before Exact because stage0's fixed command
whitelist did not yet admit the new mode; it is infrastructure evidence, not a
haptic verdict. Corrected image 185 arms the fixed candidate and renders the
five-minute Exact UI, but its first two attended windows each received zero
input bytes and therefore issued zero RTP pulses. A felt report near the first
window cannot be assigned to Exact without a corresponding genuine `fts_ts`
action. The attended reuse at `20260807T190921Z` then completed the chain:
14 live taps committed through Exact, Count advanced to 14, all 14 RTP starts
read active, all 14 explicit stops read idle, and the owner felt the haptics.
Rung 1b is complete. See
`docs/exact-drm-pixel-runs/20260807T130734Z-n-silver-rt6010-stock-rtp-zero-input.md`
and
`docs/exact-drm-pixel-runs/20260807T190921Z-n-silver-rt6010-stock-rtp-attended.md`.

### 2. Real text

Deliberately decoupled from the GPU. Skia and Vello both want one, which would
make "real font" depend on the entire Adreno/Mesa bring-up and convert a
one-week win into a multi-month one — while leaving nothing on screen that
looks like a UI in the meantime.

A CPU glyph rasterizer into the existing `backend-headless` RGBA8 path lands
in days and looks real immediately. GPU acceleration then becomes rung 15, and
is a substantially better moment arriving *after* there is a UI worth
accelerating. Two moments instead of one, cheap one first.

This does not decide the eventual 2D API. LLP 0003 owns that.

**Host implementation prepared 2026-08-05.** `backend-headless` now has an
additive Exposure Sans renderer for `StyledGlyphBlocks`. The ordinary
`HeadlessBackend::new()` path remains the byte-identical 5x7 fixture renderer;
the Exact host selects real text explicitly with
`EXPOSE_TEXT_RASTERIZER=exposure-sans`. The CPU payload now embeds the owner-selected V2 variable TTF (884,384 bytes; LLP 0092 § V2 working baseline),
selecting requested weights 100–900 and optical sizes 14–32, and reads no font
from the phone filesystem. The former 400/700 static pair cost 893,960 bytes. Exposure Sans is a modified version of Inter,
copyright (c) 2016 The Inter Project Authors, used under the SIL Open Font
License 1.1; the embedded faces ship with `OFL.txt` alongside them (LLP 0158).

The interim parser is `ttf-parser`, feeding an in-tree nonzero-winding
grayscale scan converter. The 2026-09-12 refinement adds pure-Rust Rustybuzz
run shaping: the app and font harness now consume OpenType glyph positions,
including kerning and supported accent composition/mark offsets. The quiet-UI
pass also rasterizes fractional glyph positions and layer scaling at device
resolution, instead of enlarging logical-pixel masks. Paragraph
bidi, script itemization, a font fallback chain, and TrueType hint execution
remain outside this path. It targets the rung's embedded, trusted-font UI
and does not revise LLP 0006's eventual FreeType/HarfBuzz/Skia direction;
see [the interim shaping contract](./0006-fonts-and-text-rendering.rfc.md#interim-cpu-text-shaping).
Host specimens live under `docs/text-rasterization-samples/`. Since
2026-09-26 the rasterizer also fits small text vertically (below 24 device
pixels per em; LLP 0006 § Rendering configuration).

**Rung 2 completed 2026-08-06.** Image 171 selected
`EXPOSE_TEXT_RASTERIZER=exposure-sans` for the Exact child and emits the
selected mode plus embedded-font byte count before presenting Count:0. The
machine marker was present and the owner reported that `Count: 0` looked
curved. The text was too small for comfortable use, which motivated the 3×
phone composition above, but size does not negate the real-glyph observation.

### 3. Glyph

Stock-side inventory identifies two Awinic AW20144 I2C LED-matrix controllers
at addresses `0x20` and `0x21`. Each has 144 PWM slots, and N-PINK stock
describes one 13x13/169-slot Glyph matrix. The driver exposes LED-class
whole-bank brightness and a direct frame-like brightness map; it is not a DRM
framebuffer. Vendor userspace and the five external stock-effect files are
unnecessary for the rung-3 success condition, which is only to make the Glyph
visibly light and then turn it off.

The module-acquisition blocker is resolved. The exact `2601281407`
`leds-aw20144.ko` (SHA-256 `53df141e...`, byte-identical to the `2603231635`
OTA module) is present in the local N-SILVER `vendor_dlkm` recovery archive
and covered by
`docs/d6-fleet/manifests/20260806-n-silver-2601281407-vendor_dlkm-modules-sha256.txt`.
It has no module dependencies; `i2c-msm-geni.ko` (row 123 of the inherited
171-row closure) is its only supplier ordering constraint.

ACM-163-derived image 186
(`bootimg-exactphone-n-silver-glyph-aw20144-from-acm163-186`) packages that
module and a tap-gated whole-bank discriminator mirroring the proven image-185
RT6010 integration. Its 2026-08-07 unattended zero-input run loaded the module
but found exactly one AW20144-owned LED-class node, `matrix-leds`, so its
exactly-two-node arming assumption failed before the UI. That class-node count
does not determine whether client `0x21` exists or binds: one class device may
span both controllers, and the image did not capture the I2C device inventory.

Image-187 source (`bootimg-exactphone-n-silver-glyph-matrix-from-acm163-187`)
therefore records the AW20144-owned LED-class node set as found, with at least
one node required. Each node must resolve through `device/driver/module` to
`leds_aw20144`, have a distinct canonical device path, expose maximum
brightness at least 64, and read idle zero; arming remains read-only. The host
also emits a bounded inventory for every I2C device named for AW20144 or bound
through that module, including unbound named clients, plus the real driver
directory for each selected LED node. Each accepted genuine `fts_ts` tap then
produces the RT6010 pulse plus one bounded brightness-64 light / 400 ms hold /
zero-off sequence across every selected node, with N-ary readbacks. If uniform
brightness does not expose a useful visible segment, map one low-brightness
slot at a time; do not expand the rung into Nothing animation reproduction or
`/dev/led_strips` streaming.

**Rung 3 completed 2026-08-08.** Image 187's unattended zero-input run armed
the as-found single `matrix-leds` node and its I2C inventory settled the
client question: `0-0020` bound to `matrix-leds`, `0-0021` present with
`driver=none`. The attended run then accepted 33 genuine taps, each with the
RT6010 pulse plus one brightness-64 / 400 ms hold / zero-off sequence,
`on_readback=64` and `off_readback=0` on all 33. The owner observed the whole
Glyph circle lighting per increment with everything else unchanged. The
`0x21` bind gap is recorded as follow-up, outside this rung's acceptance. See
`docs/exact-drm-pixel-runs/20260808T064711Z-n-silver-glyph-matrix-attended.md`.

### 4. Reproducible known-good build

ACM-163 was the correct regression oracle for touch, text, and haptics. The
independent rung-1 image still dies in the kernel at about 0.25 seconds while
trying to unpack its initramfs, before userspace can execute. The successful
successor images also retain an explicit noncredit module-archive mismatch.
Neither fact invalidates the completed physical checkpoints, but extending
the workaround forever would turn a safe recovery decision into foundational
debt.

This rung succeeds when a clean, pinned, documented build path reproduces the
known-good boot and can repeat one genuine tap, Exposure Sans text, and one
felt RT6010 response. It must either fix the initramfs regression or explicitly
retire that broken construction path in favor of a reproducible ACM-163-derived
one. Each exercised hardware boundary must use exact-build inputs or preserve
an explicit mismatch and noncredit claim ceiling. It does not require solving
every future module before later rungs may start.

**Rung 4 completed 2026-08-08.** Two corrections and one confirmation closed
it. First, the failure framing was wrong: the rung-1 kernel unpacks its
initramfs correctly under QEMU on a Hetzner builder — the unpack runs on an
async kernel thread while init continues concurrently, so the phone log ending
at the unpack banner never localized the fault (the leading remaining suspect
is the 727-character kernel command line versus the known-good 288). Second,
the rung-1 construction path was explicitly retired rather than fixed; see
`issues/20260807-rung4-initramfs-regression.md`. The replacement is the pinned,
byte-reproducible ACM-163-derived path in
`docs/nothing-acm163-reproducible-build.runbook.md`, which required fixing two
real nondeterminism sources (locale-dependent manifest sort order and an
ephemeral module-signing key, now pinned). The hardware-proven image-185
artifact was rebuilt bit-for-bit on a different machine, and the attended
spot-check then booted that reproduced artifact on N-SILVER: 21 genuine taps,
Exposure Sans text, and a felt RT6010 pulse per tap, owner-observed. See
`docs/exact-drm-pixel-runs/20260808T001422Z-n-silver-acm163-reproduced-build-attended-spotcheck.md`.
The module-archive mismatch remains an acknowledged claim ceiling — now stable
and auditable, not resolved.

### 5. Direct-manipulation scroll

A tap proves discrete input. This rung proves continuous interaction: a list
must remain attached to a held finger as genuine FocalTech move events pass
through `product/input` and the exact-adapter. The first acceptance target is
correct motion at a measured stable refresh rate, even if that is 60 Hz. It
requires persistent contact state, move routing, event coalescing, repeated
Exact projections, and bounded frame-latency telemetry.

The physical oracle is simple: while the finger moves, the list follows it in
the same direction without jumps or disappearing. The machine chain must bind
each projection to live ABS_MT input; replayed coordinates or a host animation
do not complete the rung.

**Machinery staged 2026-08-08.** The merged host foundation (pointer capture,
`ScrollAdapter`, coalescing) is wired through stage0 as
`EXPOSE_RUN_TARGET=direct-scroll`: the Exact external worker serves the real
`exact.native.direct-scroll` producer on the `fc8775a9` streaming lineage
(pin `24c65ab5b6`), every Down/Moved/Up dispatch is bound to the Exact-issued
handler with receipt and host-sequence cross-checks, and per-action
frame-latency plus a session summary satisfy the telemetry requirement.
ACM-163-derived image 188 (`6507b0e8...`) armed the scroll scene on N-SILVER
in a zero-input validation — `scroll=armed items=8`, five-minute genuine
`fts_ts` wait, zero accepted events, orderly stock return. The rung awaits
one attended drag session. See
`docs/exact-drm-pixel-runs/20260808T164834Z-n-silver-direct-scroll-zero-input.md`.

**The image-188 attended attempt was rejected one Moved deep** — an f32/f64
offset-arithmetic divergence at the phone's 1/3-pixel logical coordinates,
which zero-input validation could never see. The fix makes the producer's
f64 arithmetic the single source of truth, mirrored bit-exactly by the
adapter and validated strictly in the padding domain, and adds a
real-producer drag-parity self-check to the host gate so a broken drag
protocol can no longer survive to an image. The 157 ms per-commit frame
latency observed across these runs is recorded as rung 8's starting
baseline. Successor image 192 carries the fix; the attended session
repeats on it. See
`docs/exact-drm-pixel-runs/20260808T211952Z-n-silver-direct-scroll-attended-rejection.md`.

**Image 192's attended run then exposed a second, distinct bug.** The offset
fix worked — the list actually scrolled (offset 48→41 under the finger) —
but the next projection was rejected `invalid-geometry` when a fractional
finger delta produced a fractional offset (33.667). The producer's kernel
lays the list out through taffy, which rounds every box to whole device
pixels (row 0 at paddingTop 49.667 became y=50), while the adapter
reconstructed raw fractional geometry. The geometry invariant now has one
shared source of truth — taffy's pixel rounding, applied by both the
validator and the fixtures — and the host drag-parity self-check is extended
to a fractional multi-move drag that reproduces `invalid-geometry` against
the real producer before the fix and passes after. Image 193 carries both
correctness fixes.

**Correctness is met; smoothness is not, and it blocks the rung.** Each
interaction frame presents at ~157 ms (~6 fps) and the touch backlog grows
under fast motion. The cost is decomposed in
`docs/exact-drm-pixel-runs/20260809-direct-scroll-latency-assessment.md`:
host compute is ~22 ms, and the ~130 ms remainder is the DRM
`present_and_prove` — a per-frame writeback-connector pixel-proof that is
correct for discrete authenticated commits but architecturally too expensive
per frame for continuous scroll. Reaching "continuously follows a held
finger" requires decoupling presentation from proof (prove-sampled or
vsync-cadenced present, or a dirty-rect/plane-offset shift), which changes
the present contract and belongs with rung 8. Rung 5 is not complete until an
owner sees smooth tracking.

**Smoothness met 2026-08-12 (rung 5 complete).** The prove-sampled present path
(LLP 0163, `baca2dd`) was built into image 201 (successor to 193, gate
`c438b484` reused — the run target is runtime-selected) and run on N-SILVER.
Two pieces of evidence, one machine and one felt:

- *Machine (present-path validation):* the gate's built-in scroll replay/parity
  proof drove a synthetic gesture sequence through the real DRM present path —
  interior frames flip-only, writeback readback sampled not per-frame
  (`scroll=proof-cadence every_n=30`, 196 `flip-only-sampled` + 18 `full`
  frames, `scroll=proof-summary status=complete`) — at **~16–25 ms/frame, down
  from image 193's ~157 ms**. The ~130 ms per-frame writeback bottleneck is
  gone. (This is synthetic input exercising the real present contract, not a
  capture of the owner's finger.)
- *Felt (owner):* the owner physically dragged a list and reported it "felt
  very responsive," correctly noting the absence of iOS-style bounce/overscroll
  (that is rung 6 fling physics, not this rung).

Together these satisfy rung 5's completion condition ("an owner sees smooth
tracking"). Evidence: `n-silver-scroll-201/runs/20260812T045641Z` (bench). The
formal attended DirectScroll transaction (`scroll_physical_observation`) is
still owner-required and can be captured in a dedicated attended run if a
recorded owner-drag artifact is wanted. This does **not** reach rung 8's
headline — ~16–25 ms is ~40–60 fps, not the 8.3 ms of 120 Hz; closing that gap
is the LLP 0163 follow-on (render optimization, release/aarch64, possibly a
dirty-rect/plane-offset present).

### 6. Fling physics

Once direct manipulation is correct, finger release should transfer velocity
into deterministic deceleration and a stable stop. LLP 0034 specifies the
physics. This is deliberately separate from direct manipulation and 120 Hz so
a failure can be localized to release velocity, integration, bounds, or frame
pacing rather than treated as one large “scrolling failed” result.

**Mechanism implemented 2026-08-12; feel deferred (rung NOT complete).** A
compositor-driven fling + overscroll bounce (LLP 0034 physics) was implemented
host/adapter-side in `tools/exact-native-host/src/scroll_physics.rs` +
`main.rs` (commit `a76937d`) — weighted-least-squares velocity capture over the
last ~100 ms, time-continuous exponential-decay fling, logarithmic rubber-band,
critically-damped overscroll spring, applied as a present-time translation on
top of the producer's hard-clamped offset (the Exact producer was **not**
changed). Unit + gate self-checks pass, and image 202 ran on N-SILVER: an
owner flick fired the physics (`fling=begin` ×4, `overscroll=stretch` ×40).
But the felt result was poor and the rung is **not** claimed complete. Root
causes, all real: (1) the demo list is only 8 items in a 320×240 viewport, so
there is almost no scroll range — every flick immediately hit a bound
(`fling=settle distance=0.000 final_offset=96`), producing near-continuous
edge-bounce rather than coasting; (2) the scroll payload exited early (~15 s
rather than the 5-minute window); (3) the v1 constants (ζ=1.0 critically
damped, no "alive" overshoot; C=0.55; cap 0.33·viewport) are untuned; (4) the
present-translation caveats (whole frame incl. the host DONE button translates;
producer offset not driven during fling, so the next drag can jump). The owner
judged it "all over the place… could be made to feel good with a ton of work"
and deliberately shelved further tuning. To resume: a larger content list,
fix the early exit, drive the producer offset (not just a present translation)
during fling, and iterate the constants against felt feedback. Evidence:
`n-silver-scroll-202/runs/20260812T083920Z` (bench).

**Early-exit root cause found; range + tuning landed off-device 2026-08-22
(rung NOT complete — no device run yet).** Re-reading the run-202 ACM log
located the true early-exit mechanism: not timing at all — the session died
with `direct-scroll_replay_history_exceeds_its_reviewed_bound` at
`host_sequence=98` when the accumulated replay history crossed the generic
64-frame ceiling shared with the counter. Fixes and changes, all verified by
the host gate's built-in corpus including **real-producer** ready parity and
drag parity on the Minisforum gatebuild:

1. **Scroll-specific replay ceiling.** New adapter constant
   `MAX_SCROLL_REPLAY_FRAMES = 20_000` (300 s × ~60 events/s an Exact
   round-trip sustains; byte ceiling unchanged) used by
   `validate_scroll_replay`, `normalize_scroll_projection`, and an orderly
   `session=reviewed-replay-bound` finish in the scroll loop mirroring the
   counter loop. Counter bounds untouched.
2. **Real scroll range (cross-repo).** Producer (`exact-native-ui`
   `direct_scroll.rs`, pin `fc8775a9` streaming lineage) and adapter mirror
   moved from 8 items / `[0, 96]` to **40 items / `[−1544, 0]`** (~8.5
   viewports of travel; list top anchored at offset 0, bottom at MIN via
   `16 + MIN + 39·44 + 36 = 224`). Initial offset 0. The worker's independent
   state-restore path (`live_root.rs`) had its own hardcoded `48.0` default
   and `(0.0..=96.0)` admission check — it rejected every mount until aligned
   to the component constants; the failure surfaced as an opaque worker-fatal
   Diagnostic before the reconnect tracker's `XN_SEQUENCE_GAP`. Host gate
   node-count bounds updated 26→122 and the region children allowlist is now
   count-derived; drag-parity script extended past both clamp bounds.
3. **Physics retuned for the first felt A/B:** ζ=0.85 (LLP 0034 "alive"
   overshoot), settle floor decoupled at 120 pt/s (the λ≈0.12/s exponential
   tail to 50 pt/s coasts tens of seconds unbounded), frame cap 2400, and the
   overscroll entry-velocity cap made exact for any ζ.

Exact-side delta recorded as
`/home/ccheever/scroll-188-gatebuild/exact-scroll-delta-v2-rung6.patch`
(SHA-256 `953ae88caf6e0de79ab4b67a9a0186245da7ff9f3d9c0499ff72fdc7faab5e14`)
against pin `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`; rebuilt gate binary
SHA-256 `7455988092c33fe9226223b88f8dbf01dfc03bfb1181640de56f08270dbf7236`.
That was the remaining path as of 2026-08-22. N-BLACK was subsequently
owner-authorized for unlock, the runner was ported to Bones with immutable
serial and USB-port pinning, and the exact installed-build module archive was
used.

**Complete 2026-08-24.** N-BLACK image 007 (`boot.img` SHA-256
`4833ace5dae448ff1aee739ac25ef110ff91e09e7de92520fc90a1d639f9ce52`)
fixed release-velocity capture and kept the viewport, background, and DONE
control fixed while compositing the clipped list at its persistent scroll
offset. The attended run recorded 13 physical fling starts, 632 post-release
frames, 13 stable settles, five nonzero coast distances, 29 overscroll
stretches, eight spring-backs, an authenticated direct-scroll transaction, and
DONE completion. The owner confirmed visible coast/deceleration/stable stops,
distinct short-versus-long flicks, and elastic return: “yes yes yes. will still
need to tweak it but the basics are there.” Exact stock build `2603231635`,
slot `_a`, returned fully booted. Evidence:
`/Users/ccheever/n-black-rung6-007/runs/20260824T050029Z` on Bones and
`docs/exact-drm-pixel-runs/20260824T050029Z-n-black-rung6-fling-attended.md`.
The image remains an explicit `noncredit-diagnostic`; this rung result does
not claim LLP 0137 item 12, LLP 0147 `DeveloperPixelProof`, or LLP 0151
on-device credit.

### 7. Cold boot and persistent rootfs

Every phone integration run so far is `fastboot boot` — temporary, tethered,
and restored to stock. The first cold power-on into Expose is the ownership
moment, and persistent state makes it more than a demo.

This is **LLP 0120 S1a/S1b**, not LLP 0137's Gate A. Gate A is the
vendor-island ladder (Gate A authorizes building an island from static
analysis; Gate B0 is the first gate permitting any vendor-island userspace to
execute; B1 authorizes creditable execution). Gate A-0 is a separate
determination covering lawful provenance of device-sourced artifacts and
flash authority. Neither governs this rung.

What governs it: S1a's rootfs target decision record, S1b's destructive write
and persistence proof, LLP 0107's persistent-write evidence discipline, LLP
0113's recovery ambiguity (service-tool slot labels versus `_a`/`_b` versus
UFS boot LUN selection), and LLP 0151's human stop boundary for flashing or
materially modifying a physical device.

It is further along than it looks. `docs/nothing-rootfs-target-decision.md`
exists and selects `metadata` as the primary target with `userdata` as
fallback; Clear approved `metadata` as the D6 target; the first destructive
write and readback passed for the rootfs seed. S1 remains incomplete until a
marker is written and read back from a visible Expose shell after reboot and a
physical power cycle.

The concrete procedure is active in
[LLP 0162](./0162-nothing-s1b-cold-boot-persistence-procedure.plan.md)
(`Active`). It splits this rung into stage 7a — the metadata-only S1b
persistence proof from a `fastboot boot`-supplied image — and stage 7b, the
`boot_a` install that removes the tether. Stage 7a ran on N-SILVER; the owner's
2026-08-23 directive authorizes stage 7b on N-BLACK-CASE only. LLP 0162 §6.5
pins that unit, exact-build candidate, exact stock restore, sole-partition
write scope, and attended observation sequence.

**Stage 7a completed 2026-08-12 on N-SILVER.** A marker token
(`NSILVER-S1B-20260812T033957Z-5139a777`) was written to the `metadata`
partition from the visible Expose surface (`marker=written`), read back
unchanged after a normal reboot, then read back **again unchanged after a
physical power cycle** (`marker=readmark` in the `06-powercycle` bundle), with
the owner confirming the same token on the phone at all three taps. Only
`metadata` was written; no boot-chain/`userdata`/GPT write; the image was
`fastboot boot`-supplied, so this is 7a, not 7b. Evidence bundle:
`20260812T033956Z-n-silver-s1b` (Builder 3). The attended run was blocked
first by a stale bench runner pin
(`issues/20260811-s1b-bench-runner-image-pin-drift.md`) and then by a real
two-layer bug in the Exact host's S1b marker handshake — a token-wait/ACM-enum
timing race and a shared-channel line-framing overflow, only observable by
actually running `--execute`
(`issues/20260811-s1b-mark-token-handshake-races-acm-enum.md`, now resolved);
both fixed in `tools/exact-native-host/src/main.rs` (commits `2aea6ed`,
`587cfb4`) and validated to the tap prompt before the write.

**Stage 7b completion, 2026-08-23/24 UTC.** The owner directed rung 7b on
N-BLACK-CASE (`00333366J002730`). Its bootloader is unlocked, slot `a`, and the
installed EEA build remains `2604241447`. Exact published stock `boot.img`
restore SHA-256 `9fd6503e…beb6` and exact-build candidate 012 SHA-256
`fb7c6b00…e392377` are staged on Bones. Candidate 012 uses the exact 260424
boot donor and a 174-row installed-release module closure, including
replacement of the one changed inherited module rather than carrying it across
builds. Candidates through 010 accidentally embedded an x86-64 host and were
ineligible. Candidate 011 corrected the architecture but its pre-routing DONE
test could consume the first real contact; candidate 012 replaces that one
static AArch64 branch with a deterministic `nop` and otherwise retains 011's
pinned init, payload, and tool.

The final attended temporary run, `20260823T234301Z-temporary-boot`, recorded
367 accepted scroll events and 396 accepted DRM atomic submissions, returned
to fastboot after 339 seconds, and restored exact stock. The runner then wrote
only `boot_a` in `20260823T234933Z-flash` and stopped in fastboot. The owner
physically powered off, disconnected USB, pressed Power, and observed the
Expose list on-panel without an intervening host command. The bounded image
returned to fastboot, and `20260824T000636Z-restore` restored only the exact
stock `boot_a` and verified build `2604241447`, slot `a`, full EEA fingerprint,
and stock kernel. Stage 7b is complete. The interaction still has visible
overscroll/item-circulation roughness, tracked separately in
`issues/20260823-n-black-case-scroll-overscroll-and-item-circulation.md`;
that does not weaken the cold-boot oracle. Full evidence:
`docs/exact-drm-pixel-runs/20260823T234933Z-n-black-case-rung7b-untethered-cold-boot.md`.

#### 7c. Trustworthy update and recovery

Untethered boot alone is not a distributable operating system. This rung
exercises LLP 0066/0068's conservative A/B contract on one explicitly
authorized unit: install a signed known-good version into the inactive slot,
boot it, preserve user data, and commit it only after visible interaction;
then stage a deliberately non-booting or non-committable test version and
prove bounded automatic rollback to the former slot with the same user data.

The same acceptance must reach recovery without a development host, perform a
factory reset, and export enough failure evidence to explain which slot and
version failed. Before credited execution, the governing Decision must state
whether the device can use an Expose-controlled AVB trust anchor or is an
explicitly unlocked/integrity-only product. Payload signing, boot-time trust,
and runtime component verification remain separate claims. This rung does not
authorize a flash, alter rollback indices, or select an OTA format by itself.

### 8. Measured 120 Hz interaction

The accepted scroll interaction now becomes the first visible performance
test. The 120.3 Hz timing generator is already measured, but a mode label is
not proof of presentation rate. Completion requires the direct-manipulation
and fling behavior to remain correct while frame timestamps demonstrate the
target cadence and expose dropped or repeated frames. GPU acceleration is not
part of this rung unless measurement shows it is required.

### 9. Power and thermal sanity

The current panel result forces SGM rails as a diagnostic. That is suitable
for a bounded attended experiment, not an extended phone session. This rung
recovers the stock-equivalent rail transition or another reviewed native
sequence, removes always-on diagnostic forcing from the ordinary path, and
runs a bounded extended display/input session with recorded power and thermal
state. Unexpected heat, uncontrolled charging behavior, or a rail that cannot
close fails the rung even if the screen remains visible.

The ordinary-path result must also bind battery-gauge and charging state:
reported capacity/current/voltage must be plausible, charging must enter and
leave reviewed limits, and a thermal or charger fault must not be hidden by a
still-responsive UI.

#### 9b. Daily-driver standby

This is the first phone-shaped power result rather than a bounded display
experiment. With cellular registration maintained and no development tether,
run at least one overnight idle interval. Retain entry/exit battery energy,
thermal state, suspend residency, modem registration, kernel wake reasons,
and every user-visible wake. The acceptance threshold for "acceptable drain"
must be frozen before the credited run against stock on the same unit and
radio conditions; a percentage-only battery reading is insufficient.

The phone must still accept touch, data, and a call attempt after the interval.
Rung 9b does not award call or event-wake credit; it establishes that the
power state in which those events must arrive is viable.

### 10. Suspend and wake

The least glamorous checkpoint is strategically one of the most valuable.
Screen off must quiesce display, touch, and haptic state; wake must restore the
same Exact state and accept the next real input. Power management is a classic
reason alternative phone systems become unusable, so this stays ahead of the
app capstone even though the flexible track permits earlier work elsewhere.

**Real suspend enters cleanly; the true blocker is the msm DSI panel resume
(2026-08-23).** Candidate 328 moved the USB link teardown onto the phone
(`dwc3_msm` `mode=none`), which reaches controller LPM in 250 ms and lets the
dwc3 `prepare` hook admit `PM: suspend entry` with no `-EBUSY` — the first true
suspend entry on this device, ending the week-long `-EBUSY` blocker. 328
(s2idle) and 329 (deep S3) both entered but hung; ramoops was blind past
`Suspending console(s)`. Candidate 331 (330 + `no_console_suspend`) exposed the
real cause: device **suspend completes** (touch off, reaches the pm_test
auto-resume checkpoint), but on **resume** the DSI display controller floods
`*ERROR* dsi-ctrl-0: Command transfer failed` (`dsi_ctrl_dma_cmd_wait_for_done`)
and never finishes — the panel re-init hangs. So rung 10's blocker is the msm
DSI panel resume (same wall as candidate 317's 50 ms-then-black), not the wake
source. **Decisive (2026-08-25):** candidate 332 proved the resume hang is
IN-KERNEL — the 331 resume never reached `PM: suspend exit`, so `dpm_resume`
hangs at the msm_drm DSI device `.resume` and never returns to userspace; an
Exact-driven post-resume re-init (332) therefore could not even run. With
`CONFIG_DRM_MSM` unset and `msm_drm.ko` a source-less prebuilt, this is fixable
by neither a kernel patch (no source) nor a userspace fix (control never
returns). The userspace-DPMS family (288-317) hits the same wall from the other
side (the DSI panel enables once at boot but cannot be reliably re-enabled after
a disable). So rung 10 is blocked by the source-less DSI driver's inability to
reliably re-enable the panel after power-down, by any trigger. `-EBUSY` and
suspend entry are solved (milestone banked); completing rung 10 needs the
Nothing/Qualcomm vendor display source, or the rung pauses until it is
available. Do not spend more device time on userspace suspend/resume candidates
here — the ceiling is proven. See the candidate history below. The Exact host
treats screen-off as
one explicit transaction: confirm RT6010 `play=0`, close the FocalTech evdev
descriptor and discard queued contacts, then preserve the connector, mode,
plane, framebuffer, and resident Exact Count: 0 state while setting connector
DPMS off. On this driver the legacy DPMS ioctl completes the CRTC `ACTIVE=0`
transition but can remain blocked afterward. Candidate 315 proved that behavior
directly: the kernel independently accepted the delayed `ACTIVE=1` wake while
the calling userspace owner never returned from its earlier DPMS-off ioctl.

The accepted software candidate therefore duplicates the same attested DRM file and
pre-readies a sacrificial OS thread that owns only the blocking DPMS-off call.
The resident Exact state owner arms a private diagnostic endpoint in built-in
generic DRM core for 5250 ms, dispatches that thread, and remains scheduled.
The 250 ms dispatch guard preserves about five seconds of visible panel-off
time. The `system_highpri_wq` worker copies only the retained CRTC state,
changes `ACTIVE` from `0` to `1`, and submits the downstream driver's
nonblocking atomic commit without depending on post-off userspace scheduling.
The resident owner polls the kernel-owned transaction for up to nine seconds,
requires exact accepted status, then reopens `fts_ts` and proves unchanged
Count: 0. The sacrificial thread owns no Exact state and is bounded by the host
process lifetime.

The endpoint lives in `drivers/gpu/drm/drm_debugfs.c`, not the disabled GKI
`CONFIG_DRM_MSM` sources. The stock downstream `msm_drm.ko` remains byte-for-
byte unchanged and receives the commit through its installed generic DRM
callbacks; the diagnostic adds no exported symbol or structure-layout change.
No second modeset, out-fence wait, or vblank query follows. The owner's direct
panel observation is still the visible completion authority. A failed or
timed-out submit, changed state, resident-owner entry into the blocking ioctl,
or negative owner observation fails closed.

Two N-SILVER software-only runs narrowed the completion primitive. Image 288
disabled the route with a nonblocking atomic commit, but its out-fence never
signaled after the CRTC stopped producing vblank; that fence cannot be the
screen-off completion boundary. Image 289 changed only that transition to one
blocking `ALLOW_MODESET` ioctl. It proved haptic idle, touch descriptor close,
completed display disable, and the five-second interval, then blocked in the
fresh wake modeset until the stage-0 watchdog killed the host. It therefore
does **not** claim wake success. Evidence is
`/home/ccheever/n-silver-rung10-suspend-wake-288/runs/20260818T025611Z` and
`/home/ccheever/n-silver-rung10-suspend-wake-289/runs/20260818T030433Z` on the
Minisforum. The latter log's later N-CLEAR cellular epoch is unrelated. The
current runner pins ACM to N-SILVER's physical `usb:3-2` path; it may reopen
that one path across suspend re-enumeration but cannot capture another phone.

Image 290 (`boot.img` SHA-256
`96743153ea32cca058c72d27e058e9a2a03a90f225064a5234c2a2897b4804b8`)
then proved that Qualcomm's stock `DisplayEarlyWakeUp` ioctl is not the missing
primitive. The ioctl was accepted, but the following fresh wake atomic commit
still blocked until the 600-second watchdog killed the host. That classified
failure is
`/home/ccheever/n-silver-rung10-suspend-wake-290/runs/20260818T045830Z`.
Together, images 288–290 reject manual inactive-route KMS as the rung's
suspend/resume implementation on this device.

Images 291–294 tested actual suspend-to-idle and rejected it for this tethered
stage-0 lane. Linux reached device PM, but Qualcomm `dwc3_core_prepare` returned
`-EBUSY` with `peripheral mode still active`. Disabling the parent USB wake
source and then unbinding the configfs gadget did not change that physical-role
condition. This is a cable-attached USB-controller constraint, not evidence
that Exact state or the panel transaction failed.

Image 295 then proved the preserved-route half-cycle: haptic idle, touch-reader
close, the blocking DPMS-off completion, retained route, and the full
five-second interval. Its optional Qualcomm `DisplayEarlyWakeUp` hint blocked
until the 600-second watchdog, so DPMS-on never ran. Image 296 removed exactly
that hint and proved the blocking legacy DPMS-on commit itself hangs after the
successful five-second off interval. Evidence is
`/home/ccheever/n-silver-rung10-display-dpms-preserved-route-296/runs/20260818T072454Z`.

Candidate 297 changed only the wake submit: it set the retained, attested
CRTC's `ACTIVE` property to `1` with `NONBLOCK|ALLOW_MODESET`, avoiding both
296's blocking compatibility ioctl and 289/290's full graph reconstruction.
That minimal request returned accepted. A direct ACM evidence write then
stalled until the watchdog boundary; once released, the redundant full Count:
0 submit reproduced the known blocking wake failure. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-nonblocking-297/runs/20260818T080728Z`.
Candidate 298 bounded ACM writes but was not executed because that delayed
evidence had already isolated the redundant second submit.

Candidate 299 retained the accepted `ACTIVE=1` transaction and replaced the
redundant KMS submit with current-vblank progress. Its first `WAIT_VBLANK`
query blocked until the watchdog, proving that legacy vblank sampling is not a
bounded completion primitive for this wake. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-vblank-proof-299/runs/20260818T141617Z`.

Candidate 300 added CRTC `OUT_FENCE_PTR` to that same minimal wake submit. The
ioctl returned with an issued fence, but the next direct ACM marker write
blocked before the three-second poll could begin. Its regular-file copy was
replayed by the watchdog, making this a classified evidence-transport failure,
not a fence result. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-out-fence-300/runs/20260818T144647Z`.

Candidate 301 changed only that transport boundary, but its run reached
`wake=display-reactivate-begin` and never recorded ioctl acceptance. The
nominally nonblocking atomic ioctl slept inside the kernel until the 600-second
watchdog killed the host. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-out-fence-301/runs/20260818T150706Z`.
Together with candidate 297's returned submit, that run establishes a timing-
dependent ioctl boundary that a userspace fence poll cannot reliably bound.

Candidate 302 moved only that device-specific ioctl into the isolated helper,
but one direct ACM marker remained between the completed five-second off
interval and the helper call. That marker blocked; at the watchdog boundary
the regular file replayed only `wake=display-reactivate-begin`, proving the
helper never ran. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-302/runs/20260818T153655Z`.

Candidate 303 moved the file-only boundary before that wake-begin marker. Its
run completed DPMS-off, but the owner observed a persistently black panel and
the watchdog replay contained no post-interval marker. The host never returned
from the five-second `thread::sleep`, so the wake helper never ran. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-303/runs/20260818T195625Z`.

Candidate 304 replaced only that sleep with an absolute monotonic busy-wait.
Its run again recorded nothing after completed DPMS-off before the watchdog,
so the submitting task stopped progressing before it could invoke the wake
helper. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-304/runs/20260818T201927Z`.

Candidate 305 pre-armed the raw-cloned helper before DPMS-off and triggered it
as the first operation after the completed disable. At the 600-second boundary,
the watchdog replayed `suspend=display-quiesced` but no helper-result or
post-interval marker. The owner saw Count: 0 for only about 50 ms followed by a
persistently black panel; that is not accepted wake restoration. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-305/runs/20260818T211526Z`.

Candidate 306 moves the helper trigger to immediately before the DPMS submit,
after disabling direct ACM transport. The helper can therefore start its
interval without depending on the disabling ioctl's return or any post-off
userspace operation. It was built but not executed because it did not prove the
raw child had actually been scheduled before the parent entered DPMS.

Candidate 307 adds a dedicated child-to-parent readiness pipe. The parent does
not enter DPMS-off until the child has sampled the monotonic start time and
acknowledged that it is running the five-second deadline. It performs no
out-fence wait, vblank query, second modeset, or redundant frame submit. Its
software-only run reached `suspend=display-dpms-off-begin` but retained neither
the readiness marker nor a later wake result before the 600-second watchdog.
Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-307/runs/20260818T213946Z`.
The watchdog reboot returned exact stock automatically after about three
minutes, and ten further serial-pinned probes were clean.

Candidate 308 replaces the child's post-readiness busy loop with an absolute
`CLOCK_MONOTONIC` kernel sleep, allowing the parent to resume even under a
constrained inherited scheduling class, and bounds readiness to three seconds
so a failed handoff cannot consume the lifecycle watchdog once the parent can
resume. Its software-only run produced the same pre-readiness boundary as
candidate 307: no readiness marker or later wake result before the 600-second
watchdog. This shows the new sleep was never proven to start and narrows the
next candidate to the raw child's pre-ACK operations. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-308/runs/20260818T220947Z`.
The reboot did not return through the runner's complete window, fifteen rapid
serial-pinned probes, or five further ten-second probes; ADB, fastboot, and
low-level `usb:3-2` were all absent. Its `boot.img` SHA-256 is
`d152967bbb6ba002e7c143b0ae58f32aaf7e60ddd91d6da14669f40f73547191`;
native integration passes 24/24 and the local DRM adapter suite passes 17/17.
It is staged at
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-308` on the
Minisforum. Rung 10 remains incomplete until a clean software cycle and stock
postflight pass, and the owner directly observes the panel off/on interval,
unchanged Count: 0, then Count: 1 plus one physical haptic click from the first
post-wake tap. The artifact remains noncredit-diagnostic under LLP 0137/0151
because it retains the acknowledged adjacent-build module archive.

Candidate 309 removes libc/vDSO wrappers from every raw-child operation around
the readiness boundary: descriptor close, trigger read, monotonic sampling,
readiness write, absolute sleep, DRM ioctl, and result write all use direct
syscalls. This tests the remaining hypothesis that the post-clone child
inherited an unusable libc runtime state before it could acknowledge. Its
`boot.img` SHA-256 is
`03dcb053b3ab67d238a00fb2665a3d13e97c251f93e2a83b6a5acbb8dc410fcc`;
native integration passes 24/24 and the local DRM adapter suite passes 17/17.
Its software-only run at
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-309/runs/20260819T014939Z`
again stopped after `helper-prepared` and the pre-DPMS marker, without readiness
or a wake result before the watchdog. Its reboot did not return automatically;
the owner restored exact stock and five follow-up probes passed.

Candidate 310 replaces raw clone with a fresh `posix_spawn` plus exec image.
Four explicitly inherited descriptors carry trigger, two-phase readiness,
result, and the existing DRM file description; the helper reconstructs all
pointer-bearing atomic storage after exec. The real-phone run at
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-310/runs/20260819T051234Z`
proved startup acknowledgment, then stopped before retaining a parent-side
trigger marker or later result. This rejects helper creation/initialization as
the boundary and leaves the trigger-adjacent marker plus DPMS submit unproven.
The runner and twenty additional rapid/delayed probes found no ADB, fastboot,
or low-level `usb:3-2` after its reboot.

Candidate 311 removed the marker write between trigger acknowledgment and
DPMS-off. Every later marker bypasses both ACM and Rust's stdout mutex by
writing directly to stage0's O_APPEND evidence file. Native integration passes
24/24, the local DRM adapter suite passes 17/17, a native helper self-check
proved both readiness phases and bounded result propagation, and static
AArch64 construction passes. Its `boot.img` SHA-256 is
`eca71f5e1c6915c4bd82b33c2f264d080b73c7f16865f8dd6b9dd12767f9b425`.
Its software-only run at
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-311/runs/20260819T053943Z`
proved exact stock preflight, Count: 0, exec-helper startup, and entry into
DPMS-off, but retained no trigger, DPMS completion, or wake result before the
600-second watchdog. The acknowledged reboot did not return stock ADB through
the runner's complete window. This rejects the marker-placement and Rust stdout
lock hypothesis; the next candidate must distinguish or replace the overlapping
DPMS-off and retained-route wake submissions.

Candidate 312 moved the delayed reactivation into a kernel worker but was
rejected before staging: it patched `drivers/gpu/drm/msm/*`, while the pinned
GKI has `CONFIG_DRM_MSM` unset and loads the real downstream `msm_drm.ko` from
the initramfs. The new symbols and strings were therefore absent from
`vmlinux`. Candidate 313 moved the same private mechanism to built-in generic
DRM core without changing the vendor module ABI. Its symbols and all three
kernel markers were present in both `vmlinux` and the packed Image, but
pre-stage review found its three-second status timeout was shorter than the
intentional five-second worker delay. Both images were rejected unrun.

Candidate 314 retains 313's generic DRM integration and allows eight seconds
for status: the required five-second panel-off interval plus a three-second
submit margin. Native integration passes 24/24; the static AArch64 host has no
`PT_INTERP`; the kernel source diff touches only
`drivers/gpu/drm/drm_debugfs.c`; candidate 311 and 314 have byte-identical
`Module.symvers`; the downstream `msm_drm.ko` is byte-identical; and image/AVB
construction passed. Its
`boot.img` SHA-256 is
`06b155c1d3e3150e29a1436de3e43ecd6e7357c3efa12b65779c03a49d389d4f`.
Candidate 314 was superseded unrun by the stronger evidence path below.

Candidate 315 adds bounded PID 1 replay of only `EXPOSE_RUNG10` kernel records.
Its software-only run at
`/home/ccheever/n-silver-rung10-display-kernel-reactivate-315/runs/20260819T071221Z`
replayed the exact arm, submit-begin, and submit-done/result-0 sequence. The
kernel worker therefore observed the inactive CRTC and the downstream driver
accepted its minimal nonblocking `ACTIVE=1` submit. The resident host remained
trapped in the earlier blocking DPMS-off ioctl until the 600-second lifecycle
watchdog killed it, so it never polled status, reopened touch, or proved Count:
0. This is a classified failure, not rung credit.

Candidate 316 kept the verified kernel mechanism and moved only the blocking
DPMS-off ioctl into the pre-readied sacrificial thread described above. Linux
backend tests pass 18/18, including its pipe-controlled scheduling-boundary
test; integrated Exact-host tests pass 24/24. The static AArch64 host has no
`PT_INTERP`. Candidate 315 and 316 have byte-identical kernel source diffs
(`8b68ddb1...`), complete `Module.symvers` (`5139c877...`), and downstream
stock `msm_drm.ko` (`b40f4f88...`); the 316 kernel build has no warning/error
diagnostic. Image/AVB construction passes, and the final `boot.img` SHA-256 is
`e401741ace5c54729f8d46a7799df1b34829a6331558a83ef2f88703539f63a6`.

The owner's physical reset restored exact stock at `20260819T134726Z`, and five
guarded samples released candidate 316 at `20260819T134820Z`. Its software-only
run reached sacrificial-thread readiness, kernel arm, and DPMS-off begin. PID 1
again replayed the exact arm, submit-begin, and submit-done/result-0 sequence,
but the resident host emitted no later checkpoint before the 600-second
lifecycle watchdog killed it. The acknowledged reboot did not restore stock by
`20260819T140500Z`. Candidate 316 is therefore a classified failure, not rung
credit. Because ACM was intentionally disabled at the display-off boundary and
the killed payload interpreter never reached its later file-read commands, the
evidence cannot yet distinguish a blocked DPMS dispatch from a blocked status
read or later resident-owner step.

Candidate 317 preserved candidate 316's host and kernel transaction. It changed
only PID 1 to scan at most 131072 bytes from the host's fixed regular output
file and replay at most 32 selected `EXACTPHONE suspend=`, `wake=`,
interactive-ready, and pass lines before the existing bounded kernel-log
replay. The fixed path is opened with `O_NOFOLLOW`; the replay has no dependency
on the timed-out payload interpreter. The integrated PID 1 SHA-256 is
`93252886f60cd6d7252be81af25cbbcb3359a76e109b8195b7b54623aafe8594`.
Candidates 315–317 have byte-identical kernel source diffs, complete
`Module.symvers`, and stock `msm_drm.ko`; candidate 317's kernel build has no
warning/error diagnostic. Image/AVB construction passes, and the final
`boot.img` SHA-256 is
`c82b4568bd3ac15887da99c90255856a35754bc6735fcf2284d55484929c9735`.

The owner's recovery established five consecutive exact-stock samples and
released candidate 317 at `20260819T150146Z`. Its PID 1 replay retained 15
selected host records. The resident owner returned from sacrificial-thread
dispatch, read accepted kernel status, completed the five-second retained-route
interval, released display reactivation, reopened touch, proved unchanged
Count: 0, reached interactive-ready, and emitted
`execution=stage0-noncredit result=passed`. The independent kernel replay again
retained arm, submit-begin, and submit-done/result-0. Its evidence is
`/home/ccheever/n-silver-rung10-display-kernel-reactivate-317/runs/20260819T150146Z`.

The attended candidate-317 run at
`/home/ccheever/n-silver-rung10-display-kernel-reactivate-317/runs/20260819T210021Z`
invalidated those software markers as a wake-completion proof. The owner saw
Count: 0 for only about 50 ms, then the panel remained black. At the lifecycle
boundary PID 1 replayed the same 15 host records and the same kernel
submit-done/result-0. The accepted nonblocking commit had queued behind the
still-blocked DPMS-off transaction; it had not completed panel reactivation.
Candidate 317 is therefore a classified attended failure, not the first
complete software cycle. Its false-positive markers remain important evidence
that queue acceptance cannot stand in for direct panel completion.

Candidate 318 returned to real Linux suspend-to-idle to remove the blocker
isolated by candidates 291–294. With Count: 0 resident, it asked the owner to
physically unplug only N-SILVER, verified DWC3 was `not attached`, disabled the
USB wake source, unbound the configfs gadget, armed rtc0 for five seconds, and
intended to write `freeze` to `/sys/power/state`. Linux device PM would then
own display quiesce and resume. The same Exact host was intended to
out-fence-prove the restored Count: 0 frame, reopen touch, accept Count: 1 plus
the stock RT6010 haptic, wait for DONE, and require the same tether to return
as DWC3 `configured`. Only a bounded checkpoint set was replayed after
reconnection.

Integrated host tests pass 25/25. The unstripped/stripped host SHA-256 values
are `1b2afcf9...` and `0f807955...`; PID 1 is `2a64a049...`. The candidate uses
an unmodified base kernel source diff, preserves `Module.symvers` at
`5139c877...` and stock `msm_drm.ko` at `b40f4f88...`, and has no fatal kernel
build diagnostic. Its final `boot.img` SHA-256 is
`9ed403525d5d7dd847e4bb05151d8769788041d9d6ce4bb6291e4c0c17f46b59`.
The image and attended-only runner are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-318` on the
Minisforum. Its unattended `20260820T042021Z` timeout exercise received no
physical disconnect and returned exact stock, so it has neither power-mechanism
nor rung credit. During the attended
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-318/runs/20260820T203443Z`
run, the owner saw black after unplug and then a reboot without restored Count:
0. Temporary-OS fastboot returned at `20260820T203650Z` and exact stock at
`20260820T203723Z`; the run review is all `no` except exact-stock postflight.
Candidate 318 is therefore a classified attended failure.

The post-failure Android bugreport SHA-256 is
`111f2b1bd000bbfe63e6ed91254d41d56ce2557537ffde22e96c854f35857ffd`.
Its recovery `last_kmsg` SHA-256 is
`f4a7938262d734fc522a06a054f95ac594ae991f4f44126325cef91d0f7cdb7e`;
that log proves the exact candidate-318 kernel, has no panic/Oops and no
`PM: suspend entry`, and ends at kernel time 10.593 seconds after Exact host
launch. Since the physical disconnect completed before fastboot returned, the
failure is localized to candidate 318's post-disconnect USB-wake/configfs/RTC
preparation before the `/sys/power/state` write.

Candidate 319 removes that pre-PM ownership change. After physical disconnect
it verifies DWC3 `not attached` while retaining the bound gadget and enabled
USB-wakeup policy, clears rtc0 only when an old alarm is armed, arms the new
five-second alarm, and proceeds directly to real `freeze`. Every host
checkpoint is also best-effort mirrored to `/dev/kmsg` so recovery ramoops can
identify the exact post-disconnect boundary. The successful path still
requires out-fence-proved Count: 0 redraw, Count: 1 plus the stock RT6010
haptic, DONE, reconnection, DWC3 `configured`, bounded PID 1 replay, and exact
stock postflight.

All 25 integrated host tests and the formatting/patch gates pass. Candidate
319's host source, unstripped host, stripped host, payload, PID 1, and replay
patch SHA-256 values are respectively
`9907e97caea64ab0071302fe0ae6bc365335456672e3b43de0e5e81668c1dd2a`,
`9a4682b0d4c9fb5c8a43eceb1e4978543864b70f9594ff899a73861618efbb6f`,
`9f6ff2813f45f040f30b072e627f4f29cf44c6f4973564c5b94eb62cb33c0f60`,
`04673e5b28cbac14f0d0215e22aa63921b13ce289b76448274b0cee1d13ab12c`,
`f8cdfa96cfcdbeb40338d4d3b72fbe4a4f1c4d22f62bce3ef0fc38eef881712e`,
and `07c56eb61e64573fd5cec27c39f35d54da8fbbfc0c776d4216a9dcf80b1cc541`.
The kernel source diff remains empty; `Module.symvers` is
`5139c8777949c23c5b7ccc5624099bb6d7ead4275f8515df8db81c1c2228d490`
and stock `msm_drm.ko` is
`b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`.
The no-fatal-diagnostic `boot.img` SHA-256 is
`2a87fbbe9357fb57dc3116bce3e7c77f5950f32a70fe4d1a57689511159ce1c3`,
staged with the attended runner at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-319` on the
Minisforum. Five exact-stock samples through `20260820T205759Z` and another
five after reconnection through `20260820T205940Z` confirm N-SILVER is healthy
on serial `00339362A000940`, stock build `2601281407`, completed boot, and
pinned `usb:3-2`. The first candidate-319 attended control at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-319/runs/20260820T210248Z`
received no physical disconnect before the 60-second request expired. It
emitted no `usb-link-quiesced` or PM-entry checkpoint, replayed only the four
pre-disconnect markers, and safely returned exact stock; the mechanism was not
exercised and the run has neither failure attribution nor rung credit. Five
more pinned exact-stock samples passed through `20260820T210541Z`.

Two 2026-08-21 controls hit the same attended-coordination deadline. Run
`20260821T070555Z` registered physical removal at `20260821T070726Z`, but its
recovery `last_kmsg` placed the request at kernel time 10.795 and teardown at
70.816, with no `usb-link-quiesced` or PM entry. Its bugreport and `last_kmsg`
SHA-256 values are `d16e0716...` and `024bc194...`. Run `20260821T071212Z`
reported marker-ready at `20260821T071250Z`, while removal registered at
`20260821T071352Z` after the bounded replay. Neither run entered suspend or
attributes a failure to the power mechanism.

Candidate 320 changes only the attended disconnect bound from 60 to 300
seconds; the rtc0 interval remains five seconds and the 600-second stage-0
watchdog remains the outer bound. All 25 host tests pass. Its host-source,
unstripped-host, stripped-host, and PID-1 SHA-256 values are respectively
`bc654e552ca69e4cb7d073154f0f3e1599a0967ab9bd2562067f8b75038b00d3`,
`6dc78b5edffaea423fa21c9eebfd6cb034fce890918ba8d2f57d9845d8a5f1a9`,
`a224b2d01be5235b6cf07602ba8d3d9f05feda1a110fc23f87ab77fda40d8b2a`,
and `3a77da02815f349fb9641e3fc2a5760583e1db77570b9915e4e054dde5a6cca7`.
The payload is unchanged at `04673e5b...`; the kernel source diff is empty,
`Module.symvers` remains `5139c877...`, and no fatal build diagnostic appears.
The kernel Image and `boot.img` SHA-256 values are `57093746...` and
`b787d97c7f0fc125d27e33d4a9a3b6ab10580e7807ac2e60a315c1941fc66d78`.
The verified image and runner are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-320`. Five pinned
exact-stock samples through `20260821T072146Z` confirm N-SILVER remains healthy.

Candidate 320's `20260821T083052Z` attended run registered the Minisforum ACM
close at `20260821T083203Z` and reopen at `20260821T083332Z`, while the owner
observed Count: 0 continuously and an unresponsive DONE button. The five-minute
bound replayed no checkpoint after `physical-usb-disconnect-required`, no PM
entry, and no wake marker before automatic exact-stock recovery. Its ACM log,
review, and post-failure bugreport SHA-256 values are `27d99029...`,
`85c9f1ea...`, and `a80d4dca...`. The bugreport's newest recovery `last_kmsg`
is stale candidate-319 data, so it is not candidate-320 evidence. This
classifies an overly narrow phone-side `not attached` gate before Linux PM and
earns no rung credit.

Candidate 321 admitted a sustained `suspended` or `not attached` UDC report and
added independent Minisforum ACM-close/reopen evidence, but its
`20260821T085319Z` control received no physical removal because the request
marker was buffered until the 300-second bound returned. It safely returned
exact stock with no PM entry; the mechanism was unexercised. Candidate 322
removes the unnecessary pre-prompt UDC read and uses the already-live Count: 0
readiness marker as the operator cue. All 25 tests pass. Its host-source,
unstripped-host, stripped-host, PID-1, kernel-Image, and `boot.img` SHA-256
values are `aaa4ff03...`, `9c8390c8...`, `159a135d...`, `6f6d4915...`,
`f07d4aa0...`, and `0f1f9f3a...`; its kernel source diff is empty,
`Module.symvers` remains `5139c877...`, and no fatal build diagnostic appears.
The verified image and runner were staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-322`. Five pinned
exact-stock samples after candidate 321 through `20260821T090039Z` confirmed
N-SILVER remained healthy before execution.

Candidate 322's attended run at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-322/runs/20260821T102538Z`
delivered the live Count: 0 cue and registered the exact Minisforum ACM close
on pinned `usb:3-2` at `20260821T102730Z`. The owner left the cable absent and
observed Count: 0 continuously; the panel never blanked. The five-minute gate
emitted no disconnect-admission, PM-entry, or wake marker before failing
closed. Reconnection at `20260821T103112Z` enabled bounded replay and exact
stock return by `20260821T103200Z`; five spaced follow-up samples through
`20260821T104039Z` remained clean. ACM/review SHA-256 values are
`cc636f6c...` and `85c9f1ea...`. This classifies the phone-side UDC string as a
stale physical-removal oracle on this lane: it can remain `configured` while
the serial/port-pinned host independently loses ACM.

Candidate 323 replaces that UDC admission in both directions. After the owner
physically unplugs N-SILVER, the still-local Count: 0 surface requires a real
DONE tap before touch is quiesced and Linux PM begins. After wake, Count: 1,
haptic, and the second DONE, the re-enumerated pinned Minisforum ACM endpoint
sends a serial-bound token back to the resident host. Independent ACM
close/reopen remains mandatory in the run review, so neither the local tap nor
the token alone can manufacture physical-link evidence. The phone-side UDC
string is retained only as a diagnostic field.

Candidate 323's attended run at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-323/runs/20260821T104821Z`
displayed Count: 0 and emitted `session=initial-frame-ready`, but its following
disconnect prompt did not arrive live. No attended removal or local DONE tap
occurred before the 300-second bound; the prompt appeared only in bounded
replay, and ACM closed at `20260821T105402Z` during automatic return. With no
disconnect-confirmed, PM-entry, wake, touch, or haptic evidence, this is an
unexercised coordination attempt rather than a suspend failure and earns no
rung credit. Review/postflight/timeline SHA-256 values are `e384f499...`,
`0f83f7cf...`, and `0a2ea48b...`.

Candidate 324 makes `session=initial-frame-ready` the final live marker by
disabling direct stage-0 ACM output before the subsequent file/kmsg-only
disconnect prompt. Count: 0 is therefore the sole attended cue, eliminating
the last potentially blocking prompt write. All 25 tests pass. Its host-source,
unstripped-host, stripped-host, PID-1, kernel-Image, and `boot.img` SHA-256
values are `929ca36e...`, `69d320e6...`, `6ac13cf8...`, `52aa5ed5...`,
`a0f6cfbe...`, and `c8fd23d5...`; the kernel diff is empty,
`Module.symvers` remains `5139c877...`, and no fatal build diagnostic appears.
The verified image and runner (SHA-256 `6fa3cb12...`) are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-324`. Three
post-reconnection exact-stock samples through `20260821T110314Z` preserved
serial `00339362A000940`, build `2601281407`, slot `_a`, completed boot, and
pinned `usb:3-2` before the next attended start.

Candidate 324's attended run at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-324/runs/20260821T225454Z`
reached Count: 0, physical removal, and local DONE. About five seconds later
the display went black, remained black for about 15 seconds, never restored
Count: 0, and rebooted. Pinned ACM closed at `20260821T225553Z`, temporary
fastboot appeared at `20260821T225637Z`, and exact stock returned at
`20260821T225709Z`. The review records screen-off `yes` but restored-state,
touch/haptic, software-cycle, tether-cycle, and output-replay `no`; it earns no
rung credit. Its bugreport is `1d333f8d...`, but the newest recovery
`last_kmsg` is stale candidate-323 data (`91e0ef34...`), so the internal PM
failure boundary remains unclassified.

Candidate 325 retains the mechanism and adds a fail-safe evidence rendezvous.
Once local DONE has confirmed physical removal, any later error waits up to
120 seconds for the serial-pinned Minisforum token before allowing PID 1 to
replay and exit. The replay allowlist now covers the current disconnect,
USB-quiesce, exact-failure, and rendezvous marker names; candidate 324 still
carried stale predecessor spellings. All 26 tests pass. Host-source,
unstripped-host, stripped-host, PID-1, kernel-Image, and `boot.img` SHA-256
values are `d5fb9bcf...`, `a9aef7c1...`, `bc2fa1dd...`, `423cde0a...`,
`ec4bb225...`, and `381beeb4...`; the kernel diff is empty,
`Module.symvers` remains `5139c877...`, and no fatal build diagnostic appears.
The verified image and runner (`e540f789...`) are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-325`. Three exact
stock recovery samples through `20260821T230818Z` preserved serial
`00339362A000940`, build `2601281407`, slot `_a`, completed boot, and pinned
`usb:3-2` before the next attended start.

Candidate 325's attended run at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-325/runs/20260821T232218Z`
reached Count: 0, physical removal, local DONE, and a fully black display, but
never restored Count: 0. Reconnection reopened pinned ACM and sent the exact
serial-bound token before the temporary OS returned to fastboot. No phone-side
checkpoint replay arrived. The review records screen-off `yes` and all
software-cycle, tether-cycle, restored-state, touch/haptic, and replay fields
`no`; it earns no rung credit. ACM, review, postflight, timeline, and
post-failure bugreport SHA-256 values are `33727ef5...`, `2c14a6fd...`,
`0f83f7cf...`, `bf315522...`, and `7958fa7b...`. The bugreport's newest
recovery `last_kmsg` remains stale candidate-323 data (`91e0ef34...`). Three
further exact-stock probes through `20260821T234200Z` confirmed the pinned
serial, build, slot, completed boot, and `usb:3-2`.

Candidate 326 keeps the same acceptance mechanism and changes only the
post-failure evidence boundary. Direct ACM markers remain disabled while the
cable is absent; after the resident host consumes the pinned reconnect token,
it reenables the bounded nonblocking transport and sends the exact original
post-freeze error before exit. Thus a failed next run can identify its real
PM/display boundary even if PID 1 replay is lost during fastboot return. All 26
tests pass. Host-source, unstripped-host, stripped-host, PID-1, kernel-Image,
and `boot.img` SHA-256 values are `89bb137f...`, `79d5bd40...`, `b9e87a3d...`,
`2d8e5626...`, `cf8a5260...`, and `cf9b9707...`; the kernel diff is empty,
`Module.symvers` remains `5139c877...`, and no fatal build diagnostic appears.
The verified image and hash-pinned runner (`9b8853c2...`) are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-326`.

A pre-run audit superseded candidate 326 unexecuted because its success path
still relied on the PID-1 replay channel already lost by candidate 325.
Candidate 327 reenables bounded nonblocking ACM only after the serial-pinned
token, then replays the selected rung-10 checkpoint namespace from a
131072-byte snapshot with a 64-record hard cap and explicit truncation result.
Both failure and success therefore carry their retained absent-link
checkpoints over the restored link; failures additionally send the exact
original error, while successes send final reconnect/pass markers directly.
The runner fails closed unless either this host replay or the PID-1 fallback
replay is present.

All 27 tests pass. Host-source, unstripped-host, stripped-host, PID-1,
kernel-Image, and `boot.img` SHA-256 values are `37bc7378...`, `54f08898...`,
`f14093b7...`, `996c90f0...`, `8d384848...`, and `338ed229...`; the kernel
diff is empty, `Module.symvers` remains `5139c877...`, and no fatal build
diagnostic appears. The Minisforum runner opens one bidirectional ACM
description and starts its reader before sending the reconnect token, so a
fast phone replay cannot precede `cat`. The verified image and hash-pinned
runner (`380506ff...`) are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-327`. Three fresh
stock samples through `20260821T235231Z` reconfirmed the exact serial, product,
build, slot, completed boot, and pinned `usb:3-2` path.

Candidate 328 attacks the coordination limit rather than the freeze. The
`-EBUSY` isolated by candidates 293/294 is the vendor `dwc3_msm` PM `prepare`
hook rejecting suspend-to-idle while the controller is out of LPM; only a
physical VBUS removal reached LPM (candidates 324/325). Candidate 328 makes the
phone drop its own USB session with no operator: the resident host writes
`none` to `a600000.ssusb/mode`, clearing the same `vbus_active`/ID inputs a
cable pull clears, polls the controller into runtime-suspended LPM, then runs
the unchanged quiesce/rtc0/`freeze` sequence and restores with
`mode=peripheral`, after which the pinned Minisforum re-enumerates the same ACM
function and sends its serial-bound token. The image selects the behaviour
through `/expose-rung10-usb-link-policy` (`phone-self-disconnect`, or the
default attended `attended-physical`); every failure after the drop reattaches
before rendezvous. The host keeps candidate 327's kernel, PID 1, and payload
byte-for-byte and adds only the policy read, the self-disconnect/reattach
transactions, and policy-parametrized markers. Native integration passes 29/29.
Its host, PID-1, kernel-Image, `boot.img`, and policy SHA-256 values are
`3d2cb114...` (static host), `a40747ec...`, `da36125d...`, `5ce68e74...`, and
`64f84a1c...`; the kernel source diff is empty, `Module.symvers` remains
`5139c877...`, and stock `msm_drm.ko` remains `b40f4f88...`. Its software-only
run at
`/home/ccheever/n-silver-rung10-system-freeze-self-disconnect-328/runs/20260823T080330Z`
reached Count: 0 and performed the self-disconnect — the Minisforum registered
ACM close on pinned `usb:3-2` at `20260823T080407Z` right after `mode=none` —
but N-SILVER then never returned on `usb:3-2`, fastboot, or ADB. With direct
ACM disabled across the absent-link window by design, no self-disconnected,
freeze, wake, or reattach marker crossed, and the 600-second watchdog restored
no enumerable device (`stock_adb_not_seen` at `20260823T082008Z`). This is a
classified failure with no rung credit, but its recovery `last_kmsg` (preserved
in a post-recovery bugreport, SHA-256 `361ced29...`) is a milestone that
re-scopes the rung. `mode=none` drove the vendor `dwc3_msm` controller into LPM
in 250 ms (`ssusb`/`dwc3` `runtime_status=suspended`, `udc=not_attached`),
solving unattended the exact `-EBUSY` "peripheral mode still active" blocker
that candidates 293/294 hit. The dwc3 `prepare` hook then admitted
suspend-to-idle: `system-freeze-enter`, `PM: suspend entry (s2idle)`,
user-space freeze, `Suspending console(s)` — with no `-EBUSY`. But the log ends
there: no resume, no rtc wake, no `system-freeze-returned`. The phone hung in
s2idle until physical recovery. Candidates 293/294 aborted at `prepare` and so
never actually exercised rtc0 as a wake source; candidate 328 is the first true
s2idle entry, and it isolates the sole remaining blocker: **rtc0 does not wake
s2idle (`freeze`) on this platform.** The likely fix is deep suspend
(`mem`/S3), which wires the PMIC RTC alarm through the Qualcomm PDC wake path,
still using the proven `mode=none` self-disconnect to pass the dwc3 `prepare`
hook. The safety asymmetry matters: an aborted suspend returns and leaves the
phone alive; a suspend that enters and is never woken hangs the phone. The LAN
router (not a USB-host cascade) caused the concurrent Minisforum drop; the
owner recovered both and N-SILVER returned to exact stock.

Candidate 329 tested that hypothesis: same `mode=none` self-disconnect, but
`/sys/power/state=mem` (deep/S3, `mem_sleep=deep`) selected by a new image file
`/expose-rung10-suspend-state`. It wedged identically — self-disconnect closed
ACM on `usb:3-2` at `20260823T085635Z`, then N-SILVER never returned. So **rtc0
wakes neither s2idle (`freeze`, 328) nor deep suspend (`mem`, 329) here; the
wake source, not the suspend depth, is the remaining blocker.** The next
candidate must establish a verified suspend wake — inspect the
`pm8xxx_rtc_alarm` IRQ's `enable_irq_wake`/PDC arming in candidate 329's
deep-suspend `last_kmsg`, and consider the `/dev/rtc RTC_WKALM_SET` ioctl path
or the bogus 1970 RTC time base — before any further wedge-risk run.

#### 10b. Event wake from idle

Screen-off/on by a local timer is necessary but not sufficient. From the
accepted rung-9b idle state, independently exercise four wake sources: an
incoming call, an incoming SMS, a system alarm, and a notification delivered
through the selected native notification path. Each event must wake only the
required services, restore the correct visible surface, preserve prior Exact
state, and leave an attributable kernel/userspace wake record. A polling loop
that keeps the application processor awake cannot receive credit.

The call and SMS cases share evidence with rungs 17b/17c but do not collapse
into them: 17b/17c prove the telephony transaction, while 10b proves delivery
from daily-driver idle. The notification case must carry an originating app
identity through the system service rather than granting arbitrary background
execution. Alarm and notification behavior therefore also discriminate LLP
0017 lifecycle and LLP 0021 capability-broker assumptions.

### 11. Sound

Basic PCM should be native through ASoC. The open question from LLP 0156 is
whether vendor ACDB calibration is load-bearing for plain output or only for
tuned paths. Audio's usecase-to-topology policy is the other genuinely
island-eligible subsystem, but that only matters for quality, not for first
sound. The first success condition is one bounded speaker tone or sample with
an explicit stop, not tuned media playback.

**Completed 2026-08-17.** Image 281 first closed the machine path through
`MI2S-LPAIF-RX-PRIMARY` / `multicodec-14`: both Awinic amps loaded the exact
installed 3,041-byte A1901 profile, completed their PLL/system-state checks,
and logged `start success`. Independent acoustic capture then showed why that
was not yet sufficient. Images 281/285 drove the endpoint as mono/S16, while
the installed PAL resource manager declares the physical speaker as
stereo/S32; AGM logged that the needed MFC conversion was absent, and the
external microphone captured no source tone.

Image 287 matched the stock endpoint end-to-end: two channels, 48 kHz, S32,
with a bounded six-second 1 kHz waveform. AGM reported `Playing sample: 2 ch,
48000 hz, 32 bit`, amp `6-0034` logged `start success`, and a simultaneous
N-PINK recording captured a 5.950-second 1 kHz line. Its measured amplitude
rose from -109.55 dBFS in the pre-playback baseline to -7.15 dBFS during the
amp-on interval; the WAV had zero clipped samples. Both phones passed exact
stock build/slot/fingerprint postflight. This independently records sound
pressure from the phone and closes the rung without relying on amp state as a
proxy. See
`docs/exact-drm-pixel-runs/20260817T181207Z-n-silver-rung11-sound-acoustically-confirmed.md`
and `issues/closed/20260812-rung11-audio-phase1-card-enumeration-blocked.md`.

### 12. On-screen keyboard

The first keyboard target is intentionally narrow: focus one Exact text field,
show a touch keyboard, and type a short Latin name into the field. It requires
focus, key intent, insertion, deletion, and visible caret/state updates. It
does not require international IME policy, predictive text, autocorrection,
selection handles, or a production keyboard layout.

**Complete 2026-08-24.** N-BLACK image 001 (`boot.img` SHA-256
`815d308232597082b5ddef64df43805aaaf42f1decbbd58702e38f3cb7bd6c3e`)
accepted the physical sequence focus, A, D, A, DEL, A, and DONE through the
Exact-issued focus/change handlers. The retained proof records one focus,
four insertions, one deletion, final value `ada`, caret indices
`0 → 1 → 2 → 3 → 2 → 3`, a DRM-proven frame for every accepted state, and
authenticated DONE completion. The owner saw the touch keyboard, successfully
typed `ada`, visibly removed the final `a`, typed it again, and saw final `ada`
stable before DONE. The owner thought the caret was visible but could not
recall it with complete certainty; the strict frame evidence independently
proves the caret layer at every index. Exact stock build `2603231635`, slot
`_a`, returned fully booted. Evidence:
`/Users/ccheever/n-black-rung12-001/runs/20260824T052613Z` on Bones and
`docs/exact-drm-pixel-runs/20260824T052613Z-n-black-rung12-text-input-attended.md`.
The image remains an explicit `noncredit-diagnostic`; this rung result does
not claim LLP 0137 item 12, LLP 0147 `DeveloperPixelProof`, or LLP 0151
on-device credit. The owner also found that the host-owned DONE control
obscures part of the compact keyboard; that layout defect is tracked
separately and does not erase the completed text-input transaction.

### 13. Wi-Fi with visible data

Per LLP 0156, Wi-Fi appears to be dependency shape 1+2 — firmware plus a
kernel driver — rather than a vendor-userspace problem. Stock shows CNSS plus
`qca_cld3`, while whether the host path maps to `ath11k`, `ath12k`, or a
downstream-only driver remains open.

Association or a successful ping is useful machine evidence but not the
visceral checkpoint. Completion requires Exact to render a changing value
fetched over the connection, with the network identity and request recorded.
That makes the result visible and directly feeds the app surface.

**Complete 2026-08-17.**
N-PINK temporary-booted image 021 (`boot.img` SHA-256
`1772b38c4d1497a42de32bdc97fbf725756683ec1ce97f7112d8fe1807b929f3`),
accepted an ephemeral WPA2 configuration without logging the credential, and
associated `wlan0` with BSSID `3c:37:86:12:56:de` and local address
`192.168.1.50`. Three `SO_BINDTODEVICE(wlan0)` requests to the pinned public
HTTP echo endpoint returned the run nonce and sequences 1, 2, and 3 in both
query and header fields. Each accepted value gated the corresponding Exact
counter input; strict DRM out-fence evidence records accepted `count-0`,
`count-1`, `count-2`, and `count-3` frames, followed by authenticated orderly
DONE and return to stock build `2602042215`.

The owner watched the attended run and affirmed the prompted `Count: 0`, `1`,
`2`, `3` sequence: "looks like it did it." The retained evidence is
`/home/ccheever/n-pink-rung13-wifi-data-021/runs/20260817T135813Z` on the
Minisforum; `review.txt` joins that observation to all four DRM commits, the
three nonce-bound echoes, orderly DONE, and stock return. The task-specific
mode-0600 WPA2 passphrase file was deleted after completion.

The image remains a noncredit diagnostic artifact for LLP 0137 item 12
because its WLAN module archive is from adjacent build `2603231635`, not
N-PINK's installed build. That claim boundary does not weaken the Rung 13
network-to-changing-pixels result and may not be elided from later claims.
See
`docs/exact-drm-pixel-runs/20260817T135813Z-n-pink-rung13-wifi-visible-data-attended.md`
for the completion record, and the earlier instrumented report for the image
019/020 corrections.

### 14. One named real-app surface

Do not begin this rung while its product is still called “something that feels
like a real app.” Choose one surface and freeze a small acceptance story first.
It should combine persisted local state, touch, real text, and at least one
live value in a coherent interaction. This is a capstone over earlier rungs,
not permission to invent a general application framework inside the demo.

#### 14b. Hostile two-app platform vertical

One friendly app surface cannot establish an operating-system boundary. This
rung installs two independently signed minimal packages with distinct app
identities and writable stores, then treats one as faulty and adversarial. The
credited transaction must prove all of the following through the intended
Expose-owned path:

1. App A cannot read or write App B's private storage or impersonate its
   identity.
2. Camera and network access pass through an app-attributed capability path;
   one capability can be granted, observed working, revoked, and then denied.
3. Foreground, background, suspend, resume, and kill transitions are visible
   and bounded; backgrounding is not permission for arbitrary continued work.
4. Crashing or force-killing either app leaves the shell, compositor, and
   other app alive, and restart does not recover unauthorized ambient state.
5. Reboot restores only declared persistent state.
6. Both apps render through the real compositor and publish independently
   attributed semantic/accessibility trees.

This is a discriminator across LLP 0002's process model, LLP 0017 lifecycle,
LLP 0021 capability authority, LLP 0144 system UI, package identity, storage,
IPC, crash containment, and the accessibility substrate. It deliberately
does not choose among unsettled mechanisms in those Draft documents. If the
current architecture cannot express the test without a privileged shortcut,
the failed rung is the result to bring back to those design owners.

### 15. GPU-composited UI

Run the same already accepted surface through the selected GPU path and
compare pixels, latency, cadence, and power against the CPU path.

**Complete 2026-08-17.** N-PINK temporary-booted image `final021` (`boot.img`
SHA-256
`9f029d64960e8aa6e515343dc560c324006f664026aa448491b74a3ea6115500`).
The accepted rung-13 sidecar fetched three ordered values from the recorded
public HTTP echo endpoint through `SO_BINDTODEVICE(wlan0)` and drove Exact
through Count 0, 1, 2, and 3. Mesa Turnip composed all four frames on
`Adreno_(TM)_722` through KGSL. Each submission completed a nonzero Vulkan
timestamp query plus fence before the strict KMS atomic out-fence completed.

All four GPU outputs matched independently generated CPU reference pixels
byte for byte. Median CPU-reference transform time was 4.966303 ms; median GPU
device time was 3.223177 ms. The bounded per-frame helper and readback made
median caller time 48.936250 ms, so this is not yet a faster end-to-end UI
path. CPU and GPU sampling both reported a 12,330 uW median battery-power
estimate; the samples do not establish a power advantage. Cadence remained
out-fence-completed and network-gated.

The current boundary is GPU composition of a CPU-rasterized 320 x 240 Exact
scene into the centered 1260 x 2800 scanout layout, followed by readback. It
does not claim GPU scene rasterization or zero-copy GPU scanout. See
`docs/exact-drm-pixel-runs/20260817T215725Z-n-pink-rung15-gpu-composited-ui.md`
for the completion record and measurement caveats.

### 16. Camera

Named for completeness and deliberately late. Camera is Bar B native-only per
LLP 0104's authority note, is shape-4-heavy per LLP 0156, and does not offer a
payoff proportional to its cost at this stage.

**Complete 2026-08-18.** N-CLEAR image 021
(`boot.img` SHA-256
`47c38ab6a0f9e20cfc25af58f6a7ed396138a6b79fb4f4771a041198b6f83398`)
loaded the exact installed `2601281407` camera module and used a static native
client to drive physical IMX355 slot 2 through CSI PHY 0 and IFE2. It retained
a nonconstant 3280x2464 RAW10-derived frame, converted it to RGBA, bound that
same RGBA identity into the strict DRM presenter, completed the atomic output
fence, and held the frame for 60 seconds. Android Camera Service, CamX, CHI,
and the vendor camera HAL were absent. Two preceding successful runs produced
different raw and RGBA identities, while the development trace corpus contains
no frame pixels.

That functional first-light run is retained at
`/home/ccheever/n-clear-rung16-camera-preview-021/runs/20260818T105357Z` on
the Minisforum and returned to stock build `2601281407`, slot `_a`. It left the
rung open because no external display oracle observed its panel transaction.

Image 029 closed that evidence gap without an attended run. Its boot image
SHA-256 is
`258f012b979489115f9b8ff4dbf637687ddc69a91d69a2222eb1fa11c0c4c197`.
The native client produced a new nonconstant IMX355 frame with raw SHA-256
`49835c9ae1631d572f856ce5300112c94aa95d8cbc463f2c40507d2f76428e8d`
and RGBA SHA-256
`56e19b0c227d1ff5e4af16b9e66204850c910b04a6b3f5d1a41733a8104789a8`.
After strict panel atomic/out-fence completion, Qualcomm concurrent writeback
captured connector 33's clone of the same CRTC. The captured full-scanout
XR24 SHA-256
`a600df1753f857109eb5b0bb489cb93f6356b1cf4d6d27df2eb6d923c5bb1348`
matched the presenter's independently composed scanout bytes exactly. The
claim-bearing transaction retained both 60-second hold markers, completed
without payload failures, and returned to stock build `2601281407`, slot `_a`.

The serial-pinned verdict records `rung16_achieved=yes` and
`display_readback_attested=yes`. It also correctly records
`rung16_credit=false`: the image remains an explicit `noncredit-diagnostic`
artifact because its inherited Stage0 bootstrap closure has not passed LLP
0138 Workstream B item 12. This closes the visceral checkpoint under the
ladder's noncredit-but-complete precedent; it does not claim LLP 0138 substrate
qualification. See LLP 0166 and
`docs/exact-drm-pixel-runs/20260818T121348Z-n-clear-rung16-native-camera-cwb-complete.md`.

### 17. Cellular data

This is the first modem checkpoint. With Wi-Fi disabled, the modem must register,
bring up a cellular bearer, expose a working IP route through the modem data
plane, and carry a recorded request whose changing result Exact renders. Modem
registration, bearer activation, or a successful ping is useful machine evidence
but does not complete the rung. The retained evidence must identify the network,
request, route, and cellular interface so a fallback through Wi-Fi or USB cannot
receive credit.

LLP 0040 owns the networking path above the bearer; LLP 0019 owns modem control.
On the Nothing Phone, their intended split is QMI/QRTR for control and `rmnet` for
IP packets. This rung does not require voice, VoLTE/IMS, SMS, or call-audio
routing. It proves the separate cellular-data capability required by LLP 0104
Bar B.

**Complete 2026-08-17.** N-CLEAR temporary-booted image 095 (`boot.img`
SHA-256
`61efee3c0ebab0d1cd66c615447c69925e312ec361483e412860f7232e7b45a1`).
The native client started MSS and the stock modem support services, selected
the secondary-GW UIM application, opened the data-port and IPA control paths,
and activated `VZWINTERNET` through WDS. Verizon (PLMN `311480`) issued
`100.80.32.32/26`, gateway `100.80.32.33`, on `rmnet_data2`.

Three sockets constrained with `SO_BINDTODEVICE(rmnet_data2)` fetched the run
nonce and ordered sequences 1, 2, and 3 from the recorded public echo
endpoint. Each validated response injected exactly one evdev activation into
the accepted Exact surface. Strict out-fence evidence records `count-0`,
`count-1`, `count-2`, and `count-3`, followed by DONE with three accepted and
zero missed taps. `wlan0` was absent before Exact, throughout every fetch, and
after Exact; the sidecar would fail closed if it appeared. USB carried the ACM
console only and had no configured network data link.

The serial-pinned runner recorded `full_rung17_credit=true` at
`/home/ccheever/n-clear-rung17-cellular-095/runs/20260817T200531Z` on the Mac
mini, then restored and independently re-verified stock build `2601281407`,
slot `_a`. The temporary image remains noncredit for LLP 0137 item 12, LLP
0147 developer-pixel, and LLP 0151 because it is a diagnostic kernel without
module-signature protection. That boundary does not weaken this Plan's
cellular-route-to-changing-Exact-pixels result. See
`docs/exact-drm-pixel-runs/20260817T200531Z-n-clear-rung17-cellular-visible-data.md`.

### 17b. Phone call

The polished modem checkpoint is a native VoLTE call with working two-way
audio, not mere registration or a successful dial request. Before that final
moment, the same rung explicitly owns early feasibility discriminators: expose
the usable IMS services, register IMS on the installed SIM/carrier, connect an
outgoing call, receive an incoming call, route microphone and speaker audio in
both directions, terminate cleanly from each side, and retain usable cellular
data before and after the call. Subscriber identifiers and call counterpart
data remain minimized in retained evidence.

The early discriminator moves forward in the risk order even though the
polished attended call may remain late in the visceral order. Completing 17b
does not substitute for rung 17's general-purpose cellular-data evidence or
rung 10b's delivery-from-idle evidence. The modem remains Bar B native-only
per LLP 0104 and shape-3/4-heavy per LLP 0156. If IMS requires a prohibited
Android policy stack, record that architectural wall rather than importing it
under the label "modem firmware."

**Stage-2 call-audio boundary, 2026-08-23.** N-CLEAR has now connected an
outgoing native T-Mobile VoLTE call through CONVERSATION and clean END without
Android, retiring the registration-and-dial portion of the earlier uncertainty.
Image 205 then brought up the secure ADSP FastRPC transport and open listeners,
mounted the installed DSP module partition read-only, loaded the required DSP
dynamic modules, returned 0 from `agm_init`, and configured both voice AIFs,
session/device/pair metadata, connections, physical mixer routes, and RX/TX
hostless sessions. It stopped before dial and before session start because the
instantiated RX graph contains Awinic speaker-protection tag `0xc0000029` with
modules `0x10013d01` and `0x10013d02`. Stock PAL owns that path's calibration,
VI feedback, and CPS policy; importing PAL would violate this rung's native-only
boundary, while simply disabling the native client's fail-closed check could
damage the amp or speaker. This is an architectural wall to record, not a guard
to bypass.

The exact retained ACDB/QWSP pair can separate the safe handset topology before
another target image exists. An offline `ACDB_CMD_GET_TAGS_FROM_GKV` query found
the speaker RX tag `0xc0000029` and both protected modules (`0x10013d01` at IID
`0x49ee`, `0x10013d02` at IID `0x49f0`). The handset RX graph instead has seven
tags and none of the known SP/VI/CPS tags or either protected module. Both
speaker-mic and handset-mic TX graphs are clear of those tags. The handset route
still traverses Awinic device 0, but under its vendor `Receiver` profile with
device 1 disabled and `handset_protection_enabled=0`; it is not the protected
loudspeaker graph. `tools/rung17b/query_acdb_graph_tags.c` is the reproducible
host-side inspector for this pre-device safety check.

The safe discriminator order is therefore:

1. Prefer a bounded TX-only proof: preserve the safe handset RX graph as an
   unstarted control-plane half, because open AudioReach PAL commit
   `88ad5461a87735124c2daa321a114c5806445e4b` assigns VCPM VSID on RX before TX
   channel info and graph prepare. Start only the handset-mic TX graph and do
   not apply receiver controls or start RX. This does not energize an output
   transducer and proves native uplink audio on an independently recorded fleet
   peer, but does not complete rung 17b's two-way-audio requirement.
2. For bounded two-way voice, start the statically validated handset receiver
   RX graph under the Awinic device-0 `Receiver` profile, then pair it with the
   same native TX proof. The runtime pre/post SP/VI/CPS rejection remains
   mandatory.
3. A raw or deliberately unprotected Awinic-speaker experiment is not an
   autonomous next step. Even though rung-11 Image 287 bounded this exact amp to
   an approximately six-second tone, sustained call-level use is a different
   risk. It requires explicit owner sign-off on the exact image, duration,
   level, stop condition, and attended recovery plan. That diagnostic still
   would not establish a production call-audio architecture.

The retained Stage-2 AGM binary has the speaker guard compiled in and exposes
no runtime bypass. A TX-only or receiver-route experiment therefore needs a new
bounded binary from the already pinned open AudioReach source closure; it is
not authorized merely by the existence of the retained diagnostic binary.

The current N-PINK implementation is deliberately fail-closed around one
canonical call target. QMI control and call audio must embed and verify the
same target-manifest digest; a call-ready manifest requires privacy-minimized
structured stock attestations for identity, subscription/PDC binding, carrier
and WDS policy, IMS readiness, and audio mode, plus persisted-time continuity
across two independent boots. Missing or mixed observations cannot be filled
from N-CLEAR or from static audio configuration alone.

The stock-discovery producer uses a closed, one-boot semantic proof stream,
not a retrospective log scrape. Three host-gated identity/asset records are
followed by one immutable read-once kernel transcript bracketed by exact
persisted-time samples. Its V2 records retain only opaque per-boot owners,
request/response transaction joins, readiness results, and the minimum live
AudioReach graph acknowledgements needed to prove the selected mode; raw QMI,
Binder, GPR, subscriber, configuration-ID, address, and counterpart bytes
never cross that boundary. The hashed V2 contract fixes the meaning of its
audio API/DSP operation masks and the phase-by-phase PDC token rules, rather
than leaving those compact values to parser convention. The reducer rejects
unknown framing or mixed
versions, validates those proof-only joins, and deliberately projects them to
the existing privacy-minimized V1 discovery bundle. A missing target artifact
profile, probe gap, ambiguous owner, incomplete graph acknowledgement, early
or repeated transcript read, or state change before sealing makes that boot
non-admissible rather than yielding a partial observation.

Each admitted boot is retained as an exact three-file capsule: the canonical
V2 semantic proof, its derived V1 projection, and a canonical receipt. The
two-boot assembly re-reduces both proofs, requires distinct kernel-sealed
nonces and proof identities, checks the persisted-time boundary and semantic
agreement, and binds both capsules plus one retained producer-admission
document into a domain-separated source digest. The identity record's
`boot_id` is only a host UTC capture label; it is neither covered by the
kernel seal nor used as evidence that boots are distinct or chronological.
The sealed nonce and proof establish the kernel epoch.

Producer admission is acyclic. One embedded canonical profile contains only
the target identity and closed semantic ABI/profile facts; its
domain-separated digest is what the kernel seal names. Final boot image,
patch, build, Gate, runner, reducer, contract, and target hashes live outside
that profile in the retained admission document so no artifact is required to
hash itself. Import independently replays both capsules and requires explicit
out-of-band expected target, producer-admission, and source digests. The
expected source digest must come from the trusted capture handoff, not from
the bundle being imported. These hashes provide reproducibility and
chain-of-custody integrity; without an independently protected signing key
they do not authenticate execution against a malicious live host.

No N-PINK production profile is admitted yet. The allowlist is deliberately
empty, the kernel scaffold keeps semantic completion unreachable, and the
shipped producer-admission and AGM templates remain unresolved. Gate A-1 and
target-live traces must still close the exact QRTR client identities and
layouts, persisted-time reader/finalizer identity, rmnet generation and WDS
joins, PDC dialect/token semantics, and AGM/PAL/GSL/Binder/AudioReach graph
profile. The earlier one-page sysfs transport blocker is closed: the scaffold
now exposes an 8,192-byte immutable binary attribute, pins one exact sequential
reader, wipes on the final nonempty read, and expires an abandoned snapshot
after ten seconds. Its maximum-field renderer test is 4,955 bytes, leaving
3,237 bytes of explicit envelope. This transport hardening does not alter the
empty production-profile allowlist or make the semantic producer ready.

The fully open support-daemon portion is independently buildable. On
2026-08-18, two isolated Builder3 invocations produced byte-identical static
AArch64 `pd-mapper`, `rmtfs`, and `tqftpserv` output trees and passed the closed
ELF/source/toolchain verifier. This proves only the public userspace build
closure: the output remains marked `OPEN_ONLY.NOT_RELEASE` and cannot enter a
release image until Gate A-0, exact stock-KMI/firmware/RFSA admission, live UIO
evidence, and the target-specific QRTR and AGM semantic profiles all pass.

Attended evidence is causal rather than a host-side annotation over buffered
logs. Building or temporarily booting a call-capable image authorizes no
outgoing call. Only after the target, IMS, and pre-call data checks succeed
does the native client emit a fresh 256-bit dial challenge. The controller
requires a human to confirm that the reviewed non-emergency peer is ready and
consents, sends the exact nonce-bound command, and requires the native
acceptance record before the sole Voice Dial request can be constructed. Old
release receipts that predate this barrier are rejected before temporary boot.

N-CLEAR's retained rung-17 diagnostic log can narrow later discovery, but it
does not become a call-ready attestation. It safely supports candidate
subscription/UIM and Internet-WDS facts only; it has no sealed IMSA, audio, or
two-boot persisted-time proof. The separate N-CLEAR stock VoLTE oracle is also
discovery-only. It now waits for a fresh terminal-backed human permit after
stock/carrier readiness and immediately before the one fixed public test call.
Its kernel log is consumed through a volatile pipe by a closed reducer that
persists only aggregate Voice/IMSA header and enum counts; raw DFS, private-WDS,
QMI, subscriber, and counterpart records are never written to host evidence.
Neither legacy candidate facts nor that acoustic oracle may satisfy the native
target manifest or the credited call capsule.

N-CLEAR also has a narrower unattended IMS-registration discriminator. It is
not a call image: the data/call builder rejects every real dial or target
input, the diagnostic QMI binary carries an invalid dial literal, and a
compile-time-only branch returns before target validation and the sole Voice
Dial request. The baseline reproduces the retained dual-DSD initialization,
post-DMS rebinds, IMS WDS/link policy, and DFS policy, then makes up to sixty
one-second-spaced IMSA observations before permitting the mux-1 reverse-filter
owner. One separately identified variant adds exactly one read-only WDS
Current Settings request on the distinct WDS-policy owner after dormancy and
before filter/DFS bootstrap. A second variant preserves the early IMS bearer
setup, retains that original IMS IPv6 QMI client, and adds exactly one
all-settings request on the same owner after all five DFS bootstrap requests
and before the first pre-socket IMSA observation. The baseline makes neither
extra request. Results distinguish registration at those exact policy
boundaries from a later, confounded observation rather than collapsing both to
"registered."

This discriminator may run unattended only from a reviewed admission whose
out-of-band digest binds the boot image, native QMI binary and source, recipe,
builder input closure, runner, closed privacy reducer, and verifier. Raw ACM
bytes cross a volatile FIFO and are never stored. The retained projection
requires successful dual-DSD initialization, the full rebind/IMS-policy chain,
canonical IMSA enum samples, the selected baseline/variant count, zero dial
records, exact process completion, and exact stock restoration. Missing or
failed prerequisites invalidate the run; they are not reported as an
unregistered modem. Any result remains `credit=false` and cannot populate the
call-ready target or replace the sealed two-boot proof.

Image 115 is the first provenance-closed baseline vehicle for this
discriminator. Builder2 produced it from clean scratch commit
`8b85da43b1158c30f55c88d098c84fecbd86ab04`; the 100,663,296-byte boot image
has SHA-256 `639cd148f28dbe1419deada239ee2088a028d7710a5195e4df7df2e10ee83262`.
Its source bundle, integration-input manifest, built-in initramfs manifest,
native source and binary, recipe, builder, reducer, verifier, and host runner
are retained as separate admitted roles. Its bytes remain reproducibly
auditable, but it is retired from further discriminator runs because its live
QMI-to-ACM transport was not lossless; fixing that boundary requires a rebuilt
image, not only a fresh host-runner admission.

Four 2026-08-18 launch attempts produced infrastructure findings, not an IMS
registration verdict. The first stopped before temporary boot because this
Minisforum's `fastboot devices -l` reports the target row and `usb:3-1` on two
adjacent lines. The second booted Stage0, but an early ACM generation closed
and the then-current host producer closed its FIFO; exact stock was restored
after correcting its restore-loop handling. The third also booted Stage0 and
returned normally, but its reducer received zero admitted records because the
host capture reused the stock-USB serial predicate. Host kernel evidence is
decisive: port `3-1` enumerated `1d6b:0104`, `bcdDevice=0001`, manufacturer
`Expose OS`, product `Expose Stage0 Console`, serial `expose-stage0-clear`, and
`ttyACM0` for 207 seconds before returning to the pinned fastboot identity.
The capture therefore has three separate exact identities: stock ADB and
fastboot use the hardware serial, while ACM is admitted only by that complete
Stage0 descriptor on the same physical port. Descriptor mismatch, multiple
matching ACM nodes, reader errors outside the admitted re-enumeration cases,
or failure to return to exact stock remain fail-closed. All three failed runs
retained only private launch/fastboot metadata and the fixed numeric reducer
summary; no raw ACM was written and no dial path existed in the image.

The fourth attempt used the corrected descriptor-bound capture, observed the
Stage0 generation, and again restored exact stock, but the closed reducer
rejected the stream before producing any retained summary. Static follow-up
found that PID 1 had opened `ttyGS0` nonblocking and the QMI child inherited
that file description; its unchecked live `vdprintf` calls could therefore
drop or truncate records under backpressure. The generic post-join tool replay
was not a fallback because it intentionally flattened and relabelled output,
destroying the reducer's exact record boundaries. The retained zero-byte
summary could not distinguish that transport loss from a genuine semantic
rejection. No raw ACM bytes were retained.

The successor transport is diagnostic-only and buffered. The QMI child has no
ACM descriptor and writes through one size-limited, root-owned `0600` tmpfs
file description. Stage0 opens it with `O_EXCL|O_NOFOLLOW`, verifies a
single-link regular inode, retains the same description, unlinks the pathname
before `fork`, and applies a one-MiB `RLIMIT_FSIZE`. The QMI process explicitly
stops and reaps its bounded syshealth child before its terminal record; the
tool then requires the entire process group to be gone, snapshots the now
anonymous zero-link inode twice, enforces the byte/line/NUL/final-LF bounds,
and copies those exact bytes once with short-write, `EINTR`, and `EAGAIN`
handling under one absolute deadline. Cleanup only closes and wipes retained
state; it never sanitizes, logs, reopens, or replays raw QMI bytes. A native
Builder2 lifecycle harness exercises backpressure, exact snapshot delivery,
anonymous-inode ownership, and the pre-replay file-size cap, and the image
builder runs that harness before creating either output directory. The closed
host reducer also admits optional IMSA fields only through exact sentinel
tuples and emits only a fixed error code on rejection. A new image and
admission were required before the unattended experiment could resume.

Image 116 closed that transport gap. Builder2 produced it from clean scratch
commit `da2bc107d5bc3a3f7859dd93355f811883aa39c6`; the 100,663,296-byte
baseline boot image has SHA-256
`ee8c9aab6beac7746d0151412260d32a9a1afd2e8abce17708ffb10c577395a6`.
Its independently checked 12-role `disabled-baseline` admission has SHA-256
`2dd2507a62e8b89e00fca8cef2194ed23445c2cb6821e6a2576d9f19262167f3`.
The unattended run at `20260818T220950Z` completed the full admitted chain,
made sixty successful pre-boundary IMSA observations and sixteen successful
final registration/voice observation pairs, reported zero query failures,
placed no call, and restored exact stock. Every registration value remained
zero and no voice-available-WWAN tuple appeared, so its retained result is the
valid negative `unregistered`, not missing or malformed evidence. Its closed
summary has SHA-256
`7578ee0a0d09145b04a3c398efc259e3e3f075cac1ffeca38f46bb40aff79ac5`.

Image 117 changed exactly the admitted WDS-policy-settings discriminator. Its
100,663,296-byte `all-settings-read-only` boot image has SHA-256
`a94ca91c93d3131c51cf6887f9ca6f76b2632dfc0a4bc2e2730775dc3f8a3943`;
its independently checked 12-role admission has SHA-256
`747f584309f70e31dad9fd3146450cebb2a85c7af19095245f6da93fe07345d3`.
The unattended run at `20260818T222203Z` proved the single Current Settings
request succeeded, then reproduced the baseline exactly: sixty successful
pre-boundary IMSA observations, sixteen successful final registration/voice
pairs, registration zero throughout, no voice-available-WWAN tuple, no query
failure, no dial, and exact stock restoration. Its closed summary has SHA-256
`0b26479abe890dbdef95c3ea5290958efe13e0714287e1389cca15b7e9120151`.
This paired result rules out only that separate-policy-owner request at that
exact pre-DFS placement as sufficient to advance N-CLEAR IMS registration. It
does not show that Current Settings is irrelevant at every owner or ordering.

The later same-owner experiment required a fresh, strictly comparable image
pair. Images 118 and 119 were quarantined because a random temporary output
path changed the embedded `pd-mapper` bytes; Images 120 and 121 were
quarantined because independently generated module-signing state changed the
kernel trust material. Image 122 was rejected after a malformed multiline
shell condition let a signing-state recheck continue despite errors. The
fixed builder now snapshots and rechecks one shared signing state, admits the
stock trusted key as a separate input, and has a behavioral regression for
unchanged, mutated, and missing signing files. Images 124 and 125 were then
built from the same clean commit
`63c37d94b6c41d621bbe775ffcbe3cce0b73eabf` with the same builder and all six
trust inputs. Their normalized build identities differ only in the experiment
name, the admitted post-DFS request count, and the resulting QMI binary; their
normalized initramfs and kernel-manifest differences are limited to that QMI
binary, the image label, and derived output metadata.

Image 124 is the fresh baseline. Its 100,663,296-byte boot image has SHA-256
`1062c7b998ef076d370d12bb79178d2a5412a88304d9afda5365d58fe11b6765`.
Image 125 changes only the admitted same-owner post-DFS request; its
100,663,296-byte boot image has SHA-256
`07f8a692c99c4817ebab3324db012095e10f83b10f9ccc9fcf877079f18ea50c`.
The first Image 125 attempt at `20260818T234229Z` failed closed with an empty
summary and the then-coarse reducer code `imsa_registration_order`; it is
infrastructure failure, not experimental evidence. Exact stock was restored.
Because raw ACM was never retained, that attempt was not reinterpreted. The
host-only reducer was instead changed to distinguish registration before DFS,
without any pre-socket sample, after the terminal record, with a bad attempt
sequence, or before the preceding voice sample. Only the reducer and admission
roles changed; both immutable boot images stayed byte-identical.

The resulting no-dial A/B/A sequence completed under independently checked
admissions. Image 124 at `20260818T233715Z` used admission
`d5d8304d331acece876353b0360bccf9cdc5e910d94fe3643318c63cfaacfda6`;
Image 125 at `20260818T235715Z` used refined admission
`aa510ff08e15234fca2af06319efcfcf02ffca2787f1a23530bc3de0ee8aa0ed`;
and the Image 124 repeat at `20260819T000208Z` used refined admission
`d6c6576d14b97e57ecf0460bb728f8f7c1901e33e15d9a4bf55505965b0ce8df`.
Both baseline summaries are byte-identical, SHA-256
`948d86ce870d519d56e4389bfd666dcdc889958e13db034220e5f8431fa8373b`.
The variant summary has SHA-256
`514c67428444c615829f4fa53a6f366c2865e026ef046890b80a22149b8a553d`
and differs from the baseline only by
`ims_owner_post_dfs_settings_success=1`. Every accepted run completed five DFS
steps, sixty successful pre-socket IMSA observations, and sixteen successful
final registration/voice pairs with zero query failures; every registration
value remained zero, no voice-available-WWAN tuple appeared, no call path ran,
and exact stock was restored.

This A/B/A result proves that one successful all-settings `0x002d` request on
the retained IMS IPv6 owner, issued after the complete five-request DFS
bootstrap and immediately before IMSA observation, is not sufficient to
advance N-CLEAR IMS registration. It does not rule out a different request
mask, indication subscription, concurrent ordering, or another upstream stock
interaction. It earns no rung-17b credit and does not justify a call-capable
image; the next experiment must isolate a different stock/native causal
difference under the same no-dial boundary.

The next frozen no-dial pair isolates one wire action before attempting the
larger stock-schedule relocation. Both arms retain the immediate all-settings
read, AP link configuration, the later post-DFS all-settings read, the same
IMS WDS owner lifetime, and every other diagnostic step. The control sends
one active packet-status `0x0022` request as transaction 7, then uses
transactions 8 and 9 for the immediate and post-DFS Settings reads. The
variant sends no packet-status request: it requires a strict type-4/message-
`0x0022` CONNECTED indication, then uses transactions 7 and 8 for those same
two Settings reads. One shared sticky semantic state observes the retained
owner during Start and every status/Settings response wait, tolerates repeated
valid CONNECTED indications as continuity rather than additional credit, and
rejects any malformed, non-CONNECTED, reconfiguration, or wrong-family
transition. A bounded nonblocking drain at the pre-socket IMSA boundary and
paired drains before each final registration query and after its matching
voice response close queued transitions before either a boundary or terminal
negative result can be accepted.

The retained stock header traces justify the indication envelope and its
placement on the observed task/transaction lineage, but they retain neither
the `0x0022` body nor an explicit local-socket identity. CONNECTED and IPv6
body validation therefore remain a fail-closed public-wire guard, not a claim
that the stock body was previously observed. Stock indications in those
traces carry transaction values 1 and 7, so the indication transaction is not
treated as a request counter and is deliberately not forced to zero. A fresh
same-commit, same-signing-state image pair and independently rooted admissions
are required; this planned comparison is not yet experimental evidence.

Images 126 and 127 implemented that pair from clean commit
`5542310c72813097de39809cd4cbda1e7dc553fb` and one shared six-file signing
state. Their normalized artifacts differ only in the admitted active/passive
schedule, the resulting QMI binary, the embedded image label, and derived
output metadata. Image 126 is the 100,663,296-byte active control with SHA-256
`ee61f469699fc8d26a40f3dfc193fd9b7e556cea713435440300c8edd6a53ef6`;
Image 127 is the same-size passive variant with SHA-256
`6ebdd69f1a90560513091a37b9dfc6f7da775395f8bef5f2c5d5f674d4957565`.
Their initial canonical v5 admission digests are respectively
`dca70863ab60dc2f277e1dc203385f5e8f84d6d0f87cd3487da7abea8de82e2c`
and
`48521cd04ae48b39154443bd72898e18cf9482b5b00cff68c43985e8699a2390`.

Image 126 did not produce an accepted control result. The attempt at
`20260819T005916Z` failed closed with a zero-byte summary and the then-coarse
`payload_done_contract` reducer code. A host-only categorical reducer update
left the boot bytes unchanged; under admission
`a283ff21126e9843145a31503218cd3cd637409c5a33caf0b7667675a70a4392`,
the retry at `20260819T010940Z` identified the actual fixed failure as
`ims_wds_continuity_invalid`. Both attempts placed no call and restored the
exact stock identity and kernel digest. No raw ACM was retained, so neither is
experimental evidence and Image 127 has not been run. The producer now
projects only a closed failure phase (`pre-socket` or `final`) and reason
(`malformed`, `not-connected`, `reconfiguration`, `wrong-family`, or bounded
drain failure). A fresh same-commit pair is required because that categorical
producer change alters the QMI binary; the first successful active control
must precede any passive-arm interpretation.

Images 128 and 129 were the first fresh producer pair after that categorical
change. Both came from clean commit
`aa8a08c2c17acfe7831e740efc9bdd3e65f01cad`; Image 128 is the active control,
boot SHA-256
`4fd57934f5b87587a644fb5aca620cb8af76c9e7a8cd66cd8dc8492769a030cc`,
under admission
`d5a5917ccfea40838eb877a9fb27ca5d70c454912a2a9c3fd74dde32452fce99`.
Image 129 is the unrun passive arm, boot SHA-256
`f6b9c88e8ddcd43da984d2611e84e6fbdd5507af3ceac66c60e6a7a73a5dda80`,
under admission
`86af25d9caa0ee0ff765f5d9849faa38679d5a47180e6f21bc1db16d0cfac24b`.
The Image 128 attempt at `20260819T014444Z` placed no call, failed closed with
zero summary bytes and the privacy-safe code
`ims_wds_continuity_final_not_connected`, and restored the exact stock
identity and stock-kernel digest. The code proves that the first drain after
the pre-socket observation loop was clean and that a well-framed type-4 WDS
`0x0022` indication with status other than CONNECTED was later consumed on the
retained IMS owner. It does not distinguish UNKNOWN, DISCONNECTED, SUSPENDED,
AUTHENTICATING, or a reserved status, nor prove whether a later CONNECTED
indication recovered the bearer.

The same audit found two reasons not to interpret that attempt or run Image
129. First, the final drain followed the last final IMSA observation and its
trailing three-second sleep, so the transition might have occurred after the
measured terminal boundary rather than confounding the observations. Second,
`CONFIG_INITRAMFS_PRESERVE_MTIME=y` retained 18 different regular-file mtimes
between the two images, including 15 otherwise byte-identical helpers; the
v2 built-in manifest did not record that hidden archive metadata. No admitted
control path reads those mtimes, so they are not a plausible explanation for
the WDS indication, but they violate the strict A/B construction. Images 128
and 129 therefore remain quarantined as experimental evidence.

The successor producer removes both ambiguities before another physical run.
It canonicalizes every built-in-initramfs entry to Unix epoch `1755302689`
after the final payload mutation, pins the builder umask to `0002` before any
staged output is created, fails the build if any entry differs, records
every entry mtime, mode, size, and link target in built-in manifest v3, and
makes admission v6 verify every metadata row at that exact epoch. The closed
root has exactly 207 entries and 197 regular files; admission requires an
exact regular-file-to-digest bijection rather than accepting an extra or
unhashed row. It also binds the complete path/type/mode/symlink-target map to
the domain-separated topology SHA-256
`9aa09b3b707e71de8bc997c4a09bbf7b32f8f142c8e8c9f20164b5d9496c6127`;
counts alone cannot substitute another same-cardinality tree. After the kernel
build, the builder parses the actual uncompressed
`usr/initramfs_data.cpio` and requires its 206 non-trailer entries, 197 regular
files, topology, metadata, link targets, sizes, and regular-file digests to
match the retained manifest before admitting the boot image. The WDS observer
now retains only a closed
status class (`unknown`, `disconnected`, `suspended`, `authenticating`,
`reserved`, or `mixed`), reconfiguration and wrong-family bits, whether a
later CONNECTED indication recovered the bearer, the current CONNECTED bit,
and malformed/drain bits. It performs RX-only drains before each final IMSA
registration query and after its paired voice response, omits the obsolete
sleep after attempt 15, and treats the last clean in-loop drain as the
terminal cutoff. The pre-socket drain remains. Any failure crosses the host
boundary only as that fixed vocabulary; raw indication bytes, bearer IDs, and
subscriber data remain absent. A fresh deterministic active control must pass
before a same-commit passive arm is built or interpreted.

The first deterministic rebuild attempt, Image 130, was rejected before a
boot image could be admitted. The outer builder had inherited a restrictive
caller umask, changing eleven staged modes and therefore the closed topology.
No device action occurred. The diagnostic builder now sets umask `0002`
before creating any build root or output, while explicit private evidence and
admission modes remain `0600`/`0700`; the manifest, topology, and actual-newc
checks still reject any unexpected mode.

Image 131 is the resulting active control from clean commit
`a5bab1a3034034d3e49bfdcd3bf7f725e8cc9ad2`. Its 100,663,296-byte boot image
has SHA-256
`d0bfe618fdf032f69d6888d349292f81379f71fe427494c674cafccba2f2818c`;
its canonical admission-v6 digest is
`16bc07e02ea22e2f9b7e33bd9fe46e41b4eaa2c32ef5766334d0c890967a44de`.
Independent audits joined the staged root, actual newc archive, embedded
kernel, clean source, all admitted roles, and fixed signing state before the
run. The unattended attempt at `20260819T030845Z` placed no call and failed
closed at
`phase=final attempt=6 boundary=before-registration status=disconnected` with
all reconfiguration, wrong-family, malformed, recovery, and drain-error bits
zero. That tuple can arise only after final IMSA attempts 0 through 5 completed
their paired registration and voice queries and clean after-voice drains; the
DISCONNECTED indication was first consumed on the exact retained IMS WDS
owner before registration attempt 6, so attempt 6 was not sent. It is a valid
bearer-continuity failure, not an IMS-registration result and not evidence
that the active status request caused the later transition. The privacy
reducer correctly emitted no success summary and retained no raw bytes.
Exact stock identity and the admitted stock-kernel digest were independently
re-proved after the failure. The then-current runner did not persist that
cleanup outcome, so the four-file closed run directory itself must not be
used as a standalone restoration receipt. The active control remains invalid
and the passive arm remains blocked.

The next no-dial active diagnostic keeps every QMI transmit byte, owner, and
transaction unchanged. On the first sticky WDS continuity failure it stops
further IMSA queries, holds the same WDS descriptor open for one fixed
three-second RX-only recovery window, applies the same strict indication
observer, then reports whether CONNECTED recovered and the final connected
state. The transition remains invalid even if it recovers; the producer still
exits failure, emits no success summary, and cannot reach Voice Dial. The
closed reducer adds only the already-admitted bounded progress counters that
preceded the failure, so a recurrence distinguishes IMSA progress without
retaining raw or identifying values. Admission v7 binds the 3,000-ms window.
The runner's failure path separately binds primary and final exit status,
temporary-boot history, a fresh exact-stock proof, the expected stock-kernel
digest, and same-fd hashes of the closed output files. It retires private
snapshots, FIFOs, any partial result, and any success pointer to the failed run
before atomically publishing the failure receipt. A fresh active image and
rooted admission are required; no passive diagnostic may run until that active
control completes without a continuity failure. That was the pre-Image-132
admission rule; the repeated exact active failure below narrows it only for a
failure-mode comparison, not for registration or call credit.

Image 132 is that fresh active recovery diagnostic from clean commit
`b87e896b92c9c68fc3171d51b095e728c303930e`. Its 100,663,296-byte boot image
has SHA-256
`66031c0ba422be539f1a0635bc7d3cf1030ff468f065b6a1259301375b591faf`;
its canonical admission-v7 digest is
`9d8cffbc62740b4898bc51d28663e48ccfbb3a8fe20b70cd36f8087015e9cdde`.
Three independent pre-run audits joined the clean source, deterministic root,
actual newc archive, embedded kernel, fixed signing state, all twelve admitted
roles, the compile-time no-dial barrier, and the same active transaction chain
before the temporary boot. The unattended attempt at `20260819T040633Z`
placed no call and failed closed at the same
`phase=final attempt=6 boundary=before-registration status=disconnected`
boundary as Image 131. The three-second recovery window observed no later
CONNECTED transition: `recovered=0`, `current_connected=0`, with all
reconfiguration, wrong-family, malformed, and drain-error bits zero.

The closed progress projection removes the remaining ambiguity. The producer
completed all five DFS policy steps, sixty successful pre-socket IMSA samples,
and six paired final registration/voice samples with zero query failures;
every observed registration maximum remained zero, no available-WWAN voice
sample appeared, and no reverse-filter socket batch ran. Registration attempt
6 was not sent. The empty success summary is therefore expected and cannot be
treated as a registration result. The runner durably published a closed
failure receipt that binds those output hashes, `restore_required=true`, and
`stock_state=restored-and-proved`; an independent post-run check again matched
N-CLEAR's exact USB port, identity, build, slot, fingerprint, boot-complete
state, and stock-kernel digest. This repeat establishes a recurring explicit
retained-owner DISCONNECTED transition that does not recover within the fixed
three-second window. It does not identify the modem cause or prove that the
early active status request caused the later transition. A blind identical
retry can measure recurrence only. After the same exact active failure in
Images 131 and 132, a fresh same-commit passive-connected arm is now admissible
solely as a causal failure discriminator: it omits the one active status
request while preserving both Settings reads, AP-link timing, DFS, observation
loops, continuity drains, recovery window, and no-dial barrier. If it repeats
the same persistent disconnect, the active status request is not necessary
for the loss; if it survives, that request contributes to the active failure
schedule. A missing or malformed initial passive indication is inconclusive.
The passive arm earns no registration or call credit unless its own complete
clean contract passes, and no call-capable image is authorized.

Image 133 is the fresh same-commit passive arm from
`b87e896b92c9c68fc3171d51b095e728c303930e`. Its 100,663,296-byte boot image
has SHA-256
`4381203c1a8bb3fa63690793828dfe178f84bf700c2fe4a586cd92a9af4b518a`;
its canonical admission-v7 digest is
`4ea108ce76a64ed0f06e416f48ca89062e612a81c726b1ee44f19be4a0dd78b8`.
Independent pair audits proved the intended one-wire-action delta from Image
132: the active status transaction is absent, a strict passive CONNECTED
indication is required, and the otherwise unchanged immediate and post-DFS
Settings requests become transactions 7 and 8. Root topology, metadata,
helpers, source, kernel patch/config semantics, signing state, recovery window,
and no-dial barriers are equal apart from the QMI arm, the derived init label,
and the derived noncredit identity.

The unattended attempt at `20260819T043345Z` placed no call and failed before
the passive comparison reached DFS or IMSA observation. Its zero-byte success
summary and closed reducer projection are
`phase=final attempt=0 boundary=before-registration status=none drain=1`,
with zero DFS steps, pre-socket samples, final registration/voice pairs, query
failures, and reverse-filter batches. This is not a passive experimental
negative and cannot be compared with Image 132's attempt-6 DISCONNECTED
transition. Exact source review established that the tuple is a secondary
local artifact: passive CONNECTED credit was never earned, `run_wds_ims`
closed or never retained the owner descriptor, and the main diagnostic still
entered the final IMSA query because that gate checked only IMSA initialization.
The first continuity drain then rejected `fd=-1` with a local error and
projected it as `status=none drain=1`. The three-second recovery window did not
run; `recovered=0` is only the zero-initialized observer state. The retained
facts cannot distinguish owner setup, Start transport/result failure, a
missing indication, or a strict indication rejection. Raw bytes were not
retained and must not be reconstructed. The runner durably recorded exact
stock restoration, which an independent post-run identity/kernel check
confirmed.

The replacement passive diagnostic keeps every QMI transmit byte, transaction,
and timeout unchanged but classifies the failure at its original pre-credit
boundary. It emits exactly one fixed `passive-connect-invalid` record with a
closed boundary (`before-start`, `start-response`,
`start-response-observer`, `post-start-wait`, or `post-observation`) and reason
(`owner-setup`, `start-transport`, `start-result`, `timeout`, `wire`,
`transport`, `malformed`, `not-connected`, `reconfiguration`, `wrong-family`,
`transaction-invariant`, or `observer-invariant`). It retains only the same
bounded public-status and observer bits; errno, descriptor, endpoint, packet,
bearer, subscriber, and raw response data remain absent. Enum-to-token,
wait-error, observer-state, transaction, boundary, and wait-started mappings
are shared with and executed by the native WDS harness. The reducer receives
the admitted experiment explicitly, fullmatches the marker, admits only
producer-realizable state/boundary tuples, requires it before any connection,
Settings, DFS, or IMSA credit, and then terminates without a summary. It also
binds required and forbidden policy-Settings and post-DFS-Settings records for
every admitted experiment, including structured failure paths. Final IMSA
observation is now allowed only while the retained owner is live and has
strict CONNECTED credit; otherwise `imsa_status=2` makes producer completion
fail without attempting the bogus drain. Another clean passive build and
rooted admission are required before the discriminator is retried. This
diagnostic change does not authorize registration or call credit, and the
compile-time Voice Dial barrier remains mandatory.

Image 134 is that replacement passive diagnostic from clean commit
`945c91fc3765e02dae2468636581a1335a746835`. Its 100,663,296-byte boot image
has SHA-256
`b4faeabbd66f6b6c7d46b94de099ce0821dd35a91811bc42c83d37a973bebef0`;
its canonical admission-v7 digest is
`8251d7555769784c60c7a0ebf8a9508b18d76823cd1bb98300372ed32eeacb08`.
Independent pre-run audits joined the clean source, deterministic root and
actual newc archive, embedded kernel, fixed signing state, all admitted roles,
the passive transaction schedule, and the compile-time no-dial barrier. The
unattended attempt at `20260819T053029Z` crossed the new passive boundary
successfully: it accepted strict CONNECTED credit on the retained IMS WDS
owner, completed immediate Settings transaction 7, all five DFS policy steps,
and post-DFS Settings transaction 8.

The run then made sixty successful pre-socket IMSA observations and six
complete final registration/voice pairs with zero query failures. Every
registration maximum remained zero and no available-WWAN voice sample
appeared. The clean after-voice drain for final attempt 5 was followed by a
well-framed retained-owner DISCONNECTED indication at the before-registration
boundary for attempt 6, so registration query 6 was not sent. The fixed
three-second RX-only recovery window observed no later CONNECTED transition:
`recovered=0`, `current_connected=0`, with all reconfiguration, wrong-family,
malformed, and drain-error bits zero. The runner emitted no success summary,
placed no call, and durably recorded `restore_required=true` and
`stock_state=restored-and-proved` under the exact admitted stock-kernel digest.

Image 134 supersedes Image 133 for the active/passive comparison. Images 132
and 134 reach the same explicit attempt-6 DISCONNECTED boundary with the same
closed progress despite Image 134 omitting the active packet-status request.
That request is therefore not necessary for this recurring bearer loss. This
does not prove the request irrelevant in general, identify the disconnect
cause, establish a lease or inactivity timeout, or explain why IMSA had
already remained zero for sixty seconds before the transition. Image 134 is a
valid causal failure discriminator, not a registration result, and earns no
call or rung-17b credit.

The next stock-shaped no-dial schedule test moves the existing IMS-owner
Settings/link operation instead of adding another copy. Both fresh arms use
the strict passive CONNECTED boundary and identical RX-only continuity
instrumentation. The control retains Image 134's immediate Settings
transaction 7, AP-link configuration, and post-DFS Settings transaction 8.
The variant performs no same-owner request between Start transaction 6 and
the five-step DFS prefix, then issues the sole same-owner Current Settings
request as transaction 7, configures the IMS link from that response, and
begins IMSA observation. This is the smallest implementation of the retained
stock transaction order. Moving AP-link configuration is an inseparable
confound of that combined schedule: a positive result attributes causality
only to the whole schedule/early-interrogation/link-timing change, while a
complete negative rules out that observed schedule as sufficient.

The repeated disconnect also makes the standardized optional WDS
Packet-Service-Status cause fields worth retaining as common instrumentation,
not as another arm difference. The observer may classify the public Call End
Reason and Verbose Call End Reason into a closed vocabulary and retain only a
bounded monotonic bearer-age class; it must reject malformed or duplicate
fields and must never expose raw TLVs, numeric reason codes, addresses, bearer
IDs, or subscriber data. Those RX-only fields can distinguish an inactivity
expiry from network, policy, radio, or local termination without changing any
QMI transaction. They remain explanatory failure evidence and cannot turn a
continuity loss into registration credit.

The admitted projection is `closed-v1`. It records `cause_shape` as
`none|basic|verbose|both`; maps the basic reason only to
`client-end|network-end|regular-deactivation|filter-tft|other`; maps the
verbose type only to `mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other`; and maps the
verbose reason only to
`pdn-inactivity-timer|mpit-expired|network-initiated|app-preempted|regular-deactivation|data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|protocol|other`.
Missing fields are `absent`, and every unlisted public value is `other` rather
than an inferred cause. The bearer-age field is the elapsed monotonic time
between the first strict CONNECTED credit and consumption of the first
non-CONNECTED indication, rounded down into five-second buckets `0` through
`23` and capped at `24plus`. It is host-observation age, not a modem emission
timestamp or proof of a lease duration. The TLV shapes and public enum values
come from libqmi's WDS service schema and WDS enum definitions; those sources
remain semantic references rather than runtime dependencies.

Images 135 and 136 implemented the matched stock-shaped schedule pair from
clean commit `704545c5a398db6431e5a2c565047dcf3a13032d`. Image 135 is the
100,663,296-byte passive control with boot SHA-256
`b8838fd890620f0b1181c641fac473cc4b4a75045fb691a640f50122183b52dd`
and canonical admission-v8 digest
`a9abbd7c5b734146369a88bb891513da4e917f65a4b27d28aea048e2b6f45fc9`.
It retains immediate Settings transaction 7 and AP-link configuration, then
post-DFS Settings transaction 8. Image 136 is the same-size sole-post-DFS
variant with boot SHA-256
`fcbf25959f4e062c408ee841b1474178b330f651cb803013782f869bf6039ca2`
and canonical admission-v8 digest
`06016fadd9db17f106ec8f678b765a3d9425f1427a0c3ef8900a68ee0d547648`.
It makes no same-owner request between Start transaction 6 and the five DFS
steps, then performs the sole Settings request as transaction 7 and configures
the link from that response. Independent audits joined both deterministic
roots and actual newc archives, embedded kernels, fixed signing state, clean
source, twelve admitted roles, closed cause/age projection, and compile-time
no-dial barrier. Their normalized roots differ only in the QMI binary, the
image-label-bearing init, and derived noncredit JSON.

The Image 135 control attempt at `20260819T070222Z` crossed passive CONNECTED,
both admitted Settings phases, all five DFS steps, and sixty successful
pre-socket IMSA observations. It then completed five paired final
registration/voice observations before consuming a retained-owner
DISCONNECTED indication at the before-registration boundary for attempt 5;
registration attempt 5 was not sent. Its closed cause projection is
`cause_shape=both basic_end=other verbose_type=cm verbose_end=other` with
`bearer_age_5s_bucket=24plus`. The three-second RX-only recovery window saw no
later CONNECTED indication. All registration maxima remained zero, no
voice-available-WWAN sample or query failure appeared, no reverse-filter
socket batch ran, and the runner durably recorded exact-stock restoration.

The Image 136 variant attempt at `20260819T071135Z` reached the same admitted
prefix using the sole post-DFS Settings/link schedule. It made the same sixty
successful pre-socket observations and seven paired final registration/voice
observations before consuming DISCONNECTED at the before-registration
boundary for attempt 7. Every other retained reducer field is identical to
Image 135, including zero registration maxima, zero available-WWAN voice
samples, zero query failures and socket batches, the anomaly/recovery/drain
bits, the two lossy cause classes, and the saturated age bucket. It likewise
placed no call and durably recorded `restore_required=true` and
`stock_state=restored-and-proved` under the admitted stock-kernel digest.

This pair shows that removing the immediate Settings request, deferring AP-link
configuration, and retaining only the sole post-DFS transaction was not
sufficient to prevent the recurring closed DISCONNECTED phenotype. Conversely,
the control's early read/link and duplicate-read schedule is not necessary for
a broadly equivalent continuity failure. The attempt shift from 5 to 7 does
not establish delayed loss: one pair and a saturated `24plus` bucket cannot
separate a schedule effect from ordinary run timing, and identical `other`
classes do not prove identical numeric modem causes. Neither run reached the
terminal IMS-registration contract. They establish registration zero only for
their completed observations, earn no call or rung-17b credit, and do not rule
the composite schedule in or out as sufficient for eventual registration.

The fixed-window discriminator isolates only the recurring failure window's
final post-NAS IMSA traffic. Fresh matched arms retain Image 136's passive
CONNECTED, sole post-DFS Settings transaction 7, deferred link configuration,
five-step DFS prefix, sixty one-second pre-socket IMSA observations, eight-
second wait, general WDS, and NAS observation. The diagnostic build
deliberately keeps cellular UI publication disabled; it neither calls the
publication helper nor treats that absent local mutation as prerequisite
proof. After the common prerequisites, both arms require one clean retained-owner WDS
drain and establish one private monotonic origin for an exact 48-second final
window. They then share sixteen three-second slots, WDS drains at each slot
start and at each slot's two-second boundary, and one final cutoff drain. Slot
zero reuses the clean entry drain, so a completed arm has exactly 33 WDS
drains. The schedule uses absolute `CLOCK_MONOTONIC` deadlines, a 900-ms QMI
request limit inside each one-second subslot, and a 100-ms maximum boundary
lateness; timeout, clock regression, query failure, or overrun is
infrastructure-invalid rather than an experimental negative.

The `paired-imsa-16x3s` control sends exactly one IMSA registration request in
the first subslot and one voice-service request in the second subslot of every
slot, for 16 exact pairs, and continues through all slots even after a ready
sample. The `quiet-wds-rx-16x3s` arm sends no final IMSA request and does not
advance the IMSA transaction counter; it consumes bounded IMSA indications at
the same scheduled boundaries to avoid an avoidable receive-backpressure
difference. Neither arm sends a request on the retained IMS WDS owner, whose
next transaction remains 8. A common terminal drain at 48 seconds closes the
window. Completion uses diagnostic-only `imsa_status=3` for paired and `4` for
quiet; invalid evidence remains `2`, and neither fixed-window strategy can
satisfy the existing call-dispatch predicate `imsa_status == 0`.

Admission v9 intentionally admits only the common experiment
`ims-owner-passive-connected-sole-post-dfs-settings-read-only` plus one
mandatory top-level `strategy` selector with those two values. It rejects the
historical schedules for new runs while their immutable v8 admission tools
continue to verify their retained capsules. The admission, build identity,
noncredit JSON, reducer, runner, launch receipt, failure receipt, and result
all bind the strategy; completed evidence must prove the 16 slots, 33 WDS
drains, arm-exact request and transaction counts, and a terminal
`final_window_status=0`. The control must run first and reproduce a valid
within-window disconnect or complete cleanly before the quiet arm is useful.

Images 137 and 138 instantiated that schema-v9 pair from clean commit
`c6036cec696763d72aebfd86fbf9f93866bf6ead`. Image 137 is the paired control,
with boot SHA-256
`69206ee08d1ce6ae257457b75bb19786ad9e12c79574eb7f2487b181378970ef`
and canonical admission digest
`a6bbb8fea8d3379f99394207d156dec804a3d433311f116f5132793c47cb7e8c`.
Image 138 is the quiet arm, with boot SHA-256
`6765f1d1936d67964fd76bc2cc7bc125a5bef1aaee45fe544f7cd81fa17731b8`
and canonical admission digest
`645ad2fc046cfa3828b9407cadb43765f52cfe20041d549a120fcb0b1b41e36f`.
Their deterministic root/archive/kernel/trust closure and normalized
paired-versus-quiet isolation passed independent review.

The paired Image 137 was run twice, at `20260819T090113Z` and
`20260819T090812Z`. Both attempts stopped before the first fixed-window drain
with the same closed record: `phase=invalid`, `slot=-1`, `boundary=entry`,
`reason=prerequisite`, transaction 8, and zero slots, drains, registration
requests, and voice requests. Both runs placed no call and durably restored
and proved the exact stock kernel. The runner's top-level ACM-failure message
was secondary: the reducer rejected the admitted line, closed its FIFO, and
the upstream copy could then terminate with SIGPIPE. The retained generic
prerequisite category did not bind the completed prefix and could not identify
which producer predicate failed. These are infrastructure/observability
failures, not paired-arm results. Image 138 remains quarantined and unrun.

Admission v10 keeps the same experiment and two strategy tokens but admits
only the repaired evidence contract. The producer snapshots each prerequisite
in causal order and emits one privacy-safe `failed_check` token for the first
failed predicate before any fixed-window request, drain, sleep, or clock
origin. The closed vocabulary covers bootstrap, UIM/data-plane, IMS-owner/DFS,
the sole post-DFS Settings/link operation, the exact pre-window accounting,
general WDS/NAS, retained descriptors/transactions, and observer state. The
pre-window contract is no longer the ambiguous scalar timeout result: entry
requires exactly sixty attempts, sixty successful QMI responses, sixty
present registration TLVs, registration maximum zero, and no query failure.
Each pre-window record carries a closed registration-presence bit, so an
actually present `0xffffffff` value cannot collide with the missing-TLV
sentinel used by the privacy projection. Such a value is nonzero and therefore
fails under the nonzero prerequisite rather than being mislabeled as missing.
The reducer joins every prerequisite token to the strongest producer-observable
prefix and rejects the old unclassified Image-137 shape.

Schema v10 binds those semantics as
`ims_final_observation_prerequisite_classifier=first-failing-v1`,
`imsa_pre_window_contract=60-valid-present-max0-v1`, and
`cellular_ui_publication=disabled-diagnostic`. It also binds
`runner_child_status_contract=dual-status-v1`: the runner reaps and records
both ACM and reducer children before attribution, recognizes only the narrow
closed-reducer-plus-downstream-SIGPIPE case, and retains both statuses and the
closed arbitration outcome in its durable failure receipt. The repair changes
no QMI request, receive checkpoint, transaction, sleep, or fixed-window arm;
therefore a fresh matched build is required, but the causal paired-versus-quiet
question remains unchanged. Only a newly admitted paired control with an
interpretable prefix may authorize the corresponding quiet arm.

Images 139 and 140 instantiated that schema-v10 pair from clean isolated
commit `3c9e76379931173f8401c14caec014be34a34e7b`. Image 139 is the paired
control, with boot SHA-256
`6d16b9a06b3256b0c5736c8221764df243e726b2646672139f1961be917eee79`,
build-identity SHA-256
`36d35b32a06cecb74a3a4b3e0028cceae87d2c580318e29ee3868810978399ac`,
and canonical admission digest
`d0b71364d311b2c0b0e5b6836c128a75bd0d9f11a8fca5afd18b32d9e3964e1a`.
Image 140 is the quiet arm, with boot SHA-256
`d53226b62b7adfd32a476cbee89ca38df587f92f3b8259c185bf1fa7a3ea6988`,
build-identity SHA-256
`0c9e87735e93b2f73941917074e88f8cb6618aa873b43541bd2569b022a326bd`,
and canonical admission digest
`ad92c6cad5bde31630639000c44b039324683f6b17d7cedd2fca583a3fc753e7`.

The Image-139 run capsule is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-139-paired-imsa-16x3s/runs/20260819T104750Z.nclear-ims.bzfWqc`.
Its `launch-receipt.txt` SHA-256 is
`9f15fbc86958ac10d292d3dcd06dc44bcd8af1a5e390b0c04ea0539845f46c64`,
its closed `reducer-status.txt` SHA-256 is
`52f94baf9287c6f12dbb4347bfd89b42c966ea166436cc66b19e357ec52db633`,
its `failure-result.txt` SHA-256 is
`ac9d62386860240fe0971ec8f08e106c87ca3c48fd6285a5b89579115822d981`,
and the durable `LATEST_FAILURE` pointer SHA-256 is
`9f36bbee29eca71cc3e12182daf97d74dd32b2b85e07447bb893618390581b53`.
The receipt records `primary_exit_status=1`, `final_exit_status=1`,
`acm_exit_status=13`, `reducer_exit_status=1`,
`reducer_status_validation=closed`, and `child_outcome=dual-failed`, then
requires restoration and proves `stock_state=restored-and-proved`.

The closed reducer result is
`code=imsa_final_observation_invalid strategy=paired-imsa-16x3s slot=-1
boundary=entry reason=prerequisite failed_check=bootstrap-init-pdc-qms
final_window_status=1 slots_completed=0 wds_drains=0
imsa_registration_requests=0 imsa_voice_requests=0
ims_wds_next_transaction=8 final_age_3s_bucket=absent`. This is zero arm
entry: no paired-arm final request or fixed-window WDS drain occurred, so it
is neither a paired result nor evidence about the polling-vs-quiet question.
The targetless diagnostic defined the public-test compilation path in order
to include the read-only IMS bootstrap, but deliberately supplied no
call-admission PDC target selector. The PDC/QMS helper then deterministically
forced its combined return value to failure for the absent target, and that
same value was reused as the common bootstrap prerequisite. The classifier
therefore exposed a bootstrap/call-admission conflation common to both arms;
it did not prove that read-only PDC discovery itself failed or succeeded,
identify an active configuration, or authorize a call.

Admission v11 continues to admit only
`ims-owner-passive-connected-sole-post-dfs-settings-read-only` and the paired
and quiet strategies, while separating the two meanings under
`pdc_qms_contract=bootstrap-vs-call-admission-v1`. After the same unchanged
read-only PDC request schedule, the producer retains two orthogonal statuses.
The bootstrap result covers opening the control, registering for events, and
producer-internal selector-request construction integrity; it alone feeds the
fixed-window `bootstrap_pdc_qms_ok` prerequisite. Call-target admission
succeeds only when the compiled selector is 0 through 2 and that required
selector's selected-config and config-info validation succeeds. Dial
admission requires both statuses, so selector `-1` in the targetless no-dial
diagnostic no longer masquerades as a bootstrap failure but still forces
`voice_prerequisites_ok=0`. Informational results for non-target selectors do
not establish target identity, and no PDC request byte, order, or client
lifetime changes. Admission v11 also binds
`runner_child_status_contract=closed-reducer-primary-v2`: when reducer-status
validation is closed and the reducer has its exact failure exit 1, that
decision is the primary child failure. ACM exit 0 remains a reducer-closed
failure; any simultaneous nonzero ACM status is retained as auxiliary failure
evidence, not a competing primary diagnosis or success. The old v10 capsules
remain self-verifiable only with their embedded v10 admission tools; the v11
CLI rejects v10 and cannot cross-admit one into a new run.

Image 140 remains quarantined and unrun because its common source contains the
same deterministic pre-arm gate. Running it could add no arm comparison.
Separating the PDC/QMS outcomes and changing the host attribution contract
changes embedded and admitted artifacts, so neither Image 139 nor Image 140
may be reused in the experiment. A fresh schema-v11 matched pair is required,
and its newly admitted paired control must first produce an interpretable arm
result before the corresponding quiet image can be authorized. This repair
does not itself establish IMS registration, bearer continuity, PDC identity,
or any phone-call credit.

Images 141 and 142 are that fresh schema-v11 pair. Builder2 produced both from
clean isolated commit `cca8dec45dd98478e7a1907afa50423c772efe60`, tree
`73d8728977f478d16cdfa087ec67874c3b84fddb`. Image 141 is the paired
control, with boot SHA-256
`4c12ed2c2c1fa230744de906683b178a7e4ad404e1db5c25ac837fccba9d82f4`,
build-identity SHA-256
`33f8da92caf56dd68a802299ae5a9705f7d7483b8aa50ee4cc07d3e7f2c2a42e`,
and canonical admission digest
`b1b0b034947987c511363cfca9aa36b6b1a53f18b589c42116507fede8008e99`.
Image 142 is the byte-matched quiet arm, with boot SHA-256
`d751f2891a698b2af23b18a55ab85febad02d88a3d410101a1fc386151e34e4c`,
build-identity SHA-256
`ccda4a642dd3c5f10546e9bb67a5142836100317b40a2dc8e3f1949c63dd5007`,
and canonical admission digest
`4905328276595fcc5706d8e1b3343b202aec178f4c4eb696ab1db6d3d62ab86c`.
Independent audits closed both roots, actual newc archives, embedded kernels,
boot containers, trust inputs, twelve admitted roles, v11 contracts, and
compile-time no-dial path. Their controlled delta is exactly the paired versus
quiet strategy and its derived QMI, init-label, manifest, kernel, boot, and
admission bytes. Image 142 remains sealed and unrun.

Image 141 then produced two independently durable but zero-entry control runs.
The first run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-141-paired-imsa-16x3s/runs/20260819T115156Z.nclear-ims.uu66AY`.
Its launch receipt, closed reducer status, failure receipt, and durable
`LATEST_FAILURE` pointer have SHA-256 values
`36d4f55838419e96d8a0592b14eb5bb9924203f4cab151a3888fa0726d78a239`,
`4a5f7d022a5f0431d66c4544dfef4cb804093cf1b20bd4179bf795d5ef66ab5c`,
`5cd1d696430031112f8aea79d43d4d43209de8869745771b2c63f653948c13f9`,
and `ff7689acae6b4765233e8e11dd38d961a2339558904bdb8b3de094172588d07e`.
One explicitly predeclared byte-identical retry is retained at
`/home/ccheever/n-clear-rung17b-ims-diagnostic-141-paired-imsa-16x3s/runs/20260819T120201Z.nclear-ims.QCoy7l`.
Its launch receipt, byte-identical reducer status, failure receipt, and current
`LATEST_FAILURE` pointer have SHA-256 values
`527d440effb581b6056b1caabc996c48e88433c5ab8325ce111d75b0873813c0`,
`4a5f7d022a5f0431d66c4544dfef4cb804093cf1b20bd4179bf795d5ef66ab5c`,
`bd6ca36c49314dd5c41bd5873bc05236b2285ff64ab95fec7f2bccdd8f17f491`,
and `bcc88ec2ac835632ce9a29c56fa03836c290f4c19ab32d66010cbcc5a6a6b605`.
Both receipts record reducer-primary closed failure, ACM status 13 only as
auxiliary evidence, no summary or result, compile-time-disabled call action,
and `stock_state=restored-and-proved`; an immediate serial-pinned readback also
matched the admitted stock-kernel SHA-256
`145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab`.

Both runs produced the exact closed tuple
`code=imsa_final_observation_invalid strategy=paired-imsa-16x3s slot=-1
boundary=entry reason=prerequisite failed_check=bootstrap-init-nas-primary
final_window_status=1 slots_completed=0 wds_drains=0
imsa_registration_requests=0 imsa_voice_requests=0
ims_wds_next_transaction=8 final_age_3s_bucket=absent`. The ordered
classifier proves the repaired PDC/QMS bootstrap and every earlier predicate
through DFS watch, then proves only that the retained primary NAS bootstrap
aggregate was nonzero. It does not identify NAS lookup, bind, or one of the
required full-sequence requests, distinguish transport/malformed/QMI failure,
or prove anything about a carrier registration outcome. It ran before the
fixed-window origin, first WDS drain, slot, or IMSA request. The two runs are
therefore neither paired-arm observations nor authority to run Image 142. No
third unchanged retry is permitted.

The producer already emits the required bounded NAS phase and response records
into the volatile ACM stream. Admission v12 therefore separates the exact
top-level object
`host_reduction={bootstrap_nas_primary_projection:
first-required-substep-closed-v1,producer_wire_delta:0,
raw_retention:forbidden}` from the unchanged 45-field image `safety` object and
81-field embedded identity. The frozen host-role SHA-256 values are
`d298855d9107a090642c07ab009c1e92073bc99338ebcdae55d2485657214814`
for the runner,
`a28495e146ff238e1cdba628b15fe893ae5613ea4531fe4cacc7cce22edf96b8`
for the reducer, and
`ac6206a0dfc3297c79a04e55ebc35773cb04611440c12847cd5eb23f5c7eb997`
for the admission tool. The v12 reducer classifies only the first required
primary-NAS failing substep and one closed outcome class while retaining no
errno, QMI error, byte count, QRTR identity, packet, timing, carrier, or
subscriber value. Its exact phase vocabulary is `bind-open`, `bind`,
`serving`, `signal`, `event`, `system-info`, `indications`, `dual-standby`,
`query-cc`, `query-4d`, `query-150`, `query-7e`, and `query-7c`; its exact
outcomes are `lookup-failed`, `transport-failed`, `response-status-1`, and
`response-status-minus-1`. The runner, reducer, and admission-tool roles
change; the existing Image-141/Image-142 boot, QMI, identity, integration,
payload, builder, kernel-manifest, and built-in-manifest bytes do not. New
immutable v12 capsules must prove that exact host/image split and cross-reject
v11. Run only the v12-wrapped Image 141 first; withhold the v12 Image-142
admission hash and transfer until a complete, interpretable paired control
authorizes it.

The immutable Image-141 v12 capsule is
`/home/ccheever/expose-build/admissions/nclear-rung17b-ims-diagnostic-141-v12-nas-primary`.
It reuses the exact Image-141 boot and embedded identity above, has canonical
admission SHA-256
`59fe09c1cb06cad9e063a6752a54bba086b37fc8c09de02f3407ccfc90a1ee54`,
and changes only the admitted runner, reducer, admission tool, and derived
admission JSON from the v11 capsule. Stable-file audits, both admission
verifiers, and rooted runner artifact-only verification closed the thirteen
private capsule files and the exact nine unchanged image-role joins. No v12
Image-142 capsule was published or transferred.

The sole v12 paired run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-141-v12-nas-primary/runs/20260819T125327Z.nclear-ims.phxrdy`.
Its launch receipt, reducer status, failure receipt, and durable
`LATEST_FAILURE` pointer have SHA-256 values
`5a64345f6c9fd17b4f4551328ae542ccbfc19890923394e4a04b9ff00ea9a8ac`,
`0caf8cfd5ed1373c06acdf4597e5c97c857dff8e87992b8e9e825bcf6580adf7`,
`e2e59c1994946619f2791f83011a070e05544eced471ffa6580bf01c2c6a1344`,
and `f0fcc6ffb0b5f90235da05c4c4473849337a28962aacbc99be2d8ead0af68bde`.
The durable closed result adds
`nas_primary_failure_phase=system-info
nas_primary_failure_outcome=response-status-1` to the same zero-entry paired
failure. It proves that primary NAS bind and the ordered required serving,
signal, and event steps did not fail, then the request locally labelled
`nas-system-info` with message ID `0x0070` received a syntactically parsed QMI
failure result. It still ran before the fixed-window origin, first WDS drain,
slot, or final IMSA request. The receipt records reducer-primary failure,
ACM status 13 only as auxiliary evidence, an empty summary, no call credit,
and `stock_state=restored-and-proved` against the admitted stock-kernel hash.

The `system-info` phase name is only the producer's closed label, not standard
NAS Get System Info: [public libqmi assigns that query to message
`0x004d`](https://gitlab.freedesktop.org/mobile-broadband/libqmi/-/blob/b7913df8b49330956f0337dcc6255f63751fdda1/data/qmi-service-nas.json#L2328-2334),
which this same bootstrap sends later as `nas-query-4d`. A public mirror of a
[Qualcomm-generated NAS v1.92 IDL
header](https://github.com/bcyj/android_tools_leeco_msm8996/blob/f242858a8cbb2c9ad9b5b2e53d75380ae775727a/qmi/services/network_access_service_v01.h#L13766-L13874)
instead identifies `0x0070` as Limit System Info Indication Reporting; the
request's mandatory eight-byte mask is zero, asking for no reporting limit.
That historical generated header strongly matches the message and payload but
does not establish the current modem's service revision or response. The
retained v12 result intentionally omits the numeric QMI error, so
it cannot establish whether the request had no effect because that state
already held, was unsupported or malformed, or met a transient modem state.
It is not a carrier, registration, or paired-versus-quiet result. Image 142
therefore remains sealed and unauthorized, and another unchanged v12 run is
not permitted.

Admission v13 may reuse the same byte-exact nine image roles while changing
only the three host roles and canonical admission JSON. Its exact top-level
host contract is
`host_reduction={bootstrap_nas_primary_projection:
first-required-substep-qmi-error-class-closed-v2,producer_wire_delta:0,
raw_retention:forbidden}` outside the unchanged image safety and identity.
For a canonical status-1 response it retains only one public closed QMI-error
class: `no-effect` for error 26; `unsupported-command` for errors 25, 71, or
94; `request-invalid` for errors 1, 17, 19, 45, 48, or 70;
`state-unavailable` for errors 23, 52, 53, 68, 74, 90, 93, 95, 116, 117, or
118; and `other` for every other nonzero 16-bit value.
Lookup, transport, and status-minus-one outcomes carry no error class; numeric
errors and response bytes never cross the reducer boundary. The `0x0070`
step remains required in v13, so this is diagnostic closure rather than a
bootstrap waiver. Run only the re-admitted paired Image 141. A closed
`no-effect` or `unsupported-command` result can justify a later matched
producer/image experiment that treats this configuration step as
non-gating; no v13 outcome directly authorizes the quiet arm.

The clean host-v13 source commit is
`f224900666b175cca6bc065095aa663c5d1a92a3`. Its immutable paired capsule is
`/home/ccheever/expose-build/admissions/nclear-rung17b-ims-diagnostic-141-v13-nas-qmi-class`,
with canonical admission SHA-256
`59dcc78cd72079d7ce1aa33666558db7e47c09fea19d6ca1bd8514e7f709c3a4`.
Independent stable-file, canonical-admission, mutual-schema-rejection, and
exhaustive 65,535-value projection audits passed. Its nine image roles remain
byte-identical to v12; the runner, reducer, admission tool, and derived JSON
are the only admitted deltas.

The sole v13 paired run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-141-v13-nas-qmi-class/runs/20260819T132159Z.nclear-ims.SyHUwo`.
Its launch receipt, closed reducer status, failure receipt, and durable
`LATEST_FAILURE` pointer have SHA-256 values
`553fbb1971886902fb649cb38cf6534cf146470bbe4f75af0a077f581993c30e`,
`2e6aecf4dbac6eb2ec8ac52f6a84463e47af6acc039ba2121e3aa359c1ac1d14`,
`cce3f452b1dd612a84f8c2953fbd906a3700ad90ab4ecf8b428316e6f3a26998`,
and `db9f0db437310b1936ca44edc9db3558c6f21e857467a98455c8d296735c9383`.
The exact closed result retains
`nas_primary_failure_phase=system-info
nas_primary_failure_outcome=response-status-1
nas_primary_failure_qmi_error_class=request-invalid`. This excludes the v13
`no-effect`, `unsupported-command`, `state-unavailable`, and `other` classes,
but intentionally identifies only the closed set of public QMI errors 1, 17,
19, 45, 48, or 70. It does not yet distinguish malformed message, missing or
oversized argument, invalid data format, invalid argument, or invalid
operation. It again stopped before the final-window origin with zero slots,
WDS drains, and final IMSA requests, so it is not a paired-arm result and
does not authorize Image 142. The receipt records closed reducer-primary
failure, ACM status 13 only as auxiliary evidence, no dial credit, and
stock restoration proved against the admitted stock-kernel digest. Another
unchanged v13 run is not permitted.

Admission v14 keeps the same five-class field and changes only the host
projection contract to
`first-required-substep-qmi-error-class-detail-closed-v3`. Exactly when the
class is `request-invalid`, it appends one closed detail token:
`malformed-message`, `missing-argument`, `argument-too-long`,
`invalid-data-format`, `invalid-argument`, or `invalid-operation`, mapping to
public QMI errors 1, 17, 19, 45, 48, and 70 respectively. The detail is
forbidden for every other class and outcome; no number, response byte, errno,
or endpoint is retained. As with v12 and v13, this changes only runner,
reducer, admission-tool, and derived admission bytes around the exact same
Image-141 boot. Run the paired wrapper only; Image 142 remains withheld.

The clean host-v14 source commit is
`2cc02f856cffb1941f8199fc613800a939ea8bb3`. Its immutable paired capsule is
`/home/ccheever/expose-build/admissions/nclear-rung17b-ims-diagnostic-141-v14-nas-qmi-detail`,
with canonical admission SHA-256
`f7b1cebf5048b355e751eb0573a56e970ca4de32139576b070172fe44335ed7f`.
Independent stable-file, canonical-admission, role-identity,
cross-schema-rejection, and rooted-runner audits passed. The nine image roles
remain byte-identical to v13; only the runner, reducer, admission tool, and
derived JSON changed.

The sole v14 paired run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-141-v14-nas-qmi-detail/runs/20260819T135018Z.nclear-ims.BY7450`.
Its launch receipt, closed reducer status, failure receipt, and durable
`LATEST_FAILURE` pointer have SHA-256 values
`3d591983226b52f412f2afc233fa38ca9ab2acbc3bb54285851101d2a4ee4753`,
`b1c322ef298e45ae4ba3aff171d3e3282493311256bc02dcbd34997318a4a170`,
`72083fa279c66e7b315328ae102bacd5ade04783230b6fb641408ecf9590883b`,
and `7533c7eb08efb5045b2c788060c144be30d2098f515a341698a9c487101dfdfa`.
The exact closed suffix is
`nas_primary_failure_phase=system-info
nas_primary_failure_outcome=response-status-1
nas_primary_failure_qmi_error_class=request-invalid
nas_primary_failure_qmi_error_detail=malformed-message`. It occurred at entry
with slot `-1`, IMS-WDS transaction `0`, and zero final-window drains or IMSA
requests. The five-file failure capsule is exact and private, the child outcome
is closed-reducer-primary with ACM status 13 retained only as auxiliary, and
both the admitted cleanup receipt and an independent serial-pinned postflight
prove the exact stock-kernel digest. This is still not a paired-arm result and
does not authorize Image 142.

The malformed request has a local byte-exact cause. The `system_info` array
declares TLV `0x01` length `8` but contains only seven value bytes: ten bytes
total instead of the required eleven. The generic QMI request path copies
`sizeof(system_info)`, so the modem receives a truncated TLV. The historical
[generated request descriptor](https://github.com/bcyj/android_tools_leeco_msm8996/blob/f242858a8cbb2c9ad9b5b2e53d75380ae775727a/qmi/services/network_access_service_v01.c#L6637-L6641)
independently specifies mandatory TLV `0x01` with a generic eight-byte value,
matching the eleven-byte corrected encoding. Keep `0x0070` required, add the
missing zero byte, and rebuild a fresh matched paired/quiet image pair. Run the
corrected paired arm first. Do not rerun the malformed Image 141, and do not
use old Image 142 as its control: the common producer wire bytes no longer
match after this repair.

The corrected pair uses admission schema
`nclear-rung17b-ims-diagnostic-admission-v15`. It retains the v14 NAS failure
projection token and unchanged image-safety/identity fields, but changes the
exact top-level host-reduction fact to `producer_wire_delta=1`; `0`, booleans,
strings, and other integers fail closed. This is a one-byte common producer
repair, not a host-only reinterpretation. The reducer grammar remains v3.
Images 143 and 144 are respectively the fresh corrected paired and quiet
builds from one clean commit. Their frozen pre-run rule required both immutable
capsules to pass normalized pair audit, Image 143 to run first, and Image 144
to remain sealed unless Image 143 produced a complete interpretable
final-window result. As recorded below, Image 143 did not produce that result,
so Image 144 remains sealed.

The clean corrected-image source commit is
`0f3363aa87622edfe3ffaf228bda5c22fc9c39ca`. Image 143's admitted boot,
build identity, and strategy-specific QMI binary have SHA-256 values
`8601f7fec4958cb60a18c82aa0153d91e7223256c2379b6bd377e6bbd518e505`,
`700d1c98323b91cbec5b0aa6cc3e692229e405ba1244c1440bd0e44bebc4d3bf`,
and `7c7730e3e4a4d67e25ef538fda63f06c53090e339a1cc1ecfed0074bb79b4472`.
Its immutable v15 capsule is
`/home/ccheever/expose-build/admissions/nclear-rung17b-ims-diagnostic-143-paired-imsa-16x3s`;
the 3,704-byte canonical admission has SHA-256
`1e1526689ad9013cc111059282a960691c3797087b6d58fd28641a296275b0b6`.
Image 144's corresponding boot, identity, and quiet-arm QMI binary have
SHA-256 values
`c28ba28c26cebc3ff0f9ff5650efb43421b1bab11d6b4a6a13d40bf2a643c4db`,
`f0e9a7bab9718bb7ef554c5a4f829ad82f777d024b427768a02c195bcd201ba6`,
and `1bc8dd31effad6c2df426955531029be5ede985e9025a0c93ef330b90f510221`.
Its immutable v15 capsule is
`/home/ccheever/expose-build/admissions/nclear-rung17b-ims-diagnostic-144-quiet-wds-rx-16x3s`;
the 3,707-byte canonical admission has SHA-256
`ed6f4c7a2f4ca3c238a9fc9668b1cbb551580f3ef214f59d80ca6672f61b904e`.
Independent source, normalized-pair, semantic, stable-file, admission, and
rooted-runner audits passed before Image 143 was transferred.

The sole Image 143 run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-143-paired-imsa-16x3s/runs/20260819T143501Z.nclear-ims.nazHRu`.
Its 1,390-byte failure receipt, 909-byte launch receipt, 337-byte reducer
status, 164-byte fastboot receipt, empty reduced summary, and 108-byte durable
`LATEST_FAILURE` pointer have SHA-256 values
`8abfe8c26fcc1fc77b02041a9481dc91c4c3ab34a5794b14b674f891f631e45b`,
`eecbeae2e829bef0657cfbab6a5889ee2b540cd73102ce922c1a5b9e1c2508b5`,
`b271c876342b2a78946b4e2e9dc292fcd55c5d4dd9530b9a974221a132d0c041`,
`e11400ae48c8087f05d4f47535601320e705b3571f46ee8c952d9602b6748a00`,
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`,
and `d1f3f884be7c4c0d012a61a914ad5b5428fec0f7e680aac1311cc75830a9f217`.
The exact closed result is
`code=imsa_final_observation_invalid strategy=paired-imsa-16x3s slot=-1
boundary=entry reason=prerequisite failed_check=post-nas-observation
final_window_status=1 slots_completed=0 wds_drains=0
imsa_registration_requests=0 imsa_voice_requests=0
ims_wds_next_transaction=8 final_age_3s_bucket=absent`. Thus the corrected
`0x0070` request passed the earlier malformed-message boundary, but execution
still stopped at the post-NAS prerequisite before entering slot zero. It is
not paired-arm evidence. The receipt records primary/final/reducer status 1,
ACM status 13 only as auxiliary, closed reducer-primary handling, and
restoration proved against stock kernel SHA-256
`145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab`;
an independent serial-pinned postflight proved the same stock state.

The new stop exposes a source-level contradiction rather than a QMI wire
failure. `query_nas` returns success only after both a terminal QMI-success
response and a parsed legacy registration value equal to `1`. The immediately
adjacent voice prerequisite deliberately excludes that legacy `nas` verdict
because its generation-specific registration enum may lag an otherwise ready
IMS bearer. The fixed-window entry then accidentally restores the excluded
gate with `.post_nas_observation_ok = nas == 0`. Image 143 therefore cannot
distinguish healthy legacy-NAS service with a known non-`1` registration value
from a failed terminal query, even though those cases have different bearing
on whether the IMS observation window is safe to enter.

Admission v16 closes that ambiguity by splitting health from informational
registration. Its common contract is exactly
`legacy_nas_health_contract=terminal-serving-qmi-success-single-known-state-v1`,
`legacy_nas_registration_role=informational-closed-boolean-v1`,
`legacy_nas_terminal_contract=closed-v1`, `legacy_nas_max_attempts=7`,
`legacy_nas_interval_ms=8000`, `legacy_nas_aux_queries_per_attempt=3`,
`legacy_nas_auto_register_max_requests=1`, and
`legacy_nas_split_qmi_wire_delta=0`. These fields bind the safety admission,
build identity, and noncredit image metadata. Health requires the terminal
serving-system query to receive QMI success and exactly one known parsed state;
the legacy registered/not-registered observation remains a closed boolean but
is informational and cannot gate the window. The split changes no request
bytes, service/message IDs, request order, attempt count, eight-second cadence,
the configured three-query auxiliary sequence after each transport-complete
serving attempt, or the one-request automatic-registration ceiling. The host
reduction remains
`first-required-substep-qmi-error-class-detail-closed-v3` with integer
`producer_wire_delta=1` and forbidden raw retention. The v16 verifier rejects
schemas v15 through v11; retained older capsules remain self-verifiable only
with their own embedded admission tools.

The fixed-window producer emits one closed terminal record in the exact form
`legacy_nas_terminal phase=<open|bind|serving> outcome=<closed-outcome>
attempts=<0..7> nas_serving_observation=<0|1>
nas_legacy_registration_one=<0|1>`. Success is only
`serving/success/1..7/0/<0|1>`; open failure is only
`open/lookup-failed/0/1/0`; bind failures are transport or response status at
attempt zero; and serving failures are transport, response status, missing,
duplicate, malformed, or invalid-enum at attempts one through seven. Because
`query_nas` runs exactly when `dms == 0`, an earliest prerequisite before
`uim-data-plane-dms` may have zero or one terminal record, the DMS prerequisite
itself requires none, and every later prerequisite requires exactly one. The
reducer snapshots the complete recognized prefix at that record and requires
an unchanged join at the first entry, invalid, or final-continuity boundary.
For a successful fixed window, `qmi_cellular_done` replaces the legacy `nas`
field with exact `nas_serving_observation=0` and the joined informational
boolean; non-fixed output retains the old record unchanged. A
`post-nas-health` failure retains only `post_nas_failure_phase`,
`post_nas_failure_outcome`, and `post_nas_attempts`; no QMI error, response
byte count, packet, PLMN, or raw line crosses the reducer. The fixed summary
and result-v7 retain the closed registration boolean as context without
granting it admission authority.

Image 144 remains sealed on Builder2, untransferred, and unrun. It is obsolete
as a comparator because its v15 common executable and identity retain the
contradictory gate. Do not run either old image again. Build a fresh v16
paired/quiet pair from one clean commit and unchanged signing state, admit and
audit both, run the paired image first, and release the new quiet arm only
after a complete interpretable paired result.

That v16 pair was built from clean commit
`a633dd2755c9020ab39a9e65270cc1222fb36a7c` (tree
`b24e0a694145a7a59598255a1e69cba38991085b`). Image 145 is the paired
control: boot SHA-256
`13925f00314c8787ba73980520c44053ca88d246bb94cba2c359c33398963a9a`,
identity `faa33acbe42b7efb03624c2a62eb003ce2f8f0dcc3ddb89f5b0fa620876e1dd4`,
QMI binary `c4335b2d30b25699a076b0398f0e7c4ff2a16e59e59de1870edc5aeb8a8f19ec`,
and canonical v16 admission
`118da4eee854571942c17da1fdafb99287e68f7d6c23bdb9528049c2064fa21c`.
Image 146 is its quiet comparator: boot SHA-256
`f062a229dca377613a8066a9bbb96610612834db813991610347f4165834c5ba`,
identity `0ebf0fe050a8393f01205f08a7df223e1e5499042a456a95b5cf41cfd1dbe551`,
QMI binary `535cc0c8fb6aa5162d7d2c7cd096b85e77f7b71af9a60b1342d93fbecce2b2d6`,
and canonical admission
`fe1f1a75c4baff0e8af40142d6976cf03de5058986365fe30620fd7f9dc34678`.
Independent audits closed each root through its manifest, actual newc, unique
embedded gzip, kernel Image, boot-v4 container, AVB hash footer, signing
inputs, build identity, integration manifest, and all twelve admission roles.
The normalized root delta was exactly the strategy-selected QMI executable,
the label-bearing init, and derived noncredit JSON. Both capsules passed their
source and embedded verifiers plus rooted runner verification before transfer.

The sole Image 145 run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-145-paired-imsa-16x3s/runs/20260819T155121Z.nclear-ims.901UVb`.
Its closed reducer record is
`code=ims_wds_continuity_invalid phase=final-observation attempt=6
boundary=slot-post-subslots status=disconnected reconfiguration=0
wrong_family=0 recovered=0 current_connected=0 malformed=0 drain=0
cause_shape=both basic_end=other verbose_type=cm verbose_end=other
bearer_age_5s_bucket=24plus dfs_policy_success_steps=5 imsa_pre_samples=60
imsa_pre_registration_max=0 imsa_registration_samples=7
imsa_registration_max=0 imsa_voice_samples=7
imsa_voice_available_wwan_samples=0 imsa_query_failures=0
dfs_socket_query_batches=0 final_age_3s_bucket=6
strategy=paired-imsa-16x3s slots_completed=6 wds_drains=13
imsa_registration_requests=7 imsa_voice_requests=7
final_window_status=2`. The failure, launch, reducer-status, empty summary,
fastboot, and `LATEST_FAILURE` SHA-256 values are respectively
`bbfe1cb31e20740968f01889115c38667eaba59a1dab7ddc91405eaca8876f16`,
`1b1b0e917659259a98040835d55beb363b68dc110245a35cc4ba27b7d38c455f`,
`1d89544fa7f38e7c3b611dbea146802292c5e9e3216509e9e9297ff84fae2713`,
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`,
`a08a87dd6e6f3ae696f05400ed3824146a27bdcb20fa78cae5f75d91da817272`,
and `72fad2dc8a608205e84372672e436c8d0e1933ba0400e117d93a024fac8a54fc`.
The reducer proves six complete slots, seven successful registration/voice
pairs, and thirteen credited WDS drains before the slot-six post-subslot drain
consumed the disconnected indication. This is a complete closed paired-control
outcome even though it is not a clean 48-second terminal completion, so it
authorized only the already-audited quiet comparator.

The sole Image 146 run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-146-quiet-wds-rx-16x3s/runs/20260819T160125Z.nclear-ims.8TDoE3`.
Its closed record matches the control in phase, attempt, boundary, strict
disconnect state, recovery/current bits, cause projection, both age buckets,
common prefix, six completed slots, thirteen WDS drains, and status `2`; it
differs in the admitted strategy and in the exact zero final IMSA sample and
request counts. In particular it records
`strategy=quiet-wds-rx-16x3s slots_completed=6 wds_drains=13
imsa_registration_samples=0 imsa_voice_samples=0
imsa_registration_requests=0 imsa_voice_requests=0
final_age_3s_bucket=6 final_window_status=2`.
The failure, launch, reducer-status, empty summary, fastboot, and
`LATEST_FAILURE` SHA-256 values are respectively
`44381edeaca5603d42dbfd8128d769f81247b82e8aecccefd9fcb724a46aee21`,
`c7e3321c82c642622d0cb29667b698492494127f4068c382b9458c3daea913eb`,
`81b975ed0adc41f358f44a0b214d24472cc5f3c84eb82ee01a7f1c4950fe6c89`,
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`,
`db6855e2ba7189116129ba5d745241e3a4354b4bd14d0cede11279d63e1cf8a7`,
and `2e699d1453e3e17d61c4383f1678ec044a741cb530f4d971fc8616c703159fdb`.
Both failure receipts bind the exact runner/reducer/admission/image/identity,
classify ACM status `13` only as an auxiliary failure after closed reducer
evidence, retain an empty privacy summary, and prove restoration to stock
kernel SHA-256
`145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab`;
serial-pinned postflight checks independently observed that stock kernel and a
completed stock boot after each run.

The matched result selects the negative branch of this discriminator: the
final paired IMSA registration-plus-voice polling package was not necessary
for a retained-owner disconnect within the fixed window. It does not prove
the requests had no effect, that the modem emitted both indications at an
identical instant, or that their unretained numeric causes or actors matched.
Bucket `6` records first host consumption in `[18 s, 21 s)` from each private
window origin, not modem emission time; `both/basic-other/cm-other` is a lossy
well-formed projection, not a cause identity; and the three-second recovery
result is not indefinite persistence. Both arms still share sixty pre-window
IMSA registration queries and the entire admitted bootstrap. A
registration-only final arm is not justified because quiet did not survive.
If causal diagnosis continues, the next independently admitted experiment
must target a still-common operation, beginning with a cadence- and
receive-equivalent removal of the sixty pre-window IMSA request package before
the already-quiet final window. No blind retry or ad hoc device run follows
from this pair, and neither run grants IMS registration, call, or rung credit.

### v17 pre-window IMSA package discriminator

The next discriminator is a new matched v17 pair, not another v16 final-arm
variant. Its only selectable axis is `pre_strategy`: the control uses
`query-imsa-registration-60x1s` and the treatment-removal arm uses
`quiet-imsa-rx-60x1s`. Both arms retain the sole post-DFS IMS-owner Settings
read/link, the common eight-second post-pre delay, general WDS observation,
informational closed legacy-NAS sequence, and the same final
`quiet-wds-rx-16x3s` safety window. There is no selectable final strategy and
no dial-capable target. The causal target is the sixty empty-payload IMSA
registration-query package, projected as the whole request, response, and
endpoint-pump package rather than as outbound bytes alone.

The pre window is one absolute monotonic schedule: sixty 1,000 ms slots from
`t0`, a 900 ms request deadline, at most 100 ms lateness, and a 60,000 ms
cutoff. An IMSA RX drain immediately precedes entry and each slot-end cutoff,
for exactly 61 checkpoints. Entry has its own 64-indication cap; each slot
shares one cumulative 64-indication cap across both continuous pumps and its
endpoint drain. Exhaustion or any unexpected,
late, missing, malformed, duplicate, nonzero, wrong-status, wrong-message, or
wrong-transaction response invalid. In the query arm, transactions 3 through
62 must produce exactly sixty successful responses with one exact zero
registration TLV each and leave transaction 63. In the quiet arm no IMSA
request is sent, any response is invalid, and transaction 3 is unchanged.
The endpoint pump continues receiving after the query response until the
absolute slot boundary, so the arms preserve RX cadence rather than turning a
fast response into an early sleep.

Exactly two RX-only IMS-WDS drains bracket that interval: one clean entry
drain immediately before `t0` and one cutoff drain at `t0 + 60,000 ms`. There
are no per-slot WDS drains. Each drain has a 64-message iteration cap whose
exhaustion is invalid; the WDS request and transaction deltas must both remain
zero. The entry drain is necessary because a DISCONNECTED indication buffered
before treatment could otherwise first be consumed at cutoff and be falsely
attributed to the pre-window arm. It also changes the v16 schedule, which had
only the single post-loop WDS observation, so only the fresh v17 query and
quiet arms may be compared causally. WDS timing is host-boundary-only: a
cutoff observation does not identify modem emission time.

Both arms skip and forbid the historical reverse-filter prepare/query owner.
After a valid cutoff they wait to the common absolute deadline at
`t0 + 68,000 ms`, then retain the inherited general-WDS and closed legacy-NAS
sequence. The final safety observation is always sixteen absolute 3,000 ms
slots, 33 receive-only WDS drains, zero IMSA registration or voice requests,
zero IMSA and WDS transaction deltas, readiness `not-observed`, terminal IMSA
status 4, and no target credit. `legacy_nas_attempts` remains a required closed
output in the range one through seven.

Pre-window status is a closed reachability contract: 0 means complete, 1 an
infrastructure invalidity, 2 a semantic WDS-continuity invalidity,
and 3 not attempted because an earlier common-prefix prerequisite failed. A
status-3 path emits no `imsa_pre_window` marker, preserves the v16 general-WDS
and legacy-NAS tail, and reaches neither a pre-window request/drain nor a
final-window drain or transaction. Its pure first-prerequisite final-invalid
record may report the actual prefix-reachable IMSA and IMS-WDS transactions,
and its later exact `qmi_call_done` may carry status 3. Once PRE entry is
attempted, an invalid status 1 or 2 record is terminal and suppresses the
common-tail and final-window wire and markers. Cleanup may still emit exact
`qmi_cellular_done` and `qmi_call_done` records carrying status 1 or 2, but
they cannot supersede the already-authoritative PRE-invalid record. A
successful result therefore requires status 0 and the full joined
producer/reducer cardinalities.

For the four entry/cutoff WDS drain or continuity failures only, the closed
PRE-invalid projection retains the joined WDS phenotype: status class,
reconfiguration/wrong-family/recovery/current/malformed/drain bits, closed
basic and verbose cause classes, and the five-second bearer-age bucket. The
suffix is mandatory for those four checks and forbidden for every other PRE
failure. Its shape and state must be producer-reachable: a drain failure has a
drain bit without a semantic bearer failure, while a continuity failure has a
non-CONNECTED or malformed/reconfigured/wrong-family semantic state. It
contains no numeric modem cause, raw packet, identifier, address, timestamp,
or final-window age. Thus an invalid arm preserves the bounded cutoff
phenotype needed to diagnose the confound without becoming causal pair
evidence. A `connected` PRE projection must have `current_connected=1` and
`recovered=0`: recovery is set only after a retained non-CONNECTED transition,
and such a trace keeps that transition class rather than returning the closed
status to `connected`.

The retained-owner `first_connected_ms` origin is immutable and precedes the
PRE entry drain. Consequently, a non-CONNECTED continuity projection at the
entry drain may use any non-absent five-second bearer-age bucket, but the PRE
cutoff at `t0 + 60,000 ms` must use bucket 12 or later. A completed PRE and
post-delay place final observation no earlier than `t0 + 68,000 ms`: final
entry therefore requires bucket 13 or later, slot-start `s` requires at least
`floor((68 + 3s) / 5)`, slot-post-subslots `s` at least
`floor((70 + 3s) / 5)`, and window-end at least 23. `24plus` satisfies every
lower bound. Connected semantic failures continue to require an absent bearer
age. These are elapsed-schedule reachability checks, not modem event times.

The shared final prerequisite contract exposes only the truthful boolean
`pre_window_complete`; failure is `pre-window-incomplete`. It checks the
arm-selected IMSA transaction with `entry_imsa_transaction_exact`, whose
failure is `entry-imsa-transaction-mismatch` (63 for query, 3 for quiet).
The old query-specific registration booleans, `pre_samples=60`,
`imsa_pre_registration_max=0`, and `entry-imsa-transaction-not-63` are not
part of external v17 producer or reduced continuity grammar; the joined PRE
terminal and counters carry that evidence instead.
The public summary likewise omits the stale v16-derived
`imsa_pre_gate_success` and `dfs_socket_path_success` scalars. Explicit PRE
status, terminal/cardinality counters, and the admitted reverse-filter skip
facts are the v17 evidence.

A completed PRE is also a closed dataflow proof, not an independent suffix
that may be joined to every prerequisite token. Status 0 proves the DPM/WDA/
IPA and DMS inputs, both DSD bootstrap/rebind inputs, the IMS control/WDS/QoS/
link/policy/filter/DFS chain, the sole post-DFS Settings/link result, both
literal reverse-filter skips, both live entry descriptors, the clean retained
observer, and exact arm-selected IMSA plus transaction-8 IMS-WDS state. The
reducer and both runner validators reject a status-0 record that claims any of
those as its first failure, claims `internal-contract` or
`pre-window-incomplete`, or changes the completed arm's IMSA transaction.
Independent earlier checks—such as syshealth, IMSA bootstrap, recovered UIM
state, provisioning, or IMSS rebind—may still be the first final prerequisite
failure even when PRE completed, because they are not inputs to PRE entry.
Conversely, status 3 admits only producer-reachable pre-entry prerequisite
checks; QoS cannot be first because `run_wds_ims` necessarily reports the
earlier IMS-WDS failure. Any status-0 runtime final failure after NAS health,
including `failed_check=none`, must join one through seven closed legacy-NAS
attempts.

For status 3, a first failure after `bootstrap-init-imsa` proves that the IMSA
bootstrap completed and therefore requires final IMSA transaction 3; a first
failure at or before that check may retain 0 through 3. IMS-WDS transaction
state is joined independently: the DSD/DPM/WDA/IPA/DMS causal blockers require
0, IMS-WDS itself permits 0 through 7, link/policy/filter/DFS failures require
7, post-DFS Settings/link permits 7 or 8, and unrelated earlier checks permit
0 through 8. The runner validates the same partitions as the reducer rather
than accepting a merely in-range suffix.

Build and inspect the fresh query control first. Release the quiet comparator
only after that control is complete and interpretable under this exact
two-drain contract. If both valid arms disconnect at a matched closed
boundary, the sixty-query request/response/pump package is not necessary for
that phenotype within the observation window. If the query control
disconnects and quiet survives, the package contributes within the window;
this still does not establish a keepalive, exact timer, actor, numeric cause,
or modem emission time. A surviving control, a timing/cardinality violation,
or any invalid arm leaves the pair inconclusive. This design authorizes no
build, transfer, boot, device access, retry, registration, call, or rung
credit; each external step requires separate explicit authorization.

The inherited common cause instrumentation remains `closed-v2-cm`. It preserves the v1
presence and coarse type classes, and conservatively classifies public CM
verbose reasons: PDP inactivity to `pdn-inactivity-timer`; ESM/PDP establish
or modify expiry to `protocol-timeout`; client end to `client-end`; normal
release to `regular-deactivation`; explicit PDP deactivation to
`explicit-deactivation`; RAT change or redirection/handoff to
`radio-mobility`; and every other value to `other`. These labels do not prove
which process or network actor caused a transition. A second closed age field
records only the first host-observed non-CONNECTED transition relative to the
private final-window origin, in three-second buckets `0` through `15` capped
at `16plus`; no raw value, identifier, address, or timestamp crosses the
privacy boundary.

Interpretation stays narrow and follows the v17 branch above. A matched valid
disconnect in both pre strategies shows that the sixty-query pre-window
package is not necessary for that closed phenotype within the combined
observation horizon. A query-control disconnect followed by quiet-arm
survival supports contribution by the whole request/response/pump package,
not a keepalive, exact timer, actor, or outbound-byte-only mechanism. A clean
query control, any timing/cardinality violation, or any invalid arm is
inconclusive. Both final windows are quiet, so this experiment cannot justify
a registration-only final arm; any later discriminator must target another
operation still common to both valid v17 arms.

While the exact native call remains in conversation, the device emits a
fresh per-leg audio challenge and accepts the matching controller response
before beginning its uninterrupted hold. After a run-bound callback command,
the incoming leg must match the admitted peer; a fresh hangup command is
accepted before native terminal observation begins. A second post-terminal
nonce binds the peer's ended-call observation to a durable, privacy-filtered
transcript whose digest is checked by both the native client and the final
capsule verifier. Modem state or an arbitrary host attestation alone cannot
earn call, audio, or peer-termination credit. This mechanism is implemented
but does not complete the rung until the N-PINK target is provisioned and an
end-to-end native run passes.

### v18 IMSA message identity and entry-drain classification

The first v17 query-control execution did not reach an interpretable final
disconnect. Its exact private run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-147-query-imsa-registration-60x1s/runs/20260819T192812Z.nclear-ims.XuOD1l`.
`LATEST_FAILURE` points to that run and has SHA-256
`113ba669317ddb4b8a855c6174e559685bec37ed569eed8053585af248a71e6f`;
`LATEST` is absent. The closed PRE record is status 1 at slot `-1`, boundary
`entry`, reason `imsa-drain`, and check `entry-imsa-drain`, with zero completed
slots, zero IMSA drain checkpoints, zero IMS-WDS drains, zero registration
requests/responses/present/nonzero, IMSA transaction 3, and IMS-WDS transaction
8. Its launch receipt is
`9ce81136ecf868fc3c3717cb526ed575150b31736d19e5dd1d42238948a9309c`,
failure receipt
`6c1112e573c6d539469784c923fa1ecf759ef5a0a2bdd70327c7bb8a1cbbad0a`,
reducer status
`e6d03716dac06a231e9d653d6bc89a0e0daa8343d675532ffdc17b60695de11b`,
empty summary
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`,
and fastboot receipt
`e6551170447fd7ea021478225c51441f33afb6eec26de2e0c55c7fb924e7c245`.

Image 147 binds boot
`9040497488449e9ce1a6d7174e374deccfe713543ec865ef3ecd90d1fbd2575a`,
admission
`2b333e77b21486a2a2753022969a2f83a88619a9614bc5462c14879b26dc8da8`,
QMI binary
`d59d676db630446b85d9b46b445968b98f3c01a3dc1174b8b65bc676fea1cf8d`,
build identity
`4a339e9997279bcea88c4f500ce8f3f0152e3daed608465164e07952ec1e7d4c`,
and integration inputs
`ec3e37faf95341fa80fd5bb37edebdaf9610c1f6365e8e6439fb1b2b7432d154`.
Its clean source snapshot was commit
`b1854973792ba5c0a6700f770ba1613e754db7e9`, tree
`a04de22d7c8424a79581f21642789bffb88a57bd`, with admitted QMI C source
SHA-256
`1b4b281fc7c0f1ad61e6a3a46cf7aabd9841424c128decc4ce95b0ec165e9739`
and project trace-patch SHA-256
`8b5e4e482aad682658ded666ee490bdd36137ad33ade0bfeff9a66bbbb00f6bf`.
Postflight proved restored stock kernel SHA-256
`145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab`.
This is a closed, restoration-safe infrastructure-invalid outcome, but it is
not a completed PRE window and not a final disconnect phenotype. In
particular, zero credited drain checkpoints does not prove that no datagram
was consumed before the drain returned its terminal result. The v17 projection
collapses all such entry failures, so it cannot identify the peer, packet
shape, message ID, or internal receive branch. It makes no causal statement
about the sixty-query package and does not release the comparator.

Source inspection found a deterministic identity mismatch in that path. The
v17 type-4 receive allowlist compared IMSA indication traffic with the query
message IDs `0x0020` and `0x0021`. The pinned official libqmi declaration,
`data/qmi-service-imsa.json` at commit
`b7913df8b49330956f0337dcc6255f63751fdda1` with SHA-256
`53788452b34f31372664973ccb83a65f475e700f79db827b6cf4d1cca4f7f485`,
declares those as the registration and service-status queries, `0x0022` as
indication registration, and `0x0023`/`0x0024` as the corresponding
indications. V18 therefore changes the RX indication allowlist to `0x0023`
and `0x0024`. It does not change any QMI transmission bytes or transmission
schedule, but it does change producer behavior, so the exact admitted facts
are:

- `producer_behavior_delta_from_v17=1`
- `qmi_tx_wire_delta_from_v17=0`
- `qmi_tx_schedule_delta_from_v17=0`
- `imsa_rx_indication_contract=registration-0x0023-service-0x0024-v1`
- `imsa_rx_allowlist_delta_from_v17=query-ids-0x0020-0x0021-to-indication-ids-0x0023-0x0024-v1`
- `imsa_rx_payload_retention=none`
- `imsa_rx_unknown_invalid=1`
- `imsa_rx_entry_failure_projection=closed-class-count-v1`

The last fact adds diagnosis without widening retention. Only an exact
`entry-imsa-drain` PRE failure carries the mandatory ordered suffix
`entry_imsa_drain_failure_class=<class> entry_imsa_indications_consumed=<count>`.
The closed class is exactly one of
`receive-stopped`, `receive-transport`, `peer-mismatch`, `packet-oversize`,
`wire-invalid`, `unexpected-indication`, `indication-cap`,
`unexpected-bootstrap-bind-response`,
`unexpected-bootstrap-indications-response`, `unexpected-other-response`, or
`unexpected-packet-type`. Count is canonical decimal 0 through 64, and class
`indication-cap` holds if and only if count is 64. Entry arguments are
prevalidated, so an argument defect remains the existing bare
`internal-contract` failure rather than an exposed entry-drain class. The
class/count suffix is forbidden on every other failure. It retains neither
payload bytes nor peer identity, address, transaction content, timestamp, or
unknown message ID; an unknown or structurally invalid packet remains an
invalid arm.

V18 retains the v17 experiment name, query/quiet strategies, absolute PRE and
final schedules, launch-v5, failure-v5, and result-v8 public schemas. Its
admission schema is v18 and is intentionally incompatible with v17: old,
mixed, or partially upgraded capsules and records reject rather than being
reinterpreted. The exact old Image 148 quiet capsule remains historical and
held: boot
`18a40800adb703bc0b7d1e9ad223579cc5b586eea58de3a62546aa7cad0909ef`,
admission
`b9edb353f3562333a47758140fea9a02f29873fbf8940e77dbe150deb572f5ee`,
QMI binary
`2b61b86f375fc6f48790181e4f9400dba75e04b291acbb5b805a432ccc638b88`,
build identity
`99e870684c36ad795097dd0685767d68b52146776029f161f01004b779e92e19`,
and integration inputs
`1a7c5ac688f710d9b1e0818ea569f7dfe5452e45761f191f0f41b15bd68470b0`.
It was not run and cannot be paired with a repaired v18 control. A fresh v18
query control must still run first; only a complete and interpretable result
under the v18 contract can release a freshly matched v18 quiet comparator.
Another entry failure remains infrastructure-invalid regardless of how precisely its closed
class is diagnosed, and grants no causal, registration, call, or rung credit.

The repaired v18 pair was built from clean commit
`a9a26270d642086c777c5d52219acdc8c07af231` (tree
`4fe8b3b4a257f2c9e57e8830599d7d19c4b42ddb`). Image 149 was the query
control: boot SHA-256
`8b46c8bb13b18a07e8326138ca54dc9ec0e5e60459d23571d23f3101a3058329`,
identity `c59183a9dabe9a69a7ca85dfd50ff300169c9bed4db26c7eadac029542ec210b`,
QMI binary `df25a08002a7b8dd31e692252ccbe3c85fc31278d236830503bb9b30f8fe1ded`,
and canonical admission
`7d6cbbfa404066561996f7782e45b58da611722d8d166c9d9e95d621de60650a`.
Image 150 was the fresh quiet comparator: boot SHA-256
`68d1c81f71da5986824b673cfcf4db843dfc4cfe56a69843d5523bc12ae766e9`,
identity `df518cb99c73b1fcf56a795263235eba171ce0fecb766919fc436c1fcaea9ba1`,
QMI binary `a3603fa59379b7c295bb071391a1ec0814daa23a6ef13205342a424eb15d6cea`,
and canonical admission
`ed54c57794dc7976afd74e460561b4389cb71043101c1f401a30db5fbfd4209f`.
Independent audits closed both roots, archives, kernels, boot containers, AVB
footers, signing state, twelve admission roles, pair normalization, and the
compile-time no-dial boundary before either run.

Image 149's sole v18 run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-149-query-imsa-registration-60x1s/runs/20260819T204853Z.nclear-ims.olzdAn`.
It completed the query PRE exactly: sixty slots, 61 IMSA drain checkpoints,
two RX-only IMS-WDS drains, sixty successful responses with sixty present
zero registration values, IMSA transaction 63, and the common post-delay.
After seven healthy legacy-NAS attempts, its quiet final window consumed a
persistent, well-formed DISCONNECTED observation at slot 8's post-subslot
boundary, with eight completed slots, seventeen credited WDS drains, final-age
bucket `8`, `both/basic-other/cm-other`, and all reconfiguration,
wrong-family, malformed, recovery, current-connected, and drain-error bits
zero. The failure, launch, reducer-status, empty summary, fastboot, and
`LATEST_FAILURE` hashes are respectively
`b67e9441168f0b22abc9d7757d62612a056e8ae0d6330c90f97adef8587a7a23`,
`d170f04f49d7711351b726942a1dacaa44fdd8ab96b82ea200fae9e892136c92`,
`d4926b8fd44262a32ce85707ef768cfd8d6d59e6506f2c98c00143391c5182f6`,
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`,
`7369170ee9fa6ff1d2e23f3e7af479689b1685a84efca901a673c95cda4f957a`,
and `a717b26b625e3744110de96421d7f9cee93256553ef676b8e74cffc29e667ea7`.

Image 150's sole run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-150-quiet-imsa-rx-60x1s/runs/20260819T210619Z.nclear-ims.gxYGNN`.
It completed the quiet PRE exactly with zero IMSA requests/responses, IMSA
transaction 3, the same 61/two receive checkpoints, the common post-delay,
and seven healthy legacy-NAS attempts. Its final window consumed the same
coarse persistent DISCONNECTED shape at slot 6's post-subslot boundary, with
six completed slots, thirteen credited WDS drains, and final-age bucket `6`.
The failure, launch, reducer-status, empty summary, fastboot, and pointer
SHA-256 values are respectively
`ed777252aef7c78afabbee51d397774aad521a9466a16003ded1a90f61ac0ce3`,
`8c3bfbbfeee9325183fe704d3678b0b9356658eb9b6df33cad0a19ed5a3a266a`,
`a601d99d7b9686e05a0e0a8abed8c2927a9f251468d0fbe8efb5db8a4b0c9512`,
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`,
`8f14745e1f1fb9c0cf5c2ec59d2cb288b7b1ac30a535c7dc579802b7047bf071`,
and `5f38341eb506c5d3001b2a6597a88e7da7394bce09ad0c48c07ed5f59ea76ed7`.
Both runs durably proved restoration to the exact stock kernel; independent
postflight re-read the no-final-LF `/proc/version` digest and a completed stock
boot.

Both arms are valid, but the frozen v18 causal result is inconclusive. The
quiet arm did not survive, and the two outcomes differ by two scheduled slots
and six seconds, so they do not meet v18's matched-boundary negative branch.
The quiet run does show descriptively that the sixty-query package was not
required for the post-hoc endpoint “some coarse persistent disconnect occurs
within the final horizon,” but that endpoint was not the predeclared v18
causal result. The pair cannot establish a protective delay, identical modem
event, cause, actor, or emission time. It grants no registration, call, audio,
or rung credit, and neither v18 image may be retried as a substitute for a new
question.

### v19 NAS automatic-registration package discriminator

The next bounded N-CLEAR discriminator isolates the sole state-mutating
operation in the late legacy-NAS loop: NAS `0x0022` Initiate Network Register
with automatic-selection TLV bytes `01 01 00 01`. That operation is triggered
by a generation-specific legacy enum which is explicitly informational for
the IMS experiment, and it is absent from the retained stock-shaped pre-DMS
NAS bootstrap. The experiment is
`ims-owner-quiet-pre-nas-auto-register-once-63s-tail-quiet-final-read-only`.
Both fresh arms use the repaired v18 `quiet-imsa-rx-60x1s` PRE, its exact
post-delay, general WDS, sole post-DFS IMS-owner schedule, corrected IMSA
`0x0023`/`0x0024` receive contract, and the same final
`quiet-wds-rx-16x3s` observation. The sole selector is
`send-nas-auto-register-once` versus `omit-nas-auto-register`.

The common late NAS owner binds secondary subscription as transaction 1,
then requires one successful, structurally valid serving-system observation
at transaction 2 with one known public registration state other than `1`,
followed by successful system-info, signal-info, and RF-band observations at
transactions 3 through 5. A clean receive-only IMS-WDS drain and a clean IMSA
drain occur immediately before the private monotonic origin. A pre-existing
transition or malformed/overflowing queue is pre-treatment invalidity, not an
arm outcome.

The first absolute nine-second slot owns the treatment. During its first
900 ms, the send arm transmits exactly transaction 6 with the four admitted
TLV bytes and requires one matching QMI-success response. The omit arm
prevalidates transaction 6, advances the local cursor to 7 without a send,
records one reserved transaction, and rejects any type-2 response. Both arms
run the same bounded NAS endpoint pump through 900 ms, perform the same
boundary drain by 1,000 ms, then remain idle until the absolute 9,000 ms slot
boundary. A transaction reservation is host bookkeeping only: the modem sees
no transaction-6 datagram in the omit arm. Admission and reduction bind sent,
response, and reserved counts separately; a shared final cursor may never be
used to imply equal wire cardinality. The treatment is the whole
request/response/receive package, not outbound bytes alone.

Six more absolute nine-second slots begin at origin offsets 9,000 through
54,000 ms. In each, both arms send the same four requests with the same wire
transactions: serving system followed by `0x004d`, `0x004f`, and `0x0031`.
All four matching responses must complete within one shared 900-ms request
window; the producer then pumps and drains the NAS endpoint through 1,000 ms
and leaves it unread for the remaining eight seconds. Registration state is
validated against the known public enum and retained only as a closed
legacy-state-one boolean; it never gates continuation. The producer continues
all six slots even if that boolean becomes one. Successful arms therefore
send transactions 7 through 30 byte-for-byte identically and reach cursor 31.
At the absolute 63,000-ms cutoff both arms perform the same bounded NAS drain,
close the extra legacy owner, and enter the inherited final observation
without another QMI request or an unbounded timing gap.

IMS-WDS and IMSA remain unread between the clean treatment-entry drain and
the final entry. The inherited final entry drain therefore closes the entire
63-second action/tail interval before setting the 48-second final origin; a
queued semantic transition is a valid arm endpoint, while drain, clock,
framing, cap, or schedule failure is infrastructure-invalid. A completed arm
retains exact common transactions 31/8/3 at that boundary, followed by the
unchanged 16-slot, 33-WDS-drain, zero-final-IMSA-request schedule.

The primary endpoint is deliberately broader and predeclared: a well-formed
strict `disconnected` IMS-WDS transition, with no reconfiguration,
wrong-family, malformed, drain-error, recovered, or current-connected bit,
observed anywhere from treatment entry through final cutoff. Exact boundary,
host-consumption age, bearer-age bucket, and the closed cause projection remain
secondary descriptive fields. They do not need to match for the binary
necessity result, and they never prove identical modem cause or emission time.
Every other semantic status shape is interpretable but outside this primary
endpoint; infrastructure invalidity remains inconclusive.

If the 111-second continuity endpoint completes without a transition, the
producer seals that outcome before a strictly post-outcome readiness tail. It
then performs exactly one IMSA registration query and one IMSA service query
in two absolute one-second slots, ending at IMSA transaction 5. Only response
integrity plus the closed booleans `registration_ready` and
`voice_ready_wwan` cross reduction. These requests cannot change the already
sealed continuity endpoint and remain discovery-only: they are neither call
admission nor rung credit.

Both v19 capsules are built and sealed before the first run. Any valid,
restoration-proved control outcome releases the already-audited omit arm;
status-1 infrastructure failure, pre-treatment semantic loss, common-prefix
mismatch, malformed post-outcome readiness evidence, receipt/admission
failure, or unproved restoration does not. Pair interpretation is symmetric:

- send-arm target disconnect plus omit-arm survival supports contribution by
  the whole automatic-registration package to that broad loss endpoint;
- send-arm survival plus omit-arm target disconnect supports a protective
  contribution by the package within this schedule;
- target disconnect in both arms shows the package was not necessary for a
  strict persistent disconnect somewhere in the fixed horizon, regardless of
  timing differences;
- survival in both arms is continuity-neutral within the horizon and permits
  only the predeclared comparison of the post-outcome readiness booleans;
- a non-target semantic outcome, invalid arm, or unclosed pair is
  inconclusive.

V19 advances the canonical admission, launch, failure, result, and host
reduction contracts and rejects v18 or mixed records. Admission binds the
absolute 9,000/900/1,000/63,000/111,000-ms schedule, transaction-6
send/reserve split, common transactions 7 through 30, NAS receive caps,
pre-treatment drains, owner-close point, fixed quiet final schedule,
post-outcome-only readiness tail, forbidden raw retention, and unchanged
no-dial/target-none barriers. Native tests must prove the sole wire delta,
full-datagram send accounting, six common request groups, absolute deadlines,
all queue caps, and zero final-window transmission. Reducer, runner, and
admission tests must exhaust ordered progress, sent/reserved cardinality,
every continuity boundary, broad endpoint classification, readiness ordering,
mixed-schema rejection, private sealing, durable receipts, and exact stock
restoration. This design itself authorizes no build, transfer, boot, retry,
call, or rung credit.

#### Image 151 infrastructure-invalid result and v20 host repair

Image 151's sole send-arm run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-151-send-nas-auto-register-once/runs/20260819T231441Z.nclear-ims.CjRCuU`.
It used admission SHA-256
`86c32476b358ebb863ad1eeee07d3103a23929c0bfe53d4f00f5b5c41fc485f3`,
boot SHA-256
`f56b9371008954f66825b105181c72723a5f401f5dbff1a4013f22880df2e991`,
reducer SHA-256
`1e84d572f8336b4cbfc646f192699198e264f2bc10140db6f870f6c018b52dfa`,
and runner SHA-256
`4b99881c7e356c80fc7f1a200edc9695cfc76994c2cf9f76f14a35023f51f725`.
The primary reducer exited 1 with the fieldless closed error
`nas_auto_register_continuity_order`; the public summary was empty. The
failure and launch receipts were durable and the runner restored and proved
the exact stock kernel. Restoration closes device safety only. This is a
status-1 infrastructure-invalid run, not a valid send-arm outcome, and it
earns no causal, readiness, registration, call, audio, or rung credit.

The cause is deterministic and host-side. The admitted v19 `/expose-rc`
source has SHA-256
`2eb8999bd2883e2dd348f97bf6261490ad95f27bc6707be359b4faf5de8ddcd8`,
is 5,606 bytes, ends in LF, and contains exactly 81 LF-terminated physical
lines. The stage-0 recipe counter therefore correctly emitted the public
terminal marker `lines=81 failures=0`. The v19 adapter admitted the rest of
that completed stream but passed this marker unchanged into the sealed v18
replay, whose historical contract requires `lines=80 failures=0`. The private
`payload_done_shape` failure was consequently projected as the public
fieldless `nas_auto_register_continuity_order`. This mismatch reproduces for
both strategies and every semantic terminal class, so Image 151 supplies no
evidence about the automatic-registration package.

The host-only repair advances admission to
`nclear-rung17b-ims-diagnostic-admission-v20` and public host reduction to
`first-required-substep-qmi-error-class-detail-closed-v5`. Admission, build
identity, embedded noncredit metadata, and the rooted runner bind the typed
facts `payload_done_public_physical_lines=81`,
`payload_done_private_v18_physical_lines=80`, and
`payload_done_normalization=public-v19-to-private-v18-v1`. The v19 adapter
must require the exact public 81-line marker once, after the joined completion
records, and normalize it to the historical private 80-line marker before
replay. Public 80, 82, missing, duplicate, failed, or misordered completion
markers remain closed failures. The v19 experiment, two NAS strategies,
producer schedule and marker grammar, 105-field successful reduction,
launch-v6, failure-v6, and result-v9 schemas do not change.

The sealed Image 152 omit arm, admission SHA-256
`0f0717eb34fd5a7bed94379b771d9362debbe1b14452d01a922cf03513af1172`
and boot SHA-256
`6bfde54b2a44996ea82a87b345f33b216f60952d3a50acc014f8129085d7c7bd`,
remains held and unrun. Neither v19/closed-v4 capsule can be promoted or
re-admitted under v20: both lack the new build-identity and noncredit facts.
A fresh, matched v20/closed-v5 send/omit pair must be built, audited, and
sealed. The fresh send arm runs first; only a valid, restoration-proved send
outcome under the existing v19 release table may release its already sealed
fresh omit mate. The Image 151 failure does not release Image 152, and this
repair note itself authorizes no build, transfer, boot, retry, call, or rung
credit.

#### Images 153 and 154 results and abandoned v21 host projection

Image 153's sole v20 send-arm run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-153-send-nas-auto-register-once/runs/20260820T001535Z.nclear-ims.lIGy6H`.
Its canonical admission SHA-256 is
`6aaf218a1feff31895987acb993c5d62f92fc9b389ab940d134aac04c5720b3b`
and its boot SHA-256 is
`240b1eac57d1efba429dbf173e1a55b0e3eabc1ef3df2945ee839096b552cbec`.
The closed result-v9 receipt is a valid `primary-disconnect-observed` send
outcome, with all 105 reduced fields present, the complete common schedule,
no call or credit, and exact-stock restoration proved. It validly released
the already audited v20 omit mate for one run. It remains descriptive
send-arm evidence only until a valid matched omit result exists.

Image 154's sole v20 omit-arm run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-154-omit-nas-auto-register/runs/20260820T002911Z.nclear-ims.ZfTVPt`.
Its canonical admission SHA-256 is
`b8f0a91a92a608ff80da1ff62e3cedefbb8cc50db2ae14158fbdc7b616b94ce2`
and its boot SHA-256 is
`f6eaa457fb3c3bdca903cb68df0a8e3e9018b2cbb148426362935f0f17313863`.
The primary reducer exited 1 with the fieldless closed error
`cellular_done_shape`; the public summary was empty, the auxiliary ACM exit
was 13, and the durable failure-v6 receipt proves exact-stock restoration.
That closes device safety, but not the experiment. Image 154 has no admitted
omit-arm semantic outcome. The Image 153/154 pair is therefore unclosed and
supports no causal, necessity, non-necessity, registration, readiness, call,
audio, or rung claim. Image 154 must not be retried under v20.

The admitted producer contains no send/omit terminal-format difference.
Instead, public v20 `cellular_done_shape` collapses several exact parsed
terminal failures together with true record-shape failure. In particular, a
source-reachable prerequisite stop can leave the NAS action, continuity, and
readiness states not attempted, force the post-general WDS result nonzero,
and still emit the unconditional cellular-done record. A malformed completed
record or a completed record whose NAS status, serving observation, or legacy
latch fails its join produces the same fieldless public code. Because raw
modem output was correctly not retained, the historical Image 154 receipt
cannot select among those cases and must never be reinterpreted.

The proposed v21/closed-v6 host-only repair was never frozen, built, sealed,
transferred, or run. Adversarial source replay showed that proving the new
detail from old terminal records required a second host implementation of the
producer's bootstrap state machine: generic cofailure priority, NAS/owner
ordering, intermediate owner credit, passive-connect and DFS precursors, and
teardown-time syshealth mutation all affected reachability. Candidate reducers
both laundered missing prefixes and rejected producer-reachable prefixes. V21
is therefore superseded, not an admissible capsule schema, and none of its
candidate bytes or inferences may reinterpret Image 154.

#### V22 producer terminal-failure projection and fresh pair

The closed repair advances canonical admission to
`nclear-rung17b-ims-diagnostic-admission-v22` and public host reduction to
`first-required-substep-qmi-error-class-detail-closed-v7`. It retains the v19
experiment, strategies, request axis and schedule, 105-field success output,
launch-v6, failure-v6, and result-v9 schemas. The public error partition also
remains 17 fieldless code-only families plus five mandatory structured
families. V21, v20, closed-v6, closed-v5, a missing fact, an extra fact, or a
mutated fact fails admission.

V22 moves the causal classification to the producer branch that owns it. The
exact producer marker starts with:

```text
nas_auto_register_cellular_done phase=invalid
```

After that prefix it emits the following 17 fields in this exact order:

An unparseable public `qmi_cellular_done` record remains the fieldless
code-only `cellular_done_shape`. Once that record parses exactly, the reducer
holds it for the immediately adjacent exact `qmi_call_done` record and emits
the mandatory structured `cellular_done_invalid` family for the first failed
gate. Its fields are exact and ordered:

```text
strategy failed_gate action_state action_slots_completed continuity_state
continuity_result readiness_slots_completed dms_success
imsa_pre_window_status post_general_wds_success nas_action_status
nas_continuity_status nas_readiness_status nas_serving_observation
nas_legacy_registration_one expected_nas_legacy_registration_one
cellular_fixed_failure
```

The marker family is `nas-auto-register-cellular-done-invalid-v1`; its field
order is `cellular-done-invalid-17-field-order-v1`; and its cardinality is
`exactly-one-on-projected-failure-otherwise-zero`. It is absent from every
successful run and from failures already represented by the separate PRE,
action, continuity, or readiness invalid families. It reports no raw modem
value, packet, QMI error, identifier, timestamp, subscriber field, or
counterpart field.

The only projected first gates are the source-reachable `dms`,
`pre-window`, `post-general-wds`, and `cellular-fixed`. A genuine action,
continuity, or readiness failure already emits its earlier structured family;
serving and legacy values are emitted from the same admitted progress state.
Consequently `action-status`, `continuity-status`, `readiness-status`,
`serving-observation`, and `legacy-join` are not members of this public
family. A stream that reaches cellular completion with one of those
contradictions, partial action progress, active-but-unterminated continuity,
or mismatched adjacent call statuses fails under the existing fieldless
shape/order partition.

The first three gates have one exact no-action tuple: action
`before-prefix/0/status3`, continuity `before-entry/absent/status4`, readiness
`slots0/status2`, serving observation 1, and observed/expected legacy latch
0/0. Their `(dms_success, imsa_pre_window_status,
post_general_wds_success)` triples are, respectively, `(0,3,0)`, `(1,3,0)`,
and `(1,0,0)`. The adjacent call record must repeat the three NAS statuses,
carry `imsa_status=2`, and retain its fixed no-call suffix. The
`cellular-fixed` gate instead requires completed action `cutoff/7/status0`,
successful DMS/PRE/general WDS, serving 0, an exact observed/expected Boolean
legacy join, and terminal continuity. Survival is
`continuity_status=0/readiness_slots=2/readiness_status=0`; target disconnect
is `2/0/2`; non-target is `3/0/2`. The adjacent call result must be the exact
corresponding 4, 5, or 6. Only a teardown-time `syshealth` failure can first
fail the otherwise completed cellular fixed tuple.

All integers are canonical and nonnegative; no sentinel or arbitrary status
is admitted. The first three no-action gates require
`cellular_fixed_failure=none`. Immediately after the action call is skipped,
the producer snapshots one of those gates: failed DMS is `dms`; otherwise an
incomplete PRE is `pre-window`; otherwise failed general WDS is
`post-general-wds`. It defers the sole report until every modem client and the
syshealth child have been torn down, then emits it immediately before
`qmi_cellular_done` and its paired `qmi_call_done`. The saved no-action gate
wins over any later syshealth result. Generic cofailures do not cross the
projection. Only when no no-action projection was saved may a completed
semantic terminal become `cellular-fixed`, with exactly
`cellular_fixed_failure=syshealth`, the sole fixed field that can first change
during teardown after that terminal.

The reducer must join exactly one marker to the exact terminal cellular and
call records and then emit the same mandatory structured
`cellular_done_invalid` receipt. It does not reconstruct or synthesize that
marker from the raw bootstrap prefix. The admission `host_reduction` object
and rooted runner bind
`cellular_done_invalid_projection=producer-marker-joined-closed-first-gate-no-raw-v1`.
An unparseable cellular-done record remains the fieldless code-only
`cellular_done_shape`; a missing, duplicate, misplaced, mismatched, or
impossible marker fails closed under the existing shape/order partition. A
bare `cellular_done_invalid`, a detailed `cellular_done_shape`, an unknown
enum, or a noncanonical integer cannot enter a durable failure receipt.

Producer safety, build identity, noncredit metadata, admission, and the rooted
runner bind these typed facts exactly:

```text
nas_action_terminal_failure_projection=closed-first-gate-no-raw-v1
nas_action_terminal_failure_causal_behavior_delta=0
nas_action_terminal_failure_report_line_delta=1
nas_action_terminal_failure_success_report_line_delta=0
nas_action_terminal_failure_qmi_wire_delta=0
nas_action_terminal_failure_marker_family=nas-auto-register-cellular-done-invalid-v1
nas_action_terminal_failure_field_order=cellular-done-invalid-17-field-order-v1
nas_action_terminal_failure_field_count=17
nas_action_terminal_failure_emission_cardinality=exactly-one-on-projected-failure-otherwise-zero
```

The causal-behavior fact is deliberately scoped. The producer emits the line
only after every modem client and the syshealth child have been torn down, so
it cannot delay teardown or change an owner lifetime. It can add only
post-teardown stdout, process-exit, and terminal-summary latency on an already
projected-invalid path; v22 therefore makes no absolute process-exit timing
claim. It adds no QMI request, response, receive pump, QRTR socket action,
sleep, transaction, call action, or success-path report line. The existing
send/omit wire delta remains only NAS transaction 6.

The changed producer grammar forbids reuse of the Image 153/154 boots, QMI
binaries, build identities, integration manifests, kernel manifests, or
builtin-initramfs manifests. A fresh matched v22 send/omit boot pair must be
built from one audited source commit with the exact arm selectors, then
canonically admitted, independently audited, and sealed. The send arm runs
first. Only a valid, restoration-proved v22 send result releases its already
sealed v22 omit mate under the existing result table; every infrastructure,
restoration, shape, order, marker-join, or admission failure holds omit. Only
two valid results from that exact v22 pair admit a causal comparison. The v20
runs remain historical; v21 candidate bytes are abandoned; neither may be
reduced, admitted, or paired across the contract boundary. This repair note
itself authorizes no build, seal, transfer, boot, retry, call, or rung credit.

#### Images 155 and 156 results and v23 NAS tail-query discriminator

Images 155 and 156 form the first valid matched v22 pair. Image 155's sole
`send-nas-auto-register-once` run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-155-send-nas-auto-register-once/runs/20260820T031225Z.nclear-ims.f4EFM4`.
Its admission, boot, runner, and reducer SHA-256 values are respectively
`3abc7101fe7a6b003f14d7521638e5c7f529a6d6d74608de53db9c3a7ce85ae8`,
`2a75ca5747cd05b0c2a16836ab32c53ccaac086b7e179c928526bcb6426bacb2`,
`18c78cdc76da4e2699d0aff54fedbd5bce66be36377d550d4985045cbf139bc0`,
and `5be218c8bf5471c8efd10584f9e4072caa709161ff9d5670f8b339b7af4746df`.
The result is a valid `primary-disconnect-observed`: transaction 6 was sent
once and answered once, all 24 common tail queries were sent and answered,
and the strict persistent disconnect was consumed after four completed final
slots and nine WDS drains. Its launch, summary, result, fastboot, and `LATEST`
hashes are `8397e093b018d97e24f7faa53af9471fa4e8087f4f7c05ba78a46bd1e10c4531`,
`3681b76b399562644ae3498ad23ab6155b5b45afee1e3d2a86fa95c02afd1876`,
`e103ff3fdbe5d460de17809159c7082a05e2992cf63bfe59aa112824ff21c497`,
`a72b23b230133f97682adcb625526b5d0c7db774aa5c4e641eaf0e2c611c8820`,
and `c37ea4d0020eda53508a1a2d065face02215d94f9a5ee4bffa676d3a1b0d0d10`.

Image 156's sole `omit-nas-auto-register` run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-156-omit-nas-auto-register/runs/20260820T032304Z.nclear-ims.gnl82W`.
Its admission and boot SHA-256 values are
`2cdce5a03b21a6077588a1452a8663194a8cef30be2490b3e99d5752b1efefb4`
and `3e111a0e14573c9ebb8a4dcb35a0cf3dead4f8798366933529e95d57f1131363`.
It is also a valid `primary-disconnect-observed`: transaction 6 was reserved
without a send or response, all 24 common tail queries were sent and answered,
and the same strict shape was consumed after three completed final slots and
seven WDS drains. Its launch, summary, result, fastboot, and `LATEST` hashes
are `08ed0ee2ab228cce43b12a9ff88ef5a0393d8448906933701e4f5c0b9c33da09`,
`fb535b9333b34c4599daa1002277800a6387d380250555062065a0a8f644deb7`,
`fe550fc5af9426ae1b321ace976650dd94c466d368f85faed1d8ed28868646c2`,
`f468a960bca8f9b8395381f5c0fff84a30c4acb9a28fadd3b5cc18709346aa60`,
and `43266cf08423e68ea9b95c1ece248ea5e45ca87da9291267d6a93223436306f4`.

Both runs completed the same quiet PRE, common prefix, seven-slot absolute
schedule, common 24-query tail, owner close, and no-dial final observer. Both
retained the strict `disconnected`, `both/basic-other/cm-other` shape with no
reconfiguration, wrong-family, recovery, malformed, drain, or current-
connected bit, and both durably proved exact-stock restoration. The only
admitted treatment difference was transaction 6: `1/1/0/30` versus
`0/0/1/29` for action requests, action responses, reservations, and total
requests. Therefore the whole automatic-registration request/response/receive
package was **not necessary** for a persistent strict disconnected IMS-WDS
endpoint somewhere in the fixed 111-second horizon under this schedule.
This does not prove identical modem events, cause, emission time, timing
equivalence, no contribution, sufficiency, protection, registration,
readiness, call or audio behavior, or rung credit. The two final progress
points differ and are descriptive only. Neither v22 image may be retried.

The next fresh discriminator removes the last large active NAS query package
common to both valid v22 arms while preserving its time, receive cadence, and
owner lifetime. Canonical admission advances to
`nclear-rung17b-ims-diagnostic-admission-v23`, public reduction to
`first-required-substep-qmi-error-class-detail-closed-v8`, launch and failure
receipts to v7, and successful results to v10. The experiment is
`ims-owner-quiet-pre-nas-omit-register-tail-query-63s-quiet-final-read-only`.
The sole strategy is `poll-nas-tail-24` versus `reserve-nas-tail-24`, selected
by builder CLI `--nas-tail-strategy`, identity variable
`RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY`, and exactly one of
`EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_POLL24` or
`EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24`, together with the common
`EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE`. The rooted runner binds
the same arm through `EXPECTED_NAS_TAIL_STRATEGY` and the admitted top-level
`nas_tail_strategy`. The v22 send/omit selector is not accepted. Transaction
6 is fixed to a validated local reservation in both arms and never reaches
the modem.

Both arms retain the v22 quiet 60-by-one-second PRE and eight-second post-delay,
general WDS, the extra secondary-subscription NAS owner, and the exact common
prefix: bind at transaction 1, one successful known non-1 serving observation
at transaction 2, then successful `0x004d`, `0x004f`, and `0x0031` responses at
transactions 3 through 5. Clean IMSA and IMS-WDS drains precede the shared
monotonic treatment origin. Seven absolute 9,000-ms slots retain the exact
900-ms request window, 1,000-ms receive cutoff, remaining idle interval,
64-indication cap, and two NAS drain checkpoints per slot. Slot zero reserves
transaction 6, sends and accepts no response, and advances to transaction 7.

For each tail group `k=1..6` at origin offsets 9,000 through 54,000 ms, the
poll arm sends the exact ordered tuple `[0x0024, 0x004d, 0x004f, 0x0031]` at
transactions 7 through 30 and requires all 24 matching QMI-success responses.
The reserve arm validates each would-be transaction/message tuple, advances
the local cursor once per tuple, sends no datagram, and rejects every type-2
response. It still executes the same bounded receive pumps, drains, and
deadlines, so unsolicited NAS indications remain equally observable. A shared
cursor is bookkeeping, never evidence of equal wire cardinality.

Progress is exact. After slot zero both arms have five requests, five
responses, one reservation, and cursor 7. After group `k`, poll has
`5+4k` requests and responses, one reservation, and cursor `7+4k`; reserve
has five requests and responses, `1+4k` reservations, and the same cursor.
At cutoff poll is `29/29/1/31` and reserve is `5/5/25/31`. Both complete seven
slots, 15 NAS drain checkpoints, one bounded cutoff drain, and exactly one
extra-owner close at +63 seconds. Poll may latch a late serving-state-one
Boolean; reserve must retain zero because it issued no late serving query.
That latch is informational and strategy-expected, not a required pair match.

After the common close, both arms enter the unchanged quiet 16-by-three-second
final observer: one entry closure of the unread action interval, 33 total
IMS-WDS drains, zero final QMI sends, and the same broad strict persistent-
disconnect endpoint from treatment origin through the 111-second cutoff.
Boundary, host-consumption age, bearer-age bucket, and cause projection remain
descriptive. Survival is sealed before the unchanged post-outcome readiness
tail. No readiness value, QMI success, or continuity result authorizes a dial
or earns registration, call, audio, or rung credit.

The successful reducer surface remains 105 ordered fields. At the existing
strategy and tail positions it uses `nas_tail_poll24_strategy`,
`nas_tail_reserve24_strategy`, `nas_tail_transactions_reserved`,
`nas_tail_groups`, `nas_tail_requests`, and `nas_tail_responses`; action
requests and responses are fixed zero. The producer's closed terminal-failure
marker and five structured error families remain mandatory. The four
NAS-tail-labelled families must equal the selected v23 tail strategy and exact
v23 progress; PRE remains fixed to `quiet-imsa-rx-60x1s`. V22/v21/v20,
closed-v7 and earlier, old strategies, mixed records, a response for any
reserved transaction, a reserve-arm legacy latch, noncanonical counts, or a
shared cursor used as a wire-equality claim must fail closed.

For minimum change and private-core compatibility, the raw producer record
families remain `nas_auto_register`, `nas_auto_register_continuity`,
`nas_auto_register_readiness`, and `nas_auto_register_cellular_done`; their
v23 strategy domains, count lattices, and schema identity change. The public
structured error names likewise remain stable. Renaming a family is not part
of this causal axis, and a v22 line cannot enter the v23 grammar merely because
the prefix text is shared.

Admission, build identity, noncredit metadata, and the rooted runner bind at
least these typed causal facts, with strategy-specific exact counts rather
than inferred totals:

The host-reduction field `producer_wire_delta` remains the integer `1`; it is
the established corrected-`0x0070` host-projection meaning, not the v23 NAS
pair delta. The request and response pair deltas live only in the safety
contract below.

```text
nas_tail_causal_target=strict-persistent-ims-wds-disconnect-within-111s-v1
nas_tail_projection=whole-24-query-request-response-pump-package-v1
nas_tail_fixed_transaction_6_reserved=1
nas_tail_pair_request_wire_delta=24
nas_tail_pair_response_wire_delta=24
nas_tail_cursor_delta=0
nas_tail_schedule_delta=0
nas_tail_receive_pump_delta=0
nas_tail_owner_lifetime_delta=0
nas_tail_final_qmi_wire_delta=0
nas_tail_raw_retention=none
```

The two capsules must be built, admitted, independently audited, and sealed
before either run. Poll is the control and runs first. Its release decision is
closed and is made only after stock restoration is proved:

| Poll result | Reserve mate | Interpretation |
| --- | --- | --- |
| valid target disconnect | release | continue the matched causal pair |
| valid survival | release | continue the matched causal pair |
| non-target semantic result | hold | inconclusive; stop |
| infrastructure, grammar, admission, sealing, or restoration failure | hold | invalid; stop |

If released, the reserve arm is run exactly once. The completed-pair
interpretation is likewise fixed:

| Poll | Reserve | Interpretation |
| --- | --- | --- |
| target disconnect | survival | the whole 24-query request/response/pump package contributed within this schedule |
| survival | target disconnect | the package was protective within this schedule |
| target disconnect | target disconnect | the package was not necessary within this horizon |
| survival | survival | neutral within this horizon |
| either arm non-target or invalid | any | inconclusive; no causal pairing |

A pre-treatment loss, malformed or unclosed record, mixed arm, admission
mismatch, or unproved restoration is invalid. No row authorizes a retry.

The valid v18 and v22 results cluster at roughly the same absolute connected
age despite different late schedules and owner-close times. That weakens the
owner-close hypothesis and makes a late IMS data-plane-liveness pulse the
next mechanism-led discriminator if the 24-query tail is also non-necessary.
The built kernel already emits its ordinary IPv6 Router Solicitation train
when `rmnet_data1` is raised, so that future question must be framed honestly
as one additional late, stock-shaped liveness package rather than first IMS
traffic. V23 itself emits no new data-plane packet and authorizes no build,
transfer, boot, call, or rung credit.

#### Images 157 and 158 outcomes and v24 ACM returned-transport repair

Image 157's sole `poll-nas-tail-24` run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-157-poll-nas-tail-24/runs/20260820T055234Z.nclear-ims.ETwddm`.
Its admitted boot and admission SHA-256 values are
`c7aa9ce0fc25f935904d0417962865e61e493999fa0a132a784bfb62abbbbdd9`
and `f895e5dcf3a5e6abe0bb54f786dd788a6c050b10c2f1d7ce92989cdac784717d`.
It is a valid `primary-disconnect-observed`: the tail sent and accepted all
24 query responses, total NAS traffic was 29 requests and 29 responses,
transaction 6 was the one local reservation, the common action completed
seven slots and 15 drains, the owner closed once, the cursor reached 31, and
the strict `disconnected`, `both/basic-other/cm-other`, `24plus` endpoint was
sealed after three completed final slots and seven final WDS drains. Its
summary, result, fastboot, launch, and `LATEST` hashes are
`31912805a0f456e810987f14d341d9b11d96b9062f4841ff0f18a3c73868cc5b`,
`e2cc5302ae4e4d3601ddeef9fa254caea3266f9be097144724d58001baf35509`,
`1682ea42e25322cab04f44b9de80ad5259249c9d3e6fefb62ba7bf237bb1c6a5`,
`2788e62e888af921f257a4bed7d4edcb433d51b5a7c369f35dee0f748f3bcfbb`,
and `5ce7facc29cd7e1a56f8c81cc0a824e8d7bc7352bd98ce7a6552cb2554d28213`.
Exact-stock restoration was durably proved.

Image 158's sole `reserve-nas-tail-24` run is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-158-reserve-nas-tail-24/runs/20260820T061848Z.nclear-ims.xhJp7w`.
Its admitted boot and admission SHA-256 values are
`e2e07068529b335aa89a3ee9b685f3911327e6312a29cf8f855fbb82b34fa3`
and `adca22441ea51d5e70644c59bce9d8bac2c0a54fcd4063f84f5e1b07c6f3ae99`.
The durable failure receipt is
`b0d9b78da4b7676874cae60c8116b20efd3e70073e70cd905491eb029127f515`:
primary and final status are 1, `acm_exit_status=1`, reducer exit is 0,
reducer status is empty, child outcome is `acm-failed`, and stock state is
`restored-and-proved`. The retained 105-field summary has SHA-256
`48e60ad62dbcf9ea5443a7fe17ffa0ba1d95195dddb5063d9adf1ec3448516e8`
and is structurally a complete reserve-arm target-disconnect projection, but
it is not a result: the ACM child failure is primary and cannot be displaced
by a later or more interesting summary. That latent projection reached the
same strict shape after three final slots and six final WDS drains. Image 158
is invalid infrastructure evidence, not a reserve semantic outcome. It must
not be reinterpreted or retried, and it cannot pair causally with Image 157.
The only permitted v23 claim is the valid Image 157 poll-arm result by itself.

Static runner reconstruction identifies a host-only completion mismatch. Once
the exact Stage0 descriptor and exactly one matching `ttyACM` generation had
been observed, reader status 0 or 1 sent `capture_acm` back through a
re-enumeration loop that accepted only the pinned fastboot identity. Its parent
transport loop already accepted either pinned fastboot or the full exact-stock
identity. A clean tty EOF followed by a direct exact-stock return could
therefore leave the privacy reducer with a complete summary while the capture
child continued until its deadline and failed. Reader status 124 separately
returned child-local `done`. This is consistent with the Image 158 timing and
receipt, but does not retroactively turn that run into a success.

Admission v24 repairs only that host boundary. One shared
`returned_transport_matches` predicate is exactly pinned fastboot **or** full
exact stock; full exact stock retains the pinned ADB serial and physical USB
port, product, model, build, slot, fingerprint, boot-complete bit, and stock
kernel digest. `capture_acm` may call the predicate only after it has observed
the admitted Stage0 ACM generation. The parent uses the same predicate.
Before-ACM fastboot or stock, a partial or wrong stock identity, an unmatched
descriptor, a non-character tty, multiple matching ttys, or deadline drift
remains rejected. Reader status 0 or 1 closes only one tty generation and
causes re-enumeration; status 124 remains child-local `done`, while joint run
validity still separately requires the parent's exact returned-transport
proof.

The canonical schema is
`nclear-rung17b-ims-diagnostic-admission-v24`. The producer/reducer interface
and `bootstrap_nas_primary_projection` remain
`first-required-substep-qmi-error-class-detail-closed-v8`; the new host-only
projection is `acm_capture_completion_projection=returned-transport-after-acm-closed-v9`.
Launch v7, failure v7, result v10, child arbitration v3, the 105-field summary,
the v23 strategies, and every modem schedule and count remain unchanged.
The typed host-reduction facts are:

```text
acm_capture_completion_projection=returned-transport-after-acm-closed-v9
acm_capture_completion_transport_contract=pinned-fastboot-or-full-exact-stock-after-acm-v1
acm_capture_completion_requires_acm_observed=1
acm_capture_completion_descriptor_contract=full-stage0-descriptor-single-tty-v1
acm_capture_completion_eof_policy=reader-0-or1-reenumerate-124-child-done-v1
acm_capture_completion_default_deadline_seconds=600
acm_capture_completion_deadline_range_seconds=240-600
acm_capture_completion_modem_qmi_wire_delta=0
acm_capture_completion_treatment_schedule_delta=0
acm_capture_completion_raw_retention=none
```

These facts live only in top-level `host_reduction`. Common safety, build
identity, noncredit metadata, builder, payload, native producer, privacy
reducer, boot image, and other image inputs remain byte-exact. A fresh v24
capsule for each arm may therefore reuse that arm's exact ten unchanged
admitted roles from 157 or 158 while replacing only the runner role,
admission-tool role, and canonical admission JSON. Both new capsules must be
independently admitted, audited, and sealed before use. The old capsules are
spent. Run a fresh poll arm first under this closed release table:

| Fresh v24 poll result | Fresh v24 reserve mate | Decision |
| --- | --- | --- |
| valid target disconnect | release | continue the fresh matched pair |
| valid survival | release | continue the fresh matched pair |
| non-target semantic result | hold | inconclusive; stop |
| infrastructure, capture, grammar, admission, sealing, or restoration failure | hold | invalid; stop |

There is no retry path and no cross-version pair. This repair authorizes no
build, transfer, boot, device access, dial, call, or rung credit by itself.

The two host-only v24 wrappers were subsequently admitted and sealed on the
builder without rebuilding either image. The poll wrapper is
`nclear-rung17b-ims-diagnostic-157-v24-poll-nas-tail-24`, with canonical
admission SHA-256
`cd1355c0e8e45cc07c0f1f189cfe47ac7b540ebde4edb23b062b80641cb4b151`;
the reserve wrapper is
`nclear-rung17b-ims-diagnostic-158-v24-reserve-nas-tail-24`, with canonical
admission SHA-256
`9bbb9a52881dfd2602d0b8d76294b8002c31983ee5d9feee39781a893c48a8d9`.
Each wrapper retained its arm's exact ten image roles and replaced only the
runner and admission-tool roles. Both passed their v24 verifier, the rooted
artifact-only verifier, cross-version rejection, wrong-arm rejection, and
private single-link topology audit. Only the poll wrapper was transferred.

That fresh poll control ran once as
`/home/ccheever/n-clear-rung17b-ims-diagnostic-157-v24-poll-nas-tail-24/runs/20260820T073243Z.nclear-ims.lQxFK7`.
It produced a canonical closed failure rather than a treatment result. The
failure receipt and `LATEST_FAILURE` SHA-256 values are
`6bd8152532c2d467c53b9e67b530dcd14b5fb640fdac145d838b8cfb38237814`
and `47d5ca6f2421837b30f0bfd3a194f2c75a9bc833a4ab58f33da07f4e983d18ad`.
The reducer status SHA-256 is
`726c2667cda4987b4446d40bb894fba1e843385bff99601f5ff304461e2368c3`;
the public summary is empty.

The exact closed tuple is `cellular_done_invalid`, first gate `pre-window`,
with DMS successful, PRE status still `NOT_ATTEMPTED`, action
`before-prefix`, zero action slots, and continuity/readiness absent. Source
reachability therefore proves that at least one of the IMS-WDS prefix,
DFS-policy prefix, or post-DFS Settings prerequisites was nonzero, but the
privacy projection intentionally does not distinguish which one. No poll-tail
treatment occurred and no disconnect, survival, or non-target semantic result
exists. Reducer exit 1 is primary; ACM status 13 is auxiliary under
`reducer-closed-acm-auxiliary-failure` and must not be numerically
reinterpreted. The receipt durably proves `restore_required=true`,
`stock_state=restored-and-proved`, and the exact stock-kernel digest.

The release-table row is consequently infrastructure-invalid: stop without
retry, causal pairing, or reserve release. The v24 reserve wrapper remains
sealed and untransferred. A future discriminator, if pursued, must be a fresh
producer contract with a closed source-local PRE-entry-blocker category such
as `ims-wds-prefix`, `dfs-policy-prefix`, or `post-dfs-settings`, followed by
newly admitted matched capsules. Host reconstruction of the private raw prefix
and an unchanged v24 rerun are both forbidden.

##### v25 closed PRE-entry blocker projection

The next diagnostic version adds exactly one producer-authored field to the
closed `nas_auto_register_cellular_done phase=invalid` record:
`pre_window_entry_blocker`, immediately after `failed_gate`. Its exhaustive
token set is `not-reached`, `ims-wds-prefix`, `dfs-policy-prefix`,
`post-dfs-settings`, and `none`. The source-local join is exact:

- a `dms` gate carries `not-reached`;
- a `pre-window` gate carries `ims-wds-prefix` when the retained pre-link IMS
  WDS result is nonzero, otherwise `dfs-policy-prefix` when the retained
  pre-Settings DFS result is nonzero, otherwise `post-dfs-settings` when that
  operation is nonzero; a fourth PRE-entry case is invalid;
- `post-general-wds` and `cellular-fixed` carry `none`.

This ordering reports the first closed prerequisite class already present in
the producer's local control state. It does not expose a raw QMI result,
errno, request stage, packet, identifier, timing value, or counter, and the
host must not reconstruct any missing prefix. The v25 marker has 18 ordered
public fields. Its projection identifier is
`producer-marker-joined-closed-first-gate-pre-entry-blocker-no-raw-v2`.
The existing bootstrap-NAS projection remains
`first-required-substep-qmi-error-class-detail-closed-v8`; the reducer receives
the new cellular-done projection as a separate exact contract argument.

The producer change is report-only and is compiled under a fresh diagnostic
guard. It adds one stdout field and has zero modem/QMI wire, treatment schedule,
deadline, sleep, receive-pump, transaction, client-lifetime, teardown, or raw
retention delta. Old v23/v24 images retain their old marker grammar and cannot
be re-admitted. Admission advances to v25, binds the compile guard, exact field
order/token set, projection identifier, and zero-delta facts, and rejects all
older schemas and marker shapes.

The exact new or advanced common-safety facts are:

```text
nas_action_terminal_failure_projection=closed-first-gate-pre-entry-blocker-no-raw-v2
nas_action_terminal_failure_field_order=cellular-done-invalid-18-field-order-v2
nas_action_terminal_failure_field_count=18
pre_window_entry_blocker_projection=first-blocking-prefix-closed-enum-v1
pre_window_entry_blocker_field=pre_window_entry_blocker
pre_window_entry_blocker_field_position=after-failed-gate-v1
pre_window_entry_blocker_values=not-reached|ims-wds-prefix|dfs-policy-prefix|post-dfs-settings|none
pre_window_entry_blocker_priority=ims-wds-prefix-then-dfs-policy-prefix-then-post-dfs-settings-v1
pre_window_entry_blocker_report_field_delta=1
pre_window_entry_blocker_qmi_wire_delta=0
pre_window_entry_blocker_schedule_delta=0
pre_window_entry_blocker_owner_lifetime_delta=0
pre_window_entry_blocker_raw_retention=none
```

The marker family, failure-line cardinality, success-line delta, and existing
causal/QMI facts remain unchanged. Every value and integer type is closed in
both the standalone admission tool and the runner's embedded verifier.

Because the producer bytes change, both tail arms require fresh images,
admissions, capsules, and audits. Build and seal both before use, transfer the
fresh poll control only, and apply the same poll-first release table. A closed
PRE-entry failure names the blocker but is still invalid treatment evidence:
it stops the pair and holds reserve. Only a valid poll disconnect or survival
with exact-stock restoration may release its exact v25 reserve mate. There is
no unchanged retry, v24/v25 pairing, call, dial, or rung credit.

###### Images 159 and 160 outcomes

The fresh v25 poll control ran once from
`/home/ccheever/n-clear-rung17b-ims-diagnostic-159-v25-poll-nas-tail-24/runs/20260820T085837Z.nclear-ims.ntMgHO`.
Its canonical admission and boot-image SHA-256 values are, respectively,
`9482e331302e1486deaac3c2c8d2f3a79aaf8359fc0bce6e45ff28a3b37b49ed`
and
`7ac5c38bcb34cc4f6d9773c7db42b62585d91ff05687565ce8cf5c09f6526516`.
Its summary, result, launch receipt, fastboot receipt, and `LATEST` SHA-256
values are:

```text
summary=2bf95f5c06b484a965bb1dc3ba69b3a5bf134dc9743885f5c0ee0c85f5463fad
result=182a02d699977aca9281cd38b9046ac16fa4299e774d7adc17e773d22e47f01f
launch=caf7f354bfa47935c9be1aa18b7101357de6914f05c937dc45e7ad74c7bfc38c
fastboot=8c33163ce8030866bb34a8ff7870b6da229d30c4b4d36b30117c0dc9734aeabd
LATEST=28d5ca5db11e0a7c7c7680abb5aae8788120432f39b98e0737b2191b0637d9ee
```

It is a valid `primary-disconnect-observed` result: the poll tail submitted
and received 24 requests, total NAS requests and responses were 29/29, one
transaction was reserved, the first durable disconnect boundary was
`slot-start` (public boundary code 2), the final observation consumed three
slots and six WDS drains, and its final-age bucket code was 4. Dial, target
credit, and raw retention remained zero/none, and exact stock restoration was
durably proved.

The released v25 reserve mate then ran once from
`/home/ccheever/n-clear-rung17b-ims-diagnostic-160-v25-reserve-nas-tail-24/runs/20260820T091119Z.nclear-ims.CZtZ7C`.
Its canonical admission and boot-image SHA-256 values are, respectively,
`648485f2915d24377a90e4ca4ab1736b7c740e4bc6b2c115e566b41c8acd1e7f`
and
`2b329af02a19ebb780b894c0787e81222d4a595fa0ec1eb43132fa3bee69bb31`.
Its durable hashes are:

```text
summary=fde879dd62784abdbde7e9916f9549b5b6e04088ffe3e2dba375e5168ecbadf4
result=9ca4582ae47af8dcf7278f7b9d2740690797f9dcc943f8dc7015e3c2c9894b31
launch=d86534f814da213a7ab67c4eb9d7db42bbb0ec53f21760b1b0955f9931a51448
fastboot=3bf4d576b83f483e15e5c536bd2866afad09421ebd118c5a61a1c94ae4b18b2f
LATEST=80f155881347e170f618dc38272657f542d821b22ed5d1b9bee8a7c8377c7654
```

It is also a valid `primary-disconnect-observed` result: the tail submitted
and received no requests, total NAS requests and responses remained 5/5, all
25 action/tail transactions were locally reserved, the first durable
disconnect boundary was `slot-post-subslots` (public boundary code 3), the
final observation consumed two slots and five WDS drains, and its final-age
bucket code was 3. It likewise retained no raw data, made no dial, earned no
credit, and durably proved exact stock restoration.

The sole admitted pair axis was the 24-request/24-response tail package versus
24 matched local reservations. The permitted conclusion is correspondingly
narrow: active tail polling was not necessary for the strict IMS-WDS
disconnect within this fixed observation horizon. The pair does **not** prove
that polling and reservation are behaviorally equivalent, that their
disconnect times are equal, that the close or final observer is neutral, or
why either bearer disconnected. It supplies no IMS readiness, call, audio, or
rung-17b credit.

##### v26 C0 plus110 late IMS Router Solicitation discriminator

The next fresh matched pair holds the entire v25 NAS-tail axis on its reserve
arm and asks one smaller data-plane question: does one additional,
kernel-accepted IPv6 Router Solicitation at a fixed connected-bearer age alter
the persistent strict IMS-WDS endpoint? Admission schema
`nclear-rung17b-ims-diagnostic-admission-v26` admits only experiment
`ims-owner-quiet-pre-nas-reserve-tail-late-ims-rs-110s-quiet-final-read-only`,
fixed NAS strategy `reserve-nas-tail-24`, and one top-level
`ims_link_liveness_strategy`:

- `reserve-late-ims-rs-once` is the no-send control;
- `send-late-ims-rs-once` submits one exact Router Solicitation.

The public selector is `--ims-link-liveness-strategy`; the builder and runner
receive it only as
`RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY` and
`EXPECTED_IMS_LINK_LIVENESS_STRATEGY`. V26 rejects the historical
`--nas-tail-strategy`, `RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY`, and
`EXPECTED_NAS_TAIL_STRATEGY` selector surfaces rather than treating them as
aliases. Internally, both images still bind `reserve-nas-tail-24` exactly.

Both builds define
`EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE`, exactly one of
`EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE` or
`EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE`, and the
common `EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE`,
`EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24`, and
`EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER` guards. The existing
compile-time-disabled call path and `DIAGNOSTIC-NO-DIAL` sentinel remain
mandatory. No runtime selector chooses whether the packet is sent.

###### Immutable timing and schedule

Let `C0` be the monotonic timestamp of the first accepted connected IMS-WDS
indication, retained only in producer memory, and let `A0` be the existing NAS
action origin. The pulse is exactly

```text
P = C0 + 110000 ms
37000 ms <= P - A0 <= 44900 ms
```

The bounds place `P` in zero-based NAS slot 4 after its request deadline at
`A0+36900 ms` and receive cutoff at `A0+37000 ms`, and before slot 5 at
`A0+45000 ms`, with 100 ms maximum completion lateness. The implementation
splits only that already-idle wait. At the pulse the common path revalidates
the interface and source, performs one bounded clean IMS-WDS drain, executes
the compile-time reserve/send action, closes the common socket, and resumes
the unchanged `A0+45000 ms` deadline. The terminal record precedes the
existing slot-4 NAS slot record.

The exact successful pulse progress is NAS requests/responses 5/5,
transactions reserved 17, slots completed 4, drain checkpoints 10, next NAS
transaction 23, next IMS-WDS transaction 8, and next IMSA transaction 3. The
unchanged reserve-tail cutoff is 5/5/25, seven slots, 15 drains, and next NAS
transaction 31. Both arms retain seven 9-second NAS slots, the common owner
close at `A0+63000 ms`, the 33-drain quiet final observer, every QMI request,
receive pump, and owner lifetime.

The fixed `+110000 ms` age is deliberate. It precedes the public `24plus`
bearer-age censor boundary by at least 10 seconds and the schedule-derived
v18/v22/v25 disconnect consumptions, approximately 139--150 seconds after
`C0`, by approximately 29--40 seconds. A `+120000 ms` pulse would collide
with that censor boundary and could race a prequeued loss. A final-observer
relative origin would itself move with earlier schedule consumption and is
therefore not the selected clock.

###### Link, source, socket, and packet prerequisites

The producer emits `nas_auto_register phase=entry` before preparing the common
liveness socket. Preparation sends nothing. It requires `rmnet_data1` to be
up with a stable nonzero ifindex and exactly one usable, non-tentative IPv6
link-local source. The inventory is read transiently from
`/proc/net/if_inet6`, must contain exactly one global entry matching the
connected IMS-WDS address/prefix already held by the producer and exactly one
usable link-local entry carrying that proc file's scope value `0x20`, and
selects the latter as the packet source. No source address, ifindex, packet,
errno, response, or raw timestamp reaches public evidence.

Both arms create the same nonblocking, close-on-exec raw ICMPv6 socket, bind it
to `rmnet_data1`, select the same multicast interface, set multicast hop limit
255, disable multicast loopback, and prepare the same eight-byte packet:
ICMPv6 type 133, code 0, checksum bytes zero, reserved word zero, and no
options. The destination is scoped `ff02::2`; `IPV6_PKTINFO` supplies the
exact source address and ifindex. The send arm makes exactly one
`sendmsg(MSG_DONTWAIT|MSG_NOSIGNAL)` call. The reserve arm statically excludes
the send helper and records one local reservation. The built kernel fills the
ICMPv6 pseudo-header checksum at raw-socket offset 2. Neither arm mutates a
route, performs an application receive, or credits a Router Advertisement.
Ordinary kernel Router Solicitations caused by bringing the link up are common
history, so the treatment is one *additional late* packet, not the first IMS
packet.

Before the final production link, the builder preprocesses the exact
production translation unit with the selected arm's actual flags. Fixed-token
counts for the liveness dispatch helper, single-send wrapper, and exact
`return (int)sendmsg(` call must be 0/0/0 in reserve and 2/2/1 in send; the
unpreprocessed source contains the call exactly once. It then compiles the
same translation unit and requires its undefined `sendmsg` symbol count to be
zero in reserve and one in send. The established final
`-static -Os -s` compile/link remains unchanged. Thus a reserve image cannot
silently retain a callable send path merely because its runtime branch is not
taken.

The clean IMS-WDS drain immediately before the action is part of the treatment
boundary. Queued malformed/infrastructure data yields status 1; a valid queued
semantic continuity loss yields status 2. Either is pre-treatment-invalid,
closes both owners, and cannot be interpreted as an arm endpoint. Earlier
failures carry status 3 in the 19-field cellular-done marker because the
liveness action was not attempted.

The packet ABI is machine-bound, not documentary folklore. At fixed base
kernel commit `3637f4904cf55eb3e7eccb9d747d754a4e199740`, the builder hashes
the exact committed blobs before creating an output:

```text
net/ipv6/raw.c=f792d79c359210913f36838a84bb36b8067830096d37a8e2bbb29c454e7699ce
net/ipv6/addrconf.c=07873f2cab9081e0ffe8368367354432d9162e378cbcb5be2037a252f868bb16
include/net/ipv6.h=669cb9519f49760b7f90b27dd18b2e0de00996badeb4f25c0336b83ee96c1737
```

`raw.c` supplies the offset-2 checksum behavior; `addrconf.c` prints
`ifp->scope` in `/proc/net/if_inet6`; `ipv6.h` defines
`IPV6_ADDR_LINKLOCAL=0x0020U`. Admission requires the build identity's fixed
base commit, joins the kernel manifest's `kernel_source_commit` to that same
value, requires a canonical nonzero `kernel_source_archive_sha256`, and binds
the three blob digests as exact typed safety/identity facts. The admitted boot
image and kernel-manifest roles transitively close the built-image relation.

###### Closed evidence grammar

The successful raw record starts `ims_link_liveness phase=terminal` and has
exactly these ordered fields:

```text
strategy slot boundary result liveness_status
nas_requests_sent nas_responses nas_transactions_reserved
nas_slots_completed nas_drain_checkpoints nas_next_transaction
ims_wds_next_transaction imsa_next_transaction first_connected_age_ms
action_origin_offset_ms action_deadline_ms deadline_met interface_ready
source_ready socket_ready packet_ready entry_wds_drains packet_reserved
packet_sent send_successes
```

It must be slot 4, boundary `slot-idle`, result `complete`, status 0, exact
successful progress 5/5/17/4/10/23/8/3, age 110000, deadline 100, offset in
37000--44900, all readiness/deadline/drain bits one, and arm cardinality
`1/0/0` for reserve or `0/1/1` for send.

An invalid raw record starts `ims_link_liveness phase=invalid` and replaces
`result` with ordered `reason failed_check`, yielding this exact 26-field
detail tuple:

```text
strategy slot boundary reason failed_check liveness_status
nas_requests_sent nas_responses nas_transactions_reserved
nas_slots_completed nas_drain_checkpoints nas_next_transaction
ims_wds_next_transaction imsa_next_transaction first_connected_age_ms
action_origin_offset_ms action_deadline_ms deadline_met interface_ready
source_ready socket_ready packet_ready entry_wds_drains packet_reserved
packet_sent send_successes
```

Its boundary is `prepare` with slot -1 and progress 5/5/0/0/0/6/8/3, or
`slot-idle` with slot 4 and progress 5/5/17/4/10/23/8/3. The closed reason
domain is `internal-contract|interface-not-ready|source-not-ready|socket-not-ready|packet-not-ready|clock-invalid|deadline-missed|wds-drain-invalid|wds-continuity-loss|send-failed|socket-close-failed`.
The closed failed-check domain is
`internal-contract|action-origin|interface-ready|source-ready|socket-ready|packet-ready|action-deadline|interface-revalidate|source-revalidate|entry-wds-drain|entry-wds-continuity|packet-reserve|packet-send|socket-close|terminal-progress`.
Reason/check mapping, readiness-prefix progress, the three reachable
slot-idle deadline positions (before drain, after drain, and after action),
arm-specific reserve/send failures, and the preceding WDS semantic record are
all validated as a finite source-reachable union. A prepare failure is after
the NAS entry record and therefore has active NAS state with zero completed
slots; it is not a prefix-only state.

After a liveness invalid record the reducer requires, with no unrecognized
intervening line: exact `voice_dial_gate prerequisites_ok=0`; the joined
19-field cellular marker; `qmi_cellular_done`; `qmi_call_done`; exact ACM
wrapper line
`EXPOSE payload event=payload_qmi_cellular_buffered_result status=1 signal=0 timed_out=0 group_quiescent=yes replay=exact retired_at_start=yes`;
exact optional-stat line
`EXPOSE payload event=payload_stat_optional_missing label=wlan0_absent_after_qmi path=/sys/class/net/wlan0`;
`payload_done`; and EOF. No NAS-invalid record follows a liveness failure.
The cellular marker contains `ims_link_liveness_status` immediately after
`nas_action_status`, making its order
`cellular-done-invalid-19-field-order-v3`; the public reducer never emits that
raw marker as a standalone `cellular_done_invalid` detail for the
`ims-link-liveness` gate. It emits only the closed
`ims_link_liveness_invalid` 26-field detail. The numeric status map is
complete 0, infrastructure-invalid 1, pretreatment-semantic-loss 2, and
not-attempted 3.

The successful reducer output has exactly 114 ordered fields. Immediately
after `nas_legacy_registration_one` it inserts:

```text
ims_link_liveness_reserve_rs_strategy
ims_link_liveness_send_rs_strategy
ims_link_liveness_terminal
ims_link_liveness_slot
ims_link_liveness_deadline_met
ims_link_liveness_entry_wds_drains
ims_link_liveness_packets_reserved
ims_link_liveness_packets_sent
ims_link_liveness_send_successes
```

The remaining 105 fields retain their v25 relative order. The reducer CLI
arguments after the executable are, exactly: experiment, fixed NAS strategy,
liveness strategy, bootstrap projection
`first-required-substep-qmi-error-class-detail-closed-v8`, cellular projection
`producer-marker-joined-closed-first-gate-pre-entry-blocker-ims-link-liveness-no-raw-v3`,
and liveness projection
`producer-c0-plus110-slot4-single-rs-no-raw-closed-v1`. Launch, failure, and
result schemas advance to v8, v8, and v11 respectively; the repaired ACM
capture projection remains v9 and child-status arbitration remains v3.

The principal new exact safety facts are:

```text
nas_tail_common_role=fixed-reserve-no-send-supporting-schedule-v1
nas_tail_projection=fixed-reserve-transaction-6-through-30-no-send-v1
nas_tail_fixed_transaction_6_reserved=1
nas_tail_fixed_transactions_7_30_reserved=24
nas_tail_reserved_transaction_count=25
nas_tail_pair_request_wire_delta=0
nas_tail_pair_response_wire_delta=0
nas_tail_reserved_tuple_count=24
nas_tail_reserved_groups=6
nas_tail_reserved_tuple_order=0x0024-0x004d-0x004f-0x0031-v1
ims_link_liveness_causal_target=strict-persistent-ims-wds-disconnect-after-c0-plus110s-through-fixed-final-cutoff-v1
ims_link_liveness_treatment=one-additional-late-kernel-accepted-icmpv6-router-solicitation-package-v1
ims_link_liveness_packet_contract=icmpv6-type133-code0-reserved0-no-options-kernel-checksum-v1
ims_link_liveness_transport_contract=raw-icmpv6-rmnet-data1-link-local-scoped-ff02-hoplimit255-v1
ims_link_liveness_prior_rs_contract=ordinary-kernel-link-up-rs-common-not-first-traffic-v1
ims_link_liveness_source_contract=one-usable-nontentative-link-local-transient-no-retention-v1
ims_link_liveness_socket_contract=common-raw-icmpv6-preparation-no-send-v1
ims_link_liveness_checksum_contract=built-kernel-icmpv6-pseudoheader-offset2-v1
ims_link_liveness_route_contract=scoped-ff02-no-route-mutation-v1
ims_link_liveness_response_contract=no-application-receive-no-ra-credit-v1
ims_link_liveness_first_connected_age_ms=110000
ims_link_liveness_action_origin_offset_min_ms=37000
ims_link_liveness_action_origin_offset_max_ms=44900
ims_link_liveness_action_deadline_ms=100
ims_link_liveness_nas_slot=4
ims_link_liveness_terminal=1
ims_link_liveness_deadline_met=1
ims_link_liveness_entry_wds_drains=1
ims_link_liveness_packet_submission_delta=1
ims_link_liveness_qmi_wire_delta=0
ims_link_liveness_nas_wire_delta=0
ims_link_liveness_schedule_delta=0
ims_link_liveness_nas_receive_pump_delta=0
ims_link_liveness_owner_lifetime_delta=0
ims_link_liveness_final_observer_delta=0
ims_link_liveness_entry_wds_drain_delta=0
ims_link_liveness_application_receive_delta=0
ims_link_liveness_raw_retention=none
```

The arm facts are exactly `ims_link_liveness_packets_reserved=1`,
`ims_link_liveness_packets_sent=0`, and
`ims_link_liveness_send_successes=0` for reserve, versus 0/1/1 for send. The
NAS wire, cursor, receive-pump, schedule, owner-lifetime, final-observer, and
raw-retention deltas remain zero. Historical v25 poll-only claims are absent;
they are not silently inherited by this fixed-reserve experiment.

###### Fresh-pair release and interpretation

Image 161 is the `reserve-late-ims-rs-once` control and Image 162 is the
`send-late-ims-rs-once` mate. Both must be built, admitted, privately sealed,
and independently audited before either run. Image 161 runs first. Only a
valid target disconnect or survival plus durable exact-stock restoration
releases Image 162. A non-target semantic outcome or any infrastructure,
grammar, admission, capture, sealing, or restoration failure stops the pair;
there is no retry, cross-version pair, or substitution of Images 159/160.

| Image 161 reserve result | Image 162 send result | Permitted interpretation |
| --- | --- | --- |
| target disconnect | survival | within this matched horizon, the one additional late RS changed the endpoint in the liveness-preserving direction; continue static prerequisite work without claiming general sufficiency |
| target disconnect | target disconnect | the one additional late RS was not sufficient to preserve the endpoint and was not necessary for the observed disconnect; a common age, schedule, or other mechanism remains |
| survival | target disconnect | direction opposite the liveness hypothesis; retain only the matched adverse association and stop before any call work |
| survival | survival | the control already survived, so the packet is not shown necessary within this horizon |
| either valid semantic arm | non-target | inconclusive; stop |
| either arm invalid or stock restoration unproved | not run/ignore | invalid pair; stop without retry |

This pair may establish only the effect of one exact late Router Solicitation
under the frozen no-dial schedule. It cannot establish Router Advertisement
receipt, route installation, SIP registration, IMS readiness, a callable
state, voice/media behavior, general network equivalence, or rung credit. No
call is permitted until continuity and readiness independently pass.

The v26 source/doc overlay is exactly these eleven paths; changing any other
file reopens the matched-pair audit:

```text
src/phase0/nothing-builtin-init/payload/expose-qmi-cellular.c
src/phase0/nothing-builtin-init/payload/expose-qmi-wds-wire.h
tools/rung17b/test_qmi_wds_wire.c
tools/rung17b/reduce_nclear_native_ims.py
tools/rung17b/test_reduce_nclear_native_ims.py
tools/rung17b/nclear_ims_admission.py
tools/rung17b/test_nclear_ims_admission.py
scripts/build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh
scripts/run-n-clear-rung17b-ims-diagnostic.sh
tools/rung17b/test_nclear_ims_diagnostic.py
llp/0157-visceral-checkpoint-ladder.plan.md
```

This section specifies a future diagnostic pair. It authorizes no build,
transfer, boot, device access, dial, call, or rung credit by itself.

##### v27 closed NAS-order checkpoint projection

The first Image 161 reserve-control run is durably closed but is not a v26
semantic result. Its exact run root is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-161-v26-reserve-late-ims-rs-once/runs/20260820T114539Z.nclear-ims.bU4VQt`.
The admitted boot and admission SHA-256 values are respectively
`cf3293b44bfdc16fe7da2bf0f63421ecc6a6e4d575270661c0bb51099c6c745e`
and
`22dfd53ca5292d669c7ef5395d585bfe46751a3d1f524176690c8982f220c59a`.
The empty summary has the standard empty SHA-256
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
The launch, fastboot, reducer-status, failure-receipt, and `LATEST_FAILURE`
SHA-256 values are, in that order,
`c9f653b1f4806d7c00247881af2173a84a230f57ce992b563cd0800ba21479b6`,
`9797b4015ac90b142dd84405e634784def258fa12df387b7339f842dad04c830`,
`1fddf9b0a618208ba54577835e8dc871ba3c0a17b32898f3ba314222c573ee7c`,
`95e2c148772fe5da9a43b46a11fa7c4a33f36a20b5549e47103c2fedd8d5b7d0`,
and
`0c2960d244b4d22fa2ed44dd384e25e41d59d43bf0c58ea5caa23a99cad02ab5`.

The failure-v8 receipt binds reserve-late liveness counts 1/0/0, reducer exit
1, the closed reducer status `nas_auto_register_order`, ACM status 13 as an
auxiliary failure, no call, no target credit, and
`stock_state=restored-and-proved` under the exact stock-kernel pin. The run
root contains only the five admitted public evidence files; it retains no raw
ACM, QMI, address, identifier, or packet data. This is the v26 release-table
grammar/infrastructure row: Image 162 remains held, the pair is incomplete,
and no liveness, disconnect, survival, Router Solicitation, registration,
readiness, call, or rung claim may be inferred or reconstructed.

Static source/FSM comparison closes all declared producer paths without
identifying one deterministic mismatch. Every PREP and slot-4 liveness
failure tuple reaches the structured liveness-invalid family; a complete
reserve action reaches the exact terminal, slot-4, cutoff, target-continuity,
and final done tuples modeled by the reducer. The actual success-only general
data, voice-gate, buffered-child, and absent-`wlan0` wrapper records also pass
when inserted at their source positions. The reducer status arrived about
161.6 seconds after the fastboot receipt, which is compatible with a late
tail/final join but is not a raw-line timestamp and cannot locate the failed
transition. The bare code therefore exposes a host observability defect: many
first-failing FSM checks collapse to one code, while the privacy contract
correctly destroys the input that could otherwise distinguish them.

Admission v27 repairs only that host-side projection. Its schema is
`nclear-rung17b-ims-diagnostic-admission-v27`; the experiment, fixed NAS
strategy, liveness strategies, 114-field success summary, v26 producer, boot
images, image safety/identity, launch-v8, failure-v8, result-v11, ACM v9, and
child-status v3 remain unchanged. Top-level `host_reduction` adds exactly:

```text
nas_auto_register_order_projection=closed-checkpoint-subordinate-error-code-no-raw-v1
```

The privacy reducer receives that projection as the final CLI argument. It
retains outer code `nas_auto_register_order` but makes it structured-only with
exact ordered fields `checkpoint subordinate_code`. `checkpoint` is the
fixed first rejected public FSM relation; `subordinate_code` is the exact
closed reducer `ErrorCode` that relation rejected. The runner's two embedded
validators require the frozen checkpoint-to-subordinate allowlist. They
reject the old fieldless v26 form, missing, extra, reordered, cross-checkpoint,
or unknown fields and tokens. Neither field may carry a raw line, field value,
counter, timestamp, identifier, address, packet, or inferred semantic result.

The allowlist has exactly 37 checkpoint keys. The following 29 checkpoints
accept only subordinate code `nas_auto_register_order`:

```text
cellular-before-prefix-state
cellular-dms-relation
cellular-pre-window-relation
cellular-cutoff-state
cellular-terminal-status-relation
cellular-success-marker-forbidden
cellular-generic-failure-domain
cellular-action-state
cellular-invalid-marker-required
cellular-pre-window-blocker-domain
cellular-blocker-relation
cellular-marker-relation
cellular-liveness-pre-status
cellular-liveness-marker-fsm
cellular-liveness-status-relation
action-entry-wds-adjacency
cellular-invalid-marker-state
prefix-terminal-state
action-entry-state
action-slot-state
action-cutoff-state
action-invalid-reachability
action-invalid-wds-relation
action-invalid-wds-unexpected
cellular-done-duplicate
cellular-liveness-done-status
call-without-cellular
call-without-continuity
terminal-eof-state
```

Five singleton exceptions are exact: `post-payload` permits only
`payload_done_duplicate`; `cellular-invalid-marker-adjacency` permits only
`cellular_done_order`; `cellular-done-adjacency` permits only
`call_done_order`; `legacy-terminal-forbidden` permits only
`legacy_nas_terminal_order`; and `pre-window-state` permits only
`imsa_pre_window_order`.

Both `upstream-success-adapter` and `completed-action-prefix-adapter` permit
exactly this ordered closed 63-code domain:

```text
begin_contract
call_done_order
call_done_shape
cellular_done_order
cellular_done_shape
dfs_policy_contract
dfs_socket_contract
dial_disabled_contract
experiment_contract
final_observation_strategy_contract
imsa_final_entry_contract
imsa_final_invalid_order
imsa_final_invalid_shape
imsa_final_observation_invalid
imsa_final_slot_contract
imsa_final_terminal_contract
imsa_pair_eof
imsa_pre_domain
imsa_pre_no_registration
imsa_pre_order
imsa_pre_shape
imsa_pre_tuple
imsa_pre_window_invalid
imsa_pre_window_order
imsa_pre_window_shape
imsa_registration_after_terminal
imsa_registration_attempt_sequence
imsa_registration_before_dfs
imsa_registration_domain
imsa_registration_no_status
imsa_registration_previous_voice
imsa_registration_shape
imsa_registration_tuple
imsa_registration_without_pre
imsa_terminal_contract
imsa_voice_domain
imsa_voice_order
imsa_voice_shape
imsa_voice_tuple
ims_owner_connection_contract
ims_owner_immediate_settings_contract
ims_owner_passive_connect_invalid
ims_owner_passive_connect_invalid_order
ims_owner_passive_connect_invalid_shape
ims_owner_post_dfs_link_contract
ims_owner_post_dfs_settings_contract
ims_owner_ready_contract
ims_owner_settings_deferred_contract
ims_wds_continuity_invalid
ims_wds_continuity_invalid_shape
ims_wds_continuity_order
input_bytes_bound
input_line_bound
internal
legacy_nas_terminal_order
mode_contract
nas_primary_projection_invalid
payload_done_duplicate
payload_done_failures
payload_done_order
payload_done_shape
wds_ready_contract
wds_settings_contract
```

`pre-window-adapter` permits the resulting 61-code order with exactly
`imsa_pre_window_order` and `imsa_pre_window_shape` removed. Adapter paths
discard all caught exception detail and retain only the admitted closed
`ErrorCode`; this finite domain does not authorize arbitrary nested public or
private reducer codes.

Fresh v27 capsules reuse the matching v26 arm's exact nine unchanged admitted
roles and replace only the privacy reducer, runner, and admission-tool roles;
canonical admission JSON remains the derived thirteenth file. Both wrappers
must be independently admitted, privately sealed, cross-version rejected, and
audited before use. This is not a reinterpretation of the spent v26 run or an
unchanged v26 retry. The fresh reserve wrapper runs first under this table:

| Fresh v27 reserve result | Fresh v27 send mate | Decision |
| --- | --- | --- |
| valid target disconnect plus exact-stock restoration | release | run the already sealed fresh mate once; interpret only under the v26 pair table |
| valid survival plus exact-stock restoration | release | run the already sealed fresh mate once; interpret only under the v26 pair table |
| valid non-target semantic result | hold | descriptive only; stop |
| structured NAS-order checkpoint | hold | repair the named host/source relation with a new contract; no treatment claim |
| any other infrastructure, grammar, admission, capture, sealing, or restoration failure | hold | invalid pair; stop without reinterpretation |

This host-only contract authorizes no build, seal, transfer, boot, device
access, retry, dial, call, or rung credit by itself.

##### v28 closed PID1 payload-completion tail projection

The fresh v27 Image 161 reserve wrapper did not produce a semantic v26
endpoint result. Its exact run root is
`/home/ccheever/n-clear-rung17b-ims-diagnostic-161-v27-reserve-late-ims-rs-once/runs/20260820T131059Z.nclear-ims.VMe8IO`.
It binds admission SHA-256
`15ef2013585113bc658362c6b78064dc494c4dbcc3ce6ef58c4e689e46572f94`
and boot SHA-256
`cf3293b44bfdc16fe7da2bf0f63421ecc6a6e4d575270661c0bb51099c6c745e`.
The five retained public evidence files are exact:

| Evidence | SHA-256 |
| --- | --- |
| launch receipt | `13d389075dfb3ba9669bc2515b91dd83d1c01d7b25f3295129c510105741525a` |
| fastboot receipt | `4097ae2c311e8f2951ece69ed0d76bc365fd27da19a9dcb4111b7b41e73eddbb` |
| empty summary | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| reducer status | `997e5c572a5a991e5ba38397c21a2e083cf5a9efcb297928c033a31599926eca` |
| failure-v8 receipt | `dd74c31bd56a2f873d2e5640adbb775f468dcf950d98368bac07a25667c17935` |

The durably published `LATEST_FAILURE` has SHA-256
`5c26d00acd7f1926d174a69ec76d88225eaba55ce210080625180734054367fa`
and resolves to that exact run. The closed reducer receipt is
`code=nas_auto_register_order checkpoint=post-payload subordinate_code=payload_done_duplicate`.
Failure-v8 records reducer exit 1 as primary, ACM exit 13 as auxiliary, child
outcome `reducer-closed-acm-auxiliary-failure`, reserve-late arm counts 1/0/0,
no call, no target credit, and `stock_state=restored-and-proved` under the
fixed stock-kernel pin. The run retained no raw ACM, QMI, process identifier,
directory count, address, packet, or subscriber data. It is the structured
NAS-order row in the v27 release table: Image 162 remains held, there is no
retry or reinterpretation, and no endpoint or treatment claim follows.

The subordinate name describes the v27 reducer branch, not the source event.
After seeing the exact child `payload_done`, the v27 adapter rejected every
subsequent record at its `post-payload` check before inspecting that record.
The pinned PID1 necessarily emits a parent-owned completion tail after the
child closes. The admitted builder pins
`BASE_INIT_SOURCE_COMMIT=c2b5bcecdefbbb0b215599554605aefeca97a93d` and exact
`expose-init.c` SHA-256
`12edc66f693204c854ae46133544c3a83a6553c8808eed4aa6cfae234b3be871`.
Its compile fixes poll-no-handoff, a 10-second outer dwell, a 420-second
control plane, zero payload-dispatch delay, payload execution, and bound ACM
USB control; NCM, HID, and panic-before-cleanup remain at their source-default
zero values. The admitted initramfs and kernel manifests bind the resulting
PID1 binary. These existing image relations transitively bind the source
grammar below; v28 adds no image safety or identity fact and requires no
rebuild.

Admission v28 is the host-only repair. Its schema is
`nclear-rung17b-ims-diagnostic-admission-v28`. The experiment, fixed reserve
NAS schedule, both IMS-link-liveness strategies, producer and boot bytes,
image safety/identity, 114-field success summary, launch-v8, failure-v8,
result-v11, ACM v9, child-status v3, cellular-invalid v3, liveness v1, and NAS
order v1 contracts remain unchanged. Top-level `host_reduction` adds exactly:

```text
stage0_payload_completion_projection=pid1-exit-snapshot-control-done-consecutive-ticks-through10-eof-no-raw-v1
```

The admitted runner passes this as the reducer's eighth and final user
argument, after the NAS-order projection. A missing old-v27 arity is an
`experiment_contract` failure; a present wrong value is
`nas_primary_projection_invalid`. V28 rejects v27 admission JSON, and a v27
tool rejects v28 JSON. The projection is absent from `COMMON_SAFETY` and all
build/noncredit identity records because it changes only which already
admitted host reducer may consume the existing PID1 tail.

After the exact child `payload_done`, a valid v28 transcript contains these
records in immediate order:

```text
EXPOSE stage0 event=stage0_payload_exit pid=P timed_out=0 status=0 elapsed=E
EXPOSE stage0 event=stage0_control_payload_snapshot by_name=B metadata_entries=M tmp_entries=T
EXPOSE stage0 event=stage0_control_done seconds=420 metadata=D
EXPOSE stage0 tick=F command=status|reboot|panic
...
EXPOSE stage0 tick=10 command=status|reboot|panic
EOF
```

`P` is a canonical integer in 1..2147483647 and `E` is canonical 0..420.
`B`, `M`, and `T` are canonical integers in -1..2147483647. `D` is 0 or 1;
`D=0` requires `M=-1`, while `D=1` permits `M` in -1..2147483647. `F` is
1, 2, or 3, and every tick from `F` through 10 must appear once, consecutively,
with the literal command menu. The first tail tick therefore corresponds to
an outer control-dispatch tick of `F-1` in 0..2 and the tail contains exactly
`11-F` prompt records. PID1 then cleans up and reboots to the restoration
transport; no additional ACM record is admitted after tick 10. A prompt
attempted before control dispatch may or may not be visible depending on when
the host opens the newly bound ACM generation. It is not a completion witness
and is not required by the post-child projection.

Every dynamic tail value exists only long enough to validate this finite
relation and is then discarded. Missing, partial, malformed, reordered,
duplicated, noncanonical, out-of-domain, nonconsecutive, inbound-command
derived, or post-tick-10 records cannot enter a success summary. The dedicated
closed failure code is `stage0_payload_completion_invalid`, with exact ordered
detail fields `checkpoint reason`. Its complete 13-pair allowlist is:

| Checkpoint | Allowed reasons |
| --- | --- |
| `payload-exit` | `shape`, `order`, `relation` |
| `payload-snapshot` | `shape`, `order`, `relation` |
| `control-done` | `shape`, `order`, `relation` |
| `tail-ticks` | `shape`, `order`, `relation` |
| `terminal-eof` | `order` |

Both embedded runner classifiers require those exact two fields and that exact
pair map. Bare, extra, reordered, unknown, or cross-checkpoint detail is
invalid. The public receipt carries no parsed PID, elapsed value, count, tick,
line, timestamp, identifier, address, packet, or inferred semantic result.
`PUBLIC_V28_CODE_ONLY_ERROR_CODES` remains the v27 set;
`PUBLIC_V28_STRUCTURED_ERROR_CODES` adds only this completion family, and
`V28_OUTPUT_ORDER` is byte-for-byte the v27 114-field order.

Fresh v28 capsules reuse the matching v27 arm's exact nine image roles:
`boot_image`, `build_identity`, `integration_inputs`, `qmi_binary`,
`qmi_source`, `payload`, `builder`, `kernel_manifest`, and
`builtin_initramfs_manifest`. They replace only `reducer`, `runner`, and
`admission_tool`; canonical admission JSON remains the derived thirteenth
file. Both arm wrappers must be freshly admitted, privately sealed,
cross-version and cross-arm rejected, and audited before either run. Reuse is
not a reinterpretation or retry of the spent v27 wrapper. The fresh reserve
wrapper runs first:

| Fresh v28 reserve result | Fresh v28 send mate | Decision |
| --- | --- | --- |
| valid target disconnect plus exact-stock restoration | release | run the already sealed fresh mate once; interpret only under the v26 pair table |
| valid survival plus exact-stock restoration | release | run the already sealed fresh mate once; interpret only under the v26 pair table |
| valid non-target semantic result | hold | descriptive only; stop |
| structured completion-tail or NAS-order checkpoint | hold | repair the named host/source relation under a new contract; no treatment claim |
| any other infrastructure, grammar, admission, capture, sealing, or restoration failure | hold | invalid pair; stop without reinterpretation |

###### Fresh v28 pair outcome

The fresh reserve control ran exactly once from
`/home/ccheever/n-clear-rung17b-ims-diagnostic-161-v28-reserve-late-ims-rs-once/runs/20260820T142323Z.nclear-ims.8xVKU7`.
Its canonical admission and boot-image SHA-256 values are, respectively,
`67f5489ffefea9a93ceecf735795c0975a8ac053c8a21ba0ec72aa2d3aed38d9`
and
`cf3293b44bfdc16fe7da2bf0f63421ecc6a6e4d575270661c0bb51099c6c745e`.
Its exact durable public evidence hashes are:

```text
summary=4ebbaa511c35380aa62d9f12f4c11793dbb66547ca169542a0590f1e8907d6e2
result=55d3bfa30092322a8060697d4fa7fd6b3bb2e2707feed0942c707b570bc082b2
launch=6ebd9fb2fca0a66f4b976e36a1c72da73961b01b83517f514fb663b983f00d2b
fastboot=620decabf7a0f9026815c1cbba56f6c72a3c3a21a1127b0144f5cf1b3c8fbb10
LATEST=36f1b3547351c437a90f58e482493559a44f804a520992f76d464180333cf15d
```

The exact 114-field summary and result-v11 receipt form a valid
`primary-disconnect-observed` endpoint. The fixed NAS tail sent no action or
tail request and reserved 25 transactions. The late-liveness package reserved
one packet and sent none. The first durable disconnect boundary was
`slot-start` (public boundary code 2), with status code 3, cause-shape code 3,
basic-end code 5, verbose-type/end codes 3/15, bearer-age code 25, final-age
code 5, four completed final slots, and eight final WDS drains. No call was
placed, no target credit or raw data was retained, and exact stock restoration
was durably proved.

That valid result released the already sealed fresh send mate. It ran exactly
once from
`/home/ccheever/n-clear-rung17b-ims-diagnostic-162-v28-send-late-ims-rs-once/runs/20260820T143527Z.nclear-ims.aTSavq`.
Its canonical admission and boot-image SHA-256 values are, respectively,
`be17bde78383e852b90993ab66bd55c7e15b00748dcccb6361c0f652be344e08`
and
`e31de81e66159fff2f2bdefb3e153a89f10c332910764799e5b28d0862f082f3`.
Its exact durable public evidence hashes are:

```text
summary=4955ab1201f77bf8149dc65b6dee305e7fcd280d0b5b1163d516bf88e344d9dc
result=274cb9477f536da8159b745074851bbb2b630e278de9ba7c2d10baa8298109df
launch=f0b26adbf7de06e89a9fa473461c957110a35573b2c2787e3eff9485bacc9c86
fastboot=549db857ee4c4aeee100ec71689aaad4b353c35da30f573a958a2b07336800f9
LATEST=94046abb37a5412f56aa95f2b547e6db0f425e2a0ddc5649992be8ff68515904
```

The send arm is also a valid `primary-disconnect-observed` endpoint. Its one
late Router Solicitation was accepted by the kernel send path exactly once.
The first durable disconnect boundary was `slot-post-subslots` (public
boundary code 3), with status code 3, the same closed cause/basic/verbose and
bearer-age tuple 3/5/3/15/25, final-age code 4, three completed final slots,
and seven final WDS drains. It likewise retained no raw data, placed no call,
earned no credit, and durably proved exact stock restoration.

The completed pair occupies only the target-disconnect/target-disconnect row
of the v26 table. The one additional `C0 + 110,000 ms` Router Solicitation was
not sufficient to preserve the endpoint and was not necessary for the
observed disconnect. A common age, schedule, owner-lifetime, or other mechanism
remains. The result does not prove that the two arms are generally equivalent,
that an RS reached or changed the modem/network, that their disconnect times
are equal, or that any registration, readiness, call, audio, or rung-credit
condition passed.

This host-only contract authorizes no build, seal, transfer, boot, device
access, retry, dial, call, or rung credit by itself.

##### v29 A0 plus63000 NAS owner lifetime discriminator

The next fresh matched pair isolates the lifetime of the extra
secondary-subscription NAS action owner. It does not directly add another NAS
request, data-plane packet, receive pump, final-observer query, or readiness
query. Readiness remains a downstream conditional observation only after a
survived primary endpoint and successful common owner release. The
canonical admission schema advances to
`nclear-rung17b-ims-diagnostic-admission-v29` and admits only experiment
`ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-nas-owner-lifetime-quiet-final-read-only`.
The top-level `nas_owner_lifetime_strategy` is exactly one of:

```text
close-nas-owner-at-cutoff
retain-nas-owner-through-continuity
```

The public builder selector is `--nas-owner-lifetime-strategy`, its inherited
environment counterpart is
`RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_STRATEGY`, and the runner binds
`EXPECTED_NAS_OWNER_LIFETIME_STRATEGY`. V29 fixes the NAS strategy internally
to `reserve-nas-tail-24` and the IMS-link-liveness strategy internally to
`reserve-late-ims-rs-once`; stale public or inherited selectors for either
historical axis are rejected. Both arms therefore retain the exact five-request
NAS prefix, transactions 6 through 30 as local reservations, seven absolute
9-second slots, 15 receive drains, cursor 31, the `C0 + 110,000 ms` clean
liveness drain and packet reservation with no send, and the exact quiet
48-second final observer.

Let `A0` remain the immutable NAS action origin. Both arms complete the slot-6
deadline and the window-end receive drain at `A0 + 63,000 ms`, with at most
100 ms lateness. Before changing owner lifetime they require one additional
common, bounded IMS-WDS nowait drain to be clean. A queued semantic disconnect,
malformed record, receive error, cap exhaustion, clock error, or missed
deadline is pre-treatment invalid and cannot enter either endpoint row.

The control then closes the already-open, already-bound service-3 NAS action
owner exactly once at the cutoff. The treatment leaves that same descriptor
and transaction-31 owner live and quiescent: it sends no request, performs no
user-space read or drain, and projects or retains no raw bytes. Asynchronous
NAS indications may remain queued only in the private kernel/QRTR socket; that
unpumped queue is inseparable from, and part of, the owner-lifetime treatment.
Both enter the same final continuity observer. Immediately after continuity seals as survived,
target-disconnected, or non-target, the treatment closes the retained owner
exactly once. The close is deliberately before the conditional two-slot IMSA
readiness tail, so readiness ownership and scheduling do not enter the causal
axis. An invalid final observer also closes the descriptor but cannot produce
a semantic endpoint. Cleanup remains fail-closed on every earlier path.

The producer compile package is
`EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE`, with exactly one of
`EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF` and
`EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY`.
The existing no-dial, quiet-PRE, PRE-blocker, reserve-tail, and reserve-late-RS
guards remain common. The admitted host projection is exactly:

```text
nas_owner_lifetime_projection=producer-a0-plus63000-clean-wds-close-vs-retain-through-continuity-no-raw-closed-v1
```

This package is also targetless at preprocessing time. The producer default
is `EXPOSE_RUNG17B_PDC_TARGET_SELECTOR=(-1)`, and a v29 package with any other
value is a compile error. The admitted relation is
`pdc_target_selector_contract=compile-time-minus1-call-admission-blocked-v1`;
the separate `pdc_qms_contract=bootstrap-vs-call-admission-v1` remains in
force. Consequently the single `voice_dial_gate` record immediately after the
legacy NAS cutoff and the later `qmi_call_done prerequisites_ok` field are the
same unreassigned producer variable and are both exactly zero in every v29
success transcript.

The reducer command receives ten user arguments after its executable, in this
exact order: experiment, fixed NAS strategy, fixed IMS-link-liveness strategy,
owner-lifetime strategy, bootstrap projection, cellular-done projection,
IMS-link-liveness projection, NAS-order projection, PID1 completion projection,
and owner-lifetime projection. Missing v28 arity is an experiment-contract
failure; a present wrong final projection is a closed projection failure. V28
entry points and its 114-field output remain frozen and cannot accept v29
records or admissions.

The v29 success summary has exactly 123 fields. It inserts these nine fields,
in this order, immediately after the nine existing `ims_link_liveness_*`
fields and before `imsa_final_paired_strategy`:

```text
nas_owner_lifetime_close_at_cutoff_strategy
nas_owner_lifetime_retain_through_continuity_strategy
nas_owner_lifetime_cutoff_terminal
nas_owner_lifetime_deadline_met
nas_owner_lifetime_entry_wds_drains
nas_owner_lifetime_owner_closed_at_cutoff
nas_owner_lifetime_owner_retained_at_cutoff
nas_owner_lifetime_owner_released_after_continuity
nas_owner_lifetime_total_close_calls
```

The close-control tuple is exactly `1/0/1/1/1/1/0/0/1`; the retain-treatment
tuple is exactly `0/1/1/1/1/0/1/1/1`. The producer status map is complete 0,
infrastructure-invalid 1, pretreatment-semantic-loss 2, and not-attempted 3.
`nas_owner_lifetime_status` appears immediately after
`ims_link_liveness_status` in both the guarded cellular-invalid marker and
`qmi_cellular_done`. The reducer must join the cutoff record, the sealed
continuity result, the treatment's release record, that status, and conditional
readiness order before emitting a 123-field success projection.

The cutoff success record is ordered exactly as follows. `cutoff_status=0`
means only that this cutoff sub-action completed; the overall
`nas_owner_lifetime_status` remains not-attempted 3 until the post-continuity
release completes:

```text
nas_owner_lifetime phase=cutoff-terminal strategy slot boundary result cutoff_status nas_requests_sent nas_responses nas_transactions_reserved nas_slots_completed nas_drain_checkpoints nas_next_transaction ims_wds_next_transaction imsa_next_transaction action_origin_age_ms action_deadline_ms deadline_met entry_wds_drains owner_closed_at_cutoff owner_retained_at_cutoff
```

Its values are slot 7, boundary `cutoff-action`, result `complete`, cutoff
status 0, fixed progress `5/5/25/7/15/31/8/3`, age/deadline `63000/100`, and
deadline/drain `1/1`. Its next synchronous parent record is the existing NAS
cutoff record after discarding any valid asynchronous syshealth records.
The close arm ends with closed/retained `1/0`; the retain arm ends with `0/1`.
After the continuity terminal or invalid record and before any conditional
readiness record, the success release record is ordered exactly:

```text
nas_owner_lifetime phase=continuity-release strategy boundary result owner_lifetime_status owner_released_after_continuity total_close_calls
```

It uses boundary `continuity-release`, result `complete`, overall status 0,
released-after-continuity 0 or 1 by arm, and total close calls 1.

The bounded forked syshealth child shares the producer's stdout descriptor, so
after launch a state-valid child record may appear between any consecutive
synchronous parent records. This includes cutoff-terminal to NAS cutoff, NAS
cutoff to voice gate, continuity, owner release, before or between conditional
readiness records, and before parent teardown on a target or non-target
endpoint. The reducer validates the closed setup/published/message/terminal
syshealth grammar, monotonic handled count, and terminality, then discards its
dynamic fields before checking semantic parent order. After the parent stops
and reaps the child, no further child record is possible: an optional
cellular-fixed marker is directly adjacent to `qmi_cellular_done`, which is
directly adjacent to `qmi_call_done`. Thus the ordering above describes
synchronous owner and readiness actions, not an impossible global raw-line
adjacency, and no syshealth payload or dynamic identifier enters the public
projection.

The terminal `qmi_cellular_done syshealth` value is 0 only after a normal
child `done` relation and successful reap; value 1 denotes a non-done child or
parent-stop failure, including source-valid silent child-bootstrap failure.
An already preserved liveness, owner, or continuity failure keeps its earlier
marker and precedence even if this later syshealth value is 1. A new
cellular-fixed `syshealth` marker is emitted only when no earlier projection
exists and the stop/join failure is itself authoritative. The producer's
terminal process result includes `syshealth`, so that late cellular-fixed path
has the exact buffered-child result `status=1`, never success status 0, and is
published through the closed failure-v9 receipt.

A parent `syshealth result=fork-failed` record is the source-valid alternate
start with no launched child or stop phase. It may still progress through the
owner action, but `bootstrap_syshealth_ok=false` forces the continuity observer
to an infrastructure-invalid endpoint. Successful owner release then exposes
that held structured continuity-invalid receipt. Combining the no-child fork
path with a later owner-invalid marker/QMI chain is instead rejected as
code-only owner order; the earlier syshealth bootstrap failure is never
relabelled as an owner-lifetime failure.

The raw invalid record is ordered exactly:

```text
nas_owner_lifetime phase=invalid strategy slot boundary reason failed_check owner_lifetime_status nas_requests_sent nas_responses nas_transactions_reserved nas_slots_completed nas_drain_checkpoints nas_next_transaction ims_wds_next_transaction imsa_next_transaction action_origin_age_ms action_deadline_ms deadline_met entry_wds_drains owner_closed_at_cutoff owner_retained_at_cutoff owner_released_after_continuity total_close_calls
```

Every invalid row has fixed progress `5/5/25/7/15/31/8/3` and fixed
age/deadline `63000/100`. The following exhaustive 19 arm-expanded rows
(nine close, ten retain) are the arm realizations of exactly 13 semantic
source categories. Their final
tuple is `(deadline_met, entry_wds_drains,
owner_closed_at_cutoff, owner_retained_at_cutoff,
owner_released_after_continuity, total_close_calls)`:

| Arm | Slot / boundary | Reason / failed check | Status | Final tuple |
| --- | --- | --- | --- | --- |
| close | 7 / cutoff-action | internal-contract / terminal-progress | 1 | 0/0/0/0/0/0 |
| close | 7 / cutoff-action | clock-invalid / action-origin | 1 | 0/0/0/0/0/0 |
| close | 7 / cutoff-action | deadline-missed / action-deadline | 1 | 0/0/0/0/0/0 |
| close | 7 / cutoff-action | wds-drain-invalid / entry-wds-drain | 1 | 0/0/0/0/0/0 |
| close | 7 / cutoff-action | wds-continuity-loss / entry-wds-continuity | 2 | 0/1/0/0/0/0 |
| close | 7 / cutoff-action | deadline-missed / action-deadline | 1 | 0/1/0/0/0/0 |
| close | 7 / cutoff-action | owner-close-failed / owner-action | 1 | 0/1/0/0/0/1 |
| close | 7 / cutoff-action | deadline-missed / action-deadline | 1 | 0/1/1/0/0/1 |
| close | -1 / continuity-release | internal-contract / continuity-release | 1 | 1/1/1/0/0/1 |
| retain | 7 / cutoff-action | internal-contract / terminal-progress | 1 | 0/0/0/0/0/0 |
| retain | 7 / cutoff-action | clock-invalid / action-origin | 1 | 0/0/0/0/0/0 |
| retain | 7 / cutoff-action | deadline-missed / action-deadline | 1 | 0/0/0/0/0/0 |
| retain | 7 / cutoff-action | wds-drain-invalid / entry-wds-drain | 1 | 0/0/0/0/0/0 |
| retain | 7 / cutoff-action | wds-continuity-loss / entry-wds-continuity | 2 | 0/1/0/0/0/0 |
| retain | 7 / cutoff-action | deadline-missed / action-deadline | 1 | 0/1/0/0/0/0 |
| retain | 7 / cutoff-action | internal-contract / owner-action | 1 | 0/1/0/0/0/0 |
| retain | 7 / cutoff-action | deadline-missed / action-deadline | 1 | 0/1/0/1/0/0 |
| retain | -1 / continuity-release | internal-contract / continuity-release | 1 | 1/1/0/1/0/0 |
| retain | -1 / continuity-release | owner-close-failed / continuity-release | 1 | 1/1/0/1/0/1 |

Both WDS rows require their exact semantically adjacent, after discarding any
valid asynchronous syshealth-child records,
`ims_wds ... phase=nas-owner-lifetime attempt=7 boundary=cutoff-action`
predecessor: the drain row joins the infrastructure-invalid WDS tuple and the
continuity row joins the semantic WDS-continuity tuple. Only the latter has
owner status 2. The public structured code is
`nas_owner_lifetime_invalid`; its detail fields are exactly `boundary reason
failed_check`. Progress, descriptor values, queued indication bytes, errno,
and timestamps are validated and discarded. The public seven close-arm and
eight retain-arm triples are exactly:

| Arm | Admitted public triples |
| --- | --- |
| close | `cutoff-action/internal-contract/terminal-progress`; `cutoff-action/clock-invalid/action-origin`; `cutoff-action/deadline-missed/action-deadline`; `cutoff-action/wds-drain-invalid/entry-wds-drain`; `cutoff-action/wds-continuity-loss/entry-wds-continuity`; `cutoff-action/owner-close-failed/owner-action`; `continuity-release/internal-contract/continuity-release` |
| retain | `cutoff-action/internal-contract/terminal-progress`; `cutoff-action/clock-invalid/action-origin`; `cutoff-action/deadline-missed/action-deadline`; `cutoff-action/wds-drain-invalid/entry-wds-drain`; `cutoff-action/wds-continuity-loss/entry-wds-continuity`; `cutoff-action/internal-contract/owner-action`; `continuity-release/internal-contract/continuity-release`; `continuity-release/owner-close-failed/continuity-release` |

The cellular failure projection advances to
`producer-marker-joined-closed-first-gate-pre-entry-blocker-ims-link-liveness-nas-owner-lifetime-no-raw-v4`.
Its family remains `nas-auto-register-cellular-done-invalid-v1`; its exact
order literal is `cellular-done-invalid-20-field-order-v4`, count 20, and
field order is:

```text
strategy failed_gate pre_window_entry_blocker action_state action_slots_completed continuity_state continuity_result readiness_slots_completed dms_success imsa_pre_window_status post_general_wds_success nas_action_status ims_link_liveness_status nas_owner_lifetime_status nas_continuity_status nas_readiness_status nas_serving_observation nas_legacy_registration_one expected_nas_legacy_registration_one cellular_fixed_failure
```

Owner failures use internal gate `nas-owner-lifetime` with `owner-cutoff` or
`owner-release` and are published only as the dedicated owner-invalid family.
A later cellular-fixed failure after successful release instead uses
`owner-release` and owner status 0. Continuity failure plus successful owner
release preserves the structured continuity-invalid error; a retained-owner
close failure at continuity release supersedes that held error with structured
owner-invalid. The earlier voice gate remains exactly 0 on both paths.

Receipt schemas advance together. Launch and failure use
`nclear-rung17b-ims-diagnostic-launch-v9` and
`nclear-rung17b-ims-diagnostic-failure-v9`; each binds the selected owner
strategy and nine `expected_nas_owner_lifetime_*` tuple fields, never a
fabricated observed status. Success uses result-v12, binds observed owner
status 0 and the nine observed summary fields, and joins them to those expected
values. The exact typed relation is
`nas_owner_lifetime_receipt_projection=launch-failure-selected-strategy-expected-nine-success-observed-status-nine-v1`.

The typed safety relation is:

```text
nas_owner_lifetime_causal_target=strict-persistent-ims-wds-disconnect-after-a0-plus63000-through-fixed-final-continuity-v1
nas_owner_lifetime_treatment=retain-already-bound-secondary-nas-owner-through-continuity-v1
nas_owner_lifetime_action_offset_ms=63000
nas_owner_lifetime_action_deadline_ms=100
nas_owner_lifetime_entry_wds_drains=1
nas_owner_lifetime_entry_wds_required_clean=1
nas_owner_lifetime_explicit_nas_request_delta=0
nas_owner_lifetime_explicit_nas_response_delta=0
nas_owner_lifetime_nas_receive_pump_delta=0
nas_owner_lifetime_nas_transaction_delta=0
nas_owner_lifetime_ims_link_liveness_packet_delta=0
nas_owner_lifetime_final_observer_role=fixed-common-primary-endpoint-observer-v1
nas_owner_lifetime_readiness_role=post-primary-conditional-after-common-owner-release-v1
nas_owner_lifetime_total_close_call_delta=0
nas_owner_lifetime_close_boundary_delta=1
nas_owner_lifetime_raw_retention=none
nas_tail_fixed_request_wire_delta=0
nas_tail_fixed_response_wire_delta=0
ims_link_liveness_owner_lifetime_role=fixed-common-before-owner-treatment-v1
pdc_target_selector_contract=compile-time-minus1-call-admission-blocked-v1
runner_launch_receipt_schema=nclear-rung17b-ims-diagnostic-launch-v9
runner_failure_receipt_schema=nclear-rung17b-ims-diagnostic-failure-v9
runner_result_receipt_schema=nclear-rung17b-ims-diagnostic-result-v12
runner_success_summary_field_count=123
nas_owner_lifetime_receipt_projection=launch-failure-selected-strategy-expected-nine-success-observed-status-nine-v1
```

The contract intentionally does not claim total NAS or QRTR wire delta zero.
Changing when the client descriptor is closed changes the modem/client-release
lifetime and is the treatment. It claims only that no additional explicit QMI
request/response, receive pump, or application packet is introduced.

Images 163 and 164 are fresh producer builds. Image 163 is the
`close-nas-owner-at-cutoff` control and Image 164 is the
`retain-nas-owner-through-continuity` treatment. Both must be built, admitted,
privately sealed, and independently audited before Image 163 runs. Only a
valid target disconnect or survival plus durable exact-stock restoration
releases Image 164:

| Image 163 close result | Image 164 retain result | Permitted interpretation |
| --- | --- | --- |
| target disconnect | survival | retaining the extra NAS owner was sufficient to preserve this endpoint under this exact schedule; inspect the already sealed readiness result without claiming general sufficiency |
| target disconnect | target disconnect | retention was not sufficient to preserve the endpoint and cutoff close was not necessary for the observed disconnect; advance to the accepted second same-owner IMS WDS Start discriminator below |
| survival | target disconnect | retention has an adverse matched association; stop before readiness or call work |
| survival | survival | the close control already survived, so retention is not shown necessary within this horizon |
| either valid semantic arm | non-target | descriptive only; no target causal claim |
| either arm invalid or stock restoration unproved | not run/ignore | invalid pair; stop without retry or reinterpretation |

###### Actual v29 pair outcome

Image 163 ran the close control exactly once from
`/home/ccheever/n-clear-rung17b-ims-diagnostic-163-v29-close-nas-owner-at-cutoff/runs/20260820T181933Z.nclear-ims.Viw9bs`.
Its admission SHA-256 was
`92f930a9312470e837d380508db098c5b295ca1a49650082f7bbf9a18c763643`
and its boot-image SHA-256 was
`7e028a41ce663013932839fe486a4420c7ce1ee21ac9026d33ad1b4fc3d3cc5a`.
Its durable public evidence was:

```text
launch=8ecf477ace35f5d306e94bcd8df93eefbd9508f79386f2e83337fc2efaaaabfe/1670
fastboot=b96c0cb942edd712bf947b45e0ccab8767bd1af2da648b58140dbdf3e72adf00/164
summary=34b337c0af05012ade681c16970e20f806042155635a0a61d79dabb889ef1878/4235
result=f2a06738115bae12e7716f3cb63a77d2fbde5867d53f62ea3c76616ec8cc30c7/2943
LATEST=c6b78cec9dd3253b2f6436e96b7784379732df3e15b194b479c7eae6ee3721bc/120
```

It ended `primary-disconnect-observed`, with boundary/status/final-age/final-
slots/final-WDS-drains exactly `3/3/4/3/7`, owner status 0, the exact close
tuple `1/0/1/1/1/1/0/0/1`, no call, no credit, no raw retention, and durable
exact-stock restoration. That valid target endpoint released the sealed mate.

Image 164 then ran the retain treatment exactly once from
`/home/ccheever/n-clear-rung17b-ims-diagnostic-164-v29-retain-nas-owner-through-continuity/runs/20260820T183455Z.nclear-ims.apUzTX`.
Its admission SHA-256 was
`cb2fd3facaef7cf96028659968d3938267edfb362272fda136ea1a67f34b278d`
and its boot-image SHA-256 was
`f15e125763fc68b800cc2b0f2347cbfe7fcb4c63df88b9e1a90976dc4f804d2d`.
Its durable public evidence was:

```text
launch=1f8507fc822c2f7e744833d453ccbb0b8bc3ffa10aa8d2262508674b2d62799e/1680
fastboot=d44c88d726dc070b21092dc2297ac25b434bb0bb71813951db77622c8be0960d/164
summary=9bbd124e479169d54dbebbdc30cdf81a54718e51a8a7cbf84a01f390a865bd10/4235
result=9dda78a54c806eb71cdd83f15e3048bd9b206c852235379fd00d263fdb1748de/2953
LATEST=9a5a66073dd82f80dc0cbf50ead923e69a51d8d4922ceafab0cf58c2e89c99f0/130
```

It also ended `primary-disconnect-observed`, with the identical endpoint tuple
`3/3/4/3/7`, owner status 0, the exact retain tuple
`0/1/1/1/1/0/1/1/1`, no call, no credit, no raw retention, and durable
exact-stock restoration. `LATEST_FAILURE` was absent for both arms. The two
123-field summaries share exactly 117 fields. The exact six treatment-field
differences are legacy `nas_auto_register_owner_closed`, the two owner strategy
bits, `owner_closed_at_cutoff`, `owner_retained_at_cutoff`, and
`owner_released_after_continuity`; cutoff-terminal, deadline, entry drain, and
total-close-call facts are common.

This occupies the target-disconnect/target-disconnect row. Retaining the
already-open diagnostic NAS owner through sealed continuity was not sufficient
to preserve this endpoint, and cutoff close was not necessary for the observed
disconnect under this exact one-run-per-arm schedule. This rules out only that
bounded owner-lifetime treatment as a rescue. It does not establish general
owner-lifetime equivalence, timing independence, a disconnect mechanism,
registration or readiness behavior, callability, audio, or rung credit;
readiness was downstream, conditional, and not reached.

No row establishes general owner equivalence, the exact disconnect time or
cause, IMS registration, readiness, callability, audio, or rung-17b credit.
No call is permitted until continuity and readiness independently pass. This
section specifies source and host contracts only; it authorizes no build,
seal, transfer, boot, device access, retry, or call by itself.

##### v30 A0+46000 accepted second same-owner IMS WDS Start discriminator

The valid v29 target/target pair advances to the smallest explicit IMS-bearer
action: reserve a second Start Network transaction locally, or send that exact
second Start once through the already-open IMS WDS owner and require its
response to be accepted. This is not a Stop/Start experiment and it does not
claim lease refresh, renewal, recovery, or reacquisition. A `NO_EFFECT`
response is invalid, not evidence that the treatment was accepted. Stop then
Start remains a contingent later discriminator only if this smaller pair does
not preserve the endpoint.

The canonical schema is
`nclear-rung17b-ims-diagnostic-admission-v30` and the only admitted experiment
is
`ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-quiet-final-read-only`.
V30 fixes all prior causal axes to `reserve-nas-tail-24`,
`reserve-late-ims-rs-once`, and `close-nas-owner-at-cutoff`. Its sole public
strategy selector is `ims_wds_second_start_strategy`, exactly one of:

```text
reserve-second-same-owner-ims-wds-start
send-second-same-owner-ims-wds-start-once
```

The builder flag is `--ims-wds-second-start-strategy`, the inherited
environment name is `RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY`, and
the runner binds `EXPECTED_IMS_WDS_SECOND_START_STRATEGY`. The producer
package is `EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE` with
exactly one of suffixes `_RESERVE` and `_SEND_ONCE`. Stale public or inherited
selectors for the fixed NAS-tail, IMS-link-liveness, or owner-lifetime axes are
rejected. The targetless PDC compile contract remains in force, so both the
voice gate and `qmi_call_done prerequisites_ok` remain the same exact zero.

Let `A0` retain its v29 meaning. The action begins at `A0 + 46,000 ms`, after
the slot-5 RX cutoff and before the existing slot-5 terminal record. Entry
progress is exactly NAS requests/responses/reservations/completed-slots/drains/
next-transaction `5/5/21/5/12/27`, IMS-WDS next transaction 8, and IMSA next
transaction 3. One clean bounded WDS drain is required before the action. The
send arm must submit by `P + 100 ms`, pumps the fixed response window through
`P + 900 ms`, and both arms perform one clean post-action WDS drain and publish
their terminal by `P + 1,000 ms`. Both then resume the unchanged slot schedule
at `A0 + 54,000 ms` and perform the common v29 NAS-owner close at
`A0 + 63,000 ms`.

Both arms use the same retained IMS WDS owner: mux 2, subscription 2, IPv6
family 6. The action transaction is 8 and both arms finish at cursor 9. The
reserve arm advances transaction 8 locally without constructing or sending a
request. The send arm constructs exactly message `0x0020` with this ordered
four-TLV body:

```text
0x19=family6
0x31=profile3gpp1
0x32=profile3gpp2-ff
0x35=call-type1
```

It sends that request once and accepts only QMI result 0 with exactly one
nonzero packet-data handle. The handle value is validated and discarded. No
owner, client, Stop request, link setting, NAS request, IMSA request, Router
Solicitation, or application packet is added. The pair deltas are one explicit
QMI request and response, minus one local transaction reservation, and zero
final transaction delta. All pre-action, action-window, and post-action WDS
observations must be clean and must contain no continuity transition. Any
cleanly parsed transition before the second-Start terminal is structured
semantic-invalid status 2 and cannot receive endpoint or release credit.

The exact admitted host fact is:

```text
ims_wds_second_start_projection=same-owner-tx8-reserve-vs-accepted-start-a0-plus46000-two-drains-no-raw-closed-v1
```

It is the reducer's twelfth and final user argument. The full order after the
executable is experiment, fixed NAS strategy, fixed IMS-link-liveness
strategy, fixed owner-lifetime strategy, selected second-Start strategy,
bootstrap projection, cellular-done projection, liveness projection,
NAS-order projection, PID1-tail projection, owner-lifetime projection, and
second-Start projection. Thus public `argc` is 13. Missing v29 arity is an
`experiment_contract` failure; a present wrong final projection is
`nas_primary_projection_invalid`. Frozen v29 entry points remain available
internally, but v29 admission, arity, markers, selectors, and receipts cannot
be reinterpreted as v30.

The exact success terminal record order is:

```text
ims_wds_second_start phase=terminal strategy slot boundary result second_start_status nas_requests_sent nas_responses nas_transactions_reserved nas_slots_completed nas_drain_checkpoints nas_next_transaction ims_wds_next_transaction imsa_next_transaction action_origin_offset_ms send_deadline_ms response_window_ms action_deadline_ms deadline_met wds_drains transactions_reserved requests_sent response_successes accepted
```

It has slot 5, boundary `action-terminal`, result `complete`, status 0, fixed
NAS progress `5/5/21/5/12/27`, WDS/IMSA cursors `9/3`, timing
`46000/100/900/1000`, deadline met 1, and two clean drains. The reserve tail is
`transactions_reserved/requests_sent/response_successes/accepted=1/0/0/0`;
the send tail is `0/1/1/1`. The nine corresponding success fields are inserted
after the nine `nas_owner_lifetime_*` fields and before `imsa_final_*`:

```text
ims_wds_second_start_reserve_strategy
ims_wds_second_start_send_strategy
ims_wds_second_start_terminal
ims_wds_second_start_deadline_met
ims_wds_second_start_wds_drains
ims_wds_second_start_transactions_reserved
ims_wds_second_start_requests_sent
ims_wds_second_start_response_successes
ims_wds_second_start_accepted
```

The exact tuples are reserve `1/0/1/1/2/1/0/0/0` and send
`0/1/1/1/2/0/1/1/1`. `accepted=1` means only that this exact second request
received the closed accepted response above. It never means renewed,
refreshed, preserved, or reacquired. `V30_OUTPUT_ORDER` contains exactly 132
fields and preserves all 123 v29 meanings and positions.

The status domain is complete 0, infrastructure-invalid 1,
semantic-continuity-loss-invalid 2, and not-attempted 3. The cellular marker
and `qmi_cellular_done` insert `ims_wds_second_start_status` immediately after
`nas_owner_lifetime_status`. All pre-action failures carry second-Start status
3. A dedicated second-Start failure uses gate and action state
`ims-wds-second-start`, five completed action slots, owner status 3,
continuity `before-entry/absent`, readiness zero, and second-Start status 1 or
2. Later owner, continuity, readiness, and cellular-fixed paths require a
successful terminal and second-Start status 0.

The cellular projection advances to
`producer-marker-joined-closed-first-gate-pre-entry-blocker-ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-no-raw-v5`;
the terminal projection is the same literal without the leading
`producer-marker-joined-`. The family remains
`nas-auto-register-cellular-done-invalid-v1`, the order literal is
`cellular-done-invalid-21-field-order-v5`, and the exact 21 fields are:

```text
strategy failed_gate pre_window_entry_blocker action_state action_slots_completed continuity_state continuity_result readiness_slots_completed dms_success imsa_pre_window_status post_general_wds_success nas_action_status ims_link_liveness_status nas_owner_lifetime_status ims_wds_second_start_status nas_continuity_status nas_readiness_status nas_serving_observation nas_legacy_registration_one expected_nas_legacy_registration_one cellular_fixed_failure
```

Valid asynchronous syshealth-child records may still interleave any two
synchronous parent records. Reducer order below is semantic parent order after
validating and discarding that closed child grammar. The private WDS record
required by every entry/exit drain or continuity failure is preserved across
such interleaving. Missing, duplicate, arbitrary, wrong-state, or wrong-
boundary predecessors fail closed. Once the parent has stopped and reaped the
child, an optional cellular-fixed marker remains directly adjacent to
`qmi_cellular_done`, and that record remains directly adjacent to
`qmi_call_done`.

The raw invalid record order is:

```text
ims_wds_second_start phase=invalid strategy slot boundary reason failed_check second_start_status nas_requests_sent nas_responses nas_transactions_reserved nas_slots_completed nas_drain_checkpoints nas_next_transaction ims_wds_next_transaction imsa_next_transaction action_origin_offset_ms send_deadline_ms response_window_ms action_deadline_ms deadline_met wds_drains transactions_reserved requests_sent response_successes accepted
```

All rows have slot 5, fixed NAS progress `5/5/21/5/12/27`, IMSA cursor 3,
timing `46000/100/900/1000`, and deadline-met 0. In the table below the final
tuple is `(ims_wds_next_transaction, wds_drains, transactions_reserved,
requests_sent, response_successes, accepted)`. These exact 31 rows are the
complete arm-expanded raw union: reserve has 12 and send has 19.

| Arm | Boundary | Reason / failed check | Status | Final tuple |
| --- | --- | --- | --- | --- |
| reserve | `action-entry` | `internal-contract` / `action-entry` | 1 | `8/0/0/0/0/0` |
| send | `action-entry` | `internal-contract` / `action-entry` | 1 | `8/0/0/0/0/0` |
| reserve | `action-entry` | `clock-invalid` / `action-origin` | 1 | `8/0/0/0/0/0` |
| send | `action-entry` | `clock-invalid` / `action-origin` | 1 | `8/0/0/0/0/0` |
| reserve | `action-entry` | `deadline-missed` / `send-deadline` | 1 | `8/0/0/0/0/0` |
| reserve | `action-entry` | `deadline-missed` / `send-deadline` | 1 | `8/1/0/0/0/0` |
| send | `action-entry` | `deadline-missed` / `send-deadline` | 1 | `8/0/0/0/0/0` |
| send | `action-entry` | `deadline-missed` / `send-deadline` | 1 | `8/1/0/0/0/0` |
| reserve | `action-entry` | `wds-drain-invalid` / `entry-wds-drain` | 1 | `8/0/0/0/0/0` |
| send | `action-entry` | `wds-drain-invalid` / `entry-wds-drain` | 1 | `8/0/0/0/0/0` |
| reserve | `action-entry` | `wds-continuity-loss` / `entry-wds-continuity` | 2 | `8/1/0/0/0/0` |
| send | `action-entry` | `wds-continuity-loss` / `entry-wds-continuity` | 2 | `8/1/0/0/0/0` |
| reserve | `action-entry` | `internal-contract` / `start-reserve` | 1 | `8/1/0/0/0/0` |
| reserve | `action-window` | `wds-pump-invalid` / `action-window-rx` | 1 | `9/1/1/0/0/0` |
| reserve | `action-window` | `wds-continuity-loss` / `action-window-continuity` | 2 | `9/1/1/0/0/0` |
| reserve | `action-terminal` | `wds-drain-invalid` / `exit-wds-drain` | 1 | `9/1/1/0/0/0` |
| reserve | `action-terminal` | `wds-continuity-loss` / `exit-wds-continuity` | 2 | `9/2/1/0/0/0` |
| reserve | `action-terminal` | `deadline-missed` / `action-deadline` | 1 | `9/2/1/0/0/0` |
| send | `action-entry` | `internal-contract` / `start-request` | 1 | `8/1/0/0/0/0` |
| send | `action-entry` | `start-send-failed` / `start-send` | 1 | `9/1/0/0/0/0` |
| send | `action-window` | `wds-pump-invalid` / `action-window-rx` | 1 | `9/1/0/1/0/0` |
| send | `action-window` | `wds-pump-invalid` / `action-window-rx` | 1 | `9/1/0/1/1/1` |
| send | `action-window` | `wds-continuity-loss` / `action-window-continuity` | 2 | `9/1/0/1/0/0` |
| send | `action-window` | `wds-continuity-loss` / `action-window-continuity` | 2 | `9/1/0/1/1/1` |
| send | `action-window` | `deadline-missed` / `start-response-deadline` | 1 | `9/1/0/1/0/0` |
| send | `action-window` | `start-response-invalid` / `start-response` | 1 | `9/1/0/1/0/0` |
| send | `action-window` | `start-rejected` / `start-result` | 1 | `9/1/0/1/0/0` |
| send | `action-window` | `start-response-invalid` / `start-handle` | 1 | `9/1/0/1/0/0` |
| send | `action-terminal` | `wds-drain-invalid` / `exit-wds-drain` | 1 | `9/1/0/1/1/1` |
| send | `action-terminal` | `wds-continuity-loss` / `exit-wds-continuity` | 2 | `9/2/0/1/1/1` |
| send | `action-terminal` | `deadline-missed` / `action-deadline` | 1 | `9/2/0/1/1/1` |

Every `wds-drain-invalid` and `wds-continuity-loss` row requires its exact
private `ims_wds ... phase=ims-wds-second-start` predecessor in semantic
parent order after discarding valid asynchronous syshealth-child records.
That includes clean-observation transport, peer, and wire failures at both the
entry and exit drains: the producer emits the closed infrastructure predecessor
before the public invalid row even when the observation itself was not
malformed. Semantic transitions use the corresponding continuity predecessor.
A missing, duplicated, arbitrary, wrong-phase, wrong-boundary, or wrong-status
predecessor is rejected. Its bounded transport detail is validated and then
discarded.

The dedicated public code is `ims_wds_second_start_invalid`; its ordered detail
fields are exactly `boundary reason failed_check`. The finite public relation
is the projection of the 31 raw rows above, not a Cartesian product. Reserve
admits exactly 11 triples and send exactly 16:

| Arm | Admitted public triples |
| --- | --- |
| reserve | `action-entry/internal-contract/action-entry`; `action-entry/clock-invalid/action-origin`; `action-entry/deadline-missed/send-deadline`; `action-entry/wds-drain-invalid/entry-wds-drain`; `action-entry/wds-continuity-loss/entry-wds-continuity`; `action-entry/internal-contract/start-reserve`; `action-window/wds-pump-invalid/action-window-rx`; `action-window/wds-continuity-loss/action-window-continuity`; `action-terminal/wds-drain-invalid/exit-wds-drain`; `action-terminal/wds-continuity-loss/exit-wds-continuity`; `action-terminal/deadline-missed/action-deadline` |
| send | `action-entry/internal-contract/action-entry`; `action-entry/clock-invalid/action-origin`; `action-entry/deadline-missed/send-deadline`; `action-entry/wds-drain-invalid/entry-wds-drain`; `action-entry/wds-continuity-loss/entry-wds-continuity`; `action-entry/internal-contract/start-request`; `action-entry/start-send-failed/start-send`; `action-window/wds-pump-invalid/action-window-rx`; `action-window/wds-continuity-loss/action-window-continuity`; `action-window/deadline-missed/start-response-deadline`; `action-window/start-response-invalid/start-response`; `action-window/start-rejected/start-result`; `action-window/start-response-invalid/start-handle`; `action-terminal/wds-drain-invalid/exit-wds-drain`; `action-terminal/wds-continuity-loss/exit-wds-continuity`; `action-terminal/deadline-missed/action-deadline` |

The same action changes the source-reachable IMS-WDS cursor in the generic NAS
invalid family. V30 ordinary failures retain cursor 8 before the second-Start
terminal, including slot 5 through `rx-cutoff`. After the exact terminal they
require cursor 9: at credited slot 5 only `slot-end` deadline or transaction
failure is reachable; all credited slot-6 phases and the slot-7 `window-end`
phase are likewise cursor 9. V29 remains cursor 8 and is parsed through its own
frozen grammar.

Two defensive transaction guards have a deliberately narrower existential
normalization. They require active action state, NAS status 1, reason and failed
check `transaction/transaction`, emitted `owner_closed=1`, and exactly one of:

```text
second-Start before, credited slot 5, record slot 5/rx-cutoff
second-Start terminal, credited slot 7, record slot 7/window-end
```

The slot-5 pre-close predicate is the exact tuple
`5/5/21/5/12/legacy0/owner_closed0/WDS-drain1/IMSA-drain1/NAS27/WDS8/IMSA3`
with indications at most 64. The slot-7 predicate is
`5/5/25/7/15/legacy0/owner_closed0/WDS-drain1/IMSA-drain1/NAS31/WDS9/IMSA3`
with the same indication bound. The reporter closes the owner and therefore
normalizes only `owner_closed:=1`; every other bounded mismatch is printed
unchanged. A nominal-looking printed row is reachable only as the image of the
sole pre-close `owner_closed=1` mismatch, not through a broad nominal-row
exception. The admitted schedule domains remain NAS cursor 1..31, WDS cursor
8 or 9, and IMSA cursor 3. Values 32, 10, or 4 are shape failures, as are all
other out-of-domain counters. No out-of-domain defensive value enters
structured detail; within-domain actual progress remains visible only in the
existing closed NAS-invalid field order.

Receipts advance as one versioned join. Launch and failure use
`nclear-rung17b-ims-diagnostic-launch-v10` and
`nclear-rung17b-ims-diagnostic-failure-v10`. Each binds the selected
`ims_wds_second_start_strategy` and these nine explicitly expected fields:

```text
expected_ims_wds_second_start_reserve_strategy
expected_ims_wds_second_start_send_strategy
expected_ims_wds_second_start_terminal
expected_ims_wds_second_start_deadline_met
expected_ims_wds_second_start_wds_drains
expected_ims_wds_second_start_transactions_reserved
expected_ims_wds_second_start_requests_sent
expected_ims_wds_second_start_response_successes
expected_ims_wds_second_start_accepted
```

Failure-v10 does not fabricate an observed status or tuple: the reducer code
and exact closed detail remain the authoritative observation. Success uses
`nclear-rung17b-ims-diagnostic-result-v13`; it binds the selected strategy,
observed `ims_wds_second_start_status=0`, and the nine unprefixed observed
summary fields, then joins every value to the launch expectations. Old receipt
schemas and cross-version field sets are rejected. The exact typed relation is
`ims_wds_second_start_receipt_projection=launch-failure-selected-strategy-expected-nine-success-observed-status-nine-v1`.

The v30-specific and corrected fixed-axis safety facts are:

```text
ims_link_liveness_second_start_role=fixed-common-before-second-start-treatment-v1
ims_link_liveness_final_observer_role=fixed-common-primary-endpoint-observer-after-second-start-v1
ims_wds_second_start_causal_target=strict-persistent-ims-wds-disconnect-after-action-terminal-through-fixed-final-continuity-v1
ims_wds_second_start_treatment=accepted-second-same-owner-ims-wds-start-once-v1
ims_wds_second_start_action_offset_ms=46000
ims_wds_second_start_send_deadline_ms=100
ims_wds_second_start_response_window_ms=900
ims_wds_second_start_action_deadline_ms=1000
ims_wds_second_start_nas_slot=5
ims_wds_second_start_entry_wds_drains=1
ims_wds_second_start_exit_wds_drains=1
ims_wds_second_start_drains_required_clean=1
ims_wds_second_start_mux_id=2
ims_wds_second_start_subscription_id=2
ims_wds_second_start_ip_family=6
ims_wds_second_start_message_id=0x0020
ims_wds_second_start_transaction=8
ims_wds_second_start_next_transaction=9
ims_wds_second_start_request_tlv_order=0x19-family6-0x31-profile3gpp1-0x32-profile3gpp2-ff-0x35-call-type1-v1
ims_wds_second_start_accepted_response_contract=qmi-result0-exact-sole-nonzero-handle-value-discarded-v1
ims_wds_second_start_no_effect_contract=invalid-not-accepted-v1
ims_wds_second_start_transition_contract=clean-pre-window-post-wds-no-continuity-transition-v1
ims_wds_second_start_owner_delta=0
ims_wds_second_start_new_client_delta=0
ims_wds_second_start_stop_request_delta=0
ims_wds_second_start_link_configuration_delta=0
ims_wds_second_start_nas_request_delta=0
ims_wds_second_start_imsa_request_delta=0
ims_wds_second_start_router_solicitation_delta=0
ims_wds_second_start_explicit_request_delta=1
ims_wds_second_start_explicit_response_delta=1
ims_wds_second_start_reservation_delta=-1
ims_wds_second_start_transaction_delta=0
ims_wds_second_start_status_contract=complete0-infrastructure-invalid1-semantic-continuity-loss-invalid2-not-attempted3-v1
ims_wds_second_start_status_field_position=after-nas-owner-lifetime-status-v1
ims_wds_second_start_raw_retention=none
continuity_primary_endpoint=persistent-strict-disconnected-after-second-start-terminal-through-final-v1
pdc_target_selector_contract=compile-time-minus1-call-admission-blocked-v1
runner_launch_receipt_schema=nclear-rung17b-ims-diagnostic-launch-v10
runner_failure_receipt_schema=nclear-rung17b-ims-diagnostic-failure-v10
runner_result_receipt_schema=nclear-rung17b-ims-diagnostic-result-v13
runner_success_summary_field_count=132
ims_wds_second_start_receipt_projection=launch-failure-selected-strategy-expected-nine-success-observed-status-nine-v1
```

The role fact above is intentionally not a realized observer-progress delta.
Divergent primary endpoints can end the fixed observer at different slots or
drains. The stale v30 key `ims_link_liveness_final_observer_delta` is not
admitted. Likewise, accepted means only the exact response shape above: no
lease-refresh, renewal, preservation, or reacquisition claim is encoded.

An attempted Image 165 reserve build failed closed before kernel work because
GCC 13 at `-Os` inlined or eliminated the static second-Start helpers from the
disposable proof object. The preprocessed arm counts were correct, but the
proof-only `nm` visibility assertion could not observe them. No boot artifact,
capsule, device run, or semantic arm evidence resulted; Image 166 was not
built, and the consumed Image 165 namespaces remain preserved. This epoch must
not be retried or reinterpreted. The build contract therefore retains the
optimized proof object for the existing liveness-elision check and compiles a
second disposable selector-proof object with `-fno-inline` so the selected
common run/pump helpers and either the reserve-transaction helper or the send
request-builder, one-shot sender, and exact-request validator helpers remain
observable. The preprocessed arm counts and native producer tests retain the
exact request-byte proof. Neither the optimized object nor the production link
command changes, and the runtime producer contract remains unchanged.

Images 167 and 168 are fresh producer builds, not host-only rewraps. The exact
source namespace is
`/home/ccheever/expose-build/nclear-source-ims-wds-second-start-v30-167`; that
exact final and its `.candidate` must both be absent before no-replace staging.
Image 167 is the reserve control and Image 168 is the send-once treatment. Their
exact output labels are:

```text
bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-from-acm163-167
bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-from-acm163-168
```

Their private capsule finals are respectively:

```text
/home/ccheever/expose-build/admissions/nclear-rung17b-ims-diagnostic-167-v30-reserve-second-same-owner-ims-wds-start
/home/ccheever/expose-build/admissions/nclear-rung17b-ims-diagnostic-168-v30-send-second-same-owner-ims-wds-start-once
```

Each capsule final and its exact `.candidate` must be absent before creation.

The capsule contains the canonical admission document plus 12 direct artifact
roles. Across the pair, `qmi_source`, `payload`, `builder`, `runner`, `reducer`,
and `admission_tool` must be byte-identical; `boot_image`, `build_identity`,
`integration_inputs`, `qmi_binary`, `kernel_manifest`, and
`builtin_initramfs_manifest` are arm-derived and must join their own image.
Both capsules must be privately sealed and independently cross-rejected before
any transfer. Image 167 runs first. Only a valid target disconnect or survival
plus durable exact-stock restoration releases Image 168:

| Image 167 reserve result | Image 168 send result | Permitted interpretation |
| --- | --- | --- |
| target disconnect | survival | the exact accepted second Start was sufficient to preserve this endpoint under this schedule; do not call it reacquisition |
| target disconnect | target disconnect | the accepted second Start was not sufficient; Stop-then-Start may be designed as a fresh later discriminator |
| survival | target disconnect | the sent action has an adverse matched association; stop before readiness or call work |
| survival | survival | the reserve control already survived, so the sent action is not shown necessary within this horizon |
| either valid semantic arm | non-target | descriptive only; no target causal claim |
| either arm invalid, including `NO_EFFECT`, or stock restoration unproved | not run/ignore | invalid pair; stop without retry, reinterpretation, or treatment credit |

This section specifies source, reducer, host, build, and release contracts only.
It authorizes no build, seal, transfer, boot, device access, retry, or call by
itself.

The first v30 arm completed at
`/home/ccheever/n-clear-rung17b-ims-diagnostic-167-v30-reserve-second-same-owner-ims-wds-start/runs/20260820T222459Z.nclear-ims.YC5FPO`.
Its exact 132-field summary and result reported
`primary-disconnect-observed`, second-Start status 0, the admitted reserve tuple
`1/0/1/1/2/1/0/0/0`, and endpoint boundary/status/final-age/slots/drains
`2/3/4/3/6`. Exact stock was restored and proved.

The second arm did not produce a semantic result. Its sole run was
`/home/ccheever/n-clear-rung17b-ims-diagnostic-168-v30-send-second-same-owner-ims-wds-start-once/runs/20260820T224746Z.nclear-ims.DJDjI5`.
The runner returned 1 after the privacy-filtered reducer emitted exactly:

```text
native IMS diagnostic reduction failed code=ims_wds_second_start_order
```

The launch receipt was
`9ff749e522340ad2335fcc43684bb6b4abce3426f396db4fb78af76513c5fefc/2198`,
the fastboot receipt was
`ac6c90392398e183496fac4ef50dc3ed56b8cf3a4b6fc9befc5c91533db3fa51/164`,
the reducer-status receipt was
`ef1b97845c57891508e2bd695e84c5840c96243814ace331036fb19318c4f580/71`,
and the empty summary had SHA-256
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
and size 0. Failure-v10 was durably published as
`0213452c6123a09b11c4b42d0a04b2a7cb921510fbcb4d49e6c56eb9912d673a/2679`
with primary/final/ACM/reducer statuses `1/1/13/1`, validation `closed`, child
outcome `reducer-closed-acm-auxiliary-failure`, and stock state
`restored-and-proved`. `LATEST` was absent; `LATEST_FAILURE` was
`4df911e32e71b7b74d6680c552f0c0c16b72118b49aed1fa7a4a163fc31aa33b/136`.

The send failure arrived 130.657992 seconds after its fastboot receipt; the
reserve summary arrived 174.464314 seconds after its fastboot receipt. That
timing localizes the send failure to the slot-5 second-Start action boundary,
but it does not identify a packet, response, source branch, or causal outcome.
The v30 fieldless order code cannot distinguish a missing action record from a
rejected terminal/invalid row, a private WDS-predecessor relation, or a later
parent-order failure. The v30 pair is therefore invalid and supports no
treatment inference, release credit, reinterpretation, or retry.

##### v31 closed IMS-WDS second-Start order checkpoint projection

V31 is a host-only observability repair for that fieldless closure. It does not
change or rebuild the producer, boot image, action, timing, QMI request, raw
capture, or treatment. It deliberately adds no producer fallback. The exact
v30 experiment string remains authoritative so the existing Image 167 and 168
build identities continue to validate:

```text
ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-quiet-final-read-only
```

The reused producer bytes remain SHA-256
`e6dbf9d29e2a5d4af83394ef1028e8bee288b0a5bf553c0d0c45ba0d77f2781d`
for the C source,
`9d3c6cbe8e99709d8dd1a653c11720aa771783c66999336c8a0f5d29d4a98e94`
for the WDS header, and
`5fba728e156018c923842dc26954b19c5554eea3b9ca636ed4330af814ed7cc8`
for the native producer test. Any drift in those bytes, either boot, the exact
experiment, or the v30 treatment contract invalidates the host-only reuse.

The canonical host admission schema advances to
`nclear-rung17b-ims-diagnostic-admission-v31`. It adds exactly this admitted
host fact:

```text
ims_wds_second_start_order_projection=closed-checkpoint-subordinate-error-code-no-raw-v1
```

The value is appended after the v30 second-Start projection as the reducer's
thirteenth and final user argument; the program therefore sees `argc == 14`.
All preceding arguments, including the experiment and selected treatment arm,
retain their v30 values and positions. V30 arity does not silently enable the
structured projection, and v31 rejects a missing, stale, or wrong final value.
Success output remains the exact 132-field `V30_OUTPUT_ORDER`; no success field
or meaning changes.

Only `ims_wds_second_start_order` changes public shape under this admission.
It moves from a v30 fieldless code to a v31 structured code whose exact ordered
detail is `checkpoint subordinate_code`. The complete finite relation contains
these 20 pairs and no Cartesian expansion:

| Checkpoint | Admitted subordinate codes |
| --- | --- |
| `action-await` | `unexpected-parent-record` |
| `action-terminal` | `producer-state`; `strategy-tuple` |
| `action-invalid` | `producer-state`; `row-tuple`; `predecessor-relation` |
| `wds-predecessor` | `producer-state`; `continuity-relation`; `invalid-adjacency` |
| `post-terminal-slot` | `next-parent-record` |
| `invalid-tail` | `voice-gate`; `marker-order`; `buffered-result`; `wlan0-absence`; `payload-done` |
| `cellular-join` | `nonaxis-status`; `marker-state`; `done-relation`; `qmi-status` |
| `terminal-eof` | `incomplete` |

Every pair names a reducer checkpoint and a frozen subordinate error class. It
contains no raw line, packet value, handle, counter, timestamp, or private
transport detail. Bare status, reordered fields, extra fields, unknown pairs,
and cross-version structured status are rejected. In particular,
`action-await/unexpected-parent-record` means only that the next exact-framed
observed non-syshealth parent line arrived while the reducer still awaited the
action record. The line is discarded at that checkpoint without body-specific
validation. The checkpoint cannot distinguish producer reporter self-rejection
from loss or absence in the observed transport, and must not be described as
either cause.

Launch and failure receipts advance to
`nclear-rung17b-ims-diagnostic-launch-v11` and
`nclear-rung17b-ims-diagnostic-failure-v11`; success advances to
`nclear-rung17b-ims-diagnostic-result-v14`. Their selected strategy, expected
nine-field treatment tuple, successful status-0 observed tuple, restoration,
and artifact joins retain the v30 semantics. The admission hash, reducer hash,
runner hash, and new receipt schemas close the added order projection. A
failure receipt still treats the exact structured reducer-status file as the
authoritative observation; it does not fabricate a treatment status or success
tuple.

The existing image identity is intentionally distinct from the new host
admission. The nine reused product roles continue to validate their frozen v30
identity facts, including launch-v10, failure-v10, and result-v13 literals in
the build identity. The v31 admission and runner independently require
launch-v11, failure-v11, and result-v14 for new runtime receipts. Rewriting the
old identity to claim host bytes that did not exist at build time is forbidden;
equally, accepting a v30 admission document as v31 is forbidden.

No builder or product artifact changes. Each host-only capsule reuses exactly
`boot_image`, `build_identity`, `integration_inputs`, `qmi_binary`,
`qmi_source`, `payload`, `builder`, `kernel_manifest`, and
`builtin_initramfs_manifest`; it replaces only `runner`, `reducer`, and
`admission_tool`, then generates its own v31 admission document. The exact
private capsule names are:

```text
nclear-rung17b-ims-diagnostic-167-v31-reserve-second-same-owner-ims-wds-start-closed-order-checkpoint
nclear-rung17b-ims-diagnostic-168-v31-send-second-same-owner-ims-wds-start-once-closed-order-checkpoint
```

These are fresh no-replace namespaces associated with the existing image
numbers, not Images 169 and 170. The v30 capsule finals and all durable v30 run
evidence remain immutable. Each v31 capsule and candidate must be absent before
private creation; own admission validation, rooted artifact-only validation,
wrong-arm and v30-schema rejection, exact origin joins, and no-replace
publication must pass independently.

The reserve wrapper runs first. Only a valid semantic reserve result plus
durable exact-stock restoration releases the send wrapper. Any structured
order checkpoint, other invalid result, missing durable receipt, or unproved
restoration stops the pair without send. If reserve releases send, a valid
semantic send result may be compared under the unchanged v30 release table. A
structured send checkpoint is observability evidence only: it localizes the
host reducer boundary but leaves the experiment pair invalid and permits no
retry or treatment claim. No v31 step authorizes a call, device access, seal,
transfer, boot, or invocation by itself.

The v31 reserve wrapper ran once with the unchanged 600-second capture
envelope at
`/home/ccheever/n-clear-rung17b-ims-diagnostic-167-v31-reserve-second-same-owner-ims-wds-start-closed-order-checkpoint/runs/20260821T000227Z.nclear-ims.IgNhbm`.
It returned 0 with `primary-disconnect-observed`, an exact 132-field summary,
second-Start status 0 and reserve tuple `1/0/1/1/2/1/0/0/0`, endpoint
boundary/status/final-age/slots/drains `2/3/5/4/8`, and exact-stock restoration.
The durable launch, fastboot, summary, result-v14, and `LATEST` receipts were,
respectively:

```text
a0319182a9534924f314d2eb178ef2cc76a3f3370c247f70fd5f60ff0afc5cdc/2196
78c2e88c88c1a79f3f7825bcba3158745dd16c958a43470ea0a86e8611ce88dd/164
810315022fba6a979bfa42a9fc18d85e023e53b417b1d1623440e9c040c2c66d/4570
e9fd09f46aef67e24fe90ccf1e39df6a87d438c6a5c73e4fa022193298188080/3437
1b5e5fd4f0d976f03e000ca20077610609227d6cec101c78e82d6d015a6c43e2/158
```

That valid semantic result and restoration released the v31 send wrapper. Its
sole 600-second-envelope run was
`/home/ccheever/n-clear-rung17b-ims-diagnostic-168-v31-send-second-same-owner-ims-wds-start-once-closed-order-checkpoint/runs/20260821T001537Z.nclear-ims.8cBtbl`.
It returned 1 with the exact structured status:

```text
native IMS diagnostic reduction failed code=ims_wds_second_start_order checkpoint=invalid-tail subordinate_code=wlan0-absence
```

The launch receipt was
`3b1529c57eb68449d599df0e9963f25c0423ea267fd8b0173691714e1c3a0276/2198`,
the fastboot receipt was
`b3b57b16406a7e2b809cd1d0d55b3a5a44e1e870ddb67d660b476660ad2e4ce6/164`,
the empty summary retained the standard SHA-256
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
and size 0, and reducer status was
`974d95c054628e43d86917ede95dca5b07e459523543ba8d4e3720452feb0c95/126`.
Failure-v11 was
`9c3dc7459b9988947e867bcd891947f48c35bb3a26b2d467eb1b344ba19d7f98/2680`,
`LATEST` was absent, `LATEST_FAILURE` was
`b556ff075068062ce666e495ee1982d36b637295daf7f88ae8b18574e22f586c/160`,
and stock restoration was durably proved.

This checkpoint proves that a source-lattice second-Start invalid record was
parsed and held, and that the exact invalid gate, 21-field marker, QMI/call
join, and failure buffered-result tail were consumed. It proves only that the
next exact-framed non-syshealth wrapper line did not equal the reducer's fixed
`payload_stat_optional_missing` expectation. The line was discarded before
body validation. It does not prove that `wlan0` existed, identify which source
branch ran, reveal a stat value, or expose the held treatment triple. The v31
pair therefore remains invalid and permits no retry or treatment inference.

##### v32 post-QMI wlan0 optional-stat tail normalization

V32 is a second host-only wrapper repair for that now-localized tail mismatch.
It preserves the exact v30 experiment, producer, header, native producer test,
Images 167/168, action, schedule, QMI traffic, and 600-second run envelope. It
adds no producer fallback and changes no builder product. V30 and v31 direct
adapters remain unchanged.

The unchanged experiment literal is:

```text
ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-quiet-final-read-only
```

The source command is `stat-optional` over the fixed label
`wlan0_absent_after_qmi` and fixed path `/sys/class/net/wlan0`. Its first
`path_exists_quiet` call maps *every* `stat` error, not only `ENOENT`, to the
exact `payload_stat_optional_missing` marker. That marker therefore means only
the source's optional-missing branch; it is not proof of path absence. If the
first `stat` succeeds, the command makes a second `stat` and emits one exact
fixed-label/path success record:

```text
EXPOSE payload event=payload_stat label=wlan0_absent_after_qmi mode=<octal> dir=<0|1> reg=<0|1> blk=<0|1> size=<signed-int64> path=/sys/class/net/wlan0
```

V32 admits and discards either the exact optional-missing marker or that exact
stat-success record. For success, `mode` is canonical octal in
`0..0177777`; `dir`, `reg`, and `blk` are canonical booleans that must equal
the corresponding `S_IFMT` relations; and `size` is canonical signed int64.
The reducer retains only a private neutral `optional_stat_seen` state bit. It
publishes neither branch identity nor any mode, type, size, label, or path
value. It then requires the existing exact `payload_done`, PID1 tail, and EOF
before surfacing the already-held second-Start invalid triple. A second-stat
`payload_stat_failed` record is the distinct closed race/error path and is not
part of the success union. Malformed values, wrong relations, wrong labels or
paths, duplicates, and reordered records fail closed.

The canonical admission schema is
`nclear-rung17b-ims-diagnostic-admission-v32`. It retains the v31 order fact and
adds exactly this host reduction fact:

```text
post_qmi_wlan0_optional_stat_projection=fixed-label-path-optional-missing-marker-or-stat-success-values-validated-dropped-no-raw-v1
```

The admitted projection value is passed positionally after the v31 order
projection as the fourteenth and final user argument. The reducer program
therefore sees `argc == 15`. V31 arity (`argc == 14`), including omission of
this final argument, is `experiment_contract`. With `argc == 15`, a wrong,
stale, or swapped final projection is
`nas_primary_projection_invalid`. Output remains the exact 132-field v30/v31
order. No stat branch, stat value, raw line, or new success meaning enters it.

Runtime receipts advance to
`nclear-rung17b-ims-diagnostic-launch-v12`,
`nclear-rung17b-ims-diagnostic-failure-v12`, and
`nclear-rung17b-ims-diagnostic-result-v15`. Their strategy, expected treatment
tuple, successful status-0 observed tuple, artifact joins, and restoration
semantics are unchanged. The reused product identities remain the exact v30
identity and continue to require launch-v10, failure-v10, and result-v13.
Neither `ims_wds_second_start_order_projection` nor
`post_qmi_wlan0_optional_stat_projection` is fabricated in that old identity;
both live only in the new host admission. V31 and older admission schemas are
rejected by the v32 wrapper.

Each v32 host capsule reuses the same nine product roles as v31, replaces only
`runner`, `reducer`, and `admission_tool`, and creates one canonical v32
admission. Its exact private names are:

```text
nclear-rung17b-ims-diagnostic-167-v32-reserve-second-same-owner-ims-wds-start-post-qmi-wlan0-optional-stat-tail-normalization
nclear-rung17b-ims-diagnostic-168-v32-send-second-same-owner-ims-wds-start-once-post-qmi-wlan0-optional-stat-tail-normalization
```

They are fresh no-replace host namespaces over the unchanged Images 167/168,
not new image numbers. Exact origin joins, own and rooted admission validation,
wrong-arm rejection, v30/v31-schema rejection, cross-splice rejection, and
no-replace publication are mandatory. Reserve runs first under the matched
600-second envelope. Only a valid semantic reserve result plus durable
exact-stock restoration releases send. Any reserve failure stops the pair.
After release, send follows the unchanged v30 semantic release table; a held
invalid result or any wrapper failure keeps the pair invalid and authorizes no
retry or treatment claim. This section does not itself authorize sealing,
transfer, boot, device access, or invocation.

The v32 reserve wrapper ran once under the unchanged 600-second envelope at
`/home/ccheever/n-clear-rung17b-ims-diagnostic-167-v32-reserve-second-same-owner-ims-wds-start-post-qmi-wlan0-optional-stat-tail-normalization/runs/20260821T013120Z.nclear-ims.E0nyl0`.
It returned 0 with `primary-disconnect-observed`, an exact 132-field summary,
second-Start status 0 and reserve tuple `1/0/1/1/2/1/0/0/0`, endpoint
boundary/status/final-age/slots/drains `3/3/5/4/9`, and exact-stock
restoration. Its durable launch, fastboot, summary, result-v15, and `LATEST`
receipts were:

```text
dbee581efc03bc1b8bed94f553ff58d8d2c9ff0473b2f0c0fe214a6f0c725fc2/2196
5e92f112a8bda26d17ea6cdbdca2a827f7903d49198ab645b1c8a3f72f255939/164
f3681399e8d9d1814f6b526d5e93310c9b85b10e5e2168dfc6790ad1643471b2/4570
0d18090008154ff53f505848260f7d2cb1fc5d94767ac98d6e2bf983bc31d33a/3437
92f00bff75f71aa191a6d414aa3ea9fb9f361acc30f229147ae3414d8636eded/182
```

That valid semantic result and restoration released the v32 send wrapper. Its
sole run was
`/home/ccheever/n-clear-rung17b-ims-diagnostic-168-v32-send-second-same-owner-ims-wds-start-once-post-qmi-wlan0-optional-stat-tail-normalization/runs/20260821T014618Z.nclear-ims.kMYzdZ`.
It returned 1 with the code-only reducer status
`nas_auto_register_continuity_order`; its summary was empty. The exact launch,
fastboot, reducer-status, failure-v12, and `LATEST_FAILURE` receipts were:

```text
259d395c7fb8ac77491f72d893488a4b7a1d03b2dbe5af77696e0ddeeb56c59e/2198
db108604488bbfeac4a35cfe5528d013452b9a4f9b9defee9813426b8c8ba091/164
6f8b4be04c19ea170a8ec30c834f4838ffdab8b8186e943e2afb1e1f7192da2e/79
754cd3c19f4e3751e12d331647daed09d6ce57203fd3c261733059187e277fea/2679
419643ab3b24aa66a214cb05824a84c549e934a60caf42b6533602019f16bab8/184
```

`LATEST` was absent. The failure receipt closes primary and final status 1,
ACM status 13, reducer status 1, `validation=closed`, child outcome
`reducer-closed-acm-auxiliary-failure`, and
`stock_state=restored-and-proved`; it makes no treatment claim. The status
timing does not locate the failed relation: the same public code covers 25
current direct or caught continuity-order sites. In particular it does not
prove that the optional-stat tail, `payload_done`, or any later wrapper state
was crossed. The v32 pair is invalid and inconclusive; it permits no retry,
treatment comparison, causal inference, or rung credit.

##### v33 closed NAS auto-register continuity-order checkpoint projection

V33 is a host-only observability wrapper for the v32 code-only failure. It
preserves the exact v30 experiment, producer, header, native producer test,
Images 167/168, second-Start action, schedule, QMI traffic, exact 132-field
success output, and 600-second capture envelope. It changes no product or
builder artifact and adds no producer fallback. V30-v32 direct reducer
adapters remain unchanged.

The v32 status timing does not locate the failed relation and is not used to
select a v33 checkpoint. It does not prove that the optional-stat tail,
`payload_done`, or any later wrapper state was crossed; only the new finite
checkpoint relation may classify a fresh run.

The unchanged experiment literal is:

```text
ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-quiet-final-read-only
```

The canonical admission schema is
`nclear-rung17b-ims-diagnostic-admission-v33`. It retains both earlier
host-only projections and adds exactly:

```text
nas_auto_register_continuity_order_projection=closed-checkpoint-subordinate-error-code-no-raw-v1
```

That admitted value is passed positionally after the v32 optional-stat
projection as the fifteenth and final user argument; the reducer program sees
`argc == 16`. V32 arity (`argc == 15`), including a missing final projection,
is `experiment_contract`. With `argc == 16`, a wrong, stale, or
non-identically swapped final projection is `nas_primary_projection_invalid`.
The v31 and v33 literals intentionally have identical bytes, so exchanging
only those equal values cannot encode or reveal a positional swap; their
separate admission keys still bind their distinct roles. Swapping the final
value with the unequal v32 optional-stat projection is rejected. The public
outer code remains `nas_auto_register_continuity_order`, but under v33 it is
structured-only with exact ordered fields `checkpoint subordinate_code`.

The reducer binds a subordinate `ErrorCode` at all 25 current direct or mapped
continuity-order sites and validates it against this finite relation. The 21
direct sites use the outer `nas_auto_register_continuity_order` code; the four
mapped catches preserve the caught `ErrorCode`. In either case it publishes
the full closed `.value`. The 21 singleton checkpoints below admit only
subordinate code `nas_auto_register_continuity_order`:

```text
continuity-terminal-position
continuity-terminal-wds-required
continuity-invalid-position-or-final-record
continuity-invalid-final-relation
voice-gate-to-continuity-entry
cutoff-to-voice-gate
final-wds-to-final-invalid
voice-gate-state
continuity-entry-state
final-wds-state
final-invalid-duplicate
final-invalid-translation
continuity-terminal-state
continuity-terminal-final-kind
continuity-terminal-final-invalid-required
continuity-terminal-final-invalid-relation
continuity-invalid-state
continuity-invalid-private-start
continuity-invalid-private-unexpected-success
payload-done-state
finish-observed-unexpected-success
```

The four mapped checkpoints use the exact closed 63-code v27 private-adapter
domain listed above, with only these typed catches:

| Checkpoint | Admitted subordinate `ErrorCode` domain | Count |
| --- | --- | ---: |
| `continuity-invalid-private-core` | private 63 minus `imsa_final_observation_invalid` and `ims_wds_continuity_invalid` | 61 |
| `finish-actual-core` | private 63 unchanged | 63 |
| `finish-observed-core` | private 63 minus `ims_wds_continuity_invalid` | 62 |
| `finish-synthetic-core` | private 63 unchanged | 63 |

The allowlist therefore contains exactly 270 pairs, not the 273-pair
Cartesian expansion. The three excluded pairs are precisely the two removed
from `continuity-invalid-private-core` and the one removed from
`finish-observed-core`. Unknown, missing, extra, reordered, cross-checkpoint,
or excluded values fail closed. No rejected record, line body, counter, field
value, timestamp, packet, identifier, raw text, semantic outcome, or source
timing inference enters public detail.

Runtime receipts advance to
`nclear-rung17b-ims-diagnostic-launch-v13`,
`nclear-rung17b-ims-diagnostic-failure-v13`, and
`nclear-rung17b-ims-diagnostic-result-v16`. Their artifact joins, selected and
expected second-Start tuple, successful status-0 observed tuple, and durable
restoration semantics remain unchanged. The reused product identities remain
the exact v30 identities with launch-v10, failure-v10, and result-v13. The
three host-only keys `ims_wds_second_start_order_projection`,
`post_qmi_wlan0_optional_stat_projection`, and
`nas_auto_register_continuity_order_projection` remain absent from that image
identity and live only in the v33 admission. V32 and older admission schemas
are rejected by the v33 wrapper.

Each fresh v33 capsule reuses the matching v32 capsule's nine immutable
product roles, replaces only `runner`, `reducer`, and `admission_tool`, and
generates a canonical v33 admission. The exact private names are:

```text
nclear-rung17b-ims-diagnostic-167-v33-reserve-second-same-owner-ims-wds-start-closed-nas-auto-register-continuity-order-checkpoint
nclear-rung17b-ims-diagnostic-168-v33-send-second-same-owner-ims-wds-start-once-closed-nas-auto-register-continuity-order-checkpoint
```

They are fresh no-replace host namespaces over unchanged Images 167/168, not
new image numbers. Exact origin joins, own and rooted admission validation,
wrong-arm and v30-v32 schema rejection, cross-splice rejection, and
no-replace publication are mandatory. Reserve runs first once under the
matched 600-second envelope. Only a valid semantic reserve result plus
durable exact-stock restoration releases send. Any reserve failure stops the
pair. A structured checkpoint from either arm is observability evidence only:
it leaves the pair invalid, permits no retry or treatment inference, and must
be followed by a new explicitly admitted host axis if another run is lawful.
This section authorizes no sealing, transfer, boot, device access, invocation,
call, or rung credit by itself.

The single reserve-v33 run is durably closed at
`/home/ccheever/n-clear-rung17b-ims-diagnostic-167-v33-reserve-second-same-owner-ims-wds-start-closed-nas-auto-register-continuity-order-checkpoint/runs/20260821T032133Z.nclear-ims.10EhHx`.
Its empty summary and closed reducer status
`nas_auto_register_continuity_order checkpoint=voice-gate-state
subordinate_code=nas_auto_register_continuity_order` identify only the
composite reducer check. The launch, fastboot, status, failure-v13, and
`LATEST_FAILURE` SHA-256 values are respectively
`967fb9e744c3c062a44c49a07e812a441ab174921da3e734e9f3ee25164425df`,
`61df95ace0231d5e38e403006759c20160628966495ad74f2c68224899263e12`,
`63784095ea346b94fbb90aa1efafa1bb3443000460b9117da50e6ff44f4e77cb`,
`d63468040c3886f59556c432260af8a7e746ef421e6111008d6544b1850b6370`,
and `41bdb0a42bc68b182bac976570b4744cdcb35343676ff0620c9c69c699c158b0`.
Their sizes are exactly 2,196, 164, 159, 2,678, and 187 bytes; the summary is
the empty SHA-256 object at zero bytes, `LATEST` is absent, and
`LATEST_FAILURE` names only that run.
The failure receipt proves exact-stock restoration to
`145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab`.

That checkpoint proves only that an exact-framed observed parent body with
the `voice_dial_gate ` prefix reached a composite state guard and at least one
of six predicates failed: exact gate-0 body, gate required, gate not already
seen, gate not already pending, action at cutoff, or continuity before entry.
It does not identify which predicate failed and does not prove the gate value,
a duplicate, missing cutoff, second-Start status, continuity state, treatment
outcome, or causal ordering. Its timing is not used to choose the next check.
The v33 pair is invalid and inconclusive; there is no v33 retry, no send-v33
transfer or run, no treatment comparison, and no rung credit.

##### v34 closed voice-gate-state source-ordered first-failed-check projection

V34 is a host-only observability refinement of that one v33 composite. It
preserves the exact v30 experiment, producer, header, native producer test,
Images 167/168, second-Start action, schedule, QMI traffic, exact 132-field
success output, and 600-second capture envelope. It changes no product or
builder artifact, adds no producer fallback, and retains the v30-v33 direct
reducer adapters unchanged.

The unchanged experiment literal is:

```text
ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-quiet-final-read-only
```

The canonical admission schema is
`nclear-rung17b-ims-diagnostic-admission-v34`. It retains the three earlier
host-only projections and adds exactly:

```text
nas_auto_register_voice_gate_state_projection=closed-checkpoint-subordinate-error-code-source-ordered-first-failed-check-no-raw-v1
```

That admitted value is passed positionally after the v33 continuity-order
projection as the sixteenth and final user argument; the reducer program sees
`argc == 17`. V33 arity (`argc == 16`), including a missing final projection,
is `experiment_contract`. With `argc == 17`, a wrong, stale, or
non-identically swapped final projection is `nas_primary_projection_invalid`.
There is no named projection option. The admission keys bind the equal v31 and
v33 projection bytes to their separate roles; exchanging only those equal
bytes still cannot encode or reveal a positional swap. The new final v34
literal is distinct, and swapping it with an earlier unequal projection is
rejected.

The public outer code remains `nas_auto_register_continuity_order`; v34 adds
no public `ErrorCode`. It preserves the exact v33 relation of 25 checkpoints
and 270 `(checkpoint, subordinate_code)` pairs. Every v34 structured status
uses exact ordered detail fields `checkpoint subordinate_code failed_check`.
The 269 non-voice-gate pairs admit only `failed_check=not-applicable`. The sole
outer pair
`(voice-gate-state, nas_auto_register_continuity_order)` instead admits these
six first-failed checks in exact source order:

```text
gate-record-exact
gate-required
gate-not-seen
gate-not-pending
action-cutoff
continuity-before-entry
```

The flattened v34 allowlist therefore has exactly 275 triples. The target pair
does not admit `not-applicable`, and no other pair admits any of the six target
checks. Missing, extra, reordered, duplicate, cross-checkpoint, unknown, or
excluded detail fails closed. The gate-success body remains exactly
`voice_dial_gate prerequisites_ok=0`. Only the alternate source-valid closed
formatter-domain body with value 1 can reach `gate-record-exact`; the frozen
product's compile-time minus-one selector makes that branch
invariant-unreachable. A malformed, extended, or noncanonical gate body
remains `nas_auto_register_continuity_shape`, not a structured v34 check.
No producer body, parsed value, state value, counter, timestamp, packet,
identifier, raw text, treatment result, or source timing enters public detail.

Runtime receipts advance to
`nclear-rung17b-ims-diagnostic-launch-v14`,
`nclear-rung17b-ims-diagnostic-failure-v14`, and
`nclear-rung17b-ims-diagnostic-result-v17`. Their artifact joins, selected and
expected second-Start tuple, successful status-0 observed tuple, and durable
restoration semantics remain unchanged. The reused product identities remain
the exact v30 identities with launch-v10, failure-v10, and result-v13. The four
host-only keys `ims_wds_second_start_order_projection`,
`post_qmi_wlan0_optional_stat_projection`,
`nas_auto_register_continuity_order_projection`, and
`nas_auto_register_voice_gate_state_projection` remain absent from that image
identity and live only in the v34 admission. V33 and older admission schemas
are rejected by the v34 wrapper.

Each fresh v34 capsule reuses the matching v33 capsule's nine immutable
product roles, replaces only `runner`, `reducer`, and `admission_tool`, and
generates a canonical v34 admission. The exact private names are:

```text
nclear-rung17b-ims-diagnostic-167-v34-reserve-second-same-owner-ims-wds-start-closed-voice-gate-state-source-ordered-first-failed-check
nclear-rung17b-ims-diagnostic-168-v34-send-second-same-owner-ims-wds-start-once-closed-voice-gate-state-source-ordered-first-failed-check
```

They are fresh no-replace host namespaces over unchanged Images 167/168, not
new image numbers. Seal and independently audit both capsules before use;
publish send before reserve if namespace ordering needs a fixed convention,
but transfer and run reserve first once under the matched 600-second envelope.
Only a valid semantic reserve result plus durable exact-stock restoration
releases send. Any reserve structured, code-only, or infrastructure failure
stops the pair and permits no retry. A structured v34 result is localization
evidence only and permits no treatment inference or rung credit; a valid send
run after reserve release is still required for a pair conclusion. This
section authorizes no sealing, transfer, boot, device access, invocation, call,
or rung credit by itself.

The reserve-v34 capsule ran exactly once at
`/home/ccheever/n-clear-rung17b-ims-diagnostic-167-v34-reserve-second-same-owner-ims-wds-start-closed-voice-gate-state-source-ordered-first-failed-check/runs/20260821T042736Z.nclear-ims.ezcYEL`.
It returned `primary-disconnect-observed` with an exact 132-field summary and
durably proved stock restoration. Its launch, fastboot, summary, result, and
`LATEST` SHA-256/size pins are respectively:

```text
9d314095be8b8c9b1884c1f977efdc9d1815db0c20d64829cc8003b675258606/2196
eb786bfec53a696fb8c7c5bfa424aa82afec76c2b619b1a5370fd0c6a5e817d8/164
810315022fba6a979bfa42a9fc18d85e023e53b417b1d1623440e9c040c2c66d/4570
eb7e81eb515189285027ae17244f2473f22b0af3822ff90e7cdd67c30b0c3dbb/3437
196c57d2e0983b155b76d6512fb7d5c88588a27b6d58f6088ff4f2a0742f2189/192
```

That valid reserve result released only the send-v34 run. The sole send run is
durably closed at
`/home/ccheever/n-clear-rung17b-ims-diagnostic-168-v34-send-second-same-owner-ims-wds-start-once-closed-voice-gate-state-source-ordered-first-failed-check/runs/20260821T050615Z.nclear-ims.txieQ5`.
It returned 1 with the exact closed reducer status:

```text
native IMS diagnostic reduction failed code=ims_wds_second_start_order checkpoint=invalid-tail subordinate_code=wlan0-absence
```

The launch, fastboot, empty summary, reducer status, failure-v14 receipt, and
`LATEST_FAILURE` pins are respectively:

```text
1d47792917336808ad0143e025a4e3d19c7f6cbae4254a6e6fe1d3bd1d41b3ef/2198
8dcdfafe3f68f49ca6b7c33adb5b6a1db007085a18573b5d753759b07008a4e9/164
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855/0
974d95c054628e43d86917ede95dca5b07e459523543ba8d4e3720452feb0c95/126
4571105d6118d46d65da75bda959a0414d647b9f98e33a835252947f4452c7a0/2680
7a0a484b59887b15e9467a65305cb2c36d43cb8eea13808287c2ee0e3840496c/194
```

`LATEST` is absent and failure-v14 proves restoration to exact stock
`145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab`.
The checkpoint proves that one source-lattice second-Start-invalid row was
parsed and held, and that the exact invalid gate, cellular marker/QMI/call
join, and status-1 buffered-result record were consumed. It does not expose
the held row, prove which invalid reason occurred, or establish any treatment
outcome. V34's voice-gate refinement is not implicated by this earlier
second-Start tail failure. The v34 pair is invalid; there is no v34 retry,
treatment comparison, causal claim, or rung credit.

The frozen source gives a bounded prediction for the next-record mismatch
without using timing or retained raw input; the v34 receipt does not validate
the downstream chain. A status-1 result from `wait-qmi-cellular-buffered`
makes recipe line 79 return failure. Because that line is explicitly optional,
the wrapper attempts the fixed marker:

```text
EXPOSE payload event=payload_command_failed line=79 optional=1 text=wait-qmi-cellular-buffered ims_diagnostic /tmp/expose-control/qmi-cellular.txt
```

That failure increments the recipe failure count to at least one. If line 80
reaches one admitted record from the unchanged `stat-optional` union and no
other recipe or marker write fails, the source then emits `payload_done` with
`lines=81 failures=1` and exits 1; PID1 consequently emits
`stage0_payload_exit` with `timed_out=0 status=1`. V34 instead expects the v32
optional-stat union immediately after the buffered result, so its
`invalid-tail/wlan0-absence` checkpoint discards the next body before
validation. The source predicts the fixed line-79 marker there, but the v34
receipt does not prove that body, line-80 success, the sole failure count, or
the later exit. A fresh v35 transcript must validate every link. Normalizing
only the marker would be incomplete: the exact failure-valued payload-done and
PID1-exit relations must remain joined when that complete chain is observed.

##### v35 post-QMI failed buffered-wait wrapper tail normalization

V35 is a host-only normalization of that one linked, held
second-Start-invalid wrapper tail. It preserves the exact v30 experiment,
producer, header, native producer test, Images 167/168, second-Start action,
schedule, QMI traffic, exact 132-field success output, and 600-second capture
envelope. It changes no product or builder artifact, adds no producer
fallback, and retains the v30-v34 direct reducer adapters unchanged.

The unchanged experiment literal is:

```text
ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-quiet-final-read-only
```

The canonical admission schema is
`nclear-rung17b-ims-diagnostic-admission-v35`. It retains the four earlier
host-only projections and adds exactly:

```text
post_qmi_cellular_failed_wait_tail_projection=fixed-status1-buffered-wait-command-failed-line79-payload-done-failures1-stage0-exit-status1-values-validated-dropped-no-raw-v1
```

The admitted value is passed positionally after the v34 voice-gate-state
projection as the seventeenth and final user argument; the reducer program
sees `argc == 18`. V34 arity (`argc == 17`), including a missing final
projection, is `experiment_contract`. With `argc == 18`, a wrong, stale, or
non-identically swapped final projection is `nas_primary_projection_invalid`.
There is no named projection option. Admission binds every equal-valued key to
its separate role even though exchanging positionally identical v31 and v33
literal bytes cannot encode or reveal a swap. The new v35 literal differs from
every earlier projection, and each non-identical swap is rejected.

The v35 FSM applies only after one exact held second-Start-invalid record and
its exact status-1 buffered result. In source order it requires exactly one
fixed line-79 command-failure marker, then one record from the unchanged v32
line-80 optional-stat union, exact
`payload_done script=/expose-rc lines=81 failures=1`, and a bounded PID1
`stage0_payload_exit` record whose existing PID/elapsed domains hold and whose
relation is exactly `timed_out=0 status=1`. It then requires the unchanged PID1
snapshot, control-done, tick-through-10, and EOF suffix before surfacing the
already-held second-Start-invalid triple. The ordinary failures-0/status-0
wrapper lane remains exact and unchanged. Missing, mutated, duplicate, or
reordered line-79 markers; a failed or malformed line-80 stat; and any other
failure count or exit relation remain closed. No unrelated lane gains the v35
linked normalization; legacy generic-line behavior remains unchanged.

The fixed marker, its presence bit, optional-stat branch and values, failure
count, PID, elapsed value, source body, and raw input are all discarded. V35
adds no public `ErrorCode`; `ims_wds_second_start_order` keeps ordered detail
fields `checkpoint subordinate_code`. Its v34 allowlist of 20 pairs is
unchanged except for the single v35-only pair
`invalid-tail/failed-wait-marker`, for exactly 21 pairs. Every other public
error map and the 132-field success order remain unchanged.

Runtime receipts advance to
`nclear-rung17b-ims-diagnostic-launch-v15`,
`nclear-rung17b-ims-diagnostic-failure-v15`, and
`nclear-rung17b-ims-diagnostic-result-v18`. The reused product identities
remain the exact v30 identities with launch-v10, failure-v10, and result-v13.
All five host-only projection keys, including
`post_qmi_cellular_failed_wait_tail_projection`, remain absent from that image
identity and live only in the v35 admission. V34 and older admission schemas
are rejected.

Each fresh v35 capsule reuses the matching v34 capsule's nine immutable
product roles, replaces only `runner`, `reducer`, and `admission_tool`, and
generates a canonical v35 admission. The exact private names are:

```text
nclear-rung17b-ims-diagnostic-167-v35-reserve-second-same-owner-ims-wds-start-post-qmi-failed-buffered-wait-wrapper-tail-normalization
nclear-rung17b-ims-diagnostic-168-v35-send-second-same-owner-ims-wds-start-once-post-qmi-failed-buffered-wait-wrapper-tail-normalization
```

They are fresh no-replace host namespaces over unchanged Images 167/168, not
new image numbers. Seal and independently audit both capsules before use;
publish send before reserve if namespace ordering needs a fixed convention,
but transfer and run reserve first once under the matched 600-second envelope.
Only a valid semantic reserve result plus durable exact-stock restoration
releases send. Any reserve failure stops the pair and permits no retry. A
structured result is localization evidence only and permits no treatment
inference or rung credit; a valid send run after reserve release is still
required for a pair conclusion. This section authorizes no sealing, transfer,
boot, device access, invocation, call, or rung credit by itself.

The reserve-v35 run completed at
`/home/ccheever/n-clear-rung17b-ims-diagnostic-167-v35-reserve-second-same-owner-ims-wds-start-post-qmi-failed-buffered-wait-wrapper-tail-normalization/runs/20260821T075216Z.nclear-ims.092b3z`
with a valid `primary-disconnect-observed` result and durable exact-stock
restoration. Its launch, fastboot, exact 132-field summary, result, and
`LATEST` SHA-256/size pins are respectively:

```text
f18c5d94d06913c2f41f89293200e578273cdc5b2e6b28227947f8f57792360b/2196
00b8a0146dec0352ec8c4b99d2d4bddee53c4e65289b7bfee460a5dce81c9881/164
d5de8ca8f5e7569adf4bdbd88195e6e6cb8dc43732d24d2b538af9b02f08da22/4570
c617292e045beb1f65922aee00db3b77f7d84c0f274f15a028ed2562da07d752/3437
a5c924e899b790d993eea84bf0fe4be6c0f11d22305d9c6087cf680b26bdd3b0/191
```

That valid reserve result released only the send-v35 run. The sole send-v35
run is durably closed at
`/home/ccheever/n-clear-rung17b-ims-diagnostic-168-v35-send-second-same-owner-ims-wds-start-once-post-qmi-failed-buffered-wait-wrapper-tail-normalization/runs/20260821T094902Z.nclear-ims.YuE4Ql`.
It returned 1 with the exact closed reducer status:

```text
native IMS diagnostic reduction failed code=ims_wds_second_start_invalid boundary=action-window reason=start-rejected failed_check=start-result
```

The launch, fastboot, empty summary, reducer status, failure-v15 receipt, and
`LATEST_FAILURE` SHA-256/size pins are respectively:

```text
7a93ba8baa24528f5c9dc03618b6839665d0aca69e0874881219d2018d503e31/2198
cfcf473f132b65acd1e25ddec878b687c532d6c244abe19ecf9c721381b2e0f8/164
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855/0
ea9fc2cea9075e007f7000d1099f3be0dcd9faa69a93586c65c3f476ab8a9a48/144
716e54e28457937f8584a20da575a8e6d60bb34a8e194fc7cc320334e7d995df/2657
3058bbcf44250c4b972fe2985ed9c577597104f8dd8dfe69875e27249ae31548/193
```

`LATEST` is absent, and failure-v15 proves exact-stock restoration to
`145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab`.
The status proves that the producer parsed a structurally valid matching
second-Start response whose result/error pair was rejected. That response is
not credited as received or accepted. The v35 public row does not retain the
result, error, handle, packet, timestamp, or raw response and therefore cannot
distinguish QMI no-effect from another QMI error or a noncanonical rejected
result/error pair. It proves no treatment outcome. The v35 pair is invalid;
there is no v35 retry, pair inference, rung credit, or Stop-then-Start action.

##### v36 privacy-closed IMS WDS second-Start rejection-class projection

V36 is a fresh product-and-host observability epoch that classifies only the
already-rejected second-Start response without retaining its values. It keeps
the exact v30 experiment literal, second-Start actions, schedule, QMI traffic,
exact 132-field success output, and 600-second capture envelope. It uses fresh
Images 169/170; it does not reuse the v30 product identity or the v35 boots.

The unchanged experiment literal is:

```text
ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-quiet-final-read-only
```

The canonical admission schema is
`nclear-rung17b-ims-diagnostic-admission-v36`. It retains all five historical
host-only projections and adds this product/runtime projection in both
`safety` and `host_reduction`, with byte-identical values:

```text
ims_wds_second_start_rejection_class_projection=result1-error26-no-effect-result1-other-nonzero-error-noncanonical-rejected-pair-values-validated-dropped-no-raw-v1
```

The fresh product safety and immutable build identity also bind exactly:

```text
ims_wds_second_start_rejection_class_field_position=after-failed-check-universal-v1
ims_wds_second_start_rejection_class_raw_retention=none
```

The builder requires the named pair
`--ims-wds-second-start-rejection-class-projection` plus that exact literal,
alongside the selected second-Start strategy; this is a build-time selector,
not a runner option. At runtime the admission-selected projection value is
passed positionally after the v35 failed-wait-tail projection as the eighteenth
and final user argument, so the reducer program sees `argc == 19`. V35 arity
(`argc == 18`), including a missing final projection, is
`experiment_contract`. With `argc == 19`, a wrong, stale, or
non-identically swapped final projection is
`nas_primary_projection_invalid`. The v30-v35 direct reducer adapters and
their three-field second-Start-invalid detail remain unchanged.

The producer appends `rejection_class` immediately after `failed_check` on
every v36 second-Start-invalid row. Its exact finite values are:

```text
not-applicable
canonical-no-effect
canonical-other-error
noncanonical-rejected-pair
```

Result and error are decoded unsigned-16-bit fields. Classification is total
over every pair except 0/0, which remains an accepted-path candidate rather
than a rejected response.

Only the send-arm row
`action-window/start-rejected/start-result` may use a non-`not-applicable`
class. A canonical result 1/error 26 pair maps to `canonical-no-effect`; a
canonical result 1/other nonzero error maps to `canonical-other-error`; every
other structurally valid rejected pair (`result != 0` or `error != 0`) maps to
`noncanonical-rejected-pair`. Every other reserve or send invalid row must use
`not-applicable`. Missing, extra, reordered, unknown, cross-row, or
relation-invalid classes fail closed.

The raw producer domain has exactly 12 reserve rows and 21 send rows, for 33
rows. Projection drops repeated raw variants and yields exact per-arm public
maps of 11 reserve quadruples and 18 send quadruples, 29 total; erasing the arm
yields 19 distinct public quadruples. The public code remains
`ims_wds_second_start_invalid` with exact ordered detail fields
`boundary reason failed_check rejection_class`. No result, error, handle,
packet, response body, numeric private value, identifier, timestamp, source
line, or raw input enters the public status or receipts. Every other public
error map and the exact 132-field success order remain unchanged.

Runtime receipts advance to
`nclear-rung17b-ims-diagnostic-launch-v16`,
`nclear-rung17b-ims-diagnostic-failure-v16`, and
`nclear-rung17b-ims-diagnostic-result-v19`. Unlike v31-v35, v36 uses a fresh
product identity containing the projection, field-position, raw-retention,
and receipt-schema values. The five historical host-only projection keys stay
excluded from immutable identity. Admission asserts equality between the
product-safety and host-reduction copies of the new projection. V30-v35 image
identities and admission schemas are rejected by the v36 wrapper; their
frozen historical tools and direct reducer adapters remain unchanged.

The product build requires
`EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION=1`.
The fresh no-replace source namespace is
`/home/ccheever/expose-build/nclear-source-ims-wds-second-start-v36-169`;
its final and candidate paths must be absent before staging. The reserve arm
maps Image 169 to
`bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-from-acm163-169`,
and the send arm maps Image 170 to
`bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-from-acm163-170`.
Any crossed arm, image number, output label, selector, or identity is rejected.

The two fresh no-replace capsules use exact private names:

```text
nclear-rung17b-ims-diagnostic-169-v36-reserve-second-same-owner-ims-wds-start-closed-second-start-rejection-class
nclear-rung17b-ims-diagnostic-170-v36-send-second-same-owner-ims-wds-start-once-closed-second-start-rejection-class
```

Build and independently audit both fresh images and capsules before use.
Publish the send capsule before reserve if a fixed namespace order is needed,
but transfer and run reserve169 first exactly once under the 600-second
envelope. Send170 remains held until reserve produces a valid semantic result
and durable exact-stock restoration. Any reserve structured, code-only, or
infrastructure failure stops the pair and permits no retry. A rejection class
is localization evidence only: it permits no treatment conclusion, causal
claim, pair inference, Stop-then-Start change, or rung credit. This section
authorizes no build, sealing, transfer, boot, device access, invocation, call,
or rung credit by itself.

##### Image 171 v37 WMS refusal and corrected differential stop

Image 171 was a single reserve-arm attempt to send one empty WMS service-5
message `0x004a` after the retained DFS prefix and before IMSA observation. It
did not dial or send the reserved second IMS WDS Start. Its boot-image SHA-256
is `7f0fa32fefb49d0e199cb4e2b8005de411f535c8effeaa0c1b74229a5bb3c6ae`;
its admission SHA-256 is
`d537460e2ce5b4c25f0577af1d3f69cf4772502066b807f4c2f90a467f5143e4`.
The sole run is retained at:

```text
/home/ccheever/n-clear-rung17b-ims-diagnostic-171-v37-wms-transport-registration-query/runs/20260821T235231Z.nclear-ims.87Gfs6
```

The run produced no semantic IMS result. `failure-result.txt` records
`primary_exit_status=1`, `final_exit_status=1`, `acm_exit_status=13`,
`reducer_exit_status=1`, `reducer_status_validation=closed`,
`child_outcome=reducer-closed-acm-auxiliary-failure`, and exact-stock
restoration. Its digest-bound `reducer-status.txt` contains the fieldless
public code `wms_transport_registration_contract`; `ims-summary.txt` is empty.
The contract failed before IMS observation, so it establishes neither WMS
query success nor an IMSA state outcome and must not be described as a modem
rejection. Independent restoration matched stock-kernel SHA-256
`145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab`.
There is no image-171 retry.

The subsequent read-only stock/native differential corrected the premise of
that experiment and the proposed architectural-wall claim:

- WMS `0x004a` is an empty transport-registration-status getter. In both
  inspected successful stock captures the late target-associated receiving
  stream observes modem indication `0x004b` before the response-correlated
  `0x004a`; IMSA state 1 follows about eight to nine milliseconds later. An
  earlier successful getter exists on the other WMS stream. Image 171 was
  built to use a fresh, late, unbound client, drop the returned status, and
  reject nonzero IMSA state as a positive result. The refused run does not
  establish that those runtime steps completed. It was not a test of the stock
  WMS topology or a semantics-capable registration trigger.
- Decimal service 49 is IPA, not IMS Settings. Its 189-byte `0x0021` request is
  Qualcomm `QMI_IPA_INIT_MODEM_DRIVER_REQ_V01`; the native vendor kernel
  already sends and successfully completes that exchange. The later `0x0037`
  traffic installs IPA filters and is reproduced by the native producer. It is
  not evidence of an omitted IMS-provisioning write.
- Stock service-33 traffic is IMSA bind, indication registration, and status
  readback. Stock service-36 traffic registers for PDC events and reads
  selected-config/config-info state; the PDC Set Selected and Activate
  mutators are absent before state 1. Calling either group registration or
  carrier-configuration writes is unsupported.
- Services 68 and 73 are genuine mapped vendor QMI services that the native
  producer does not open. Their public schemas are unknown and the retained
  headers do not expose semantics sufficient to label their pre-state-1
  messages. Service 68's clearly large traffic begins after state 2. Service
  73's large pre-state-1 `0x002f` repeats across the registration boundary,
  while its `0x0031`/`0x0032`/`0x0035` DataModule/qcrilNrd traffic begins after
  state 2. They remain bounded structural hypotheses, not identified
  registration actions.

The current native package has no AP-side SIP/P-CSCF/AKA/IKE/IPsec
registration engine. That is an important architecture boundary, but it is
not proof that stock requires an Android-hosted SIP stack: IMS may be partially
or fully modem-offloaded behind a private vendor control interface. The safe
differential proves omitted stock client choreography, not where SIP executes
or which unknown message causes registration.

Stop v36 systemd-helper work, v37 WMS work, new reducer projections, repeat
runs, and device variants. Preserve the captures, image-171 refusal, and stock
restoration. The next work is offline identification, beginning with services
68 and 73, of the stock vendor-IMS/modem-offload control boundary from existing
evidence; those services are priority hypotheses, not an exhaustive list.
Reopen the device only after that work identifies an exact absent transaction
or client topology with documented or independently decoded semantics
plausibly capable of changing registration, proves it can be implemented
without importing prohibited Android policy, and defines a matched control
that admits IMSA state 1 or 2 as a positive result. If the required signaling
is instead shown to be inseparable from a prohibited proprietary Android
stack, record that wall and defer the polished call. Until then rung 17b
remains open and causally unresolved. See
`docs/nothing-phone-rung17b-ims-registration-differential.md` for the bounded
evidence table and primary protocol references.

##### IMSS registration-enable edge

The bounded offline differential is now closed beyond the earlier stop point.
Qualcomm's shipped objects and call sites identify service 68 as QMI OTT v1.7
link-capacity telemetry and service 73 as DINS data policy. Neither is an IMS
registration service. The final IMS WDS, IPA, DFS, and same-owner post-DFS
Current Settings bodies and order match stock; the IMSS discovery prefix also
matches. These lanes are no longer candidate registration treatments.

Stock's MMTel path is modem-offloaded through QTI ImsService, qcrilNrd, and
`libqcrilNrImsModule.so` into QMI IMSS/IMSA/UIM/Voice. The module exposes one
typed registration control: IMSS `0x008f` Set IMS Services Enabled Setting,
with IMS service-enable Boolean TLV `0x18`. IMSS `0x0090` reads the corresponding
registration-service Boolean from stock response TLV `0x19`. The exact enable
body is `18 01 00 01`.

This is not an observed stock boot trigger. In the matched oracle IMSA state 1
and state 2 precede the first captured `0x008f`. The next native pair therefore
tests an idempotent action edge, not replayed stock causality:

1. use the retained provisioned secondary IMSS owner only after the matched
   IMS WDS/IPA/DFS/post-DFS-settings prefix;
2. GET `0x0090` and require QMI success plus one Boolean-true TLV `0x19`;
3. reserve arm: advance exactly one local QMI transaction cursor and send
   nothing; treatment arm: consume that corresponding transaction with one
   exact `0x008f` body `18 01 00 01` and require the standard success response;
4. after one common monotonic 250 ms interval, GET `0x0090` again and require
   true;
5. run the positive-admitting IMSA observer, accepting state 1 or 2 and then
   registered/voice-available/WWAN as the actual result; never dial in this
   first pair; and
6. refuse before SET if the baseline is false, absent, malformed, duplicated,
   or non-Boolean. No disable/toggle request and no opaque value retention are
   admitted, so intended persistent-value delta is zero.

The pair must use fresh images and a small schema that admits positive IMSA
states. Its runner is reserve-first: send is released only by an exact reserve
receipt with baseline true, 60 one-second state-0 samples, one admitted complete
state-0 endpoint, no call or rung credit, exact-stock restoration, and the same
admitted pair manifest/source/reducer/runner/stock-kernel relation.
Any reserve IMSA progress, disabled baseline, invalidity, or unproved
restoration stops the pair. A send positive after that clean reserve can
support an action-edge effect, not retrospective stock causality. A clean send
timeout rules out only this documented true-to-true reassertion as sufficient
within the frozen 60-by-1-second plus 16-by-3-second schedule. It does not
authorize another reducer-only generation, WMS retry, OTT/DINS client, opaque
QMI replay, or Android policy import.

The paired artifacts were built from clean source commit
`513ee9d30ce309aa8033f6f6fdebf2348c830cd4`. Reserve image 172 has SHA-256
`3676efd96b11724f19de64f6b416c22506891da9d91ac10b47af0540e93218a6`;
send image 173 has SHA-256
`6348ac08b2bad816fd7def611bda97119bb3be83fe5f6fcac6e088fed2a6cd57`;
and their exact shared pair manifest has SHA-256
`a589dd20c6037cfd8840e78314c4cd675302b0357c29528215e67ed60616b8c4`.
Their build identities differ only in the four intended arm-selector rows and
the compiled QMI binary hash.

The sole reserve run is retained at
`/home/ccheever/n-clear-rung17b-imss-enable-edge-reserve-513ee9d30ce3-image172/runs/20260822T021804Z.reserve.1fEDUD`.
It refused as `phase=reducer-contract`, emitted no semantic summary, published
neither `result.txt` nor `LATEST`, retained no raw ACM stream, and restored and
proved the exact stock kernel. This is an invalid pair, not a negative modem
result. It establishes no baseline-enabled value, action completion, IMSA
state, treatment effect, call result, or rung credit. The reserve-first gate
therefore holds image 173 unrun; this exact pair must not be retried or
reinterpreted.

The refusal exposed a closed-contract mismatch rather than a reason to repeat
that pair. The non-fixed producer has a third complete endpoint in addition to
registered/ready and a survived state-0 window: its inherited strict final
observer can report the already-repeated persistent IMS bearer disconnect,
then emit the exact healthy bootstrap terminal and return one. The v1 edge
reducer rejected that producer-realizable endpoint before it could become a
reserve receipt. A fresh v2 pair may therefore change only the host evidence
and release contract; it does not change the QMI action, owner, timing, IMSA
queries, or no-dial boundary.

The v2 control policy is exactly
`target-disconnect-or-clean-state0-v2`. Arm-only selection remains the sealed
image-172/173 generation. The policy plus `reserve` selects fresh image 174;
the policy plus `send` selects fresh image 175. After serial-pinned stock
preflight but before temporary boot or any other device mutation, the runner
creates and fsyncs one arm-local `ATTEMPTED` object with
`O_CREAT|O_EXCL|O_NOFOLLOW`; success, failure, interruption, or invalid
evidence after that creation consumes the physical arm and never authorizes a
retry. A host refusal before the latch exists and before temporary boot is not
a physical attempt: it retains a no-clobber failure receipt with
`attempt_consumed=no`, and a corrected invocation may proceed only while
`ATTEMPTED` remains absent and every current gate passes.

The reserve may release the treatment only from one of two exact state-0
control endpoints:

1. `target-disconnected-state0`: baseline and post-action reads are true, the
   transaction is reserved, all 60 PRE observations are state 0, and the final
   observer emits one producer-realizable strict target disconnect; or
2. `survived-window-state0`: the same baseline/action/PRE facts hold and the
   complete final observer times out cleanly in state 0.

The disconnect is admissible only at its exact `before-registration` or
`after-voice` position, with status `disconnected`, all recovery,
reconfiguration, wrong-family, current-connected, malformed, and drain flags
zero, a reachable closed cause tuple, and a non-absent bounded bearer age. It
must be followed by the exact `qmi_cellular_done` relation with every failure
status zero and the typed legacy-NAS observation in `{0,1}`, the
targetless no-dial `qmi_call_done` relation, the failed buffered-child result,
the sole optional line-79 wait failure, one valid line-80 WLAN stat outcome,
`payload_done` with one failure, the PID1 status-1 completion records, and
consecutive ticks through 10 at EOF. A partial, reordered, non-target,
recovered, malformed, drain-error, or wrapper-incomplete stream is invalid and
cannot release image 175.

The treatment retains every complete semantic endpoint rather than requiring
byte-identical control and treatment outcomes. Its public comparison is the
Cartesian product of the two control endpoints and five treatment endpoints:
target-disconnected/state 0, survived-window/state 0,
target-disconnected/registration progress,
survived-window/registration progress, and registered plus voice-ready. The
ten rows classify the result as neutral, progress, ready, regression, or
mixed; a changed bearer endpoint is causal evidence, not a reason to discard
the run. Every result remains no-call and no-credit, binds the committed
control receipt and exact pair artifacts, and requires exact-stock restoration.
This was the bounded successor intended to reach the already-built `0x008f`
treatment. It did not reopen v36/v37 or weaken the actual rung-17b call
acceptance. Its unclassified runtime refusal and one fresh parser-contract
successor are recorded below.

Image 174's sole physical attempt is retained at:

```text
/home/ccheever/n-clear-rung17b-imss-enable-v2-reserve-image174/runs/20260822T034919Z.reserve.hWc43I
```

The reserve boot-image SHA-256 is
`e3545303094f6140da6603f8c2d9e34088b862b4495e670786c9fa528f67eae8`;
its build-identity SHA-256 is
`79c1b2d70749f91b9631b9a20dca306023a72ca069074153e07dd2c6f0c7d69e`.
The capture child exited zero, but the reducer published only its generic
failure sentinel and a zero-byte summary. No result, commit, or `LATEST` exists.
The failure receipt SHA-256 is
`fb4f9f2051ab88c88f36c7142099be321a199a20f4336b88a3820a773666e3b6`;
it records `phase=reducer-contract`, `attempt_consumed=yes`,
`stock_state=restored-and-proved`, `retry_allowed=false`, and no raw retention.
The permanent attempt object SHA-256 is
`32666882ff5aa49217808b10af442ef0fb7d1b00667befe6adfe83e9ac301456`.
Independent post-run proof matched exact stock-kernel SHA-256
`145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab`.
Image 174 is consumed and cannot be retried; image 175 remains unrun.

This refusal is unclassified. With no retained ACM stream and no subordinate
v2 reducer code, it proves no modem endpoint and does not identify the rejected
record. Offline source review found three plausible producer/reducer contract
gaps: CRLF line endings, producer-valid final `UINT32_MAX` service/technology
sentinels, and a possible stage-0 tick before control dispatch. They are likely
admission gaps, not an attribution for image 174.

One fresh v3 host-contract pair may close only that bounded parser boundary.
It preserves the exact typed modem action, owner, timing, reserve release
contract, ten-row endpoint matrix, no-dial boundary, and no-credit result.
Selection is explicit and non-aliasing:

1. no control policy retains the sealed image-172/173 selector meaning;
2. `target-disconnect-or-clean-state0-v2` retains the image-174/175 selector
   meaning; and
3. `closed-parser-and-sentinel-v3` selects image 176 for `reserve` and image
   177 for `send`.

The current builder refuses the first two historical selector generations
before tool checks or output mutation. Generation-matched 172/173 artifacts
belong only to frozen source commit
`513ee9d30ce309aa8033f6f6fdebf2348c830cd4`; 174/175 artifacts belong only to
frozen source commit `e22aaa554479ef9cb22f202e59d2486419a3e043`. This
keeps their selector meanings visible without silently pairing an old identity
with the v3-only runner.

The v3 experiment is
`imss-registration-enable-idempotent-reassert-<arm>-closed-parser-and-sentinel-control-no-dial-v3`
and its identity schema is `closed-parser-and-sentinel-control-v3`. Runner
summary/reducer, pair, launch, result, commit, and failure schemas advance to
v3. The permanent latch stays `nclear-imss-enable-edge-attempt-v1` and retains
`attempt_policy=one-physical-attempt-per-arm-no-retry-v1`; no physical arm can
be retried.

The artifact identity adds
`parser_contract=crlf-uint32-sentinels-pre-dispatch-tick-closed-v1` and
`reducer_failure_contract=single-allowlisted-code-no-raw-v1`. A reducer
failure is privacy-closed only when stderr is exactly one line
`imss_enable_contract code=<allowlisted-token>`. The runner copies only that
token into the v3 failure receipt, removes the transient stderr file, and uses
`phase=reducer-contract`. Unknown tokens, malformed lines, or multiline stderr
are `phase=reducer-unclosed` with `reducer_failure_code=absent`; none of their
bytes is retained or echoed. FIFO-only ACM handling, artifact/hash locking,
serial/USB pinning, reserve receipt binding, durable no-follow latches, and
exact-stock restoration remain unchanged. Image 177 is held until image 176
publishes a committed control receipt satisfying the unchanged release gate.

##### 2026-08-22: the modem->AP IMS DCM contract and native registration (Image 180)

The v6-v37 lane was stopped on 2026-08-21. Re-reading the retained stock
header traces for rows with an *unresolved* peer service showed that those
rows are modem-side clients calling AP-hosted QMI servers. One of them,
hosted by `imsdaemon` through `lib-imscommon.so`, is **QMI IMS DCM, service
770**: the modem-resident IMS stack asks the AP to activate its PDP
(`PDP_ACTIVATE_REQ 0x0020`) and starts registering only after the AP reports
the PDN's global IPv6 address back (`PDP_ACTIVATE_IND 0x0020`). In stock the
indication precedes IMSA state 1 by 11 ms. No native image had ever hosted
that service, so the modem never asked for, or learned about, an IMS PDN.

Under the owner's 2026-08-21 discovery permissions a full-body stock oracle
(`scripts/run-n-clear-stock-fullbody-oracle.sh`, kernel patch
`scripts/n-clear-qmi-fullbody-oracle-trace-v2.patch`, run
`20260822T052345Z`) recorded the complete exchange, and
`docs/nothing-phone-rung17b-ims-registration-differential.md` documents the
bytes with addresses redacted.

Image 180 (`--ims-dcm-discovery`, no-dial, non-fixed-window bootstrap,
boot.img SHA-256
`4e985333b9f3086ec980cad51b6b6df9696acf3b11db4aa07b80bfc99a44d785`) forks a
responder child that hosts service 770, acknowledges the LINK_ADDR and
SERVICE_ENABLE_STATUS prologue, answers PDP_ACTIVATE with the stock-shaped
response, and sends the indication once `rmnet_data1` carries its lease. Run
`20260822T054314Z` on N-CLEAR reached **IMSA registration=2 on the second
one-second poll**, completed the post-registering DFS socket handshake, and
the final observer recorded `imsa_ready registration=registered
service=available technology=wwan` with the general data bearer retained;
the exact stock kernel was restored. See
`docs/exact-drm-pixel-runs/20260822T054314Z-n-clear-rung17b-native-ims-registered.md`.

This earns no rung-17b credit: the image has no dial path, no call audio,
and disabled module-signature protection. It does retire the feared
architectural wall: IMS registration needed a shape-3 wire contract the
native path had not implemented, not a prohibited Android policy stack.
Next: an attended native outgoing call to the same nonpersonal Verizon test
service the stock oracle used, then incoming delivery and audio per this
section's acceptance.

##### 2026-08-23: safe native call-audio graph gate (Image 210)

Stage 1 subsequently placed and completed a native T-Mobile VoLTE call, but it
had no audio graph. The first Stage-2 speaker graph reached AGM and then failed
closed because its ACDB graph contained the protected-speaker tag `0xc0000029`
and Awinic modules `0x10013d01`/`0x10013d02`. Stock PAL owns the associated
VI/CPS calibration; bypassing that guard or driving the loudspeaker without
that owner is unsafe and ineligible. A read-only ACDB query instead identified
the unprotected handset graph and the stock Awinic `Receiver` profile with
device 1 disabled. The owner authorized only this receiver-earpiece path and a
TX-only fallback; raw or protected loudspeaker output remains excluded.

Image 210 is the safe `handset-two-way` implementation. Its boot-image SHA-256
is `fbb335715feda30733369a8d6888432b93e5e2f744f5c759c648fdbd9a50d6be`;
its open AGM executable SHA-256 is
`6c45e0521c24dfc10efc886a150f1a04de89b829f0f41f34ee076c674072c4da`;
and its integration commit is `e8657b315f935c37d6abfc410a21710daca68604`.
The unarmed run is retained at:

```text
/home/ccheever/n-clear-rung17b-dcm-discovery-call/runs/20260823T112448Z
```

Before temporary boot, the runner used
`cmd connectivity airplane-mode enable`, observed both current voice registry
records at `mVoiceRegState=3` (`POWER_OFF`), and retained 25 seconds of radio
isolation. No call was placed. Both ACDB graphs passed the fail-closed
SP/VI/CPS inspection. The runtime prime-started the RX control-plane graph
without changing the output route, applied only the 17-control handset-mic
route, read a live TX channel map of two channels (`0x00000006`), and prepared
TX successfully. Only after a fresh RX guard did it select
`aw_dev_0_prof=Receiver`, enable device 0, and disable device 1. Post-start RX
and TX guards also passed.

The independent direction records report ready RX route `receiver-earpiece`
on session 106 with three physical controls and ready TX route `handset-mic`
on session 108 with 17 controls. The terminal record is
`rx_ready=1 tx_ready=1 two_way_ready=1`, with setup verified and zero cleanup
failures. No protected-speaker tag, protection module, `Music` profile, or
speaker-diagnostic marker appeared. The run restored exact stock build
2601281407, slot `_a`, airplane mode 0, both SIMs loaded, and stock-kernel
SHA-256 `5cb318637c95ee126e37a6ea34a8cee68fd9c64845f1ee83985ec45f233ddec9`.

This closes only the unarmed graph gate. Rung 17b still requires one attended,
auto-answered call to the consenting N-SILVER peer with independent acoustic
evidence in both directions: tone near N-CLEAR's mic detected on the peer for
TX, and tone injected through the call detected near N-CLEAR's earpiece for
RX. The exact Image 210 per-direction records permit a TX-only result if RX
fails. Do not arm until N-SILVER is USB-visible and the owner confirms the
fleet-listener is ready; retain the physical-device lock, serial pin, radio
POWER_OFF plus 30-second post-observation isolation, receiver-only route,
protection guard, and
exact-stock restore.

The held Step-2 wrapper makes that boundary executable without granting
authority by artifact possession. It requires a fresh owner-go token and an
explicit attended-listen or automated-tone readiness token, holds the peer and
caller locks as one transaction, auto-answers only a live N-SILVER ringing
state, and verifies peer speakerphone selection. Automated mode additionally
locks N-PINK and reduces separate TX/RX recordings with a privacy-closed 100 ms
Hann-window 1 kHz detector; attended mode records nonce-bound direction results.
If N-SILVER's stock audio policy rejects concurrent in-call recording, only the
TX acoustic direction is recorded as infrastructure-inconclusive; the wrapper
still evaluates N-PINK's independent receiver capture, both native graph
directions, every receiver/protection gate, and exact-stock restoration.
Both modes join the acoustic result to the reconstructed Image-210 RX/TX graph
record and an independent exact-stock postflight. This offline preparation
does not permit a call while the peer or acoustic setup is absent. N-PINK USB
enumeration is not an acoustic-readiness signal: the independent rung-20 lane
may enumerate or drop that shared phone during temporary boots. Only an
explicit owner relay naming attended mode or a serialized tone-detect window
may arm this step.

The first explicitly authorized tone-detect arm, transaction
`20260823T214121Z`, stopped safely before a call. Image 210 again reported
independent receiver and handset-mic readiness with every protection check
absent, but IMS WDS start repeatedly returned QMI error 14 and the call gate
ended `prerequisites_ok=0 imsa_status=2`; no dial authorization was sent and
the peer never rang. TX and RX acoustic results are both
infrastructure-inconclusive/not attempted, not negative. No recorder window
began, all temporary recorder/WAV files were absent after cleanup, and N-CLEAR
returned to the exact stock kernel with airplane mode 0 and both SIMs loaded.
Any retry requires another explicit owner relay.

The owner authorized one retry after correcting the host gate to start a fresh
30-second isolation timer only after POWER_OFF is observed. Transaction
`20260823T215242Z` proves `poweroff_verified` at `21:52:48Z`,
`isolation_complete` at `21:53:18Z`, and fastboot boot no earlier than
`21:53:30Z`. Exact Image 210 still passed both native graph directions and all
receiver/protection guards, but every one of eight IMS WDS Start attempts again
returned QMI error 14. The peer never rang and no acoustic recorder window
began, so both directions remain infrastructure-inconclusive/not attempted.
Exact-stock and privacy cleanup passed. No further retry is authorized until
the IMS throttle expiry window has elapsed.

Image 210 did not drop the Stage-1 T-Mobile general-data decoupling: its exact
built-in QMI binary contains the compiled skip path, while the separate
`ims_wds=1` prerequisite caused these gates to close. Current local `main` does
not contain that Builder-2 lineage; a future image rebuild must preserve it
explicitly and receive a new image SHA gate.

Both failed runs exclude the historical missing-admin-PDN cause: mux-1 admin
WDS reached Start success and CONNECTED in the same order as successful Stage
1. The divergence is later. Stage 1 received an IMS-DCM PDP activation and its
first mux-2 IMS Start succeeded; both Stage-2 attempts had zero DCM activations
and eight IMS Starts rejected with error 14. Treat this as network/modem IMS
state, retain N-CLEAR untouched on exact stock with its stock IMS PDN connected,
and wait 45–60 minutes from the `21:56:34Z` restoration before considering any
new explicitly authorized attempt.

##### 2026-08-24: runtime read-only WDS profile resolution (Images 212/213)

Later evidence exonerated the Image-210 call-audio supervision itself. A
one-hour dwell retry still received QMI error 14, and a single unarmed A/B boot
of the exact successful Image-199 artifact also received no IMS-DCM PDP
activation and never made IMSA ready. Across the retained windows the modem
had variously selected T-Mobile, requested Verizon's `vzwims`, or requested no
IMS PDP at all while stock continued to mutate subscription state. Earlier
native starts had also surfaced `INVALID_PROFILE_ID` 235 and `ACL_FAILURE`
1042. The owner therefore accepted persistent stock-managed WDS profile drift
as the working root cause and required native bring-up to stop treating profile
indices as stable ABI.

The shared resolver has a deliberately narrow contract. On a new WDS client it
binds subscription 1, sends read-only Get Profile List for explicit 3GPP
profile type 0, reads each returned APN with Get Profile Settings, and requires
exactly one case-insensitive match for each of `ims`, `linkloca`, and
`fast.t-mobile.com`. The table is capped at 32 entries and APNs at 100 bytes.
Only message IDs `0x002a` and `0x002b` pass its compile-time request allowlist;
create, modify, and delete operations are structurally excluded. Missing or
ambiguous APNs produce a bounded table dump and close every bearer/dial gate.
The resolved indices, rather than retarget constants, feed the admin, IMS,
private IMS-control, historical second-start, and internet Start paths.

The same resolver source and binary are present in both descendant lineages:

- call-only Image 212 derives from Image 199 at commit
  `ff8df0ba93ddcd4ef74877d7e27e7bdd42ced45b`; boot SHA-256 is
  `bb0f647b0c234d631fad854580de18c00a9f89c1a77e1410928b823a6ea8a7c2`;
- receiver-earpiece Stage-2 Image 213 derives from Image 210 at commit
  `ba55bd4028b55f345ec26e59f12899e59a0c1497`; boot SHA-256 is
  `e6c31a0f68d1100900b8d5d61e27bf2a97c59810b4d8c62f310069295a51672f`;
- both embed `expose-qmi-cellular` SHA-256
  `5a8fc4372028c591544118467812f2109f9fe8e8add77808b77e5452f661c009`.

The first Image-212 staging attempt mistakenly combined the Image-210 payload
tree with a call-only archive. Unarmed run `20260824T013016Z` therefore stopped
at payload line 78 when the Stage-2-only `/vendor/dsp` mount target was absent;
the resolver never ran, and any zero-valued profile summary from that run was
only an uninitialized downstream aggregate. The invalid artifact and partial
Builder outputs were retained under explicit `failed-*` suffixes. Corrected
Image 212 is built from the true Image-199 tree, contains neither the Stage-2
flag nor a DSP mount/staging reference, and retains the Image-199 root topology.

The replacement unarmed run is retained at:

```text
/home/ccheever/n-clear-rung17b-dcm-discovery-call/runs/20260824T014433Z
```

It observed radio `POWER_OFF` at `01:44:36Z`, completed the independent
30-second isolation timer at `01:45:06Z`, and began fastboot at `01:45:18Z`.
This time the resolver genuinely executed. Subscription 1 accepted the bind,
and the explicit-3GPP list response contained exactly one entry: profile 1,
APN `fast.t-mobile.com`. The cardinalities were `ims=0`, `linkloca=0`, and
`fast.t-mobile.com=1`, so resolution failed closed before any WDS Start or
IMS-DCM PDP activation. Relative to the retarget assumptions, the internet
profile still equals assumed index 1; IMS cannot resolve and therefore cannot
validate assumed Start index 2 or legacy-control index 1; admin cannot resolve
at all. The retained reduced stock snapshot records T-Mobile as active/default
data subscription 2 on slot 0 and Verizon as subscription 1 on slot 1, while
the QMI resolver's subscription-1 binding returned the T-Mobile internet APN.

No profile write, bearer start, dial-go, peer call, or acoustic capture
occurred. The controller remained `armed=0` and closed with `go_sent=0`.
Postflight independently verified exact stock build 2601281407, slot `_a`,
airplane mode 0, both SIMs `LOADED`, stock-kernel SHA-256
`5cb318637c95ee126e37a6ea34a8cee68fd9c64845f1ee83985ec45f233ddec9`,
fastboot absent, and the N-CLEAR lock free. Per the fail-closed contract, hold
here. The trailing `phase=get-profile-settings ... errno=2` line is not a
failed by-index fallback: no fallback exists in this image. The loop's real
Get Profile Settings for index 1 succeeded, then the cardinality failure
assigned local `ENOENT` while retaining the last phase label.

The retained successful Stage-1 run `20260823T055145Z` has no table
enumeration. It nevertheless proves that IMS profile index 2 existed at that
time: the hardcoded profile-2 Start returned success, mux 2 connected, and
IMSA registered. Its `linkloca` admin Start also connected, but that request
was APN-only and carried no profile-index TLV, so it does not prove that an
enumerable admin profile ever existed.

The owner next authorized one read-only stock-warm-up discrimination. Stock's
reduced telephony snapshot showed T-Mobile IMS on phone 0/subscription 2/APN
`ims` currently `CONNECTED` before any radio mutation. The exact same Image
212 and isolation recipe then ran unarmed; evidence is retained at:

```text
/home/ccheever/n-clear-rung17b-dcm-discovery-call/runs/20260824T015354Z
```

The table expanded from one to six entries: index 1
`fast.t-mobile.com`, index 2 `ims`, index 3 `sos`, index 4 `tmus`, index 5
`h2g2`, and index 6 `pcweb.tmobile.com`. This confirms the procedural half of
the hypothesis: normal stock IMS bring-up reprovisioned the missing IMS
profile at the exact historical index. It did **not** create an enumerable
`linkloca` profile. Resolution therefore still failed closed with
`ims_matches=1 admin_matches=0 internet_matches=1`, zero profile writes, zero
WDS Starts, and zero dial-go. The modem independently sent two IMS-DCM
PDP_ACTIVATE requests during the bounded observation, but no IMS bearer was
started and IMSA did not become ready.

The evidence established that `linkloca` is intentionally APN-only: the known
successful Stage-1 admin request used the APN and fixed ext-tech/call-type
selectors without a profile index. The owner subsequently directed the shared
resolver to require only `ims` and `fast.t-mobile.com`, retain `linkloca` on
the exact APN-only Start, and keep the read-only fail-closed table contract.
The warm-up run restored exact stock build 2601281407, slot `_a`, airplane mode
0, both SIMs `LOADED`, the exact stock-kernel hash, fastboot absent, and the
N-CLEAR lock free. Image 213 remains unbooted, and no armed tone-detect call is
authorized by this evidence.

##### 2026-08-24: APN-only admin contract and stock-warm-up freshness

The shared contract change is committed in the Image-199 call-only lineage as
`a5e75c09ef6a54665660ed25b84355837aca5880` and in the Image-210 Stage-2
lineage as `e78292a278b7ec8479376566a14d5dfcf70008d3`. It resolves exactly one
`ims` and one `fast.t-mobile.com` profile on subscription 1, retains the
bounded table dump, and emits no profile writes. Admin uses the exact 24-byte
`20260823T055145Z` request: APN `linkloca`, family 6, extended technology
`0x8888`, and call type 1, with profile TLV `0x31` absent. The host exact-wire
test rejects every one-byte mutation.

Call-only Image 214 has boot SHA-256
`d9a8a02d7c7ef117800e035ff5d2e3d35b222052ff6740db74a4f9278beeee3b`.
Unbooted receiver-earpiece Image 215 has boot SHA-256
`a7d4f1167f2db325783326d9430908883d237454512081d7bba03e658be3bdfd`;
it reuses the exact Image-210 AGM and FastRPC binaries. Both embed
`expose-qmi-cellular` SHA-256
`08ce58bcf7b1ec0ecad3202a06adbae11029218434946a28d68ded585a308857`.

The single authorized unarmed Image-214 validation is retained at:

```text
/home/ccheever/n-clear-rung17b-dcm-discovery-call/runs/20260824T033519Z
```

The stock preflight reported T-Mobile IMS currently `CONNECTED`, but its last
retained connection event was approximately 98 minutes old. Native enumeration
then returned only profile 1 `fast.t-mobile.com`; `ims` index 2 was absent.
Resolution failed closed before the APN-only admin request, any WDS Start,
PDP_ACTIVATE, dial authorization, call, or acoustic capture. This does not
invalidate the APN-only wire contract; that request was never reached.

By contrast, the six-profile run `20260824T015354Z` followed a stock IMS
connection event only about six minutes old. The procedural gate must therefore
prove a fresh stock IMS registration event within a bounded interval, not just
accept a stale `CONNECTED` registry row whose dynamically provisioned profile
has already disappeared. Image 214 restored exact stock build 2601281407, slot
`_a`, airplane mode 0, both SIMs `LOADED`, the exact stock-kernel hash,
fastboot absent, and the N-CLEAR lock free. No second validation or armed
tone-detect run follows without a new owner relay; Image 215 remains unbooted.

### 17c. SMS

Send one SMS through the native telephony service and receive an independently
originated reply. Bind both directions to the installed SIM, registered
network, modem service, message identity, and visible Expose surface without
retaining unnecessary counterpart content or subscriber identifiers. Repeat
receipt from the accepted rung-9b idle state; that run may jointly satisfy the
SMS row of rung 10b when both evidence contracts pass.

MMS, group messaging, rich chat, and a production Messages application are
outside this first discriminator. Modem registration, a QMI send response, or
a message observed only in stock Android does not complete it.

### 17d. Emergency-call readiness

Emergency calling is a safety architecture boundary, not an ordinary attended
bench call. Freeze the emergency-number recognition and routing rules, SIM/no-
SIM behavior, radio and location prerequisites, lock-screen affordance,
failure/fallback UI, audio routing, and the exact carrier or laboratory method
that could validate the path legally and safely. Exercise all non-network
branches with a simulator or controlled harness and retain a reviewable trace.

No agent or ordinary rung procedure may place a live emergency call. Any
network-connected validation requires a separate reviewed plan, explicit
human authorization, and coordination with a carrier, emergency-call test
facility, or other competent authority. This rung completes on an accepted,
exercised readiness case and controlled validation result—not on an
unauthorized call to a public-safety answering point.

### 17e. Fleet-to-fleet native SMS

Two Expose phones text each other back and forth over the real network, each
running the native stack with no Android userspace. Phone A natively sends an
SMS to phone B's number and B natively receives and renders it on the Expose
surface; then B natively sends a reply that A natively receives. This is a
concrete, self-contained demonstration of rung 17c's send-and-receive contract
using two fleet units rather than an external counterpart, and it forces the
receive path — MT message routing, new-message indication handling, PDU read,
and acknowledgement — that a send-only result does not.

Native SMS send is already proven (Image 194, 2026-08-23: the native WMS client
replays stock's pre-send WMS init — Set Routes `0x0032`, Set Event Report
`0x0001`, subscription binds — then Raw Send `0x0020`, and the modem delivered a
real SMS to an external phone; see
`docs/exact-drm-pixel-runs/20260823T021312Z-n-clear-rung17c-native-sms-delivered.md`).
The new work is native receive on both ends and the round trip. Use two
T-Mobile fleet phones (their SIMs are voice+SMS+data provisioned, unlike the
earlier Verizon SMS-only line); the natural pair is N-PINK (`+1 650-468-1718`)
and N-SILVER (`+1 650-444-6497`), leaving N-CLEAR for concurrent voice work.
Minimize retained counterpart content and subscriber identifiers. A message
observed only in stock Android, a bare QMI send response, or delivery in one
direction only does not complete this rung; both phones must send and receive
natively.

### 18. Bluetooth headset

Bring up the controller through the native kernel/firmware path identified by
LLP 0156, pair a headset through an Expose-owned service and UI, persist the
bond across reboot, and reconnect without a development host. Media playback
must reach the headset, and a rung-17b call must carry remote audio to it and
headset-microphone audio back to the call. Local speaker/microphone fallback
must still work after disconnect. Controller enumeration or a successful HCI
command alone does not complete the rung.

### 19. GNSS location

From a cold GNSS state, use the selected native location path to obtain a real
outdoor fix, retain time-to-first-fix and reported accuracy without retaining
an unnecessarily precise long-term location history, and render the fix on a
simple Exact map or coordinate surface. Suspend and resume once, then obtain a
second fix. A parsed assistance file, satellite enumeration, or stock-Android
location does not complete the rung.

### 20. Core phone sensors

Stream real samples from proximity, ambient light, accelerometer, and
gyroscope through the selected native sensor service. The owner must be able
to cover/uncover the proximity sensor, change illumination, and rotate/move
the phone while the visible values respond in the expected direction. Close
all streams, complete one accepted suspend/wake cycle, reopen them, and repeat
one response from each sensor without rebooting a vendor policy stack.

This is the early shape-3 discriminator identified by LLP 0156: on this device
the likely boundary is a QMI client to the Qualcomm sensor DSP rather than
direct application-processor I2C. Ambient-light policy may later feed display
brightness and proximity policy may later blank the screen during calls, but
those product policies do not substitute for proving the native data path.

## Owner decisions

Recorded from Charlie's direct instructions in the retained project
conversation on 2026-08-05, 2026-08-07, 2026-08-16, and 2026-08-18. The initial decisions
moved this Plan from `Draft` to `Active`; later decisions define how to operate
it and how the modem checkpoint is split.

**One flexible owner-facing track.** Product moments and platform-viability
work share this list so Charlie can keep one focus model. The first incomplete
rung is the default, not a gate. Work may skip blocked or lower-leverage rungs
and may advance independent rungs in parallel, but all status returns here;
there is no second viability spine for the owner to manage. This changes
sequencing semantics, not evidence or authorization boundaries.

**Rung 1 runs on N-SILVER first.** Not the credited `N-CLEAR` lane. The
FocalTech findings are high-confidence but rest on a build transfer assumption
(`2603231635` evidence, `2601281407` installed), and a first touch attempt is
the wrong thing to spend the credited lane on.

**Rung 1 is tap alone; haptics follows immediately as rung 1b.** The original
Plan bundled them. Splitting keeps the first run's success condition single
and unambiguous — a run that half-works is a run you have to argue about —
while keeping the click close enough behind it that the combined moment still
lands. The haptics inventory that was a prerequisite to 1b is now resolved.

**Rung 7's flash is authorized in principle.** Charlie: "It's fine whenever
you want to do it. I got these phones for this purpose." This lifts the
*owner-approval* half of LLP 0151's stop boundary for the Nothing persistence
path. It does **not** relax how: LLP 0120 S1a/S1b, the `metadata` target
already recorded in `docs/nothing-rootfs-target-decision.md`, LLP 0107's
persistent-write evidence discipline, LLP 0113's recovery mapping, and the
serialize-one-unit-first rule all still govern, and the concrete procedure
should still be reviewed before it runs. Read as scoped to the Nothing lane's
S1b persistence work — not as blanket authority for unrelated device
mutation, EDL operations, or Pixel bootloader work. Say so if that reading is
narrower or broader than intended.

**Rung 2 does CPU text first, then evaluates both Skia and Vello.** The
CPU-first split is confirmed. The follow-up is not a paper comparison: build
text-drawing output from both and bring the results back for Charlie to look
at. LLP 0003 stays the owner of the eventual decision; this supplies it with
rendered evidence rather than argument.

**Telephony and camera are long-running research projects whose feasibility
work starts early.** Their polished product moments need not block unrelated
ladder progress, but their architectural discriminators move near the front of
the risk-retirement order so a native-path failure is learned while there is
still time to react. This does not resolve the native-only question LLP 0156
raised: LLP 0104's authority note still reserves both as native-only, and
whether that survives contact with the modem or camera protocol is a result
for those research projects rather than a precondition for starting them.

**Cellular data and a phone call are separate modem checkpoints.** Rung 17
proves general-purpose IP data over the cellular bearer with Wi-Fi disabled;
rung 17b proves a connected call with two-way audio. Neither completion waives
the other's evidence. This makes LLP 0104's separate Bar B requirements visible
on the owner-facing track and keeps the likely-earlier data path from inheriting
VoLTE/IMS and call-audio work.

## Governance

Most rungs are ordinary reversible work and proceed under LLP 0151's standing
execution authority without an Accepted Plan. The following categories do not:

- **Attended on-device observation.** Any rung whose evidence is "the owner
  saw it" needs Charlie present, which is a hard rate limit on iteration.
  Agents should bring each to a concise, reviewed, host-validated procedure
  before asking for that time, per LLP 0151.
- **Rungs 7b/7c persistent mutation.** Materially modifying the boot chain,
  inactive slot, rollback state, recovery state, or user data is a human stop
  boundary. The existing rung-7 authorization is scoped to the recorded S1b
  persistence path; it is not blanket authorization for 7b or 7c.
- **Rung 17d emergency-network validation.** No ordinary execution authority
  permits a live emergency call. Its separate safety, carrier/facility, and
  human authorization boundary is part of the rung.

`Active` status is honest here: this Plan sequences work under authority
defined elsewhere. Its status does not independently authorize a device
mutation, credited run, or emergency-network action.

## What this Plan does not do

It does not change LLP 0104's bars, LLP 0151's credited-pixel boundary
(`N-CLEAR` only — the 2026-08-04 run was `N-SILVER` and non-credited), or the
LLP 0136 launch ladder. It does not authorize any device action. It does not
decide the 2D graphics API (LLP 0003) or the system-UI architecture (LLP
0144). Rungs may be reordered as evidence arrives; the ordering is a bet on
momentum, not a dependency proof, except where a rung names a real dependency.
Skipping or parallelizing a rung changes only work order: it does not reduce
that rung's acceptance evidence, transfer success between devices, or grant
authority for a physical action.

## Resolved questions

1. **Haptics identity and command path.** The actuator is an ICSense RT6010 at
   I2C address `0x5f`, driven by `hapticdrv.ko`; it does not expose evdev force
   feedback. A stock-AAC-produced Richtap RTP payload, issued only after an
   authenticated Exact tap, produced felt haptics on N-SILVER.
2. **Glyph hardware shape.** The Glyph is two Awinic AW20144 I2C LED-matrix
   controllers at stock addresses `0x20` and `0x21`, with
   `leds-aw20144.ko` exposing LED-class whole-bank brightness and a frame-like
   PWM map rather than DRM. The exact `2601281407` module was found in the
   local N-SILVER recovery archive and is packaged in image 186. Native binding
   of both clients remains an evidence question below.

## Open questions

1. ~~Should the rung-1 initramfs construction be fixed, or explicitly retired
   in favor of a clean, pinned ACM-163-derived path?~~ Resolved 2026-08-08:
   retired, and the "dies unpacking initramfs" premise was itself a
   misdiagnosis (see the rung-4 note and
   `issues/20260807-rung4-initramfs-regression.md`).
2. ~~Where can the exact `2601281407` `leds-aw20144.ko` be acquired and
   packaged for the bounded Glyph run?~~ Resolved 2026-08-07: it was already
   present in the local `vendor_dlkm` recovery archive, manifest-verified, and
   is packaged in image 186 (see the rung-3 note).
3. ~~On N-SILVER, does the second AW20144 client at `0x21` exist and bind
   while one `matrix-leds` class device spans both controllers, or did only
   `0x20` bind?~~ Resolved 2026-08-08 by image 187's I2C inventory: `0x21`
   exists with `driver=none`; only `0x20` bound, and its bank lit the whole
   visible ring. Follow-up in
   `issues/20260808-glyph-0x21-client-unbound.md`.
4. Does the WLAN path map to `ath11k`, `ath12k`, or a downstream-only driver?
5. ~~Does native ASoC produce usable PCM without vendor ACDB data?~~ Resolved
   2026-08-17 for the bounded speaker case: the native AGM/ASoC path produced
   independently recorded sound after matching the stock stereo/S32 endpoint.
   Tuned media quality and broader route policy remain outside rung 11.
6. What is the stock SGM38120 power sequence that rung 9 inherits directly
   from the D3 record?
7. What specific small surface will define the real-app acceptance story?
8. At what checkpoint should N-SILVER's noncredit diagnostics transfer to the
   credited N-CLEAR lane?
9. Which native QMI/IMS service sequence is sufficient for rungs 17b/17c on
   N-CLEAR, and which call/SMS policy must Expose own above that wire path?

## Risk-retirement priority

This is a second view over the same ladder, not a second roadmap. The numbered
ladder preserves stable owner-facing handles and visceral momentum; this list
orders the **incomplete** rungs by current architectural uncertainty, cost of
late discovery, and lead time. It is the default order for feasibility spikes,
not a dependency waiver. Cheap reconnaissance on several rows may run in
parallel, and every credited completion still uses the acceptance boundary in
its own section.

1. **Rung 10 — suspend and wake.** It is already active and presently exposes
   a real device-specific wake failure; close the local primitive before
   building daily-driver power assumptions above it.
2. **Rung 17b — native VoLTE phone call.** IMS availability, carrier
   registration, incoming-call delivery, and call-audio policy could expose a
   prohibited vendor-stack dependency. Start the ugly discriminator now even
   if the polished attended call remains late.
3. **Rung 17c — SMS.** It is a relatively cheap second probe of the native
   modem-control and event-delivery architecture and feeds rung 10b.
4. **Rung 9 — power, charging, and thermal sanity.** Remove diagnostic rail
   forcing and validate trustworthy battery/charger state before extended or
   unattended runs depend on it.
5. **Rung 9b — daily-driver standby.** Overnight registered idle is the first
   honest battery-life discriminator and the state from which remote wake must
   work.
6. **Rung 10b — event wake from idle.** Incoming call, SMS, alarm, and
   notification jointly test kernel wake, modem persistence, lifecycle, and
   system-service policy.
7. **Rung 7b — untethered cold boot.** Until Expose owns a durable boot path,
   temporary success does not establish an operating system on the device.
8. **Rung 7c — trustworthy update and recovery.** Trust anchor, A/B commit,
   bad-update rollback, data survival, recovery, and factory reset can force
   boot-chain and product-posture decisions and are expensive to retrofit.
9. **Rung 16 — native camera preview.** Camera is already an active native-only
   research project with a high-complexity private device protocol; learn any
   architectural wall early.
10. **Rung 14b — hostile two-app platform vertical.** This is the earliest
    integrated disproof test for app identity, sandboxing, capability authority,
    lifecycle, storage, compositor isolation, and crash containment.
11. **Rung 20 — core phone sensors.** Qualcomm sensor-DSP QMI is an unpriced
    shape-3 dependency; proximity also feeds credible call behavior.
12. **Rung 18 — Bluetooth headset.** Probe controller firmware and native HCI
    first; complete call audio after 17b exposes the route.
13. **Rung 19 — GNSS location.** Establish the native coprocessor/protocol path
    and one real fix before location-dependent shell and emergency work assumes
    it exists.
14. **Rung 17d — emergency-call readiness.** The safety and carrier-validation
    plan must mature early, while any network-connected test remains separately
    controlled.
15. **Rung 8 — measured 120 Hz interaction.** Important product quality, but
    the current 40–60 fps proof makes this optimization risk rather than a basic
    feasibility cliff.
16. **Rung 12 — on-screen keyboard.** Required for use, but its narrow first
    slice builds on already proven touch, text, focus, and Exact state updates.
17. **Rung 14 — one named real-app surface.** Product integration matters, but
    it should consume the riskier platform boundaries above rather than hide
    their absence inside a friendly single process.
18. **Rung 6 — fling physics.** The mechanism exists and the gap is chiefly
    content shape and feel tuning; deferring it is least likely to reveal an
    existential device or architecture failure.

Completed rungs are omitted from this ranking. Re-rank after any result that
changes a dependency shape, product-bar requirement, authorization boundary,
or credible fallback.
