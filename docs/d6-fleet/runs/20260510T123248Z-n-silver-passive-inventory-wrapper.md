# 20260510T123248Z N-SILVER Passive Inventory Wrapper

Lane: `N-SILVER`
Attention: host-only / read-only wrapper preparation
Status: Wrapper added; current smoke remains transport absent

## Context

The next allowed phone-facing action after N-SILVER reappears is only a
serial-pinned passive inventory. The older `20260504T093331Z` passive
inventory documented the exact command class, but there was not a dedicated
N-SILVER wrapper to make that action repeatable.

## File Added

Added `scripts/capture-n-silver-passive-inventory.sh`.

The wrapper:

- pins ADB and fastboot commands to serial `00339362A000940`;
- records global `adb devices -l` and `fastboot devices` inventory first;
- refuses ADB shell reads unless Silver is visible as authorized ADB `device`;
- verifies `ro.product.device=FroggerPro` before collecting Android fields;
- does not reboot, flash, `fastboot boot`, read display/debugfs state, or run
  any Expose payload.

If Silver is visible only in fastboot, it captures serial-pinned
`fastboot getvar all` and exits `4`; it does not reboot.

## Verification

Local blocked-state smoke:

```text
result=BLOCKED_TRANSPORT_ABSENT
adb_state=absent
fastboot_present=no
exit_status=3
```

Build-machine blocked-state smoke:

```text
timestamp_utc=20260510T123248Z
serial=00339362A000940
output_dir=/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-passive-inventory/blocked-verify-20260510T123223Z
adb_state=absent
fastboot_present=no
result=BLOCKED_TRANSPORT_ABSENT
next_action=cable_check_or_recover_silver_until_serial_visible
exit_status=3
```

The first remote smoke attempt failed before the script ran because the shell
redirect targeted a missing parent directory; creating the parent directory and
rerunning produced the blocked-state result above.

## Interpretation

The wrapper is ready for the moment Silver returns, but it did not run any
phone-side inventory because Silver is still absent. The active watcher remains
the only unattended process.
