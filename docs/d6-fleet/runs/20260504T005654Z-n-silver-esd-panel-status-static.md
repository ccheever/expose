# 20260504T005654Z N-SILVER ESD/Panel-Status Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Decide whether the selected RM69260 ESD/panel-status configuration, the
`panel_dead` connector event, or the ESD trigger worker names a new Silver
display-start payload.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used only stock artifacts, the selected DTBO extraction,
and retained run notes.

## Inputs

- Stock module:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor/lib/modules/msm_drm.ko`
- Stock module SHA-256:
  `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Stock module vermagic:
  `6.6.92-android15-8-maybe-dirty-4k SMP preempt mod_unload modversions aarch64`
- Selected extraction:
  `/home/ccheever/expose-build/tmp/n-silver-dtbo-rm69260-20260504T0100Z/entry-049.dtb`
- Selected DTB SHA-256:
  `1f0f08a1a756d2eeb80ba4080aa95817d4dc2959f8c9c0be78ddc00042b4055d`
- Decompiled selected DTS SHA-256:
  `bdee33e0c5e46072da078c3a5da6786833c8d3f64873ed845953a3f239489e92`
- Selected panel node:
  `fragment@81/__overlay__/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`

## Selected RM Node

The active RM69260 video node has ESD status checking enabled:

- `qcom,esd-check-enabled`
- `qcom,mdss-dsi-panel-status-check-mode = "reg_read"`
- `qcom,mdss-dsi-panel-status-command = <0x6010001 0x10a>`
- `qcom,mdss-dsi-panel-status-command-state = "dsi_lp_mode"`
- `qcom,mdss-dsi-panel-status-read-length = <0x01>`
- `qcom,mdss-dsi-panel-status-value = <0x9c>`

This encodes a one-byte DCS `0x0a` status read in LP mode with expected value
`0x9c`. The same node also carries `qcom,mdss-disable-cesta-hw-sleep`, but the
live RM first-frame 120 runs already show Cesta votes and power override present
while frame accounting remains stopped, so the property does not reopen the
older "missing Cesta vote" branch.

## Kernel Decode

Relevant stock symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sde_connector_esd_status` | `0x0ba91c` | Calls the connector ESD callback and reports `panel_dead` on failure. |
| `_sde_connector_report_panel_dead` | `0x0bab44` | Emits the panel-dead connector event and evtlog marker. |
| `sde_encoder_esd_trigger_work_handler` | `0x07bbe0` | Wakes encoder resources via `sde_encoder_resource_control(..., 1)`. |
| `dsi_display_check_status` | `0x15b9a0` | Dispatches enabled panel status checks under the panel mutex. |
| `dsi_display_status_reg_read` | `0x15bc64` | Performs the configured DSI read and validates bytes. |
| `dsi_display_status_check_te` | `0x15bdb0` | TE-based fallback/status check path. |
| `dsi_display_validate_status` | `0x1683ec` | Sends read command descriptors and compares returned bytes to expected values. |

`dsi_display_check_status()` checks the panel ESD enable/failure fields, enables
DSI display clocks for the check, dispatches mode `0` to
`dsi_display_status_reg_read()`, optionally falls through to the TE status check,
then disables the temporary clocks. On failure it marks the panel ESD-failed
state before `sde_connector_esd_status()` reports `panel_dead` and returns
`-ETIMEDOUT`.

`dsi_display_validate_status()` is the concrete command path below the selected
DT property: it sets read command flags, submits DSI commands, copies returned
bytes into the status buffer, and compares them against the expected status
table. Success returns `1`; mismatch or command failure returns a negative
status. It does not send panel-on, refresh-switch, brightness, timing-engine, or
frame-start commands.

`sde_encoder_esd_trigger_work_handler()` is similarly diagnostic: it only maps
the delayed work item back to the encoder and calls
`sde_encoder_resource_control(encoder, 1)`. It does not call the DSI on-command,
vid-on command, post-kickoff, or frame-done paths.

## Interpretation

The ESD/panel-status surface is a health-check and failure-reporting path, not a
display-start side effect. A successful selected-node check would only prove the
panel responds to DCS `0x0a` with `0x9c`; a failed check would mark/report
`panel_dead`. Neither outcome names a new mechanism that can advance the
already-proven first-frame 120 path from KMS/DSI/vblank/frame-event activity to
real `num_bl_frames`, measured FPS, command-DMA frame accounting, or visible
text.

This also explains the prior usefulness of the `panel_dead` event registration
without making it a payload target: Silver can register and drain connector
events, but the ESD event is only an error report channel around the health
check. It should remain available as diagnostic evidence after a real display
attempt, not as the next attempt itself.

## Next Action

Do not spend recovered Silver transport on an isolated ESD trigger, panel-status
read, `panel_dead` event wait, or Cesta-sleep toggle. Keep the next Silver work
source/static until it identifies a stock SDM/MSM side effect that arms sustained
video-frame or panel-backlight accounting below the already-crossed first-frame
120 commit path.
