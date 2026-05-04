# 20260504T112007Z N-SILVER Commit/Callback Residual Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement; no phone run

## Purpose

Classify the remaining SDM commit-lifecycle, FPS/QSync policy, partial-update,
and callback exports before treating any of them as possible Silver
display-start shortcuts.

No phone, `adb`, `fastboot`, build-machine USB, board claim, or physical
operator action was used. The operator is unavailable, so this pass is limited
to retained evidence and vendor-library static decode.

## Inputs

- LLP 0134 fleet plan and current N-SILVER lane notes.
- Vendor SDM core:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
  SHA-256 `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- Prior N-SILVER static closures:
  `20260504T011032Z-n-silver-sdm-dpps-static.md`,
  `20260504T011600Z-n-silver-sdm-display-state-static.md`,
  `20260504T012142Z-n-silver-sdm-mode-power-static.md`,
  `20260504T021958Z-n-silver-sde-counter-readout-static.md`,
  `20260504T084755Z-n-silver-hwevents-displayevent-static.md`,
  `20260504T091702Z-n-silver-idlepc-autorefresh-crosslane-closure.md`,
  `20260504T095228Z-n-silver-stock-log-sdm-surface-audit.md`,
  and `20260504T105600Z-n-silver-event-proxy-analytics-static.md`.

## Commands

Useful reducers:

```sh
nm -D -C /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so |
  rg 'Display(BuiltIn|Base)::(PrePrepare|SetUpCommit|CommitLocked|PreCommit|BuildLayerStackStats|CanSkipDisplayPrepare|GetUpdatingLayersCount|CanCompareFrameROI|CacheFrameROI|CalculateMetaDataRefreshRate|ChangeFps|CanLowerFps|GetFpsConfig|CanDeferFpsConfig|SetDeferredFpsConfig|UpdateQsyncConfig|HandleQsyncPostCommit|SetDisplayDppsAdROI|ControlPartialUpdate|DisablePartialUpdateOneFrame|NotifyDppsHdrPresent|HwRecovery|PingPongTimeout|HandlePowerEvent|PanelDead|VSync|Histogram|SetVsync|SetVSync|HandlePendingVSyncEnable)'

strings -t x /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so |
  rg -i 'PrePrepare|SetUpCommit|CommitLocked|PreCommit|BuildLayerStackStats|CanLowerFps|CanDeferFpsConfig|SetDeferredFpsConfig|UpdateQsyncConfig|HandleQsyncPostCommit|SetDisplayDppsAdROI|ControlPartialUpdate|DisablePartialUpdateOneFrame|NotifyDppsHdrPresent|CalculateMetaDataRefreshRate|HwRecovery|PingPongTimeout|PanelDead|VSync|Histogram|vsync_period|drop_skewed_vsync'

rg -n -i --max-count 40 -g '*logcat*' \
  'PrePrepare|SetUpCommit|CommitLocked|PreCommit|BuildLayerStackStats|CanLowerFps|CanDeferFpsConfig|SetDeferredFpsConfig|UpdateQsyncConfig|HandleQsyncPostCommit|SetDisplayDppsAdROI|ControlPartialUpdate|DisablePartialUpdateOneFrame|NotifyDppsHdrPresent|CalculateMetaDataRefreshRate|HwRecovery|PingPongTimeout|PanelDead|drop_skewed_vsync|SetVSyncStateLocked' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro docs/d6-fleet/runs
