# 20260504T154128Z P-MUSTANG Blocker Source-Ref Surface

Lane: `P-MUSTANG`
Attention: unattended / no-device watcher hygiene
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Objective

Make the existing 018 blocker summary explain lock source-ref failures directly.
The runner and status preflight already block stale or missing lock
`source_ref` values; watcher artifacts should expose that reason without
requiring a human to parse the raw gap string.

## Change

`scripts/summarize-p-mustang-018-blocker.sh` now carries:

```text
mustang_018_source_ref=<expected source ref>
mustang_018_source_ref_status=<source status>
source_ref_blocker=yes|no
source_ref_blockers=<resource list or 018_source_ref_missing>
```

`scripts/test-p-mustang-018-blocker-summary.sh` now covers a synthetic
`lock_pixel-destructive-write_source_ref_mismatch` status and verifies the
summary reports `source_ref_blocker=yes` while keeping the generic lock blocker
count stable.

## Verification

```text
bash -n scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-blocker-summary.sh
PASS p-mustang-018-blocker-summary
git diff --check -- scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh
```

This is a parser-only change; it reads existing status/watch files and does
not run device, SSH, ADB, fastboot, board mutation, or lock creation commands.
