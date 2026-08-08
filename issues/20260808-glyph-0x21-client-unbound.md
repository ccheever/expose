# Glyph AW20144 client 0x21 exists but does not bind

**Opened:** 2026-08-08
**Systems:** Device Support, Graphics (Glyph)
**Related:** LLP 0157 rung 3 / open question 3,
`docs/exact-drm-pixel-runs/20260808T064711Z-n-silver-glyph-matrix-attended.md`,
`docs/nothing-haptics-glyph-driver-findings.md`

## Finding

Image 187's bounded I2C inventory on N-SILVER (both the unattended
2026-08-08T00:36:26Z run and the attended 06:47:11Z run) showed:

- `id=0-0020 name=aw20144_led driver=matrix-leds` — bound; its whole-bank
  brightness lit the entire visible Glyph ring at level 64.
- `id=0-0021 name=aw20144_led driver=none` — the device exists on the bus but
  no driver bound.

Rung 3 completed on `0x20` alone, so this is not a rung blocker. It is a
completeness gap: the DT describes 144 PWM slots per controller and stock
properties describe a 169-slot matrix, so some slots presumably live behind
`0x21`.

## Questions to answer

1. Why does `leds-aw20144.ko` bind `0-0020` but not `0-0021`? (Single
   class-device design claiming only the first client? Probe failure on the
   second? An `aw20144,effect-bin` / firmware-request dependency that only the
   first probe tolerates?) The image-187 kmsg captures under
   `glyph-matrix`-labeled greps are the starting evidence.
2. Which physical Glyph segments, if any, are only addressable via `0x21`?
   The whole visible ring lit from `0x20`, so the answer may be "none visible"
   — worth knowing before spending anything here.
3. Does stock userspace bind it (N-PINK runtime capture had use count 1 —
   check whether that implies one client or two)?

## Disposition

Deferred; revisit if per-segment Glyph work (beyond whole-bank light/off) ever
lands on the track. Do not expand into stock animation reproduction per the
rung-3 scope boundary.
