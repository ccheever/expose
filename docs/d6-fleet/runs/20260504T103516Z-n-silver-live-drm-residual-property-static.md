# 20260504T103516Z N-SILVER Live DRM Residual Property Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Classify the live DRM property names that remained visible after the broader
DSPP/LTM/color, plane/SSPP, dimming, topology, and event closures. This pass
asks whether property names such as `dimming_bl_lut`, HDR metadata,
`SDE_PP_DITHER_V2`, CRTC capture/security/fence flags, destination-scaler/noise
properties, or histogram controls justify another Silver phone run.

No phone, `adb`, `fastboot`, build-machine USB, or board-claim action was run.

## Inputs

- Clear retained live DRM inventory:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T014938Z-post-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154-nowrap/metadata-aconfig/expose-clear-d3-aiqe-inventory-panel-feature-drm.txt`
- Inventory SHA-256:
  `e3dadd192bd6e2f288e163ae4eecf9a29454fda2fbd0229796e7a10036ec6ee1`
- `libsdedrm.so` SHA-256:
  `54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`
- `libsdmdal.so` SHA-256:
  `52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3`
- `libsdmcore.so` SHA-256:
  `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`

## Findings

The retained live inventory shows these residual names, but not a replayable
selected-RM payload:

| Surface | Live value | Classification |
| --- | --- | --- |
| connector `dimming_bl_lut` | blob property id `64`, current `0`, blob missing | Dimming LUT ABI exists, but stock evidence has no blob or caller/value. |
| connector `hdr_properties` | blob id `68`, 44-byte static capability blob | Capability/readout state, not a command. |
| connector `hdr_metadata` | range property id `51`, current `0` | No stock HDR layer payload or metadata blob was found for the first-frame path. |
| connector `SDE_PP_DITHER_V2` | blob property id `50`, current `0`, blob missing | PP/color ABI exists, but no stock dither payload was retained. |
| CRTC `capture_mode`, `fence_error_handle_flag`, `security_level` | current `0`, target flag `0` in the retained report | Capture/error/secure bookkeeping, not selected-RM physical-panel enable. |
| CRTC `dest_scaler`, `noise_layer_v1` | current `0`, target flag `0` | Already in the plane/SSPP family; no generated scaler/noise payload exists. |
| CRTC `SDE_DSPP_HIST_*` and `SDE_DSPP_LTM_HIST_*` | current `0`, simple off/on or range metadata | Histogram/event/readout surfaces; useful only after scanout starts. |

The vendor string pass only adds the same property names and generic parsing or
capability helpers: `ParseCapabilities`, `hdr_*`, `dimming_bl_lut`,
`SDE_PP_DITHER_V2`, `capture_mode`, `security_level`, `dest_scaler`,
`noise_layer_v1`, and histogram names. It did not expose a stock-generated
blob, concrete nonzero value, DCS command, SDE callback payload, or lower
frame-accounting side effect.

## Decision

Do not queue a Silver display probe from these residual live DRM property names
alone. They are already bounded by the stronger retained evidence: the
RM69260 first-frame 120 commit accepts and latches connector `62`, CRTC `164`,
plane `86`, framebuffer state, RM/Cesta/DSI liveness, vblank callbacks, and
CRTC frame-event work, while lower proof remains absent (`num_bl_frames=0`,
userspace `VSYNC=0`, measured FPS/frame count returning to zero, command-DMA
frame fields `0000`, panel brightness/`actual_brightness=0`, and no visible
text).

Reopen only if future stock evidence names a concrete payload or value for one
of these properties and ties it to a lower display-start signal below the
already-crossed KMS/DSI/vblank path.

## Next

N-SILVER remains source-only. The next useful Silver work is still source/log
review for a concrete selected-RM payload or a board-claimed passive inventory
only if transport freshness is needed.
