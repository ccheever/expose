# 20260504T002128Z N-SILVER Frame-Event Static Decode

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Decode the retained Silver `106` trace value `sde_crtc_frame_event_work`
`0x19|0x4444` against the stock Nothing `msm_drm.ko` so the next Silver
candidate does not repeat already-closed KMS, vblank, DCS, or event-registration
branches.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used only local source, stock module disassembly, and prior
retained evidence.

## Inputs

- Prior retained trace: Silver `106`, documented in
  `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`, materialized
  `sde_crtc_frame_event_work` with `0x19|0x4444`.
- Stock module:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor/lib/modules/msm_drm.ko`.
- Static extraction directory:
  `/home/ccheever/expose-build/tmp/n-silver-static-20260504T001632Z`.
- Relevant disassembly files:
  `sde_crtc_frame_event_work.dis`,
  `sde_encoder_phys_vid_vblank_irq.dis`,
  `sde_encoder_frame_done_callback.dis`,
  `_sde_encoder_phys_signal_frame_done.dis`,
  `sde_crtc_get_vblank_counter.dis`,
  `measured_fps_show.dis`, and `vsync_event_show.dis`.
- Public source cross-checks:
  Android MSM `sde_encoder.h` frame-event bit definitions
  <https://android.googlesource.com/kernel/msm/+/d0abdaae2da37e406135d825237542b8d45aee37/drivers/gpu/drm/msm/sde/sde_encoder.h>
  and Android MSM `sde_crtc.c` frame-event worker behavior
  <https://android.googlesource.com/kernel/msm/+/c580026d9a771c26cffa2253a8dd7187405c3c7a/drivers/gpu/drm/msm/sde/sde_crtc.c>.

## Decode

The old shorthand "no frame_done" was too broad. The retained trace lacked a
literal `frame_done` trace string, but the `0x19` event mask itself decodes as:

| Bit | Meaning |
| --- | --- |
| `0x1` | `SDE_ENCODER_FRAME_EVENT_DONE` |
| `0x8` | `SDE_ENCODER_FRAME_EVENT_SIGNAL_RELEASE_FENCE` |
| `0x10` | `SDE_ENCODER_FRAME_EVENT_SIGNAL_RETIRE_FENCE` |

Stock `sde_encoder_phys_vid_vblank_irq` sets `w26 = 0x19` on the retire/release
pending path, then dispatches through the registered encoder callback.
`sde_encoder_frame_done_callback` passes that mask through to the CRTC frame
event callback, and `sde_crtc_frame_event_work` logs the same mask before
releasing bandwidth. `_sde_encoder_phys_signal_frame_done` is a different helper
that would pass `0x9`, so the absence of its literal trace string does not mean
the Silver path missed all frame-done-class events.

`sde_crtc_frame_event_work` also contains the downstream fence and event-notify
surface: it can signal release/retire fences, notify registered `frame_done`
event `0x08000011`, and update retire timestamp state when the event bits are
present. The prior Silver evidence already crossed this surface.

## Blocker Refinement

Silver has proven more than an accepted KMS commit. The first-frame 120/RM path
reaches SDE commit/kickoff, DSI kickoff/wait paths, video-vblank IRQ/callback,
and a CRTC frame-event worker carrying DONE plus release/retire-fence semantics.

The remaining blocker is later or more vendor-specific: sustained userspace
`VSYNC`, measured FPS/frame count, DSI/RM panel counters such as
`num_bl_frames`, command-DMA frame fields, Cesta SCC frame-region/handshake
state, `actual_brightness`, and visible text still do not move.

## Next Action

Do not spend the next Silver cycle on generic KMS tuple changes, extra vblank
waits, frame-event registration, frame-trigger properties, or DCS brightness /
vid-on replay. The next candidate should name a stock SDM/MSM side effect that
can plausibly latch panel/video accounting after this already-crossed
frame-event surface, such as a specific DSI mode/power/post-switch or panel
state transition visible in stock source/static comparison.
