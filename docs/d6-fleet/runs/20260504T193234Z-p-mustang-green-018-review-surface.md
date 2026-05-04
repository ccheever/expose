# 20260504T193234Z P-MUSTANG Green 018 Review Surface

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Status: blocked, no phone run
Classification: cross-lane evidence intake

## Summary

Green's attended 018 module/bind audit completed and classified the Pixel USB
failure as a missing power/TCPCI chain with DP altmode active:

```text
review_result=PASS_018_BIND_AUDIT_CLASSIFIED
review_verdict=BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN
gcpm_present=no
dp_altmode_active=yes
downstream=no
hid=no
input=no
usb_comm_true=no
next_result=READY_DP_ALTMODE_FOLLOWUP
next_candidate=pixel_displayport_altmode_clear_followup
phone_run_authorized=no
```

`scripts/check-p-mustang-lane-status.sh` now classifies the latest Green 018
review passively and records the review next-action fields in the P-MUSTANG
status file. This lets the Porcelain lane learn from Green's sacrificial Pixel
run without treating Green evidence as Porcelain D6 proof or authorizing a
Porcelain phone run.

No `adb`, `fastboot`, board edits, lock writes, `say`, or phone commands were
run from the P-MUSTANG lane.

## Changes

- `scripts/check-p-mustang-lane-status.sh`
  - Adds optional `P_GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG`.
  - Defaults the Green 018 review log to `review.txt` next to the selected
    Green 018 summary.
  - Runs the read-only P-MUSTANG 018 next-action classifier against that review.
  - Emits Green 018 review result, verdict, DP-altmode/power presence, next
    candidate, next action, and phone authorization fields.
- `scripts/test-p-mustang-018-attended-preflight.sh`
  - Adds a Green 018 review fixture proving the DP-altmode follow-up fields are
    surfaced while phone authorization stays `no`.

## Verification

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-attended-preflight.sh
```

## Result

P-MUSTANG remains blocked on D6. The Green 018 result gives the Porcelain lane a
better next hypothesis to review, but it does not satisfy any Porcelain D6
deliverable by itself.
