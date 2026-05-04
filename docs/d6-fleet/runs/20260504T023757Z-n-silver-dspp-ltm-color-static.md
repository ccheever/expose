# 20260504T023757Z N-SILVER DSPP/LTM/Color Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Classify the live DSPP/LTM/color-manager surface from Clear run `154` before
spending recovered Silver transport on broad CRTC DSPP, LTM, histogram, SPR,
DEMURA, or RC blob probes.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used retained Clear live DRM property inventory plus stock
`libsdmcore.so`, `libsdmdal.so`, and `libsdedrm.so` decode.

## Inputs

- Clear run `154` retained report:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T014938Z-post-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154-nowrap/metadata-aconfig/expose-clear-d3-aiqe-inventory-panel-feature-drm.txt`
- `libsdmcore.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdmcore.so`
- `libsdmcore.so` SHA-256:
  `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- `libsdmdal.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdmdal.so`
- `libsdmdal.so` SHA-256:
  `52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3`
- `libsdedrm.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdedrm.so`
- `libsdedrm.so` SHA-256:
  `54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`

## Live Surface

The retained Clear `154` report proves the corrected RM surface exposes a large
CRTC color/DSPP family, but not an enabled AIQE or ready stock payload:

| Object | Live properties | Current values |
| --- | --- | --- |
| connector `62` | `dimming_bl_lut`, `dimming_dyn_ctrl`, `dimming_min_bl`, `hdr_properties`, `hdr_metadata`, `DEMURA_PANEL_ID`, `bl_scale`, `sv_bl_scale` | dimming current zero or blob missing; `hdr_properties` blob `68`; `DEMURA_PANEL_ID` blob `79`; `bl_scale=1024`; `sv_bl_scale=65535` |
| CRTC `164` | `dspp_caps`, `SDE_DSPP_IGC/PCC/GC/PA/GAMUT/DITHER`, `SDE_DSPP_HIST_*`, `SDE_DSPP_LTM_*`, `SDE_SPR_*`, `SDE_DEMURA_*`, `SDE_DSPP_RC_MASK_V1` | `dspp_caps` blob value `192` with payload `00`; all listed DSPP/LTM/SPR/DEMURA/RC properties current `0` or missing blob |

The same report retained `hits=0` for `AIQE` and did not expose
`SDE_DSPP_AIQE_AI_SCALER_V1`.

## Static Symbols

Relevant stock `libsdmcore.so` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sdm::ColorManagerProxy::Validate(sdm::LayerStack*)` | `0xb12a4` | Converts layer/color state into queued PP feature configs. |
| `sdm::ColorManagerProxy::Commit()` | `0xb0f28` | Flushes queued PP features through the lower DPU/color hook. |
| `sdm::ColorManagerProxy::ColorMgrSetLtmPccConfig(void*, unsigned long)` | `0xb2154` | Packages a type `13` / feature `24` request with caller-supplied payload pointer and size. |
| `sdm::DPUColorManager::ColorMgrSetLtmPccConfig(void*, unsigned long)` | `0xb6e60` | Top-level DPU color-manager implementation returns unsupported. |

Relevant stock `libsdmdal.so` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sdm::HWDeviceDRM::SetPPFeature(sdm::PPFeatureInfo*)` | `0x2e1f0` | Converts SDM PP feature ids to DRM PP feature ids and performs CRTC color-manager ops. |
| `sdm::HWPeripheralDRM::SetPanelFeature(sdm::PanelFeaturePropertyInfo const&)` | `0x42c5c` | Routes supported panel-feature ids into the DRM panel-feature manager. |
| `sdm::HWPeripheralDRM::SetDppsFeature(unsigned int, ...)` | `0x40a2c` | Routes DPPS feature ids into the DRM DPPS manager. |
| `sdm::HWEventsDRM::RegisterHistogram(int, int, void*)` | `0x2ccd4` | Registers histogram event delivery; diagnostic/event surface. |

