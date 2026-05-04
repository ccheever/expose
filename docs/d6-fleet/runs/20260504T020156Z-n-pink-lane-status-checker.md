# 20260504T020156Z N-PINK Lane Status Checker

Lane: `N-PINK`
Attention: unattended host hygiene / read-only status
Status: ready; D6 incomplete

## Purpose

Add and validate a read-only N-PINK lane status checker for the current
operator gate. The checker verifies local lane artifacts, runs the N-PINK D6
completion auditor without a claimed-run manifest, optionally checks the
Windows-staged volatile image hash, and looks for stale Pink polling processes.

The checker does not run `adb`, `fastboot`, flash, reboot, or probe the phone.
The optional Windows check reads `Get-FileHash` and `Get-CimInstance` only.

## Added Script

```text
scripts/check-n-pink-lane-status.sh
```

Default mode is local-only. `--check-windows` adds the Windows staged-image and
process-list check without touching the phone.

## Verification

```text
bash -n scripts/check-n-pink-lane-status.sh
scripts/check-n-pink-lane-status.sh --help
scripts/check-n-pink-lane-status.sh
scripts/check-n-pink-lane-status.sh --check-windows
```

Final status output:

```text
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status/n-pink-status-20260504T020156Z.txt
log_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status/logs-20260504T020156Z
rootfs_target_signed_off=no
first_destructive_recovery_recorded=no
local_poller_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
windows_probe_check_exit_code=0
windows_volatile_exists=yes
windows_volatile_sha256=f164df10c587d9b99fe024bd5ab138c58bac704dd3b40448ec9133368b2eeaf8
windows_poller_count=0
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

## Windows Host Hygiene

An earlier `--check-windows` run found two stale Windows processes:

```text
39444 cmd.exe wrapper
23932 powershell ADB wait loop
```

Both were created on 2026-04-28 at 13:55:05 local Windows time and were still
running despite their own four-minute deadline. The stale tree also had child
PIDs `40664` and `36840`. These host processes were stopped with `Stop-Process`
after verifying their creation time. No phone command was run as part of this
cleanup.

The final checker run reported `windows_poller_count=0`.

## Result

N-PINK is clean for the next attended volatile keyboard-shell run:

- staged Windows volatile image exists and matches SHA
  `f164df10c587d9b99fe024bd5ab138c58bac704dd3b40448ec9133368b2eeaf8`;
- no local stale Pink poller is present;
- no Windows stale Pink poller is present;
- rootfs target sign-off is still absent;
- fleet destructive-write unlock is still absent;
- D6 audit still fails, as expected.

The next phone step remains the attended capsule:
`docs/d6-fleet/runs/20260504T013951Z-n-pink-volatile-keyboard-shell-run-capsule.md`.
