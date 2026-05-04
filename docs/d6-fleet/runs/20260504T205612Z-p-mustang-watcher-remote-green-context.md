# P-MUSTANG Watcher Remote Green Context

**Date:** 2026-05-04T20:56:12Z  
**Lane:** P-MUSTANG / Porcelain `58160DLCQ001ZL`  
**Attention class:** Unattended / no-device  
**Author:** Codex P-MUSTANG

## Summary

Porcelain remains blocked from D6 by the attended 018 module-bind audit. The
next useful no-device follow-up was to carry the authoritative build-machine
Green 018 context through the P-MUSTANG watchers.

Both watcher scripts now preserve the remote Green 018 fields from
`check-p-mustang-lane-status.sh` in progress files, final summaries, and
status-change environment variables:

```text
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_age_seconds
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_current
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized
```

This keeps an unattended watcher from losing the difference between the local
Green mirror and the authoritative remote Green packet.

## Live Check

One no-device build-machine watcher poll was run without a status-change
command:

```text
scripts/watch-p-mustang-build-machine-status.sh --max-iterations 1 --interval-seconds 0 --status-root /tmp/p-mustang-build-machine-watch-remote-green-test
```

Result:

```text
watch_rc=3
final_result=TIMEOUT_BASELINE_STATUS
final_lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result=MODULE_BIND_AUDIT_018_RUNNING
final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale=yes
final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
```

The poll used SSH and the read-only P-MUSTANG status checker only. It did not
run `adb`, `fastboot`, `say`, board edits, lock writes, cable-dependent probes,
or phone commands.

## Verification

```text
bash -n scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-watcher-source-ref-env.sh
scripts/test-p-mustang-watcher-source-ref-env.sh
```

Both passed.
