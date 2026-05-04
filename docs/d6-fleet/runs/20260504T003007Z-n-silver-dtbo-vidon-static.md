# N-SILVER Static DTBO Vid-On Check

Date: 2026-05-04T00:30:07Z
Lane: N-SILVER
Scope: source/static only; no phone commands

## Inputs

- Stock DTBO: `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/dtbo.img`
- DTBO SHA-256: `9d30e66a4540f6cee3b8fb2583b7fb1ba4025341054d8ae14155c1f9dca71032`
- Selected overlay: Android DT table entry `49`, matching the previously retained `androidboot.dtbo_idx="49"` stock selector
- Extracted entry SHA-256: `1f0f08a1a756d2eeb80ba4080aa95817d4dc2959f8c9c0be78ddc00042b4055d`
- Current source checked: `src/phase0/nothing-builtin-init/payload/expose-tool.c`, SHA-256 `a7af711516348f2820480e0833adf7bf07960f6a1799c4c2927da52f7fa094f5`

## Findings

The DTBO header is an Android DT table with magic `0xd7b7ab1e`, entry size `32`, and `128` entries. Entry `49` contains the active RM69260 BOE video panel node:

- node: `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`
- panel name: `rm69260 amoled vid mode dsi boe panel with DSC`
- panel type: `dsi_video_mode`
- `timing@0` framerate: `0x78`

The selected RM69260 node does **not** contain a `qcom,mdss-dsi-on-command = ...` payload. It only carries `qcom,mdss-dsi-on-command-state = "dsi_lp_mode"`. The old live reads that reported `rm_on_cmd` missing at `/sys/firmware/devicetree/.../qcom,mdss-dsi-on-command` were therefore expected for this selected node, not a failed capture.

The selected `timing@0` `qcom,vid-on-commands` payload is the real stock on/display sequence for this stage0 path:

- bytes: `430`
- packets: `48`
- packet header shape: 7-byte Qualcomm DSI command headers
- SHA-256 over concatenated packet bytes: `d70d3a3229ca916a5012c90ae3b95f759839f378d8a5070a999ee9e31cc8370c`
- first packet: `15010000000002fea0`
- final packets: `0501000069000111`, `050100000a000129`

The current `display_send_foreground_vidon_sequence()` hard-coded replay in `expose-tool.c` concatenates to the same `48` packets, `430` bytes, and SHA-256 `d70d3a3229ca916a5012c90ae3b95f759839f378d8a5070a999ee9e31cc8370c`.

## Conclusion

Do not build an `mdss-dsi-on-command` replay variant for N-SILVER. The selected RM node has no separate on-command payload to replay, and the existing foreground vid-on replay already matches the selected stock DTBO bytes exactly, including sleep-out and display-on.

The previous broad docs wording that "RM69260 entries expose `qcom,mdss-dsi-on-command`" was misleading because other simulator/VTD or non-selected nodes in the same overlay expose on-command properties. For the active RM69260 video node selected by `dtbo_idx=49`, the source-backed distinction is: no separate on-command payload, exact `qcom,vid-on-commands` replay already covered.
