# 20260504T111634Z N-PINK Volatile SGM USB Closure Display Fallback XR24 Trace Brightness 010 Status Watch

Lane: `N-PINK`
Attention: unattended host-only watch
Status: watcher running; phone not touched

## Summary

Stopped the superseded `009` evidence watcher and launched a new host-only
watcher for the staged `010` volatile keyboard shell artifact. The watcher only
polls local/Windows retained evidence and runs the collector/intake hook if a
matching Windows drill or zip appears. It does not run ADB, fastboot, flash,
reboot, service tooling, or any phone probe.

```text
screen_session=npink-n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-watch-20260504T111634Z
launch_log=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status-watch-launches/20260504T111634Z-n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-evidence-watch.log
status_root=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status-watch/20260504T111634Z
volatile_label=n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010
volatile_sha256=4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8
```

First poll:

```text
iteration=1
checker_rc=0
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status-watch/20260504T111634Z/n-pink-status-20260504T111634Z.txt
```

This is the expected state while the operator is asleep. It is not evidence of
a phone run.
