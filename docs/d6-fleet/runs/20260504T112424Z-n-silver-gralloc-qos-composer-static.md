# 20260504T112424Z N-SILVER Gralloc/QOS/Composer Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained-log review
Classification: display blocker refinement; no phone run

## Purpose

Classify the remaining vendor display allocator, mapper, QOS, display-debug,
and composer-service surfaces before treating them as possible Silver
display-start shortcuts.

No phone, `adb`, `fastboot`, build-machine USB, board claim, or physical
operator action was used. The operator is unavailable, so this pass is limited
to retained evidence and vendor-library static decode.

## Inputs

- LLP 0134 fleet plan and current N-SILVER lane notes.
- Vendor gralloc core:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libgralloccore.so`
  SHA-256 `a2b19d8c35a79ff9d8e7073962eb63e739fd6d7fece710de4b362974e1a192d3`
- Vendor gralloc wrapper:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libgralloc.qti.so`
  SHA-256 `c382f6e5a973320d3f6b19b875ed05dc5d91c4ab0a008ca5bb0402d453ea90c3`
- Vendor display QOS:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libdisplayqos.so`
  SHA-256 `79a3ce1cd64a12f945206e2e6ddcbf147e4816c600d31cf119871721cb672781`
- Vendor display debug:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libdisplaydebug.so`
  SHA-256 `68793342d4c8fe5d2dbf92b165cc9017a6ac047da9c30129fbc7d24c60357673`
- Vendor composer service:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/bin/hw/vendor.qti.hardware.display.composer-service`
  SHA-256 `62566b86e8cae4d4d0c59f18deb1eb1b19a3577a3d17c648311cc404efc4ed5c`
- Prior N-SILVER closures:
  `20260504T081351Z-n-silver-plane-sspp-static.md`,
  `20260504T083632Z-n-silver-private-props-static.md`,
  `20260504T090459Z-n-silver-cwb-teardown-static.md`,
  `20260504T100634Z-n-silver-syncwait-timeout-static.md`,
  `20260504T102855Z-n-silver-framework-brightness-telemetry-static.md`,
  and `20260504T112007Z-n-silver-commit-callback-residual-static.md`.

## Commands

Useful reducers:

```sh
nm -D -C libgralloccore.so |
  rg 'gralloc::(Allocator|BufferManager|GetDRMFormat|IsUBwc|GetBuffer|GetMeta|SetMeta|GetPlane|GetSize|GetAligned|Validate|Allocate|Map|Import|Free|Lock|Unlock|Flush|Reread|GetBpp|GetImplDefinedFormat|GetHandleFlags|ConfigUBWCP)|qtigralloc::(encode|decode)|android::gralloc4::encode'

strings -t x libdisplayqos.so |
  rg -i 'xml|hw_version|panel pixel clock|pipe|bandwidth|UBWC|clock|vendor.display.disable_bw_caching|/vendor/etc/display'

nm -D -C vendor.qti.hardware.display.composer-service |
  rg -i 'Composer|QtiComposer|QService|DisplayConfig|Aiqe|Demura|mapper|gralloc|Vsync|setActiveConfig|Layer|Color|Brightness|ABC'

rg -n -i --max-count 120 -g '*logcat*' \
  'qdgralloc|UBWCP enabled|GrallocAllocation|gralloc failed|vendor\.gralloc|vendor\.qti\.hardware\.display\.composer|displayqos|displaydebug|QOSImpl|QOSParser|setActiveConfig|OnVsync|executeSetLayerColor|Unable to set ABC Config|BadDisplay|composer-service' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro docs/d6-fleet/runs
