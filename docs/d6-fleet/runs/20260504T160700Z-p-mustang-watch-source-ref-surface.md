# 20260504T160700Z P-MUSTANG Watch Source-Ref Surface

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Host: local Mac plus `build-machine`
Classification: no-device watcher/status observability

## Purpose

Finish the source-ref handoff loop for the unattended watcher path. The 018
claim plan, runner, status checker, blocker summarizer, and attended launcher
already carry source-ref data; this change makes both P-MUSTANG watchers expose
the same fields in live progress, final summaries, stdout, and future
status-change command environments.

## Change

Updated:

- `scripts/watch-p-mustang-lane-status.sh`
- `scripts/watch-p-mustang-build-machine-status.sh`

Both watchers now surface:

- `mustang_018_summary_source_ref`
- `mustang_018_source_ref`
- `mustang_018_source_ref_status`
- `source_ref_blocker`
- `source_ref_blockers`

The environment for any configured status-change command also includes:

- `P_MUSTANG_018_SUMMARY_SOURCE_REF`
- `P_MUSTANG_018_SOURCE_REF`
- `P_MUSTANG_018_SOURCE_REF_STATUS`
- `P_MUSTANG_018_SOURCE_REF_BLOCKER`
- `P_MUSTANG_018_SOURCE_REF_BLOCKERS`

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash, or
`say` alert was run.

## Verification

Static checks:

```sh
git diff --check -- scripts/watch-p-mustang-build-machine-status.sh scripts/watch-p-mustang-lane-status.sh
bash -n scripts/watch-p-mustang-build-machine-status.sh scripts/watch-p-mustang-lane-status.sh
```

Local no-device watcher, one iteration:

```sh
./scripts/watch-p-mustang-lane-status.sh \
  --status-root /tmp/p-mustang-watch-src-local.u5aTIx \
  --interval-seconds 1 \
  --max-iterations 1
```

Result: expected `rc=3` baseline timeout.

Key local fields:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_source_ref=eddd1c264784c15ff5eb06ba9851a1c1ffd02870
mustang_018_source_ref_status=local_git_head
source_ref_blocker=no
source_ref_blockers=none
final_result=TIMEOUT_BASELINE_STATUS
```

Build-machine SSH no-device watcher, one iteration:

```sh
./scripts/watch-p-mustang-build-machine-status.sh \
  --status-root /tmp/p-mustang-watch-src-ssh.9bLHme \
  --remote-status-root /tmp/p-mustang-watch-src-remote-20260504T160700Z \
  --interval-seconds 1 \
  --max-iterations 1
```

Result: expected `rc=3` baseline timeout.

Key SSH fields:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_summary_source_ref=953fcaa9a49db514c65f2daace57758e3a0a3e27
mustang_018_source_ref=eddd1c264784c15ff5eb06ba9851a1c1ffd02870
mustang_018_source_ref_status=local_git_head
source_ref_blocker=no
source_ref_blockers=none
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
final_result=TIMEOUT_BASELINE_STATUS
```

## Outcome

Ready, still blocked. Porcelain remains parked at
`BLOCKED_OPERATOR_UNAVAILABLE_018_READY`; the 018 dry-run gates are ready, but
the attended preflight still needs an awake operator, live P-MUSTANG board rows,
and matching source-ref lock owner files before any phone path is allowed.
