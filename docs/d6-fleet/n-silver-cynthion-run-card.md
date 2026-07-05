# N-SILVER Cynthion Run Card

Updated: 2026-05-11T09:11:53Z

Use this when physically moving N-SILVER around the N-SILVER Cynthion.
N-SILVER serial is `00339362A000940`. N-SILVER Cynthion analyzer serial is
`2a3a4adf30c460de`.

## Current Known Facts

- N-SILVER is stock Android and ADB-visible on the build machine in the current
  pass-through topology.
- The selected N-SILVER Cynthion analyzer is restored to protocol `1`.
- A build-machine read-only checker at `2026-05-11T02:48:24Z` confirmed
  N-SILVER ADB `device`, low-level USB serial `00339362A000940`, guarded
  capture/AUX dry-runs, and no active N-SILVER watcher.
- The latest local manifest-level D6 audit is still `FAIL_D6_INCOMPLETE` with
  `pass_count=0` and `gap_count=29`; no claimed-run manifest or rootfs bundle
  exists for N-SILVER.
- No N-SILVER phone-host keyboard capture has run yet.
- The same-analyzer known-host keyboard baseline wrapper is ready but has not
  run a capture.
- After the operator set the known-host topology at `2026-05-11T08:25:54Z`,
  the first safe readiness check found the selected N-SILVER Cynthion in
  Apollo Debugger mode. A serial-pinned analyzer restore on hardware serial
  `ZQOKKKKMGJJVCIBAEA3FSOQN74` succeeded, and the follow-up readiness check
  passed: Mac console unlocked, N-SILVER ADB `device` on `usb:5-1`, both
  Cynthions in analyzer mode, and
  `n_silver_known_host_keypress_baseline_ready=yes`. No capture has run yet:
  `docs/d6-fleet/runs/20260511T082554Z-n-silver-known-host-readiness-pass.md`.
- The first guarded known-host execute at `2026-05-11T08:28:58Z` was invalid:
  `classification=OTHER_KEYBOARD_INPUT_NO_DELL_OR_PCAP` and
  `ready_for_phone_cynthion_baseline=no`. macOS saw nonzero SteelSeries/internal
  keyboard input, but Cynthion endpoint-1 keyboard reports were absent. The
  pcap log showed Low Speed line state while the helper had captured at
  `--speed full`; the helper now supports `--capture-speed`, the classifier
  counts endpoint-1 IN at any USB address, and a low-speed readiness check
  passed. See
  `docs/d6-fleet/runs/20260511T083303Z-n-silver-known-host-full-speed-invalid.md`.
- The guarded low-speed rerun at `2026-05-11T09:08:35Z` was invalid with
  `classification=NO_KEYPRESS_OBSERVED_IDLE_POLLING` and
  `ready_for_phone_cynthion_baseline=no`. This is useful negative evidence:
  endpoint-1 polling was present (`pcap_ep1_in_polls=30007`), but no key data
  reached the pcap and macOS saw zero key events during the 30-second window.
  The operator reported typing after the capture had already exited, so treat
  this as a timing miss or wrong input surface. See
  `docs/d6-fleet/runs/20260511T091153Z-n-silver-known-host-low-speed-idle-polling.md`.
- A follow-up `--check-ready` at `2026-05-11T03:20:19Z` blocked because this
  Mac reported `mac_session_screen_locked=Yes`; this was an earlier lock-state
  blocker, not a capture attempt.
- The known-host wrapper now uses neutral `CYNTHION_SERIAL=2a3a4adf30c460de`
  when calling the shared Mac/Cynthion correlation helper.
- A software-only `--check-ready` recheck at `2026-05-11T03:56:55Z` passed
  with `n_silver_known_host_keypress_baseline_ready=yes`; the remaining
  blocker is physical topology confirmation and a focused visible Mac text
  field, not analyzer/ADB/Mac-lock software readiness.
- A read-only build-machine check at `2026-05-11T04:21:23Z`, after the
  operator reported `CONTROL -> build-machine`, `TARGET C -> build-machine`,
  `TARGET A -> N-SILVER`, confirmed N-SILVER ADB `device` on `usb:7-1`, both
  Cynthions in analyzer mode, no fastboot devices, and no active N-SILVER
  watcher/status processes.
- A normal topology-field `--check-ready` at `2026-05-11T04:27:11Z` blocked
  because this Mac again reported locked. A check-only `--allow-locked`
  validation confirmed the new machine-readable topology fields, but attended
  execution still requires normal unlock/focus readiness.
