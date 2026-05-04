# 20260504T200100Z N-SILVER Display Extract Inventory Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static inventory review
Classification: display blocker refinement; no phone run

## Purpose

Check the Nothing vendor display extract for remaining runtime files whose
names could otherwise reopen Silver work by implication. This pass used only
local files and retained documentation. It did not claim board resources, run
`adb`, run `fastboot`, touch Silver, reboot a phone, or use `say`.

## Inputs

- Extract root:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z`
- SHA manifest:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/sha256.txt`
- File inventory:

```text
analysis-debugdata/libsdedrm-get-property-enum.disasm.txt
analysis-debugdata/libsdedrm-panel-feature.disasm.txt
analysis-debugdata/libsdedrm.so.debugelf
analysis-debugdata/libsdedrm.so.debugelf.nm.txt
analysis-debugdata/libsdedrm.so.gnu_debugdata.xz
analysis-debugdata/libsdmclient.so.debugelf
analysis-debugdata/libsdmclient.so.debugelf.nm.txt
analysis-debugdata/libsdmclient.so.gnu_debugdata.xz
analysis-debugdata/libsdmcore.so.debugelf
analysis-debugdata/libsdmcore.so.debugelf.nm.txt
analysis-debugdata/libsdmcore.so.gnu_debugdata.xz
analysis-debugdata/libsdmdal-hwdrm.disasm.txt
analysis-debugdata/libsdmdal.so.debugelf
analysis-debugdata/libsdmdal.so.debugelf.nm.txt
analysis-debugdata/libsdmdal.so.gnu_debugdata.xz
bin/hw/vendor.qti.hardware.display.allocator-service
bin/hw/vendor.qti.hardware.display.color-service
bin/hw/vendor.qti.hardware.display.composer-service
lib64/hw/android.hardware.graphics.mapper@4.0-impl-qti-display.so
lib64/hw/gralloc.default.so
lib64/hw/mapper.qti.so
lib64/libdisplayconfig.qti.so
lib64/libdisplaydebug.so
lib64/libdisplayqos.so
lib64/libdrmutils.so
lib64/libgralloc.qti.so
lib64/libgralloccore.so
lib64/libgrallocutils.so
lib64/libmapperutils.so
lib64/libsdedrm.so
lib64/libsdmclient.so
lib64/libsdmcore.so
lib64/libsdmdal.so
lib64/libsdmextension.so
lib64/libsdmutils.so
lib64/vendor.qti.hardware.display.composer3-V1-ndk.so
lib64/vendor.qti.hardware.display.composer3-V2-ndk.so
lib64/vendor.qti.hardware.display.composer3-V3-ndk.so
lib64/vendor.qti.hardware.display.config-V12-ndk.so
sha256.txt
```

## Inventory Map

| File family | Classification | Evidence |
| --- | --- | --- |
| `bin/hw/vendor.qti.hardware.display.allocator-service`, `lib64/libgrallocutils.so`, `lib64/libmapperutils.so`, `lib64/hw/mapper.qti.so`, `lib64/hw/gralloc.default.so`, `lib64/hw/android.hardware.graphics.mapper@4.0-impl-qti-display.so` | Allocator/mapper exact names. Static checks show AIDL allocator service registration, `BufferManager::AllocateBuffer()`, `ReleaseBuffer()`, `SetGrallocDebugProperties()`, SnapAlloc descriptor conversion, metadata get/set, and mapper service fetch/loading. This is allocation and metadata plumbing, not a selected-RM display-start payload. | Bounded by `20260504T112424Z-n-silver-gralloc-qos-composer-static.md`; exact-name check from this pass. |
| `lib64/libgralloccore.so`, `lib64/libgralloc.qti.so`, `lib64/libdisplayqos.so`, `lib64/libdisplaydebug.so`, `bin/hw/vendor.qti.hardware.display.composer-service` | Gralloc core/wrapper, display QOS parser/math, displaydebug log-mask storage, and composer-service binder/front-end setup. | `docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md` |
| `bin/hw/vendor.qti.hardware.display.color-service` plus color-facing `lib64/libsdmclient.so` / `lib64/libsdmcore.so` entries | QDCM/color service, render-intent, SPR-mode, socket-service, and DisplayColor/Postproc client surfaces. | `docs/d6-fleet/runs/20260504T113217Z-n-silver-display-color-service-static.md` |
| `lib64/libdisplayconfig.qti.so`, `lib64/libsdmutils.so`, `lib64/libdrmutils.so` | DisplayConfig HIDL client/device marshal wrappers, SDM utility helpers, DRM utility helpers, debug-property, fence/helper, and DSI-clock wrapper names. | `docs/d6-fleet/runs/20260504T114051Z-n-silver-displayconfig-utils-static.md` |
| `lib64/vendor.qti.hardware.display.composer3-V1/V2/V3-ndk.so`, `lib64/vendor.qti.hardware.display.config-V12-ndk.so` | Generated AIDL/NDK proxy, stub, and parcelable libraries for QTI Composer3 commands and DisplayConfig V12 methods. | `docs/d6-fleet/runs/20260504T195457Z-n-silver-composer3-config-aidl-static.md` |
| `lib64/libsdmcore.so`, `lib64/libsdmclient.so`, `lib64/libsdmdal.so`, `lib64/libsdedrm.so`, `lib64/libsdmextension.so` | The main SDM, DAL, DRM, client, and extension libraries are already split across the specific Silver closures for display state/mode/power, DPPS, demura/brightness, AIQE, jitter/dynamic-clock, DSPP/LTM/color, QDCM assets, plane/SSPP, CWB, sync-wait, panel boot params, event-proxy analytics, secure/TVM/VM-file, CAC/STC/noise, and commit/callback residuals. | See the N-SILVER evidence table; no broad library-name probe remains without a concrete generated payload. |
| `analysis-debugdata/*` | Debug ELF, symbol, and disassembly helper material for the runtime libraries above. | Not a separate runtime surface; already used by the SDM/DAL/DRM closures. |
| `sha256.txt` | Extract integrity manifest. | Evidence bookkeeping only. |

## Decision

Close the vendor display extract as an unclassified file-name source for
N-SILVER. The extract still contains useful source evidence, but every runtime
file is now mapped to an existing closure or this exact-name inventory pass.

This does not mean every possible stock-generated payload has been found. It
means a new Silver phone run should not be proposed from a library or service
filename alone. Reopen only when source or retained logs name a concrete
implementation payload tied to lower proof: connector `62`, CRTC `164`, plane
`86`, selected RM69260 DSI commands, panel brightness, command-DMA line/frame
progress, sustained lower-level FPS/`num_bl_frames`, or visible text.

## Next

N-SILVER remains blocked/source-only with no current display run queued. Future
source review should look for concrete payload generation or a lower failure
signature, not additional broad vendor-display library sweeps.
