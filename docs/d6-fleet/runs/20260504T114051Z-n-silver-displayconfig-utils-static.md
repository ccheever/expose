# 20260504T114051Z N-SILVER DisplayConfig/Utils Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained-log review
Classification: display blocker refinement; no phone run

## Purpose

Classify the remaining vendor DisplayConfig client/marshal library and adjacent
SDM/DRM utility libraries before treating their exported names as possible
Silver display-start shortcuts.

No phone, `adb`, `fastboot`, build-machine USB, board claim, or operator action
was used. The operator is unavailable, so this pass is limited to retained
evidence and vendor-library static decode.

## Inputs

- Vendor DisplayConfig client/device wrapper:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libdisplayconfig.qti.so`
  SHA-256 `e0685dd14a1be6437654d683d7deac478b722f613a7891db647b18ab9ec42a24`
- Vendor SDM utility library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmutils.so`
  SHA-256 `c80902fda4788517a1d8d3fe5ab34c8390cf9cddfcad22b87767554d74d1e150`
- Vendor DRM utility library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libdrmutils.so`
  SHA-256 `e5e01ec10c7fa8651dabd657094fd74341c618907352cd912fb2701bc9e3d0fa`
- Prior N-SILVER closures:
  `20260504T030212Z-n-silver-displayconfig-backlight-static.md`,
  `20260504T011032Z-n-silver-sdm-dpps-static.md`,
  `20260504T011600Z-n-silver-sdm-display-state-static.md`,
  `20260504T090459Z-n-silver-cwb-teardown-static.md`,
  `20260504T100634Z-n-silver-syncwait-timeout-static.md`,
  `20260504T102402Z-n-silver-stock-sdm-idle-resource-static.md`,
  `20260504T112007Z-n-silver-commit-callback-residual-static.md`, and
  `20260504T112424Z-n-silver-gralloc-qos-composer-static.md`.

## Commands

Useful reducers:

```sh
nm -D -C libdisplayconfig.qti.so |
  rg 'ClientImpl::|DeviceClientContext::Parse|SetPanelBrightness|Qsync|CWB|DSIClk|Idle|Power|VSync|Luminance'

nm -D -C libsdmutils.so |
  rg 'sdm::(Debug|Fence|Sys|DynLib|Get|Is|Set|Layer|Format|Rect)'

nm -D -C libdrmutils.so |
  rg 'DRM|CreateFbId|RemoveFbId|CreateEventHandle|Init|ResMgr|Master|LibLoader'

rg -n -i --max-count 100 -g '*logcat*' -g '*kmsg*' -g '*serial*' \
  'vendor\.qti\.hardware\.display\.config|IDisplayConfig|SDMDisplay::(SetPowerMode|FinalizeDisplayConfig|SetPanelBrightness|GetPanelBrightness|SetDSIClk|GetDSIClk)|CWBBufferDone|NotifyQsync|NotifyIdleStatus' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro docs/d6-fleet/runs
```

## Static Findings

The remaining libraries are transport and helper surfaces around already-bounded
display families:

| Library | Static role |
| --- | --- |
| `libdisplayconfig.qti.so` | HIDL client/device marshal wrapper for DisplayConfig operations: active config, power mode, panel brightness/luminance, partial update, QSync mode/callback, idle timeout/collapse/status callback, DPPS AD ROI, CWB output buffer/writeback capability, DSI bit-clock get/set, display attributes/type, TUI/camera/display-animating state, and debug-property reads. |
| `libsdmutils.so` | SDM helper plumbing: geometry and layer-rect transforms, format/UBWC/CWB helpers, `Debug::GetProperty()` wrappers over `vendor.display.*` toggles, `Fence` create/dup/merge/wait/status helpers, dynamic library loading, and small `Sys::*` syscall wrappers. |
| `libdrmutils.so` | DRM resource helper plumbing: dynamic `libdrm` loading, `DRMMaster::CreateFbId()`, `RemoveFbId()`, `CreateEventHandle()`, `DRMResMgr::Init()`, and `drmModeGet*` resource enumeration wrappers. |

The DisplayConfig library does not expose an independent RM69260 payload. Its
client calls and device parsers route into families already classified for
Silver: brightness and backlight, display state/power/mode, QSync/DFPS/idle,
partial update/DPPS, CWB/writeback, DSI bit-clock, secure/TUI, and callbacks.
The visible strings are library/descriptors plus null-interface warnings such
as `IDisplayConfigCallback provided is null` and `ConfigInterface is invalid`.

The SDM utility library is lower-level glue, but its exported operations are
still readout, formatting, property, fence, or wrapper helpers. Its strings
include `vendor.display.comp_mask`, `vendor.display.idle_time`,
`vendor.display.disable_scaler`, `vendor.display.disable_avr`,
`vendor.display.window_rect`, `vendor.display.enable_inline_writeback`, and
`------------Active Fences Info---------`. Those are useful debug knobs and
diagnostics, not selected-RM panel commands.

The DRM utility library can create framebuffer IDs, event handles, and enumerate
DRM resources. Silver/Clear already proved the concrete KMS objects and
foreground first-frame 120 atomic tuple: connector `62`, CRTC `164`, plane `86`,
full-screen framebuffer, RM engines, Cesta votes, DSI kickoff/wait paths,
generic vblank delivery, CRTC frame-event work, and signaled fences. Reopening
DRM helper wrappers alone would only repeat object setup/readout.

## Retained Evidence Search

Retained logs show stock service registration and ordinary DisplayConfig/SDM
state changes, not a generated display-start payload:

- `servicemanager` finds
  `vendor.qti.hardware.display.config.IDisplayConfig/default` in the device
  VINTF manifest.
- Stock SDM logs include `SDMDisplay::FinalizeDisplayConfig: Active
  configuration changed ...` and `SDMDisplay::SetPowerMode: display = 0,
  mode = ...`.
- Binder warnings sometimes name
  `vendor.qti.hardware.display.config.IDisplayConfig/default`, but the same
  warning pattern appears for many unrelated Android services.

Those lines do not name connector `62`, CRTC `164`, plane `86`, an RM69260 DSI
command, panel brightness, command-DMA frame accounting, or visible text. They
stay above or beside the already-crossed KMS/DSI/vblank/event path.

## Decision

Close DisplayConfig client/marshal wrappers, SDM utility helpers, and DRM
utility helpers as immediate Silver display probes.

This does not close a future concrete payload discovered through one of those
interfaces. It closes source-free ideas such as "try DisplayConfig", "try DSI
clock through DisplayConfig", "try the DRM helper path", "try SDM debug
properties", or "toggle utility/fence helpers" without a generated value tied
to lower proof.

Reopen this family only if future evidence names a concrete generated
DisplayConfig, SDM utility, or DRM utility payload that acts below the
already-proven KMS/DSI/vblank/event surfaces and is tied to one of the missing
proofs: sustained FPS/frame count, `num_bl_frames`, command-DMA frame fields,
panel brightness, or visible text.

## Next

N-SILVER stays source-only while the operator is unavailable. Do not build a
phone run from DisplayConfig/client, utility-library, debug-property, DRM
resource-helper, or fence-helper names alone. If Silver transport freshness
becomes necessary, do only a serial-pinned passive inventory after the board
claim and handoff.
