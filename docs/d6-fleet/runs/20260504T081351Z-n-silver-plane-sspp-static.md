# 20260504T081351Z N-SILVER Plane/SSPP Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement; no phone run

## Purpose

Classify whether stock Android's HWC/device-composition path, UBWC app
buffers, plane `src_config`, `scaler_v1`/`scaler_v2`, SSPP LUT/tonemap,
solid-fill/noise-layer, QOS, or `core_clk`/`ubwc_clk` surfaces justify the
next Silver display probe.

## Inputs

- Vendor display extract:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmdal.so`
  SHA-256 `52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3`
- Vendor DRM shim:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdedrm.so`
  SHA-256 `54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`
- Vendor SDM core:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
  SHA-256 `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- Stock Android display oracle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T123139Z-clear-stock-sf-sdm-oracle/surfaceflinger.txt`
  and `display-log-filtered.txt` SHA-256
  `e85a2dd0aa0542e0d41b319a9dfbce3c05f585614b66e8b75914686a801b4c87`
- Clear retained plane artifact:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T014938Z-post-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154-nowrap/metadata-aconfig/expose-clear-d3-aiqe-inventory-plane-props.txt`
  SHA-256 `b27cf0ad23a49fd83a09e5a8755b6142a717a4d9eedccd94a2832723e6c88e18`

No phone command was run. P-GREEN still owns the shared build-machine ADB and
fastboot claims, and N-SILVER has no current board-approved display run.

## Static Findings

`libsdmdal.so` exports the expected SDM-to-DRM plane/composition helpers:
`HWDeviceDRM::SetSrcConfig`, `SetQOSData`, `SetSsppTonemapFeatures`,
`SetSsppLutFeatures`, `SetScaleLutConfig`, `SetMixerAttributes`,
`SetSolidfillStages`, `SetNoiseLayerConfig`, `ResetROI`,
`SetupConcurrentWriteback`, `AtomicCommit`, and `PowerOn`. `HWScaleDRM`
exports both scaler encoders.

`libsdedrm.so` exports the lower DRM plane setters for scaler config,
decimation, multi-rect mode, extended source/destination/image/exclusion
rects, CSC/FP16/UCSC/DGM/CAC blocks, plane retention/post-commit cleanup, CRTC
ROI, CRTC solid-fill stages, CRTC noise-layer config, connector ROI, and
connector scaler LUT. Its string table names `src_config`, `scaler_v1`,
`scaler_v2`, `rotation`, `zpos`, `alpha`, `blend_op`, `src_rect_extn`,
`dst_rect_extn`, `excl_rect_v1`, `noise_layer_v1`, `core_clk`, `ubwc_clk`, and
`SDE_SSPP_*` feature names.

The stock SurfaceFlinger oracle confirms visible Android is using the same
active display geometry and cadence as the current Expose tuple:
`1260x2800`, active mode `120.00 Hz`, full-display ROI, and device
composition. It also reports three active HWC layers, all `composition=DEVICE`,
with app/status/shade buffers in `RGBA_8888_UBWC`. The framebuffer-surface
buffers in the same dump are `1260x2800`, stride `1280`, Android format `1`,
fourcc `875708993` (`AB24`), modifier `0`, and `compressed: false`.

The display-log-filtered stock oracle did not expose a concrete low-level
`src_config`, QSEED/scaler, UBWC-stats, SSPP LUT/tonemap, solid-fill,
noise-layer, or QOS payload suitable for replay. The retained Clear plane
artifact only confirms the selected plane id (`plane=86`) and successful card
access for that collection target; it does not contain a stock-generated plane
property blob.

## Decision

Close broad N-SILVER run ideas based only on stock device composition, UBWC
app-layer buffers, plane/scaler property names, QOS/BW/core/UBWC clock names,
SSPP LUT/tonemap names, solid-fill/noise-layer helpers, or generic
`SetSrcConfig()`/`SetScaler()` existence.

This is not evidence that those paths are impossible contributors. It is a
scope decision: the existing Silver and Clear paths already accepted and
latched the first-frame 120 Hz tuple on connector `62`, CRTC `164`, plane `86`,
and a full-screen AB24/XR24 framebuffer, with RM engines and Cesta votes live.
The missing signal remains below ordinary plane validation and composition
selection: sustained VSYNC/FPS/frame accounting, command-DMA frame progress,
panel brightness, and visible text.

Reopen this family only if a later stock trace, vendor log, retained HWC/SDM
artifact, or source decode names a concrete generated payload or value below
the already-crossed KMS/DSI latch. Examples that would qualify: a specific
`src_config` blob, scaler blob, SSPP LUT/tonemap feature payload, UBWC stats
ROI payload, QOS tuple, or plane/mixer side effect that stock applies and the
current stage0 target demonstrably omits.

## Next

N-SILVER stays source-only. Do not build a phone run from these broad
plane/SSPP/scaler/QOS/UBWC clues. If Silver transport needs checking, do only a
serial-pinned passive inventory after the board claim/handoff.