```

## Static Findings

The vendor display-allocation surfaces do not name a lower RM69260 panel-start
payload:

| Surface | Static role |
| --- | --- |
| `libgralloccore.so` / `libgralloc.qti.so` | Buffer allocation, import, map/unmap, lock/unlock, flush/reread, metadata get/set, DRM fourcc/modifier encoding, UBWC/UBWCP checks, color/video/custom metadata encode/decode, and heap permission helpers. |
| `libdisplayqos.so` | QOS parser and bandwidth/clock formulas over pipe lists, panel pixel clock, topology, source/destination rectangles, compression, UBWC clock, AB/IB votes, and `/vendor/etc/display/DPU*.xml` parameters. |
| `libdisplaydebug.so` | Debug-handler storage and log-mask plumbing. |
| `vendor.qti.hardware.display.composer-service` | Binder registration for Android composer, QTI composer client, DisplayConfig, AIQE, demura file finder, QService, mapper/gralloc descriptor conversion, and GL layer-stitch/color helpers. |

The gralloc symbols are allocation and metadata surfaces. They can describe
formats, modifiers, UBWC stats, plane layouts, and buffer permissions, but they
do not select connector `62`, CRTC `164`, plane `86`, a DSI packet, panel
brightness, or a command-DMA frame latch.

`libdisplayqos.so` calculates bandwidth and clock needs from an already-known
pipe/display configuration. Its strings name DPU XML files such as
`DPU1010.xml`, `DPU1230.xml`, and `DPU1240.xml`, `panel pixel clock`,
`Pipe Bandwidth`, `UBWC core clock`, and `vendor.display.disable_bw_caching`.
Those are useful resource-model inputs, but the earlier plane/SSPP closure
already bounds broad QOS/BW/core/UBWC clock probes absent a generated tuple.

The composer service is a binder front end above SDM/HWC. Its visible strings
include `OnVsync`, `setActiveConfig`, `executeSetLayerColor`,
`Unable to set ABC Config`, and `BadDisplay`, plus binder descriptors for
composer, DisplayConfig, AIQE, and demura. The AIQE, DisplayConfig, demura,
vsync, and layer/color families are already bounded by selected-DT, framework
DisplayConfig/backlight, demura service/plugin, event-registration, and color
closures unless a concrete generated payload appears.

## Retained Evidence Search

Retained log searches found common stock boot/service and mapper/gralloc noise,
not a selected-RM display-start payload:

- repeated init lines for `vendor.qti.hardware.display.composer`;
- `servicemanager` lines reporting `mapper/qti` in the device VINTF manifest;
- `qdgralloc: Fetching IMapper5 from QtiMapper5`;
- repeated `qdgralloc: GetSnapFormat: No map for gralloc format 60 to snap format`
  / `GetSnapDescriptor` warnings in unrelated post-Android logs.

Those messages do not name connector `62`, CRTC `164`, plane `86`,
RM69260-selected DSI commands, panel brightness, command-DMA frame accounting,
or visible text. Broad greps for `mapper` were intentionally ignored because
they mostly matched Android device-mapper storage logs.

## Decision

Close gralloc/mapper allocation, vendor display QOS parser/math, display-debug
log-mask plumbing, and composer-service binder/front-end names as immediate
Silver display probes.

This does not close a future named payload that comes out of those layers. It
closes source-free guesses such as "try gralloc/UBWC metadata", "try QOS",
"try displaydebug", or "try composer-service/vsync/active-config" without a
specific generated value. Existing Silver and Clear evidence already accepted
and latched the first-frame 120 KMS tuple with full-screen AB24/XR24 buffers,
RM engines, Cesta votes, DSI kickoff/wait, CRTC frame-event work, and generic
vblank delivery. The missing proof remains lower: sustained FPS/frame count,
`num_bl_frames`, command-DMA frame fields, panel brightness, or visible text.

Reopen this family only if future stock evidence names a concrete generated
buffer/metadata/QOS/composer payload tied to lower proof. Examples that would
qualify: a specific DRM fourcc/modifier mismatch, UBWC stats or plane-layout
metadata that stock applies to the physical framebuffer path, a QOS vote tuple
that changes selected-RM command-DMA progress, or a composer-client call that
generates a selected-RM property/DCS payload rather than service registration
or framework vsync.

## Next

N-SILVER stays source-only while the operator is unavailable. Do not build a
phone run from gralloc, QOS, displaydebug, or composer-service names alone. If
Silver transport freshness becomes necessary, do only a serial-pinned passive
inventory after the board claim and handoff.
