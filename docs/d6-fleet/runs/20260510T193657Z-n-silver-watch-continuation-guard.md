# 20260510T193657Z N-SILVER Watch Continuation Guard

Lane: `N-SILVER`
Attention: unattended / watcher robustness
Status: Continuation supervisor waiting; no duplicate Cynthion poller

## Context

The low-level-aware passive-trigger watcher was still alive, but by
`2026-05-10T17:55:35Z` it had reached iteration `54` of `96` with the same
blocked baseline:

```text
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
trigger_file_count=0
```

That left only a few hours of unattended coverage. Because duplicate
N-SILVER Cynthion watchers can contend on the selected analyzer, extension
must not start a second active poller.

## Changes

Updated `scripts/start-n-silver-passive-trigger-watch.sh` to check for an
existing watcher before launching. It first scans the process table for a live
`watch-n-silver-cynthion-status.sh` process using the same status root, then
falls back to the PID file check. If either names a live watcher, the launcher
prints `already_running=yes` and exits without starting another watcher.

Added `scripts/continue-n-silver-passive-trigger-watch.sh`. It waits for an
existing watcher PID to exit, inspects the completed watcher summary, and
starts a replacement watcher only when the old run ended with:

```text
final_result=BASELINE_TIMEOUT
```

It does not restart after a status change or checker error.

## Validation

Local validation passed:

```text
bash -n scripts/start-n-silver-passive-trigger-watch.sh \
  scripts/continue-n-silver-passive-trigger-watch.sh
```

Remote validation on build-machine passed after staging both scripts. Running
the launcher while watcher PID `3675260` was active returned:

```text
watcher_pid=3675260
already_running=yes
```

After adding the process-table scan guard, the updated launcher was staged to
build-machine and revalidated; it again returned `already_running=yes` for PID
`3675260`.

Local testing also caught and fixed a default-path bug: when `--status-root`
was overridden without `--pid-file`, the continuation helper's default PID file
still pointed at the original default status root. Both continuation and start
scripts now recompute the default PID file after argument parsing unless
`--pid-file` is explicitly provided. A local no-restart test with a temporary
status root and `final_result=STATUS_CHANGED` now records the expected temp
`pid_file=$status_root/watcher.pid` and exits with:

```text
result=NO_CONTINUATION_FOR_FINAL_RESULT
exit_status=0
```

The corrected scripts were staged again to build-machine and passed `bash -n`;
the launcher still returned `already_running=yes` for PID `3675260`.

Follow-up hardening changed the continuation supervisor to wait only while
`--after-pid` still names a live `watch-n-silver-cynthion-status.sh` command
using the same status root, instead of waiting on numeric PID liveness alone.
That avoids a stale PID or PID-reuse case. Local no-restart testing still
returned `NO_CONTINUATION_FOR_FINAL_RESULT`, and the updated supervisor was
staged to build-machine with `bash -n` passing.

The continuation supervisor was then started:

```text
continuation_pid=3724293
continuation_log=/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch/continuation-supervisor-20260510T193657Z.log
```

Follow-up process check showed the original watcher as the only active
`watch-n-silver-cynthion-status.sh` process, with the continuation supervisor
sleeping separately:

```text
watcher_pid=3675260
continuation_pid=3724293
continuation_ppid=1
```

At `2026-05-10T19:35:55Z`, the original watcher was still on the blocked
baseline at iteration `74`:

```text
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
```

Final validation for this handoff at `2026-05-10T19:50:58Z` showed the same
blocked state at iteration `77`, with continuation supervisor PID `3724293`
still waiting, only one real `watch-n-silver-cynthion-status.sh` process, and
`trigger_file_count=0`.

After the PID-reuse hardening was staged, the old continuation supervisor was
replaced so the live process is definitely running the hardened logic:

```text
old_continuation_pid=3724293
new_continuation_pid=3727724
new_continuation_log=/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch/continuation-supervisor-20260510T195627Z.log
```

The original watcher remained untouched as PID `3675260`. A detach check found
exactly one watcher and one continuation supervisor. Latest watcher progress at
`2026-05-10T19:55:59Z`:

```text
iteration=78
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
```

Final live check before stopping this pass advanced to iteration `79` at
`2026-05-10T20:01:00Z` with the same
`BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY` status and
`trigger_file_count=0`.

A raw artifact inspection at `2026-05-10T20:06:00Z` confirmed that
`lowlevel_usb_relevant_present=no` was not masking an unmatched Android,
Nothing, or Qualcomm row. The low-level inventory contained only:

```text
P-GREEN Pixel 63180DLCQ000AN
Porcelain Pixel 58160DLCQ001ZL
N-SILVER Cynthion 2a3a4adf30c460de
P-GREEN Cynthion 293784df30c460de
JetKVM USB emulation
MediaTek/Quectel wireless device
Realtek fingerprint bridge
xHCI root hubs
```

The D6 completion audit remains expected-negative:

```text
scripts/audit-n-silver-d6-completion.sh --manifest docs/d6-fleet/templates/n-silver-d6-claimed-run.manifest.template
pass_count=4
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

## Interpretation

The current setup extends unattended coverage without increasing Cynthion
claim contention. If N-SILVER appears before timeout, the original watcher
handles the status change and the continuation supervisor will not restart the
watch. If the original watcher reaches baseline timeout unchanged, the
supervisor launches one fresh guarded passive-trigger watcher.
