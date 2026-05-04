# 20260504T004424Z N-SILVER Video Post-Kickoff Static Decode

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Map the stock RM69260 video post-kickoff path far enough to decide whether it
names a new Silver display-start payload or only closes another broad probe
surface.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used only stock module disassembly, retained evidence, and
local repository notes.

## Inputs

- Stock module:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor/lib/modules/msm_drm.ko`
- Matching selected-extract path:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/selected-extract/vendor_dlkm/lib/modules/msm_drm.ko`
- `msm_drm.ko` SHA-256:
  `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Module vermagic:
  `6.6.92-android15-8-maybe-dirty-4k SMP preempt mod_unload modversions aarch64`
- Prior static extraction directory:
  `/home/ccheever/expose-build/tmp/n-silver-static-20260504T001632Z`
- Main disassembly commands:
  `llvm-objdump -dr --no-show-raw-insn --start-address=0x8b0d4 --stop-address=0x8b700 msm_drm.ko`
  and
  `llvm-objdump -dr --no-show-raw-insn --start-address=0x103618 --stop-address=0x103b90 msm_drm.ko`

## Offset Map

`sde_hw_intf_init()` assigns the relevant `hw_intf->ops` callback offsets in
the same stock module:

| Offset | Function |
| --- | --- |
| `+0x70` | `sde_hw_intf_enable_timing_engine` |
| `+0x90` | `sde_hw_intf_get_line_count` |
| `+0x108` | `sde_hw_intf_poll_timeout_wr_ptr` |
| `+0x120` | `sde_hw_intf_avr_trigger` |
| `+0x160` | `sde_hw_intf_enable_esync` |
| `+0x1e0` | `sde_hw_intf_enable_dpu_sync_ctrl` |

This turns the opaque indirect calls inside
`sde_encoder_phys_vid_handle_post_kickoff()` into named effects.

## Decode

`sde_encoder_phys_vid_handle_post_kickoff()` starts its substantive path only
when the physical encoder enable state is the enabling state (`[phys+0x348] ==
2`). It logs a `0xc0debeef` event marker, then follows one of two enable
branches:

- A DPU-sync branch requires the encoder state field at `[phys+0x2a0] == 2`,
  a parent flag at offset `0x1310`, and `hw_intf->ops.enable_dpu_sync_ctrl`.
  When all are present, it calls `enable_dpu_sync_ctrl(hw_intf, 1)` and advances
  the physical encoder state.
- The normal video branch may call `enable_esync(hw_intf, 1)` when the parent
  flag at offset `0x2e1` is set, dispatches the already-decoded `0x19` frame
  event through the parent callback, toggles a KMS callback around timing
  enable, then calls `enable_timing(hw_intf, 1)` under the encoder spinlock.

After timing enable, the normal branch optionally waits for the line counter to
reach the expected active window. The wait is guarded by `get_line_count`, a
nonzero `programmable_fetch_get_num_lines()` result, and interface type `1`.
It polls `sde_hw_intf_get_line_count()` after short sleeps and only logs a
timeout when DRM debug is enabled.

The same enable-timing and line-counter wait repeats if the flag at
`[phys+0x92c]` is set, then that flag is cleared. A late AVR/QSync-adjacent
block checks a parent flag at offset `0x112c` and, when enabled, calls
`sde_hw_intf_avr_trigger()` and logs `0xc0debbbb`.

## Interpretation

This path names useful diagnostics, but not a fresh display-start side effect
from static evidence alone. The first-frame 120 branch has already shown video
engine state, DSI kickoff/wait/ISR paths, repeated video vblank IRQ/callbacks,
and a CRTC frame-event worker carrying DONE plus release/retire-fence semantics.
The stock video post-kickoff code is the kernel path that enables the timing
engine and optionally performs DPU-sync/eSync/AVR and line-counter waits around
that already-crossed surface.

The unresolved pieces are conditional feature flags and vendor panel accounting:
whether DPU sync, eSync, or AVR are enabled for this runtime mode is still a
diagnostic question. Static post-kickoff decoding alone does not justify a new
Silver run that only repeats broad `post_kickoff`, `enable_timing`, or
line-count tracing.

## Next Action

Close broad pre/post-kickoff instrumentation as the next Silver build target.
If Silver transport recovers, line-count and DPU-sync/eSync traces can be
diagnostic-only proof points, but the next display-start candidate still needs a
named stock SDM/MSM panel/video accounting, mode-power, or post-switch side
effect that acts after the already-proven KMS/DSI/vblank/frame-event path.
