# P-MUSTANG Green 018 Next-Action Reprioritization

Date: 2026-05-04T19:40:32Z
Lane: P-MUSTANG / Porcelain
Scope: no-device classifier and status logic

## Summary

P-GREEN's completed 018 review exposed two facts at the same time:

- `verdict=BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN`
- `dp_altmode_active=yes`

The first P-MUSTANG intake of that review classified the next action as
`READY_DP_ALTMODE_FOLLOWUP`, because `dp_altmode_active=yes` overrode the
power-chain verdict. A source-only review found that this was too aggressive for
Porcelain.

Historical P-MUSTANG evidence in LLP 0130 already says the
`pixel-d4-displayport-altmode-writability-002a-v2` run proved
`mode1/active` was writable from stage0, but also concluded that DP clear was
not the right next step in isolation. The same evidence moved the Pixel USB
blocker toward role-switch supplier, bind, and power/TCPCI-chain state.

## Change

`scripts/classify-p-mustang-018-review-next-action.sh` now keeps supplier/defer
evidence as the strongest branch, then lets concrete power/regulator/PSY gaps
win before DisplayPort-altmode follow-up. `dp_altmode_active=yes` still maps to
`READY_DP_ALTMODE_FOLLOWUP` when the review is otherwise inconclusive, but it
does not override `BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN`.

`scripts/check-p-mustang-lane-status.sh` also no longer loses the reviewed
Green 018 signal when `p-green-module-bind-audit-018-runs/latest` points at a
fresh dry-run with no `review.txt`. Unless
`P_GREEN_MODULE_BIND_AUDIT_018_SUMMARY` is explicitly set, it uses `latest` only
when that run has a review, otherwise it falls back to the newest reviewed Green
018 summary. The status file records the choice in
`green_module_bind_audit_018_summary_source`.

For a power-chain review with no supplier/defer evidence, the P-MUSTANG status
next action is now:

```text
next_result=READY_POWER_TCPCI_CHAIN_FIX
next_candidate=pixel_power_supply_regulator_bind_followup
phone_run_authorized=no
```

After the P-GREEN Google CPM refresh, the live reviewed `20260504T191646Z`
packet also exposes deferred/supplier evidence, which is stronger than the
power/regulator branch. The build-machine P-MUSTANG status now reports:

```text
green_module_bind_audit_018_summary_source=reviewed_summary_fallback
green_module_bind_audit_018_review_next_result=READY_SUPPLIER_DEFER_FOLLOWUP
green_module_bind_audit_018_review_next_candidate=pixel_role_switch_supplier_bind_followup
green_module_bind_audit_018_review_phone_run_authorized=no
```

This remains no-device, no-phone-run authorization. It only makes the unattended
Porcelain status point at the stronger source-backed blocker while the operator
is unavailable.

## Verification

```text
bash -n scripts/classify-p-mustang-018-review-next-action.sh scripts/test-p-mustang-018-next-action.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/check-p-mustang-lane-status.sh
scripts/test-p-mustang-018-next-action.sh
scripts/test-p-mustang-018-attended-preflight.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t" || exit $?; done
```

The new fixture `power_chain_with_dp_altmode` proves that a power-chain verdict
with `dp_altmode_active=yes` remains `READY_POWER_TCPCI_CHAIN_FIX`.
The preflight fixture also covers the `latest` dry-run/no-review fallback and
expects `green_module_bind_audit_018_summary_source=reviewed_summary_fallback`.
