# P-MUSTANG unattended blocker reason

Time: 2026-05-04T23:29:30Z
Lane: P-MUSTANG / Porcelain
Agent: Codex P-MUSTANG
Attention class: no-device / unattended

## Summary

Porcelain remains blocked for phone work while the operator is asleep and
P-GREEN holds the shared Pixel/operator resources. No P-MUSTANG ADB, fastboot,
hub, board, lock, or phone path was used.

The useful host-side work was to make the Porcelain blocker surface explicit:
`scripts/summarize-p-mustang-018-blocker.sh` now emits a direct
`blocker_reason` and `safe_unattended_action`, and the wake-up packet,
build-machine wrapper, freshness checker, and fixtures carry those fields.

Current live summary:

```text
lane_status=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
blocker_reason=blocked_by_other_lane_claims_or_locks
safe_unattended_action=keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet
other_lane_claim_holders=P-GREEN
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
```

## Artifacts

- Commit: `32178cedbc606582617d856eb2c8980f6fe7b0c6`
- Current blocker summary:
  `/tmp/p-mustang-blocker-32178ce-after-dryrun.txt`
- Current no-device status:
  `/tmp/p-mustang-status-32178ce-after-dryrun.txt`
- Current build-machine wake-up wrapper:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T232746Z/local-wrapper-summary.txt`
- Current build-machine 018 dry-run mirror:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T232845Z/summary.txt`
- One-iteration watcher smoke:
  `/tmp/p-mustang-32178ce-watch/20260504T232930Z/p-mustang-018-blocker-summary-20260504T232930Z.txt`

## Verification

- `bash -n` passed for the changed scripts/tests.
- Focused tests passed:
  - `scripts/test-p-mustang-018-blocker-summary.sh`
  - `scripts/test-p-mustang-018-wakeup-packet.sh`
  - `scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
  - `scripts/test-p-mustang-018-wakeup-packet-current.sh`
- Full P-MUSTANG script suite passed:
  `for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t" || exit $?; done`
- Build-machine wake-up wrapper refreshed with `--sync-remote` and returned
  `REMOTE_PACKET_BLOCKED` with `local_packet_freshness_result=CURRENT`.
- Authoritative build-machine 018 dry-run refreshed and mirrored locally:
  `result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE`,
  `gate_gap_count=0`, `source_ref=32178cedbc606582617d856eb2c8980f6fe7b0c6`.

## Next

Keep Porcelain stock while the operator is away. When P-GREEN releases the
shared Pixel resources and the operator is present, regenerate the wake-up
packet, print the claim plan, create matching lock owner files with the current
`source_ref`, and require
`mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE` before
running the attended launcher.
