# 20260505T060838Z P-MUSTANG Current Completion Audit

Lane: `P-MUSTANG`
Attention: unattended / no-device completion audit
Phone commands: none
`adb`/`fastboot`: none
`say`: none
Source ref: `093d64386d3ef12299a2c97874500d36fab39582`

## Objective Restatement

Get Porcelain, the P-MUSTANG Pixel 10 Pro XL (`58160DLCQ001ZL`), to the D6
milestone under LLP 0134. The goal is complete only when one Porcelain route
proves all D6 gates on that same device: Expose-built kernel, Expose-owned PID
1, non-stock init path, repeatable host boot, built-in display text, physical
keyboard shell input, persistent rootfs write/readback, reboot and power-cycle
persistence, source/partition/recovery documentation, evidence-control
transition, and non-operator reproduction.

## Prompt-To-Artifact Checklist

| Requirement | Current Evidence | Result |
| --- | --- | --- |
| Work only on Porcelain/P-MUSTANG | Audit used the P-MUSTANG manifest template for serial `58160DLCQ001ZL`; no phone commands were invoked | Pass for scope |
| Follow LLP 0134 unattended policy | Operator is unavailable, so this audit used only source/status/rootfs/retained-evidence inspection | Pass for coordination |
| Current handoff freshness | `scripts/check-p-mustang-018-wakeup-packet-current.sh` returns `CURRENT` for both `p-mustang-018-build-machine-wakeup-packets/latest/local-wrapper-summary.txt` and `p-mustang-018-wakeup-packets/latest/summary.txt` at source ref `093d643` | Pass for handoff |
| 018 dry-run readiness | Latest dry-run reports `DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE`, `gate_gap_count=0`, and neutral boot policy `pass` | Ready but not D6 |
| Attended execution preflight | Build-machine wrapper preflight is `BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING` with 17 gaps; local packet is claim/lock blocked with 16 gaps | Blocked |
| D6 one-device proof | `scripts/audit-p-mustang-d6-completion.sh` inspected the manifest template, retained 017 evidence, and current rootfs bundle | Fail |
| Expose kernel/PID 1/non-stock init/repeatable host boot | Manifest template leaves these gates `no`; no claimed evidence paths exist | Missing |
| Built-in display text | Manifest template leaves `built_in_display_text=no`; no P-MUSTANG D6 display evidence path exists | Missing |
| Physical keyboard shell input | USB comparator verdict remains `SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW` with downstream=`no`, HID=`no`, input=`no`; manifest keyboard gate is `no` | Missing |
| Persistent rootfs write/readback | Host rootfs bundle review passes, but no Porcelain phone write/readback evidence exists | Missing |
| Reboot/power-cycle persistence | Manifest template leaves both persistence gates `no`; no evidence paths exist | Missing |
| Recovery/source route | Earlier stock restore evidence exists for diagnostics, but no D6 claimed-route recovery/source evidence path exists | Missing |
| Non-operator reproduction | Manifest template leaves `non_operator_reproduction=no`; no reproduction evidence path exists | Missing |

## Audit Command

Run locally from `/Users/ccheever/projects/expose`:

```text
EXPECTED_ROOTFS_SOURCE_REF=e4eec16bc6964719b7fca0add16fe8c8fb7022b2 \
EXPECTED_ROOTFS_DOC_PATH=docs/pixel-rootfs-target-decision.md \
./scripts/audit-p-mustang-d6-completion.sh \
  --manifest docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template \
  --rootfs-bundle /Users/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260505T004211Z-p-mustang-d6-metadata-rootfs-current-source
```

## Audit Result

```text
PASS  manifest_present - docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template
PASS  manifest:lane - P-MUSTANG
PASS  manifest:serial - 58160DLCQ001ZL
PASS  manifest:product - mustang
GAP   manifest:expose_kernel_active - expected yes, got no
GAP   manifest:expose_pid1 - expected yes, got no
GAP   manifest:no_stock_init - expected yes, got no
GAP   manifest:host_repeatable_boot - expected yes, got no
GAP   manifest:built_in_display_text - expected yes, got no
GAP   manifest:expose_kernel_evidence - expected existing path, got
GAP   manifest:expose_pid1_evidence - expected existing path, got
GAP   manifest:no_stock_init_evidence - expected existing path, got
GAP   manifest:host_repeatable_boot_evidence - expected existing path, got
GAP   manifest:display_text_evidence - expected existing path, got
PASS  usb_comparator - exit=0
GAP   usb_keyboard_candidate - verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW downstream=no hid=no input=no
GAP   manifest:keyboard_shell_input - requires manifest yes plus PROOF_D4_KEYBOARD_CANDIDATE, got manifest=no, verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
GAP   manifest:keyboard_shell_input_evidence - expected existing path, got
PASS  rootfs_bundle_review - result=PASS
GAP   manifest:rootfs_write_readback - expected yes, got no
GAP   manifest:reboot_persistence - expected yes, got no
GAP   manifest:power_cycle_persistence - expected yes, got no
GAP   manifest:image_source_partition_recovery_doc - expected yes, got no
GAP   manifest:non_operator_reproduction - expected yes, got no
GAP   manifest:evidence_control_transition - expected yes, got no
GAP   manifest:rootfs_write_readback_evidence - expected existing path, got
GAP   manifest:reboot_persistence_evidence - expected existing path, got
GAP   manifest:power_cycle_persistence_evidence - expected existing path, got
GAP   manifest:image_source_partition_recovery_evidence - expected existing path, got
GAP   manifest:non_operator_reproduction_evidence - expected existing path, got
GAP   manifest:evidence_control_transition_evidence - expected existing path, got
pass_count=6
gap_count=25
d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
d6_completion_audit_status=FAIL
audit_result=FAIL_D6_INCOMPLETE
```

## Current Blocker

P-MUSTANG is not D6-complete. The current useful Porcelain action remains the
guarded attended 018 module/bind audit:

```text
./scripts/print-p-mustang-018-claim-plan.sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
```

That action is blocked until the operator returns and fresh board rows plus
filesystem locks name P-MUSTANG for `operator`, `powered-hub-keyboard`,
`build-machine-adb-server`, `build-machine-fastboot`,
`build-machine-usb-p-mustang`, and `pixel-destructive-write`.