- A read-only operator handoff packet at `2026-05-11T04:32:27Z` recorded the
  same current blocker: normal readiness is blocked by Mac lock, while
  topology-field validation and the D6 audit still report
  `FAIL_D6_INCOMPLETE`, `gap_count=25`.
- The compact handoff-status command currently reports
  `next_action=unlock_and_focus_mac_then_recheck_known_host_readiness`.
- A direct `--check-ready` recheck at `2026-05-11T04:45:08Z` still stopped at
  the Mac lock gate with `mac_console_locked=Yes`,
  `mac_session_screen_locked=Yes`, frontmost app `Messages`, and
  `n_silver_known_host_keypress_baseline_ready=no`.
- The compact handoff-status command now surfaces `mac_frontmost_app`; the
  refreshed `2026-05-11T04:48:13Z` handoff reports
  `mac_frontmost_app=Messages` and the same Mac lock blocker.
- The known-host wrapper now requires
  `--confirm-topology n-silver-known-host-topology-ready` with `--execute`.
  This guard exits locally before any Cynthion/ADB/capture access if the token
  is missing, so the restored pass-through state is harder to capture by
  mistake.
- The compact handoff-status command now prints `next_command`; while this Mac
  is locked, it prints the safe readiness recheck command rather than an
  execute command.
- The compact handoff-status command now also prints
  `status_source=latest_generated_handoff_summary` and
  `status_live_probe=no`; after changing cables or unlocking the Mac, use the
  printed `next_command` for a fresh readiness check.
- The latest refreshed operator handoff was generated at
  `2026-05-11T07:46:38Z`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-handoffs/20260511T074638Z-known-host-baseline/operator-handoff.md`.
  It explicitly warns that the pass-through topology
  `CONTROL -> build-machine`, `TARGET C -> build-machine`,
  `TARGET A -> N-SILVER` is not the known-host capture topology. Normal
  readiness still blocks at Mac lock/focus with `check_ready_rc=1`,
  `mac_console_locked=Yes`, `mac_session_screen_locked=Yes`, and frontmost app
  `Messages`; the check-only `--allow-locked` topology validation returns
  rc `0`. This is not permission to execute while locked.
- A read-only readiness watcher now exists:
  `scripts/watch-n-silver-known-host-readiness.sh`. It only invokes the known
  host wrapper with `--check-ready`, records `safe_mode=check_ready_only`,
  `execute_used=no`, and `topology_confirm_used=no`, and stops when readiness
  reaches the operator-confirmed execute gate. It also has an active-watch
  lock: a second concurrent launch exits as `already_running` with rc `4`
  before polling. The latest foreground one-poll run at
  `2026-05-11T06:38:39Z` wrote
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-known-host-readiness-watch/20260511T063839Z/summary.txt`
  and stayed blocked with `watch_status=BLOCKED_MAC_LOCKED`. Detached launches
  from this API execution environment were reaped before polling, so use a
  normal durable shell for long unattended polling.
- The latest readiness-watch summary can be queried without touching hardware:
  `scripts/summarize-n-silver-known-host-readiness-watch.sh`. It reports
  `readiness_watch_status=present`,
  `status_source=latest_readiness_watch_summary`,
  `status_source_timestamp_utc=20260511T063839Z`,
  `watch_status=BLOCKED_MAC_LOCKED`, and `execute_used=no`.
- At `2026-05-11T07:41:07Z`, the operator restated the pass-through topology
  as `CONTROL -> build-machine`, `TARGET A -> N-SILVER`, and
  `TARGET C -> build-machine`. This is stable transport/restored state only;
  the next known-host baseline still requires N-SILVER direct on build-machine
  USB/ADB, this Mac on TARGET C, and a known keyboard on TARGET A.
- At `2026-05-11T08:13:01Z`, hardware work was paused while the operator
  reconfigures the bench. The pause note records the exact required
  known-host topology and confirms no capture, ADB, fastboot, Cynthion mode
  switch, reboot, flash, phone shell command, or cable-verification command
  was run:
  `docs/d6-fleet/runs/20260511T081301Z-n-silver-paused-awaiting-reconfiguration.md`.
- At `2026-05-11T08:18:37Z`, a documentation-only local D6 completion audit
  ran while hardware remained paused. It reported `FAIL_D6_INCOMPLETE`,
  `pass_count=0`, and `gap_count=29` because there is no claimed-run manifest
  and no rootfs bundle:
  `docs/d6-fleet/runs/20260511T081837Z-n-silver-paused-d6-audit-refresh.md`.

## Quick Status Commands

