# 20260504T083315Z P-LAVENDER Post-Capsule D6 Audit

Lane: `P-LAVENDER`
Attention: unattended host-only
Status: complete; D6 incomplete
Classification: D6 audit after Exynos D1/D4 capsule prep

## Purpose

Re-run the P-LAVENDER D6 completion audit after recording the qualification
pass, stock Exynos inventory, and host-side Exynos D1/D4 capsule. This confirms
that the new capsule advances preparation only; it does not close any on-phone
D6 proof gate.

No phone command was run.

## Command

Run on `build-machine` from `/tmp/expose-p-lavender-watch`:

```sh
EXPECTED_ROOTFS_SOURCE_REF=601d934caedf0c7d55796c519715fc37c4cd5dc5 \
EXPECTED_ROOTFS_DOC_PATH=docs/pixel-10a-rootfs-target-decision.md \
./scripts/audit-p-lavender-d6-completion.sh \
  --manifest docs/d6-fleet/templates/p-lavender-d6-claimed-run.manifest.template \
  --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T030822Z-p-lavender-d6-metadata-rootfs-source-doc-pin-001
```

## Result

```text
usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=6
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

The passing checks are identity/template checks, USB comparator execution, and
host-side rootfs bundle review. The gaps remain the actual D6 requirements:
Expose kernel/PID1/no-stock-init proof, host-repeatable boot, built-in display
text, keyboard shell input, rootfs write/readback, reboot persistence,
power-cycle persistence, image/source/recovery documentation as proof, evidence
control transition, and non-operator reproduction.

## Next

Do not ask the operator to touch Lavender yet. The next useful work remains
host-side: promote
`docs/d6-fleet/runs/20260504T082134Z-p-lavender-exynos-d1d4-capsule.md` into a
reviewed Pixel 10a build artifact with exact embedded module list, image/module
hashes, stop conditions, restore plan, and evidence collectors.
