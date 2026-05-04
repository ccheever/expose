# 20260504T083300Z N-SILVER DSC/Topology Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained cross-lane evidence
Classification: display blocker refinement; no phone run

## Purpose

Classify whether another Silver run should target RM69260 DSC mode, PPS
generation/update, compression topology, or connector topology control.

## Inputs

- Retained live selected-panel DT inventory:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T131245Z-d6-clear-drm-panel-dt-props-hid-033/logcat-last-filtered.txt`
  SHA-256 `a49d292470ba35808d464da7a666219426487eb35955cd6e59f130422e592b3a`
- Stock `msm_drm.ko`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`
  SHA-256 `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Clear RM69260 `dsc_mode=1` run:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T173742Z-d6-clear-drm-rm69260-dsc-enabled-pinctrl-hid-051/logcat-last-filtered.txt`
  SHA-256 `822dfbb9d49e13e49fe84d183ae03d368a2267b17ebe740c57abc23721c43466`
- Clear RM69260 `topology_control=1` run:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T175628Z-d6-clear-drm-rm69260-topology-lock-pinctrl-hid-052/logcat-last-filtered.txt`
  SHA-256 `de41435652e53031ab1f25946b18cf95af4debae8d1a1af53b3753d7e96b7b9d`
- Historical summaries:
  `llp/0120-fastest-path-to-d6-on-device-shell.plan.md` and
  `docs/nothing-phone-4a-pro-display-path-decision.md`

No phone command was run. This note classifies retained evidence only.

## Findings

The selected RM69260 node is a DSC panel path. Retained DT inventory names the
selected boot panel as `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`,
and its `timing@0` subtree contains `qcom,compression-mode`,
`qcom,default-topology-index`, `qcom,display-topology`,
`qcom,mdss-dsc-bit-per-component`, `qcom,mdss-dsc-bit-per-pixel`,
`qcom,mdss-dsc-block-prediction-enable`, `qcom,mdss-dsc-slice-height`,
`qcom,mdss-dsc-slice-per-pkt`, `qcom,mdss-dsc-slice-width`, and
`qcom,mdss-dsc-version`. The live connector also exposed private properties
`dsc_mode`, `topology_name`, and `topology_control`.

The stock kernel contains the expected generic DSC/PPS/topology plumbing:
`dsi_panel_parse_dsc_params`, `dsi_display_update_pps`,
`dsi_panel_update_pps`, `sde_dsc_populate_dsc_config`,
`sde_dsc_populate_dsc_private_params`, `sde_dsc_create_pps_buf_cmd`,
`sde_hw_dsc_config`, `sde_rm_update_topology`, and topology helpers. It also
contains parse/update failure strings for DSC params, panel topology,
`DSI_CMD_SET_PPS`, PPS command creation, continuous PPS, panel PPS update, and
topology/compression mismatch. These names prove the kernel has the machinery,
but they are not by themselves a new Silver side effect.

The connector text-blob metadata already summarized in LLP 0120 and the
display-path decision says every selected 1260x2800 RM mode advertises
`dsc_mode=1`, topology `sde_dualpipe_dscmerge`, and
`mdp_transfer_time_us=0`. That makes the exposed connector `dsc_mode` and
topology properties descriptor/control surfaces for a DSC-capable mode, not
unknown values that still need to be guessed.

Retained Clear run `051` exercised the explicit DSC connector property on the
same RM69260 corrected surface. The payload logged
`payload_drm_atomic_dsc_prop id=74 value=1`; the foreground test and real
nonblocking atomic commit succeeded, and the target summary ended
`result=ok ... dsc=1/1 ... mode=1260x2800`. After the commit, RM state reported
`CTRL_ENGINE = ON`, `VIDEO_ENGINE = ON`, and clocks
`BYTE_CLK = 170035200`, `PIXEL_CLK = 226713600`, `ESC_CLK = 19200000`.
Command-DMA success lines moved and Cesta showed `client1:dsi0 en:1`, but
`dsi1_num_bl_frames` stayed `0` at s0, s5, and s25.

Retained Clear run `052` exercised the connector topology control path. The
payload logged `payload_drm_atomic_topology_prop id=59 value=1`; the foreground
test and real nonblocking atomic commit succeeded, and the target summary ended
`result=ok ... top=1/1 ... mode=1260x2800`. It reproduced the same downstream
negative: RM engines and clocks were on, command-DMA success lines moved, Cesta
showed `client1:dsi0 en:1`, and `dsi1_num_bl_frames` stayed `0` at s0, s5,
and s25.

## Decision

Close broad Silver run ideas based only on `dsc_mode`, `topology_control`,
`topology_name`, DSC/PPS parser names, selected-DT DSC property existence, or
generic RM69260 compression/topology curiosity.

This does not close a future source-backed DSC/PPS fault. Reopen this family
only if retained stock evidence names a concrete missing PPS payload or a live
failure signature such as `failed to send DSI_CMD_SET_PPS`, `panel pps cmd
update failed`, failed DSC param/topology parse, topology/compression mismatch,
or a selected-mode topology value that differs from the already-tested
`dsc_mode=1` / `topology_control=1` paths.

## Next

N-SILVER remains source-only. Do not build another Silver DSC, PPS, compression
mode, or topology-control phone run unless a concrete selected-RM payload or
failure signature appears.
