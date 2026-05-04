# 20260504T162447Z P-MUSTANG Wake-Up Packet Status Field

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device status handoff integration

## Purpose

Make the standard P-MUSTANG status and blocker artifacts point at the new
one-command 018 wake-up packet. This prevents the next attended window from
depending on lane docs alone to discover the packet command.

## Change

Updated:

- `scripts/check-p-mustang-lane-status.sh`
- `scripts/summarize-p-mustang-018-blocker.sh`
- `scripts/prepare-p-mustang-018-wakeup-packet.sh`
- `scripts/test-p-mustang-018-attended-preflight.sh`
- `scripts/test-p-mustang-018-blocker-summary.sh`
- `scripts/test-p-mustang-018-wakeup-packet.sh`

New status field:

```text
mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
```

The blocker summary now mirrors it as:

```text
wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
```

The packet summary and operator handoff also include the command.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, SSH, or `say` alert was run.

## Verification

```sh
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/summarize-p-mustang-018-blocker.sh scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-wakeup-packet.sh
bash -n scripts/check-p-mustang-lane-status.sh scripts/summarize-p-mustang-018-blocker.sh scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
```

Results:

```text
PASS ready status=READY_FOR_018_ATTENDED_EXECUTE gaps=0
PASS operator_unavailable status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING gaps=1
PASS missing_lock status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS source_ref_mismatch status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS expired_claim status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=6
PASS local_wrapper_previous source=local_attended_remote_wrapper
PASS p-mustang-018-blocker-summary
PASS p-mustang-018-wakeup-packet
```

Local no-device smoke:

```sh
./scripts/prepare-p-mustang-018-wakeup-packet.sh \
  --output-root /tmp/p-mustang-wakeup-command-real.ituLvf \
  --minutes 45
```

Result: expected `rc=3`.

Key fields:

```text
packet_result=BLOCKED_OPERATOR_OR_CLAIMS
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
claim_plan_command=./scripts/print-p-mustang-018-claim-plan.sh
wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
```

Post-push build-machine sync and verification:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git fetch --quiet origin main && git merge --ff-only origin/main'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && bash -n scripts/check-p-mustang-lane-status.sh scripts/summarize-p-mustang-018-blocker.sh scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-wakeup-packet.sh'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && ./scripts/test-p-mustang-018-attended-preflight.sh && ./scripts/test-p-mustang-018-blocker-summary.sh && ./scripts/test-p-mustang-018-wakeup-packet.sh'
```

Build-machine no-device packet:

```sh
./scripts/prepare-p-mustang-018-wakeup-packet.sh \
  --output-root /tmp/p-mustang-wakeup-command-build.YvxAsF \
  --minutes 45
```

Result: expected `rc=3`.

Key build-machine fields:

```text
packet_result=BLOCKED_OPERATOR_OR_CLAIMS
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
source_ref_blocker=no
source_ref_blockers=none
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
```

## Outcome

Ready, still blocked. The normal status path now advertises the wake-up packet
command, but 018 remains blocked until an operator is present and live
P-MUSTANG board rows plus source-ref-matching lock files exist.
