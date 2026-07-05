# 20260511T044644Z P-GREEN Objective Audit and Handoff Refresh

Lane: `P-GREEN`
Status: D6 still incomplete; handoff packets refreshed

## Objective

Use the P-GREEN Cynthion path to advance P-GREEN to D6, while recording
evidence and only asking the operator for physical bench work when needed.

Concrete D6 completion requires all of these on P-GREEN serial
`63180DLCQ000AN`:

- Expose kernel active.
- Expose PID 1 active.
- Stock Android init absent from the claimed route.
- Repeatable boot.
- Built-in display text.
- Keyboard shell input.
- Metadata rootfs write/readback.
- Reboot persistence.
- Power-cycle persistence.
- Image/source/partition recovery documentation.
- Non-operator reproduction.
- Evidence/control transition.

## Audit Inputs

Copied the reviewed P-GREEN rootfs bundle from `build-machine` to the local
audit host:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit
```

The bundle contains:

```text
SHA256SUMS
d6-audit-with-template-20260504T024917Z.log
manifest.txt
p-green-d6-metadata-rootfs-audit.tar
```

The P-GREEN audit wrapper now sets:

```text
d6_objective=p_green_single_device_d6
```

The shared P-MUSTANG auditor keeps its default:

```text
d6_objective=porcelain_single_device_d6
```

## Verification

```sh
bash -n scripts/audit-p-mustang-d6-completion.sh \
  scripts/audit-p-green-d6-completion.sh
scripts/test-p-mustang-d6-completion-audit.sh

./scripts/audit-p-green-d6-completion.sh \
  --manifest docs/d6-fleet/templates/p-green-d6-claimed-run.manifest.template \
  --rootfs-bundle /Users/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit
```

Audit output:

```text
audit=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260511T044628Z-cynthion-handoff-ready-with-rootfs-still-incomplete-pgreen-objective-audit.txt
audit_rc=3
d6_objective=p_green_single_device_d6
audit_result=FAIL_D6_INCOMPLETE
d6_completion_audit_status=FAIL
pass_count=6
gap_count=25
rootfs_bundle_review=PASS
```

Prompt-to-artifact checklist:

| Requirement | Current evidence | Status |
| --- | --- | --- |
| Lane identity | Manifest lane/serial/product match P-GREEN `63180DLCQ000AN` / `mustang` | PASS |
| Expose kernel active | No manifest yes/evidence path | GAP |
| Expose PID 1 | No manifest yes/evidence path | GAP |
| No stock init | No manifest yes/evidence path | GAP |
| Repeatable boot | No manifest yes/evidence path | GAP |
| Built-in display text | No manifest yes/evidence path | GAP |
| Keyboard shell input | USB comparator still reports `SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW`, `downstream=no`, `hid=no`, `input=no`; no manifest yes/evidence path | GAP |
| Rootfs bundle review | Reviewed P-GREEN host bundle copied locally and accepted by auditor | PASS |
| Rootfs write/readback | No phone write/readback manifest yes/evidence path | GAP |
| Reboot persistence | No manifest yes/evidence path | GAP |
| Power-cycle persistence | No manifest yes/evidence path | GAP |
| Recovery documentation | No manifest yes/evidence path | GAP |
| Non-operator reproduction | No manifest yes/evidence path | GAP |
| Evidence/control transition | No manifest yes/evidence path | GAP |

## Refreshed Handoffs

Regenerated the P-GREEN Cynthion handoff packets after the audit so they show
the latest D6 state:

```text
Diagnostic A handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T044644Z-diagnostic-A/operator-handoff.md
Diagnostic B handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T044644Z-diagnostic-B/operator-handoff.md
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_gap_count=25
```

## Consequence

P-GREEN is not D6. The only D6-adjacent host artifact now counted as passing is
the reviewed rootfs bundle. The next useful Cynthion step remains attended:
run Diagnostic A if we want the N-SILVER-style inline ADB baseline first, or
Diagnostic B if we want to go straight to the D6-relevant stock Android
phone-host keyboard attach.
