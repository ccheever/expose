# LLP 0157: The Visceral Checkpoint Ladder

**Type:** Plan
**Status:** Active
**Systems:** Product, Input, Graphics, Audio, Haptics, Power, Storage, Device Support
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-04
**Revised:** 2026-08-07 (rung 1b complete: genuine Exact taps felt through RT6010)
**Related:** LLP 0003, LLP 0007, LLP 0014, LLP 0034, LLP 0104, LLP 0107, LLP 0113, LLP 0120, LLP 0122, LLP 0133, LLP 0136, LLP 0137, LLP 0141, LLP 0151, LLP 0155, LLP 0156, docs/nothing-rootfs-target-decision.md, docs/nothing-sensor-driver-map.md, docs/exact-drm-pixel-runs/20260805T011407Z-n-silver-exact-on-nothing-phone.md, docs/exact-drm-pixel-runs/20260806T212451Z-n-silver-real-touch-into-exact.md

## Summary

After Exact rendered `Count: 0` and `Count: 1` on the Nothing Phone's panel on
2026-08-04, Charlie set the sequencing method for what follows:

> Move through a series of viscerally fulfilling checkpoints that feel like
> magical moments on the journey, the way that getting Exact running enough to
> make pixels did.

This Plan records that ladder. It is a **sequencing plan, not a scope
expansion** — every rung already belongs to some existing LLP. What it adds is
an ordering chosen for momentum and for cheap falsification, plus an honest
per-rung statement of what is known, what is unknown, and what the first
action is.

The structural finding that drove the ordering: **rungs 1 through 4 are all
unlocked by one piece of work.** Getting `fts_ts` to bind and an evdev decoder
feeding `PointerEvent` opens tap, haptics-on-tap, and scroll — three of the
best moments available — off a single investigation.

**Rung 1 completed on 2026-08-06.** A real `fts_ts` ABS_MT contact from
N-SILVER reached the Exact-issued handler through Expose's input router and
exact-adapter, and the owner saw `Count: 0` become `Count: 1` under his finger.
The synthetic activation used by the earlier pixel run was not involved.

**Rung 1b completed on 2026-08-07.** Fourteen live `fts_ts` taps committed
through Exact, advanced Count 0 through Count 14, and each issued one bounded
stock-AAC-produced RT6010 RTP pulse. All 14 starts read active and all 14
explicit stops read idle; the owner felt the haptics.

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
| 3 | Glyph lights up | Nothing's Glyph responds to Expose | days after inventory | routine + attended run |
| 4 | Fling scroll at 120 Hz with real physics | A list tracks your finger and decelerates correctly | week–weeks | routine + attended run |
| 5 | Wi-Fi | Device is on the network | weeks | routine |
| 6 | On-screen keyboard | You type your name | week | routine |
| 7 | Sound | Audio plays from the speaker | weeks | routine + attended run |
| 8 | Something that feels like a real app | Live data, touch, text, in one surface | capstone | routine |
| 9 | Cold boot into Expose, no tether | Power on; it comes up in Expose | — | **LLP 0120 S1b; owner-authorized flash** |
| 10 | Suspend and wake | Power off, power on, state intact | weeks | routine + attended run |
| 11 | GPU-composited at 120 Hz | The same UI, now accelerated | months | routine |
| 12 | Camera preview | A viewfinder frame | later trophy | Bar B native-only |
| 13 | Modem | A call | deliberately last | see LLP 0019 |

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
in days and looks real immediately. GPU acceleration then becomes rung 11, and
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

Inventory now identifies two Awinic AW20144 I2C LED-matrix controllers at
addresses `0x20` and `0x21`, both driven by `leds-aw20144.ko`. Each has 144 PWM
slots, a functional LED-class whole-bank brightness control, and a direct
frame-like brightness map. It is not a DRM framebuffer. Vendor userspace and
the five external stock-effect files are unnecessary for the rung-3 success
condition, which is only to make the Glyph visibly light and then turn it off.

The next bounded experiment is to acquire the exact `2601281407` module,
bind both clients, inventory their LED-class nodes, and write one conservative
nonzero/zero level. If uniform brightness does not expose a useful visible
segment, map one low-brightness slot at a time; do not expand the rung into
Nothing animation reproduction or `/dev/led_strips` streaming.

### 4. Fling scroll

The most convincing rung on the ladder. A tap proves input is wired; a list
that tracks a finger at 120 Hz and decelerates correctly is what people
actually judge a phone by. It is also the first rung where **latency becomes
visible**, making it the first real test of the performance thesis rather than
an assertion of it. LLP 0034 specifies the physics; the 120.3 Hz timing
generator is already measured.

