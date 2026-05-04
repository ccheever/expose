# 20260504T085536Z N-SILVER BPP/Reconfigure Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around stock `SetBppMode(24)`, connector
`bpp_mode=1`, and a blank/reconfigure/display-state cycle before the same
RM69260 first-frame 120 foreground commit.

## Inputs

- `docs/nothing-phone-4a-pro-display-path-decision.md`
- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- Retained Clear bpp/reconfigure evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T213455Z-d6-clear-drm-rm69260-mode120-bpp24-reconfigure-acm-145-nowrap-orchestrator`
- Retained Clear bpp/reconfigure post-Android pull:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T214417Z-post-d6-clear-drm-rm69260-mode120-bpp24-reconfigure-acm-145`
- Retained Clear bpp-only evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T215047Z-d6-clear-drm-rm69260-mode120-bpp24-acm-146-nowrap-orchestrator`
- Retained Clear bpp-only post-Android pull:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T220011Z-post-d6-clear-drm-rm69260-mode120-bpp24-acm-146`

No phone command was run.

## Findings

Stock `DisplayBuiltIn::SetBppMode(unsigned int)` is a real source-backed
branch: it routes the value through the hardware path, calls
`DisplayBase::ReconfigureDisplay()`, and cycles display state. The live Clear
KMS surface exposes connector `62` property `bpp_mode` as enum `0/none`,
`1/dsi_24bpp`, `2/dsi_30bpp`, with current value `0`.

Clear `145` wrote `bpp_mode=1` and used `pre_disable=1` as the stage0
approximation of the stock blank/reconfigure cycle while preserving
expected-present and early-wakeup. The property write was retained twice in
kmsg as `payload_drm_atomic_bpp_mode_prop id=75 value=1`, and the foreground
atomic returned ok. The approximation was actively worse than the known live
first-frame state: post-Android durable hold evidence had RM `CTRL_ENGINE=OFF`
and `VIDEO_ENGINE=OFF`, command-DMA trigger/success frame fields `0000`,
`num_bl_frames=0`, userspace `VSYNC=0 AVR_STATUS=-61`, and measured FPS
`0.0 frame_count:0`.

Clear `146` then isolated the connector property by removing the pre-disable
cycle. It again wrote `bpp_mode=1`, accepted the real foreground atomic on
connector `62`, CRTC `164`, plane `86`, and framebuffer `71`, and restored
the known live foreground state: RM `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`,
Cesta `dsi0 en:1`, and command-DMA nonzero line fields through posthold. The
display proof still failed: `num_bl_frames=0`, userspace
`VSYNC=0 AVR_STATUS=-61`, FPS returned from a transient `0.1 frame_count:1`
sample to `0.0 frame_count:0`, command-DMA frame fields remained `0000`, and
post-close RM/Cesta released.

## Decision

Close N-SILVER phone runs whose only new variable is connector `bpp_mode=1`,
the stock bpp24 selection, or a pre-disable/reconfigure/display-state
approximation before the same first-frame 120 foreground commit.

Reopen only if source or stock logs name a generated stock payload beyond
`bpp_mode=1` or a specific reconfigure side effect below the already-tested
KMS latch, RM/Cesta/video-engine presence, DSI command-DMA line movement,
generic CRTC vblank/event delivery, and first-frame foreground atomic path.

## Next

N-SILVER remains source-only. The remaining display blocker is not DSI bpp
selection or the broad SDM display reconfigure wrapper; it remains below those
accepted surfaces in panel/video frame accounting or a still-unnamed
selected-RM side effect.
