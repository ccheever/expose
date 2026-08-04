# N-SILVER vblank discriminator — the timing generator is running at 120 Hz

**Date:** 2026-08-04T20:58:02Z
**Lane:** N-SILVER (`00339362A000940`), build `2601281407`, slot `_a`
**Image:** `bootimg-d6-silver-drm-rm69260-mode120-firstframe-vblank-sample-acm-158`
SHA-256 `d1be398e465a719908229aa798ed837afb53611f90f4ed7a5baef211a488bae7`
**Mechanism:** `fastboot boot` (temporary). No partition was written. Silver
returned to stock Android on the same fingerprint and slot.
**Authority:** Gate A-0 signed 2026-08-04T14:37:47Z; owner authorized the run.

## Result

**The SDE video timing generator is running at the programmed 120 Hz while the
panel is dark.** This splits the D3 blocker in a way ~150 prior experiments
did not.

### Evidence 1 — sustained 120 Hz video vblank IRQs

Four consecutive `sde_encoder_phys_vid_vblank_irq` events from ftrace during
the accepted commit:

| Event time (s) | Δ from previous |
|---|---|
| 5.994630 | — |
| 6.002912 | 8.282 ms |
| 6.011241 | 8.329 ms |
| 6.019571 | 8.330 ms |

Mean interval ≈ **8.31 ms → ≈120.3 Hz**, matching the programmed
`1260x2800@120` video mode. Each is paired with an
`sde_encoder_vblank_callback` whose counter advances (`0x5ba8ed` → `0x5bc97b`)
and a per-frame counter incrementing by one (`0xb23` → `0xb24`).

`sde_encoder_phys_vid_vblank_irq` is the **video-mode** vblank interrupt. Its
firing at the programmed rate means the display controller's timing engine is
actively generating frames, not idle or stalled.

### Evidence 2 — backlight frames remain zero

`/sys/kernel/debug/dri/0/DSI-1/num_bl_frames` read **`0` before the commit,
`0` during the foreground hold, and `0` after** — while the timing generator
ran at 120 Hz throughout.

### Evidence 3 — the commit itself succeeded

`payload_drm_atomic_result req=2 test=0 nb=1 flags=0x600 ret=0 errno=0
conn=62 crtc=164 plane=86 fb=71`, AB24, `0,0,1260,2800`, brightness `16383`,
`idle_pc=1`, LP `60→0`. Consistent with every prior accepted run.

## What this changes

The dark-panel hypotheses split into two families:

- **"Video never starts"** — power sequencing, DSI video transmission never
  engaging, panel never receiving timing.
- **"Video runs but nothing is emitted"** — panel powered but not lit,
  backlight/bias rails never enabled, emission path dead.

**This run supports the second and argues against the first.** The timing
engine is running at exactly the programmed rate, sustained, with frame
counters advancing — while `num_bl_frames` never leaves zero.

That is consistent with, and strengthens, the standing observation that
`SGM_L1M` through `SGM_L7M` sit at `use=0, open=0, current=0mA` after an
accepted commit while stock opens them, and with the one attended visible
signal ever recorded on this panel family having come from Pink's `060c` SGM
**force** image.

Next work should target panel supply/bias enablement and the backlight
frame path, not another DRM property or commit-shape variant.

## Honest limitation: the instrument built for this run did not work

The run added `drm-vblank-sequence-sample`, which queries the generic
`DRM_IOCTL_WAIT_VBLANK` sequence once per second. It resolved CRTC `164` to
pipe `0` correctly and returned `ok`, but reported **`delta=1` per sample** —
i.e. exactly one increment per query, tracking the sampling rate rather than
the panel.

That is a measurement artifact, not a 1 Hz panel. The kernel only runs the
vblank counter while something holds a vblank reference and disables the IRQ
when idle, so a once-per-second query yields one increment per call. Sample 0
additionally returned `EINVAL` before vblank was enabled.

**The 120 Hz finding comes from ftrace `sde_evtlog`, which was already in the
payload — not from the new instrument.** Anyone reusing
`drm-vblank-sequence-sample` on a CRTC nobody else is driving will measure
their own query rate. To measure true scanout rate it must either hold a
vblank reference for the sampling window or sample fast enough to distinguish
the two, and that fix has not been made.

## Other limitations

- The module archive is `2603231635` while Silver runs `2601281407`. This
  matches the historical run-126 configuration used by every prior RM69260
  probe, so it reproduces the comparable state, but it is the wrong-build
  artifact problem item 12's necessity audit exists to remove.
- Vblank IRQs prove the SDE timing engine is generating frames. They do not
  by themselves prove DSI bytes reach the panel or that the panel is powered.
  The conclusion rests on combining them with `num_bl_frames=0` and the prior
  `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON` / Cesta-vote evidence.
- N-SILVER, not N-CLEAR. Same build and same tuple, but not the credited lane.
- No visual observation was made; nobody was looking at the panel.

## Evidence

`ccheever@100.126.225.7:~/vblank-run/evidence-20260804T205802Z/` — 1042-line
ACM capture, fastboot transcripts, pre/post device state.
