# 20260504T025753Z P-LAVENDER Completion Audit

Lane: `P-LAVENDER`
Attention: unattended
Status: D6 incomplete
Classification: completion audit / no phone payload

## Objective

Advance P-LAVENDER toward the LLP 0120 D6 milestone while following LLP 0134.
For this lane, completion would require one Pixel 10a Lavender run on serial
`5B281JEA315841` to satisfy every D6 requirement on the same device.

## Prompt-To-Artifact Checklist

| Requirement | Current evidence | Result |
| --- | --- | --- |
| LLP 0134 P-LAVENDER: actual serial/product/codename captured | Stock admission and lane docs record serial `5B281JEA315841`, product `stallion`, Pixel 10a Lavender | Pass |
| LLP 0134 P-LAVENDER: stock build, slot, bootloader state, fingerprint, storage, Tensor variant, host cable | Admission, pre-unlock bootloader baseline, and storage-static review exist; post-restore recapture still missing | Partial |
| LLP 0134 P-LAVENDER: restore path proven for physical unit | Official `CP1A.260405.005` restore proof reviewed PASS | Pass |
| LLP 0134 P-LAVENDER: post-restore Android recapture | Latest status reports `recapture_result=DRY_RUN_USB_ONLY`, ADB absent | Gap |
| LLP 0134 P-LAVENDER: post-restore unlocked bootloader recapture | Latest status reports `recapture_fastboot_present=no` | Gap |
| LLP 0134 P-LAVENDER: Pixel 10a-specific stage0/qualification smoke | Host artifacts and dry-run hashes pass; no phone run authorized before recaptures | Gap |
| LLP 0120 D6 #1: Expose-built kernel active | Manifest still says `expose_kernel_active=no`; no P-LAVENDER phone evidence path | Gap |
| LLP 0120 D6 #2: Expose-owned PID 1, no stock `/init` exec | Manifest still says `expose_pid1=no`, `no_stock_init=no` | Gap |
| LLP 0120 D6 #3: host-repeatable boot | No P-LAVENDER Expose boot run exists | Gap |
| LLP 0120 D6 #4: text on built-in display | No P-LAVENDER display run exists | Gap |
| LLP 0120 D6 #5: physical USB-C keyboard types into on-screen shell | USB comparator reports no downstream/HID/input; no Lavender keyboard run exists | Gap |
| LLP 0120 D6 #6: shell writes file to on-device rootfs | Host-side rootfs bundle passes review, but no phone write/readback exists | Gap |
| LLP 0120 D6 #7: file survives reboot and physical power cycle | No P-LAVENDER rootfs write/readback exists | Gap |
| LLP 0120 D6 #8: exact image/source/partition/recovery docs | Image/rootfs/restore planning docs exist, but no final D6 image/source/recovery recipe exists | Gap |
| LLP 0120 D6 #9: non-operator reproduction | No D6 recipe or reproduction evidence exists | Gap |
| LLP 0120 D6 #10: no-handoff evidence/control transition | No P-LAVENDER no-handoff run exists | Gap |
| D6 auditor coverage | `scripts/audit-p-lavender-d6-completion.sh` was run with the claimed-run template and reviewed rootfs bundle | Pass as negative audit |
| Shared-resource safety | Board has P-GREEN holding shared build-machine ADB/fastboot claims until `2026-05-04T06:44:09Z`; Lavender supervisor now enforces P-LAVENDER board claims and locks before `--execute` | Pass as blocker guard |

## Commands

Completion audit:

```sh
ssh build-machine 'cd /tmp/expose-p-lavender-watch && \
  scripts/audit-p-lavender-d6-completion.sh \
    --manifest docs/d6-fleet/templates/p-lavender-d6-claimed-run.manifest.template \
    --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T021228Z-p-lavender-d6-metadata-rootfs-audit'
```

Guard check:

```sh
scripts/supervise-p-lavender-postrestore-unattended.sh --execute --max-iterations 1
```

## Results

Auditor result:

```text
pass_count=6
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

Guard result:

```text
guard_rc=2
ERROR: --execute requires board claim build-machine-adb-server -> P-LAVENDER; got 'P-GREEN'.
```

Latest live transport/status:

```text
timestamp_utc=2026-05-04T03:00:43Z
usb path=4-2 product_id=4ee1 serial=5B281JEA315841 product_name=Pixel 10a
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
recapture_adb_state=absent
recapture_fastboot_present=no
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
```

## Conclusion

P-LAVENDER has useful host-side preparation, but it has not achieved D6 and is
not qualified for phone probes. The immediate unblock remains physical:
authorize USB debugging on Lavender or leave it in bootloader fastboot, then
run the serial-pinned post-restore recapture gate after shared build-machine
claims are free or explicitly handed off.
