# 20260504T195457Z N-SILVER Composer3/DisplayConfig AIDL Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained-log review
Classification: display blocker refinement; no phone run

## Purpose

Classify the generated QTI Composer3 and DisplayConfig V12 AIDL/NDK interface
libraries from the Nothing display extract before treating their exported method
names as fresh Silver display-start candidates. This run used only local source
and retained evidence. It did not claim board resources, run `adb`, run
`fastboot`, touch Silver, reboot a phone, or use `say`.

## Inputs

- Extract root:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z`
- `lib64/vendor.qti.hardware.display.composer3-V1-ndk.so`
  SHA-256 `a9f36be53423eb812c57532463581e33a00eb4d56f114ba464a7a0add8d396fc`
- `lib64/vendor.qti.hardware.display.composer3-V2-ndk.so`
  SHA-256 `7612e17c7f03ab9446c3b800dc48c6b2f5651ed7745a4e4780e7b02f2e7f41e0`
- `lib64/vendor.qti.hardware.display.composer3-V3-ndk.so`
  SHA-256 `7ffedca1c1c94bcccec093286ecc3281990518d3bc679a6e73549407eb960c7b`
- `lib64/vendor.qti.hardware.display.config-V12-ndk.so`
  SHA-256 `323ecac3510b2036ec970b61e370c23c5eacf81824c94badb6424b6c9110eecc`
- Prior Silver closures:
  - `docs/d6-fleet/runs/20260504T114051Z-n-silver-displayconfig-utils-static.md`
  - `docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md`
  - `docs/d6-fleet/runs/20260504T111140Z-n-silver-cac-stc-noise-static.md`
  - `docs/d6-fleet/runs/20260504T112007Z-n-silver-commit-callback-residual-static.md`
  - `docs/d6-fleet/runs/20260504T113217Z-n-silver-display-color-service-static.md`

## Commands

Representative reducers:

```sh
shasum -a 256 \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/vendor.qti.hardware.display.composer3-V1-ndk.so \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/vendor.qti.hardware.display.composer3-V2-ndk.so \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/vendor.qti.hardware.display.composer3-V3-ndk.so \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/vendor.qti.hardware.display.config-V12-ndk.so

nm -D -C \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/vendor.qti.hardware.display.composer3-V3-ndk.so |
  rg 'qtiExecuteCommands|qtiTryDrawMethod|QtiDisplayCommand|QtiLayerCommand|IQtiComposer3Client|DisplayCommand|CommandResultPayload|ClientTarget'

nm -D -C \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/vendor.qti.hardware.display.config-V12-ndk.so |
  rg 'setContentFps|configureCacV2|notifyContentFps|setPanelBrightness|getPanelBrightness|setDSIClk|getDSIClk|controlQsyncCallback|Qsync|CWB|DisplayConfig|IDisplayConfig'

rg -n 'android\.hardware\.graphics\.composer3\.IComposer/default|vendor\.qti\.hardware\.display\.config\.IDisplayConfig/default|qtiExecuteCommands|qtiTryDrawMethod|configureCacV2|setContentFps|notifyContentFps' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence \
  docs
```

## Static Findings

| Library family | Static result | Silver relevance |
| --- | --- | --- |
| `vendor.qti.hardware.display.composer3-V1/V2/V3-ndk.so` | Generated binder proxy/stub/parcelable surfaces for `aidl::vendor::qti::hardware::display::composer3::IQtiComposer3Client`, `BpQtiComposer3Client::qtiExecuteCommands()`, `BpQtiComposer3Client::qtiTryDrawMethod()`, `QtiDisplayCommand`, `QtiLayerCommand`, and Android Composer3 `DisplayCommand` / `CommandResultPayload` / `ClientTarget` parceling. | These names describe interface containers and marshaling. They do not encode a selected RM69260 connector/CRTC/plane tuple, DSI command sequence, brightness side effect, command-DMA accounting path, or generated lower display-start payload. |
| `vendor.qti.hardware.display.config-V12-ndk.so` | Generated binder proxy/stub/parcelable surfaces for `IDisplayConfig`, `IDisplayConfigCallback`, `Attributes`, `HDRCapsParams`, `Rect`, `CacV2Config`, and `CacV2ConfigExt`. Exported proxy names include already-bounded DisplayConfig operations such as active-config, power/mode, panel brightness/luminance, partial-update, QSync, idle, DPPS AD ROI, CWB/writeback, DSI bit-clock, TUI/camera, callbacks, debug properties, plus V12 CAC V2 and content-FPS names. | This duplicates the already-bounded DisplayConfig/client utility families and adds interface names for CAC V2/content-FPS/callbacks. The library does not provide implementation-side generated values or a selected-RM payload below the already-proven KMS/DSI/vblank/event path. |

The Composer3 command vector is a transport shape. Without the service
implementation or retained logs naming a concrete `QtiDisplayCommand` /
`QtiLayerCommand` payload, `qtiExecuteCommands()` and `qtiTryDrawMethod()` are
not enough to justify another Silver phone run.

## Retained Evidence Search

Retained stock and probe logs contain repeated service-manager evidence for:

- `android.hardware.graphics.composer3.IComposer/default`
- `vendor.qti.hardware.display.config.IDisplayConfig/default`

The same retained search did not surface a selected-RM payload from
`qtiExecuteCommands`, `qtiTryDrawMethod`, `configureCacV2`, `setContentFps`, or
`notifyContentFps`. The useful hits are service registration, VINTF manifest
lookups, service-list entries, and binder cache warnings. Those are above the
missing lower display-start proof.

## Decision

Close generated Composer3 and DisplayConfig V12 AIDL/NDK interface libraries as
immediate N-SILVER display probes.

Reopen only if future source or retained logs name a concrete generated
`QtiDisplayCommand`, `QtiLayerCommand`, DisplayConfig V12 method payload, CAC V2
payload, or content-FPS payload that maps to connector `62`, CRTC `164`, plane
`86`, a selected RM69260 DSI command, panel brightness, command-DMA line/frame
progress, sustained lower-level FPS/`num_bl_frames`, or visible text.

## Next

N-SILVER remains source-only with no current Silver display run queued. Do not
queue AIDL interface-library, QTI Composer3 command, DisplayConfig V12, CAC V2,
or content-FPS probes from method names alone.
