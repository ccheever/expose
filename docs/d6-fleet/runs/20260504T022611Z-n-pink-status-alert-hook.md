# 20260504T022611Z N-PINK Status Alert Hook

Lane: `N-PINK`
Attention: unattended read-only polling
Status: ready

## Purpose

Add an opt-in `--status-change-command` hook to
`scripts/watch-n-pink-lane-status.sh`. The hook runs only after the read-only
watcher sees either a lane status change or matching volatile-run drill/zip
evidence. It receives `N_PINK_*` environment variables with the current status
file, audit result, Windows poller count, and volatile evidence counts/paths.

This does not change the watcher safety boundary: the watcher still runs no
`adb`, `fastboot`, flash, reboot, or phone probe.

## Verification

```sh
bash -n scripts/watch-n-pink-lane-status.sh
scripts/watch-n-pink-lane-status.sh --help
scripts/watch-n-pink-lane-status.sh \
  --interval-seconds 0 \
  --max-iterations 1 \
  --baseline-status FORCE_STATUS_CHANGE \
  --status-change-command 'test "$N_PINK_WATCH_RESULT" = STATUS_CHANGED && test -n "$N_PINK_STATUS_FILE" && test -f "$N_PINK_STATUS_FILE"'
```

Forced status-change output:

```text
iteration=1
checker_rc=0
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
status_change_command_rc=0
```

## Use

Example local alert:

```sh
scripts/watch-n-pink-lane-status.sh \
  --status-change-command 'say "N Pink evidence is ready. Check the status file."'
```
