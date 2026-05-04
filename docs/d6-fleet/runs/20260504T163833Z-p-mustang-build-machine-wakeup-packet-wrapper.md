# 20260504T163833Z P-MUSTANG Build-Machine Wake-Up Packet Wrapper

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device remote handoff mirror

## Purpose

Prepare an authoritative Porcelain wake-up packet from the build-machine
checkout, then mirror the resulting packet back to the Mac. This keeps the
operator handoff tied to the build-machine D6 audit and lane status instead of
depending on a local Mac-only status sample.

## Change

Added:

- `scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`

The wrapper runs `scripts/prepare-p-mustang-018-wakeup-packet.sh` over SSH on
`build-machine`, copies the packet directory back with `scp`, and writes a
local `local-wrapper-summary.txt` with remote status, D6 audit, source-ref, and
download fields.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Verification

Static and fixture checks:

```sh
bash -n scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/prepare-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
```

Result:

```text
PASS p-mustang-018-build-machine-wakeup-packet
```

Temporary real no-device SSH smoke:

```sh
./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh \
  --local-output-root /tmp/p-mustang-build-machine-wakeup-real.sWWJ7w \
  --remote-output-root /tmp/p-mustang-build-machine-wakeup-remote-20260504T163809Z \
  --minutes 45
```

Result: expected `rc=3`.

Persistent no-device packet:

```sh
./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --minutes 45
```

Result: expected `rc=3`.

Key fields:

```text
wrapper_result=REMOTE_PACKET_BLOCKED
remote_packet_result=BLOCKED_OPERATOR_OR_CLAIMS
remote_lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
remote_mustang_018_source_ref=88063e953d16ec175f280af17e57ea10ab0b1f3c
remote_mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_gap_count=25
remote_run_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/20260504T163833Z
local_run_dir=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T163833Z
```

Post-push build-machine sync and verification:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git fetch --quiet origin main && git merge --ff-only origin/main'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && bash -n scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/prepare-p-mustang-018-wakeup-packet.sh'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && ./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh'
```

Result:

```text
2e628b74f31b7d8ddd224514f8e1d4d94ccdb123
PASS p-mustang-018-build-machine-wakeup-packet
```

Post-sync persistent packet:

```sh
./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote --minutes 45
```

Result: expected `rc=3`.

Key fields:

```text
wrapper_result=REMOTE_PACKET_BLOCKED
remote_packet_result=BLOCKED_OPERATOR_OR_CLAIMS
remote_lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
remote_mustang_018_source_ref=2e628b74f31b7d8ddd224514f8e1d4d94ccdb123
remote_mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_gap_count=25
remote_run_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/20260504T164111Z
local_run_dir=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T164111Z
```

## Outcome

Useful, still blocked. The Mac can now produce a build-machine-backed
Porcelain handoff packet while the operator is unavailable. D6 remains blocked
until the operator returns and P-MUSTANG owns the required live board rows and
source-ref-matching lock files.
