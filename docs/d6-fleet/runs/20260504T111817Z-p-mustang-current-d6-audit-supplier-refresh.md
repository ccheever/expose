# 20260504T111817Z P-MUSTANG Current D6 Audit After Supplier Refresh

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Host: `build-machine`
Operator status: unavailable/asleep
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Context

P-MUSTANG 018 now has a Porcelain-specific supplier-refresh artifact with
read-only retained captures for supplier/deferred-probe/device-link and
DisplayPort-altmode state:

- `docs/d6-fleet/runs/20260504T111054Z-p-mustang-018-supplier-refresh-build.md`
- `/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-supplier-refresh/init_boot.img`
- `init_boot.img` SHA256:
  `308cfe6072debbbed585b8dede0e3b1dbd2a95f8ac270d9d17a12ed4b5d6e231`
- checked-in default dry-run summary:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T111349Z/summary.txt`
- dry-run result: `DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE`
- `gate_gap_count=0`

The operator is asleep, so the only safe verification here is a host-side audit
over retained 017 evidence plus the pinned P-MUSTANG metadata-rootfs bundle.

## Command

Run from the build-machine checkout:

```sh
EXPOSE_BUILD_ROOT=/home/ccheever/expose-build \
EXPECTED_ROOTFS_SOURCE_REF=601d934caedf0c7d55796c519715fc37c4cd5dc5 \
EXPECTED_ROOTFS_DOC_PATH=docs/pixel-rootfs-target-decision.md \
./scripts/audit-p-mustang-d6-completion.sh \
  --candidate-dir /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z \
  --candidate-prefix expose-pixel-d4-017 \
  --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T030851Z-p-mustang-d6-metadata-rootfs-pinned
```

## Result

The audit still fails D6:

```text
usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=2
gap_count=29
audit_result=FAIL_D6_INCOMPLETE
```

The two passing gates are the USB comparator and the pinned rootfs bundle
review. All shell, keyboard, display-text manifest, persistence, recovery
recipe, and non-operator reproduction gates remain missing for Porcelain.

## Next Action

Keep Porcelain stock while the operator is unavailable. The next useful
P-MUSTANG phone action remains:

```sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
```

Run that only after P-MUSTANG has fresh board and filesystem claims for
`operator`, `powered-hub-keyboard`, `build-machine-adb-server`,
`build-machine-fastboot`, `build-machine-usb-p-mustang`, and
`pixel-destructive-write`, and after the operator is present for hub movement,
screen observation, and possible manual recovery.
