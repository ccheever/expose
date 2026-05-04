# 20260504T031859Z N-PINK Volatile Watch Launcher

Lane: `N-PINK`
Attention: unattended / host-only
Status: launcher ready / D6 incomplete

## Purpose

Add a repo-native way to restart the N-PINK volatile `-002` evidence watcher.
The existing detached watcher is still the active process, but it was launched
manually. `scripts/launch-n-pink-volatile-evidence-watch.sh` now preserves that
launch shape so a later agent can restart the same safe watch/collect/review
loop without reconstructing shell quoting by hand.

The launcher does not run `adb`, `fastboot`, flash, reboot, service tooling, or
any phone probe. It starts only `scripts/watch-n-pink-lane-status.sh`, whose
Windows check reads the staged image hash, process list, and retained drill/zip
files.

## Script

```text
scripts/launch-n-pink-volatile-evidence-watch.sh
```

Default behavior:

```text
status_root=$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-status-watch
launch_root=$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-status-watch-launches
collector_log=$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-volatile-evidence/auto-collector-$STAMP.log
interval_seconds=300
max_iterations=96
windows_ssh=cchee@100.85.26.90
```

It refuses to start a duplicate background `screen` watcher when an existing
matching `npink-volatile-002-watch` or `n-pink-volatile-002-watch` session is
present, unless `--force` is supplied. `--dry-run` still writes the command and
hook files so the generated launcher can be inspected.

## Verification

```text
bash -n scripts/launch-n-pink-volatile-evidence-watch.sh
scripts/launch-n-pink-volatile-evidence-watch.sh --help
scripts/launch-n-pink-volatile-evidence-watch.sh --dry-run
scripts/launch-n-pink-volatile-evidence-watch.sh
```

The plain launch refused to duplicate the live watcher as expected:

```text
ERROR: Matching N-PINK volatile watcher already exists. Use --force to allow another.
28179.npink-volatile-002-watch-20260504T030446Z (Detached)
```

A foreground one-iteration smoke check using temporary output roots completed
the existing read-only status path and exited at the expected blocked baseline:

```text
iteration=1
checker_rc=0
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
foreground_rc=3
```

## Current N-PINK Status

The latest host-only status check still reports:

```text
windows_volatile_exists=yes
windows_volatile_sha256=6fd0b26d103a532f19b0439a6b3420c055e4866bde4f1545d1a22b8cafccb18f
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

## Next

Keep the existing watcher running. If it exits or this host restarts, use:

```bash
scripts/launch-n-pink-volatile-evidence-watch.sh
```

Do not use `--force` unless the existing matching `screen` session is known to
be stale. The attended phone run remains
`n-pink-current-keyboard-shell-volatile-002`; expected visible text is
`EXPOSE D6 SHELL`, followed by `STATUS`, `MARK PINKD6`, `READMARK`, and `DONE`
from the physical keyboard.
