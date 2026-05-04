# 20260504T020948Z N-PINK Status Evidence Discovery

Lane: `N-PINK`
Attention: unattended read-only status
Status: ready; no volatile-run evidence yet

## Purpose

Extend `scripts/check-n-pink-lane-status.sh --check-windows` so it also reports
whether the attended volatile keyboard-shell run has produced matching Windows
drill evidence or an exported evidence zip.

The added Windows checks are filesystem reads plus optional zip hashing only.
They still run no `adb`, `fastboot`, flash, reboot, or phone probe.

## Verification

```text
bash -n scripts/check-n-pink-lane-status.sh
scripts/check-n-pink-lane-status.sh --help
scripts/check-n-pink-lane-status.sh --check-windows
```

Final status output:

```text
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status/n-pink-status-20260504T020948Z.txt
windows_volatile_exists=yes
windows_volatile_sha256=f164df10c587d9b99fe024bd5ab138c58bac704dd3b40448ec9133368b2eeaf8
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

## Result

The Windows bench is clear and the staged volatile image still matches, but no
retained evidence exists yet for `n-pink-current-keyboard-shell-volatile-001`.
When the attended run happens, this checker should surface the matching drill
directory and exported zip path before local review.
