# 20260504T015926Z N-CLEAR AIQE RM-Closure Report Analysis

Lane: `N-CLEAR`
Attention: unattended
Status: static/report analysis complete
Classification: no phone command; no D6 proof

## Purpose

Analyze the recovered run `154` `panel-feature-drm` report before spending
another Clear or Silver transport window on an AIQE display-write candidate.

## Inputs

- Run note: `docs/d6-fleet/runs/20260504T014134Z-n-clear-aiqe-inventory-rmclosure-run-154.md`
- Recovered report:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T014938Z-post-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154-nowrap/metadata-aconfig/expose-clear-d3-aiqe-inventory-panel-feature-drm.txt`
- AIQE grep result:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T014938Z-post-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154-nowrap/metadata-aconfig/expose-clear-d3-aiqe-inventory-panel-feature-aiqe.txt`

## Findings

Run `154` produced a valid live DRM inventory:

```text
result=ok step=done card=/dev/dri/card0 waited=0 connector=62 connector_props=30 crtc=164 crtc_props=60 report_ready=1 report_bytes=51123 report_truncated=0
```

The recovered AIQE grep was a real negative over the full report, not the
run-153 open-failure header:

```text
hits=0 needle=AIQE scanned=51328 lines=405
```

The report contains no `SDE_DSPP_AIQE_AI_SCALER_V1` and no property name with
`AIQE`. The only `scaler` token is `dest_scaler`, which is a non-target CRTC
property in this report and not the stock AI-scaler blob path.

Live target/write-relevant properties include the already-exercised connector
knobs (`avr_step_state`, `bpp_mode`, `bl_scale`, `LP`, `brightness`,
`topology_control`) and the already-exercised CRTC knobs (`idle_pc_state`,
`dim_layer_v1`). The report also exposes many DSPP/panel-feature surfaces:

```text
SDE_DSPP_IGC_V5
SDE_DSPP_PCC_V6
SDE_DSPP_GC_V2
SDE_DSPP_PA_HSIC_V1
SDE_DSPP_PA_MEMCOL_*_V1
SDE_DSPP_PA_SIXZONE_V2
SDE_DSPP_GAMUT_V4
SDE_DSPP_PA_DITHER_V1
SDE_DSPP_HIST_CTRL_V1
SDE_DSPP_LTM_*_V1/V2
SDE_SPR_UDC_CFG_V2
SDE_SPR_INIT_CFG_V2
SDE_DEMURA_INIT_CFG_V3
SDE_DEMURA_BACKLIGHT_V1
SDE_DEMURA_BOOT_PLANE_V1
SDE_DEMURA_CFG0_PARAM2
SDE_DSPP_RC_MASK_V1
```

Blob state was mostly empty. Present blobs were:

```text
hdr_properties: len=44 data=01000000133d000042400000d0840000803e0000c2330000c48600004c1d0000b80b00000024f40001000000
DEMURA_PANEL_ID: len=8 data=0122e70000000471
dspp_caps: len=1 data=00
```

The inventory explicitly reported missing zero blobs for:

```text
dimming_bl_lut
SDE_PP_DITHER_V2
SDE_SPR_UDC_CFG_V2
SDE_SPR_INIT_CFG_V2
SDE_DEMURA_INIT_CFG_V3
SDE_DEMURA_CFG0_PARAM2
SDE_DSPP_RC_MASK_V1
```

## Interpretation

The AI-scaler branch is source-backed but not live on Clear in the recovered
run-154 DRM surface. Do not build a speculative
`SDE_DSPP_AIQE_AI_SCALER_V1` write candidate from the static path alone.

The useful next unattended work is not another Clear inventory run. It is
source or merged-device-tree analysis explaining why the stock AIQE catalog
fragments did not become a live CRTC blob property, or identifying a different
stock SDM/DAL side effect that maps to one of the live DSPP/panel-feature
properties above with a known safe payload shape.

## Result

No D6 gates advanced. This analysis closes the immediate "inventory whether
AIQE is live on Clear" step and keeps future phone work blocked until a named
live property/blob candidate is justified.
