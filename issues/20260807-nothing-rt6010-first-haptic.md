# Nothing RT6010 first perceptible haptic

**Opened:** 2026-08-07

**Status:** Open

**Systems:** Haptics, Nothing Phone stage0

## Problem

The attended N-SILVER image-172 run physically rejected the generic QPNP
vibrator-LDO shortcut. Sixty-three genuine Exact taps each produced a
software-complete 20 ms brightness pulse with zero stop readback, but the owner
felt no haptics.

The selected product actuator is the ICSense RT6010 at I2C address `0x5f`,
bound by exact-build `hapticdrv.ko`. That path exposes vendor sysfs and misc
interfaces, not evdev force feedback, and was not commanded by image 172.

## Scope

- Inventory the exact runtime RT6010 driver binding, sysfs controls, misc
  nodes, firmware requests, and idle state without an actuation write.
- Select one bounded, reviewed command using either an exact stock
  preset/config or a conservative minimal waveform.
- Add the narrow native stage0 control needed to issue one short pulse only
  after a genuine Exact action commits.
- Preserve an explicit stop, bounded duration/amplitude, and owner-attended
  safety/feel check.

Do not use the existing `activate=101` diagnostic: observed driver behavior
indicates an unsuitable five-second activation. Do not expand this ticket into
stock effect-library reconstruction, tuning policy, Richtap compatibility, or
vendor userspace.

## Acceptance

- The owner physically feels a short click or buzz after an authenticated real
  finger tap.
- Machine evidence binds the command to the RT6010 node and records its
  bounded start and stop.
- A missing interface, firmware, or safe waveform fails closed without
  writing an arbitrary pattern.
- The run derives from known-good `acm-163`, never the initramfs-failing rung-1
  image.

## Evidence

- `docs/exact-drm-pixel-runs/20260807T071341Z-n-silver-multitap-haptic-text.md`
- `docs/exact-drm-pixel-runs/20260807T102535Z-n-silver-rt6010-native-haptic-prep.md`
- `docs/nothing-haptics-glyph-driver-findings.md`
- LLP 0157 §1

## Progress — 2026-08-07

The exact installed-build `haptic_config.bin` was acquired through a bounded
read-only `vendor_a` mount: 357 bytes, SHA-256
`3e36b3f455f0d67135e94312533c4f70685d68d881e89406194b6c82540d815d`.
The native Exact host now binds the config, `2-005f`, `vibrator_nt`, driver
`haptic_rt`, module `hapticdrv`, and `/dev/aw86927_haptic`; checks hardware
info 7 and calibrated F0 range 1600–1800; and prepares stock playlist 1 at
gain 32 with a 20 ms ceiling, explicit STOP ioctl `0x5212`, stopped-state
readback, and unwind stop guard. The misc node is created only from the
kernel-registered major/minor by a fixed-purpose stage0 command.

ACM-163-derived image 182, SHA-256
`30ae8cbc9b6ef69ed69a639e3582215a15a2ed7023a24a7f91be0989c05baa15`,
proved the complete arm path and the corrected five-minute supervisor window.
That run received zero input bytes, so it intentionally issued no pulse. The
acceptance boundary remains open: reuse image 182 for one attended real tap,
then require both `haptic=pulse-complete ... play_readback=0` and the owner's
felt click/buzz. No rebuild is required for that retry.
