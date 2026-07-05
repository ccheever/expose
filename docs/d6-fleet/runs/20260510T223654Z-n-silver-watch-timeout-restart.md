# 20260510T223654Z N-SILVER Watch Timeout Restart

Lane: `N-SILVER`
Host: `build-machine`
Status root: `/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch`
Trigger root: `/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger`

## Timeout Boundary

The original low-level-aware passive-trigger watcher reached its configured
`96/96` iterations. A read-only summary at `2026-05-10T22:32:49Z` reported:

```text
watcher_pid=3675260
watcher_count=0
continuation_count=0
trigger_file_count=1
progress_timestamp_utc=20260510T212617Z
iteration=96
max_iterations=96
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
continuation_result=NO_CONTINUATION_FOR_FINAL_RESULT
```

The terminal handler artifact was not a passive inventory capture:

```text
handler_summary=/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger/20260510T212617Z/handler-summary.txt
handler_result=NO_PASSIVE_INVENTORY_FOR_STATUS
handler_exit_status=3
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
```

This was a watcher lifecycle issue, not a Silver transport recovery. The running
watcher had been launched before the local watcher summary was hardened to write
`final_result=BASELINE_TIMEOUT`, so the continuation supervisor saw a missing
final result and did not restart.

## Restart

Staged the current watcher/start/continuation/summarizer scripts to
build-machine and started exactly one replacement watcher:

```text
watcher_pid=3743033
already_running=no
pid_file=/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch/watcher.pid
```

Started the replacement continuation supervisor:

```text
continuation_pid=3743697
```

## First Replacement Poll

Read-only summary at `2026-05-10T22:36:54Z`:

```text
watcher_pid=3743033
watcher_count=1
continuation_count=1
trigger_file_count=1
trigger_dir_count=1
handler_summary_count=1
passive_inventory_dir_count=0
last_handler_result=NO_PASSIVE_INVENTORY_FOR_STATUS
last_handler_exit_status=3
watcher_started_utc=20260510T223623Z
progress_timestamp_utc=20260510T223624Z
iteration=1
max_iterations=96
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
continuation_after_pid=3743033
```

## Interpretation

N-SILVER remains absent from ADB, fastboot, and relevant low-level USB
identities. The Cynthion path remains present and guarded. The unattended watch
is active again with a single watcher and a single continuation supervisor. No
Silver phone commands, reboots, fastboot boots, display probes, rootfs writes,
Packetry captures, or Cynthion bitstream switches were run.

## Continuation Hardening

After the replacement was live, `scripts/continue-n-silver-passive-trigger-watch.sh`
was hardened so future supervisors record the watched run directory and inspect
that run's own `summary.txt` instead of relying only on `latest/summary.txt`.
If an older completed summary lacks `final_result`, the continuation can infer a
baseline timeout from the completed run's `progress.txt` when `iteration` equals
`max_iterations` and the progress lane status still equals the summary baseline.

A synthetic dry-run test for the legacy missing-`final_result` case reported:

```text
completed_final_result_inferred=yes
completed_final_result=BASELINE_TIMEOUT
completed_progress_iteration=96
completed_progress_lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
result=DRY_RUN_WOULD_LAUNCH_CONTINUATION
exit_status=0
```

The updated continuation script was staged to build-machine. The old replacement
supervisor PID `3743697` was replaced with hardened supervisor PID `3747836`;
watcher PID `3743033` was left running.

Read-only summary at `2026-05-10T23:02:12Z`:

```text
watcher_pid=3743033
watcher_count=1
continuation_count=1
passive_inventory_dir_count=0
watcher_started_utc=20260510T223623Z
progress_timestamp_utc=20260510T230129Z
iteration=6
max_iterations=96
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
continuation_after_pid=3743033
```

## Validation

Local validation after the continuation hardening passed:

```text
git diff --check: pass
bash -n watcher/start/continuation/summarizer/status/passive-inventory/audit scripts: pass
```

Read-only build-machine summary at `2026-05-10T23:35:01Z` still showed one
watcher and one continuation supervisor:

```text
watcher_pid=3743033
watcher_count=1
continuation_count=1
passive_inventory_dir_count=0
progress_timestamp_utc=20260510T233135Z
iteration=12
max_iterations=96
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
```

The local N-SILVER D6 completion audit remains expected-negative:

```text
pass_count=4
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

## Summary Handoff Fields

`scripts/summarize-n-silver-watch-status.sh` now also reports
`watch_coverage` and `remaining_iterations` so the handoff distinguishes an
active watcher from a stopped one without deriving it from process counts.

Live build-machine summary at `2026-05-11T00:24:14Z`:

```text
watcher_pid=3743033
watcher_count=1
continuation_count=1
watch_coverage=active
iteration=22
max_iterations=96
remaining_iterations=74
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
passive_inventory_dir_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
```
