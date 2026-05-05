# 20260505T073825Z P-MUSTANG Rootfs Freshness Guard

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, no phone run
Classification: host-side wake-up packet guard

## Purpose

Make Porcelain's wake-up packet freshness checker require the D6 rootfs staging
fields, not only the 018 source refs and D6 audit fields.

This prevents a future packet from being reported `CURRENT` while silently
omitting the rootfs bundle path, expected rootfs source ref, or rootfs decision
doc. The change is no-device only: no `adb`, `fastboot`, phone boot, Pixel
metadata write, board mutation, lock mutation, or `say` alert was run.

## Change

- `scripts/check-p-mustang-018-wakeup-packet-current.sh` now reads and prints:
  - `remote_d6_rootfs_bundle`
  - `remote_d6_rootfs_expected_source_ref`
  - `remote_d6_rootfs_expected_doc_path`
- Missing values add freshness gaps:
  - `remote_d6_rootfs_bundle_missing`
  - `remote_d6_rootfs_expected_source_ref_missing`
  - `remote_d6_rootfs_expected_doc_path_missing`
- `scripts/test-p-mustang-018-wakeup-packet-current.sh` covers both wrapper and
  authoritative packet forms.

## Verification

```text
bash -n scripts/check-p-mustang-018-wakeup-packet-current.sh
bash -n scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
git diff --check -- scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-wakeup-packet-current.sh
```

Live packet checks after the change returned `packet_freshness_result=CURRENT`,
`freshness_gap_count=0`, and `freshness_gaps=none` for both:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260505T073511Z/local-wrapper-summary.txt
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/20260505T073522Z/summary.txt
```

Both freshness outputs now include the refreshed rootfs bundle:

```text
d6-rootfs-bundles/20260505T072938Z-p-mustang-d6-metadata-rootfs-current-source
remote_d6_rootfs_expected_source_ref=ab5a58e7b91fabba75f95ec72bf9e69a8b341dce
remote_d6_rootfs_expected_doc_path=docs/pixel-rootfs-target-decision.md
```

## Result

Porcelain remains blocked on attended 018 execution, operator availability, and
shared locks. The useful unattended gain is a stricter handoff guard: future
operators can reject stale or incomplete wake-up packets before any claim or
phone path.
