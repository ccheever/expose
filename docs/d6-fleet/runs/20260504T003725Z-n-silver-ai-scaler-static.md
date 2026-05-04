# N-SILVER Static AI-Scaler Panel-Feature Guard

Date: 2026-05-04T00:37:25Z
Lane: N-SILVER
Scope: source/static only; no phone commands

Correction, 2026-05-04T01:49:04Z: this string-only guard is superseded by
`docs/d6-fleet/runs/20260504T014904Z-n-silver-aiqe-runtime-name-static.md`.
The kernel does not need a literal `SDE_DSPP_AIQE_AI_SCALER_V1` string: it
formats the base `SDE_DSPP_AIQE_AI_SCALER_V` with the parsed AI-scaler DT
version. AI-scaler remains unbuildable for Silver because the live merged-DT
and CRTC blob property/blob surface are unproven, not because of a hard
property-name mismatch.

## Inputs

- Stock user-space DRM library: `/home/ccheever/expose-build/tmp/display-debugdata/libsdedrm.so`
- `libsdedrm.so` SHA-256: `54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`
- Stock SDM core library: `/home/ccheever/expose-build/tmp/display-debugdata/libsdmcore.so`
- `libsdmcore.so` SHA-256: `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- Stock kernel DRM module: `/home/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/selected-extract/vendor_dlkm/lib/modules/msm_drm.ko`
- `msm_drm.ko` SHA-256: `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Retained live Clear panel-feature inventory: `20260430T090608Z-d6-clear-drm-rm69260-panel-feature-inventory-hid-106-orchestrator`, `20260430T090611Z-d6-clear-drm-rm69260-panel-feature-inventory-hid-106`, and `20260430T090758Z-d6-clear-drm-rm69260-panel-feature-inventory-hid-106`

## Findings

The prior stock SDM decode made AI-scaler look like the next named panel-feature branch: `HWPeripheralDRM::PowerOn` conditionally calls `SetPanelFeature(id=14, size=1968)` for `kPanelFeatureAIScalerCfg`; the DAL feature map converts id `14` to DRM panel-feature index `15`; and `DRMPanelFeatureMgr::Init()` maps feature `15` to value type `2`, the DRM blob path.

The static string surface adds a new guard. The stock user-space DRM library contains the versioned property name:

- `libsdedrm.so` offset `48016`: `SDE_DSPP_AIQE_AI_SCALER_V1`

The stock kernel DRM module exposes only the unversioned string:

- `msm_drm.ko` offset `2174970`: `SDE_DSPP_AIQE_AI_SCALER_V`
- exact `SDE_DSPP_AIQE_AI_SCALER_V1` occurrences in `msm_drm.ko`: none

Retained Clear inventory `106` did not show any AIQE property lines. That absence is useful but not final, because the retained run predates later broader AIQE/private-property reporting and did not prove whether the live driver exports an alias, an unversioned property, or no AI-scaler property on connector `62` / CRTC `164`.

Current HEAD inventory helpers recognize `SDE_DSPP_AIQE_AI_SCALER_V1` as an exact panel-feature blob name, while the broader target scan also matches property names containing `aiqe`. A future current inventory should therefore at least report any unversioned AIQE property metadata, but blob capture or writes still need an explicit live name/value/blob proof before a display-start attempt.

## Conclusion

Do not build a Silver AI-scaler display probe from the static `SetPanelFeature(id=14, size=1968)` clue alone. The reason is narrower than this note originally claimed: later static decode shows the kernel dynamically formats the versioned property name and can match user space when the parsed DT version is `1`.

The next valid step is source/static or a passive current inventory that confirms the live merged-DT AIQE enablement, CRTC property, and blob surface. Until that exists, AI-scaler is not safer or more justified than the already closed generic panel-feature/reset/scalar variants.
