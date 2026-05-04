# 20260504T163035Z P-MUSTANG Watchers Wake-Up Packet Command

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device watcher handoff integration

## Purpose

Carry the one-command 018 wake-up packet path through the normal P-MUSTANG
watcher surfaces. Status and blocker summaries already advertise
`mustang_018_wakeup_packet_command`; this change makes local and build-machine
watchers publish it in live progress, final summaries, stdout, and future
status-change hook environments.

## Change

Updated:

- `scripts/watch-p-mustang-lane-status.sh`
- `scripts/watch-p-mustang-build-machine-status.sh`
- `scripts/test-p-mustang-watcher-source-ref-env.sh`

New watcher field:

```text
mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
```

New hook environment variable:

```text
P_MUSTANG_018_WAKEUP_PACKET_COMMAND=./scripts/prepare-p-mustang-018-wakeup-packet.sh
```

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Verification

Static and fixture checks:

```sh
git diff --check -- scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-watcher-source-ref-env.sh
bash -n scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
```

Result:

```text
PASS p-mustang-watcher-source-ref-env
```

Local no-device watcher smoke:

```sh
./scripts/watch-p-mustang-lane-status.sh \
  --status-root /tmp/p-mustang-watch-wakeup-local.icgJXl \
  --interval-seconds 1 \
  --max-iterations 1
```

Result: expected `rc=3`.

Key local fields:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
source_ref_blocker=no
final_result=TIMEOUT_BASELINE_STATUS
```

Build-machine SSH no-device watcher smoke:

```sh
./scripts/watch-p-mustang-build-machine-status.sh \
  --status-root /tmp/p-mustang-watch-wakeup-ssh.gDKKFt \
  --remote-status-root /tmp/p-mustang-watch-wakeup-remote-20260504T163035Z \
  --interval-seconds 1 \
  --max-iterations 1
```

Result: expected `rc=3`.

Key SSH fields:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
source_ref_blocker=no
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
final_result=TIMEOUT_BASELINE_STATUS
```

Post-push build-machine sync and verification:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git fetch --quiet origin main && git merge --ff-only origin/main'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && bash -n scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-watcher-source-ref-env.sh'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && ./scripts/test-p-mustang-watcher-source-ref-env.sh'
```

Build-machine no-device watcher:

```sh
./scripts/watch-p-mustang-lane-status.sh \
  --status-root /tmp/p-mustang-watch-wakeup-build.0ceSjI \
  --interval-seconds 1 \
  --max-iterations 1
```

Result: expected `rc=3`.

Key build-machine fields:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_source_ref=276a41a4484a321c5f013e2346882b077730878e
mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
source_ref_blocker=no
source_ref_blockers=none
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
final_result=TIMEOUT_BASELINE_STATUS
```

## Outcome

Ready, still blocked. Watcher users now see the packet command directly, but
Porcelain still needs an attended operator window plus live P-MUSTANG board rows
and source-ref-matching locks before 018 can run.
