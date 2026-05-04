# 20260504T022123Z N-PINK Status Watcher

Lane: `N-PINK`
Attention: unattended read-only polling
Status: ready; baseline timeout expected until operator run

## Purpose

Add `scripts/watch-n-pink-lane-status.sh`, a read-only watcher around
`scripts/check-n-pink-lane-status.sh --check-windows`. The watcher polls for a
lane-status change, stale poller, or matching volatile keyboard-shell drill/zip
evidence without running `adb`, `fastboot`, flash, reboot, or a phone probe.

## Verification

```sh
bash -n scripts/check-n-pink-lane-status.sh scripts/watch-n-pink-lane-status.sh
scripts/watch-n-pink-lane-status.sh --help
scripts/watch-n-pink-lane-status.sh --interval-seconds 0 --max-iterations 1
```

The one-iteration run exited `3`, which is the expected baseline timeout while
the attended run has not produced evidence:

```text
iteration=1
checker_rc=0
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status-watch/20260504T022123Z/n-pink-status-20260504T022123Z.txt
watcher_rc=3
```

The status checker also now excludes the watcher itself from local stale-poller
counting.

## Use

Run this while waiting for the attended volatile keyboard-shell run:

```sh
scripts/watch-n-pink-lane-status.sh --interval-seconds 300 --max-iterations 12
```

It exits `0` if the lane status changes or a matching volatile-run drill/zip
appears.
