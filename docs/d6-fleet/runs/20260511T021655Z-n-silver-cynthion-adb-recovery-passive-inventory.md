# 20260511T021655Z N-SILVER Cynthion ADB Recovery Passive Inventory

Lane: `N-SILVER`
Host: `build-machine`
Phone serial: `00339362A000940`
Cynthion flash UID: `2a3a4adf30c460de`

## Topology

The operator corrected the N-SILVER inline analyzer wiring to:

```text
Cynthion CONTROL  -> Linux build machine
Cynthion TARGET C -> Linux build machine
Cynthion TARGET A -> N-SILVER
```

This is the build-machine-as-USB-host / phone-as-USB-device topology used to
recover Android ADB visibility through the Cynthion path. It is not the
phone-host keyboard topology; a later keyboard/phone-host capture may require a
different target-side arrangement.

## Recovery Result

The first watcher state change during recabling was a transient control/analyzer
loss, not phone recovery:

```text
timestamp_utc=20260511T021207Z
lane_status=BLOCKED_N_SILVER_CYNTHION_ANALYZER_ABSENT
silver_adb_state=absent
silver_fastboot_present=no
result=NO_PASSIVE_INVENTORY_FOR_STATUS
next_action=inspect_status_change_before_phone_commands
exit_status=3
```

After the corrected topology above, a fresh passive-trigger watcher saw
N-SILVER as an Android ADB device on its first poll:

```text
timestamp_utc=20260511T021654Z
lane_status=TRANSPORT_ADB_VISIBLE_PASSIVE_INVENTORY_REQUIRED
silver_adb_state=device
silver_fastboot_present=no
lowlevel_usb_relevant_present=yes
lowlevel_usb_relevant_first=7-1 bus=7 dev=18 vid=18d1 pid=4e11 serial=00339362A000940 manufacturer=Nothing product=KERA-QRD_SN:8F7A15E3
cynthion_present=yes
cynthion_dry_run_guarded=no
next_action=run_serial_pinned_passive_inventory_only
d6_audit_result=FAIL_D6_INCOMPLETE
```

The status-change handler then ran only the guarded serial-pinned passive
inventory wrapper:

```text
timestamp_utc=20260511T021655Z
result=PASSIVE_INVENTORY_CAPTURED
passive_inventory_rc=0
next_action=record_board_handoff_before_any_phone_run
exit_status=0
```

The continuation supervisor did not start another watcher because the completed
run ended with `STATUS_CHANGED`, not `BASELINE_TIMEOUT`:

```text
completed_final_result=STATUS_CHANGED
completed_final_lane_status=TRANSPORT_ADB_VISIBLE_PASSIVE_INVENTORY_REQUIRED
result=NO_CONTINUATION_FOR_FINAL_RESULT
exit_status=0
```

## Passive Inventory

The passive inventory confirmed stock Android is booted and authorized:

```text
serial=00339362A000940
adb_state=device
adb_get_state=device
ro.product.device=FroggerPro
ro.product.model=A069P
ro.product.name=FroggerPro
ro.boot.slot_suffix=_a
ro.boot.verifiedbootstate=orange
sys.boot_completed=1
ro.build.fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
uname=Linux localhost 6.6.92-android15-8-g3637f4904cf5-ab13944661-4k #1 SMP PREEMPT Sat Aug 16 00:04:49 UTC 2025 aarch64 Toybox
result=PASSIVE_INVENTORY_ADB_READY
```

Retained ADB inventory from the same status poll showed N-SILVER and P-GREEN
both visible on build-machine ADB:

```text
00339362A000940        device usb:7-1 product:FroggerPro model:A069P device:FroggerPro transport_id:39
63180DLCQ000AN         device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang transport_id:38
```

## Cynthion Guard Note

The selected N-SILVER Cynthion was present but listed as analyzer protocol `0`:

```text
mode=analyzer bus=5 address=92 serial=2a3a4adf30c460de product=USB Analyzer hardware=r1.4 interface=0 alt=0 protocol=0 endpoint=0x81
```

The current selected headless analyzer helper refused both capture and AUX
dry-runs:

```text
analyzer gateware is older than this helper supports: protocol 0
```

So `cynthion_dry_run_guarded=no` at recovery time means the helper/gateware
compatibility check failed before any dry-run guard string was printed. It does
not mean a phone-side command or analyzer capture was executed. Do not rely on
N-SILVER Cynthion captures until this protocol-0/helper compatibility issue is
resolved or explicitly accounted for in the checker.

Follow-up: `docs/d6-fleet/runs/20260511T023014Z-n-silver-cynthion-protocol1-restore.md`
resolved this protocol-0 helper mismatch by restoring the selected analyzer
bitstream by hardware serial. Keep this section as the recovery-time state, not
the current Cynthion state.

## Interpretation

This is real progress toward D6 because N-SILVER is no longer missing from the
build-machine transport path. The corrected Cynthion wiring gives us a working
ADB path again, and the passive inventory proves the phone is stock Android,
boot-completed on slot `_a`, and safe to reason about.

This does not satisfy D6. There is still no N-SILVER proof for an Expose kernel
as PID 1, visible built-in display text, keyboard shell input, rootfs
write/readback, reboot/power persistence, recovery reproduction, or
non-operator reproduction.

## Evidence

- Watcher run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch/20260511T021654Z/`
- Handler summary: `/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger/20260511T021655Z/handler-summary.txt`
- Passive inventory: `/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger/20260511T021655Z/passive-inventory/summary.txt`
- Transient recable status: `/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger/20260511T021207Z/handler-summary.txt`

## Next Action

Leave the corrected wiring stable. Before any reboot, display probe,
`fastboot boot`, rootfs write, or phone-side Cynthion capture, record a fresh
board handoff and resolve or explicitly gate the N-SILVER analyzer protocol
compatibility issue.
