# 20260510T122050Z N-SILVER Cynthion Watch Active

Lane: `N-SILVER`
Attention: unattended / read-only status watcher
Status: Watcher active; latest recheck still matches blocked baseline

## Context

N-SILVER is still blocked on phone transport. The one-shot checker now reports
that the N-SILVER Cynthion analyzer is present and selected dry-runs are
guarded, but phone serial `00339362A000940` remains absent from build-machine
ADB and fastboot.

## Watcher Added

Added `scripts/watch-n-silver-cynthion-status.sh`. It wraps
`scripts/check-n-silver-cynthion-status.sh` and writes per-iteration status,
live progress, and final summary files. It does not run `adb shell`,
`fastboot boot`, reboot, flash, switch Cynthion bitstreams, start Packetry, or
execute analyzer captures.

The default baseline is:

```text
BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
```

The watcher exits `0` if the lane status changes from that baseline, `3` if it
times out still blocked, and `1` for malformed/error status.

## Verification

Local checks passed:

```text
bash -n scripts/check-n-silver-cynthion-status.sh
bash -n scripts/watch-n-silver-cynthion-status.sh
git diff --check
```

A later local validation pass also passed:

```text
bash -n scripts/audit-n-silver-d6-completion.sh
bash -n scripts/capture-n-silver-passive-inventory.sh
python3 -m py_compile scripts/cynthion-analyzer-headless-capture.py scripts/cynthion-run-selected.py scripts/cynthion-facedancer-keyboard-diagnostic.py
```

Local one-iteration smoke used the local baseline where the analyzer is absent
from this Mac:

```text
iteration=1 checker_rc=3 lane_status=BLOCKED_N_SILVER_CYNTHION_ANALYZER_ABSENT silver_adb_state=absent silver_fastboot_present=no cynthion_present=no cynthion_dry_run_guarded=no next_action=restore_or_reconnect_n_silver_cynthion_control
```

Build-machine one-iteration smoke returned the expected baseline:

```text
iteration=1 checker_rc=3 lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY silver_adb_state=absent silver_fastboot_present=no cynthion_present=yes cynthion_dry_run_guarded=yes next_action=cable_check_or_recover_silver_until_serial_visible
```

## Active Watch

Started the build-machine watcher for 96 iterations at 300-second intervals
with status root:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-status-watch
```

Active process after detaching the launching shell:

```text
pid=3666221
command=/bin/bash ./scripts/watch-n-silver-cynthion-status.sh --status-root /home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-status-watch --max-iterations 96 --interval-seconds 300
```

First progress file:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-status-watch/20260510T122050Z/progress.txt
```

First progress state:

```text
timestamp_utc=20260510T122050Z
iteration=1
checker_rc=3
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
next_action=cable_check_or_recover_silver_until_serial_visible
d6_audit_result=FAIL_D6_INCOMPLETE
```

Latest checked progress at `2026-05-10T12:40:52Z`:

```text
iteration=5
checker_rc=3
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
```

A fresh one-shot checker at `2026-05-10T12:38:23Z` wrote
`/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-status-recheck/status.txt`
and returned the same status: Silver absent, selected analyzer
`2a3a4adf30c460de` present, selected dry-runs guarded, and next action
`cable_check_or_recover_silver_until_serial_visible`.

## Interpretation

The watcher does not advance N-SILVER to D6. It only preserves a live,
read-only signal for the current blocker. If Silver reappears on ADB or
fastboot, the watcher status changes and the next action remains a
serial-pinned passive inventory only.
