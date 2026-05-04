# 20260504T011600Z N-SILVER SDM Display-State Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Decide whether stock SDM display-state, display-mode, refresh-rate,
frame-trigger, display-power-reset, or refresh-before-off paths name a new
Silver display-start side effect below the already-proven first-frame 120 KMS,
DSI kickoff/wait, video-vblank, and CRTC frame-event path.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used stock userspace display artifacts, retained static
disassembly, and retained Silver run notes only.

## Inputs

- Stock SDM core library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
- `libsdmcore.so` SHA-256:
  `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- Stock SDM DAL library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmdal.so`
- `libsdmdal.so` SHA-256:
  `52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3`
- Stock kernel DRM module:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`
- `msm_drm.ko` SHA-256:
  `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Prior Silver closures:
  `docs/d6-fleet/runs/20260504T002128Z-n-silver-frame-event-static.md`,
  `docs/d6-fleet/runs/20260504T004424Z-n-silver-postkickoff-static.md`,
  `docs/d6-fleet/runs/20260504T005054Z-n-silver-qsync-dfps-static.md`,
  `docs/d6-fleet/runs/20260504T010716Z-n-silver-sdm-demura-brightness-static.md`,
  and `docs/d6-fleet/runs/20260504T011032Z-n-silver-sdm-dpps-static.md`

## Static Symbols

Relevant stock `libsdmcore.so` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sdm::DisplayBuiltIn::SetDisplayState(sdm::DisplayState, bool, std::__1::shared_ptr<sdm::Fence>*)` | `0x76ea0` | Built-in display-state wrapper around base state changes plus demura/DPPS/QSync notifications. |
| `sdm::DisplayBase::SetDisplayState(sdm::DisplayState, bool, std::__1::shared_ptr<sdm::Fence>*)` | `0x529f0` | Base pending/current display-state transition. |
| `sdm::DisplayBase::PostSetDisplayState(sdm::DisplayState, bool, sdm::SyncPoints)` | `0x72e58` | Post-state vsync and comp-manager state glue. |
| `sdm::DisplayBase::SetPendingPowerState(sdm::DisplayState)` | `0x70c78` | Stores a pending power-state value and logs it. |
| `sdm::DisplayBase::ResetPendingPowerState(std::__1::shared_ptr<sdm::Fence> const&)` | `0x63354` | Waits completion and clears/consumes pending display-state bookkeeping. |
| `sdm::DisplayBase::DisplayPowerResetPending()` | `0x75b44` | Reads a process-global display-power-reset byte under a mutex. |
| `sdm::DisplayBase::StartDisplayPowerReset()` | `0x75b8c` | Sets that global byte if clear and returns whether this caller won the latch. |
| `sdm::DisplayBase::EndDisplayPowerReset()` | `0x75be8` | Clears that global byte under the same mutex. |
| `sdm::DisplayBuiltIn::SetDisplayMode(unsigned int)` | `0x778cc` | Built-in panel mode wrapper over DPU mode setting and reconfigure. |
| `sdm::DisplayBuiltIn::SetRefreshRate(unsigned int, bool, bool)` | `0x78130` | DFPS wrapper over DPU refresh-rate setting, split checks, and idle processing. |
| `sdm::DisplayBuiltIn::SetFrameTriggerMode(sdm::FrameTriggerMode)` | `0x79258` | Drains commit-thread work, then stores the requested trigger mode in SDM state. |
| `sdm::DisplayBuiltIn::ReconfigureDisplay()` | `0x81b60` | Built-in reconfigure wrapper. |
| `sdm::DisplayBuiltIn::SetDisplayStateForDemuraTn(sdm::DisplayState)` | `0x95738` | DemuraTn display-state payload path. |

Relevant stock `libsdmdal.so` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sdm::HWDeviceDRM::PowerOn(sdm::HWQosData const&, sdm::SyncPoints*)` | `0x2bd84` | Stock DPU power-on path already covered by PowerOn/null/brightness/fence closures. |
| `sdm::HWDeviceDRM::PowerOff(bool, sdm::SyncPoints*)` | `0x2c270` | Stock DPU power-off path; can call refresh-before-off. |
| `sdm::HWDeviceDRM::SetRefreshBeforeOff(sdm::SyncPoints*)` | `0x3bbc4` | Off-transition refresh/null/fence helper. |
| `sdm::HWDeviceDRM::SetDisplayMode(sdm::HWDisplayMode)` | `0x2e6a8` | DPU display-mode property path. |
| `sdm::HWDeviceDRM::SetRefreshRate(unsigned int)` | `0x2ea88` | DPU refresh-rate property path. |
| `sdm::HWDeviceDRM::NullCommit(bool, bool)` | `0x34b54` | Stock null-commit path already tested in the live display lane. |
| `sdm::HWPeripheralDRM::SetDisplayMode(sdm::HWDisplayMode)` | `0x3fd08` | Peripheral display-mode wrapper. |
| `sdm::HWPeripheralDRM::SetRefreshRate(unsigned int)` | `0x40130` | Peripheral refresh-rate wrapper. |
| `sdm::HWPeripheralDRM::SetFrameTrigger(sdm::FrameTriggerMode)` | `0x416fc` | Bounds trigger mode `< 3`, then submits one DRM atomic request op. |
| `sdm::HWPeripheralDRM::SetPanelBrightness(int)` | `0x401dc` | Connector/panel brightness path already closed as generic target. |

