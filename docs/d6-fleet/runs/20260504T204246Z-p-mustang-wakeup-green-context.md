# P-MUSTANG Wake-Up Packet Green 018 Context

**Date:** 2026-05-04T20:42:46Z  
**Lane:** P-MUSTANG / Porcelain `58160DLCQ001ZL`  
**Attention class:** Unattended / no-device  
**Author:** Codex P-MUSTANG

## Summary

Porcelain remains blocked from D6 by the attended 018 module-bind audit and D6
manifest gaps. While the operator is unavailable, the useful no-device work was
to make the next wake-up packets carry the Green 018 context that the status
checker already computes.

The P-MUSTANG wake-up packet now copies the latest Green 018 summary fields into
`summary.txt`, including result, gate gaps, age, stale flag, stale threshold,
review presence, review freshness, selected probe/artifact hashes, and the next
review recommendation. The build-machine wrapper mirrors the same values with a
`remote_green_module_bind_audit_018_*` prefix.

Follow-up: the wake-up freshness checker now normalizes those remote Green
fields for both build-machine wrapper summaries and authoritative packet
fallbacks, and `check-p-mustang-lane-status.sh` exposes them under
`mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_*`. This
lets local Porcelain status show the authoritative remote Green 018 stale/review
signal alongside the local Green mirror fields.

This is passive visibility only. It does not authorize a phone run, edit board
rows, create locks, run `adb`/`fastboot`, or touch another lane's artifacts.

## Why

Local packet consumers can lag the authoritative build-machine view of Green's
018 artifacts. Carrying the authoritative Green context through Porcelain's
packet path makes it clear whether Green's latest 018 signal is current, stale,
or awaiting review before Porcelain tries to reason about the shared D6 path.

## Verification

```text
bash -n scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
bash -n scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-attended-preflight.sh
scripts/test-p-mustang-018-wakeup-packet.sh
scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
scripts/test-p-mustang-018-wakeup-packet-current.sh
scripts/test-p-mustang-018-attended-preflight.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t" || exit $?; done
```

All passed.
