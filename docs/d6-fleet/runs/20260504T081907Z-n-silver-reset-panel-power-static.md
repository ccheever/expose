# 20260504T081907Z N-SILVER Reset/Panel-Power Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement; no phone run

## Purpose

Classify whether a broad panel-reset, DSI pinctrl, TE-gpio, or panel-supply
probe should be the next Silver display run.

## Inputs

- Selected stock DTBO entry 49:
  `/Users/ccheever/expose-build/tmp/n-silver-dtbo-rm69260-local-20260504/entry-049.dtb`
  SHA-256 `7d2757c94259210d877d02ff22a0cbc6905d6e9dd61b766be5dd0223562340f2`
- Stock `msm_drm.ko`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`
  SHA-256 `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Retained live DT/property inventories:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T131245Z-d6-clear-drm-panel-dt-props-hid-033/logcat-last-filtered.txt`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T130903Z-d6-clear-drm-panel-selector-link-inventory-hid-033/logcat-last-filtered.txt`
- Prior SGM-held RM69260 evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T212335Z-d6-clear-drm-rm69260-sgm-sde-debugfs-hid-061b/logcat-last-filtered.txt`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T213841Z-d6-clear-drm-rm69260-sgm-sde-debugfs-full-hid-062/logcat-last-filtered.txt`

No phone command was run. N-SILVER still has no current board-approved phone
run, and shared build-machine resources are being used by other lanes.

## Static Findings

The retained live RM panel DT inventory lists the selected RM node as
`fw_rm` with 57 properties. It includes the expected RM video-mode panel
surface, brightness, DFPS, Cesta, lane, status-read, and timing properties,
but it does not list `qcom,mdss-dsi-reset-sequence`. The same inventory's
non-selected VTD node (`fw_vtd`) does list `qcom,mdss-dsi-reset-sequence` and
secondary-panel properties. That makes the reset-sequence distinction selected
path versus neighboring panel family, not a missing capture artifact.

The selected DTBO strings agree with the live inventory split. Entry 49 names
`qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe` and the panel name
`rm69260 amoled vid mode dsi boe panel with DSC`; later phandle strings show
the RM node has `qcom,platform-reset-gpio`, while neighboring VTD nodes carry
both `qcom,platform-reset-gpio` and `qcom,platform-sec-reset-gpio`. The DTBO
also includes `sde_dsi_active`, `sde_dsi_suspend`, `sde_te_active`, and
`sde_te_suspend` pinctrl states around the DSI display fragments.

The live DSI platform-device inventory confirms those display-level resources
are wired under stage0: `qcom,dsi-display-primary` is bound to
`msm-dsi-display`, has `pinctrl-0`, `pinctrl-1`, `pinctrl-names`,
`qcom,platform-te-gpio`, `vci-supply`, and `vddio-supply`, plus a regulator
supplier link. The secondary display node has the same DSI binding shape plus
`vdd-supply`.

The selected DTBO supply strings route the FroggerPro AMOLED supply set through
`dsi_panel_pwr_supply_amoled_froggerpro`, with entries for `vddio`, `dvdd_en`,
and `vci`. Prior retained SGM-held RM69260 runs already exercised this general
power surface: stage0 bound the DSI platform devices, bound AW/SGM, held the
stock-observed SGM rails `SGM_L1M`, `SGM_L2M`, `SGM_L3M`, `SGM_L4M`, and
`SGM_L7M` open, observed `i-display-primary-dvdd_en` become open/use `1` in
the regulator summary, then accepted the same connector `62` / CRTC `164` /
plane `86` RM commit. The display still had `num_bl_frames=0`.

Stock `msm_drm.ko` contains the generic DSI reset, pinctrl, LP11, and supply
parsers (`qcom,mdss-dsi-reset-sequence`, `qcom,platform-reset-gpio`,
`qcom,mdss-dsi-lp11-init`, `qcom,panel-supply-entries`, `dsi_panel_power_on`,
and pinctrl lookup/select helpers), but the selected RM path does not provide a
concrete reset-sequence payload analogous to the VTD family. Property-name
existence in the shared kernel is therefore not a source-backed Silver probe.

## Decision

Close broad N-SILVER run ideas based only on panel reset, DSI pinctrl,
TE-gpio, display-level supply, `dvdd_en`, or generic `dsi_panel_power_on()`
existence.

This does not close a future named stock side effect in the reset/power path.
It closes only unqualified probes. Reopen this family if a later trace or
source decode names a concrete selected-RM payload or ordering delta that
current stage0 omits: for example a specific reset GPIO pulse sequence, LP11
init value, pinctrl state transition with proof of absence, missing
`dsi_panel_power_on()` regulator ordering, or a selected-RM supply value not
covered by the prior SGM/dvdd evidence.

## Next

N-SILVER remains source-only. Do not build a Silver phone run from VTD
reset-sequence properties, generic DSI reset/pinctrl/supply parser names, or
the already-present DSI platform supply/TE/pinctrl inventory.
