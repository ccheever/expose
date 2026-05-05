# P-MUSTANG 018 Dry-Run Latest Guard

Time: 2026-05-05T00:21:34Z
Lane: P-MUSTANG
Attention: host-only tooling fix
Classification: no phone command, no board or lock mutation

## Summary

After refreshing the source-current 018 dry run, the local Mac artifact gap
showed a tooling hazard: `scripts/run-p-mustang-module-bind-audit-018.sh`
updated the `latest` symlink before it knew whether artifact gates passed. On a
host without Pixel images, a harmless blocked dry run could therefore hide the
last usable ready summary and make downstream status look worse than the
authoritative build-machine dry run.

## Change

- The 018 runner now publishes `latest` only after a dry run reaches
  `DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE`, or after an attended execute
  has passed the gate/claim/lock checks and is actually starting.
- Blocked gate checks record `latest_updated=no` and
  `latest_update_reason=blocked_gates_incomplete`.
- Lock/source-ref execute failures no longer create a misleading latest pointer.
- `scripts/test-p-mustang-018-dry-run-latest.sh` covers both cases:
  blocked dry runs preserve the old ready `latest`, while passing dry runs
  advance it.
- `scripts/test-p-mustang-018-lock-source-ref-guard.sh` now expects an execute
  source-ref failure to leave `latest` absent.

## Verification

```text
bash -n scripts/run-p-mustang-module-bind-audit-018.sh scripts/test-p-mustang-018-dry-run-latest.sh scripts/test-p-mustang-018-lock-source-ref-guard.sh
scripts/test-p-mustang-018-lock-source-ref-guard.sh
scripts/test-p-mustang-018-dry-run-latest.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t" || exit $?; done
```

The full P-MUSTANG no-device suite passed. Porcelain remains blocked on the
attended 018 module/bind audit and shared P-GREEN claims/locks; this change
only protects host-side status freshness.
