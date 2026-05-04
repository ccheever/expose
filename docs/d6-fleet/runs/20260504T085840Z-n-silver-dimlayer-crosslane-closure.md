# 20260504T085840Z N-SILVER Dim-Layer Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver work around the build-only `150` artifact and the stock
`HWDeviceDRM::AddDimLayerIfNeeded()` no-dim-layer side effect, represented on
the live RM69260 KMS surface as CRTC `164` property `dim_layer_v1=0`.

## Inputs

- N-CLEAR run capsule and result:
  `docs/d6-fleet/runs/20260503T235010Z-n-clear-dimlayer-clear-acm-148.md`
- `docs/nothing-phone-4a-pro-display-path-decision.md`
- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- Retained Clear dim-layer evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T235136Z-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148-nowrap-orchestrator`
- Retained Clear post-Android durable pull:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T235923Z-post-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148-nowrap`

No phone command was run.

## Findings

Static `libsdmdal.so` review mapped stock
`HWDeviceDRM::NullCommit(bool,bool)` / `AddDimLayerIfNeeded()` to a no-active
dim-layer clear through DRM op `0x36`. Live inventories map that side effect
to CRTC `164` property `dim_layer_v1`.

Clear `148` ran the source-backed candidate before Silver artifact `150` was
used on Silver. The payload wrote `payload_drm_atomic_dim_layer_clear_prop
id=184 value=0`, set `crtc_dim_layer_clear_set=1`, and accepted the real
foreground atomic on connector `62`, CRTC `164`, plane `86`, framebuffer `71`,
format `AB24`, mode `1260x2800x120vid`, LP `0`, brightness `16383`, and CRTC
`idle_pc_state=1`.

During the 75 second live hold, the usual first-frame liveness was present:
RM `CTRL_ENGINE=ON`, RM `VIDEO_ENGINE=ON`, Cesta `dsi0 en:1`, and command-DMA
line fields were nonzero. The display proof stayed negative:
`num_bl_frames=0`, userspace `VSYNC=0 AVR_STATUS=-61`, measured FPS
`0.0 frame_count:0`, command-DMA frame fields `0000`, and no on-device text
proof. After the foreground fd closed, RM/Cesta released and the same dark
post-close counters remained. Clear returned to stock Android on slot `_a`.

## Decision

Treat Silver artifact `150` and any Silver phone run whose only new variable
is CRTC `dim_layer_v1=0` or a generic no-dim-layer clear as superseded by
Clear `148`.

Reopen only if source or retained stock logs name a generated dim-layer
payload/value other than the already-tested clear-to-zero path, or a specific
lower side effect tied to vendor panel/video frame accounting.

## Next

N-SILVER remains source-only. The remaining display blocker is below accepted
KMS, expected-present/early-wakeup class hooks, BL scale, CRTC dim-layer
clear, RM/Cesta/video-engine liveness, and command-DMA line activity.
