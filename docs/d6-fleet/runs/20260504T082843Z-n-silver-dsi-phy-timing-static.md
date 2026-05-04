# 20260504T082843Z N-SILVER DSI PHY/Lane/Timing Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement; no phone run

## Purpose

Classify whether a broad DSI PHY timing, lane-map, PLL, clock-gating, or host
timing probe should be the next Silver display run.

## Inputs

- Retained live selected-panel DT inventory:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T131245Z-d6-clear-drm-panel-dt-props-hid-033/logcat-last-filtered.txt`
  SHA-256 `a49d292470ba35808d464da7a666219426487eb35955cd6e59f130422e592b3a`
- Selected stock DTBO entry 49:
  `/Users/ccheever/expose-build/tmp/n-silver-dtbo-rm69260-local-20260504/entry-049.dtb`
  SHA-256 `7d2757c94259210d877d02ff22a0cbc6905d6e9dd61b766be5dd0223562340f2`
- Stock `msm_drm.ko`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`
  SHA-256 `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Prior RM69260 debugfs evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T212335Z-d6-clear-drm-rm69260-sgm-sde-debugfs-hid-061b/logcat-last-filtered.txt`
  SHA-256 `11716e8a0505c2e1c858df9c2cb33608a1a572bc961580298f8b89c52eeb7fce`

No phone command was run. N-SILVER remains source-only and has no current
board-approved phone run.

## Static Findings

The retained live selected-panel inventory lists the RM node as `fw_rm` with
57 observed properties. It includes the expected DSI control and video-mode
surfaces: `qcom,dsi-ctrl-num`, `qcom,dsi-phy-num`,
`qcom,dsi-select-clocks`, BLLP power-mode flags, `qcom,mdss-dsi-bpp`,
`qcom,mdss-dsi-display-timings`, DMA/MDP trigger names, four lane state
properties, `qcom,mdss-dsi-lane-map`, dynamic-FPS properties, and panel
status-read properties. Its timing subtree has `timing@0` and normal
horizontal timing/DSC/LHBM data.

The selected RM values are ordinary for the already-proven first-frame tuple:
panel name `rm69260 amoled vid mode dsi boe panel with DSC`, panel type
`dsi_video_mode`, traffic mode `non_burst_sync_event`, backlight type
`bl_ctrl_dcs`, bpp `0x18` (24), lane map `lane_map_0123`, and timing width
`0x04ec` (1260). The retained selected inventory does not list a replayable
custom PHY timing payload such as `qcom,mdss-dsi-panel-phy-timings`,
`qcom,mdss-dsi-t-clk-pre`, `qcom,mdss-dsi-t-clk-post`,
`qcom,mdss-dsi-force-clock-lane-hs`, a logical-to-physical lane map, a
`lane-map-v2`, a PN-swap lane map, trusted-VM PLL, or PHY PLL bypass setting.

The selected DTBO entry agrees with that shape. Its strings name
`/fragment@92/__overlay__/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`,
`lane_map_0123`, `pll_byte_clk0`, `pll_dsi_clk0`, `trigger_sw`, `timing@0`,
and the expected `dsi_hs_mode` / `dsi_lp_mode` command states. The same DTBO
binary also contains generic string-table names for `qcom,mdss-dsi-t-clk-pre`,
`qcom,mdss-dsi-t-clk-post`, and `qcom,mdss-dsi-panel-phy-timings`, but those
names were not present in the retained live selected-RM property inventory.
String-table presence alone is not a selected-RM payload.

Stock `msm_drm.ko` has the generic kernel machinery for this family:
`dsi_phy_update_phy_timings`, `dsi_phy_set_timing_params`,
`dsi_phy_parse_dt_per_lane_cfgs`, the hardware cache/commit timing helpers,
`dsi_ctrl_hw_cmn_set_timing_db`, `dsi_ctrl_hw_cmn_set_video_timing`,
`dsi_ctrl_hw_22_setup_lane_map`, `dsi_ctrl_hw_22_config_clk_gating`,
`dsi_ctrl_timing_setup`, `dsi_ctrl_setup`, `dsi_ctrl_host_timing_update`,
`dsi_display_phy_configure`, `dsi_display_set_clk_state`,
`dsi_panel_get_phy_props`, and the pixel/byte clock setters. It also contains
diagnostic/error strings for failures such as failed panel PHY parse/cache,
failed lane config parse, no enabled data lanes, invalid lane map fallback,
PLL-before-PHY warnings, continuous-clock clock-gating suppression, and the
debug clock line `BYTE_CLK = %u, PIXEL_CLK = %u, ESC_CLK = %u`.

The retained RM69260 first-frame evidence already shows this machinery gets
past the broad setup phase. After the RM atomic commit, DSI debugfs reported
`CTRL_ENGINE = ON`, `VIDEO_ENGINE = ON`, `COMMAND_ENGINE = OFF`, and clock
state `BYTE_CLK = 170035200`, `PIXEL_CLK = 226713600`, `ESC_CLK = 19200000`.
Command-DMA trigger/success lines moved, while the command-DMA frame fields
remained `0000`. Earlier Silver and matching Clear runs still ended with
dark display signals such as `num_bl_frames=0` and `actual_brightness=0`, but
those negatives are downstream of the stock lane/timing/clock setup being
accepted, not proof that a broad setup parser was skipped.

## Decision

Close broad N-SILVER run ideas based only on DSI PHY timing, lane-map, PLL,
clock-gating, continuous-clock, or host timing/parser names.

This does not close a future named stock side effect in the DSI setup path. It
closes only unqualified probes. Reopen this family if a later live capture or
source decode names a concrete selected-RM value/payload or failure signature:
for example `failed to parse panel phy timings`, `failed to cache phy
timings`, `failed to parse lane cfgs`, `No data lanes are enabled`, `invalid
lane map`, `PLL lock` or clock-rate failures, a selected-RM
`panel-phy-timings` blob, explicit `t-clk-pre/post` values, a non-default lane
swap, or a PLL/clock-gating setting not covered by retained first-frame
debugfs.

## Next

N-SILVER remains source-only. Do not build a Silver phone run from generic DSI
PHY/lane/timing/PLL/clock-gating parser names, debugfs curiosity, or property
names absent from the retained selected-RM inventory.
