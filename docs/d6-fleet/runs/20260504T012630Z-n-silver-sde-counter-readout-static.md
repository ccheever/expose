# 20260504T012630Z N-SILVER SDE Counter Readout Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Decide whether the remaining Silver zeroes in `VSYNC`, measured FPS, frame
count, `num_bl_frames`, and command-DMA frame accounting name a new stock
display-start side effect, or whether they are readout/configuration surfaces
over paths Silver has already crossed.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used stock kernel DRM module disassembly and retained
Silver run notes only.

## Inputs

- Stock kernel DRM module:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`
- `msm_drm.ko` SHA-256:
  `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Prior Silver closures:
  `docs/d6-fleet/runs/20260504T002128Z-n-silver-frame-event-static.md`,
  `docs/d6-fleet/runs/20260504T004424Z-n-silver-postkickoff-static.md`,
  and `docs/d6-fleet/runs/20260504T011600Z-n-silver-sdm-display-state-static.md`

## Static Symbols

Relevant stock `msm_drm.ko` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `vsync_event_show` | `0x6cac0` | Sysfs readout over the CRTC vsync-event timestamp/status gate. |
| `measured_fps_show` | `0x6cbc0` | Sysfs measured-FPS readout using a CRTC timestamp ring and period. |
| `fps_periodicity_ms_show` | `0x6ce0c` | Reads the measured-FPS sample period. |
| `fps_periodicity_ms_store` | `0x6ce90` | Parses and stores the measured-FPS sample period. |
| `retire_frame_event_show` | `0x6cf4c` | Sysfs readout over the CRTC retire-frame timestamp. |
| `_sde_debugfs_fps_status_show` | `0x66528` | Debugfs FPS calculation/readout over cached CRTC counters. |
| `sde_encoder_get_fps` | `0x6d9f8` | Reader for the encoder cached FPS field. |
| `sde_encoder_get_frame_count` | `0x7c0c8` | Reader for encoder or physical-encoder frame-count fields. |
| `sde_crtc_frame_event_cb` | `0x5afb4` | Queues CRTC frame-event work items. |
| `sde_crtc_frame_event_work` | `0x61d4c` | Dispatches DONE/release/retire frame events and stamps retire time. |
| `sde_crtc_vblank_cb` | `0x63594` | Bridges encoder vblank callbacks into CRTC vblank notification. |
| `sde_crtc_vblank_notify` | `0x63778` | Stamps CRTC vsync time and increments the CRTC vblank counter. |
| `sde_encoder_vblank_callback` | `0x7e614` | Physical-encoder vblank callback plumbing. |
| `sde_encoder_frame_done_callback` | `0x7eebc` | Frame-done callback plumbing into CRTC frame events. |
| `_sde_encoder_phys_signal_frame_done` | `0x928d4` | Physical-encoder frame-done completion and event callback signal. |
| `dsi_ctrl_hw_cmn_trigger_command_dma` | `0x14e024` | Hardware command-DMA trigger register write. |
| `dsi_ctrl_drv_init` | `0x150a9c` | Creates DSI controller debugfs entries including command-DMA stats. |
| `debugfs_line_count_read` | `0x15620c` | `cmd_dma_stats` debugfs read callback. |
| `dsi_ctrl_isr` | `0x156374` | Samples command-DMA success line/frame positions when stats are enabled. |
| `sde_connector_late_register` | `0xbd958` | Creates connector debugfs files including `num_bl_frames`. |
| `sde_connector_trigger_cmd_backlight_update` | `0xb7ff8` | Uses `num_bl_frames` as an incremental backlight interpolation count. |
| `sde_backlight_set_notify` | `0xbcf80` | Backlight notification path that reads the same `num_bl_frames` value. |

Relevant stock strings:

- `vsync_event`
- `measured_fps`
- `fps_periodicity_ms`
- `retire_frame_event`
- `enable_cmd_dma_stats`
- `cmd_dma_stats`
- `Command triggered at line: %04x`
- `Command triggered at frame: %04x`
- `Command successful at line: %04x`
- `Command successful at frame: %04x`
- `num_bl_frames`

## Findings

