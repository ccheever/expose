# 20260504T040926Z N-PINK Volatile SGM 003 Status Watch

Lane: `N-PINK`
Attention: unattended / host-only
Status: watcher running / attended blocked

## Purpose

Retire the stale `-002` evidence watcher after staging `-sgm-003`, launch the
host-only watch/collect/review/intake loop for the new label, and verify the
Windows staged image hash. No `adb`, `fastboot`, flash, reboot, service tool, or
phone probe command was run.

## Watcher

Stopped stale watcher:

```text
28179.npink-volatile-002-watch-20260504T030446Z
```

Started replacement watcher:

```text
screen_session=npink-volatile-sgm-003-watch-20260504T040917Z
screen_pid=92269
summary_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status-watch-launches/20260504T040917Z-n-pink-volatile-sgm-003-evidence-watch-summary.txt
command_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status-watch-launches/20260504T040917Z-n-pink-volatile-sgm-003-watch-command.sh
collector_log=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-evidence/auto-collector-20260504T040917Z.log
launch_result=SCREEN_STARTED
```

The watcher polls `scripts/check-n-pink-lane-status.sh --check-windows` and its
generated hook now uses the default `n-pink-current-keyboard-shell-volatile-sgm-003`
collector/intake path.

## Status Check

```text
timestamp_utc=20260504T040926Z
volatile_sha256_expected=5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8
windows_volatile_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003\boot.img
windows_volatile_exists=yes
windows_volatile_sha256=5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8
local_poller_count=0
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
next_attended_label=n-pink-current-keyboard-shell-volatile-sgm-003
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

## Next

The next phone action remains attended: run
`n-pink-current-keyboard-shell-volatile-sgm-003` using
`docs/d6-fleet/runs/20260504T013951Z-n-pink-volatile-keyboard-shell-run-capsule.md`.
The positive screen is the later `EXPOSE D6 SHELL` with visible `STATUS`,
`MARK PINKD6`, `READMARK`, and `DONE` keyboard input. A primer or wrong-banner
`EXPOSE D3 DRM` screen alone is a negative for the keyboard-shell path.
