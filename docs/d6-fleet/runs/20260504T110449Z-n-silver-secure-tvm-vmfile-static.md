# 20260504T110449Z N-SILVER Secure/TVM/VM-File Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static plus retained-log review only
Classification: display blocker refinement / no phone run

## Purpose

Classify the remaining Qualcomm SDM secure-display, TUI, TVM service,
VM-file-transfer, display-config export, alternate-display-config, and MMRM
floor-vote surfaces. These names are close enough to VM ownership and display
configuration to look like possible hidden stock side effects, so this pass
checks whether they name a selected-RM display-start payload worth spending
Silver transport on.

No phone, `adb`, `fastboot`, build-machine USB, board claim, or lock action was
run.

## Inputs

- LLP 0134 fleet coordination plan.
- N-SILVER lane state:
  `docs/d6-fleet/lanes/n-silver.md`
- Stock SDM core library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
- Prior N-SILVER VM-request closure:
  `docs/d6-fleet/runs/20260504T091958Z-n-silver-vm-request-crosslane-closure.md`
- Prior N-SILVER panel-boot-params closure:
  `docs/d6-fleet/runs/20260504T104328Z-n-silver-panel-boot-params-static.md`
- Prior N-SILVER demura-service/plugin closure:
  `docs/d6-fleet/runs/20260504T095922Z-n-silver-demura-service-plugin-static.md`
- Prior N-SILVER HWEvents/DisplayEvent closure:
  `docs/d6-fleet/runs/20260504T084755Z-n-silver-hwevents-displayevent-static.md`

Useful reducers:

```sh
nm -D -C /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so \
  | rg -i 'DisplayBuiltIn::(HandleSecureEvent|PostHandleSecureEvent|SendDisplayConfigs|StartTvmServices|StartVmFileServiceAndExportFiles|CreateServiceManager|HandleTvmServiceEvent|ExportDemuraFiles|ExportABCFiles|SetAlternateDisplayConfig|MMRMEvent)|DisplayBase::(HandleSecureEvent|MMRMEvent)|VmFile|Tvm|ServiceManager'

strings -t x /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so \
  | rg -i 'Secure event|SecureDisplay/TUI|Tvm Service|TVM|VmFile|FileTransfer|SendDisplayConfigs|Display configs|CorrectionLayer|SetAlternateDisplayConfig|vendor.display.mmrm_floor_vote|Handling updated MMRM|MMRM state|StartTvmServices|StartVmFileTransferService'

rg -n --max-count 20 -i -g '*logcat*' \
  'Failed to get Tvm Service|Failed to init Tvm Service|Handle TVM service event|StartVmFileTransferService|VmFileXfer|Secure event|SecureDisplay/TUI|vendor\.display\.mmrm_floor_vote|Handling updated MMRM|MMRM state has been updated|SetAlternateDisplayConfig|SendDisplayConfigs' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state
```

## Findings

`libsdmcore.so` exports the relevant branch as ordinary SDM virtual methods:

```text
sdm::DisplayBase::HandleSecureEvent(sdm::SecureEvent, bool*)
sdm::DisplayBuiltIn::HandleSecureEvent(sdm::SecureEvent, bool*)
sdm::DisplayBuiltIn::PostHandleSecureEvent(sdm::SecureEvent)
sdm::DisplayBuiltIn::SendDisplayConfigs()
sdm::DisplayBuiltIn::SetAlternateDisplayConfig(unsigned int*)
sdm::DisplayBuiltIn::StartTvmServices()
sdm::DisplayBuiltIn::CreateServiceManager()
sdm::DisplayBuiltIn::StartVmFileServiceAndExportFiles()
sdm::DisplayBuiltIn::HandleTvmServiceEvent(sdm::TvmServiceCbEvent const&)
sdm::DisplayBuiltIn::ExportDemuraFiles()
sdm::DisplayBuiltIn::ExportABCFiles()
sdm::DisplayBase::MMRMEvent(unsigned int)
sdm::DisplayBuiltIn::MMRMEvent(unsigned int)
```

`DisplayBase::HandleSecureEvent()` is secure-display/TUI state gating and
bookkeeping. Its stock strings include:

```text
DisplayBase::%s: Secure event %d for display %d-%d
DisplayBase::%s: Can't enable vsync when display %d-%d is powered off or SecureDisplay/TUI in progress
DisplayBase::%s: Cannot start TUI session when display state is %d or pending_power_state %d or panel mode is changed; current panel mode = %d, panel mode during bootup = %d
```

The built-in wrapper adds demura/display bookkeeping rather than a new local
DRM packet. `DisplayBuiltIn::HandleSecureEvent()` tail-calls the base handler;
on the successful secure branch it updates demura interface status and
CompManager demura state. `PostHandleSecureEvent(3)` reads the current panel
brightness through the DPU interface, calls the already-closed backlight-event
path, calls `SendDisplayConfigs()`, checks CompManager demura status, and may
disable the demura interface. `PostHandleSecureEvent(4)` dispatches through the
existing core/service callback pointer. None of these blocks builds a
connector/CRTC/plane property payload, DCS command list, selected RM69260
packet sequence, or lower frame-accounting latch.

`SendDisplayConfigs()` builds a small display-config payload from current SDM
state and DPU config readout. If correction-layer state is enabled, it runs
`SetupCorrectionLayer()` first, then sends the config through the display
service interface and logs only `Failed to send display config, error = %d` on
failure. This is metadata export to the service side of the secure/TVM branch.
It is not a DRM atomic commit, DSI command replay, or physical-panel enable
side effect.

