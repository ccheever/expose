# 20260504T190722Z P-MUSTANG 018 Power Next Action

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Status: ready, no phone run
Classification: no-device post-018 review hardening

## Summary

The 018 reviewer now emits retained power-supply and regulator signals, but the
P-MUSTANG next-action classifier was not carrying those fields forward. The
classifier now surfaces those review fields and uses them to split the generic
power/TCPCI branch into more useful post-run candidates:

- `pixel_power_supply_regulator_bind_followup` when regulator class,
  `regulator.2`, USB power-supply `uevent`, or TCPM power-supply `uevent`
  evidence is missing;
- `pixel_vbus_current_negotiation_followup` when the power-supply/regulator
  bind evidence is present but voltage/current evidence is missing.

This keeps the attended 018 run useful even if it returns a negative keyboard
result: the review packet should now name the next source-backed power branch
instead of collapsing everything into a broad `READY_POWER_TCPCI_CHAIN_FIX`.

No `adb`, `fastboot`, board edits, lock writes, `say`, or phone commands were
run.

## Changes

- `scripts/classify-p-mustang-018-review-next-action.sh`
  - Reads and emits `regulator_class_present`, `regulator_2_present`,
    `fixed_usb_vreg_paths`, USB/TCPM power `uevent` fields, and USB/TCPM
    voltage/current fields from reviewed 018 output.
  - Emits `power_refresh_fields_present`.
  - Selects more specific power follow-up candidates when those fields are
    present.
- `scripts/test-p-mustang-018-next-action.sh`
  - Adds no-device fixtures for the regulator-bind branch and the VBUS/current
    branch.

## Verification

```text
bash -n scripts/classify-p-mustang-018-review-next-action.sh scripts/test-p-mustang-018-next-action.sh scripts/review-p-mustang-018-and-plan-next.sh
./scripts/test-p-mustang-018-next-action.sh
PASS power_regulator_branch next_candidate=pixel_power_supply_regulator_bind_followup
PASS vbus_current_branch next_candidate=pixel_vbus_current_negotiation_followup

./scripts/test-p-mustang-018-review-packet.sh
PASS supplier_followup packet_result=READY_SUPPLIER_DEFER_FOLLOWUP
PASS review_gaps packet_result=BLOCKED_REVIEW_GAPS
PASS inconclusive_source_review packet_result=BLOCKED_INCONCLUSIVE_SOURCE_REVIEW
PASS default_output latest_packet=READY_SUPPLIER_DEFER_FOLLOWUP
```

## Result

P-MUSTANG remains blocked on the attended 018 module/bind audit before rootfs
persistence. The post-run review path is sharper once that attended evidence
exists.
