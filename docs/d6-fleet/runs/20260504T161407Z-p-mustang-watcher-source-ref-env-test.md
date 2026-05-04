# 20260504T161407Z P-MUSTANG Watcher Source-Ref Env Test

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device watcher fixture coverage

## Purpose

Guard the source-ref fields added to the P-MUSTANG watcher status-change
environment. The live watcher already prints the fields and writes them to
progress/final artifacts; this adds a deterministic fixture so future edits
cannot silently drop them from alert hooks.

## Change

Updated `scripts/watch-p-mustang-lane-status.sh` with
`P_MUSTANG_STATUS_CHECKER`, a fixture-only override for the status checker
command. The default path is unchanged.

Added `scripts/test-p-mustang-watcher-source-ref-env.sh`. The test uses a
synthetic status checker, forces a status-change branch with a nonmatching
baseline, captures the status-change environment, and asserts:

- progress/final/blocker-summary artifacts carry the source-ref fields;
- `P_MUSTANG_018_SUMMARY_SOURCE_REF` reaches the hook environment;
- `P_MUSTANG_018_SOURCE_REF` reaches the hook environment;
- `P_MUSTANG_018_SOURCE_REF_STATUS` reaches the hook environment;
- `P_MUSTANG_018_SOURCE_REF_BLOCKER` reaches the hook environment;
- `P_MUSTANG_018_SOURCE_REF_BLOCKERS` reaches the hook environment;
- `P_MUSTANG_BLOCKER_SUMMARY_FILE` points to the per-poll blocker summary.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash, or
`say` alert was run.

## Verification

```sh
git diff --check -- scripts/watch-p-mustang-lane-status.sh scripts/test-p-mustang-watcher-source-ref-env.sh
bash -n scripts/watch-p-mustang-build-machine-status.sh scripts/watch-p-mustang-lane-status.sh scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
```

Results:

```text
PASS p-mustang-018-blocker-summary
PASS ready status=READY_FOR_018_ATTENDED_EXECUTE gaps=0
PASS operator_unavailable status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING gaps=1
PASS missing_lock status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS source_ref_mismatch status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS expired_claim status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=6
PASS local_wrapper_previous source=local_attended_remote_wrapper
PASS p-mustang-watcher-source-ref-env
```

Local real no-device watcher smoke:

```sh
./scripts/watch-p-mustang-lane-status.sh \
  --status-root /tmp/p-mustang-watch-src-env-real.sNkIQJ \
  --interval-seconds 1 \
  --max-iterations 1
```

Result: expected `rc=3` baseline timeout.

Key fields:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_source_ref=1a8f00d31bd7397f5a9f854e1786ebf4c1d3d044
mustang_018_source_ref_status=local_git_head
source_ref_blocker=no
source_ref_blockers=none
final_result=TIMEOUT_BASELINE_STATUS
```

## Outcome

Ready, still blocked. This improves unattended confidence in the alert/hook
surface, but Porcelain still needs an attended operator window plus live
P-MUSTANG board and lock claims before 018 can touch the phone path.
