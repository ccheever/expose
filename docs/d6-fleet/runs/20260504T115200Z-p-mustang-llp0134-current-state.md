# 20260504T115200Z P-MUSTANG LLP 0134 Current State

Lane: `P-MUSTANG`
Attention: unattended / source documentation
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Change

Updated the P-MUSTANG guidance in LLP 0134 to match the current Porcelain lane
state:

- Green's reviewed MAX77759/TCPCI force-path result matched the P-MUSTANG 017
  split, closing that exact candidate for Porcelain.
- The only prepared Porcelain phone action is now the source-backed 018
  read-only module/bind/supplier diagnostic.
- 018 dry-runs with `gate_gap_count=0`, but execution remains blocked while the
  operator is unavailable and the P-MUSTANG board rows/filesystem locks are
  absent.
- P-MUSTANG must not run unattended phone commands, ADB/fastboot probes,
  cable-dependent checks, or `say` alerts while the operator is unavailable.

Also refreshed the `@ref` gloss in
`scripts/check-p-mustang-lane-status.sh` so it points at the current 018
operator/claim-gated status path rather than the older Green-wait state.

## Verification

Checked the shell syntax:

```sh
bash -n scripts/check-p-mustang-lane-status.sh
```

Then ran the build-machine no-device lane status after syncing the checkout:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && \
  EXPOSE_BUILD_ROOT=/home/ccheever/expose-build \
  ./scripts/check-p-mustang-lane-status.sh \
  --status-file /tmp/p-mustang-status-after-preflight-fields.txt'
```

Observed:

```text
check_device=no
board_operator_status=unavailable-asleep-no-attended-runs
mustang_018_summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T114638Z/summary.txt
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
intake_result=BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE
green_max77759_review_result=FAIL_MATCHES_BASELINE_SPLIT
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
exit_status=3
```

## Result

P-MUSTANG remains blocked. The source-of-truth guidance now matches the current
next action: wait for operator availability, claim the P-MUSTANG resources and
locks, then run the prepared 018 attended local launcher.
