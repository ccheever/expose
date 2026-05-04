# 20260504T100634Z N-SILVER Sync-Wait Timeout Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/log review only
Classification: display blocker refinement / no phone run

## Purpose

Classify the repeated stock/pre-run SDM timeout family:

```text
HWCBufferSyncHandler::SyncWait: sync_wait fd = ..., timeout = 1000 ms, err = 62 : Timer expired
DisplayBase::PerformHwCommit: sync_wait error errno = 62, desc = Timer expired
```

This looks tempting because N-SILVER still lacks sustained lower display
signals after accepted DRM/KMS/DSI commits. The question is whether the timeout
names a fresh selected-RM panel-start side effect or only a higher-level fence
wait surface already covered by the PowerOn/SyncPoints/CWB closures.

No phone command was run. The shared build-machine ADB/Fastboot path was
actively claimed by P-LAVENDER, and the user reported Lavender was at the
bootloader.

## Inputs

- Stock-state log snippets:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T055835Z/logcat-hardware-snippets.txt`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T060951Z/logcat-hardware-snippets.txt`
- Retained pre-run Android logcats under
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/`,
  `windows-persistent-boot-drills/`, `windows-init-boot-drills/`, and
  `pink-windows-bench-review/`
- Vendor display libraries from
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/`
- Existing closures:
  `docs/d6-fleet/runs/20260504T084440Z-n-silver-syncpoints-fence-static.md`
  and
  `docs/d6-fleet/runs/20260504T090459Z-n-silver-cwb-teardown-static.md`

Useful reducers:

```sh
rg -n 'sync_wait fd|PerformHwCommit: sync_wait error|HWCBufferSyncHandler::SyncWait|errno = 62|Timer expired' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence

rg -l 'DisplayBase::PerformHwCommit: sync_wait error errno = 62' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro -g '*logcat*'

objdump -TC \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so \
  | rg 'DisplayBase::PerformHwCommit|WaitForCompletionAsync|CacheRetireFence|HandlePendingVSyncEnable|CommitThread|Fence::Wait'
```

## Findings

The timeout appears in normal retained stock-state logs, not only in failed D6
probes. In both `20260428T055835Z` and `20260428T060951Z` hardware snippets,
visible Android logs:

```text
DisplayBase::PerformHwCommit: sync_wait error errno = 62, desc = Timer expired
HWDeviceDRM::SetupConcurrentWriteback: Tear down the Concurrent Writeback topology
```

The local context is ordinary Android activity: Wi-Fi/default-network updates
before the timeout, then screen-off/AOD brightness handling shortly afterward.
The corresponding full pre-run logcats also show the caller-side line:

```text
HWCBufferSyncHandler::SyncWait: sync_wait fd = 49/50, timeout = 1000 ms, err = 62 : Timer expired
DisplayBase::PerformHwCommit: sync_wait error errno = 62, desc = Timer expired
HWDeviceDRM::SetupConcurrentWriteback: Tear down the Concurrent Writeback topology
```

The same `DisplayBase::PerformHwCommit` timeout appears once in many retained
pre-run Android logs, including early Pink Windows persistent/fastboot/initboot
captures and later N-PINK keyboard-shell pre-logcats. Some repeated N-PINK
modefix reviews show five occurrences in a pre-logcat, still before the D6
payload under test. That distribution makes it a stock Android compositor/fence
timeout family, not a candidate uniquely associated with the stage0
first-frame path.

Static vendor-library inspection matches that interpretation. `libsdmcore.so`
SHA-256 `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
exports `sdm::DisplayBase::PerformHwCommit`,
`sdm::DisplayBase::CommitThread`,
`sdm::DisplayBase::WaitForCompletionAsync`,
`sdm::DisplayBase::CacheRetireFence`, and
`sdm::DisplayBase::HandlePendingVSyncEnable`, and imports
`sdm::Fence::Wait(...)`. Its strings include the exact
`DisplayBase::%s: sync_wait error errno = %d, desc = %s` format plus cached
retire-fence and last-retire-fence diagnostics. `libsdmclient.so` has a
parallel `SDMDisplay::%s: sync_wait error errno = %d, desc = %s` format and
exports `SDMDisplay::WaitOnPreviousFence`, `RetrieveFences`,
`CommitOrPrepare`, and `PostCommitLayerStack`.

No inspected timeout source names a generated connector `62`, CRTC `164`,
plane `86`, RM69260 panel command, DSI timing operation, backlight side effect,
or vendor frame-accounting latch. The stock-state examples are immediately
followed by the already-closed CWB teardown family, and the underlying wait
surface overlaps the already-closed stock PowerOn fence and SyncPoints branch.

## Decision

Close N-SILVER runs whose only new variable is reproducing, delaying, masking,
or otherwise mimicking `HWCBufferSyncHandler::SyncWait` /
`DisplayBase::PerformHwCommit` `sync_wait errno=62` timeouts.

Reopen only if a later source pass ties a specific timeout callsite to a
generated selected-RM physical-display payload or to a lower frame-accounting
side effect that differs from the already-tested signaled PowerOn fences,
invalid minimal SyncPoints payload, and writeback-connector CWB teardown.

## Next

N-SILVER remains source-only while the shared build-machine transport is
occupied. The display blocker is still below accepted KMS/DSI/RM liveness:
the missing proof is sustained `num_bl_frames`, userspace `VSYNC`, measured
FPS/frame count, command-DMA frame progress, panel brightness, or visible text.
