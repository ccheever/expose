# 20260505T074755Z P-MUSTANG Rootfs Source Freshness Guard

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, no phone run
Classification: host-side wake-up packet guard

## Purpose

Make Porcelain's wake-up packet freshness checker reject a packet that carries
rootfs fields from an older D6 staging bundle, even when the packet's ordinary
018 source refs are current.

The prior guard required `remote_d6_rootfs_bundle`,
`remote_d6_rootfs_expected_source_ref`, and
`remote_d6_rootfs_expected_doc_path` to exist. This follow-up also compares the
packet's expected rootfs source ref and decision doc path against the current
P-MUSTANG intake defaults from `scripts/check-p-mustang-max77759-intake.sh`.

No `adb`, `fastboot`, phone boot, Pixel metadata write, board mutation, lock
mutation, or `say` alert was run.

## Change

- `scripts/check-p-mustang-018-wakeup-packet-current.sh` now accepts
  `--expected-rootfs-source-ref` and `--expected-rootfs-doc-path`, with
  default values read from the current P-MUSTANG intake checker.
- Freshness output now reports:
  - `expected_rootfs_source_ref`
  - `expected_rootfs_doc_path`
  - `remote_d6_rootfs_expected_source_ref_matches`
  - `remote_d6_rootfs_expected_doc_path_matches`
- Mismatches add freshness gaps:
  - `remote_d6_rootfs_expected_source_ref_mismatch`
  - `remote_d6_rootfs_expected_doc_path_mismatch`
- Fixture coverage proves both wrapper and authoritative packet success paths,
  source-ref stale paths, claim-expiry stale paths, and the new rootfs-source
  stale path.

## Verification

```text
bash -n scripts/check-p-mustang-018-wakeup-packet-current.sh
bash -n scripts/test-p-mustang-018-wakeup-packet-current.sh
bash -n scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
git diff --check -- scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
```

Live packet checks after the change returned `packet_freshness_result=CURRENT`,
`freshness_gap_count=0`, and `freshness_gaps=none` for both:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260505T074040Z/local-wrapper-summary.txt
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/20260505T074053Z/summary.txt
```

Both freshness outputs matched the current rootfs staging defaults:

```text
expected_rootfs_source_ref=ab5a58e7b91fabba75f95ec72bf9e69a8b341dce
expected_rootfs_doc_path=docs/pixel-rootfs-target-decision.md
remote_d6_rootfs_expected_source_ref_matches=yes
remote_d6_rootfs_expected_doc_path_matches=yes
```

## Result

Porcelain remains blocked on attended 018 execution, operator availability, and
shared locks. The useful unattended gain is that a future attended handoff now
rejects both incomplete rootfs packet fields and stale rootfs source/doc
expectations before any board claim or phone path.
