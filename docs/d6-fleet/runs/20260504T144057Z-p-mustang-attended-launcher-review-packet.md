# 20260504T144057Z P-MUSTANG Attended Launcher Review Packet

Lane: `P-MUSTANG`
Attention: unattended / no-device launcher hardening
Status: verified locally

## Purpose

After a future attended Porcelain 018 run, the Mac launcher should not leave a
manual second command as the handoff between evidence capture and next-action
classification. This update wires
`scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute` to run
the remote no-device review packet automatically after the remote 018 runner
returns successfully.

The launcher now records:

- `post_run_review_packet_summary`
- `post_run_review_packet_log`
- `post_run_review_packet_exit_code`
- `post_run_review_packet_packet_result`
- `post_run_review_packet_next_candidate`
- `post_run_review_packet_next_action`
- `post_run_review_packet_phone_run_authorized`
- `post_run_review_packet_status`

## Safety

- Dry-run mode is unchanged and still only runs the remote artifact gate.
- The automatic packet step runs only after the remote runner exits `0`.
- The packet command is `scripts/review-p-mustang-018-and-plan-next.sh
  --wrapper-summary <wrapper-summary>`, which is read-only and does not run
  `adb`, `fastboot`, USB inventory, board claims, locks, or `say`.
- Packet exit codes are recorded but do not override the remote runner exit
  code; `BLOCKED_REVIEW_GAPS` or `BLOCKED_INCONCLUSIVE_SOURCE_REVIEW` are
  review outcomes, not evidence that the phone runner itself failed.

## Verification

Local no-device verification:

```sh
bash -n scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
git diff --check -- scripts/run-p-mustang-module-bind-audit-018-attended-local.sh docs/d6-fleet/runs/20260504T144057Z-p-mustang-attended-launcher-review-packet.md
```

Dry-run verification:

```text
local_summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T144140Z/summary.txt
execute=no
remote_ref_status=match
remote_git_status_count=0
remote_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
remote_gate_gap_count=0
remote_probe_boot_policy_status=pass
result=DRY_RUN_COMPLETE
```

Execute-preflight guard verification, with only the local dirty launcher override
allowed so the no-device preflight path could run:

```text
command=./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute --hook-timeout 1 --allow-local-launcher-dirty
local_summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T144213Z/summary.txt
execute_preflight_attended_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
execute_preflight_gap_count=17
execute_preflight_lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
execute_preflight_board_claim_blockers=operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
execute_preflight_lock_blockers=build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
result=BLOCKED_REMOTE_ATTENDED_PREFLIGHT
```

P-MUSTANG remains blocked until the operator is present and the P-MUSTANG board
rows/filesystem locks are fresh.
