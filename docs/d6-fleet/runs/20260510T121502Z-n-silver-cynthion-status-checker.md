# 20260510T121502Z N-SILVER Cynthion Status Checker

Lane: `N-SILVER`
Attention: host-only / read-only status
Status: Checker added; current result is transport absent, Cynthion ready

## Context

N-SILVER remains blocked because phone serial `00339362A000940` is absent from
build-machine ADB and fastboot. The prior Cynthion work proved selected
headless analyzer control, but no phone-side D6 action is possible while the
transport is absent.

## Helper Added

Added `scripts/check-n-silver-cynthion-status.sh` as a read-only status checker
for this exact blocker. It writes key=value status and only performs:

- global `adb devices -l` inventory;
- global `fastboot devices` inventory;
- `scripts/cynthion-analyzer-headless-capture.py self-test`;
- selected analyzer `list`;
- selected `capture` dry-run;
- selected `aux-test` dry-run.

It does not run `adb shell`, `fastboot boot`, reboot, flash, switch Cynthion
bitstreams, start Packetry, or execute an analyzer capture.

## Build-Machine Smoke

The checker was copied to build-machine and run against the live N-SILVER
topology:

```text
scripts/check-n-silver-cynthion-status.sh --status-file /home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-status/latest-manual.txt
```

Result:

```text
timestamp_utc=20260510T121502Z
lane=N-SILVER
phone_serial=00339362A000940
cynthion_serial=2a3a4adf30c460de
silver_adb_state=absent
silver_fastboot_present=no
cynthion_present=yes
cynthion_line=mode=analyzer bus=7 address=17 serial=2a3a4adf30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
cynthion_dry_run_guarded=yes
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
next_action=cable_check_or_recover_silver_until_serial_visible
d6_audit_result=FAIL_D6_INCOMPLETE
```

Full status file:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-status/latest-manual.txt
```

The checker exits `3` for this baseline-blocked state, matching the other lane
watcher conventions.

## Verification

Local syntax and diff checks passed:

```text
bash -n scripts/check-n-silver-cynthion-status.sh
git diff --check
python3 -m py_compile scripts/cynthion-analyzer-headless-capture.py scripts/cynthion-run-selected.py scripts/cynthion-facedancer-keyboard-diagnostic.py
scripts/cynthion-analyzer-headless-capture.py self-test
self-test passed
```

A build-machine verification run at `2026-05-10T12:17:12Z` also returned the
expected blocked baseline with exit code `3`:

```text
silver_adb_state=absent
silver_fastboot_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
next_action=cable_check_or_recover_silver_until_serial_visible
d6_audit_result=FAIL_D6_INCOMPLETE
```

Verification status file:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-status/verify-latest.txt
```

## Interpretation

This confirms the current blocker in one reproducible command: the N-SILVER
Cynthion analyzer is present and selected dry-runs are guarded, but the phone
transport is absent. The next useful operator action remains to cable-check or
recover Silver until `00339362A000940` is visible on build-machine ADB or
fastboot, then run only a serial-pinned passive inventory.
