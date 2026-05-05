# 20260505T080546Z P-MUSTANG Rootfs Freshness Status Surface

Lane: `P-MUSTANG`
Attention: unattended
Status: blocked, no phone run
Classification: host-side status/watch/blocker surface

## Purpose

Carry the wake-up packet rootfs freshness result into the normal Porcelain
status surfaces, not just the packet wrapper.

The wrapper already exposes whether the mirrored build-machine packet's D6
rootfs expected source ref and decision doc match the current intake defaults.
This change makes the same facts visible from `check-p-mustang-lane-status.sh`,
watcher progress/final summaries, future status-change command environments,
and `summarize-p-mustang-018-blocker.sh`.

No `adb`, `fastboot`, phone boot, Pixel metadata write, board mutation, lock
mutation, or `say` alert was run.

## Change

- `scripts/check-p-mustang-lane-status.sh` now writes the selected wake-up
  packet's expected rootfs source/doc, remote packet rootfs source/doc, rootfs
  bundle, and source/doc match booleans.
- `scripts/watch-p-mustang-lane-status.sh` and
  `scripts/watch-p-mustang-build-machine-status.sh` now carry the expected
  rootfs source/doc and rootfs match booleans through progress files, final
  summaries, and status-change command environments.
- `scripts/summarize-p-mustang-018-blocker.sh` now prints the same rootfs
  freshness fields beside `build_machine_wakeup_freshness_result`.
- Fixture tests now pin synthetic rootfs expectations and assert that the
  status, watcher, and blocker-summary surfaces preserve the fields.

## Verification

```text
bash -n scripts/check-p-mustang-lane-status.sh
bash -n scripts/watch-p-mustang-build-machine-status.sh
bash -n scripts/watch-p-mustang-lane-status.sh
bash -n scripts/summarize-p-mustang-018-blocker.sh
bash -n scripts/test-p-mustang-018-attended-preflight.sh
bash -n scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/watch-p-mustang-lane-status.sh scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-watcher-source-ref-env.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-attended-preflight.sh
```

Live no-device status sample:

```text
/tmp/p-mustang-rootfs-status-surface-24c8382.txt
lane_status=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
mustang_018_build_machine_wakeup_freshness_result=CURRENT
mustang_018_build_machine_wakeup_expected_rootfs_source_ref=ab5a58e7b91fabba75f95ec72bf9e69a8b341dce
mustang_018_build_machine_wakeup_expected_rootfs_doc_path=docs/pixel-rootfs-target-decision.md
mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches=yes
mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches=yes
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_gap_count=25
d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
```

The blocker summary for that same status file reports:

```text
build_machine_wakeup_freshness_result=CURRENT
build_machine_wakeup_expected_rootfs_source_ref=ab5a58e7b91fabba75f95ec72bf9e69a8b341dce
build_machine_wakeup_expected_rootfs_doc_path=docs/pixel-rootfs-target-decision.md
build_machine_wakeup_rootfs_expected_source_ref_matches=yes
build_machine_wakeup_rootfs_expected_doc_path_matches=yes
```

## Result

Porcelain remains blocked on attended 018 execution, operator availability, and
shared claims/locks. The useful unattended gain is that a stale or mismatched D6
rootfs packet is now visible from the same status, watcher, and blocker
artifacts an operator would already inspect before an attended handoff.
