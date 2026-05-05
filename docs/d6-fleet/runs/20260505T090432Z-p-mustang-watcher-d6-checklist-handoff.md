# P-MUSTANG Watcher D6 Checklist Handoff

**Time:** 2026-05-05T09:04:32Z
**Lane:** P-MUSTANG / Porcelain
**Result:** current-source unattended handoff refreshed, D6 still incomplete
**Touches phone:** no
**Mutates board or locks:** no
**Uses `adb`/`fastboot`:** no
**Uses `say`:** no

## Objective

Keep Porcelain useful while the operator is unavailable by making the D6
prompt-to-artifact checklist visible in both watcher surfaces, not just in the
status checker and wake-up packet. This gives the next attended operator window
a direct PASS/GAP view in progress files, final summaries, status-change
environments, and stdout.

## Change

Commit `9d95464d3eb72d92525d64e81613bdc2d812f7e5` updates:

- `scripts/watch-p-mustang-lane-status.sh`
- `scripts/watch-p-mustang-build-machine-status.sh`
- `scripts/test-p-mustang-watcher-source-ref-env.sh`

The watchers now surface:

```text
mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items=...
mustang_018_build_machine_wakeup_remote_d6_checklist_lane_identity_status=PASS
mustang_018_build_machine_wakeup_remote_d6_checklist_rootfs_bundle_review_status=PASS
mustang_018_build_machine_wakeup_remote_d6_checklist_keyboard_shell_input_status=GAP
```

and the corresponding `final_...` summary fields and
`P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_D6_CHECKLIST_*` status-change
environment variables.

## Current Handoff Artifacts

The current source ref is
`9d95464d3eb72d92525d64e81613bdc2d812f7e5`.

Fresh no-device artifacts:

```text
dry_run_summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260505T090150Z/summary.txt
build_machine_wakeup_summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260505T090228Z/local-wrapper-summary.txt
local_wakeup_summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/20260505T090251Z/summary.txt
local_watcher_summary=/tmp/p-mustang-local-watch-checklist-9d95464/20260505T090323Z/summary.txt
build_machine_watcher_summary=/tmp/p-mustang-build-watch-checklist-9d95464/20260505T090323Z/summary.txt
```

Selected current fields:

```text
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
source_ref_blocker=no
mustang_018_build_machine_wakeup_freshness_result=CURRENT
mustang_018_build_machine_wakeup_remote_attended_preflight_effective_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
mustang_018_build_machine_wakeup_remote_attended_preflight_effective_gap_count=17
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_gap_count=25
d6_checklist_lane_identity_status=PASS
d6_checklist_rootfs_bundle_review_status=PASS
d6_checklist_keyboard_shell_input_status=GAP
```

## Blocker

Porcelain is not blocked by stale source evidence. It is blocked because the
next phone action is still attended:

- the operator is unavailable;
- the P-MUSTANG board rows are not claimed;
- the P-MUSTANG filesystem locks are missing or held by P-GREEN;
- P-GREEN still owns shared Pixel ADB/fastboot/destructive resources.

The next phone command remains:

```sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
```

but only after a fresh claim plan names P-MUSTANG for `operator`,
`powered-hub-keyboard`, `build-machine-adb-server`, `build-machine-fastboot`,
`build-machine-usb-p-mustang`, and `pixel-destructive-write`, with matching
filesystem locks.

## Verification

All verification was unattended and no-device:

```sh
bash -n scripts/watch-p-mustang-lane-status.sh \
  scripts/watch-p-mustang-build-machine-status.sh \
  scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
git diff --check -- scripts/watch-p-mustang-lane-status.sh \
  scripts/watch-p-mustang-build-machine-status.sh \
  scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote
./scripts/prepare-p-mustang-018-wakeup-packet.sh
./scripts/check-p-mustang-018-wakeup-packet-current.sh \
  --summary /Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/20260505T090251Z/summary.txt
./scripts/check-p-mustang-lane-status.sh
./scripts/watch-p-mustang-lane-status.sh \
  --max-iterations 1 --interval-seconds 1 \
  --status-root /tmp/p-mustang-local-watch-checklist-9d95464
./scripts/watch-p-mustang-build-machine-status.sh \
  --sync-remote --max-iterations 1 --interval-seconds 1 \
  --status-root /tmp/p-mustang-build-watch-checklist-9d95464
```

`check-p-mustang-lane-status.sh` still exits `3`, as expected, because D6 is
incomplete and the attended 018 execution is blocked by operator/claim/lock
state.