### 5. Wi-Fi

Promoted above the modem deliberately. Per LLP 0156 this is dependency shape
1+2 — firmware plus a kernel driver — not a vendor-userspace problem. Stock
shows CNSS + `qca_cld3`, `bluetooth.ko`/`btqca.ko`, and firmware at
`/vendor/bt_firmware`. Whether the WLAN path maps to `ath11k`, `ath12k`, or a
downstream-only host driver is an open question carried from
`docs/driver-study-initial-notes.md`.

Wi-Fi is also the cheapest unlock for rung 8: an app that cannot reach the
network is not one.

### 7. Sound

Basic PCM should be native through ASoC. The open question from LLP 0156 is
whether vendor ACDB calibration is load-bearing for plain output or only for
tuned paths. Audio's usecase-to-topology policy is the other genuinely
island-eligible subsystem, but that only matters for quality, not for
first sound.

### 9. Cold boot into Expose

Every run so far is `fastboot boot` — temporary, tethered, returning to stock.
The first cold power-on into Expose is the ownership moment, and it deserves
to be named rather than stumbled into.

This is **LLP 0120 S1a/S1b**, not LLP 0137's Gate A. Gate A is the
vendor-island ladder (Gate A authorizes building an island from static
analysis; Gate B0 is the first gate permitting any vendor-island userspace to
execute; B1 authorizes creditable execution). Gate A-0 is a separate
determination covering lawful provenance of device-sourced artifacts and flash
authority. Neither governs this rung.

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

### 10. Suspend and wake

The least glamorous rung and strategically the most valuable. Power management
is the classic reason alt-OS phones are unusable as daily drivers, and the
current position is explicitly weak: the D3 record states that rail forcing is
a diagnostic and "what stock does to open these rails, and when, remains
unknown." Finding out early beats finding out at LLP 0136 Rung 1.

### 12–13. Camera and modem

Named for completeness and deliberately last. Both are Bar B native-only per
LLP 0104's authority note, both are shape-4-heavy per LLP 0156, and neither
offers a payoff proportional to its cost at this stage. A successful modem
registration is not a magical moment; a phone call is, and it is much further
away than the ladder above.

## Owner decisions

Recorded 2026-08-05 from Charlie's direct instruction in the retained project
conversation. These are what moved this Plan from `Draft` to `Active`.

**Rung 1 runs on N-SILVER first.** Not the credited `N-CLEAR` lane. The
FocalTech findings are high-confidence but rest on a build transfer assumption
(`2603231635` evidence, `2601281407` installed), and a first touch attempt is
the wrong thing to spend the credited lane on.

**Rung 1 is tap alone; haptics follows immediately as rung 1b.** The original
Plan bundled them. Splitting keeps the first run's success condition single
and unambiguous — a run that half-works is a run you have to argue about —
while keeping the click close enough behind it that the combined moment still
lands. Haptics inventory (open question 3) should complete before 1b is
scheduled, not before rung 1.

**Rung 9's flash is authorized in principle.** Charlie: "It's fine whenever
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

## Governance

Most rungs are ordinary reversible work and proceed under LLP 0151's standing
execution authority without an Accepted Plan. Two categories do not:

- **Attended on-device observation.** Any rung whose evidence is "the owner
  saw it" needs Charlie present, which is a hard rate limit on iteration.
  Agents should bring each to a concise, reviewed, host-validated procedure
  before asking for that time, per LLP 0151.
- **Rung 9's flash.** Materially modifying a physical device is a human stop
  boundary. It requires the S1b machinery and explicit owner authorization,
  not this Plan.

`Active` status is honest here: this Plan sequences work that is already
authorized elsewhere. Its status does not independently authorize rung 9.

## What this Plan does not do

It does not change LLP 0104's bars, LLP 0151's credited-pixel boundary
(`N-CLEAR` only — the 2026-08-04 run was `N-SILVER` and non-credited), or the
LLP 0136 launch ladder. It does not authorize any device action. It does not
decide the 2D graphics API (LLP 0003) or the system-UI architecture (LLP
0144). Rungs may be reordered as evidence arrives; the ordering is a bet on
momentum, not a dependency proof, except where a rung names a real dependency.

## Open questions

1. What haptics part is on the Nothing 4a Pro, and does it expose force
   feedback through evdev?
2. Is the Glyph an LED-class device, a simple I2C device, or a vendor
   userspace dependency?
3. Does the WLAN path map to `ath11k`, `ath12k`, or a downstream-only driver?
4. Does native ASoC produce usable PCM without vendor ACDB data?
5. What is the stock SGM38120 power sequence — the open question rung 10
   inherits directly from the D3 record?
