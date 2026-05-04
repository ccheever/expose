# 20260504T202626Z N-PINK Static 012 Status Checker Refresh

Lane: `N-PINK`
Attention: host-only
Status: passed host-only readiness check; phone not run

## Summary

Fixed the N-PINK read-only status checker so static display discriminator
overrides no longer report the stale `010` keyboard-shell capsule or keyboard
commands. When `N_PINK_VOLATILE_LABEL=n-pink-static-d6-display-discriminator-012`,
the checker now reports the static `012` capsule and display-only observation
sequence.

No phone command, ADB, fastboot, reboot, flash, or metadata write was run.

## Validation

```text
command=bash -n scripts/check-n-pink-lane-status.sh
result=passed
```

Host-only Windows staging check:

```text
timestamp_utc=20260504T202626Z
label=n-pink-static-d6-display-discriminator-012
windows_volatile_exists=yes
windows_volatile_sha256=415983f222fb5c4da75a3266f914d336d2203bfdd2a2060be8ce6c5a9224e5b8
local_poller_count=0
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
next_attended_capsule=docs/d6-fleet/runs/20260504T201252Z-n-pink-static-d6-display-discriminator-012-run-capsule.md
next_attended_commands=STATIC_DISPLAY_ONLY;WATCH_EXPOSE_D6_SHELL;WATCH_PINK_DISPLAY
lane_status=BLOCKED_OPERATOR_ATTENDED_STATIC_DISPLAY
```

## Gate

This remains a readiness-only result. `012` is still not run on Pink and does
not prove visible D6 shell text, keyboard input, metadata/rootfs persistence,
power-cycle persistence, or non-operator reproduction.
