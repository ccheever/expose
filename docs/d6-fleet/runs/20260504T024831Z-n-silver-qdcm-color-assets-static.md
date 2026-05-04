# 20260504T024831Z N-SILVER QDCM Color Assets Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Classify the stock RM69260 QDCM calibration assets before treating the previous
DSPP/LTM/color closure as a build gap. This pass asks whether the concrete
`PostBlend*` assets in the stock display config are safe direct DRM blob
payloads for Silver, or whether they are consumed by SDM's color-mode pipeline.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used stock display configuration files and vendor library
static decode only.

## Inputs

- QDCM calibration JSON:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-display-config-20260429/display/qdcm_calib_data_rm69260_amoled_vid_mode_dsi_boe_panel_with_DSC.json`
- QDCM calibration JSON SHA-256:
  `8d8c52f50dd5c348f83e91cf149e1242e6fa9ea6b7c6045d17b35be65e9c4eb8`
- `libsdmcore.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
- `libsdmcore.so` SHA-256:
  `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- `libsdmclient.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmclient.so`
- `libsdmclient.so` SHA-256:
  `3d92366b6bdca259a7f0df52c82b830f37ed9b7a10d8064bff6aada945004949`

## Asset Surface

The stock JSON is for
`rm69260_amoled_vid_mode_dsi_boe_panel_with_DSC` and contains named modes
`Custom`, `Game`, `HDR`, `Native`, `P3`, and `sRGB`, plus `Common` post-blend
payloads. Payload lengths in the JSON are:

| Scope | Field | Hex-string length |
| --- | --- | ---: |
| `Common` | `PostBlendGC` | `9892` |
| `Common` | `PostBlendGamut` | `555874` |
| `Common` | `PostBlendIGC` | `3718` |
| `sRGB` / `Custom` / `P3` | `PostBlendGameBlob` | `27638` |
| `Game` | `PostBlendGameBlob` | `27756` |
| `HDR` | `PostBlendHdrBlob` | `5260` |
| most named modes | `PostBlendPCC` | `60` |
| most named modes | `PostBlendPa` | `3602..3640` |
| most named modes | `PostBlendGC` / `PostBlendIGC` | `190` / `236..238` |

After decoding the byte-order quirk, these are Snapdragon Color Manager assets,
not raw kernel property blobs. Examples:

- `sRGB.PostBlendIGC` decodes to JSON with `Predefined="Rec601"`,
  `ditherEnable=true`, `ditherStrength=4`, `enable=true`, and
  `numEntries=385`.
- `sRGB.PostBlendGC` decodes to JSON with `Predefined="2p2"`,
  `bitsRounding=10`, `enable=true`, and `numEntries=1280`.
- `sRGB.PostBlendGameBlob` decodes to a `game_enhancements_lib` XML blob with
  `QDCM_version=6.26`; its PA controls are disabled in the sampled blob.
- `HDR.PostBlendHdrBlob` decodes to an `hdr_lib` XML blob with
  `QDCM_version=6.26`, `panel_color_mode=DCIP3`,
  `panel_max_luminance=1564.400390625`, and `SDR_peak_luminance=400`.

## Static Symbols

Relevant stock `libsdmcore.so` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sdm::DisplayBase::ApplyDefaultDisplayMode()` | `0x569d0` | Invokes the color-manager default-mode path during SDM display setup. |
| `sdm::DisplayBase::SetColorModeInternal(...)` | `0x71ff0` | Validates a requested mode/render intent and calls the color manager with SDM color-mode state. |
| `sdm::ColorManagerProxy::ColorMgrSetModeWithRenderIntent(...)` | `0xb1194` | Caches requested mode/render-intent fields and marks the color mode dirty. |
| `sdm::ColorManagerProxy::UpdateModeHwassets(int, snapdragoncolor::ColorMode, bool, ColorMetaData const&)` | `0xb3294` | Calls the lower Snapdragon Color Manager to generate hardware assets, then converts output into queued PP features. |
| `sdm::ColorManagerProxy::Validate(sdm::LayerStack*)` | `0xb11c0` | Converts dirty color/layer state into PP feature work for commit. |
| `sdm::ColorManagerProxy::Commit()` | `0xb0f28` | Flushes queued PP features through the lower color hook. |