Use these before asking for or starting an attended capture:

```sh
./scripts/summarize-n-silver-cynthion-handoff-status.sh
./scripts/summarize-n-silver-known-host-readiness-watch.sh
```

Useful current result:

```text
software_preflight_ready=yes
status_source=live_check_ready
status_source_timestamp_utc=20260511T091153Z
status_live_probe=yes
mac_console_locked=No
mac_session_screen_locked=unknown
mac_frontmost_app=Google Chrome
execute_confirm_required=n-silver-known-host-topology-ready
next_action=rerun_known_host_baseline_low_speed_longer_window_wait_for_start
next_command=./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --execute --duration 60 --capture-speed low --confirm-topology n-silver-known-host-topology-ready --label n-silver-known-host-low-speed-keypress-baseline-repeat
```

After unlocking/focusing this Mac and setting the known-host topology, re-run:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --check-ready \
  --capture-speed low \
  --label n-silver-known-host-pre-execute-ready
```

Only run the `--execute` command below after that reports
`n_silver_known_host_keypress_baseline_ready=yes`.

For unattended waiting, use the read-only watcher instead of repeated manual
polls. Start it from a normal durable shell, not this API execution
environment:

```sh
./scripts/watch-n-silver-known-host-readiness.sh --interval 300 --iterations 96
```

This watcher does not start capture. It only records readiness state and prints
the guarded execute command after the safe readiness gate is reached. A
duplicate active launch exits with rc `4` rather than starting a second poller.

## Diagnostic A: Current Device Mode Pass-Through

Purpose: keep N-SILVER stable and prove the build machine can still see the
phone as an Android USB device through the Cynthion inline path.

Current cable state:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> N-SILVER
```

Useful result:

```text
00339362A000940 device ...
cynthion_line=... serial=2a3a4adf30c460de ... protocol=1 ...
```

This is transport evidence only. It is not D6 keyboard proof because N-SILVER
is the USB device and the build machine is the USB host.

## Diagnostic B: Same-Analyzer Known-Host Keyboard Baseline

Purpose: prove that the N-SILVER Cynthion analyzer/cable path can capture real
keyboard reports before interpreting any future N-SILVER phone-host HID reports.

Pre-capture cable state:

```text
N-SILVER phone     -> direct Linux build-machine USB / ADB
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> this Mac
Cynthion TARGET A -> Dell KB216 or known keyboard/device
```

Command shape:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --execute \
  --confirm-topology n-silver-known-host-topology-ready \
  --label n-silver-dell-known-host-keypress-baseline
```

The wrapper preflight can verify analyzer visibility, N-SILVER ADB state, and
Mac lock state, but the TARGET C/TARGET A cable placement is an operator fact.
Before `--execute`, confirm the cable state above, then focus a visible
non-secure text field on this Mac. During the capture window, type:

```text
asdfasdf
hold a for about three seconds
```

Useful result:

```text
classification=KEY_REPORT_BASELINE_PASS
ready_for_phone_cynthion_baseline=yes
```

Afterward, restore the pass-through topology below before the phone-host
diagnostic unless another explicit plan says otherwise.

## Diagnostic C: Stock Android Phone Host

Purpose: see whether N-SILVER stock Android, as USB host, produces any bus
milestone toward a known keyboard/device.

Pre-capture cable state:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> N-SILVER
```

Command shape:

```sh
./scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh \
  --execute \
  --run-audit \
  --changed-variable "<one physical variable>"
```

When the wrapper prints `capture_window=START`, leave CONTROL alone and move:

```text
N-SILVER           -> Cynthion TARGET C
known keyboard     -> Cynthion TARGET A
```

Then type on the keyboard:

```text
asdfasdf
hold a for about three seconds
```

When the wrapper prints `capture_window=END`, restore:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> N-SILVER
```

Useful result: any nonzero phone-host bus milestone, such as attach/reset,
descriptor requests, configuration, interrupt polling, or key reports.

## Interpretation Limit

This run can prove that stock Android starts, fails to start, or partially
starts USB host enumeration through the N-SILVER Cynthion. If it reaches HID
key-report interpretation, run a same-analyzer known-host keyboard baseline
before treating those reports as strong D6 input proof.

## Stop Conditions

- Wrong Cynthion serial selected.
- N-SILVER does not return to build-machine ADB after a run.
- A wrapper reports `capture_wait_timeout=yes`.
- A run tries to use a custom phone image before stock Android attach behavior
  is understood.
- Someone proposes counting device-mode ADB-through-Cynthion as D6 keyboard
  proof.