Relevant stock `libsdedrm.so` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sde_drm::DRMDppsManagerImp::CacheDppsFeature(unsigned int, __va_list)` | `0x4cc6c` | Caches DPPS feature object/property/value entries. |
| `sde_drm::DRMDppsManagerImp::CommitDppsFeatures(drmModeAtomicReq*, sde_drm::DRMDisplayToken const&, bool)` | `0x4d120` | Emits cached DPPS properties and LTM buffer ioctls during atomic commit. |
| `sde_drm::DRMDppsManagerImp::InitLtmBuffers(sde_drm::DRMDppsFeatureInfo*)` | `0x4d66c` | Requires a 96-byte caller payload and initializes/queues LTM buffers. |
| `sde_drm::DRMPanelFeatureMgr::ApplyDirtyFeature(drmModeAtomicReq*, sde_drm::DRMDisplayToken const&, sde_drm::DRMPanelFeatureInfo*)` | `0x51e98` | Converts panel-feature scalars/blobs into atomic property writes. |

## Findings

`ColorManagerProxy::Validate()` and `Commit()` are color-management plumbing.
The static path builds or queues PP feature configs from layer/color state, then
`Commit()` iterates queued entries and calls the lower color hook for each
feature. This is how stock SDM applies color mode, metadata, gamut, PCC, IGC,
and similar post-processing state. It is not a standalone display-start hook.

`ColorManagerProxy::ColorMgrSetLtmPccConfig()` can package a caller-supplied
payload pointer and size into a type `13`, feature `24` request. The top-level
`DPUColorManager::ColorMgrSetLtmPccConfig()` implementation returns
unsupported, and there is no retained live evidence of a nonzero stock LTM/PCC
payload. Without a concrete payload from stock logs or assets, this does not
justify hand-rolling a CRTC `SDE_DSPP_LTM_*` blob.

`HWDeviceDRM::SetPPFeature()` maps SDM PP ids through
`HWColorManagerDrm::ToDrmFeatureId()` before issuing lower DRM color-manager
ops. That path explains why many CRTC DSPP properties are live: they are the
kernel ABI for post-processing feature commits. The retained first-frame
negative is below KMS latch, DSI kickoff/wait, vblank, and CRTC frame-event
work; a broad zero-valued color-feature write would mostly test post-processing
state, not the missing panel/video accounting latch.

`DRMDppsManagerImp::CacheDppsFeature()` and `CommitDppsFeatures()` show DPPS
features are cached by feature id and display token, then either atomic-added
as regular properties or sent through LTM buffer ioctls. The LTM feature path
is not scalar: `InitLtmBuffers()` requires a non-null 96-byte payload and rejects
wrong-sized or duplicate buffer setup. This is LTM/hist/local-tone-map buffer
management, not a fresh RM69260 panel-on side effect.

`DRMPanelFeatureMgr::ApplyDirtyFeature()` is generic panel-feature submission.
For value type `2` it creates a DRM property blob from the caller payload, then
atomic-adds that blob; for scalar features it atomic-adds the scalar value. This
does not supply a safe payload shape. The live report has all candidate
SPR/DEMURA/RC blobs current `0`/missing except immutable identity blobs, and
the already-tested standalone demura-backlight/reset families were rejected or
accepted-but-insufficient.

Histogram paths (`HWEventsDRM::RegisterHistogram()`,
`HWEventsDRM::HandleHistogram()`, `vendor.display.enable_hist_intr`,
`SDE_DSPP_HIST_*`, and `SDE_DSPP_LTM_HIST_*`) are event/readout plumbing. They
may be useful diagnostics after scanout starts, but they do not name a missing
first-frame display-start operation.

## Interpretation

Close broad DSPP/LTM/color-manager/histogram/SPR/DEMURA/RC blob probes derived
only from the live property inventory. The live DRM ABI is real, but the stock
paths require concrete PP, DPPS, LTM, or panel-feature payloads and enabled
state. The retained live values are zero/missing, `dspp_caps` is `00`, and AIQE
is absent on the selected boot path.

This does not close a future named stock payload. If stock Android logs, assets,
or deeper source work identify a concrete nonzero LTM/PP/panel-feature payload
with proof signals below the already-crossed KMS/DSI/vblank/CRTC-frame-event
path, it can become a candidate. Until then, keep Silver unattended work on
source review. The later Clear `156` result superseded the staged Silver `151`
`sv_bl_scale=65535` capsule, so this older note no longer names an attended
Silver display slot.
