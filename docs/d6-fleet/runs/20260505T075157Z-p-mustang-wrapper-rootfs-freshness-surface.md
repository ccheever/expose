# 20260505T075157Z P-MUSTANG Wrapper Rootfs Freshness Surface

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, no phone run
Classification: host-side wake-up packet surface

## Purpose

Carry the new D6 rootfs freshness comparison fields directly into the
build-machine wake-up wrapper summary.

After the rootfs source freshness guard, the raw `freshness-check.txt` file
showed whether the packet's expected rootfs source ref and decision doc path
matched the current P-MUSTANG intake defaults. This change mirrors the same
facts into `local-wrapper-summary.txt`, so a future operator handoff can verify
the rootfs freshness state without opening a sidecar file.

No `adb`, `fastboot`, phone boot, Pixel metadata write, board mutation, lock
mutation, or `say` alert was run.

## Change

`scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh` now appends these
fields after running the local freshness checker:

```text
local_packet_expected_rootfs_source_ref
local_packet_expected_rootfs_doc_path
local_packet_remote_d6_rootfs_expected_source_ref_matches
local_packet_remote_d6_rootfs_expected_doc_path_matches
```

`scripts/test-p-mustang-018-build-machine-wakeup-packet.sh` now covers the
wrapper-surfaced fields, including the stale fixture path where the wrapper
summary's rootfs source does not match the current intake default.

## Verification

```text
bash -n scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh
bash -n scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
git diff --check -- scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
```

## Result

Porcelain remains blocked on attended 018 execution, operator availability, and
shared locks. The unattended gain is a clearer wrapper handoff: rootfs freshness
matches or mismatches are now visible in the same summary as the packet result,
source refs, D6 audit, and blocker state.