Useful stock strings:

- `DisplayBase::%s: active %d-%d state %d-%d pending_power_state_ %d`
- `DisplayBase::%s: SetDisplay state off failed for %d err %d`
- `DisplayBase::%s: SetDisplay state %d failed for %d err %d`
- `DisplayBase::%s: display = %d allowed to start display power reset`
- `DisplayBase::%s: display = %d attempting to start display power reset`
- `DisplayBase::%s: display = %d has finished display power reset`
- `DisplayBase::%s: Skipping handling for display = %d, display power reset in progress`
- `DisplayBuiltIn::%s: Invalid display state = %d on display %d-%d. Panel must be on.`
- `DisplayBuiltIn::%s: Set frame trigger mode %d on display %d-%d`
- `DisplayBuiltIn::%s: Failed to set refresh rate for demura, error = %d`
- `HWDeviceDRM::%s: SetRefreshBeforeOff index %d, current_mode_index_ %d`
- `HWPeripheralDRM::%s: Invalid frame trigger mode %d`

## Findings

`DisplayBuiltIn::SetDisplayState()` is a state-transition wrapper, not an
unclassified panel-start primitive. The decoded path drains outstanding commit
thread work, handles deferred FPS/display-mode state, gates demura status around
the transition, calls `DisplayBase::SetDisplayState()`, and then updates mode,
QSync/vsync flags, DPPS/strategy notifications, and optional DemuraTn state
payloads. Those side effects overlap the already closed demura, DPPS, QSync,
DFPS, and event-delivery families.

`DisplayBase::PostSetDisplayState()` stores the new current state, optionally
waits a pending fence and calls `SetVSyncStateLocked(true)`, then calls
`CompManager::SetDisplayState(...)` with the transition `SyncPoints`. This
confirms the post-state path is SDM/comp-manager/vsync bookkeeping around a
state transition. It does not name a missing lower panel/video accounting write
below the KMS/DSI/vblank/CRTC-frame-event surfaces Silver has already crossed.

`SetPendingPowerState()`, `ResetPendingPowerState()`,
`DisplayPowerResetPending()`, `StartDisplayPowerReset()`, and
`EndDisplayPowerReset()` close the broad display-power-reset idea. The pending
helpers store or consume state-transition bookkeeping; the reset helpers use a
single process-global byte protected by a mutex. `StartDisplayPowerReset()` only
sets that byte if it was clear and returns whether this caller owns the latch;
`EndDisplayPowerReset()` clears it. This is a concurrency guard for display
power reset, not a separate scanout-start action.

`DisplayBuiltIn::SetDisplayMode()` and `SetRefreshRate()` drain the commit
thread, validate the active display state/mode, call the DPU object's
display-mode or refresh-rate hook, and then run reconfigure, split, current-FPS,
and idle timeout bookkeeping. That is the stock SDM wrapper for panel mode/DFPS
changes. Silver already tested exact selected-node switch commands and multiple
mode/refresh-adjacent KMS branches, while the selected RM69260 node lacks QSync
and tearcheck properties. A broad SDM display-mode or refresh-rate replay would
not add a new named side effect.

`DisplayBuiltIn::SetFrameTriggerMode()` is narrower than the log string first
suggests: it drains commit-thread work and stores the requested mode in an SDM
member. The actual DAL hook, `HWPeripheralDRM::SetFrameTrigger()`, bounds mode
values to `< 3` and submits a single DRM atomic request operation; invalid modes
return the DAL invalid-argument code. This class is already covered by the
retained event/vblank/frame-trigger closure: another generic frame-trigger mode
probe would not explain the missing sustained `VSYNC`, FPS, `num_bl_frames`, or
command-DMA frame fields.

`HWDeviceDRM::PowerOff()` can branch into `SetRefreshBeforeOff()`, but only as
part of the power-off path. `SetRefreshBeforeOff()` copies a prior mode record,
sends refresh/mode atomic request operations, and uses the same null-commit /
SyncPoints family that the live display lane has already tested. A
refresh-before-off probe is therefore an off-transition teardown helper, not a
display-on target, and using it as a live Silver experiment would be actively
misaligned with the current first-frame problem.

## Interpretation

The remaining broad SDM display-state/mode/power labels are now classified.
They are wrappers over known state, demura, DPPS, QSync/DFPS, comp-manager,
frame-trigger, null-commit, and power-off maintenance surfaces; none exposes a
new stock side effect that acts after the already-proven KMS latch, DSI
kickoff/wait, video-vblank callback, and CRTC DONE/release/retire frame-event
work.

This does not close every possible stock SDM/MSM path. It closes the unqualified
build targets: broad `SetDisplayState`, display-power-reset, display-mode,
refresh-rate, frame-trigger, and refresh-before-off probes. A future Silver
probe still needs a named payload or enabled state with proof signals below the
existing latch/vblank/frame-event evidence.

## Next Action

Do not build a broad Silver display-state/display-mode/refresh-rate/
frame-trigger/display-power-reset/refresh-before-off probe. Continue
source/static review for a named stock panel/video accounting or post-switch
side effect that can plausibly advance the accepted 1260x2800 RM69260 foreground
commit into sustained frame/backlight accounting and repeatable visible text.
