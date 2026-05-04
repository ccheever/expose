# 20260504T172917Z P-MUSTANG Wrapper Inline Freshness

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device packet freshness guard

## Purpose

Make the build-machine wake-up wrapper append the packet freshness result to
`local-wrapper-summary.txt` automatically. The previous commit added a separate
freshness checker and advertised the command, but a reader still had to run the
checker to know whether the mirrored packet matched the current checkout. The
wrapper now records that result inline.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

`scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh` now runs the
local no-device freshness checker after writing the wrapper summary and appends:

```text
local_freshness_check_exit_code=<rc>
local_freshness_check_file=<packet dir>/freshness-check.txt
local_freshness_check_stderr=<packet dir>/freshness-check-stderr.txt
local_packet_freshness_result=<CURRENT|STALE_OR_INCOMPLETE|...>
local_packet_freshness_gap_count=<count>
local_packet_freshness_gaps=<csv or none>
```

`scripts/test-p-mustang-018-build-machine-wakeup-packet.sh` covers the
unsynced fake-wrapper case, where the inline result is intentionally
`STALE_OR_INCOMPLETE`.

## Verification

Local checks:

```sh
bash -n scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
```

Results:

```text
PASS p-mustang-018-build-machine-wakeup-packet
PASS p-mustang-018-wakeup-packet-current
```

Build-machine checks after fast-forward:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git fetch --quiet origin main && git merge --ff-only origin/main && bash -n scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-wakeup-packet-current.sh && ./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh && ./scripts/test-p-mustang-018-wakeup-packet-current.sh'
```

Result:

```text
4586d66c884b9f5420a9528c0c60c79f2a9922cf
PASS p-mustang-018-build-machine-wakeup-packet
PASS p-mustang-018-wakeup-packet-current
```

Regenerated build-machine packet:

```sh
./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote --minutes 45
```

Result: expected `rc=3`.

Key fields:

```text
wrapper_result=REMOTE_PACKET_BLOCKED
wrapper_source_ref=4586d66c884b9f5420a9528c0c60c79f2a9922cf
remote_mustang_018_source_ref=4586d66c884b9f5420a9528c0c60c79f2a9922cf
remote_d6_gap_summary_result=BLOCKED_D6_INCOMPLETE
remote_d6_gap_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
local_freshness_check_exit_code=0
local_packet_freshness_result=CURRENT
local_packet_freshness_gap_count=0
local_packet_freshness_gaps=none
```

## Outcome

Ready, still blocked. The wrapper summary now carries its own packet freshness
verdict, so a future attended window can reject stale wake-up artifacts before
board rows, lock files, or any phone command are involved.
