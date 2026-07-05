# 20260510T132940Z N-SILVER Low-Level-Aware Watcher

Lane: `N-SILVER`
Attention: unattended / read-only status watcher refinement
Status: Single trigger watcher active; low-level USB signal included

## Context

The `20260510T132440Z` low-level USB inventory showed that N-SILVER is absent
below ADB/fastboot too: build-machine does not currently see Silver as a
Nothing/FroggerPro, Qualcomm recovery/QUSB, or other relevant USB identity.
The existing status checker only surfaced ADB, fastboot, and selected Cynthion
state, so a future low-level recovery identity could have been missed by the
watch status.

## Checker Update

Updated `scripts/check-n-silver-cynthion-status.sh` to capture a read-only
`/sys/bus/usb/devices` inventory and write these fields:

```text
lowlevel_usb_inventory_exit_code
lowlevel_usb_inventory_log
lowlevel_usb_relevant_present
lowlevel_usb_relevant_count
lowlevel_usb_relevant_log
lowlevel_usb_relevant_first
```

Relevant low-level USB matches are deliberately narrow:

```text
00339362A000940
Nothing
Frogger
QUSB
Qualcomm
vid=05c6
vid=2a70
```

If ADB and fastboot are absent but a relevant low-level USB identity appears,
the checker reports:

```text
TRANSPORT_LOWLEVEL_USB_VISIBLE_MANUAL_REVIEW_REQUIRED
```

That status changes the watcher baseline but does not allow the passive
inventory handler to run phone commands.

## Validation

Local smoke on this Mac passed after fixing a no-`/sys` early-exit bug:

```text
lowlevel_usb_relevant_present=no
lane_status=BLOCKED_N_SILVER_CYNTHION_ANALYZER_ABSENT
exit_status=3
```

Build-machine one-shot low-level-aware status at `2026-05-10T13:29:24Z`:

```text
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
lowlevel_usb_relevant_count=0
cynthion_present=yes
cynthion_dry_run_guarded=yes
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
```

## Watcher Restart And Contention

I restarted both the original read-only watcher and the passive-trigger watcher
with the updated checker. Starting both at the same instant caused the original
watcher to fail its selected Cynthion dry-run guard:

```text
final_result=ERROR_STATUS_CHECK
final_checker_rc=1
final_lane_status=BLOCKED_CYNTHION_DRY_RUN_GUARD_FAILED
```

The failing capture dry-run log showed:

```text
usb.core.USBError: [Errno 16] Resource busy
```

The passive-trigger watcher running in parallel succeeded and stayed at the
blocked baseline:

```text
pid=3675260
iteration=1
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
```

A follow-up poll at `2026-05-10T13:34:42Z` repeated the same blocked state.
The next poll at `2026-05-10T13:39:43Z` was unchanged:

```text
pid=3675260
iteration=3
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
lowlevel_usb_relevant_first=missing
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
```

The watcher was still healthy at `2026-05-10T14:44:56Z`, now on iteration
`16`, and had not fired the passive inventory trigger:

```text
pid=3675260
iteration=16
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
lowlevel_usb_relevant_first=missing
cynthion_present=yes
cynthion_dry_run_guarded=yes
next_action=cable_check_or_recover_silver_until_serial_visible
d6_audit_result=FAIL_D6_INCOMPLETE
passive_inventory_trigger_files=none
```

A later read at `2026-05-10T17:35:31Z` showed the same blocked state on
iteration `50`, with the passive-inventory trigger directory still empty:

```text
pid=3675260
iteration=50
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
silver_adb_state=absent
silver_fastboot_present=no
lowlevel_usb_relevant_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
d6_audit_result=FAIL_D6_INCOMPLETE
passive_inventory_trigger_file_count=0
```

## Interpretation

Do not run duplicate N-SILVER Cynthion status watchers against the same selected
analyzer. The single passive-trigger watcher is enough: it records ADB,
fastboot, low-level USB, and Cynthion readiness, and its handler still runs only
the serial-pinned passive inventory wrapper for ADB/fastboot-visible states.
