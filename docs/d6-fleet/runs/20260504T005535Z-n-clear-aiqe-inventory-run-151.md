# N-CLEAR AIQE Inventory Run 151

Time: 2026-05-04T00:55:35Z
Lane: `N-CLEAR`
Agent: Codex N-CLEAR
Attention: unattended, this-Mac USB claimed
Result: inconclusive AIQE inventory; recovered to stock Android

## Goal

Run staged passive artifact `bootimg-d6-clear-drm-rm69260-aiqe-inventory-acm-151` on Clear to determine whether the RM69260 AIQE scaler panel-feature property/blob is live before designing any DRM write candidate.

## Evidence

- Orchestrator evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T005535Z-d6-clear-drm-rm69260-aiqe-inventory-acm-151-nowrap-orchestrator`
- Boot image: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-aiqe-inventory-acm-151/boot.img`
- Baseline before probe: ADB state `device`, stock fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, bootloader `00324-PAKALA-1`, slot `_a`, bootloader state `unlocked`
- Pre-probe bootloader capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T005538Z-pre-d6-clear-drm-rm69260-aiqe-inventory-acm-151-nowrap-fastboot`
- Runner observed `saw_fastboot_handoff=yes`
- Host serial monitor opened `/dev/cu.usbmodem2101` from `2026-05-04T00:56:07Z` to `2026-05-04T00:59:07Z`, result `ok`, but `serial_read_bytes=0`
- Host serial writes for `status` and final `reboot` both returned `result=failed`
- Host USB monitor added `/dev/cu.usbmodem2101` and `/dev/tty.usbmodem2101`; final summary recorded `serial_change_count=3`, `usbhostdevice_change_count=15`, `added_serial_device_count=2`, `removed_serial_device_count=0`, `snapshot_count=22`
- Runner result: `result=unknown`, `result_detail=timed_out_waiting_for_android_or_fastboot`
- Post-timeout fastboot recovery capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T010156Z-post-d6-clear-drm-rm69260-aiqe-inventory-acm-151-nowrap-fastboot`
- Serial-pinned recovery command: `fastboot -s 00339362A001843 reboot`, `reboot_rc=0`
- Post-Android evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T010231Z-post-d6-clear-drm-rm69260-aiqe-inventory-acm-151-nowrap`
- Post-Android state: serial `00339362A001843`, stock fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, slot `_a`, `sys_boot_completed=1`, `verifiedbootstate=orange`, `flash_locked=0`
- Post-Android collector could not read retained pstore or last-kmsg as stock shell: `/sys/fs/pstore` was permission-denied, `/proc/last_kmsg` was absent, `dmesg` was permission-denied, and `logcat -L` returned no previous buffer.

## Interpretation

This run did not recover `panel-feature-drm.txt` and does not answer the AIQE property/blob question. It also does not produce display, keyboard, rootfs, or power-cycle D6 evidence. The only positive signals are that the temporary boot reached a USB serial enumeration and Clear recovered through fastboot to stock Android afterward.

Do not build an AIQE display-write candidate from this run. The next passive inventory artifact must copy the panel-feature report and any AIQE grep output into durable `/metadata/aconfig` files before relying on ACM, kmsg, or PMSG retention.

## Recovery

Recovered. After the runner timeout, Clear reappeared in fastboot as serial `00339362A001843`; a serial-pinned `fastboot reboot` returned it to stock Android on slot `_a` with `sys.boot_completed=1`.
