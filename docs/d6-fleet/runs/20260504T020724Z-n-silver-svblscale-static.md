# 20260504T020724Z N-SILVER SV BL Scale Static Correction

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Correct the retained source mapping for `HWPeripheralDRM::SetBLScale(unsigned int)` and classify the staged Silver `151` artifact.

## Inputs

- `libsdmdal.so`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdmdal.so`, SHA-256 `52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3`
- `libsdedrm.so`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdedrm.so`, SHA-256 `54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`
- `msm_drm.ko`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`, SHA-256 `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Prior live inventory: connector `62` exposes `bl_scale=1024` and `sv_bl_scale=65535`.
- Staged artifact: `bootimg-d6-silver-drm-rm69260-mode120-svblscale-acm-151`, build-only, boot SHA-256 `9fa128c2dd3de3759761a49e232c4385b63e683101d7bd8e5f9fe2fee143d4e8`.

## Findings

- `sdm::HWPeripheralDRM::SetBLScale(unsigned int)` calls `DRMAtomicReq::Perform()` with op `0x4b`, display id, DPPS feature id `0xb`, and the scale value.
- `DRMAtomicReq` op `0x4b` dispatches to `DRMDppsManagerImp::CacheDppsFeature`.
- `DRMDppsManagerImp::Init` maps DPPS feature `0xb` to DRM property enum `0x72` and the direct atomic property path.
- `DRMPropertyManager::GetPropertyEnum` maps enum `0x72` to connector property `sv_bl_scale`; enum `0x73` maps to the sibling connector property `bl_scale`.
- The stock kernel exposes and logs both `sv_bl_scale` and `bl_scale`, including combined backlight lines that distinguish `bl_scale` from `bl_scale_sv`.

## Interpretation

The earlier BL-scale closure overreached. Clear run `147` remains valid evidence that a manual connector `bl_scale=1024` write is accepted but insufficient, but it does not close stock `HWPeripheralDRM::SetBLScale()`.

Silver artifact `151` writes connector `sv_bl_scale=65535`, which is now the source-backed stock `SetBLScale()` side effect. It is still build-only and unrun. Because the value matches the recovered live/current property value, confidence is modest; it is nevertheless a better staged Silver candidate than another `bl_scale`-only run.

## Next Action

Do not build or run another `bl_scale`-only variant from the old misdecode. If Silver transport is recovered and the board approves a one-variable display probe, write a capsule for `151` that names `sv_bl_scale=65535`, the proof/disproof signals, stop conditions, and the restore route.
