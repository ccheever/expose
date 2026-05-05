# P-MUSTANG Synced Wake-Up Command

Date: 2026-05-05T06:27:39Z

Lane: P-MUSTANG / Pixel 10 Pro XL Porcelain `mustang` / serial `58160DLCQ001ZL`

Attention class: source-only, no-device

## Context

The build-machine wake-up wrapper can run with or without `--sync-remote`, but
the freshness checker intentionally treats wrapper summaries as current only
when `sync_remote=yes`. During the post-commit refresh, an unsynced wrapper
packet correctly returned `STALE_OR_INCOMPLETE` with `sync_remote_not_yes`.

The status, blocker, watcher, and packet surfaces still advertised the shorter
wrapper command without `--sync-remote`, which could steer an operator or agent
to generate a packet that immediately fails freshness despite doing no phone
work.

No phone commands, `adb`/`fastboot` probes, board edits, lock creation, cable
checks, or `say` alerts were run.

## Change

`scripts/check-p-mustang-lane-status.sh` now publishes:

```sh
./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote
```

as the build-machine wake-up packet command. Fixture expectations were updated
across the packet, blocker, watcher, and attended-preflight tests. The wrapper
still supports unsynced operation for tests or explicit diagnostic use, but the
handoff path now points at the command that produces freshness-checkable
operator packets by default.

## Validation

No-device validation passed for:

- `bash -n scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-watcher-source-ref-env.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/test-p-mustang-018-wakeup-packet.sh`
- `scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/test-p-mustang-018-blocker-summary.sh`
- `scripts/test-p-mustang-018-attended-preflight.sh`
- `scripts/test-p-mustang-watcher-source-ref-env.sh`
- `scripts/test-p-mustang-018-lock-source-ref-guard.sh`
- `git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-watcher-source-ref-env.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
