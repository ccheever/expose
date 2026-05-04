# 20260504T005054Z N-SILVER QSync/DFPS Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Decide whether the QSync, eSync, tearcheck, or dynamic-FPS surfaces visible near
the stock video post-kickoff path name a new Silver display-start payload.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used only the stock DTBO extraction, retained evidence, and
repository notes.

## Inputs

- DTBO image:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/dtbo.img`
- DTBO image SHA-256:
  `9d30e66a4540f6cee3b8fb2583b7fb1ba4025341054d8ae14155c1f9dca71032`
- Selected extraction:
  `/home/ccheever/expose-build/tmp/n-silver-dtbo-rm69260-20260504T0100Z/entry-049.dtb`
- Selected DTB SHA-256:
  `1f0f08a1a756d2eeb80ba4080aa95817d4dc2959f8c9c0be78ddc00042b4055d`
- Decompiled selected DTS SHA-256:
  `bdee33e0c5e46072da078c3a5da6786833c8d3f64873ed845953a3f239489e92`
- Selected panel node:
  `fragment@81/__overlay__/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`

## Selected RM Node

The active RM69260 node is video mode:

- `qcom,mdss-dsi-panel-name = "rm69260 amoled vid mode dsi boe panel with DSC"`
- `qcom,mdss-dsi-panel-type = "dsi_video_mode"`
- `qcom,dsi-supported-dfps-list = <0x78 0x90 0x5a 0x3c 0x1e>`
  (`120`, `144`, `90`, `60`, `30`)
- `qcom,mdss-dsi-pan-enable-dynamic-fps`
- `qcom,mdss-dsi-pan-fps-update =
  "dfps_immediate_porch_mode_both_hv_porch"`

Its timing node carries stock refresh-switch commands:

| Command | Bytes |
| --- | --- |
| `switch-120hz` | `15 01 00 40 00 00 02 fe 00 15 01 00 00 00 00 02 37 01` |
| `switch-144hz` | `15 01 00 40 00 00 02 fe 00 15 01 00 00 00 00 02 37 00` |
| `switch-90hz` | `15 01 00 40 00 00 02 fe 00 15 01 00 00 00 00 02 37 03` |
| `switch-60hz` | `15 01 00 40 00 00 02 fe 00 15 01 00 00 00 00 02 37 04` |
| `switch-30hz` | `15 01 00 40 00 00 02 fe 00 05 01 00 00 00 00 01 39` |
| `exit-30hz` | `15 01 00 40 00 00 02 fe 00 05 01 00 00 00 00 01 38` |

The exact 120 Hz command was already preserved in prior Clear/Silver notes as
`15010040000002fe00150100000000023701` and has been sent successfully through
command DMA without advancing frames.

## Absences

The selected RM node does not contain:

- `qcom,qsync-enable`
- `qcom,mdss-dsi-qsync-on-commands`
- `qcom,mdss-dsi-qsync-off-commands`
- `qcom,qsync-mode-min-refresh-rate`
- `qcom,dsi-supported-qsync-min-fps-list`
- `qcom,dsi-qsync-avr-step-list`
- `qcom,mdss-mdp-transfer-time-us`
- `qcom,mdss-dsi-te-check-enable`

Those QSync-specific properties are present in neighboring simulator/VTD QSync
nodes in the same selected DTBO entry, so their absence on the RM node is not a
tooling artifact.

## Interpretation

The selected RM69260 node is DFPS-capable but not QSync-enabled from DT. This
matches the retained stock Android and connector-blob evidence: stock reports
`qsync=0` / `qsync support=false`, DFPS enabled from 30 to 144 Hz, and
`mdp_transfer_time_us=0` for every advertised RM video mode.

Existing live closures already cover the practical branches this static pass
would otherwise suggest:

- the exact 120 Hz switch command succeeds through command DMA but does not
  advance frames;
- connector `autorefresh=1` accepts and latches but does not start scanout;
- connector `avr_step_state=1` accepts and latches on Clear and Silver but does
  not start scanout;
- nonzero `dyn_transfer_time=6451` accepts and latches, while the stock RM mode
  blob says transfer time should be `0`.

Therefore QSync, eSync, tearcheck, and plain DFPS-switch replay should not be
the next Silver build target. The post-kickoff DPU-sync/eSync/AVR hooks remain
diagnostic names, not display-start side effects, unless a later stock source or
trace finding proves that one of those hooks is actually enabled for RM69260 and
acts below the already-proven KMS/DSI/vblank/frame-event path.

## Next Action

Keep Silver source/static work focused on a named stock SDM/MSM panel/video
accounting, mode-power, or post-switch side effect that sustains frame
accounting after the accepted first-frame 120 foreground commit. Do not spend
Silver transport on QSync/eSync/tearcheck or another plain DFPS switch-command
payload when the device is physically recovered.
