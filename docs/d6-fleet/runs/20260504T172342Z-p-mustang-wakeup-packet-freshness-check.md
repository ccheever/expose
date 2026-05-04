# 20260504T172342Z P-MUSTANG Wake-Up Packet Freshness Check

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device packet freshness guard

## Purpose

Add a host-side freshness check for the mirrored P-MUSTANG build-machine
wake-up packet. This closes a recurring handoff hazard: after docs-only commits
or source churn, a packet on disk can still be useful but no longer match the
current checkout's source ref. The new checker makes that explicit without
touching Porcelain.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

Added:

```text
scripts/check-p-mustang-018-wakeup-packet-current.sh
scripts/test-p-mustang-018-wakeup-packet-current.sh
```

The checker reads a local wrapper summary, defaults to the `latest` Mac mirror,
and verifies:

- local wrapper source ref equals expected current source ref;
- remote packet source ref equals expected current source ref;
- `sync_remote=yes`, unless explicitly allowed unsynced;
- wrapper result is `REMOTE_PACKET_READY` or `REMOTE_PACKET_BLOCKED`;
- mirrored packet summary, D6 gap file, and D6 gap summary file exist;
- remote D6 gap summary fields are present.

`scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh` now prints:

```text
local_freshness_check_command=./scripts/check-p-mustang-018-wakeup-packet-current.sh --summary <local-wrapper-summary>
```

## Verification

Local fixture checks:

```sh
bash -n scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
```

Results:

```text
PASS p-mustang-018-wakeup-packet-current
PASS p-mustang-018-build-machine-wakeup-packet
```

Build-machine fixture checks after fast-forward:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git fetch --quiet origin main && git merge --ff-only origin/main && bash -n scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh && ./scripts/test-p-mustang-018-wakeup-packet-current.sh && ./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh'
```

Result:

```text
f8d760095b63971a1d4bd3a5c2fd9a86106ba490
PASS p-mustang-018-wakeup-packet-current
PASS p-mustang-018-build-machine-wakeup-packet
```

Regenerated build-machine packet:

```sh
./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote --minutes 45
```

Result: expected `rc=3`.

Key fields:

```text
wrapper_result=REMOTE_PACKET_BLOCKED
wrapper_source_ref=f8d760095b63971a1d4bd3a5c2fd9a86106ba490
local_run_dir=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T172342Z
local_freshness_check_command=./scripts/check-p-mustang-018-wakeup-packet-current.sh --summary /Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T172342Z/local-wrapper-summary.txt
remote_mustang_018_source_ref=f8d760095b63971a1d4bd3a5c2fd9a86106ba490
remote_d6_gap_summary_result=BLOCKED_D6_INCOMPLETE
remote_d6_gap_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
```

Freshness check against the live `latest` mirror:

```sh
./scripts/check-p-mustang-018-wakeup-packet-current.sh
```

Result:

```text
packet_freshness_result=CURRENT
expected_source_ref=f8d760095b63971a1d4bd3a5c2fd9a86106ba490
wrapper_source_ref=f8d760095b63971a1d4bd3a5c2fd9a86106ba490
remote_mustang_018_source_ref=f8d760095b63971a1d4bd3a5c2fd9a86106ba490
wrapper_source_ref_matches=yes
remote_source_ref_matches=yes
sync_remote_ok=yes
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_gap_count=25
remote_d6_gap_summary_result=BLOCKED_D6_INCOMPLETE
freshness_gap_count=0
freshness_gaps=none
```

## Outcome

Ready, still blocked. The live packet is now checkable for currentness before
the operator claims board rows or creates locks. The D6 blocker is unchanged:
Porcelain still needs attended 018 keyboard/USB evidence before any Pixel
rootfs persistence work.
