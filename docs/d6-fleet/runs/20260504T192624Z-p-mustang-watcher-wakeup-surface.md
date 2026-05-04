# 20260504T192624Z P-MUSTANG Watcher Wake-Up Surface

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Status: blocked, no phone run
Classification: no-device watcher/status propagation

## Summary

The P-MUSTANG watchers now carry the selected wake-up packet surface through
their progress files, final summaries, and status-change environments. This
keeps unattended monitors from losing whether the current handoff evidence came
from the Mac wrapper mirror or the authoritative build-machine packet fallback.

No `adb`, `fastboot`, board edits, lock writes, `say`, or phone commands were
run.

## Changes

- `scripts/watch-p-mustang-lane-status.sh`
- `scripts/watch-p-mustang-build-machine-status.sh`
  - Surface `mustang_018_build_machine_wakeup_authoritative_summary`.
  - Surface `mustang_018_build_machine_wakeup_summary`.
  - Surface `mustang_018_build_machine_wakeup_summary_source`.
  - Surface `mustang_018_build_machine_wakeup_summary_kind`.
  - Surface wake-up freshness result, gap count, and gap keys.
- `scripts/test-p-mustang-watcher-source-ref-env.sh`
  - Verifies final summaries, progress files, and status-change env vars for
    the new wake-up packet fields.

## Verification

```text
bash -n scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/watch-p-mustang-lane-status.sh --status-root /tmp/p-mustang-local-watch-wakeup.XXXXXX --interval-seconds 0 --max-iterations 1
./scripts/watch-p-mustang-build-machine-status.sh --status-root /tmp/p-mustang-build-watch-wakeup.XXXXXX --sync-remote --interval-seconds 0 --max-iterations 1
```

The broader `scripts/test-p-mustang-*.sh` sweep was not accepted as a clean
signal in this worktree because it stopped in the currently dirty
`scripts/review-p-green-module-bind-audit-018.sh` with a shell syntax error.
That file belongs to the Green lane and was left untouched.

## Result

P-MUSTANG remains blocked on the attended 018 module/bind audit before rootfs
persistence. This change only improves unattended visibility of the current
source-backed wake-up packet.
