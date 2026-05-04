# 20260504T010716Z N-SILVER SDM Demura/Brightness Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Decide whether stock SDM's built-in-display brightness, post-commit, demura,
SPR, or `SetPanelFeatureConfig()` paths name a new Silver display-start payload.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used stock userspace display artifacts and retained Silver
run notes only.

## Inputs

- Stock SDM core library:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/selected-extract/vendor/lib64/libsdmcore.so`
- `libsdmcore.so` SHA-256:
  `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- Stock userspace DRM library:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/selected-extract/vendor/lib64/libsdedrm.so`
- `libsdedrm.so` SHA-256:
  `54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`
- Stock kernel DRM module:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor/lib/modules/msm_drm.ko`
- `msm_drm.ko` SHA-256:
  `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`

## Static Symbols

Relevant stock `libsdmcore.so` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sdm::DisplayBuiltIn::SetPanelBrightness(float, bool)` | `0x78448` | Scales SDM brightness to panel BL units and calls the DPU brightness hook. |
| `sdm::DisplayBuiltIn::SetPanelFeatureConfig(int, void*)` | `0x7ea94` | Dispatches DemuraTn/OEM config ids, not the AI-scaler blob path. |
| `sdm::DisplayBuiltIn::PostCommit()` | `0x82e90` | Runs normal `DisplayBase::PostCommit()`, deferred brightness, DPPS notifications, and demura refresh. |
| `sdm::DisplayBuiltIn::HandleDemuraScreenRefresh()` | `0x86450` | Gated demura resource/status refresh path. |
| `sdm::DisplayBuiltIn::HandleDemuraLayer(sdm::LayerStack*)` | `0x87dd0` | Layer-stack demura resource injection path. |
| `sdm::DisplayBuiltIn::SetupSPR()` | `0x8c22c` | Optional SPR factory/interface setup. |
| `sdm::DisplayBuiltIn::SetupABCFeature()` | `0x8fd4c` | Optional AIQE/ABC layer-resource setup. |
| `sdm::DisplayBase::SetupPanelFeatureFactory()` | `0x6dcc4` | Loads panel-feature factories and conditionally initializes SPR/ABC/demura interfaces. |

The string surface includes the expected gated feature wording:

- `DisplayBuiltIn::%s: Skipping AIQE setup. No panel feature property interface`
- `DisplayBuiltIn::%s: Adding Aiqe ABC feature - UDC layer`
- `DisplayBuiltIn::%s: Unable to set mode on AIQE SSRC feature interface`
- `DisplayBuiltIn::%s: Unable to set commit on AIQE SSRC feature interface`
- `CoreImpl::%s: Feature Enable Demura = %d, ABC = %d`

## Findings

`SetPanelBrightness(float,bool)` is more than a raw backlight write, but the
extra work is not a standalone display-start mechanism. It validates the float
range, scales through stored panel brightness limits, calls the DPU
`SetPanelBrightness(int)` hook, and then, on the successful non-deferred path,
calls `HandleDemuraScreenRefresh()`. `PostCommit()` reaches the same demura
refresh helper after `DisplayBase::PostCommit()` and after its deferred
brightness handling.

`HandleDemuraScreenRefresh()` is strongly gated. It returns immediately if the
demura-enable byte is clear, then queries per-display demura status through
`CompManager::SetDemuraStatusForDisplay(...)+0x54`, checks for a demura
interface pointer, calls through that interface, and only notifies strategy or
resource code if the returned demura resource count is nonzero. This makes the
stock brightness tail a demura maintenance path, not a general substitute for
the already-tested connector brightness, DCS brightness, or raw panel-feature
reset writes.

`SetPanelFeatureConfig(int,void*)` closes another tempting ambiguity. The
decoded switch accepts ids `0..11` and dispatches only to DemuraTn/OEM helpers:
`SetDemuraTnCWBSamplingPeriod`, `SetDemuraTnEventsCtrl`,
`SetDemuraTnUserCtrl`, `CleanupDemuraConfig`, `TriggerDemuraOemPlugIn`,
`ReloadDemuraCalibFiles`, `SetDemuraDisplayEventsCtrl`, `QueryDemuraTnInfo`,
`SetDemuraTnBatchId`, `SetDemuraTnAodHandlerCtrl`, and
`SetDemuraTnAgingSurfTransfer`. It is not the DAL `SetPanelFeature(id=14,
size=1968)` AI-scaler branch, and it is not a generic DRM first-frame property
target.

`HandleDemuraLayer()`, `SetupSPR()`, `SetupABCFeature()`, and
`SetupPanelFeatureFactory()` are useful map points for future source review, but
they are setup/resource/layer paths. Existing Silver and Clear evidence has
already closed generic reset-family, demura panel-id clone, demura-backlight,
SPR/DEMURA init, BL-scale, dim-layer, and raw brightness/DCS variants as
accepted or delivered but insufficient.

## Interpretation

Stock SDM does couple successful brightness/post-commit work to demura refresh,
but the coupling only matters when stock demura/ABC/SPR resources and interfaces
are enabled and live. The current retained evidence does not prove that for the
stage0 first-frame 120 environment, and the latest passive AIQE inventory on the
Clear lane did not recover a usable live property/blob report before transport
loss. Therefore a Silver payload that simply repeats brightness, runs an
unqualified `SetPanelFeatureConfig()` analog, or pokes broad demura/SPR setup is
not better justified than already closed branches.

The static result sharpens the next-build rule: only spend recovered Silver
transport on a demura/ABC/SPR/AIQE side effect if a current inventory or deeper
static decode names the exact live resource, property, blob, or interface state
and gives concrete proof/disproof signals below the already-crossed KMS, DSI
kickoff, video-vblank, and CRTC frame-event surfaces.

## Next Action

Do not build a generic Silver brightness, demura, SPR, ABC, or
`SetPanelFeatureConfig()` probe. Continue source/static review of stock
SDM/MSM mode, power, DPPS, post-switch, and panel/video accounting paths, or
wait for a recovered current inventory that proves a named live AIQE/demura
surface before any phone run.
