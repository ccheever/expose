# 20260504T142638Z P-MUSTANG Watch Blocker Environment

Lane: `P-MUSTANG`
Status: blocked; no phone run
Attention: unattended/no-device watcher hardening

## Result

`scripts/watch-p-mustang-build-machine-status.sh` now includes the per-poll
blocker summary path in the status-change command environment:

```text
P_MUSTANG_BLOCKER_SUMMARY_FILE=<run-dir>/p-mustang-018-blocker-summary-<timestamp>.txt
```

The one-line watcher output also prints `blocker_summary_file=...`, matching
the existing `progress.txt` and final `summary.txt` fields. This lets a future
alert handler point directly at the interpreted P-MUSTANG blocker packet instead
of forcing a reread of the raw status file.

No `adb`, `fastboot`, flash, boot, reboot, USB probe, board claim, lock, or
`say` command was run.

## Verification

```text
bash -n scripts/watch-p-mustang-build-machine-status.sh
./scripts/watch-p-mustang-build-machine-status.sh \
  --sync-remote \
  --max-iterations 1 \
  --interval-seconds 1 \
  --baseline-status FORCE_CHANGE \
  --status-root /tmp/p-mustang-status-change-blocker-env \
  --status-change-command 'printf "env_blocker=%s\n" "$P_MUSTANG_BLOCKER_SUMMARY_FILE" > /tmp/p-mustang-status-change-env.txt'

cat /tmp/p-mustang-status-change-env.txt
env_blocker=/tmp/p-mustang-status-change-blocker-env/20260504T142619Z/p-mustang-018-blocker-summary-20260504T142619Z.txt

rg 'final_blocker_summary_file|final_status_change_command_rc' \
  /tmp/p-mustang-status-change-blocker-env/20260504T142619Z/summary.txt
final_blocker_summary_file=/tmp/p-mustang-status-change-blocker-env/20260504T142619Z/p-mustang-018-blocker-summary-20260504T142619Z.txt
final_status_change_command_rc=0
```
