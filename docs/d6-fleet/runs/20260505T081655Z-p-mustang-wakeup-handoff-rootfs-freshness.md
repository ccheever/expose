# 20260505T081655Z P-MUSTANG Wake-Up Handoff Rootfs Freshness

Lane: `P-MUSTANG`
Attention: unattended
Status: blocked, no phone run
Classification: host-side wake-up packet handoff surface

## Purpose

Put the mirrored build-machine packet freshness state directly into the
authoritative P-MUSTANG wake-up packet and operator handoff.

The status and watcher surfaces already expose whether the selected
build-machine packet is fresh and whether its D6 rootfs expected source/doc
match the current intake defaults. The operator handoff now carries those same
fields so an attended window can reject stale rootfs state from the main packet
without opening sidecar files.

No `adb`, `fastboot`, phone boot, Pixel metadata write, board mutation, lock
mutation, or `say` alert was run.

## Change

`scripts/prepare-p-mustang-018-wakeup-packet.sh` now copies these fields from
the lane status file into `summary.txt`:

```text
mustang_018_build_machine_wakeup_freshness_result
mustang_018_build_machine_wakeup_freshness_gaps
mustang_018_build_machine_wakeup_expected_rootfs_source_ref
mustang_018_build_machine_wakeup_expected_rootfs_doc_path
mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches
mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches
```

The generated `operator-handoff.md` now includes a single
`Build-machine wake-up freshness` line with the freshness result, gaps, rootfs
source/doc, and rootfs source/doc match booleans.

Fixture coverage in `scripts/test-p-mustang-018-wakeup-packet.sh` now asserts
both the summary fields and handoff line.

## Verification

```text
bash -n scripts/prepare-p-mustang-018-wakeup-packet.sh
bash -n scripts/test-p-mustang-018-wakeup-packet.sh
bash -n scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-attended-preflight.sh
git diff --check -- scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-wakeup-packet.sh
```

## Result

Porcelain remains blocked on attended 018 execution, operator availability, and
shared claims/locks. The useful unattended gain is a more self-contained
operator handoff: source freshness, D6 audit state, and rootfs freshness are now
visible from the same wake-up packet.
