# N-SILVER attended Glyph light/off through Exact taps (rung 3)

**Run:** 2026-08-08T06:47:11Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-glyph-matrix-from-acm163-187`

**Image SHA-256:**
`08db036148073f1377067929ce9032668ee7108fce89673567a5e30f0a50a721`

**Lineage:** known-good `acm-163`, built by the pinned reproducible path
(`docs/nothing-acm163-reproducible-build.runbook.md`) under `LC_ALL=C`

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-glyph-187/runs/20260808T064711Z`

## Outcome

Rung 3 is complete. Thirty-three genuine `fts_ts` taps committed through
Exact; each accepted tap produced the established RT6010 stock-RTP pulse plus
one bounded Glyph sequence — whole-bank brightness 64 on the single
`matrix-leds` LED-class node, 400 ms hold, explicit zero — with per-pulse
readbacks `on_readback=64` then `off_readback=0` on every one of the 33
sequences. Ten pointer downs missed the button and were retryable.

The owner observed and reported, verbatim: "the whole glyph circle lights up
when i increment and everything else is the same." The entire visible Glyph
ring lit on each accepted tap and the previously proven behaviors — count
advance, Exposure Sans text, felt haptic — were unchanged. No stuck-on light
was reported; the zero-off readbacks and the owner's report together stand as
the off evidence.

## Decisive evidence

- `glyph=armed mode=glyph-aw20144 node_count=1 nodes=matrix-leds i2c=0-0020
  max_brightness=255 level=64 hold_ms=400`
- 33 × `glyph=pulse-complete ... on_readback=64 off_readback=0`
- `glyph_software_pulse=whole-bank-confirmed-off`
- `real_touch_exact_transaction_passed=yes`,
  `haptic_software_pulse=rt6010-rtp-playback-confirmed-stopped`
- `accepted_exact_taps=33`, `missed_pointer_taps=10`
- owner physical report: whole Glyph circle lights per accepted increment

## The second-client finding

The bounded I2C inventory settled LLP 0157 open question 3 without inference:

- `glyph=i2c-device id=0-0020 name=aw20144_led driver=matrix-leds`
- `glyph=i2c-device id=0-0021 name=aw20144_led driver=none`

Client `0x21` exists on the bus but did not bind a driver; the single
`matrix-leds` class device belongs to `0x20` alone — and driving `0x20`'s
bank lit the entire visible ring. Binding `0x21` (and whatever slots it
carries) is follow-up work outside rung 3's acceptance:
`issues/20260808-glyph-0x21-client-unbound.md`.

## Claim boundary and recovery

The artifact remains stage0 noncredit. Its module archive is the reviewed
`2603231635-plus-exact-2601281407-touch-haptics-glyph-config` closure against
installed build `2601281407`, mismatch explicitly acknowledged. No LLP 0137
item 12, LLP 0147 developer-pixel, or LLP 0151 credit is claimed.

The image was temporarily booted and never flashed. The runner returned
N-SILVER to stock; post-run checks read state `device` and incremental
`2601281407`. Stock Glyph choreography, effect-bin presets, and
`/dev/led_strips` streaming remain deliberately out of scope.
