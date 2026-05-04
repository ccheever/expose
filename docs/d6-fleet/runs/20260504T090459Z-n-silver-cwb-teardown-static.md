# 20260504T090459Z N-SILVER CWB Teardown Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus stock-oracle review
Classification: display blocker refinement; no phone run

## Purpose

Classify the repeated stock Android
`HWDeviceDRM::SetupConcurrentWriteback: Tear down the Concurrent Writeback
topology` log line so N-SILVER does not turn it into another display-start
probe without a physical-panel side effect.

## Inputs

- Stock Android display oracle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T123139Z-clear-stock-sf-sdm-oracle`
- Vendor display DAL:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmdal.so`
  SHA-256 `52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3`
- Vendor DRM shim:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdedrm.so`
  SHA-256 `54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`
- `docs/nothing-phone-4a-pro-display-path-decision.md`
- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`

No phone command was run.

## Findings

The stock oracle confirms visible Android uses the active RM69260 display at
`1260x2800`, `120 Hz`, video-primary topology, full-display ROI, and device
composition. Its filtered display log repeats
`HWDeviceDRM::SetupConcurrentWriteback: Tear down the Concurrent Writeback
topology` after `DisplayBase::CommitThread: Received Idle Timeout` on the
video panel.

Static vendor-library review maps this line to concurrent-writeback cleanup.
`libsdmdal.so` exposes `HWDeviceDRM::SetupConcurrentWriteback`, CWB mode and
dither helpers, CWB capability/config strings, and the teardown log line. The
prior decode in LLP 0120 maps the teardown action to
`DRMAtomicReq::Perform(0x48, cwb_connector, 0)`, where `0x48` is connector
`CRTC_ID`; neighboring connector op `0x40` is `RETIRE_FENCE`.

That means the repeated stock line detaches a writeback connector from a CRTC
after idle timeout. It is not a selected-RM panel-on command, DSI timing hook,
frame-done callback, backlight side effect, or physical display enablement
path. It also does not provide a generated payload for connector `62`, CRTC
`164`, plane `86`, or the RM69260 first-frame foreground tuple.

## Decision

Close N-SILVER runs whose only new variable is CWB teardown, writeback
connector cleanup, `SetupConcurrentWriteback` logging, or CWB capability/table
presence from the stock oracle.

Reopen only if source or stock logs name a generated physical-display payload
from the CWB path that affects the selected RM connector/CRTC rather than a
writeback connector.

## Next

N-SILVER remains source-only. The display blocker is not concurrent writeback
teardown; it remains below accepted KMS/DSI/RM liveness in the panel/video
frame-accounting path.
