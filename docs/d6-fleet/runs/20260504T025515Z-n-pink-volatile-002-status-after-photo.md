# 20260504T025515Z N-PINK Volatile 002 Status After Photo

Lane: `N-PINK`
Attention: unattended / host-only
Status: ready-attended / D6 incomplete

## Purpose

Run a host-only status check after the operator supplied the `EXPOSE D3 DRM`
photo and reported that the screen returned to black. This check did not run
`adb`, `fastboot`, flash, reboot, or probe the phone.

## Command

```bash
scripts/check-n-pink-lane-status.sh --check-windows
```

## Result

```text
timestamp_utc=20260504T025515Z
volatile_sha256_expected=6fd0b26d103a532f19b0439a6b3420c055e4866bde4f1545d1a22b8cafccb18f
windows_volatile_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-002\boot.img
local_poller_count=0
windows_volatile_exists=yes
windows_volatile_sha256=6fd0b26d103a532f19b0439a6b3420c055e4866bde4f1545d1a22b8cafccb18f
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
next_attended_label=n-pink-current-keyboard-shell-volatile-002
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

## Notes

The operator photo is useful display evidence, but it showed `EXPOSE D3 DRM`
rather than the expected `EXPOSE D6 SHELL` banner for the staged `-002` image.
No matching Windows `-002` drill directory or evidence zip exists yet.

The status checker was also tightened to avoid treating benign SSH sessions to
the Windows bench as stale local pollers. It still blocks on command lines that
contain the Pink serial, `fastboot devices`, `adb get-state`, or the persistent
boot drill runner.

## Next

The next valid attended proof is still the `-002` capsule:

```text
expected_screen=EXPOSE D6 SHELL
expected_input=STATUS; MARK PINKD6; READMARK; DONE
```
