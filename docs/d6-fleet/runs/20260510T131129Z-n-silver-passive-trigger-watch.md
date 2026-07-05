# 20260510T131129Z N-SILVER Passive Trigger Watch

Lane: `N-SILVER`
Attention: unattended / read-only watch plus guarded passive inventory trigger
Status: Trigger watcher active; clean restart still matches blocked baseline

## Context

The original watcher can notice when N-SILVER leaves the
`BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY` baseline, but it was started without a
status-change handler. I added a separate guarded handler so a second watcher
can run exactly one safe follow-up if Silver reappears: the serial-pinned
passive inventory wrapper.

## Handler Added

Added `scripts/handle-n-silver-status-change-passive-inventory.sh`.

The handler reads the `N_SILVER_*` environment exported by
`scripts/watch-n-silver-cynthion-status.sh`. It runs
`scripts/capture-n-silver-passive-inventory.sh` only for these lane statuses:

```text
TRANSPORT_ADB_VISIBLE_PASSIVE_INVENTORY_REQUIRED
TRANSPORT_FASTBOOT_VISIBLE_PASSIVE_INVENTORY_REQUIRED
```

For all other status changes it records a summary and exits without phone
commands. Even when the watcher reports a transport-visible status, the passive
inventory wrapper rechecks the actual current ADB/fastboot state before any
serial-pinned ADB shell reads.

## Verification

Local checks passed:

```text
bash -n scripts/handle-n-silver-status-change-passive-inventory.sh
bash -n scripts/capture-n-silver-passive-inventory.sh
bash -n scripts/watch-n-silver-cynthion-status.sh
```

Local non-transport status-change smoke exited without invoking passive
inventory:

```text
result=NO_PASSIVE_INVENTORY_FOR_STATUS
exit_status=3
```

Local transport-visible smoke invoked the passive inventory wrapper, which
rechecked the real current state and stopped because Silver is still absent:

```text
passive_inventory_rc=3
result=TRANSPORT_LOST_BEFORE_PASSIVE_INVENTORY
```

The handler was copied to build-machine and a remote non-transport smoke also
exited without passive inventory:

```text
result=NO_PASSIVE_INVENTORY_FOR_STATUS
exit_status=3
```

## Active Trigger Watch

Started a second build-machine watcher with status root:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch
```

The watcher command includes:

```text
--status-change-command ./scripts/handle-n-silver-status-change-passive-inventory.sh --output-root /home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger
```

Initial remote processes after start:

```text
pid=3670741 parent shell
pid=3670743 /bin/bash ./scripts/watch-n-silver-cynthion-status.sh --status-root /home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch --max-iterations 96 --interval-seconds 300 --status-change-command ./scripts/handle-n-silver-status-change-passive-inventory.sh --output-root /home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger
```

That launch left an extra parent shell, so I added
`scripts/start-n-silver-passive-trigger-watch.sh`, smoke-tested it locally, and
restarted only the passive-trigger watcher on build-machine. The clean launcher
writes:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch/watcher.pid
```

Clean remote process after restart:

```text
pid=3671787
ppid=1
command=/bin/bash /home/ccheever/projects/expose/scripts/watch-n-silver-cynthion-status.sh --status-root /home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch --max-iterations 96 --interval-seconds 300 --status-change-command ./scripts/handle-n-silver-status-change-passive-inventory.sh --output-root /home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger
```

First progress state:

```text
timestamp_utc=20260510T131130Z
watcher_started_utc=20260510T131129Z
iteration=1
checker_rc=3
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
```

Clean-restart first progress state:

```text
timestamp_utc=20260510T131635Z
watcher_started_utc=20260510T131635Z
iteration=1
checker_rc=3
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
```

The original read-only watcher also remained alive:

```text
pid=3666221
latest_iteration=11
latest_timestamp_utc=20260510T131054Z
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
```

## Interpretation

This does not advance N-SILVER to D6. It makes the unattended path safer and
more useful: if Silver transport comes back, the only automatic follow-up is the
already guarded serial-pinned passive inventory. Display probes, reboots,
`fastboot boot`, Cynthion bitstream switches, Packetry captures, and destructive
rootfs work remain blocked until a fresh board handoff.

## Low-Level-Aware Restart

Later update: `scripts/check-n-silver-cynthion-status.sh` now includes
low-level USB identity fields. Restarting the original read-only watcher and
this passive-trigger watcher simultaneously caused the original watcher to hit a
selected-Cynthion dry-run `USBError: [Errno 16] Resource busy`, while the
passive-trigger watcher succeeded. Keep only the passive-trigger watcher active
for N-SILVER unless another watcher is deliberately staggered or Cynthion dry-run
checks are disabled. See
`docs/d6-fleet/runs/20260510T132940Z-n-silver-lowlevel-aware-watcher.md`.
