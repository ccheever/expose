# 20260505T004211Z P-MUSTANG Current Rootfs Bundle Pin

Lane: `P-MUSTANG`
Attention: unattended
Status: blocked, host artifact refreshed
Classification: host-side rootfs artifact prep; no phone payload

## Purpose

Refresh Porcelain's reviewed Pixel D6 metadata-rootfs staging bundle from the
current P-MUSTANG source ref and make the no-device intake/status packet expose
that pin explicitly.

This does not authorize a Pixel metadata write. No `adb`, `fastboot`, flash,
boot, reboot, board edit, lock mutation, `say`, or phone-side write was run.

## Bundle

Local path:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260505T004211Z-p-mustang-d6-metadata-rootfs-current-source
```

Build-machine path:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260505T004211Z-p-mustang-d6-metadata-rootfs-current-source
```

Manifest highlights:

```text
label=p-mustang-d6-metadata-rootfs-current-source
target_lane=P-MUSTANG
target_serial=58160DLCQ001ZL
target_product=mustang
target_dir=/expose-metadata/d6
payload_bytes=2369136
busybox_sha256=78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9
source_ref=e4eec16bc6964719b7fca0add16fe8c8fb7022b2
rootfs_doc_path=docs/pixel-rootfs-target-decision.md
```

## Review

Local and build-machine review both passed:

```text
pass_count=42
gap_count=0
result=PASS
```

The P-MUSTANG intake default now points at this bundle and expects:

```text
rootfs_expected_source_ref=e4eec16bc6964719b7fca0add16fe8c8fb7022b2
rootfs_expected_doc_path=docs/pixel-rootfs-target-decision.md
```

The lane status, blocker summary, local wake-up packet, and build-machine
wake-up wrapper now surface the rootfs bundle path and expected rootfs
source/doc pins.

## Current Gate

No-device intake against the new default bundle still blocks as expected:

```text
rootfs_bundle=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260505T004211Z-p-mustang-d6-metadata-rootfs-current-source
rootfs_expected_source_ref=e4eec16bc6964719b7fca0add16fe8c8fb7022b2
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_pass_count=6
d6_audit_gap_count=25
d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
intake_result=BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE
```

Lane status remains blocked by other lane claims/locks before the attended 018
module/bind audit:

```text
lane_status=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
next_p_mustang_action=wait_for_other_lane_claims_release_then_claim_p_mustang_018
```

## Result

Porcelain is still not D6-complete. The useful unattended progress is that the
host-side rootfs staging bundle is current-source, mirrored on build-machine,
reviewed, and visible in future no-device status packets. The minimum next
P-MUSTANG step remains the attended 018 module/bind audit before any rootfs
persistence claim.
