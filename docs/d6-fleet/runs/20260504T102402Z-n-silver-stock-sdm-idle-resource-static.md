# 20260504T102402Z N-SILVER Stock SDM Idle/Resource Residual Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/log review only
Classification: display blocker refinement / no phone run

## Purpose

Close the remaining stock SDM log surfaces that were not worth a Silver phone
run after the CWB, sync-wait, display-state, mode, and idle-PC closures:
video-panel idle timeout, cached retire-fence steady-state waits, display-config
finalization, refresh-before-off/display-switch bookkeeping, and resource
allocator bandwidth/pipe logs.

No phone command was run. N-SILVER remained source-only.

## Inputs

- Retained stock logs under:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/`,
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/`,
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state/`
- Stock SDM core library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
  SHA-256 `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- Existing N-SILVER closures:
  `docs/d6-fleet/runs/20260504T011032Z-n-silver-sdm-dpps-static.md`,
  `docs/d6-fleet/runs/20260504T011600Z-n-silver-sdm-display-state-static.md`,
  `docs/d6-fleet/runs/20260504T084440Z-n-silver-syncpoints-fence-static.md`,
  `docs/d6-fleet/runs/20260504T090459Z-n-silver-cwb-teardown-static.md`,
  `docs/d6-fleet/runs/20260504T091334Z-n-silver-mode-transition-crosslane-closure.md`,
  `docs/d6-fleet/runs/20260504T091702Z-n-silver-idlepc-autorefresh-crosslane-closure.md`,
  and
  `docs/d6-fleet/runs/20260504T100634Z-n-silver-syncwait-timeout-static.md`

Useful reducers:

```sh
rg --no-filename -g '*logcat*' '[A-Z] SDM     : ' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state \
  | sed -E 's/^.*[A-Z] SDM     : //' \
  | sort | uniq -c | sort -nr | head -220

rg -n 'Received Idle Timeout|Wait for cached retire fence|Cached retire fence|SetMaxBandwidthMode|CalculatePipeNumToDedicate' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state

strings /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so \
  | rg -n -C 2 'Received Idle Timeout|cached retire fence|SetMaxBandwidthMode|CalculatePipeNumToDedicate|IdlePowerCollapse|PerformSelfRefresh|Self-Refresh|SelfRefresh'
```

## Findings

The reduced stock SDM list is now well-classified. In the retained stock-state,
stock-display-oracle, and stock-hub captures, the highest-count SDM lines are:

- `HWDeviceDRM::SetupConcurrentWriteback: Tear down the Concurrent Writeback topology`
- `DisplayBase::CommitThread: Received Idle Timeout, panel: video, timeout: 70000 us`
- `HWDeviceDRM::NullCommit: Null commit succeeded crtc=164`
- `DisplayBase::WaitForCompletion: Wait for cached retire fence to be in steady state`
- `DisplayBase::WaitForCompletion: Cached retire fence is in ready state`
- `HWDeviceDRM::UpdateMixerAttributes: Mixer WxH 1260x2800-1 for Peripheral`
- `HWDeviceDRM::GetSupportedBitClkRate: Requested rate not supported: 0`
- `SDMDisplay::FinalizeDisplayConfig: Active configuration changed ...`
- `HWDeviceDRM::SetRefreshBeforeOff: SetRefreshBeforeOff index 0, current_mode_index_ 4`
- `HWDeviceDRM::SetDisplaySwitchMode: update normal_mode_index_ = 0`
- `ResourceImpl::SetMaxBandwidthMode` / `ResourceAlloc::SetMaxBandwidthMode`
- `PipeAllocSdma2::CalculatePipeNumToDedicate: num_vig: 0, num_dma: 1`

Those lines are normal visible-stock bookkeeping, not a generated panel-start
payload. The `Idle Timeout` line appears repeatedly in the visible stock display
oracle with the panel already working, and the CWB closure already records it as
the lead-in to writeback cleanup. Static `libsdmcore.so` strings and the earlier
DPPS closure map `IdleTimeout`, `IdlePowerCollapse`, self-refresh, and
idle-power-control paths to idle/policy maintenance. Retained Clear/Silver runs
already closed `autorefresh`, `idle_pc_state`, broad self-refresh, and
idle-power-collapse variants as accepted or source-bounded but insufficient.

The cached retire-fence lines are likewise a normal wait surface. The SyncPoints
and sync-wait closures already cover signaled PowerOn fences, connector
`RETIRE_FENCE`, CRTC `OUT_FENCE_PTR`, the invalid minimal
`output_fence_offset` payload, and generic `Fence::Wait` / cached retire-fence
plumbing. The stock line does not add a selected-RM connector/CRTC payload.

The display-config and switch-mode lines are mode bookkeeping. The display-state
static closure maps `SetDisplayMode`, `SetRefreshRate`, `FinalizeDisplayConfig`,
`SetDisplaySwitchMode`, `SetRefreshBeforeOff`, and related pending-state logs to
DPU mode/DFPS or off-transition maintenance. Cross-lane evidence already closes
144-to-120 transitions, first-frame 144, first-frame 60, Android-active 60 Hz,
and broad DFPS/postkickoff-error probes.

The resource allocator residuals are also not fresh display-start commands.
`SetMaxBandwidthMode` and `PipeAllocSdma2::CalculatePipeNumToDedicate` describe
resource allocation and bandwidth/pipe accounting. They do not name a payload
for connector `62`, CRTC `164`, plane `86`, or the selected RM69260 panel. Prior
first-frame evidence already showed RM engines, Cesta votes, DSI clocks, and
command-DMA line movement while the lower D6 proof stayed dark, so log-only
bandwidth/pipe allocator strings do not reopen the resource path.

## Decision

Close N-SILVER runs whose only new variable is replaying or mimicking stock SDM
`Idle Timeout`, cached retire-fence steady-state waits, display-config finalize
logs, `SetRefreshBeforeOff`, `SetDisplaySwitchMode`, `SetMaxBandwidthMode`, or
`PipeAllocSdma2::CalculatePipeNumToDedicate`.

Reopen only if source or stock logs name a generated selected-RM payload from
one of these paths that differs from the already-tested idle, fence, mode,
writeback, and resource-liveness evidence and ties directly to lower
frame/backlight accounting.

## Next

N-SILVER remains source-only. The remaining useful source work must name a
specific panel/video accounting side effect below the accepted KMS latch, DSI
kickoff/wait, Cesta/resource votes, and CRTC frame-event delivery.
