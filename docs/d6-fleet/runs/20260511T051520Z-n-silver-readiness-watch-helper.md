# 20260511T051520Z N-SILVER Readiness Watch Helper

Lane: `N-SILVER`
Result: read-only readiness watcher added and tested; live one-poll run remains
blocked by Mac lock

## Purpose

Add a safe helper for unattended periods that repeatedly polls the
same-analyzer known-host readiness gate and writes timestamped logs. The helper
does not execute captures; it only invokes the existing wrapper with
`--check-ready`.

## Added Files

- `scripts/watch-n-silver-known-host-readiness.sh`
- `scripts/test-n-silver-known-host-readiness-watch.sh`

## Safety Properties

The watcher summary records:

```text
safe_mode=check_ready_only
execute_used=no
topology_confirm_used=no
```

The fixture test uses a fake runner that exits with an error if the watcher
ever passes `--execute` or `--confirm-topology`.

## Validation

```sh
bash -n scripts/watch-n-silver-known-host-readiness.sh \
  scripts/test-n-silver-known-host-readiness-watch.sh \
  scripts/test-n-silver-cynthion-handoff-status.sh \
  scripts/test-n-silver-known-host-wrapper-guard.sh \
  scripts/summarize-n-silver-cynthion-handoff-status.sh \
  scripts/print-n-silver-cynthion-operator-handoff.sh \
  scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh \
  scripts/check-n-silver-cynthion-status.sh \
  scripts/audit-n-silver-d6-completion.sh \
  scripts/run-p-green-cynthion-keypress-correlation.sh
git diff --check
./scripts/test-n-silver-known-host-readiness-watch.sh
./scripts/test-n-silver-cynthion-handoff-status.sh
./scripts/test-n-silver-known-host-wrapper-guard.sh
./scripts/summarize-n-silver-cynthion-handoff-status.sh
./scripts/audit-n-silver-d6-completion.sh \
  --manifest docs/d6-fleet/templates/n-silver-d6-claimed-run.manifest.template
```

Results:

```text
PASS n-silver-known-host-readiness-watch
PASS n-silver-cynthion-handoff-status
PASS n-silver-known-host-wrapper-guard
```

Expected-negative status checks:

```text
summarizer_rc=3
status_source_timestamp_utc=20260511T051117Z
check_ready_rc=1
mac_console_locked=Yes
mac_frontmost_app=Messages
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_pass_count=4
latest_d6_gap_count=25

audit_rc=3
audit_result=FAIL_D6_INCOMPLETE
pass_count=4
gap_count=25
```

## Live One-Poll Run

Command:

```sh
./scripts/watch-n-silver-known-host-readiness.sh --iterations 1 --interval 1
```

Output directory:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-known-host-readiness-watch/20260511T051520Z
```

Summary:

```text
latest_poll_rc=1
watch_status=BLOCKED_MAC_LOCKED
ready=no
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_frontmost_app=Messages
mac_lock_signal_conflict=yes
safe_mode=check_ready_only
execute_used=no
topology_confirm_used=no
next_action=unlock_and_focus_mac_then_continue_readiness_watch_or_recheck
next_command=./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --check-ready --label n-silver-known-host-pre-execute-ready
```

The underlying `--check-ready` stdout/stderr shows the wrapper stopped at the
Mac lock gate before Cynthion/ADB/capture/phone checks:

```text
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_frontmost_app=Messages
n_silver_known_host_keypress_baseline_ready=no
ERROR: this Mac reports a locked console; unlock it and focus a visible text field before an attended capture
```

## Consequence

This gives the lane a repeatable no-capture way to monitor readiness while the
operator is away. It does not advance D6 by itself and it should not be treated
as keyboard or phone-host evidence. The active blocker remains attended
physical topology plus Mac unlock/focus.