Relevant stock `libsdmclient.so` symbols show the Android client-side entry
points are color-mode controls, not low-level DRM blob submitters:

| Symbol family | Static role |
| --- | --- |
| `SDMColorModeMgr::{PopulateColorModes, SetColorModeWithRenderIntent, ApplyCurrentColorModeWithRenderIntent}` | Loads and applies SDM/QDCM color modes. |
| `SDMColorModeStc::{GetStcColorModeFromMap, CacheColorModeWithRenderIntent, ApplyCurrentColorModeWithRenderIntent}` | Maps API color modes/render intents/dynamic range to Snapdragon Color Manager mode assets. |
| `SDMDisplayBuiltIn::{SetColorMode, SetColorModeById, SetColorModeWithRenderIntent}` | Built-in display API path to the SDM color manager. |
| `SDMQDCMModeManager::{EnableQDCMMode, EnableActiveFeatures}` | QDCM service/control surface for active color features. |

## Findings

The QDCM JSON gives stock RM69260 color calibration data, including GC, gamut,
IGC, PCC, PA, game, and HDR payloads. That refines the previous DSPP/LTM/color
closure: the issue is not that stock has no color assets at all, but that these
assets are high-level Snapdragon Color Manager inputs.

`DisplayBase::ApplyDefaultDisplayMode()` and
`DisplayBase::SetColorModeInternal()` route default-mode and requested-mode work
to the color-manager interface. `ColorManagerProxy::ColorMgrSetModeWithRenderIntent()`
records the requested mode/render intent and marks the mode dirty; it does not
submit a DRM property blob.

`ColorManagerProxy::UpdateModeHwassets()` is the key conversion boundary. The
static body builds a hardware-output parameter object, passes the requested
`snapdragoncolor::ColorMode` and `ColorMetaData` into the lower Snapdragon Color
Manager, then calls `ColorManagerProxy::ConvertToPPFeatures(...)` before marking
queued PP state dirty for `Commit()`. That means the JSON/XML assets are not the
kernel ABI. The kernel-facing payload is whatever PP feature binary the closed
color-manager library generates after mode selection and metadata conversion.

`libsdmclient.so` reinforces the same layering: client symbols center on
`SetColorMode`, render intents, dynamic range, QDCM mode management, and STC
color-mode maps. They do not expose a safe shortcut that stuffs the JSON/XML
payloads directly into CRTC `SDE_DSPP_*` or `SDE_DSPP_LTM_*` properties.

The retained Clear `154` live DRM inventory still matters: CRTC `164` exposes
many DSPP/LTM/SPR/DEMURA/RC properties, but their current values are zero or
missing, `dspp_caps` is `00`, and AIQE is absent. The QDCM assets explain how
stock color modes may eventually generate PP feature commits, but they do not
identify a frame-accounting, panel-brightness, or video-start side effect below
the already-crossed KMS latch, DSI kickoff/wait, video vblank, and CRTC
DONE/release/retire frame-event surface.

## Interpretation

Do not build a Silver payload that writes QDCM hex strings, decoded JSON, or
decoded XML directly as DRM blobs. That would test an invented ABI, not the stock
SDM color path.

Close QDCM assets as an immediate Silver build shortcut. A future color payload
can still be promoted if source work or stock logs expose the generated
kernel-facing PP feature id, payload bytes, blob size, and an enabled mode that
correlates with proof signals below the current first-frame blocker. Without
that generated PP feature payload, QDCM remains a color/tone-mapping calibration
surface, not the next unattended display-start candidate.

Keep Silver unattended work on source review and keep the staged `151`
`sv_bl_scale=65535` capsule as the next attended Silver display slot after board
claim and transport recovery.
