# 20260504T095228Z N-SILVER Stock-Log SDM Surface Audit

Lane: `N-SILVER`
Attention: unattended
Status: source/log review only
Classification: display blocker refinement / no phone run

## Purpose

Audit noisy stock/retained SDM log surfaces after the NullCommit/PowerOn closure
to decide whether any remaining log family names a concrete N-SILVER display
payload below the accepted RM69260 first-frame 120 path.

No phone command was run. The shared build-machine ADB/Fastboot resources were
claimed by another lane, and N-SILVER has no named display run queued.

## Commands

The useful reducers were:

```sh
rg --no-filename -g '*logcat*' '[A-Z] SDM     : ' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro \
  | sed -E 's/^.*[A-Z] SDM     : //' \
  | sort | uniq -c | sort -nr | head -160

rg --no-filename -g '*logcat*' \
  'DRMPanelFeatureMgr::MarkForNullCommit|HWDeviceDRM::NullCommit|DisplayBase::SetDisplayState|DisplayBase::PostSetDisplayState|SetupConcurrentWriteback|GetSupportedBitClkRate|SetDisplaySwitchMode|UpdateMixerAttributes' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro \
  | sed -E 's/^.*SDM     : //' \
  | sort | uniq -c | sort -nr | head -120

rg -l 'HWEventsDRM::HandlePanelDead|ConcurrencyMgr::PerformDisplayPowerReset' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro -g '*logcat*'
```

## Findings

The dominant stock SDM messages are already-classified surfaces:

- `HWDeviceDRM::SetupConcurrentWriteback: Tear down the Concurrent Writeback topology`
  appears thousands of times and is already closed as writeback-connector CRTC
  cleanup, not a selected-RM panel enable.
- `DRMPanelFeatureMgr::MarkForNullCommit: Marked 8/20 for null commit`,
  `HWDeviceDRM::NullCommit: Null commit succeeded`, and
  `DisplayBase::SetDisplayState` / `PostSetDisplayState` are the same
  null-commit and display-state families closed by Silver/Clear fence, reset,
  pre-disable/off-on, and NullCommit/PowerOn evidence.
- `HWDeviceDRM::GetSupportedBitClkRate: Requested rate not supported: 0`,
  `SetDisplaySwitchMode: update normal_mode_index_ = 0`, and
  `UpdateMixerAttributes: Mixer WxH 1260x2800-1 for Peripheral` map to the
  already-closed dynamic-bitclk, DFPS/mode-switch, and KMS geometry families.
- `CPUHint::ReqHint: Failed to send SDM's tid:*` is a scheduler/perf hint
  failure surface, not a DRM/panel payload.

The only apparently fresh family was:

```text
HWEventsDRM::HandlePanelDead: Received panel dead event
ConcurrencyMgr::PerformDisplayPowerReset: Powering off display = 0
ConcurrencyMgr::PerformDisplayPowerReset: Setting display 0 to mode = 2
```

That family appears only in:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T001233Z/logcat-filtered.txt
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T001233Z/logcat-all.txt
```

The local context is not a new successful display-start sequence. It is repeated
ESD/status failure and recovery:

```text
[qcom,mdss_dsi_vtdr6130_fhd_plus_cmd] read status failed on master,rc=-22
[msm-dsi-error]: TE check failed
[sde error]esd check failed report PANEL_DEAD conn_id: 62 enc_id: 61
ConcurrencyMgr::PerformDisplayPowerReset: Powering off display = 0
SDMDisplay::SetPowerMode: display = 0, mode = 0
DisplayBase::SetDisplayState: Set state = 0, display 16777278-0, teardown = 1
DRMPanelFeatureMgr::MarkForNullCommit: Marked 8 for null commit
DRMPanelFeatureMgr::MarkForNullCommit: Marked 20 for null commit
HWDeviceDRM::NullCommit: Null commit succeeded crtc=166
ConcurrencyMgr::PerformDisplayPowerReset: Setting display 0 to mode = 2
SDMDisplay::SetPowerMode: display = 0, mode = 2
DisplayBase::SetDisplayState: Set state = 1, display 16777278-0, teardown = 0
HWDeviceDRM::NullCommit: Null commit succeeded crtc=166
```

Existing source/static closures already cover both halves:

- `20260504T005654Z-n-silver-esd-panel-status-static.md` maps selected RM ESD
  status to a diagnostic DCS `0x0a` health check and `panel_dead` failure
  reporting.
- `20260504T011600Z-n-silver-sdm-display-state-static.md` maps
  display-power reset to a process-global latch around SDM display-state and
  null-commit maintenance.

## Interpretation

The stock-log audit does not name a generated lower display-start payload. The
`panel_dead` loop is failure recovery: status/TE failure, panel-dead report,
power off, MarkForNullCommit ids 8/20, NullCommit, and power back to mode 2.
That sequence reinforces the existing ESD and display-state closures; it does
not explain how to move the accepted RM69260 first-frame 120 path from
KMS/DSI/vblank/frame-event activity into sustained `num_bl_frames`, measured
FPS, command-DMA frame accounting, panel brightness, or visible text.

## Next Action

Do not queue a Silver phone run from stock SDM log strings alone. Reopen this
family only if a later stock trace or source decode names a concrete generated
selected-RM payload or a lower frame-accounting/panel-backlight side effect
beyond ESD failure reporting, display-state off/on, null-commit masks, CWB
teardown, dynamic-bitclk rejection, and mode/mixer bookkeeping.
