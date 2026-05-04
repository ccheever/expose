# 20260504T154839Z P-MUSTANG Status Source Ref Uses Current Head

Lane: `P-MUSTANG`
Attention: unattended / no-device preflight hygiene
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Objective

Avoid making the next attended preflight depend on a stale `source_ref` from
the last dry-run summary. The lock owner files printed by the claim plan and
the eventual remote execute both use the current checkout, so status preflight
should validate locks against the current checkout too.

## Change

`scripts/check-p-mustang-lane-status.sh` now separates two source identities:

```text
mustang_018_summary_source_ref=<source ref recorded by the selected 018 summary>
mustang_018_source_ref=<current status-checker checkout ref>
```

The attended-preflight lock source-ref comparison uses
`mustang_018_source_ref`, so doc-only commits no longer require a new 018
dry-run before the wake-up claim plan and lock owner files can agree with
status. `P_MUSTANG_STATUS_SOURCE_REF` provides a fixture override for tests.

`scripts/summarize-p-mustang-018-blocker.sh` now preserves both fields, so
watcher artifacts can show the current expected ref and the older dry-run
summary ref if they differ.

## Verification

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-attended-preflight.sh
PASS source_ref_mismatch status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
./scripts/test-p-mustang-018-blocker-summary.sh
PASS p-mustang-018-blocker-summary
./scripts/test-p-mustang-status-d6-manifest.sh
PASS p-mustang-status-d6-manifest
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh
```

This is a status/parser-only change and does not run device, ADB, fastboot, SSH,
board mutation, lock creation, or phone commands.
