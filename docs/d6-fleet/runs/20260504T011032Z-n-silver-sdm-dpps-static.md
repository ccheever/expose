# 20260504T011032Z N-SILVER SDM DPPS Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Decide whether stock SDM DPPS, self-refresh, partial-update, QSync-on-idle, or
idle-power-collapse helpers name a new Silver display-start payload below the
already-proven first-frame 120 KMS/DSI path.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used stock userspace display artifacts and retained Silver
run notes only.

## Inputs

- Stock SDM core library:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/selected-extract/vendor/lib64/libsdmcore.so`
- `libsdmcore.so` SHA-256:
  `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- Stock kernel DRM module:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor/lib/modules/msm_drm.ko`
- `msm_drm.ko` SHA-256:
  `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Prior Silver closures:
  `docs/d6-fleet/runs/20260504T004424Z-n-silver-postkickoff-static.md`,
  `docs/d6-fleet/runs/20260504T005054Z-n-silver-qsync-dfps-static.md`,
  and `docs/d6-fleet/runs/20260504T010716Z-n-silver-sdm-demura-brightness-static.md`

## Static Symbols

Relevant stock `libsdmcore.so` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sdm::DisplayBuiltIn::DppsProcessOps(sdm::DppsOps, void*, unsigned long)` | `0x8421c` | DPPS operation dispatcher. |
| `sdm::DisplayBase::HandleSelfRefresh()` | `0x7050c` | Gated self-refresh entry helper. |
| `sdm::DisplayBase::PerformSelfRefresh(unsigned long)` | `0x4ee80` | Performs a self-refresh hardware commit when the display state supports it. |
| `sdm::DisplayBuiltIn::SetVsyncStatus(bool)` | `0x85fbc` | Enables/disables SDM vsync/event delivery and strategy notifications. |
| `sdm::DisplayBuiltIn::ControlPartialUpdate(bool, unsigned int*)` | `0x776c0` | Public partial-update control wrapper. |
| `sdm::DisplayBuiltIn::ControlPartialUpdateLocked(bool, unsigned int*)` | `0x8688c` | Locked partial-update state/DPU hook. |
| `sdm::DisplayBuiltIn::HandleQsyncPostCommit()` | `0x87614` | Post-commit QSync state restore/notify path. |
| `sdm::DisplayBuiltIn::UpdateQsyncConfig()` | `0x88c1c` | QSync support/mode/transfer-time configuration. |
| `sdm::DisplayBuiltIn::IdleTimeout()` | `0x834d4` | Idle timeout notification and optional idle fallback path. |
| `sdm::DisplayBuiltIn::IdlePowerCollapse()` | `0x83820` | Idle power-collapse transition. |
| `sdm::DisplayBuiltIn::ControlIdlePowerCollapse(bool, bool)` | `0x790c4` | Public idle-PC control wrapper. |

Useful stock strings:

- `DisplayBase::%s: Notify Commit Thread to perform Self-Refresh ...`
- `DisplayBase::%s: SelfRefresh_EPT: %ld wait_until: %ld`
- `DisplayBase::%s: Self-Refresh PerformHwCommit failed %d`
- `DisplayBuiltIn::%s: Enabling qsync on idling`
- `DisplayBuiltIn::%s: Qsync disabled as current mode doesn't support it`
- `DisplayBuiltIn::%s: partial update is disabled by DPPS for display %d-%d`
- `DisplayBuiltIn::%s: failed to %s partial update ret %d`

## Findings

`DppsProcessOps()` is a dispatcher, not a single stock "turn display on" hook.
The decoded cases cover these families:

- DPPS feature pass-throughs to the DPU object for set/get feature payloads.
- `DisplayBase::HandleSelfRefresh()`.
- `SetVsyncStatus(bool)` plus strategy notifications.
- A one-byte state update after draining the commit thread.
- A current-state/info readback path that includes timing/QSync fields and DPU
  feature info.
- A ColorManager/DPPS path that drains the commit thread before a display
  virtual hook.

Those are real SDM surfaces, but each needs a named stock feature payload or
enabled state to become a display experiment. A broad "call DPPS" payload would
only choose among already-known classes: DPPS set/get feature, self-refresh,
vsync-control, partial-update/color processing, QSync-on-idle, or idle-power
management.

`HandleSelfRefresh()` is heavily gated. It requires the built-in display state,
the absence of conflicting CWB state, the self-refresh enable flag, the active
display state, EPT/threshold fields, and a retained hardware layer context
before it drains the commit thread and reaches self-refresh commit work.
`PerformSelfRefresh()` then either calls `PerformHwCommit()` for the retained
layer map or resets self-refresh bookkeeping. This is an idle/self-refresh
maintenance path, not a first-frame bootstrap path.

`SetVsyncStatus()` toggles SDM vsync/event delivery and DPPS/strategy
notifications. Silver has already crossed the lower kernel surfaces that matter
for this class: vblank waits, DSI kickoff/wait/ISR activity, and CRTC
DONE/release/retire frame-event work. Another vsync-status toggle does not name
the missing vendor panel frame-accounting step.

`ControlPartialUpdate()` and `ControlPartialUpdateLocked()` only manage the
partial-update state flag and the matching DPU hook. Existing Clear/Silver
first-frame work already closed broad ROI/partial-update-adjacent ideas such as
mode/format retries, bpp, dim-layer clear, and accepted foreground KMS commits.
This path is useful diagnostic context, but it is not a new scanout-start target
without a specific stock payload that changes the active RM69260 frame path.

The QSync helpers remain closed by the selected DTBO and retained live evidence.
`UpdateQsyncConfig()` and `HandleQsyncPostCommit()` configure/restore QSync mode
and transfer-time state only when QSync is supported and enabled. The selected
RM69260 node lacks the QSync enable/command/min-fps/AVR-list properties, and
retained runs showed `qsync=0` / `qsync support=false` while the foreground
first-frame path still accepted the KMS/DSI commit.

`IdleTimeout()`, `IdlePowerCollapse()`, and `ControlIdlePowerCollapse()` are
power/idle-management paths. They drain the commit thread, notify strategy or
panel hooks, and can collapse resources; they do not explain how stock would
advance a dark first-frame foreground commit into sustained `num_bl_frames`,
measured FPS, command-DMA frame accounting, or visible text.

## Interpretation

DPPS is now mapped as a dispatcher over known maintenance and policy surfaces,
not an unclassified Silver display-start branch. It remains useful for naming a
future probe if deeper static work finds an exact DPPS feature id/blob or if a
current live inventory proves an enabled QSync/self-refresh/partial-update state
with concrete proof signals. Without that, a generic DPPS, self-refresh,
partial-update, QSync-on-idle, vsync-status, or idle-power-collapse payload
would spend recovered Silver transport on a class already bounded by source and
retained run evidence.

## Next Action

Do not build a broad Silver DPPS/self-refresh/partial-update/QSync/idle-PC
probe. Continue source/static review for a named stock SDM/MSM mode, power,
post-switch, or panel/video accounting side effect that acts after the
already-crossed KMS latch, DSI kickoff/wait, video-vblank, and CRTC frame-event
surfaces.