`measured_fps_show()` and `_sde_debugfs_fps_status_show()` are readout and
calculation paths, not frame-start actions. The sysfs path reads the CRTC
timestamp buffer at `crtc + 0x1168`, the ring index at `crtc + 0x1170`, the
sample period at `crtc + 0x1164`, and the cached measured FPS at
`crtc + 0x1160`. The debugfs path reads the last timestamp and count, stores a
cached FPS value, resets the count, and prints the result. `fps_periodicity_ms`
only reads or writes the sampling period.

`vsync_event_show()` and `retire_frame_event_show()` are also diagnostic
readouts. `sde_crtc_vblank_notify()` stamps `crtc + 0x1140`, wakes the CRTC
wait queue, and increments the CRTC vblank count after the first timestamp.
`sde_crtc_frame_event_work()` stamps `crtc + 0x1148` when the retire-event path
is taken. Retained Silver evidence already crossed the `0x19|0x4444` CRTC frame
event path, so reading or rearming these sysfs files would not add a new panel
or timing-engine side effect.

`sde_encoder_get_frame_count()` is a reader. If the display pointer is null it
returns `0`; if the physical-encoder path is selected it returns the physical
encoder field at `phys + 0x3e4`; otherwise it returns the encoder field at
`encoder + 0x30c`. `sde_encoder_get_fps()` similarly returns the cached encoder
FPS field or `0`. These functions explain what the counters report, but do not
name a new write that Silver should mimic.

`dsi_ctrl_hw_cmn_trigger_command_dma()` is only the low-level command-DMA
trigger primitive: it writes `1` to the controller register at base plus
`0x90`. Silver has already sent accepted packet/full DCS writes through the
debugfs command path; repeating a generic command-DMA trigger/readback does not
address the missing sustained scanout.

The `cmd_dma_stats` debugfs file is a DSI controller diagnostic. `dsi_ctrl_drv_init()`
creates `enable_cmd_dma_stats` as a bool at controller offset `0x7a8` and
creates `cmd_dma_stats` with `cmd_dma_stats_fops`. That fops table maps reads
to `debugfs_line_count_read()`, which locks the DSI controller and formats four
cached fields:

| Field | Offset | Label |
| --- | ---: | --- |
| Trigger line | `ctrl + 0x7ac` | `Command triggered at line: %04x` |
| Trigger frame | `ctrl + 0x7b0` | `Command triggered at frame: %04x` |
| Success line | `ctrl + 0x7b4` | `Command successful at line: %04x` |
| Success frame | `ctrl + 0x7b8` | `Command successful at frame: %04x` |

The trigger fields are sampled in `dsi_message_tx()` and
`dsi_ctrl_cmd_tx_trigger()` when the stats bool is enabled. The success fields
are sampled in `dsi_ctrl_isr()` on the command-DMA done interrupt path. This
surface can prove where a command landed relative to DSI line/frame counters,
but the `enable_cmd_dma_stats` toggle and readback are not independent
display-start actions.

`num_bl_frames` is not a live frame counter. `sde_connector_late_register()`
creates it with `debugfs_create_u32()` for connector type `0x10`, backed by the
connector field at `connector + 0x115c`. `sde_connector_trigger_cmd_backlight_update()`
reads that field as the number of frames over which to interpolate a command
backlight update, and `sde_backlight_set_notify()` also reads it while
propagating backlight state. There is no standalone writer that increments it
as frames retire; it is a tunable/config value for the command-backlight update
path.

## Interpretation

The remaining Silver counter family is now classified. `VSYNC`,
`retire_frame_event`, measured FPS, encoder frame count, `cmd_dma_stats`, and
`num_bl_frames` are readout, sampled diagnostic, or configuration surfaces over
the already-proven KMS/DSI/vblank/frame-event/backlight paths. Their retained
zeroes remain important negative evidence, but broad probes that only toggle
`enable_cmd_dma_stats`, read or rearm sysfs event files, adjust
`fps_periodicity_ms`, or set `num_bl_frames` would not introduce a new stock
panel/video side effect.

This does not mean sustained scanout is solved. It means the next Silver target
must name an upstream side effect that causes these readouts to move, rather
than treating the readouts themselves as control knobs.

## Next Action

Do not build a Silver probe that only changes `num_bl_frames`, toggles
`enable_cmd_dma_stats`, adjusts `fps_periodicity_ms`, rereads
`vsync_event`/`retire_frame_event`, or repeats command-DMA stats collection.
Continue source/static review for a named stock panel/video latch or
post-switch side effect below the accepted 1260x2800 RM69260 foreground commit.
