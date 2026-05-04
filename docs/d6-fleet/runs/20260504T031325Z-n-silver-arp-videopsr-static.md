# 20260504T031325Z N-SILVER ARP/Video PSR Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: complete
Classification: source/static only; no phone command

## Purpose

Close the ARP / Video PSR branch before treating the stock kernel's ARP strings,
debugfs names, or DSI command helpers as a fresh Silver display-start payload.

No phone command was run. This pass used the retained stock DTBO readback and
stock `msm_drm.ko` disassembly only.

## Inputs

- Stock DTBO readback:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_dtbo_a_dtbo.img`
- DTBO SHA-256:
  `3dd46f9a9b85f84d00ed224f69552ac91115cb1f224241e5dd361d7a2d346ce2`
- Selected DTBO entry: `49`
  - table offset `0x738921`
  - size `0x3b6aa` / `243370`
  - selected-entry SHA-256:
    `7d2757c94259210d877d02ff22a0cbc6905d6e9dd61b766be5dd0223562340f2`
- Stock kernel DRM module:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`
- `msm_drm.ko` SHA-256:
  `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`

## Findings

The selected DTBO entry `49` contains the active RM69260 BOE video node:

`/fragment@92/__overlay__/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`

That node remains the same selected 120 Hz video panel path used by the recent
Silver closures. It has DFPS lists and the already-tested 120 Hz switch command,
but the selected RM69260 node has zero properties whose names contain:

- `vrr`
- `arp`
- `psr`
- `qsync`
- `dyn-clk` / dynamic clock

The selected node also has no ARP command payloads such as
`qcom,mdss-dsi-arp_mode1_hw_te_off-command` or
`qcom,mdss-dsi-arp_mode3_hw_te_on-command`.

The stock kernel does contain ARP and Video PSR support strings and helpers,
including:

- `qcom,arp-enable`
- `qcom,video-psr-enable`
- `qcom,mdss-dsi-arp_mode1_hw_te_off-command`
- `qcom,mdss-dsi-arp_mode3_hw_te_on-command`
- `sde_encoder_handle_video_psr_self_refresh`
- `sde_encoder_handle_self_refresh_video_psr`
- `sde_encoder_phys_arp_sw_timer_frequency_stepping`
- `dsi_panel_parse_freq_step_table`

Static decode of `dsi_panel_get()` maps the branch shape: the parser first
checks `qcom,vrr-enable`, then only inside that branch reads `qcom,arp-enable`
and `qcom,video-psr-enable`. If ARP or Video PSR is enabled without QSync state,
the stock kernel logs that ARP/Video PSR cannot be supported without QSync and
clears the parsed ARP/Video PSR enable state. The same parser also logs that
DFPS and POMS are disabled when ARP/Video PSR is active, so this is a gated
alternate panel power/refresh mode, not an always-on first-frame primitive.

This matches the selected-DT and QSync closures: the active RM69260 node is
DFPS-capable, but it is not a QSync, ARP, or Video PSR node.

## Interpretation

Do not build a Silver payload around ARP debugfs writes, ARP frequency-step
patterns, Video PSR self-refresh helpers, or ARP DCS commands. On the selected
stock boot path, the RM69260 panel never enables the prerequisite VRR/QSync/ARP
or Video PSR DT state, and the stock parser rejects ARP/Video PSR without QSync
even when those feature strings exist in the module.

The remaining Silver branch stays below the accepted first-frame 120 KMS, DSI
kickoff/wait, video-vblank, and CRTC frame-event path. ARP/Video PSR does not
supersede the current source-backed `sv_bl_scale=65535` capsule.

## Result

ARP / Video PSR is closed as an immediate Silver shortcut. Keep
`bootimg-d6-silver-drm-rm69260-mode120-svblscale-acm-151` as the next
source-backed Silver phone slot after board claim, operator presence, and
transport recovery/confirmation.
