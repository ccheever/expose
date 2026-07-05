# 20260511T063944Z N-SILVER Readiness Watch Lock And Detached Attempt

Lane: `N-SILVER`
Result: duplicate guard added; foreground poll works; detached API-launched
watchers do not survive this execution environment

## Purpose

Make the no-capture readiness watcher safe to leave running by preventing
duplicate local watcher stacks, then determine whether this API session can
start a detached unattended watcher.

## Changes

- `scripts/watch-n-silver-known-host-readiness.sh` now uses an atomic lock
  directory, defaulting to:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-known-host-readiness-watch/.active-watch.lock`
- The lock records `pid`, `started_at_utc`, and `run_dir`.
- A second watcher exits with `n_silver_known_host_readiness_watch=already_running`,
  `execute_used=no`, `topology_confirm_used=no`, and exit code `4`.
- `scripts/test-n-silver-known-host-readiness-watch.sh` now covers the duplicate
  guard with a fake slow runner.

## Foreground One-Poll Evidence

Command:

```sh
./scripts/watch-n-silver-known-host-readiness.sh --iterations 1 --interval 1
```

Summary:

```text
run_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-known-host-readiness-watch/20260511T063839Z
lock_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-known-host-readiness-watch/.active-watch.lock
poll_rc=1
poll_status=BLOCKED_MAC_LOCKED
ready=no
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_frontmost_app=Messages
safe_mode=check_ready_only
execute_used=no
topology_confirm_used=no
foreground_watch_rc=3
```

The compact readiness-watch status now points at that foreground run:

```text
status_source_timestamp_utc=20260511T063839Z
watch_status=BLOCKED_MAC_LOCKED
ready=no
next_action=unlock_and_focus_mac_then_continue_readiness_watch_or_recheck
watch_status_rc=3
```

## Detached Attempt

Two detached launches were attempted from this API session. In both cases the
background process was reaped before it wrote a summary, leaving a stale lock
with no live process. The stale locks were cleared. A follow-up process search
found no active `watch-n-silver-known-host-readiness` or known-host wrapper
processes.

Do not rely on this API execution environment to keep a local detached watcher
alive. If an unattended watch is desired, start it from a normal durable shell
on this Mac:

```sh
cd /Users/ccheever/projects/expose
./scripts/watch-n-silver-known-host-readiness.sh --interval 300 --iterations 96
```

That command still does not start capture. It only runs `--check-ready` polls
and prints the guarded execute command after the safe readiness gate is reached.

## Consequence

The watcher is safer to run manually because duplicate launches are guarded.
No long-lived watcher is active from this API session. The live blocker remains
attended physical topology plus Mac unlock/focus.

## Validation

Rechecked at `2026-05-11T07:39:07Z`:

- `git diff --check` passed.
- `bash -n` passed for the N-SILVER readiness watch, readiness summarizer,
  handoff summarizer, attended Cynthion wrappers, Cynthion status checker, D6
  audit, and shared keypress correlation helper.
- `scripts/test-n-silver-known-host-readiness-watch-status.sh` passed.
- `scripts/test-n-silver-known-host-readiness-watch.sh` passed, including the
  duplicate active-watch guard.
- `scripts/test-n-silver-cynthion-handoff-status.sh` passed.
- `scripts/test-n-silver-known-host-wrapper-guard.sh` passed.
- `scripts/summarize-n-silver-known-host-readiness-watch.sh` returned the
  expected negative rc `3` and still points at
  `status_source_timestamp_utc=20260511T063839Z`,
  `watch_status=BLOCKED_MAC_LOCKED`, `execute_used=no`, and
  `topology_confirm_used=no`.
- `scripts/summarize-n-silver-cynthion-handoff-status.sh` returned the expected
  negative rc `3` with `check_ready_rc=1`, `mac_console_locked=Yes`,
  `mac_session_screen_locked=Yes`, frontmost app `Messages`, and
  `next_action=unlock_and_focus_mac_then_recheck_known_host_readiness`.
- `scripts/audit-n-silver-d6-completion.sh --manifest docs/d6-fleet/templates/n-silver-d6-claimed-run.manifest.template`
  returned the expected negative rc `3` with `audit_result=FAIL_D6_INCOMPLETE`,
  `pass_count=4`, and `gap_count=25`.
- A final process search found no active
  `watch-n-silver-known-host-readiness` or known-host wrapper process.
