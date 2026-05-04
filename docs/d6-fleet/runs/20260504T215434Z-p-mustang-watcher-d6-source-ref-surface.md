# 20260504T215434Z P-MUSTANG Watcher D6 Source-Ref Surface

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Status: blocked, no phone run
Classification: no-device watcher/status handoff hardening

## Summary

The local and build-machine P-MUSTANG watchers now carry direct and effective
D6 audit source references through progress files, final summaries, stdout, and
status-change command environments. This makes the operator handoff show which
checkout produced the D6 verdict, not just the 018 dry-run source ref.

New surfaced keys:

- `d6_audit_source_ref`
- `d6_audit_source_ref_status`
- `d6_audit_effective_source_ref`
- `d6_audit_effective_source_ref_status`
- `P_MUSTANG_D6_AUDIT_SOURCE_REF`
- `P_MUSTANG_D6_AUDIT_SOURCE_REF_STATUS`
- `P_MUSTANG_D6_AUDIT_EFFECTIVE_SOURCE_REF`
- `P_MUSTANG_D6_AUDIT_EFFECTIVE_SOURCE_REF_STATUS`
- `final_d6_audit_source_ref`
- `final_d6_audit_source_ref_status`
- `final_d6_audit_effective_source_ref`
- `final_d6_audit_effective_source_ref_status`

No `adb`, `fastboot`, board edits, lock writes, `say`, cable-dependent probes,
reboots, flashes, or phone commands were run.

## Verification

```text
bash -n scripts/watch-p-mustang-build-machine-status.sh scripts/watch-p-mustang-lane-status.sh scripts/test-p-mustang-watcher-source-ref-env.sh
scripts/test-p-mustang-watcher-source-ref-env.sh
PASS p-mustang-watcher-source-ref-env

for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t"; done
PASS p-mustang-status-d6-manifest
PASS p-mustang-watcher-source-ref-env
```

Committed and pushed:

```text
e25faa3b352e2984655623cb024e678913aea33e p-mustang: carry d6 refs through watchers
```

Refreshed host-only artifacts:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T215038Z/summary.txt
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T215038Z/summary.txt
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T215045Z/local-wrapper-summary.txt
/tmp/p-mustang-status-current.txt
/tmp/p-mustang-blocker-current.txt
```

Current no-device status:

```text
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_source_ref=e25faa3b352e2984655623cb024e678913aea33e
mustang_018_attended_preflight_status=BLOCKED_018_CLAIMS_OR_LOCKS
mustang_018_attended_preflight_gap_count=11
mustang_018_build_machine_wakeup_freshness_result=CURRENT
d6_audit_effective_authority=build_machine_wakeup_wrapper
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_source_ref=e25faa3b352e2984655623cb024e678913aea33e
d6_audit_effective_source_ref_status=local_git_head
d6_audit_effective_pass_count=6
d6_audit_effective_gap_count=25
d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
lane_status=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
```

## Outcome

Ready, still blocked. Porcelain's 018 dry-run and D6 audit artifacts now point
at the same pushed source ref. The next P-MUSTANG phone work remains the
attended 018 module/bind audit, after P-GREEN releases the shared Pixel claims
and the operator is present.
