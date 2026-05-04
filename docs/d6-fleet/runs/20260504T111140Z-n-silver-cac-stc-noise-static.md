# 20260504T111140Z N-SILVER CAC/STC/Noise Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement; no phone run

## Purpose

Classify the remaining SDM residual cluster around CAC/STC color sampling,
AIQE SSRC, noise-layer plugin insertion, client-control CWB refresh, idle
fallback, deferred FPS frame-count, and HAL self-refresh properties before
treating them as possible Silver display-start shortcuts.

No phone, `adb`, `fastboot`, build-machine USB, board claim, or physical
operator action was used. The operator is unavailable, so this pass is limited
to retained evidence and vendor-library static decode.

## Inputs

- LLP 0134 fleet plan and current N-SILVER lane notes.
- Vendor SDM core:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
  SHA-256 `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- Vendor DRM shim:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdedrm.so`
  SHA-256 `54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`
- Vendor SDM DAL:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmdal.so`
  SHA-256 `52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3`
- Prior N-SILVER static closures:
  `20260504T024831Z-n-silver-qdcm-color-assets-static.md`,
  `20260504T033059Z-n-silver-aiqe-abc-aidl-static.md`,
  `20260504T081351Z-n-silver-plane-sspp-static.md`,
  `20260504T090459Z-n-silver-cwb-teardown-static.md`,
  `20260504T091702Z-n-silver-idlepc-autorefresh-crosslane-closure.md`,
  and `20260504T103516Z-n-silver-live-drm-residual-property-static.md`.

## Retained Evidence Search

A retained logcat search for exact residual terms did not find a selected-RM
display-start payload:

- `CAC enable`
- `CAC enabled`
- `SetStcColorMode`
- `ColorMgrSetStcMode`
- `ColorMgrGetStcModes`
- `color sampling`
- `vendor.display.idle_fallback_on_dspp`
- `vendor.display.defer_fps_frame_count`
- `vendor.display.enable_client_control_cwb_refresh`
- `vendor.display.enable_hal_self_refresh`
- `Noise Layer`
- `NoisePlugin`
- `GetNoiseAlgoFactoryIntf`
- `Mdnie`
- `SSRC`
- `default_aiqe_ssrc`
- `enable_aiqe_ssrc`

The broader retained-evidence search found only the stock SurfaceFlinger
capability line from
`stock-android-display-oracle/20260430T035523Z-clear-stock-display-on-oracle-087/highlights.txt`:
`CAC enabled: false`. That line is a display capability/readout state, not a
generated command, DRM property blob, DCS payload, or frame-accounting latch.

## Static Findings

The relevant `libsdmcore.so` exports are all above or beside the already-proven
first-frame 120 KMS/DSI/vblank path:

| Surface | Static role |
| --- | --- |
| `DisplayBuiltIn::colorSamplingOn()` / `colorSamplingOff()` | Gate on an internal feature byte, toggle cached sampling state, and call display callbacks with a 16-byte state payload. |
| `DisplayBuiltIn::SetStcColorMode()` / `GetStcColorModes()` | Color-manager STC mode and blend-space plumbing, with cached STC mode lists and DPU color-mode calls. |
| `DisplayBuiltIn::PerformCacConfig()` | Checks CAC support, logs optional debug config, copies `CacConfig` into `DisplayBuiltIn`, clears the mode-dirty byte, and notifies the service/core pointer. |
| `DisplayBuiltIn::IsCacV2Supported()` / `GetCacVerion()` | Iterate display-mode capability fields and return CAC support/version bits. |
| `DisplayBuiltIn::AllocateDummyLoopbackCACBuffer()` | Allocates a dummy loopback/CWB buffer when CAC version bits require it. |
| `DisplayBuiltIn::SetSsrcMode()` | Requires the AIQE/SSRC feature state and interface, updates the SSRC mode through that feature interface, and marks display state dirty. |
| `DisplayBase::NoiseInit()` / `HandleNoiseLayer()` / `GetNoisePluginParams()` / `InsertNoiseLayer()` | Load or query the noise plugin, store plugin output such as z-order/strength/alpha/temporal fields, and insert a synthetic noise layer into the composition layer stack. |
| `DisplayBase::ConfigureCwbForIdleFallback()` / CWB helpers | Writeback and idle-fallback composition plumbing, already separated from the physical RM connector by the CWB teardown closure. |
| `DisplayBase::PerformSelfRefresh()` / `HandleSelfRefresh()` | Idle/self-refresh maintenance around the SDM/DPU resource path, already bounded by the idle-PC/autorefresh closure. |

The string table names related properties and factories:
`vendor.display.default_aiqe_ssrc_mode`,
`vendor.display.enable_aiqe_ssrc`,
`vendor.display.idle_fallback_on_dspp`,
`vendor.display.defer_fps_frame_count`,
`vendor.display.enable_hal_self_refresh`,
`vendor.display.enable_client_control_cwb_refresh`,
`vendor.display.disable_noise_layer`,
`libssrc.so`, and `GetNoiseAlgoFactoryIntf`.
Those names did not add a generated selected-RM payload or a lower display-start
side effect.

## Decision

Close CAC/STC/color-sampling, AIQE SSRC property/interface names, noise-plugin
layer insertion, client-control CWB refresh, idle fallback, deferred FPS
frame-count, HAL self-refresh, and MDNIE/SSRC property-name branches as
immediate Silver display probes.

This does not say those features are irrelevant to stock Android rendering. It
says they do not currently identify the missing lower signal. Existing Silver
and Clear evidence has already crossed ordinary KMS latch, DSI kickoff/wait,
video vblank, CRTC frame-event work, event registration, color/PP capability
inventory, CWB teardown classification, and first-frame 120 RM/Cesta liveness.
The negative proof remains lower: `num_bl_frames=0`, userspace `VSYNC=0`,
measured FPS/frame count returning to zero, command-DMA frame fields `0000`,
panel brightness/`actual_brightness=0`, and no visible text.

Reopen this family only if future stock evidence names a concrete generated
payload or callback side effect tied to one of the lower proof signals. Examples
that would qualify: a generated STC/PP feature payload, a concrete CAC payload
that changes selected-RM scanout behavior, a noise-layer property blob tied to
frame accounting, an SSRC/MDNIE payload installed for selected `dtb_idx=2` /
`dtbo_idx=49`, or a CWB/self-refresh callback that directly changes the
physical connector/CRTC rather than writeback or idle bookkeeping.

## Next

N-SILVER stays source-only while the operator is unavailable. Do not build a
phone run from these residual names. If Silver transport freshness becomes
necessary, do only a serial-pinned passive inventory after the board claim and
handoff.
