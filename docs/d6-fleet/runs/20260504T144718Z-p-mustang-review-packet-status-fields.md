# 20260504T144718Z P-MUSTANG Review Packet Status Fields

Lane: `P-MUSTANG`
Attention: unattended / no-device status surface
Status: verified locally

## Purpose

The attended launcher now writes a post-run 018 review packet after a successful
execute, but the normal lane status checker also needs to expose those fields.
This update adds `mustang_018_review_packet_*` fields to
`scripts/check-p-mustang-lane-status.sh`:

- `mustang_018_review_packet_status`
- `mustang_018_review_packet_exit_code`
- `mustang_018_review_packet_result`
- `mustang_018_review_packet_next_candidate`
- `mustang_018_review_packet_next_action`
- `mustang_018_review_packet_phone_run_authorized`
- `mustang_018_review_packet_local_summary`
- `mustang_018_review_packet_remote_output_dir`
- `mustang_018_review_packet_remote_summary`

`scripts/test-p-mustang-018-attended-preflight.sh` now includes a synthetic
post-run review packet fixture and checks that the status checker carries the
packet result, candidate, and phone authorization.

## Safety

This is status-only. It does not run `adb`, `fastboot`, USB inventory, board
claims, locks, or `say`.

## Verification

Local no-device verification:

```sh
bash -n scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-attended-preflight.sh
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh docs/d6-fleet/runs/20260504T144718Z-p-mustang-review-packet-status-fields.md
```

Observed fixture results:

```text
PASS ready status=READY_FOR_018_ATTENDED_EXECUTE gaps=0
PASS operator_unavailable status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING gaps=1
PASS missing_lock status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS expired_claim status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=6
```
