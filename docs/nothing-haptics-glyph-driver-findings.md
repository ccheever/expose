# Nothing Phone (4a) Pro Haptics and Glyph Driver Findings

This note answers open questions 3 and 4 in
[LLP 0157](../llp/0157-visceral-checkpoint-ladder.plan.md): what implements
haptics and the Glyph on the Nothing Phone (4a) Pro, and whether either is a
cheap native Linux path. The artifact handling and evidence boundaries follow
[LLP 0118](../llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md#35-artifact-provenance-rules).

No vendor-derived binary, extracted filesystem, disassembly, decompiler
output, or raw device-tree payload is tracked here. This document contains
metadata, symbol and string observations, and bounded behavioral conclusions.
All extraction and inspection output remains under gitignored `roms-etc/` or
in temporary storage.

## Summary

**Q1 — haptics.** The intended Nothing haptics path is an **ICSense RT6010**
controller at I2C address `0x5f`, bound by **`hapticdrv.ko`** through alias
`i2c:haptic_rt`. Confidence is **high for builds `2603231635` and
`2601281407`** after acquiring the latter's extracted `vendor_dlkm` module. The
selected board overlay calls the device `vibrator_nt`, supplies RT6010-specific
chip and RAM geometry, and the matching ICSense module implements RT6010
operations. The DT's `richtap-name = "aw86927_haptic"` is a compatibility name,
not evidence of an Awinic AW86927 part.

The decisive rung-1b answer is **no evdev force feedback**. `hapticdrv.ko`
does not allocate or register an input device and imports none of the Linux
input or force-feedback APIs. It therefore does not produce an
`FF_RUMBLE`-capable `/dev/input/eventN`. It instead exposes a vendor sysfs
surface plus Richtap and calibration misc-device interfaces. The module does
register an LED-class device, but its standard brightness setter is a no-op;
that registration is not a generic vibration control path. A different module
in the archive, `qcom-hv-haptics.ko`, does implement Linux force feedback, but
no selected DT node binds that driver. It must not be mistaken for the RT6010
path.

A basic physical actuation should not require the stock per-effect waveform
library: the RT6010 driver accepts raw waveform and playlist data and contains
module-resident F0/GPP diagnostic wave data. These static artifacts do **not**
prove that a safe, short, pleasant tap works with *no external haptic data at
all*, because the driver separately requests `haptic_config.bin`, and the
available extracted partitions do not include the vendor filesystem where it
would normally live. Missing stock `100_Haptic.bin` through `105_Haptic.bin`
loses the stock effect envelopes, calibrated feel, and preset selection; it
does not turn first actuation into a vendor-userspace problem.

**Rung 1b was therefore moderate, not cheap and not a real project.** It could
not ride the existing evdev decoder. It needed a small native RT6010 control
backend and one validated waveform or preset, plus an attended safety/feel
check. It did not need a new kernel driver or an Android vendor daemon. LLP
0156's Tier 4 classification applies to tuned waveform/effect policy and
refinement, not to the first buzz. External configuration or waveform files,
if retained, are shape-1 data; the kernel module is shape 2.

Rung 1b completed on N-SILVER on 2026-08-07. Fourteen genuine Exact counter
actions each submitted the fixed stock-AAC-produced 100-byte RTP payload with
active/stopped readbacks, and the owner felt the haptics. See
`docs/exact-drm-pixel-runs/20260807T190921Z-n-silver-rt6010-stock-rtp-attended.md`.

**Q2 — Glyph.** The Glyph is implemented by **two Awinic AW20144 I2C LED-matrix
controllers**, at addresses `0x20` and `0x21`, both bound by
**`leds-aw20144.ko`** through alias `i2c:matrix-leds`. Confidence is **high for
`2603231635`** and **medium-high for the current-build transfer**. Each driver
instance has 144 PWM slots and accepts a 144-value frame-like brightness map,
but this is not a framebuffer/DRM device. The same driver also registers a
functional standard LED-class brightness control that writes one brightness
value across the bank.

The Glyph **does not require vendor userspace for rung 3**. Basic whole-bank
light and direct frame writes are kernel sysfs operations. Rich streaming is
available through a vendor `/dev/led_strips` mmap/ioctl protocol, and the
selected DT requests external files for five stock `effect` presets, but
neither is required to make it light. Rung 3 should remain scheduled as a
cheap, routine bind-and-write experiment. Reproducing Nothing's stock
animations is separate scope and is not implied by rung 3.

## Artifact Provenance

Build identities are deliberately kept separate.

| Artifact | Identity | Size | SHA-256 | Use in this note |
|----------|----------|------|---------|------------------|
| N-SILVER `vendor_boot_a` readback acquired 2026-04-14 | Exact Android build is not encoded in the inspected artifact and is **not asserted** | 100,663,296 | `6a5b320d24ea2c93f3088b04c79209e3aa34df99f714b9c4b89426da88a742e8` | Recovery module copies and cross-artifact API comparison |
| N-SILVER `dtbo_a` readback acquired 2026-04-14 | Same readback set; exact Android build not asserted | 52,428,800 | `4a88150ded1b102cba85b3eac5a55b4db6332e42fee4ecb0b96146bd4c913632` | Cross-artifact haptics and Glyph wiring |
| Extracted `vendor_dlkm.img` from the local FroggerPro OTA | Partition fingerprint ends in `2603231635`; build date 2026-03-23 | 57,982,976 | `91bff4786ba0fec29fc8341e1e80f82c8df9d5708a12000738249859385059e5` | Exact modules, dependency metadata, and product load order |
| Extracted `vendor_boot.img` from the local `2603231635` boot bundle | `2603231635` bundle | 100,663,296 | `9fe1550e17ff0cc303601c7f1685bc9a83b5a577f5f40208a4cb4013241c7c4a` | Base-DTB I2C, TLMM, and PMIC-GPIO suppliers |
| Extracted `dtbo.img` from the local `2603231635` boot bundle | `2603231635` bundle | 50,331,648 | `9d30e66a4540f6cee3b8fb2583b7fb1ba4025341054d8ae14155c1f9dca71032` | Selected board-overlay devices and wiring |
| Extracted N-SILVER `vendor_dlkm` module directory | Installed incremental `2601281407` | module files only | `hapticdrv.ko`: `038b74b8c288d111fe7520e970e3c77d0661b7e0cb79a04f3be6070bab2d0992`; `leds-qpnp-vibrator-ldo.ko`: `03f9238b636efb64fe0594f15b6f5c07b02d5060cae36f1b8bf3504311937e58` | Exact-build haptic modules for the prepared rung-1b artifact |
| Retained N-PINK stock-state `getprop.txt`, `proc-modules.txt`, and `dumpsys-input.txt`, acquired 2026-05-01 | Installed incremental `2602042215` | 52,357 / 34,659 / 30,206 | `40f92bb988e6e69a38718e820844cb0ac1bd84782f790a619536274aeb595ee5` / `7a195e26d390e9c76b27eed2be9684ff06ba5fd2173f3b268a0d2c037cb63eaf` / `35a2549ab3cacd325f4dd7ce2b686de1d3736bbf3cc0dddda7976c0f08e1287c` | Live loaded-module state, input-node inventory, and Glyph product properties |
| Retained N-PINK stock `adb-logcat-all.txt`, acquired 2026-05-01 | Paired `adb-getprop.txt` identifies installed incremental `2602042215` | 6,274,206 | `d63458ae5a56f16c3509e8f07c5bb9e6f45db665f236cc60bf8a322ed7f51c68` | Live RT6010 chip-ID and Richtap activity |

The OTA `vendor_dlkm` build property independently identifies Nothing
`FroggerPro`, incremental `2603231635`, with fingerprint
`Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2603231635:user/release-keys`.
The phone currently runs `2601281407`. Its extracted module directory is now
available for the haptics inputs above; the full partition provenance and the
exact-build Glyph module remain incomplete. Nothing below treats a
`2603231635` module as load-compatible with that kernel.

The retained N-PINK runtime captures are also a separate provenance root. They
identify build `2602042215`, not the current `2601281407` build and not the
`2603231635` OTA. They corroborate hardware selection and live interface shape
across a third build. The acquired exact haptics modules close that KMI gap for
rung 1b, but not the separate Glyph-module gap.

Retained stock Android evidence consistently records `dtb_idx=2` and
`dtbo_idx=49`. The relevant haptics and Glyph nodes are identical in selected
entry 49 of the `2603231635` DTBO and the dated N-SILVER DTBO readback. That
supports board-wiring continuity, but it does not supply an exact
`2601281407` module hash. The selected entry hashes are respectively
`1f0f08a1a756d2eeb80ba4080aa95817d4dc2959f8c9c0be78ddc00042b4055d`
and `bdbe17df1ef38593ab037de32c2d4bf80c1ad29c9fc12074e3a81238a0d1e0f5`.

## Q1 Observed Evidence — Haptics

### Part and module identity

The exact `2603231635` module is:

| Field | Value |
|-------|-------|
| Image path | `/vendor_dlkm/lib/modules/hapticdrv.ko` |
| Module-metadata path | `/vendor/lib/modules/hapticdrv.ko` |
| Size | 151,672 bytes |
| SHA-256 | `1b7acb4263e94801f61ee55e77b0565bc65e5056235a81aca78c158b17d4799a` |
| `.modinfo` name | `hapticdrv` |
| Description / author | `ICS Haptic Driver`; ICSense Semiconductor Co., Ltd. |
| Alias | `i2c:haptic_rt` |
| Direct module dependencies | none |
| Vermagic | `6.6.92-android15-8-maybe-dirty-4k SMP preempt mod_unload modversions aarch64` |

Selected DTBO entry 49 adds `ics_haptic@5f` with:

- `compatible = "ics,haptic_rt"` and `reg = <0x5f>`;
- `device-name = "vibrator_nt"`;
- `rt6010_chip_id = <0x6b>`;
- RT6010 register size `0x6c`, RAM size `0x600`, list base `0x400`, waveform
  base `0x420`, FIFO thresholds, gain, boost, and braking properties; and
- `status = "ok"`.

The module's named implementation is consistently RT6010: chip initialization,
ID, waveform-RAM, playlist, stream, gain, boost, F0, BEMF, and diagnostic
operations all carry the `rt6010_` identity. The DT and module therefore agree
on both vendor family and part.

The separate N-PINK `2602042215` stock log independently records
`rt6010 get chip id: 0x006B ... ret:0`, a backed-up F0 value of `1711`, and
Richtap ioctl activity. Its `/proc/modules` capture has `hapticdrv` loaded with
`bootinfo` as a consumer. This is direct probe-time corroboration of the
RT6010 selection; it is not attributed to the current `2601281407` build.

Two nearby alternatives are present but do not change that conclusion:

- `haptic.ko` is an Awinic `i2c:haptic_hv` driver. No selected `haptic_hv` DT
  device points to it. The RT6010 node's `richtap-name = "aw86927_haptic"` is
  an ABI-facing name used by `hapticdrv`, not that alias.
- `qcom-hv-haptics.ko` supports `qcom,hv-haptics` and imports the standard
  input/FF APIs. No matching node exists in selected base DT 2 plus overlay
  49.

Selected entry 49 also declares a generic PMIC
`qcom,qpnp-vibrator-ldo` node at offset `0xdf00`, with 3.0 V and overdrive
disabled. Its `leds-qpnp-vibrator-ldo.ko` driver is LED-class, not evdev. The
static artifacts cannot prove whether that generic output is physically routed
to an actuator on this product. It is a useful cheap-shortcut discriminator for
an attended run, but the detailed `vibrator_nt` RT6010 node is the
high-confidence intended Nothing haptics path.

The 2026-08-06 image-171 attended run loaded both exact-build drivers and
proved the QPNP path registered exactly one driver-verified LED node named
`vibrator`; the host emitted `haptic=armed` with idle brightness zero. The
owner’s touch missed the then-small Exact button, so the authenticated action
never committed and the host correctly issued no brightness write. The owner
felt no movement, but that is not a physical negative for either QPNP or
RT6010 because neither was commanded in that attempt.

The 2026-08-07 image-172 attended run closes that discriminator. Sixty-three
genuine `fts_ts` actions committed and the QPNP path reported 63 complete
20 ms brightness pulses with zero stop readback. The owner reported no felt
haptics. This is a physical negative for the generic QPNP vibrator-LDO
shortcut despite successful sysfs writes. It is not a negative for the
intended RT6010 actuator path because the run did not send an RT6010 command.
Rung 1b must proceed through a bounded native `hapticdrv` control rather than
retrying the QPNP LED interface. Evidence is recorded in
`docs/exact-drm-pixel-runs/20260807T071341Z-n-silver-multitap-haptic-text.md`.

### Dependency closure and supplier order

`hapticdrv.ko` has no direct `.modinfo` dependency. The `hapticdrv` edge found
during the touch inventory runs in the other direction:
`bootinfo.ko` depends on `hapticdrv.ko`, and `ft3683g.ko` depends on
`bootinfo.ko`. It is not the RT6010's bus or power closure.

The functional supplier closure is DT-driven:

```text
hapticdrv (RT6010 at i2c2 address 0x5f)
├── i2c-msm-geni
│   └── msm_gpi
└── Kera TLMM GPIO/pinctrl provider (matching-kernel built-in inference)
```

The 576-line stock `vendor_dlkm/modules.load` places the relevant first
occurrences in this order:

| Position | Module | Role |
|----------|--------|------|
| 17 | `msm_gpi.ko` | DMA supplier for GENI I2C |
| 89 | `haptic.ko` | Unselected Awinic alternative |
| 90 | `hapticdrv.ko` | Selected RT6010 client driver |
| 119 | `qcom-hv-haptics.ko` | Unselected Qualcomm FF alternative |
| 121 | `i2c-msm-geni.ko` | I2C host; later registration permits deferred client bind |
| 143 | `leds-qpnp-vibrator-ldo.ko` | Generic PMIC vibrator-LDO node |

The module dependency metadata expands `i2c-msm-geni.ko` to `msm_gpi.ko`.
There is no loadable `qcom,kera-tlmm` provider in the inspected DLKM module
metadata, while base DT 2 contains that provider at `/soc/pinctrl@f000000`.
The bounded inference is that TLMM support belongs to the matching kernel;
these artifacts alone do not prove its kernel configuration.

### Bus, GPIOs, and regulators

| Requirement | Static evidence | Supplier |
|-------------|-----------------|----------|
| I2C device | Address `0x5f`, compatible `ics,haptic_rt` | QUPv3 SE2 I2C at `/soc/qcom,qupv3_1_geni_se@ac0000/i2c@a88000`, compatible `qcom,i2c-geni`; host `i2c-msm-geni.ko` |
| I2C transport | GENI DMA metadata | `i2c-msm-geni.ko` -> `msm_gpi.ko` |
| Reset | Kera TLMM GPIO 30, output high, bias disabled | `qcom,kera-tlmm` provider in base DT 2 |
| Interrupt | Kera TLMM GPIO 116, input, pull-up, open-drain | Same TLMM provider |
| Regulators | No `*-supply` property on the RT6010 node and no regulator API imported by `hapticdrv.ko` | No software-described regulator dependency found |

“No software-described regulator” is not evidence that the silicon has no
physical rail. It means the selected DT and driver do not expose a regulator
that stage0 must look up and enable separately.

### Force-feedback verdict

The exact RT6010 module imports I2C/regmap, legacy GPIO/IRQ, LED-class, sysfs,
firmware, misc-device, mmap, ioctl, read, and write facilities. It imports none
of:

- input-device allocation or registration;
- `input_set_capability`;
- `input_ff_create` / `ff_memless`; or
- any other force-feedback registration function.

Its exposed controls include `activate`, `duration`, `play`, `playlist`,
`waveform`, `gain`, `stream_start`, `stream_data`, F0/calibration, resistance,
and diagnostic attributes. It also registers a Richtap misc device and a
separate calibration/data-acquisition misc surface. Those are
vendor-specific controls, not evdev.

For contrast, the unselected `qcom-hv-haptics.ko` imports
`devm_input_allocate_device`, `input_set_capability`, `input_ff_create`, and
`input_register_device`. This contrast makes the negative finding stronger:
the archive contains a standard FF implementation, but the board's selected
RT6010 path does not use it.

The N-PINK `2602042215` runtime capture agrees. `dumpsys input` accounts for
all seven event nodes, `/dev/input/event0` through `event6`, as GPIO keys,
PMIC power/resin keys, the FocalTech touchscreen, a virtual keyboard, and ALSA
jack/button devices. None is a haptics device. It also records
`qti-haptics` and `qcom-hv-haptics` in Android's excluded-device-name list.
This is not a substitute for `EVIOCGBIT(EV_FF)` on the exact current build,
but it rules out an unreported RT6010 event node in that retained capture.

The dated N-SILVER recovery ramdisk contains a distinct 151,424-byte
`hapticdrv.ko`, SHA-256
`038b74b8c288d111fe7520e970e3c77d0661b7e0cb79a04f3be6070bab2d0992`.
Its module metadata, imported API set, RT6010 symbols, and exposed control
names match the `2603231635` copy exactly; it likewise has no input/FF API.
The readback's exact Android build is unknown, but the subsequently extracted
`2601281407` module has this same hash, converting that copy from transfer
evidence into an exact-build haptics input.

### Firmware and the first buzz

The driver names two different classes of external data:

- `haptic_config.bin`, requested asynchronously for controller/effect
  initialization; and
- stock effect files `100_Haptic.bin` through `105_Haptic.bin`.

The currently extracted OTA roots contain `vendor_dlkm`, `system_dlkm`, and
modem material, not the ordinary vendor filesystem. No matching data file was
found in those roots, but that is **not** evidence that the full OTA lacks it.

The driver also provides three routes that do not inherently require the
stock per-effect files:

1. raw waveform bytes can be written into RT6010 waveform RAM through the
   `waveform` attribute;
2. raw playlist entries can be installed through `playlist`, then started
   through the play controls; and
3. valid F0/GPP diagnostic wave arrays are resident in the module.

This establishes that vendor userspace is not load-bearing for basic physical
actuation. It does not establish a production-quality first-tap waveform or
prove that the module remains sufficiently initialized when
`haptic_config.bin` is absent. Arbitrary waveform writes are a hardware-safety
boundary and should not be guessed from a desk.

What is lost without stock effect data:

- Nothing's tuned click envelopes and preset identities;
- resonance-aware resampling and calibrated amplitude consistency across
  devices;
- the stock duration/braking/boost choices and subjective brand feel; and
- a known-safe effect catalog for product use.

The first buzz is therefore a small native-driver integration and validation
problem. Closed-loop tuning, effect selection policy, and matching the stock
feel are the Tier 4 island-eligible refinement described by LLP 0156. The
island is unnecessary for rung 1b itself.

### Exact-build config and native arm result

The installed N-SILVER build closes the config-acquisition gap. A bounded
read-only mount of its `vendor_a` range yielded `haptic_config.bin`, exactly
357 bytes with SHA-256
`3e36b3f455f0d67135e94312533c4f70685d68d881e89406194b6c82540d815d`.
The file remains outside Git; only its identity and behavioral result are
recorded here.

The exact runtime ABI is now observed rather than inferred. `hapticdrv.ko`
registered `2-005f`, LED-class node `vibrator_nt`, and misc class device
`aw86927_haptic` with device number `10:118` in the recorded runs. Richtap
ioctl `0x5203` copies four-byte hardware-info value 7 to the supplied userspace
pointer. Ioctl `0x5211` similarly returns calibrated F0; values 1723, 1725, and
1726 occurred across boots, so identity must use a reviewed 1600–1800 range
rather than brittle equality. The `aw86927_haptic` spelling remains an ABI
compatibility name, not the silicon identity.

The native backend binds those identities, requires idle `play=0`, and writes
stock RAM playlist index 1 at gain 32 before waiting at most 20 ms, issuing
STOP ioctl `0x5212`, and requiring `play=0` readback. Its drop guard attempts
the same STOP if an error unwinds after the index write.

Image 182 first armed all checks without touch input. Its attended reuse at
`20260807T104320Z` accepted ten genuine taps and completed ten such command
sequences, but the owner felt no click or buzz. The present
`haptic=pulse-complete` marker is therefore only userspace-sequence evidence:
the host never observes a nonzero `play` state, and final `play=0` does not
prove playback occurred. Physical actuation through this gain-32/index-1
sequence is negative. The attended record is
`docs/exact-drm-pixel-runs/20260807T104320Z-n-silver-rt6010-native-haptic-attended.md`.

Subsequent static inspection of the exact unstripped AArch64 module resolves
the start semantics. `index_store` at text offset `0x2494` parses the index,
constructs the six-byte playlist record, dispatches the driver's set-playlist
operation, selects play mode 1, and dispatches GO before returning. The image-
182 kernel log corroborates that path with ten `play go enter` messages.
`play_store` does not command hardware; `play_show` dispatches the driver's
hardware-backed get-play-status operation. The exact boot log also records the
DT-provided gain as `0x0080` (128), four times image 182's deliberately
conservative gain 32.

The reviewed successor therefore makes no new waveform or duration choice. It
sets gain 128 through sysfs and requires its shadow readback, writes the same
stock index 1, immediately requires hardware-backed `play_show != 0`, retains
the 20 ms explicit STOP, and requires `play_show == 0` afterward. Telemetry
names those boundaries `playback-started` and `playback-confirmed-stopped` so
command completion is no longer represented as confirmed actuation.

Image 183 executed that successor path on 50 genuine Exact taps. Every action
read `play=1` immediately after GO at gain 128 and `play=0` after the explicit
20 ms STOP, while the counter reached 50 and the overall stage0 diagnostic
passed. The owner nevertheless reported, “no haptics.” This is a physical
negative for the exact-DT-gain/index-1 path even with driver/hardware play
status observed; the status bit is not proof that the LRA moved. Further gain,
duration, or waveform guessing is not justified. Establish a same-unit stock
Android haptic-positive control next, then compare its stock effect identity
and driver transition with this path.

The immediate stock-framework probe does not yet supply that physical control.
Android's service rejected three advertised CLICK primitives as unsupported
and reported three bounded 50 ms one-shots as finished, but the owner was not
at the phone. Treat those one-shots as framework/HAL completion evidence only;
repeat them attended before drawing either an actuator-positive or actuator-
negative conclusion.

The attended retry supplies the missing positive control. Stock Android
completed three 50 ms default-amplitude one-shots on N-SILVER, and the owner
felt them. The physical actuator is therefore healthy and perceptible on this
exact unit. A second felt one-shot was traced below the framework. It selected
AAC/Richtap at gain 127: `STREAM_MODE` ioctl `0x520a`, one 108-byte buffer,
stream mode `0x02`, GO, IRQ, and BEMF acquisition. The later
`duration`/`activate` cleanup did not drive motion; those stores are no-op or
diagnostic-only in the exact driver.

A non-actuating harness then ran the exact stock AAC library and config
against a fake memory-backed Richtap node. Its direct 50 ms path emitted a
100-byte `RTP_MODE` `0x5209` payload with SHA-256 `e2417861...`. It is a
stock-generated waveform, though not claimed byte-identical to the live
service/SFDC trace's 108-byte stream. The next ACM-163-derived Exact backend
uses that fixed payload only after an authenticated tap, at gain 127, with
active readback, 20 ms explicit STOP, and stopped readback. Do not use the
separate five-second `activate=101` diagnostic. See
`docs/exact-drm-pixel-runs/20260807T114936Z-n-silver-stock-haptic-backend-trace.md`.

## Q1 Assessment

| Conclusion | Confidence | Limitation |
|------------|------------|------------|
| Intended part is ICSense RT6010, driven by `hapticdrv.ko` | High for `2603231635` and exact-build `2601281407` module identity | Exact-build runtime binding and felt RTP actuation were observed on N-SILVER; the run remains noncredit developer evidence |
| RT6010 path is QUPv3 SE2 I2C `0x5f`, reset GPIO 30, IRQ GPIO 116 | High across the OTA and N-SILVER selected-entry artifacts | Assumes the retained `dtb_idx=2` / `dtbo_idx=49` selector remains active |
| No separately managed regulator is described | High for inspected DT/module interface | Physical rail implementation is not determined |
| RT6010 exposes no evdev force feedback | High for the OTA, recovery, and exact `2601281407` module copies | A userspace-created virtual input node would be a different mechanism |
| Basic actuation need not use stock per-effect waveform files | High for the fixed captured stock-AAC payload with `haptic_config.bin` present | No claim is made for operation without `haptic_config.bin` or for general effect policy |
| Generic PMIC vibrator-LDO is not a physical fallback on N-SILVER | High for the attended image-172 path | Sysfs writes completed but the owner felt none of 63 pulses |
| Rung 1b is complete | High | Fourteen genuine Exact taps produced machine-confirmed bounded pulses and owner-felt haptics on N-SILVER |

## Q2 Observed Evidence — Glyph

### Parts, topology, and module identity

Selected DTBO entry 49 enables two devices on QUPv3 SE0 I2C:

| Device | DT compatible | Address | Current setting | Enable |
|--------|---------------|---------|-----------------|--------|
| Glyph controller 0 | `awinic,aw20144_led` | `0x20` | `aw20144,imax = 0x0d` | PMXR2230 GPIO 8 |
| Glyph controller 1 | `awinic,aw20144_led` | `0x21` | `aw20144,imax = 0x14` | PMXR2230 GPIO 8 |

Both set `aw20144,sl_current = 0xff`, maximum brightness `0xff`, and
`aw20144,effect-bin`. Both are `status = "okay"` and share the same enable
GPIO.

The exact module is:

| Field | Value |
|-------|-------|
| Image path | `/vendor_dlkm/lib/modules/leds-aw20144.ko` |
| Module-metadata path | `/vendor/lib/modules/leds-aw20144.ko` |
| Size | 95,008 bytes |
| SHA-256 | `53df141e5edfe5db47dd921984057f8ed788f6bbea9ece8fafc36d5e42bc5e48` |
| `.modinfo` name | `leds_aw20144` |
| Description | `AW20144 LED Driver` |
| Alias | `i2c:matrix-leds` |
| Direct module dependencies | none |

The N-SILVER recovery copy is byte-identical to the `2603231635` module. This
is stronger transfer evidence than haptics has, though the readback's exact
Android build still is not asserted.

The N-PINK `2602042215` runtime capture has `leds_aw20144` loaded with use
count 1. Its product properties describe a `13` by `13` Glyph matrix, `169`
matrix channels, and `137` product channels. Those values independently
support the matrix classification. They do not reveal the physical slot map
or mean that every one of each controller's 144 PWM slots is populated.

The hardware is best classified as **two simple I2C LED-matrix controllers
with both LED-class and frame-like vendor controls**. It is not a DRM
framebuffer. Per instance, the implementation writes 144 PWM bytes for a
uniform LED-class brightness update and accepts up to 144 values through its
`frame_brightness` mapping. Static evidence does not identify how many PWM
slots are physically populated or map them to the visible Glyph segments.

**Live N-SILVER observation (2026-08-07, image-186 zero-input run):** after
`leds-aw20144.ko` loaded successfully, `/sys/class/leds` contained exactly
**one** AW20144-owned LED-class node, named `matrix-leds` (matching the
driver's `i2c:matrix-leds` alias), alongside hapticdrv's `vibrator_nt`. The
static per-instance reading above therefore does not translate into one class
node per I2C client on the running system. That run did not capture the I2C
device inventory, so it does not determine whether the `0x21` client exists
and bound with a single class device spanning both controllers, or whether
only `0x20` bound; image 187's host-side inventory markers
(`glyph=i2c-device`, `glyph=led-node`) are designed to settle that from
captured evidence alone. See LLP 0157 open question 3 and
`docs/exact-drm-pixel-runs/20260807T233123Z-n-silver-glyph-aw20144-prep.md`.

### Dependency closure, bus, GPIO, and regulators

```text
leds-aw20144 (two clients at i2c0 addresses 0x20 and 0x21)
├── i2c-msm-geni
│   └── msm_gpi
└── pinctrl-spmi-gpio (shared PMXR2230 GPIO 8 enable)
```

| Requirement | Static evidence | Supplier |
|-------------|-----------------|----------|
| I2C devices | Addresses `0x20` and `0x21`, compatible `awinic,aw20144_led` | QUPv3 SE0 I2C at `/soc/qcom,qupv3_1_geni_se@ac0000/i2c@a80000`, compatible `qcom,i2c-geni`; host `i2c-msm-geni.ko` |
| I2C pins | SE0 SDA GPIO 28 and SCL GPIO 29, active/sleep states | Kera TLMM in base DT 2 |
| Shared hardware enable | PMXR2230 GPIO 8, flags cell `1` | `/soc/qcom,spmi@c42d000/qcom,pmxr2230@1/pinctrl@8800`, compatible `qcom,pmxr2230-gpio`; `pinctrl-spmi-gpio.ko` |
| Regulators | No `*-supply` property on either AW20144 node and no regulator API imported by `leds-aw20144.ko` | No software-described regulator dependency found |

The product `modules.load` order is:

| Position | Module | Role |
|----------|--------|------|
| 7 | `pinctrl-spmi-gpio.ko` | PMXR2230 enable-GPIO provider |
| 17 | `msm_gpi.ko` | GENI DMA supplier |
| 121 | `i2c-msm-geni.ko` | I2C host |
| 144 | `leds-aw20144.ko` | Both AW20144 clients |

This is ordinary supplier-before-consumer ordering for the Glyph. The client
module has no direct module dependency because the bus and GPIO relationships
are expressed through DT and probe deferral.

### Kernel interfaces and vendor-userspace verdict

The driver registers an LED class device named from `matrix-leds`. Its
brightness callback is functional: it schedules a worker that clamps the
requested value to the DT maximum, writes that value across the controller's
144 PWM slots, and disables them on brightness zero. Exact runtime class-node
suffixes for the two same-named instances are not statically determinable.

It also creates sysfs controls including:

- `effect`, `frame_brightness`, `all_white_brightness`, and
  `single_brightness`;
- per-bank/per-RGB brightness and blink controls;
- current-limit, hardware-enable, operating-mode, and diagnostic controls.

For richer streaming it registers a global misc device named `led_strips`
with mmap, ioctl, poll, read, and wake-lock behavior. That is a vendor-specific
ABI, but it is an optional capability rather than the only hardware access
path.

The `aw20144,effect-bin` DT flag makes `effect` values 0 through 4 request
external files named:

- `aw20144_all_rgb_on.bin`;
- `aw20144_all_rgb_off.bin`;
- `aw20144_red_ok_on.bin`;
- `aw20144_red_ok_blink.bin`; and
- `aw20144_red_blink_off.bin`.

Failure to find one of those files prevents that named preset from loading.
It does not disable the LED-class brightness callback, direct
`frame_brightness`, or single/all-white brightness paths. Therefore the answer
to LLP 0157's stop condition is decisive: **rung 3 does not require vendor
userspace and should not be dropped.**

## Q2 Assessment

| Conclusion | Confidence | Limitation |
|------------|------------|------------|
| Glyph uses two AW20144 I2C LED-matrix controllers and `leds-aw20144.ko` | High for `2603231635`; medium-high for current-build transfer | Exact `2601281407` module packaging is unavailable |
| Controllers are at QUPv3 SE0 addresses `0x20` and `0x21` with shared PMXR2230 GPIO 8 | High across the selected OTA and N-SILVER DTBO entries | Live device nodes and probe success were not collected in this task |
| Basic whole-bank lighting is available through standard LED class | High for the inspected, byte-identical module | Exact class names for the two instances require `/sys/class/leds` inventory |
| Direct frame-like writes are available without vendor userspace | High for module interface | Segment/PWM mapping and physically populated slots remain unknown |
| Stock effect presets require external `.bin` data because of the selected DT flag | High | Full vendor partition was not available to inventory the files themselves |
| Rung 3 is cheap and should remain scheduled | High | Means “make it light,” not reproduce stock Glyph choreography |

## Implications for LLP 0157

### Rung 1b — “it clicks back”

The current plan's evdev shortcut is closed. `product/input-evdev` can still
deliver the tap trigger, but it cannot send `FF_RUMBLE` to the selected haptic
driver. Rung 1b is a separate moderate implementation:

1. use the acquired exact-build `hapticdrv.ko` and its bus suppliers;
2. inventory the bound RT6010 sysfs/misc nodes;
3. use the implemented narrow native RT6010 control backend; and
4. validate its bounded stock-generated RTP pulse in an attended run on the
   same rung-1 tap.

The acm-163-derived image-172 artifact completed the cheap discriminator. It
installed the exact-build RT6010 and QPNP fallback modules and attempted one
20 ms fallback pulse after each of 63 genuine Exact commits. All software
writes completed, but the owner felt no movement. The QPNP branch is closed;
the next implementation is RT6010-native. The run did not call the RT6010
`activate=101` diagnostic, which forces an unsuitable five-second activation.

The first RT6010-native implementation in acm-163-derived image 182 armed the exact
config, device, driver, module, misc ABI, calibrated F0, index, gain, duration,
and STOP/readback envelope. Its attended reuse accepted ten taps and completed
ten sequences, but the owner felt no movement. Do not retry it unchanged or
reinterpret either `haptic=armed` or `haptic=pulse-complete` as a buzz. Inspect
the exact driver's `index`, `playlist`, and `play` store handlers and prove the
bounded start transition before another attended discriminator. Image 183 did
so at gain 128 on 50 genuine taps but remained physically negative. The felt
stock trace and fake-device acquisition now select the fixed 100-byte stock
AAC RTP candidate described above for the successor.

The ACM-163-derived image 184 successor was rejected by stage0 before Exact
because the fixed tool whitelist omitted the new mode. Corrected image 185
arms the candidate at gain 127 with bounded STOP, but its first two attended
windows were both node-silent: zero input bytes, Exact commits, and RTP pulses.
They are no-input results, not haptic negatives. Do not conflate an armed
backend or a nearby stock-control sensation with a genuine-tap pulse; reuse
image 185 and require all of those markers in one attended execution. The
`20260807T190921Z` attended reuse did exactly that: 14 genuine Exact taps,
14 active/stopped RTP pulse pairs, and owner-felt haptics. Rung 1b is complete;
future work here is feel/effect policy, not first actuation.

This is **moderate** because the kernel-side hardware driver and control ABI
already exist. It is not “almost free” because there is no FF node, and it is
not a real project because first actuation does not require waveform-policy
reconstruction or vendor userspace.

### Rung 3 — “the Glyph lights up”

Keep the rung. Its first experiment is materially simpler than the original
“days after inventory” uncertainty suggested: bind both AW20144 clients, locate
their LED-class nodes, and write a conservative nonzero brightness followed by
zero. If uniform LED-class brightness does not reveal a useful visible segment,
the next bounded step is a conservative `single_brightness` or
`frame_brightness` probe to recover the segment map.

Do not make `/dev/led_strips` streaming, stock `.bin` presets, Glyph Pocket
Mode, or reproduction of Nothing's animations part of rung 3's success
condition.

## What Would Close the Remaining Gaps

Static collection, highest value first:

1. Complete the exact `vendor_dlkm_a` inventory from installed build
   `2601281407`. `hapticdrv.ko` has now been acquired and hashed; the remaining
   high-value closure is `leds-aw20144.ko`, image provenance, `.modinfo`,
   `modules.dep`, and the two modules' load positions.
2. Metadata-only inventory of the matching vendor filesystem for
   `100_Haptic.bin` through `105_Haptic.bin` and the five AW20144 effect
   filenames: paths, sizes, hashes, labels, and firmware request policy,
   without copying payloads into tracked paths. The exact `haptic_config.bin`
   identity is already acquired and bound above.
3. An exact current flattened DT capture, or retained selector plus matching
   DT artifact, to eliminate the remaining selected-entry transfer assumption.

Attended, read-mostly runtime collection:

1. `ls -l /sys/bus/i2c/devices`, driver symlinks, and modaliases for
   `0-0020`, `0-0021`, and `2-005f` (bus numbers subject to runtime numbering).
2. Enumerate RT6010 sysfs attributes and `/dev` misc nodes without writing
   them; for Glyph, collect each LED node's name, maximum, and driver symlink.
3. `evtest --list-devices` plus `EVIOCGBIT(EV_FF)` for every input node, to
   confirm the static no-FF conclusion on the exact running build.
4. Firmware-request and probe logs for `hapticdrv` and `leds-aw20144`, including
   missing-file errors and both chip IDs.
5. One bounded RT6010 pulse using either a known stock preset with its exact
   config or a reviewed minimal waveform. The PMIC LED-class alternative has
   already produced a physical negative.
6. Conservative nonzero/zero LED-class writes to both AW20144 instances, then
   a one-slot-at-a-time low-brightness frame probe to map visible Glyph
   segments.

The single most valuable haptics discriminator is whether RT6010 completes a
safe pulse with `haptic_config.bin` present but the stock `100`–`105` effect
files absent. The second is the same test with no external haptic file at all.
Those two runs separate “first buzz needs shape-1 initialization data” from
“first buzz is entirely module-resident” without invoking vendor userspace.

## Decision Points

| Question | If yes | If no |
|----------|--------|-------|
| Is a KMI-matched current `hapticdrv.ko` available? | Use its existing RT6010 sysfs/misc ABI. | Do not load the `2603231635` binary by assumption; acquire the exact module or matching kernel/artifact set. |
| Does the generic PMIC `vibrator` LED-class node move the intended actuator? | Rung 1b becomes cheap; use a bounded duration/amplitude write. | Implement the small RT6010-native backend. |
| Does RT6010 need `haptic_config.bin` for a safe basic pulse? | Treat it as shape-1 initialization data and bind its provenance. | Keep the first-buzz payload module-resident. |
| Is one acceptable short RT6010 waveform validated? | Wire it to the rung-1 tap and stop. | Do not expand into stock waveform reconstruction; collect a known-safe preset or defer refinement. |
| Do both AW20144 clients bind and expose LED-class nodes? | Write conservative brightness and observe rung 3. | Fix QUPv3 SE0, shared PMIC GPIO, module/KMI, or chip-ID probe in that order. |
| Is uniform Glyph brightness visually useful? | Rung 3 is complete. | Map a minimal visible segment through direct frame brightness; do not start the streaming workstream. |