```

## Static Findings

The relevant `libsdmcore.so` exports fall into already-bounded classes:

| Surface | Static role |
| --- | --- |
| `DisplayBase::PrePrepare()` / `SetUpCommit()` / `CommitLocked()` / `BuildLayerStackStats()` | Generic display commit lifecycle and layer-stack accounting. These wrap the same prepare/commit path already crossed by Silver/Clear first-frame 120 evidence. |
| `DisplayBuiltIn::PrePrepare()` / `SetUpCommit()` / `CommitLocked()` / `PreCommit()` / `BuildLayerStackStats()` / `CanSkipDisplayPrepare()` / `GetUpdatingLayersCount()` / `CanCompareFrameROI()` / `CacheFrameROI()` | Built-in-display commit, ROI, layer-update, and composition bookkeeping around the existing SDM/DPU path. |
| `DisplayBuiltIn::ChangeFps()` / `CanLowerFps()` / `GetFpsConfig()` / `CanDeferFpsConfig()` / `SetDeferredFpsConfig()` / `CalculateMetaDataRefreshRate()` | Refresh-rate and deferred-FPS policy helpers. These are bounded by the QSync/DFPS, 60 Hz, 144-to-120, and stock SurfaceFlinger/displayconfig closures. |
| `DisplayBuiltIn::UpdateQsyncConfig()` / `HandleQsyncPostCommit()` | QSync configuration/restore helpers; the selected RM69260 node lacks QSync properties and prior live evidence reported no QSync support. |
| `DisplayBuiltIn::ControlPartialUpdate()` / `ControlPartialUpdateLocked()` / `DisablePartialUpdateOneFrame()` / `SetDisplayDppsAdROI()` / `NotifyDppsHdrPresent()` | Partial-update, DPPS AD ROI, and HDR-presence policy hooks; these sit in the same DPPS/color/partial-update family already closed without a concrete generated payload. |
| `DisplayBase::SetVSyncState()` / `SetVSyncStateLocked()` / `HandlePendingVSyncEnable()` and `DisplayBuiltIn::SetVsyncStatus()` / `VSync()` | Vsync event-delivery and callback state. Existing HWEvents/DisplayEvent evidence already proves event registration and generic vblank delivery can work while lower panel proof remains absent. |
| `DisplayBase::HwRecovery()` and `DisplayBuiltIn::HwRecovery()` / `PingPongTimeout()` / `HandlePowerEvent()` / `PanelDead()` / `Histogram()` | Recovery, timeout, power, panel-dead, and analytics callbacks. These are failure/reporting surfaces, not generated selected-RM panel-start payloads without a concrete callback side effect. |

The string table adds only ordinary policy and callback names such as
`vsync_period`, `vsync on:`, `vendor.display.drop_skewed_vsync`,
`SetVSyncStateLocked`, `SetUpCommit`, `NotifyDppsHdrPresent`,
`ControlPartialUpdateLocked`, `CommitLocked`, `PrePrepare`, `CanLowerFps`,
`HwRecovery`, and `BuildLayerStackStats`. Those strings do not identify a DRM
property payload, DCS packet, panel selector, or lower frame-accounting latch.

## Retained Evidence Search

Exact retained logcat searches did not find a selected-RM display-start payload
from the commit/FPS/QSync/partial-update names.

The only relevant SDM callback hit was the already-known
`HWEventsDRM::HandlePanelDead: Received panel dead event` loop in
`/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T001233Z/`.
That family was already classified by the stock-log SDM surface audit as
ESD/status failure plus display-power-reset/null-commit recovery:
VTD status/TE failure, panel-dead report, power off, MarkForNullCommit ids
`8`/`20`, NullCommit, and power back to mode `2`.

A broader grep for `Histogram` matched unrelated Android camera and settings
histogram logs. Those are framework telemetry noise and not SDM display-start
evidence.

## Decision

Close this residual cluster for immediate Silver display probing:

- SDM commit-lifecycle wrappers: `PrePrepare`, `SetUpCommit`, `CommitLocked`,
  `PreCommit`, and layer-stack/ROI accounting.
- FPS and policy helpers: `ChangeFps`, `CanLowerFps`, `GetFpsConfig`,
  `CanDeferFpsConfig`, `SetDeferredFpsConfig`, and
  `CalculateMetaDataRefreshRate`.
- QSync, partial-update, DPPS AD ROI, and HDR-presence helpers.
- Vsync state/callback wrappers and pending-vsync enablement.
- Recovery/panel-dead/ping-pong-timeout/power/histogram callbacks.

This does not say those functions are unimportant to stock Android. It says
they do not currently name the missing lower display-start signal. Existing
Silver and Clear evidence has already crossed KMS latch, DSI kickoff/wait,
video vblank, CRTC frame-event work, fence signaling, SDM event registration,
and generic vblank delivery. The negative proof remains lower:
`num_bl_frames=0`, userspace `VSYNC=0`, measured FPS/frame count returning to
zero, command-DMA frame fields `0000`, panel brightness/`actual_brightness=0`,
and no visible text.

Reopen this family only if future stock evidence names a concrete generated
payload or callback side effect tied to lower proof, such as a selected-RM DCS
packet, DRM property blob, command-DMA frame-accounting latch, sustained FPS or
frame-count change, nonzero panel brightness, or visible text.

## Next

N-SILVER stays source-only while the operator is unavailable. Do not build a
phone run from these residual names. If Silver transport freshness becomes
necessary, do only a serial-pinned passive inventory after the board claim and
handoff.
