# 20260504T135005Z P-MUSTANG 018 Next-Action Classifier

Lane: `P-MUSTANG`
Status: ready; no phone run
Attention: unattended/no-device review classification

## Result

Added `scripts/classify-p-mustang-018-review-next-action.sh`, a read-only
classifier for stdout from `scripts/review-p-mustang-module-bind-audit-018.sh`.
It maps the reviewed 018 evidence fields to the next Porcelain branch, while
still marking `phone_run_authorized=no`; a board review and a new source-backed
capsule are required before any successor phone command.

The classifier covers:

- keyboard/downstream candidate evidence;
- `usb_comm=true` without downstream enumeration;
- missing GCPM/TCPC/MAX77759 bind chain;
- missing TCPM debugfs capture;
- supplier/deferred-probe/device-link follow-up as
  `READY_SUPPLIER_DEFER_FOLLOWUP`;
- DisplayPort altmode follow-up as `READY_DP_ALTMODE_FOLLOWUP`;
- inconclusive review and review-gap blockers.

## Verification

```text
bash -n scripts/classify-p-mustang-018-review-next-action.sh scripts/test-p-mustang-018-next-action.sh
./scripts/test-p-mustang-018-next-action.sh
PASS keyboard_candidate next_result=READY_D4_KEYBOARD_CANDIDATE_REVIEW
PASS missing_power_chain next_result=READY_POWER_TCPCI_CHAIN_FIX
PASS supplier_followup next_result=READY_SUPPLIER_DEFER_FOLLOWUP
PASS dp_altmode_followup next_result=READY_DP_ALTMODE_FOLLOWUP
PASS inconclusive next_result=BLOCKED_INCONCLUSIVE_SOURCE_REVIEW
PASS review_gaps next_result=BLOCKED_REVIEW_GAPS
```

Build-machine verification after syncing
`/home/ccheever/projects/expose-p-mustang-main` to `7caa01e` produced the same
fixture results.

No `adb`, `fastboot`, flash, boot, reboot, USB probe, board claim, lock, or
`say` command was run.
