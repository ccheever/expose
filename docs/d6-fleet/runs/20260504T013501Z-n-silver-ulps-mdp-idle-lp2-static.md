# 20260504T013501Z N-SILVER ULPS/MDP-Idle/LP2 Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Decide whether the stock ULPS, command-mode MDP-idle, PHY-idle, or LP2 load
surfaces name a fresh Silver display-start payload.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used only stock boot-chain/module artifacts and retained
documentation.

## Inputs

- Stock boot-chain DTBO readback:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_dtbo_a_dtbo.img`
- DTBO SHA-256:
  `3dd46f9a9b85f84d00ed224f69552ac91115cb1f224241e5dd361d7a2d346ce2`
- Extracted Android DT table entry `49`:
  `/Users/ccheever/expose-build/tmp/n-silver-dtbo-rm69260-local-20260504/entry-049.dtb`
- Extracted entry SHA-256:
  `7d2757c94259210d877d02ff22a0cbc6905d6e9dd61b766be5dd0223562340f2`
- Stock module:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`
- Stock module SHA-256:
  `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`

The local DTBO readback is the fresh Pink boot-chain capture recorded in LLP
0114; LLP 0109 records that the relevant stock boot-chain images are
hash-identical across healthy Silver and Pink. This pass uses it because the
older `/home/.../image-boot/dtbo.img` extraction is not present on this Mac.

## Selected RM Node

The selected RM69260 node in local entry `49` is:

`/fragment@92/__overlay__/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`

It is the same stock RM69260 video surface already used by the Silver lane:

- `qcom,mdss-dsi-panel-name =
  "rm69260 amoled vid mode dsi boe panel with DSC"`
- `qcom,mdss-dsi-panel-type = "dsi_video_mode"`
- `qcom,mdss-dsi-mdp-trigger = "none"`
- `qcom,mdss-dsi-dma-trigger = "trigger_sw"`
- `qcom,mdss-dsi-bllp-power-mode`
- `qcom,mdss-dsi-bllp-eof-power-mode`

It does not contain:

- `qcom,ulps-enabled`
- `qcom,suspend-ulps-enabled`
- `qcom,mdss-dsi-mdp-idle-ctrl-en`
- `qcom,mdss-dsi-mdp-idle-ctrl-len`
- `qcom,supply-lp2-load`
- `qcom,mdss-dsi-lp2-command`
- `qcom,mdss-dsi-lp2-command-state`
- `qcom,panel-allow-phy-poweroff`

The absence is meaningful: neighboring simulator and VTD command-mode panel
nodes in the same selected entry do carry `qcom,ulps-enabled`, while the active
RM69260 video node does not.

## Kernel Decode

`dsi_panel_parse_misc_features()` parses `qcom,ulps-enabled` into panel offset
`+0x7b1` and `qcom,suspend-ulps-enabled` into panel offset `+0x7b2`.
`dsi_display_set_ulps()` checks those feature bits before entering the
controller/PHY ULPS sequence. If the panel lacks both feature bits, it logs
`ULPS feature is not enabled` and returns without calling the lane-state
transition sequence.

The concrete ULPS transition sequence is also low-power plumbing, not a
display-start primitive:

- `dsi_phy_set_ulps()` requests/exits lane ULPS at the PHY.
- `dsi_ctrl_set_ulps()` requests/exits controller ULPS, validates lane state,
  and reports stuck/mismatched lanes.
- `dsi_display_set_ulps()` records the display ULPS state at display offset
  `+0x4a2` after the controller/PHY transitions.

`dsi_panel_get()` parses `qcom,mdss-dsi-mdp-idle-ctrl-en` into panel offset
`+0x549`. Only when that boolean is present does it read
`qcom,mdss-dsi-mdp-idle-ctrl-len`; if the length is missing, it logs
`mdp idle ctrl len is not defined`, clears the boolean, and zeros the length at
panel offset `+0x54c`. The selected RM node lacks both properties, so this
command-mode idle-control path is not configured from stock DT.

`dsi_display_pre_kickoff()` calls `dsi_ctrl_wait_for_cmd_mode_mdp_idle()` before
some kickoff work, but the wrapper only dispatches the hardware wait when the
controller is in its command-mode MDP-idle state. The hardware helper
`dsi_ctrl_hw_cmn_wait_for_cmd_mode_mdp_idle()` polls controller base `+0x8` bit
`2` until idle or `-ETIMEDOUT`. This is a pre-kickoff wait/guard, not a hidden
video-frame starter.

The LP2 path is similarly a power-load path. `dsi_display_set_lp2_load()` calls
`dsi_ctrl_set_lp2_load()` for controller supplies and
`dsi_panel_set_lp2_load()` for panel supplies; both end in
`dsi_pwr_set_lp2_load()`. `dsi_panel_set_lp2()` sends `DSI_CMD_SET_LP2` only
when the panel has that command set configured. The selected RM node lacks the
LP2 load and command properties, so there is no stock RM LP2 command sequence
to replay.

## Interpretation

The selected stock RM69260 video node does not arm ULPS entry/exit, suspend
ULPS, command-mode MDP-idle control length, or LP2 command/load behavior. The
kernel paths behind those names are low-power/idle waits and regulator-load
adjustments. They do not provide a missing panel-on, brightness, timing-engine,
frame-done, or sustained video-scanout side effect.

This matches retained live evidence: the corrected RM first-frame path already
brings DSI-1 enabled with RM `VIDEO_ENGINE=ON`, Cesta votes, command-DMA
movement, vblank/CRTC frame-event plumbing, and `ulps_status=N`, while
`cmd_sched_params`, measured FPS/frame count, command-DMA frame fields,
`actual_brightness`, and visible text remain dead.

## Next Action

Do not spend recovered Silver transport on ULPS entry/exit, suspend-ULPS,
command-mode MDP-idle length/enable, LP2 load/command, or another
`panel-allow-phy-poweroff`/PHY-idle toggle. Keep static work focused on a named
stock SDM/MSM side effect that can sustain RM video-frame or panel-backlight
accounting after the already-crossed first-frame 120 commit path.
