# P-GREEN Module/Bind Audit 018 Reviewer

Time: 2026-05-04T08:51:13Z
Lane: P-GREEN
Attention: host-only review tooling
Classification: ready, no phone command

## Summary

Added `scripts/review-p-green-module-bind-audit-018.sh`, a read-only reviewer
for the future Green 018 module/bind audit run.

The reviewer accepts a guarded wrapper summary, inner Pixel no-handoff run
summary, or postrestore evidence directory. It verifies the P-GREEN serial,
image hashes, stock restore, postrestore stock Android fields, and the retained
`expose-pixel-d4-018-*.txt` metadata evidence before classifying the result.

Classifications:

- `PASS_018_POSITIVE_USB_DELTA_REVIEW_REQUIRED`: downstream/HID/input or
  `usb_comm_true` moved and needs D4 follow-up review.
- `PASS_018_BIND_AUDIT_CLASSIFIED`: retained evidence is complete and explains
  the missing power/TCPCI chain, shows a full bind chain with the same split,
  or is otherwise classified without becoming a D6 claim.
- `FAIL_REVIEW_GAPS` / `FAIL_018_INCOMPLETE`: required run or retained evidence
  is missing.

## Verification

Local syntax:

```text
bash -n scripts/review-p-green-module-bind-audit-018.sh
```

Build-machine dry-run-only wrapper check:

```text
wrapper_summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T084448Z/summary.txt
pass_count=5
gap_count=3
result=FAIL_REVIEW_GAPS
```

That failure is expected because the wrapper summary is only
`DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE`; no 018 phone run or retained 018
metadata files exist yet.

Synthetic complete-evidence fixture:

```text
marker_done=yes
google_charger_module=yes
max777_module=yes
gcpm_present=yes
tcpm_present=yes
max77759_bind_present=yes
typec_present=yes
xhci_present=yes
downstream=no
hid=no
input=no
usb_comm_true=no
verdict=BIND_CHAIN_PRESENT_STILL_NO_DOWNSTREAM
pass_count=52
gap_count=0
result=PASS_018_BIND_AUDIT_CLASSIFIED
```

No P-GREEN ADB, fastboot, boot, flash, restore, powered-hub, keyboard, or
destructive rootfs command was run for this reviewer work.
