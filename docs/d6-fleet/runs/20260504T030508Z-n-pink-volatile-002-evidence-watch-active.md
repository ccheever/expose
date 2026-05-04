# 20260504T030508Z N-PINK Volatile 002 Evidence Watch Active

Lane: `N-PINK`
Attention: unattended / host-only
Status: watcher running / D6 incomplete

## Purpose

Keep N-PINK useful while waiting for the attended volatile keyboard-shell run.
This starts a detached host-only watcher that polls the Windows bench for the
staged `-002` drill directory or evidence zip. If matching evidence appears, it
automatically runs the retained-evidence collector and local reviewer.

This watcher does not run `adb`, `fastboot`, flash, reboot, service tooling, or
any phone probe.

## Watcher

```text
screen_session=28179.npink-volatile-002-watch-20260504T030446Z
run_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status-watch/20260504T030446Z
launch_log=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status-watch-launches/20260504T030446Z-n-pink-volatile-002-evidence-watch.log
collector_log=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-evidence/auto-collector-20260504T030446Z.log
interval_seconds=300
max_iterations=96
```

The hook command is:

```bash
cd /tmp/expose-npink-audit-worktree && scripts/collect-n-pink-volatile-keyboard-evidence.sh --review >>'/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-evidence/auto-collector-20260504T030446Z.log' 2>&1
```

## First Poll

```text
iteration=1
checker_rc=0
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status-watch/20260504T030446Z/n-pink-status-20260504T030446Z.txt
```

## Next

The attended run target remains:

```text
expected_screen=EXPOSE D6 SHELL
expected_input=STATUS; MARK PINKD6; READMARK; DONE
```

If this watcher exits with `VOLATILE_EVIDENCE_AVAILABLE`, inspect the summary,
collector log, copied zip, and review output before updating the D6 manifest.
