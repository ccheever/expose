# 20260504T014904Z N-SILVER AIQE Runtime-Name Static Correction

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

Follow-up, 2026-05-04T01:56:26Z: the merged-DT/source proof requested by
this note is recorded in
`docs/d6-fleet/runs/20260504T015626Z-n-silver-aiqe-selected-dt-static.md`.
That pass closes AI-scaler for the selected stock `dtb_idx=2` / `dtbo_idx=49`
boot path unless a live `/proc/device-tree` capture contradicts the static
parse.

## Purpose

Re-check the earlier AI-scaler guard. The prior note treated the kernel's lack
of a literal `SDE_DSPP_AIQE_AI_SCALER_V1` string as a hard property-name
mismatch against stock user space. This pass asks whether stock kernel code can
construct the versioned property name at runtime.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used only stock boot-chain/module artifacts and retained
Clear evidence.

## Inputs

- Stock user-space DRM library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdedrm.so`
- `libsdedrm.so` SHA-256:
  `54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`
- Stock SDM core library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdmcore.so`
- `libsdmcore.so` SHA-256:
  `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- Stock DAL library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdmdal.so`
- `libsdmdal.so` SHA-256:
  `52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3`
- Stock DRM module:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`
- `msm_drm.ko` SHA-256:
  `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Stock DTBO readback:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_dtbo_a_dtbo.img`
- DTBO SHA-256:
  `3dd46f9a9b85f84d00ed224f69552ac91115cb1f224241e5dd361d7a2d346ce2`
- Retained Clear AIQE inventory attempt:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T013621Z-post-d6-clear-drm-rm69260-aiqe-inventory-longctl-acm-153-nowrap/`

## Findings

Stock user space still maps AI-scaler to the versioned name:

- `libsdedrm.so` has `SDE_DSPP_AIQE_AI_SCALER_V1`.
- `DRMPropertyManager::GetPropertyEnum()` maps that string to enum `0xb6`.
- `DRMPanelFeatureMgr::Init()` maps panel feature `15` to enum `0xb6` and
  value size `0x7b0` / `1968`.
- `libsdmdal.so` uses DAL feature id `14` for `kPanelFeatureAIScalerCfg` and
  the same `0x7b0` payload shape before calling `SetPanelFeature()`.

The stock kernel string table still has only:

- `SDE_DSPP_AIQE_AI_SCALER_V`
- `%s%d`
- `qcom,sde-aiqe-has-feature-aiscaler`
- `qcom,sde-dspp-aiqe-aiscaler-off`
- `qcom,sde-dspp-aiqe-aiscaler-version`
- `qcom,sde-dspp-aiqe-aiscaler-size`

That string surface is not a mismatch by itself. `_dspp_ai_scaler_install_property()`
loads the parsed AI-scaler version, shifts it right by 16, and calls
`snprintf(name, 256, "%s%d", "SDE_DSPP_AIQE_AI_SCALER_V", version)`. It only
continues for version `1`; with that version, the generated property name is
`SDE_DSPP_AIQE_AI_SCALER_V1`. The same function then installs a CRTC blob
property with op/id `0x2f` and max size `0x7b0`.

`_sde_ai_scaler_parse_dt()` reads the AI-scaler DT catalog fields, sets the
AI-scaler feature bit/count when the feature is present, and records the parsed
size/version/off values used by the installer. A read-only parse of the raw
DTBO table found multiple MDP overlay entries carrying:

- `qcom,sde-aiqe-has-feature-aiscaler` as a boolean.
- `qcom,sde-dspp-aiqe-aiscaler-version = <0x10000>`.
- `qcom,sde-dspp-aiqe-aiscaler-size = <0x7d0>`.
- `qcom,sde-dspp-aiqe-aiscaler-off = <0x30000 0xffffffff>`.

The selected panel overlay entry `49` still does not by itself prove the live
merged MDP catalog. The AIQE entries are MDP catalog fragments, not the selected
RM69260 panel node, and this pass did not capture `/proc/device-tree` from a
running stock Android boot.

Clear run `153` also does not supply a negative live answer. The recovered
metadata shows `wait_card0` waited `60000` ms and still had `exists=0`; the
panel-feature report failed at `open("/dev/dri/card0")` with `errno=2` and only
wrote a 123-byte report header. Its `AIQE hits=0` line is therefore just a grep
over an empty failed report, not proof that the live driver lacks AIQE.

## Interpretation

The previous hard guard was wrong: the kernel can create the exact
`SDE_DSPP_AIQE_AI_SCALER_V1` property name dynamically when the parsed DT
version is `1`. The source-backed path now lines up as:

- DAL id `14` / panel feature `15`.
- User-space property enum `0xb6`.
- Runtime kernel property name `SDE_DSPP_AIQE_AI_SCALER_V1`.
- Blob payload size `0x7b0` on the user-space and install-property side.

The remaining blocker is evidence, not spelling. We still lack a current live
inventory proving that the merged stock DT for the booted unit enables this MDP
catalog and that DRM exposes the CRTC blob property with a recoverable
stock-shaped value.

## Next Action

Do not build a speculative AI-scaler write candidate yet. The next unattended
step is either a merged-DT/source proof that ties the AIQE MDP catalog to the
selected boot path, or a passive inventory run that waits for `/dev/dri/card0`
and retains the live AIQE property/blob report. Only after that should Silver
or Clear spend transport on an AI-scaler display-start probe.
