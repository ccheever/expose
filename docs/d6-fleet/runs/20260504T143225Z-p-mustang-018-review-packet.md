# 20260504T143225Z P-MUSTANG 018 Review Packet

Lane: `P-MUSTANG`
Attention: unattended / no-device
Status: verified locally

## Purpose

After the attended Porcelain 018 run completes, the lane needs a single
read-only command that turns retained evidence into an actionable next packet
without improvising at the board. This adds:

- `scripts/review-p-mustang-018-and-plan-next.sh`
- `scripts/test-p-mustang-018-review-packet.sh`

The packet script runs the existing P-MUSTANG 018 reviewer, feeds the review
output into `scripts/classify-p-mustang-018-review-next-action.sh`, and writes
`review.txt`, `next-action.txt`, stderr captures, and `summary.txt`.

## Safety

- Does not run `adb`, `fastboot`, USB inventory, board claims, filesystem
  locks, or `say`.
- Does not authorize a phone run. `phone_run_authorized` remains `no` in the
  classifier output even for `READY_*` packets; those outputs mean board review
  and successor preparation, not immediate Porcelain execution.
- Uses the same reviewer arguments as
  `scripts/review-p-mustang-module-bind-audit-018.sh`, so it can review the
  default latest wrapper summary or a specific `--wrapper-summary`,
  `--run-summary`, or `--evidence-dir`.

## Output

Default packets are written under:

```text
$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-review-packets/<timestamp>/
```

with `latest` updated to the newest packet. For tests or manual triage, pass
`--output-dir DIR`.

## Verification

Local no-device verification:

```sh
bash -n scripts/review-p-mustang-018-and-plan-next.sh scripts/test-p-mustang-018-review-packet.sh
./scripts/test-p-mustang-018-review-packet.sh
git diff --check -- scripts/review-p-mustang-018-and-plan-next.sh scripts/test-p-mustang-018-review-packet.sh docs/d6-fleet/runs/20260504T143225Z-p-mustang-018-review-packet.md
```

Observed fixture results:

```text
PASS supplier_followup packet_result=READY_SUPPLIER_DEFER_FOLLOWUP
PASS review_gaps packet_result=BLOCKED_REVIEW_GAPS
PASS inconclusive_source_review packet_result=BLOCKED_INCONCLUSIVE_SOURCE_REVIEW
PASS default_output latest_packet=READY_SUPPLIER_DEFER_FOLLOWUP
```

Build-machine verification after pushing commit `0531c38`:

```text
git pull --ff-only origin main
bash -n scripts/review-p-mustang-018-and-plan-next.sh scripts/test-p-mustang-018-review-packet.sh
./scripts/test-p-mustang-018-review-packet.sh
PASS supplier_followup packet_result=READY_SUPPLIER_DEFER_FOLLOWUP
PASS review_gaps packet_result=BLOCKED_REVIEW_GAPS
PASS inconclusive_source_review packet_result=BLOCKED_INCONCLUSIVE_SOURCE_REVIEW
PASS default_output latest_packet=READY_SUPPLIER_DEFER_FOLLOWUP
```

The post-sync no-device status sample
`/tmp/p-mustang-post-review-packet-status-20260504T143825Z.txt` still exits
`3` with `lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY`,
`mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE`,
`mustang_018_gate_gap_count=0`,
`mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING`,
`mustang_018_attended_preflight_gap_count=17`, and
`d6_audit_result=FAIL_D6_INCOMPLETE` / `d6_audit_gap_count=29`.

## Result

Ready. P-MUSTANG remains blocked on operator availability and fresh P-MUSTANG
board/lock claims before 018 execution; this only improves the post-run
no-device triage path.
