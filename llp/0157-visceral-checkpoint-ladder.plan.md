# LLP 0157: The Visceral Checkpoint Ladder

**Type:** Plan
**Status:** Active
**Systems:** Product, Input, Graphics, Audio, Haptics, Power, Storage, Networking, Telephony, Cellular, Device Support
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-04
**Revised:** 2026-08-16 (rung 17 split into cellular data and phone call; rung 11 audio probe status)
**Related:** LLP 0003, LLP 0007, LLP 0014, LLP 0019, LLP 0034, LLP 0040, LLP 0104, LLP 0107, LLP 0113, LLP 0120, LLP 0122, LLP 0133, LLP 0136, LLP 0137, LLP 0141, LLP 0151, LLP 0155, LLP 0156, LLP 0162, docs/nothing-rootfs-target-decision.md, docs/nothing-sensor-driver-map.md, docs/exact-drm-pixel-runs/20260805T011407Z-n-silver-exact-on-nothing-phone.md, docs/exact-drm-pixel-runs/20260806T212451Z-n-silver-real-touch-into-exact.md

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
| 7 | Cold boot and persistent rootfs — **stage 7a complete 2026-08-12** (a marker written from the Expose surface survived a physical power cycle); 7b (untethered `boot_a`) remains | Power on reaches Expose without the tether and state survives | 7a complete; 7b unauthorized | **LLP 0120 S1b; owner-authorized flash** |
| 8 | Measured 120 Hz interaction | The proven scroll path presents at measured 120 Hz | prove-sampled decoupling landed (image 201: ~16–25 ms ≈ 40–60 fps, ~7× over 193's ~157 ms); 120 Hz (8.3 ms) still needs the render/aarch64/dirty-rect follow-on | routine + attended run |
| 9 | Power and thermal sanity | An extended session is stable without diagnostic rail forcing | weeks | routine + attended run |
| 10 | Suspend and wake | Screen off/on returns with state intact | weeks | routine + attended run |
| 11 | Sound | Audio plays from the speaker | weeks | routine + attended run |
| 12 | On-screen keyboard | You focus a field and type your name | week–weeks | routine + attended run |
| 13 | Wi-Fi with visible data | Exact renders a changing value fetched over Wi-Fi | weeks | routine + attended run |
| 14 | One named real-app surface | Persistent state, touch, text, and live data work together | capstone | routine + attended run |
| 15 | GPU-composited UI | The same accepted interaction is GPU-accelerated | months | routine |
| 16 | Camera preview | A viewfinder frame | later trophy | Bar B native-only |
| 17 | Cellular data | With Wi-Fi disabled, Exact renders a changing value fetched over the modem | deliberately late | **Bar B native-only**; see LLP 0019 and LLP 0040 |
| 17b | Phone call | A call connects with working two-way audio | deliberately last | **Bar B native-only**; see LLP 0019 |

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
`EXPOSE_TEXT_RASTERIZER=exposure-sans`. The static stage0 payload embeds the
Regular 400 and Bold 700 TTF instances (893,960 bytes total) and reads no font
from the phone filesystem. Exposure Sans is a modified version of Inter,
copyright (c) 2016 The Inter Project Authors, used under the SIL Open Font
License 1.1; the embedded faces ship with `OFL.txt` alongside them (LLP 0158).

The interim dependency is `ttf-parser` with only its `std` feature: one
pure-Rust, zero-transitive-dependency font parser feeding an in-tree
nonzero-winding grayscale scan converter. It deliberately performs no
OpenType shaping, bidirectional layout, advanced ligatures, font fallback, or
TrueType hint execution. It is suitable only for the rung's embedded,
trusted-font Latin UI target and does not revise LLP 0006's eventual
FreeType/HarfBuzz/Skia direction. Host specimens live under
`docs/text-rasterization-samples/`.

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

The concrete procedure is drafted in
[LLP 0162](./0162-nothing-s1b-cold-boot-persistence-procedure.plan.md)
(`Draft`, awaiting owner review). It splits this rung into stage 7a — the
metadata-only S1b persistence proof from a `fastboot boot`-supplied image,
which is what the existing authorizations cover — and stage 7b, the `boot_a`
install that actually removes the tether, which it does not authorize. It
recommends N-SILVER as the first unit and records the contradictions it found
among the governing documents.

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
`587cfb4`) and validated to the tap prompt before the write. Stage 7b (the
`boot_a` install that removes the tether) remains separately unauthorized.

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

### 10. Suspend and wake

The least glamorous checkpoint is strategically one of the most valuable.
Screen off must quiesce display, touch, and haptic state; wake must restore the
same Exact state and accept the next real input. Power management is a classic
reason alternative phone systems become unusable, so this stays ahead of the
app capstone even though the flexible track permits earlier work elsewhere.

### 11. Sound

