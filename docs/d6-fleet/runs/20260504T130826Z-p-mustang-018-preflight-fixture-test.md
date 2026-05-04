# 20260504T130826Z P-MUSTANG 018 Preflight Fixture Test

Lane: `P-MUSTANG`
Status: blocked; no phone run
Attention: no-device fixture verification

## Result

Added `scripts/test-p-mustang-018-attended-preflight.sh`, a no-device shell
fixture test for the 018 attended preflight fields emitted by
`scripts/check-p-mustang-lane-status.sh`.

The test creates synthetic board and 018 summary files and runs the checker
without `--check-device`. It validates these cases:

```text
PASS ready status=READY_FOR_018_ATTENDED_EXECUTE gaps=0
PASS operator_unavailable status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING gaps=1
PASS missing_lock status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS expired_claim status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=6
```

This gives the next operator window a checked target: after real P-MUSTANG
claims and locks are established, the watcher should change from
`BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING` to
`READY_FOR_018_ATTENDED_EXECUTE` before running the local attended launcher.

## Verification

```text
chmod +x scripts/test-p-mustang-018-attended-preflight.sh
bash -n scripts/test-p-mustang-018-attended-preflight.sh
git diff --check -- scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-attended-preflight.sh
```

## Next

No Porcelain phone command was run. The current real lane state remains blocked
on operator availability plus fresh board claims and build-machine locks.
