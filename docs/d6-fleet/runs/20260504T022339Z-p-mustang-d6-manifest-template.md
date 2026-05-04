# 20260504T022339Z P-MUSTANG D6 Manifest Template

Lane: `P-MUSTANG`
Attention: unattended static prep
Status: ready; expected audit failure until real evidence exists
Classification: read-only audit artifact; no phone payload

## Purpose

Add a claimed-run manifest template for future P-MUSTANG D6 audits. The
template mirrors the Pixel auditor's exact key/value contract and keeps
Porcelain from being overclaimed: the retained 017 evidence is root-hub-only,
so keyboard shell input, persistence, recovery, and reproduction stay `no`
until a future board-approved Porcelain replication proves them on serial
`58160DLCQ001ZL`.

This is static prep only. It does not call `adb`, `fastboot`, reboot, flash, or
write storage.

## Artifact

```text
docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template
```

## Verification

The template is intentionally incomplete. A build-machine audit against the
retained 017 baseline and the reviewed P-MUSTANG rootfs bundle must fail:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
./scripts/audit-p-mustang-d6-completion.sh \
  --manifest docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template \
  --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T011633Z-p-mustang-d6-metadata-rootfs-audit
```

Result:

```text
PASS  manifest_present - docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template
PASS  manifest:lane - P-MUSTANG
PASS  manifest:serial - 58160DLCQ001ZL
PASS  manifest:product - mustang
PASS  usb_comparator - exit=0
GAP   usb_keyboard_candidate - verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW downstream=no hid=no input=no
PASS  rootfs_bundle_review - result=PASS
usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=6
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

## Use

After a future board-approved Porcelain replication, copy this template to a
run-specific manifest and set only genuinely proven gates to `yes`. Do not set
`keyboard_shell_input=yes` unless the replication gate reports
`PROOF_D4_KEYBOARD_CANDIDATE` and the on-screen shell evidence exists. Do not
set persistence or reproduction gates from USB/display evidence alone.

## Result

Ready. The template prepares future completion audits but does not change the
current lane state. P-MUSTANG remains blocked on Green USB-only status and a
missing source-backed candidate for Porcelain replication.
