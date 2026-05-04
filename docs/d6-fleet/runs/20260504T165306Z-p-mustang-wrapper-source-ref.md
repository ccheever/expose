# 20260504T165306Z P-MUSTANG Wrapper Source Ref

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device provenance bookkeeping

## Purpose

Make the Mac-side build-machine wake-up wrapper self-describing: each local
wrapper summary now records the wrapper checkout source ref, source-ref status,
repo root, and whether `--sync-remote` was used. This reduces ambiguity after
doc-only commits or local packet refreshes.

## Change

Updated:

- `scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`

New wrapper summary fields:

```text
wrapper_repo_root=/Users/ccheever/projects/expose
wrapper_source_ref=<local git HEAD>
wrapper_source_ref_status=local_git_head
sync_remote=yes|no
```

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Verification

Local checks:

```sh
bash -n scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
```

Result:

```text
PASS p-mustang-018-build-machine-wakeup-packet
```

Post-push build-machine verification:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git fetch --quiet origin main && git merge --ff-only origin/main'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && bash -n scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh && ./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh'
```

Result:

```text
0e9768e6216f4f8e1100b6294766d65c3afe6995
PASS p-mustang-018-build-machine-wakeup-packet
```

Real no-device wrapper run:

```sh
./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote --minutes 45
```

Result: expected `rc=3`.

Key fields:

```text
wrapper_result=REMOTE_PACKET_BLOCKED
wrapper_source_ref=0e9768e6216f4f8e1100b6294766d65c3afe6995
wrapper_source_ref_status=local_git_head
sync_remote=yes
remote_mustang_018_source_ref=0e9768e6216f4f8e1100b6294766d65c3afe6995
remote_mustang_018_build_machine_wakeup_packet_command=./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_gap_count=25
local_run_dir=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T165306Z
```

## Outcome

Ready, still blocked. The wrapper now proves which local source ref produced
the mirrored packet and whether it synchronized the remote checkout first.
Porcelain remains blocked on operator availability, live P-MUSTANG claims and
locks, and missing D6 evidence.
