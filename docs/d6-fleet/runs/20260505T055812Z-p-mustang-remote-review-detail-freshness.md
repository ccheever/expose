# P-MUSTANG Remote Review Detail Freshness

Date: 2026-05-05T05:58:12Z

Lane: P-MUSTANG / Pixel 10 Pro XL Porcelain `mustang` / serial `58160DLCQ001ZL`

Attention class: source-only, no-device

## Context

Porcelain is still blocked on the attended 018 module/bind audit. The operator
is unavailable, so no P-MUSTANG phone commands, ADB/fastboot probes, cable
checks, board edits, lock creation, or `say` alerts were run.

The previous wrapper propagation fix made Green-derived chain hints visible in
local status. A related future handoff path still had a blind spot: if a
build-machine wake-up wrapper carries a remote P-MUSTANG post-018 review packet,
the freshness checker preserved only the role-switch booleans and dropped the
retained review detail fields.

## Change

The build-machine wrapper and freshness checker now retain the remote
P-MUSTANG review-packet details needed for the conditional 018 successor:

- deferred-probe detail
- deferred-probe chain hint and status
- waiting-supplier paths and active detail
- role-switch waiting detail and device links
- generic device-link detail
- DP-altmode detail

This does not authorize a phone run. It keeps a future post-018 review packet
intact when the Mac-side wake-up/freshness path is the artifact an operator or
next agent reads first.

## Validation

No-device validation passed for:

- `bash -n scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/test-p-mustang-018-wakeup-packet-current.sh`
- `scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/test-p-mustang-018-attended-preflight.sh`
- `scripts/test-p-mustang-018-wakeup-packet.sh`
- `scripts/test-p-mustang-018-blocker-summary.sh`
- `git diff --check`