`SetAlternateDisplayConfig(unsigned int*)` is bounded mode/config bookkeeping.
It locks the display and commit mutexes, waits for the commit thread to go idle,
returns `10` on a null pointer, calls the DPU `SetAlternateDisplayConfig`
virtual method, then calls `UpdateDisplayModeParams()` and clears the same SDM
mode-dirty byte used by other display-mode helpers. Existing mode-transition
and display-state closures already bound this class: plain mode/config changes
have accepted and remained dark unless source names a lower selected-RM side
effect.

`StartTvmServices()` is a service-start wrapper. It gates on TVM/demura feature
state, sleeps five seconds, calls `CreateServiceManager()`, calls
`StartVmFileServiceAndExportFiles()`, then creates and starts another TVM
service object from the current display state. The stock strings are service
manager failures and starts:

```text
DisplayBuiltIn::%s: Failed to create servicemanager, ret %d
DisplayBuiltIn::%s: Failed to get Tvm Service Manager intf
DisplayBuiltIn::%s: Failed to init Tvm Service Manager intf
DisplayBuiltIn::%s: Failed to start VmFileTransferService and export files, ret %d
StartTvmServices
```

`CreateServiceManager()` uses the factory pointer at `DisplayBuiltIn+0x838` to
create the service-manager object. If the VM-file-transfer side is missing, it
loads `GetVmFileXferClientFactIntfExtn` and creates the extra client factory.
The failure strings are factory and client initialization failures:

```text
DisplayBuiltIn::%s: Failed to get VmFileXferClient factory extn
DisplayBuiltIn::%s: Failed to create VmFileXferClient
DisplayBuiltIn::%s: Created VmFileXferClient
DisplayBuiltIn::%s: Failed to init VmFileXferClient ret %d
GetVmFileXferClientFactIntfExtn
```

`StartVmFileServiceAndExportFiles()` starts the VM file transfer service via the
client interface, optionally exports demura files, always attempts ABC export,
and then starts the secondary service object. Its stock strings are:

```text
DisplayBuiltIn::%s: Failed to start VmFileTransferService, ret %d
DisplayBuiltIn::%s: Started kStartVmFileTransferService
DisplayBuiltIn::%s: Failed to export demura files, error %d
DisplayBuiltIn::%s: Failed to export ABC files, error %d
```

`ExportDemuraFiles()` is the same demura-file interface closed by the demura
service/plugin review: file discovery/export for demura calibration, not a
selected-RM display-start primitive. `ExportABCFiles()` is likewise gated by
ABC support/enable state and uses the ABC/correction interface to export
`PictureQuality` data. Prior AIQE/ABC and demura closures already show those
feature surfaces lack a stock-generated RM69260 payload in the selected boot
path.

`HandleTvmServiceEvent()` logs the TVM callback event id. Nonzero events only
log and return. Event `0` tears down the cached service object and calls
`StartVmFileServiceAndExportFiles()` again. `Notify()` simply launches that
handler on a detached pthread. This is service restart plumbing, not a display
pipeline side effect below the accepted KMS/DSI/vblank path.

`DisplayBuiltIn::MMRMEvent()` is a thin logging wrapper around
`DisplayBase::MMRMEvent()`. `DisplayBase::MMRMEvent()` records an updated MMRM
request, compares the request to the global ceiling, stores the requested clock
state, clears the SDM mode-dirty byte, and calls the same core/service callback
family used by other display bookkeeping. The related strings are:

```text
vendor.display.mmrm_floor_vote
DisplayBase::%s: Handling updated MMRM request
DisplayBase::%s: MMRM state has been updated, clk requested=%u
```

This is clock-vote/performance accounting. It does not generate a selected
panel packet or a new first-frame DRM side effect. Prior Silver/Clear evidence
already shows RM engines, Cesta votes, DSI kickoff, command-DMA wait/ISR, CRTC
frame-event work, and generic vblank delivery can all be present while
`num_bl_frames`, sustained FPS/frame count, command-DMA line/frame progress,
panel brightness, and physical text remain absent.

Retained stock/probe searches did not find the secure/TUI, TVM
file-transfer/service, display-config-export, alternate-display-config, or MMRM
strings as logcat evidence naming a generated display-start payload. An
all-file exact search for the most specific service strings also returned no
retained evidence hits outside the extracted binary surface.

## Decision

Do not queue Silver phone runs whose only new variable is a secure-display/TUI
transition, `HandleSecureEvent()`, `PostHandleSecureEvent()`,
`SendDisplayConfigs()`, `SetAlternateDisplayConfig()`, `StartTvmServices()`,
`CreateServiceManager()`, `StartVmFileServiceAndExportFiles()`,
`HandleTvmServiceEvent()`, VM file-transfer client startup/restart, demura/ABC
file export, or `vendor.display.mmrm_floor_vote` / `MMRMEvent()`.

These paths reduce to secure-state bookkeeping, mode/config metadata export,
feature-file/service export, service lifecycle management, and MMRM
clock-vote accounting. They do not add a selected RM69260 DSI command, DRM
atomic payload, bridge callback, panel brightness side effect, or lower
frame-accounting latch beyond families already tested or statically closed.

Reopen only if source or retained stock logs name a concrete generated payload
from this branch that acts below the accepted first-frame 120 KMS/DSI/vblank
path and is tied to `num_bl_frames`, panel brightness, command-DMA line/frame
progress, sustained measured FPS/frame count, or visible text.

## Next

N-SILVER remains source-only while the operator is unavailable. The next useful
unattended work is another narrow source/log reduction only if it names a
specific selected-RM side effect; no Silver phone run is queued from this
branch.
