# 20260504T113435Z P-MUSTANG Status 018 Ready Operator Block

Lane: `P-MUSTANG`
Attention: unattended / no-device status only
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Change

Updated `scripts/check-p-mustang-lane-status.sh` so the unattended lane status
file includes:

- board `Operator status`;
- latest P-MUSTANG 018 dry-run summary path;
- P-MUSTANG 018 result and `gate_gap_count`;
- P-MUSTANG 018 artifact gate status fields;
- `next_p_mustang_action`.

When the Green MAX77759 result is reviewed negative, the P-MUSTANG 018 dry-run
is ready, and the board says the operator is unavailable/asleep, the lane now
reports:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
```

instead of only the older `BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE` status.

## Verification

Copied the patched status checker to the build-machine P-MUSTANG checkout and
ran it without `--check-device`:

```sh
EXPOSE_BUILD_ROOT=/home/ccheever/expose-build \
  ./scripts/check-p-mustang-lane-status.sh \
  --status-file /tmp/p-mustang-status-018-ready.txt
```

Observed:

```text
status_rc=3
board_operator_status=unavailable-asleep-no-attended-runs
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_probe_init_boot_status=pass
mustang_018_artifact_sha256s_status=pass
intake_result=BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE
green_max77759_review_result=FAIL_MATCHES_BASELINE_SPLIT
d6_audit_result=FAIL_D6_INCOMPLETE
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
exit_status=3
```

This keeps the true D6 blocker visible while still preserving the reviewed
negative Green MAX77759 context and the failed Porcelain D6 audit.
