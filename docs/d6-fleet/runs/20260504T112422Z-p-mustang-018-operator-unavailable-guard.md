# 20260504T112422Z P-MUSTANG 018 Operator-Unavailable Guard

Lane: `P-MUSTANG`
Attention: unattended / source and fake-gate test only
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Change

Hardened `scripts/run-p-mustang-module-bind-audit-018.sh` so `--execute`
requires an explicit board `Operator status` that is not unavailable/asleep/no
attended runs. This is in addition to the existing resource-claim and filesystem
lock gates.

The runner now records `board_operator_status` in every summary and blocks with:

```text
result=BLOCKED_OPERATOR_UNAVAILABLE
blocked_operator_status=unavailable-asleep-no-attended-runs
```

when the board says the operator is unavailable.

## Verification

I copied the patched runner to the clean build-machine P-MUSTANG checkout and
ran it against a temporary fake board/lock root:

- all six execute resources were faked as current `P-MUSTANG` board claims;
- the four build-machine filesystem locks were faked as `lane=P-MUSTANG`;
- `Operator status` was set to `unavailable-asleep-no-attended-runs`;
- all artifact paths pointed at the real checked P-MUSTANG 018
  supplier-refresh image, stock oracle, stock restore image, and `SHA256SUMS`;
- `EXPOSE_BUILD_ROOT` pointed at a temporary directory so the real 018
  `latest` symlink was not changed.

Observed result:

```text
guard_tmp=/tmp/p-mustang-operator-guard.dYa4zK
guard_rc=2
guard_summary=/tmp/p-mustang-operator-guard.dYa4zK/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T112422Z/summary.txt
ERROR: --execute is blocked because board Operator status is 'unavailable-asleep-no-attended-runs'.
gate_gap_count=0
board_operator_status=unavailable-asleep-no-attended-runs
result=BLOCKED_OPERATOR_UNAVAILABLE
blocked_operator_status=unavailable-asleep-no-attended-runs
```

This test did not touch Porcelain and did not run ADB or fastboot. It proves the
new guard fires after artifact gates and before any phone command path.

## Effect

While the operator is asleep, P-MUSTANG 018 cannot execute even if stale or
mistaken P-MUSTANG claims/locks are present. Dry-run mode remains available for
artifact and oracle checks.
