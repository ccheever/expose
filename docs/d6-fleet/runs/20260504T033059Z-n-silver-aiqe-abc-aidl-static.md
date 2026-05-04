# 20260504T033059Z N-SILVER AIQE/ABC AIDL Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Close the remaining "AIQE/ABC service" shortcut implied by the stock AIQE AIDL
library. This pass asks whether `setSsrcMode`, `setABCState`, `setABCMode`,
COPR, or related AIDL/client symbols name a stage0-safe RM69260 display-start
side effect after the selected-DT and live-DRM AIQE negatives.

No phone command was run.

## Inputs

- AIQE AIDL interface library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/vendor.qti.hardware.display.aiqe-V2-ndk.so`
  (`sha256=c604fa2c52b0d0cc7bcc23b66bc47275eb7b8585e2b002ad7f3759a784e57d92`)
- Stock `libsdmcore.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdmcore.so`
  (`sha256=f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`)
- Stock `libsdedrm.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdedrm.so`
  (`sha256=54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`)
- Selected-DT AIQE closure:
  `docs/d6-fleet/runs/20260504T015626Z-n-silver-aiqe-selected-dt-static.md`
- Clear live DRM inventory analysis:
  `docs/d6-fleet/runs/20260504T015926Z-n-clear-aiqe-rmclosure-report-analysis.md`

## Static Facts

The AIQE AIDL library defines the interface
`vendor.qti.hardware.display.aiqe.IDisplayAiqe` plus binder proxy/stub/default
classes. The exported callable surface is:

| Symbol family | Static role |
| --- | --- |
| `BpDisplayAiqe::setSsrcMode(int, string const&)` | Binder proxy transaction. |
| `BpDisplayAiqe::enableCopr(int, bool)` | Binder proxy transaction. |
| `BpDisplayAiqe::getCoprStats(int, vector<int>*)` | Binder proxy transaction/readback. |
| `BpDisplayAiqe::setABCState(int, int)` | Binder proxy transaction. |
| `BpDisplayAiqe::setABCReconfig(int)` | Binder proxy transaction. |
| `BpDisplayAiqe::setABCMode(int, string const&)` | Binder proxy transaction. |

The same library imports `AIBinder_prepareTransaction`, `AIBinder_transact`, and
other `libbinder_ndk.so` helpers. Its string/symbol surface does not name DRM
property writes, `SDE_DSPP_*` properties, RM69260, or panel-feature payloads.

Stock `libsdmcore.so` has the matching display-side wrappers:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sdm::DisplayBuiltIn::SetSsrcMode(...)` | `0x7d930` | Routes SSRC mode through the AIQE/SSRC feature interface when enabled. |
| `sdm::DisplayBuiltIn::SetABCState(bool)` | `0x7dd84` | Toggles ABC feature state when the ABC interface exists and is enabled. |
| `sdm::DisplayBuiltIn::SetABCReconfig()` | `0x7e1a8` | Reconfigures ABC through the feature interface. |
| `sdm::DisplayBuiltIn::SetABCMode(...)` | `0x7e594` | Sets ABC mode through the feature interface. |
| `sdm::DisplayBuiltIn::SetupABCFeature()` | `0x8fd4c` | Optional AIQE/ABC layer-resource setup. |
| `sdm::DisplayBuiltIn::SetupABC()` | `0x8c8b8` | Optional ABC initialization. |
| `sdm::DisplayBuiltIn::SetupAiqe()` | `0x8d26c` | Optional AIQE setup. |

The stock string surface is gated rather than unconditional. Relevant strings
include `Skipping AIQE setup. No panel feature property interface`, `AIQE SSRC
Enable property not set. Skipping SSRC enablement`, `ABC feature is not enabled`,
`ABC/Demura is enabled but no panels support it. Disabling..`, `COPR is not
enabled`, `Unsupported mixer split ... Skipping AIQE Feature enablement`, and
the existing error paths for missing SSRC/ABC feature interfaces.

`libsdedrm.so` does carry static property names for the AIQE family:
`SDE_DSPP_AIQE_MDNIE_IPC_V1`, `SDE_DSPP_AIQE_MDNIE_V1`,
`SDE_DSPP_AIQE_SSRC_DATA_V1`, `SDE_DSPP_AIQE_COPR_V1`,
`SDE_DSPP_AIQE_ABC_V1`, `SDE_DSPP_AIQE_AI_SCALER_V1`,
`SDE_DSPP_AIQE_MDNIE_ART_V1`, and `SDE_DSPP_AIQE_SSRC_CONFIG_V1`.
Those names are library capability strings, not proof that the selected RM69260
boot path installed the properties.

## Findings

The selected stock boot path still does not expose the AIQE catalog. Retained
Android boot selectors are `dtb_idx=2` and `dtbo_idx=49`; vendor_boot DTB `2`
has zero AIQE properties, and selected DTBO entry `49` has the active RM69260
panel overlay but zero AIQE properties. The raw DTBO table has AIQE fragments
only in non-selected entries `70..114`.

Clear run `154` then checked the live DRM surface after the corrected RM closure:
the recovered 51 KB `panel-feature-drm` report had `hits=0 needle=AIQE` and did
not expose any `SDE_DSPP_AIQE_*` property. This covers the AIQE scaler, ABC,
SSRC data/config, COPR, and MDNIE property-name families for the current
connector `62` / CRTC `164` surface.

Therefore the AIDL library is not a new Silver display-start candidate by
itself. Calling binder proxy methods would require an Android service context
and an enabled AIQE/ABC feature interface, while the stage0 display blocker is
below the already-crossed KMS/DSI/vblank/CRTC-frame-event path and the live DRM
inventory lacks the AIQE properties those interfaces would ultimately need.

## Interpretation

Do not build a Silver phone run whose only variable is AIQE AIDL, ABC/SSRC/COPR
client calls, direct `SDE_DSPP_AIQE_*` property-name writes, or enabling ABC from
library symbol names alone. Reopen this branch only if a later live inventory or
boot-chain selector change proves a concrete AIQE property/blob plus safe payload
and proof/disproof signals below the current first-frame 120 path.

## Result

No D6 gate advanced. N-SILVER remains source-only with no named phone run queued
from the AIQE/ABC AIDL branch.