Basic PCM should be native through ASoC. The open question from LLP 0156 is
whether vendor ACDB calibration is load-bearing for plain output or only for
tuned paths. Audio's usecase-to-topology policy is the other genuinely
island-eligible subsystem, but that only matters for quality, not for first
sound. The first success condition is one bounded speaker tone or sample with
an explicit stop, not tuned media playback.

**2026-08-16 status (not complete).** Temporary-boot probes on N-SILVER
through image 210 bring the ADSP up, get APM ready, enumerate soundwire /
WCD9378 / AW882xx / stub-codec, and run `sun-asoc-snd` probe. Probe returns
`-EPROBE_DEFER` (`devices_deferred` = `soc:spf_core_platform:sound`). There
is still no ALSA card and no tone. See
`issues/20260812-rung11-audio-phase1-card-enumeration-blocked.md`.

### 12. On-screen keyboard

The first keyboard target is intentionally narrow: focus one Exact text field,
show a touch keyboard, and type a short Latin name into the field. It requires
focus, key intent, insertion, deletion, and visible caret/state updates. It
does not require international IME policy, predictive text, autocorrection,
selection handles, or a production keyboard layout.

### 13. Wi-Fi with visible data

Per LLP 0156, Wi-Fi appears to be dependency shape 1+2 — firmware plus a
kernel driver — rather than a vendor-userspace problem. Stock shows CNSS plus
`qca_cld3`, while whether the host path maps to `ath11k`, `ath12k`, or a
downstream-only driver remains open.

Association or a successful ping is useful machine evidence but not the
visceral checkpoint. Completion requires Exact to render a changing value
fetched over the connection, with the network identity and request recorded.
That makes the result visible and directly feeds the app surface.

### 14. One named real-app surface

Do not begin this rung while its product is still called “something that feels
like a real app.” Choose one surface and freeze a small acceptance story first.
It should combine persisted local state, touch, real text, and at least one
live value in a coherent interaction. This is a capstone over earlier rungs,
not permission to invent a general application framework inside the demo.

### 15. GPU-composited UI

Run the same already accepted surface through the selected GPU path and
compare pixels, latency, cadence, and power against the CPU path. GPU work
remains late because Skia/Vello/Adreno integration can consume months while
producing no new human capability. Measurement may move it earlier if the CPU
path cannot sustain rung 8, but prestige alone does not.

### 16. Camera

Named for completeness and deliberately late. Camera is Bar B native-only per
LLP 0104's authority note, is shape-4-heavy per LLP 0156, and does not offer a
payoff proportional to its cost at this stage.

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

### 17b. Phone call

The later modem checkpoint is a connected call with working two-way audio, not
mere registration or a successful dial request. It owns the voice-specific
VoLTE/IMS and call-audio work that rung 17 intentionally excludes. Completing
17b does not substitute for rung 17's general-purpose cellular-data evidence.
The modem remains Bar B native-only per LLP 0104 and shape-3/4-heavy per LLP
0156, so this stays deliberately last.

## Owner decisions

Recorded from Charlie's direct instructions in the retained project
conversation on 2026-08-05, 2026-08-07, and 2026-08-16. The initial decisions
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

**Telephony and camera become long-running research projects, not launch
blockers** — started once more of the ladder works. This sets their *priority*,
and deliberately does not resolve the native-only question LLP 0156 raised:
LLP 0104's authority note still reserves both as native-only, and whether that
survives contact with the modem is a question for inside those research
projects rather than a precondition for starting them.

**Cellular data and a phone call are separate modem checkpoints.** Rung 17
proves general-purpose IP data over the cellular bearer with Wi-Fi disabled;
rung 17b proves a connected call with two-way audio. Neither completion waives
the other's evidence. This makes LLP 0104's separate Bar B requirements visible
on the owner-facing track and keeps the likely-earlier data path from inheriting
VoLTE/IMS and call-audio work.

## Governance

Most rungs are ordinary reversible work and proceed under LLP 0151's standing
execution authority without an Accepted Plan. Two categories do not:

- **Attended on-device observation.** Any rung whose evidence is "the owner
  saw it" needs Charlie present, which is a hard rate limit on iteration.
  Agents should bring each to a concise, reviewed, host-validated procedure
  before asking for that time, per LLP 0151.
- **Rung 7's flash.** Materially modifying a physical device is a human stop
  boundary. It requires the S1b machinery and explicit owner authorization,
  not this Plan.

`Active` status is honest here: this Plan sequences work that is already
authorized elsewhere. Its status does not independently authorize rung 7.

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
5. Does native ASoC produce usable PCM without vendor ACDB data?
6. What is the stock SGM38120 power sequence that rung 9 inherits directly
   from the D3 record?
7. What specific small surface will define the real-app acceptance story?
8. At what checkpoint should N-SILVER's noncredit diagnostics transfer to the
   credited N-CLEAR lane?
9. On N-SILVER, what exact modem-firmware, QRTR/QMI, and `rmnet` closure is
   required for a native cellular bearer, and can ModemManager drive it without
   importing Tier 4 vendor policy?
