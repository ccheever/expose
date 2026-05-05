# P-MUSTANG 018 Evidence Detail Surface

Time: 2026-05-05T04:42:35Z
Lane: P-MUSTANG / Porcelain
Attention: source-only, no phone commands
Classification: no `adb`, no `fastboot`, no cable/screen/operator request

## Summary

Porcelain remains blocked from phone execution by P-GREEN's shared Pixel
resource claims and the unavailable operator. The useful unattended work was to
make the future P-MUSTANG 018 review packet carry compact evidence detail lines,
not just yes/no discriminator fields.

Commit:

```text
3edc3fe949a3d1ce31621e1e90dca15be73b886c p-mustang: surface 018 evidence details
```

The reviewer/classifier/review-packet path now propagates:

```text
deferred_probe_detail
waiting_supplier_paths_detail
waiting_supplier_active_detail
role_switch_waiting_supplier_detail
role_switch_device_link_detail
device_link_detail
dp_altmode_detail
```

Those fields also flow through the attended launcher summary, no-device lane
status, blocker summary, local wake-up packet, and build-machine wake-up wrapper.
This means the next attended Porcelain 018 run should surface the exact retained
deferred-probe, supplier, role-device, devlink, and DP-altmode lines needed for
board review before any successor payload is proposed.

## Verification

Syntax checks passed for the touched scripts.

Focused and full no-device P-MUSTANG fixture coverage passed:

```text
test-p-mustang-018-reviewer-supplier-files.sh
test-p-mustang-018-next-action.sh
test-p-mustang-018-review-packet.sh
test-p-mustang-018-attended-preflight.sh
test-p-mustang-018-blocker-summary.sh
test-p-mustang-018-build-machine-wakeup-packet.sh
test-p-mustang-018-wakeup-packet-current.sh
test-p-mustang-018-wakeup-packet.sh
test-p-mustang-d6-completion-audit.sh
test-p-mustang-status-d6-manifest.sh
test-p-mustang-watcher-source-ref-env.sh
test-p-mustang-018-claim-plan.sh
test-p-mustang-018-dry-run-latest.sh
test-p-mustang-018-lock-source-ref-guard.sh
git diff --check
```

Build-machine checkout was fast-forwarded to the commit above.

Latest dry-run refresh:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260505T044059Z/summary.txt
remote_source_ref=3edc3fe949a3d1ce31621e1e90dca15be73b886c
remote_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
remote_gate_gap_count=0
remote_probe_boot_policy=neutral_common_gki_no_force_usb_comm
remote_probe_boot_policy_status=pass
```

Latest build-machine wake-up wrapper:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260505T044120Z/local-wrapper-summary.txt
wrapper_result=REMOTE_PACKET_BLOCKED
remote_mustang_018_source_ref=3edc3fe949a3d1ce31621e1e90dca15be73b886c
remote_mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_gap_count=25
remote_candidate_scan_result=NO_READY_CANDIDATES
remote_other_lane_claim_holders=P-GREEN
```

Latest local wake-up packet:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/20260505T044132Z/summary.txt
packet_result=BLOCKED_OPERATOR_OR_CLAIMS
lane_status=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
```

## Green Clue

Running the updated reviewer against the older reviewed P-GREEN 018 evidence,
without writing any Green artifacts or touching a phone, surfaced the specific
deferred-probe signal that motivated the detail fields:

```text
goog_usb_role_sw: probe deferred due to eusb-role-sw device is not ready
max77759tcpc-spmi spmi-max77759tcpc: Downstream phy mux not found, deferring probe
dwc3-google c450000.usb3: probe deferred due to dwc3_drd_sw is not ready
waiting_supplier_paths_detail=none
waiting_supplier_active_detail=none
role_switch_waiting_supplier_detail=none
role_switch_device_link_detail=role-tcpc-device-t8:../../../0-04
dp_altmode_detail=mode1-active-t8:yes; dp-enabled-t8:N
```

The current P-MUSTANG 018 role-switch supplier refresh payload already captures
the class-level `waiting_for_supplier` values and role-switch device symlinks
that older Green evidence lacked. No new Porcelain phone run is authorized until
the operator returns and P-MUSTANG owns the required board rows and locks.
