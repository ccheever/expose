# 20260504T020832Z P-GREEN Current D6 Audit

Lane: `P-GREEN`
Attention: unattended
Status: incomplete
Classification: read-only D6 completion audit; no phone payload

## Purpose

Run the P-GREEN D6 completion auditor against the current retained Pixel USB
evidence and the staged P-GREEN metadata-rootfs bundle. This records the exact
gap state while Green remains MTP-only after official restore.

## Inputs

- Auditor: `scripts/audit-p-green-d6-completion.sh`
- Candidate USB evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z`
- Candidate prefix: `expose-pixel-d4-017`
- Rootfs bundle:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit`
- Expected lane/serial/product: `P-GREEN` / `63180DLCQ000AN` / `mustang`

## Command

```sh
cd /home/ccheever/projects/expose-p-green-main
./scripts/audit-p-green-d6-completion.sh \
  --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit
```

## Result

The audit failed as expected:

```text
usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=2
gap_count=29
audit_result=FAIL_D6_INCOMPLETE
```

The two passing checks were:

- USB evidence comparator executed successfully.
- The host-side P-GREEN metadata-rootfs bundle reviewed as `PASS`.

## Missing Gates

The audit has no claimed-run manifest because P-GREEN has not run a D6
candidate. It therefore lacks evidence for the required D6 gates:

- Expose-built kernel active on P-GREEN for a D6 run.
- Expose-owned PID 1 and no stock `/init`.
- Host-repeatable boot path from cold or bootloader.
- Built-in display text on Green.
- Physical USB keyboard shell input.
- Rootfs write/readback on-device.
- Reboot and physical power-cycle persistence.
- Image/source/partition/recovery documentation for a passing run.
- Non-operator reproduction.
- Evidence/control transition for the keyboard phase.

## Interpretation

This audit does not change the lane blocker. Green still needs ADB
authorization or manual bootloader entry so the post-restore stock Android and
unlocked bootloader recaptures can close. Only after those recaptures and the
qualification smoke pass can P-GREEN run the prepared MAX77759/USB handoff or
any Pixel rootfs write.
