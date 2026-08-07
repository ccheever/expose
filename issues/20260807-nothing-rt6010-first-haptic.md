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
- `docs/nothing-haptics-glyph-driver-findings.md`
- LLP 0157 §1
