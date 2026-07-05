# D6 Fleet Operator Action Log

Updated: 2026-05-11T09:11:53Z

This log collects actions that need operator presence, physical access, or
screen observation while the D6 fleet board is active.
It is intentionally narrower than the board: it lists things a human can do
when back at the bench.

## Waiting For Operator

| Lane | Action | Why It Matters | Preconditions |
| --- | --- | --- | --- |
| P-GREEN / N-SILVER | Validate a Cynthion with a normal laptop-host plus known keyboard before any phone-side keyboard capture. | P-GREEN passed this gate on 2026-05-11T02:07Z: Dell-specific raw HID, parsed Dell HID values, all-keyboards HID, session key events, and Cynthion endpoint-1 pcap all observed real `a/s/d/f` key evidence, and the classifier returned `KEY_REPORT_BASELINE_PASS`. This closes the P-GREEN laptop-host Cynthion baseline blocker but not D6. N-SILVER has ADB transport again and its analyzer protocol-1 path is restored, but it still has no equivalent known-keyboard baseline on the N-SILVER Cynthion. | For P-GREEN, see `docs/d6-fleet/runs/20260511T020718Z-p-green-dell-physical-asdf-enhanced-correlation-pass.md`. For N-SILVER, see `docs/d6-fleet/runs/20260511T023014Z-n-silver-cynthion-protocol1-restore.md`; do not treat P-GREEN evidence as Silver evidence. |
| P-GREEN | Keep Green serial `63180DLCQ000AN` directly connected to build-machine ADB until the next phone-side stock Android Cynthion attach is explicitly started. | The 2026-05-10T11:46Z passive check reacquired Green as stock Android on build-machine ADB, and the 2026-05-11T02:07Z Mac/Dell baseline proves the P-GREEN Cynthion analyzer can capture real keyboard reports. The next physical step is no longer another Mac/Dell baseline; it is a planned stock Android phone-side keyboard attach through the proven analyzer path. | Do not move Green to the Cynthion phone-host topology until an agent gives the exact cable step and return-to-build-machine-ADB plan; see `docs/d6-fleet/runs/20260511T020718Z-p-green-dell-physical-asdf-enhanced-correlation-pass.md` and `docs/d6-fleet/runs/20260510T114654Z-p-green-direct-reacquire-passive.md`. |
| N-SILVER | Rerun the known-host keyboard baseline at low speed with a longer window, typing only after `capture_window=START`. | The first low-speed rerun proved Cynthion endpoint-1 polling (`pcap_ep1_in_polls=30007`) but no key data; macOS also saw zero key events. The operator reported typing after the capture had already exited, so this is a timing miss or wrong input surface, not a keyboard-path pass. This is diagnostic progress, not a D6 claim. | Keep N-SILVER direct on build-machine USB/ADB, Cynthion CONTROL on build-machine, this Mac on TARGET C, known USB keyboard on TARGET A, and a focused visible non-secure Mac text field. Command: `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --execute --duration 60 --capture-speed low --confirm-topology n-silver-known-host-topology-ready --label n-silver-known-host-low-speed-keypress-baseline-repeat`; during capture use the physical TARGET A keyboard to type `asdfasdf`, then hold `a` for about three seconds. See `docs/d6-fleet/runs/20260511T091153Z-n-silver-known-host-low-speed-idle-polling.md`. |
| N-CLEAR | Move Clear from the Mac fastboot/control cable to the powered hub and type the D6 shell-session commands when display text is repeatable. | This is the proven keyboard topology needed for D4/D6 input on the Nothing integration lane. | A named display candidate has produced repeatable visible text and a run capsule exists; verify `this-mac-usb` is free before moving cables. |
| N-PINK | When the operator is available and the board/locks agree, keep Pink on the Windows cable and watch the built-in screen during static display discriminator `012`. Do not move Pink to the powered hub and do not type. | `012` isolates the visible D6 banner from USB-host forcing and the keyboard line editor after `010` restored cleanly but produced no observed `EXPOSE D6 SHELL`. | Use `docs/d6-fleet/runs/20260504T201252Z-n-pink-static-d6-display-discriminator-012-run-capsule.md` and runner `scripts/run-n-pink-static-d6-display-012-attended.sh --execute`; positive target is visible `EXPOSE D6 SHELL` and `PINK DISPLAY`, followed by expected fastboot return and stock `boot_a` restore. |
| N-PINK | Keep Pink metadata-rootfs `011` blocked until a volatile keyboard shell passes. | This is the prepared path to prove `/expose-metadata/d6` rootfs write/readback on the sacrificial Nothing lane, but it spends the fleet-global destructive-write gate. | Use `docs/d6-fleet/runs/20260504T113357Z-n-pink-metadata-rootfs-brightness-011-destructive-capsule.md` only after volatile shell proof, target sign-off, `metadata-destructive-write`, fresh Pink pre-write snapshot, staging to Windows, and recovery readiness. |
| P-GREEN | For the next stock Android Cynthion attach repeat, move Green from the build-machine USB cable to Cynthion TARGET C only after the wrapper starts capture and names the exact physical variable to change. Move it back to the build-machine cable when prompted. | The Mac/Dell Cynthion baseline now passed with real key reports. The first three stock Android phone-side attach attempts produced zero packets, including USB-C re-seat/orientation and analyzer `--power preserve` variants, so the useful next variable is still below-enumeration physical setup: cable/adapter into TARGET C, attach timing, or a known OTG hub/adapter that stock Android already accepts. The wrapper now labels a missed move as `phone_host_result=NO_PHYSICAL_TRANSITION_OBSERVED` and a true move with zero packets as `phone_host_result=ZERO_PACKET_AFTER_PHONE_MOVE`. | Do not run a custom phone image for this step. Use `docs/d6-fleet/p-green-cynthion-run-card.md`, `scripts/summarize-p-green-cynthion-handoff-status.sh --diagnostic B`, or the generated Diagnostic B packet. Command: `scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh --execute --confirm-topology p-green-diagnostic-b-topology-ready --run-audit --changed-variable "<one physical variable>"`. Move the direct cable the build machine identifies as `usb:4-2` / `/sys/bus/usb/devices/4-2` / `Google Pixel 10 Pro XL` / serial `63180DLCQ000AN` only after `capture_window=START`, then restore to direct build-machine USB/ADB after `capture_window=END`. Keep P-GREEN stock, use Cynthion `293784df30c460de`, and keep Dell on TARGET A. Latest packet: `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T082540Z-diagnostic-B/operator-handoff.md`. |
| P-GREEN | Optional diagnostic before the next phone-host keyboard attempt: mimic the N-SILVER topology with Cynthion CONTROL and TARGET C on build-machine, then move the P-GREEN direct data cable to TARGET A when the wrapper starts capture. | This answers whether P-GREEN can carry normal Android device-mode ADB through the same P-GREEN Cynthion inline path. The advantage is that Linux is both the control host and the USB host, so ADB enumeration and USB host behavior are directly observable. The latest guarded execute at 2026-05-11T08:30Z again missed the physical transition: P-GREEN stayed visible as direct build-machine ADB on `usb:4-2` for the whole capture, with `diagnostic_result=NO_PHYSICAL_TRANSITION_OBSERVED`. The next repeat must positively identify the physical P-GREEN direct data cable before capture starts. | Use `docs/d6-fleet/p-green-cynthion-run-card.md`, `scripts/summarize-p-green-cynthion-handoff-status.sh --diagnostic A`, or the generated Diagnostic A packet. Command: `scripts/run-p-green-cynthion-adb-inline-attended.sh --execute --confirm-topology p-green-diagnostic-a-topology-ready --countdown 20 --changed-variable "Diagnostic A: pre-capture TARGET A empty; move P-GREEN to TARGET A after capture_window=START"`. At `capture_window=START`, unplug the direct cable the build machine identifies as `usb:4-2` / `/sys/bus/usb/devices/4-2` / `Google Pixel 10 Pro XL` / serial `63180DLCQ000AN`, then plug P-GREEN into Cynthion TARGET A only. This is not D6 keyboard proof; after `capture_window=END`, move P-GREEN back to direct build-machine USB/ADB. Latest packet: `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T082532Z-diagnostic-A/operator-handoff.md`. |
| P-GREEN | Be ready for Power+Volume Down only if the P-GREEN agent reports that automatic stock `init_boot` restore did not return Green to Android or fastboot. | The 018 run temporarily flashes active-slot `init_boot` and then restores stock, so recovery readiness is still required even though the payload is read-only with respect to D6 rootfs state. | Do not press buttons preemptively. The agent will ask only after the restore path fails or Green is not visible on the expected build-machine cable. |
| P-GREEN | Approve and run the blocked Pixel metadata-rootfs destructive capsule only after Green proves keyboard input on a non-closed Pixel USB path. | This is the prepared path to prove `/expose-metadata/d6` rootfs write/readback on the sacrificial Pixel lane, but it spends the destructive-write gate and cannot rely on the closed MAX77759 force-path. | Use `docs/d6-fleet/runs/20260504T031100Z-p-green-metadata-rootfs-destructive-capsule.md`; requires keyboard proof, Pixel target sign-off, `metadata-destructive-write`, `pixel-destructive-write`, fresh Green pre-write snapshot, staged wrapper SHA `d70a424c299e031d483a9ef021ffa81f6e45ee0795d402b02fcec20da8ef5c3b`, and recovery readiness. |
| P-LAVENDER | No pending operator action; keep Lavender connected on stock Android. | The refined Exynos D1/D4 `handoff-002` run lost USB before ADB evidence, required bootloader recovery, and stock `init_boot_b` was restored successfully. A safer `handoff-003` evidence-retaining artifact is reviewed, but it should wait for explicit board/lock alignment. | Do not ask for bootloader entry, powered-hub movement, or keyboard observation unless a future reviewed artifact needs recovery help or a later powered-hub candidate is explicitly promoted. |
| P-MUSTANG | No pending operator action. Keep Porcelain on stock Android as the controlled Pixel evidence unit. | 017 has already classified the root-hub/no-downstream split and restored stock `init_boot_b`; repeating the Porcelain role ladder is not useful. | A new source-backed P-MUSTANG variable must be named before any further Porcelain phone work. |

## Latest Read-Only Status

- `2026-05-11T09:11:53Z` N-SILVER known-host low-speed idle polling:
  guarded low-speed execute produced artifacts under
  `/Users/ccheever/expose-build/cynthion/20260511T090835Z-n-silver-known-host-low-speed-keypress-baseline`
  and exited nonzero. Corrected classification is
  `NO_KEYPRESS_OBSERVED_IDLE_POLLING`: Cynthion saw endpoint-1 polling
  (`pcap_ep1_in_polls=30007`) but no key data, and macOS saw zero keyboard
  events during the 30-second window. The operator reported typing after the
  capture had already exited, so this is a timing miss or wrong input surface,
  not keyboard-path proof. See
  `docs/d6-fleet/runs/20260511T091153Z-n-silver-known-host-low-speed-idle-polling.md`.
- `2026-05-11T08:33:03Z` N-SILVER known-host full-speed invalid:
  first guarded execute produced artifacts under
  `/Users/ccheever/expose-build/cynthion/20260511T082858Z-n-silver-dell-known-host-keypress-baseline`
  and exited nonzero with `classification=OTHER_KEYBOARD_INPUT_NO_DELL_OR_PCAP`.
  macOS saw nonzero SteelSeries/internal keyboard reports, but Cynthion
  endpoint-1 keyboard reports were absent. The pcap showed Low Speed line
  state while the helper had used `--speed full`; added selectable
  `--capture-speed`, generalized endpoint-1 classification across USB
  addresses, and confirmed low-speed readiness passes. See
  `docs/d6-fleet/runs/20260511T083303Z-n-silver-known-host-full-speed-invalid.md`.
- `2026-05-11T08:32:30Z` P-GREEN Diagnostic A transition missed repeat:
  guarded Diagnostic A started capture and prompted the move after
  `capture_window=START`, but polling never saw P-GREEN leave direct
  build-machine ADB `usb:4-2`. The run classified as
  `NO_PHYSICAL_TRANSITION_OBSERVED`; P-GREEN restored to direct ADB and the
  analyzer remained visible. The next repeat needs positive identification of
  the physical `usb:4-2` P-GREEN data cable before capture. See
  `docs/d6-fleet/runs/20260511T083024Z-p-green-diagnostic-a-transition-missed-repeat.md`.
- `2026-05-11T08:25:54Z` N-SILVER known-host readiness pass:
  after the operator reported the requested topology was set, the first safe
  check found the selected N-SILVER Cynthion in Apollo Debugger mode. Restored
  analyzer mode on hardware serial `ZQOKKKKMGJJVCIBAEA3FSOQN74`, then reran
  `--check-ready`; it passed with Mac console unlocked, N-SILVER ADB `device`
  on `usb:5-1`, both Cynthions in analyzer mode, and
  `n_silver_known_host_keypress_baseline_ready=yes`. No capture has run yet;
  waiting for the operator to verify keyboard input in the focused text field
  and say `go`. See
  `docs/d6-fleet/runs/20260511T082554Z-n-silver-known-host-readiness-pass.md`.
- `2026-05-11T08:18:54Z` P-GREEN Diagnostic A operator text fix:
  fixed stale dry-run wording in the Diagnostic A wrapper so it no longer asks
  for P-GREEN on TARGET A before capture. The dry-run now states TARGET A is
  empty in the pre-capture topology and that P-GREEN moves to TARGET A only
  after `capture_window=START`. Added a static operator-text test; it and the
  wrapper guard regression passed. A corrected dry-run selected analyzer
  `293784df30c460de`, saw P-GREEN direct ADB on `usb:4-2`, and did not start
  capture. No stale process or lock remained. See
  `docs/d6-fleet/runs/20260511T081854Z-p-green-diagnostic-a-operator-text-fix.md`.
- `2026-05-11T08:18:37Z` N-SILVER paused D6 audit refresh:
  local completion audit ran while hardware remained paused. It reported
  `FAIL_D6_INCOMPLETE`, `pass_count=0`, and `gap_count=29` because there is
  no claimed-run manifest and no rootfs bundle for N-SILVER. No hardware
  readiness probe, capture, ADB, fastboot, Cynthion mode switch, reboot,
  flash, phone shell command, or cable-verification command was run. See
  `docs/d6-fleet/runs/20260511T081837Z-n-silver-paused-d6-audit-refresh.md`.
- `2026-05-11T08:15:22Z` P-GREEN waiting Diagnostic A process/lock check:
  local process scan showed no stale P-GREEN/Cynthion/Packetry helper beyond
  the transient check commands, and the local Cynthion lock scan printed no
  lock files. Compact Diagnostic A status still points at the 08:11 handoff
  packet with `preflight_ready=yes`, `preflight_scope=software_only`,
  `physical_topology_confirmed=no`, and D6 incomplete with 25 gaps. No
  capture, phone command, Cynthion mode switch, reboot, flash, rootfs write,
  or cable move was run. See
  `docs/d6-fleet/runs/20260511T081522Z-p-green-waiting-diagnostic-a-process-lock-check.md`.
- `2026-05-11T08:13:01Z` N-SILVER paused awaiting reconfiguration:
  operator asked to pause and requested the exact physical reconfiguration
  steps. Hardware work is paused until the known-host topology is reported as
  set: N-SILVER direct to build-machine USB/ADB, Cynthion CONTROL on the
  build machine, this Mac on TARGET C, and the known USB keyboard on TARGET A.
  The latest handoff remains expected-negative with Mac lock `Yes/Yes`, D6
  incomplete with 25 gaps, and no active watcher or wrapper process. No
  capture, ADB, fastboot, Cynthion mode switch, reboot, flash, phone shell
  command, or cable-verification command was run. See
  `docs/d6-fleet/runs/20260511T081301Z-n-silver-paused-awaiting-reconfiguration.md`.
- `2026-05-11T08:11:30Z` P-GREEN D6 audit and handoff refresh:
  fresh host-side completion audit still reports `FAIL_D6_INCOMPLETE`,
  `pass_count=6`, and `gap_count=25`; missing gates remain on-phone
  kernel/PID1/display/keyboard/rootfs readback/persistence/recovery,
  non-operator reproduction, and evidence-control transition. Regenerated the
  current Diagnostic A/B handoff packets; both still report
  `preflight_scope=software_only` and `physical_topology_confirmed=no`. No
  capture, phone command, Cynthion mode switch, reboot, flash, rootfs write,
  or cable move was run. See
  `docs/d6-fleet/runs/20260511T081130Z-p-green-d6-audit-and-handoff-refresh.md`.
- `2026-05-11T07:46:45Z` P-GREEN live handoff refresh:
  regenerated current Diagnostic A/B handoff packets from a fresh read-only
  readiness check. P-GREEN remains direct ADB `device` on `usb:4-2`, direct
  identity `Google Pixel 10 Pro XL` serial `63180DLCQ000AN`, Cynthion
  `293784df30c460de` is present in analyzer mode, no local lock is present,
  and D6 remains incomplete with 25 gaps. The refreshed packets still report
  `preflight_scope=software_only` and `physical_topology_confirmed=no`. No
  capture, phone command, Cynthion mode switch, reboot, flash, or cable move
  was run. See
  `docs/d6-fleet/runs/20260511T074645Z-p-green-live-handoff-refresh.md`.
- `2026-05-11T07:46:38Z` N-SILVER operator handoff refresh:
  regenerated the read-only known-host handoff after hardening the warning
  about pass-through versus capture topology. The latest packet is
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-handoffs/20260511T074638Z-known-host-baseline/operator-handoff.md`.
  It still reports `check_ready_rc=1`, Mac lock `Yes/Yes`, frontmost app
  `Messages`, allow-locked topology check rc `0`, and D6 incomplete with 25
  gaps. No capture, phone command, Cynthion mode switch, reboot, flash, or
  cable move was run. See
  `docs/d6-fleet/runs/20260511T074107Z-n-silver-operator-pass-through-restated.md`.
- `2026-05-11T07:41:07Z` N-SILVER operator pass-through restated:
  operator reported `CONTROL -> build-machine`, `TARGET A -> N-SILVER`, and
  `TARGET C -> build-machine`. This is the restored Android device-mode
  pass-through topology, not the D6-relevant known-host keyboard baseline. The
  read-only readiness-watch summary still points at the 06:38
  `BLOCKED_MAC_LOCKED` poll, the generated handoff still reports
  `check_ready_rc=1`, and no watcher or wrapper process is active. No capture,
  phone command, Cynthion mode switch, or cable move was run. See
  `docs/d6-fleet/runs/20260511T074107Z-n-silver-operator-pass-through-restated.md`.
- `2026-05-11T07:39:29Z` P-GREEN handoff status summarizer:
  added a compact read-only handoff status helper and fixture test. Live
  Diagnostic A and B summaries both remain expected-negative with
  `preflight_ready=yes`, `preflight_scope=software_only`,
  `physical_topology_confirmed=no`, and next action to confirm the selected
  topology before executing a wrapper. No capture, phone command, Cynthion
  mode switch, reboot, flash, or cable move was run. See
  `docs/d6-fleet/runs/20260511T073929Z-p-green-handoff-status-summarizer.md`.
- `2026-05-11T07:31:59Z` P-GREEN topology state fields:
  readiness and generated handoff packets now include
  `preflight_scope=software_only` and `physical_topology_confirmed=no` for
  both Diagnostic A and B. This makes the machine-readable handoff match the
  run-card warning that preflight readiness is not physical bench
  confirmation. `bash -n`, guard test, and `git diff --check` passed. No
  capture, phone command, Cynthion mode switch, or cable move was run. See
  `docs/d6-fleet/runs/20260511T073159Z-p-green-topology-state-fields.md`.
- `2026-05-11T06:39:44Z` N-SILVER readiness watch lock and detached attempt:
  added a duplicate guard to the no-capture known-host readiness watcher. A
  second active launch now exits as `already_running` with rc `4` before
  polling. A foreground one-poll run wrote
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-known-host-readiness-watch/20260511T063839Z/summary.txt`
  and stayed `BLOCKED_MAC_LOCKED`. Detached launches from this API execution
  environment were reaped before polling, stale locks were cleared, and no
  long-lived watcher is active. See
  `docs/d6-fleet/runs/20260511T063944Z-n-silver-readiness-watch-lock-and-detached-attempt.md`.
- `2026-05-11T07:13:09Z` P-GREEN waiting Diagnostic A readiness recheck:
  read-only readiness is unchanged: P-GREEN remains direct ADB `device` on
  `usb:4-2`, direct identity `Google Pixel 10 Pro XL` serial
  `63180DLCQ000AN`, fastboot absent, P-GREEN Cynthion `293784df30c460de`
  present, no local lock, both Diagnostic A/B preflights ready, and D6
  incomplete with 25 gaps. No capture, phone command, Cynthion mode switch, or
  cable move was run. See
  `docs/d6-fleet/runs/20260511T071309Z-p-green-waiting-diagnostic-a-readiness-recheck.md`.
- `2026-05-11T06:27:44Z` P-GREEN guard test recheck:
  re-ran the local P-GREEN Cynthion wrapper guard test. It returned
  `PASS p-green-cynthion-wrapper-guards`, confirming both attended wrappers
  still reject `--execute` without the required topology token before hardware
  access. No capture, phone command, Cynthion mode switch, or cable move was
  run. See
  `docs/d6-fleet/runs/20260511T062744Z-p-green-guard-test-recheck.md`.
- `2026-05-11T06:21:34Z` P-GREEN Diagnostic A start guard documentation:
  clarified the P-GREEN run card so `diagnostic_a_preflight_ready=yes` is
  explicitly software readiness only, not physical topology confirmation. The
  `--confirm-topology p-green-diagnostic-a-topology-ready` token is valid only
  after CONTROL, TARGET C, TARGET A, and the P-GREEN direct cable state have
  actually been checked. No capture, phone command, Cynthion mode switch, or
  cable move was run. See
  `docs/d6-fleet/runs/20260511T062134Z-p-green-diagnostic-a-start-guard-doc.md`.
- `2026-05-11T06:10:13Z` P-GREEN waiting Diagnostic A readiness recheck:
  read-only readiness still reports P-GREEN direct ADB `device` on `usb:4-2`,
  direct identity `Google Pixel 10 Pro XL` serial `63180DLCQ000AN`, fastboot
  absent, P-GREEN Cynthion `293784df30c460de` present, no local Cynthion lock,
  both Diagnostic A/B preflights ready, and D6 incomplete with 25 gaps. No
  capture, phone command, Cynthion mode switch, or cable move was run. See
  `docs/d6-fleet/runs/20260511T061013Z-p-green-waiting-diagnostic-a-readiness-recheck.md`.
- `2026-05-11T05:39:24Z` N-SILVER objective audit refresh:
  refreshed the prompt-to-artifact checklist after the readiness watcher and
  watch-status summarizer landed. Cynthion work remains preparatory:
  transport, analyzer restore, guarded known-host wrapper, current handoff,
  handoff status, readiness watch, and readiness-watch status are covered, but
  N-SILVER D6 remains incomplete. The current readiness watch and handoff
  status are both expected-negative on Mac lock, and the D6 audit remains
  `FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`. See
  `docs/d6-fleet/runs/20260511T053924Z-n-silver-objective-audit-refresh.md`.
- `2026-05-11T05:20:29Z` N-SILVER readiness-watch status summarizer:
  added `scripts/summarize-n-silver-known-host-readiness-watch.sh` and
  `scripts/test-n-silver-known-host-readiness-watch-status.sh`. The summarizer
  is read-only and reports the latest watch summary without running ADB,
  fastboot, Cynthion capture, Packetry, bitstream switches, or phone commands.
  Initial output pointed at the 05:15 watch run with
  `watch_status=BLOCKED_MAC_LOCKED`, `ready=no`, frontmost app `Messages`,
  `safe_mode=check_ready_only`, `execute_used=no`, and
  `topology_confirm_used=no`. See
  `docs/d6-fleet/runs/20260511T052029Z-n-silver-readiness-watch-status-summarizer.md`.
- `2026-05-11T05:19:44Z` P-GREEN handoff refresh after topology comparison:
  regenerated the current guarded Diagnostic A/B packets from live readiness.
  P-GREEN is still direct ADB `device` on `usb:4-2`, Cynthion
  `293784df30c460de` is present, no local lock is present, both diagnostic
  preflights are ready, and D6 remains incomplete with 25 gaps. No capture,
  phone command, Cynthion mode switch, or cable move was run. See
  `docs/d6-fleet/runs/20260511T051944Z-p-green-handoff-refresh-after-topology-comparison.md`.
- `2026-05-11T05:16:27Z` P-GREEN / N-SILVER topology comparison:
  recorded the practical difference between the N-SILVER-style device-mode
  diagnostic and the P-GREEN D6-relevant phone-host keyboard path. Diagnostic
  A can isolate Cynthion pass-through with Linux as observable USB host, but
  Diagnostic B remains the only current stock Android keyboard path toward D6.
  No capture, phone command, Cynthion mode switch, or cable move was run. See
  `docs/d6-fleet/runs/20260511T051627Z-p-green-n-silver-topology-comparison.md`.
- `2026-05-11T05:15:20Z` N-SILVER readiness watch helper:
  added `scripts/watch-n-silver-known-host-readiness.sh` and
  `scripts/test-n-silver-known-host-readiness-watch.sh`. The helper only calls
  the known-host wrapper with `--check-ready`, records
  `safe_mode=check_ready_only`, `execute_used=no`, and
  `topology_confirm_used=no`, and stops when the safe readiness gate reaches
  the operator-confirmed execute state. The fixture test passed, and a live
  one-poll run wrote
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-known-host-readiness-watch/20260511T051520Z/summary.txt`
  with `watch_status=BLOCKED_MAC_LOCKED`, frontmost app `Messages`, and no
  capture or phone action. See
  `docs/d6-fleet/runs/20260511T051520Z-n-silver-readiness-watch-helper.md`.
- `2026-05-11T05:11:17Z` N-SILVER operator handoff refresh:
  regenerated the same-analyzer known-host keyboard-baseline handoff. Normal
  readiness still blocks at Mac lock/focus, but the check-only `--allow-locked`
  topology validation sees both analyzers, N-SILVER ADB `device` on `usb:7-1`,
  and `n_silver_known_host_keypress_baseline_ready=yes` with
  `software_preflight_only` scope. The compact handoff status now points at
  `status_source_timestamp_utc=20260511T051117Z`; D6 remains
  `FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`. No capture, phone
  command, Cynthion mode switch, or cable move was run. See
  `docs/d6-fleet/runs/20260511T051117Z-n-silver-operator-handoff-refresh.md`.
- `2026-05-11T05:12:31Z` P-GREEN handoff refresh after audit:
  regenerated the guarded Diagnostic A/B handoff packets so their embedded
  readiness status points at the 05:08 P-GREEN D6 audit. Both packets still
  report software preflight ready, P-GREEN direct ADB on `usb:4-2`, Cynthion
  present, no local lock, and D6 incomplete with 25 gaps. No capture, phone
  command, or cable move was run. See
  `docs/d6-fleet/runs/20260511T051231Z-p-green-handoff-refresh-after-audit.md`.
- `2026-05-11T05:10:03Z` N-SILVER follow-up known-host readiness:
  a new live non-executing `--check-ready` still stopped at the Mac lock gate,
  before analyzer/ADB/capture/phone checks, with `mac_console_locked=Yes`,
  `mac_session_screen_locked=Yes`, frontmost app `Messages`, and
  `n_silver_known_host_keypress_baseline_ready=no`. No capture, phone command,
  Cynthion mode switch, or cable move was run. See
  `docs/d6-fleet/runs/20260511T051003Z-n-silver-followup-known-host-readiness.md`.
- `2026-05-11T05:08:31Z` P-GREEN post-guard D6 audit:
  refreshed the manifest-backed P-GREEN completion audit after adding the
  execute-confirm guard. Result remains `FAIL_D6_INCOMPLETE`, `pass_count=6`,
  `gap_count=25`; rootfs bundle review passes, but the on-phone D6 gates are
  still missing. No capture, phone command, or cable move was run. See
  `docs/d6-fleet/runs/20260511T050831Z-p-green-post-guard-d6-audit.md`.
- `2026-05-11T05:08:20Z` N-SILVER validation after transport note:
  after recording the 05:05 transport-still-stable result, local validation
  passed `git diff --check`, shell syntax checks, the N-SILVER handoff status
  fixture, and the known-host execute-confirm guard test. The compact handoff
  status remains expected-negative with `check_ready_rc=1`,
  `mac_console_locked=Yes`, frontmost app `Messages`, and
  `next_action=unlock_and_focus_mac_then_recheck_known_host_readiness`; the
  D6 audit remains `FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`.
  See
  `docs/d6-fleet/runs/20260511T050820Z-n-silver-validation-after-transport-note.md`.
- `2026-05-11T05:05:07Z` N-SILVER transport-still-stable recheck:
  a fresh read-only build-machine check still sees N-SILVER ADB `device` on
  `usb:7-1`, no fastboot rows, both Cynthions in analyzer mode, and no active
  N-SILVER watcher/run process. No capture, phone command, Cynthion mode
  switch, or cable move was run. This preserves the current pass-through
  baseline only; the D6-relevant blocker remains Mac unlock/focus plus the
  known-host physical topology. See
  `docs/d6-fleet/runs/20260511T050507Z-n-silver-transport-still-stable.md`.
- `2026-05-11T05:03:36Z` N-SILVER live known-host readiness recheck:
  a fresh normal `--check-ready` still stops at the local Mac lock gate before
  analyzer/ADB checks, with `mac_console_locked=Yes`,
  `mac_session_screen_locked=Yes`, frontmost app `Messages`, and
  `n_silver_known_host_keypress_baseline_ready=no`. No capture, phone command,
  Cynthion access, or cable move was run. See
  `docs/d6-fleet/runs/20260511T050336Z-n-silver-live-known-host-readiness-recheck.md`.
- `2026-05-11T05:01:36Z` N-SILVER objective audit refresh:
  refreshed the prompt-to-artifact checklist against the latest handoff
  tooling. Cynthion progress remains preparatory: transport, analyzer restore,
  guarded known-host wrapper, handoff packet, compact status, and operator
  instructions are covered, but N-SILVER D6 is still incomplete. Latest audit
  remains `FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`. No capture,
  phone command, or cable move was run. See
  `docs/d6-fleet/runs/20260511T050136Z-n-silver-objective-audit-refresh.md`.
- `2026-05-11T05:00:44Z` P-GREEN execute confirm guard:
  both P-GREEN attended Cynthion wrappers now require an explicit
  `--confirm-topology` token with `--execute`. The readiness checker and
  handoff packets include the guarded commands. The guard test passed and no
  capture, phone command, or cable move was run. See
  `docs/d6-fleet/runs/20260511T050044Z-p-green-execute-confirm-guard.md`.
- `2026-05-11T05:00:03Z` N-SILVER handoff status source:
  the compact N-SILVER handoff status now prints
  `status_source=latest_generated_handoff_summary`,
  `status_source_timestamp_utc`, and `status_live_probe=no`, making clear that
  it summarizes the latest generated handoff rather than live hardware state.
  The fixture test passed. No capture, phone command, or cable move was run.
  See
  `docs/d6-fleet/runs/20260511T050003Z-n-silver-handoff-status-source.md`.
- `2026-05-11T04:57:55Z` N-SILVER handoff next command:
  the compact N-SILVER handoff status now prints `next_command`. While the Mac
  remains locked, it points to the safe readiness recheck command instead of
  the guarded execute command. The fixture test passed. No capture, phone
  command, or cable move was run. See
  `docs/d6-fleet/runs/20260511T045755Z-n-silver-handoff-next-command.md`.
- `2026-05-11T04:55:41Z` P-GREEN live handoff refresh:
  readiness and Diagnostic A/B handoff packets were regenerated after the
  N-SILVER topology comparison. P-GREEN remains direct ADB `device` on
  `usb:4-2`, analyzer `293784df30c460de` is present, both diagnostic
  preflights are ready, and the D6 audit remains `FAIL_D6_INCOMPLETE` with
  `gap_count=25`. No capture, phone command, or cable move was run. See
  `docs/d6-fleet/runs/20260511T045541Z-p-green-live-handoff-refresh.md`.
- `2026-05-11T04:52:23Z` N-SILVER known-host execute confirm guard:
  the known-host wrapper now requires
  `--confirm-topology n-silver-known-host-topology-ready` with `--execute` and
  exits locally before hardware access if the token is missing. The refreshed
  handoff includes the guarded command, and compact status prints
  `execute_confirm_required=n-silver-known-host-topology-ready`. Guard and
  handoff tests passed. No capture, phone command, or cable move was run. See
  `docs/d6-fleet/runs/20260511T045223Z-n-silver-known-host-execute-confirm-guard.md`.
- `2026-05-11T04:51:21Z` P-GREEN diagnostic-specific handoff status:
  readiness now emits selected Diagnostic A/B lane statuses and next actions.
  The regenerated Diagnostic B packet reports
  `READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_B` and
  `operator_confirm_run_card_diagnostic_b_cable_state_then_execute_wrapper`
  instead of pointing back to Diagnostic A. No capture or phone command was
  run. See
  `docs/d6-fleet/runs/20260511T045121Z-p-green-diagnostic-specific-handoff-status.md`.
- `2026-05-11T04:48:13Z` N-SILVER handoff frontmost app signal:
  the compact handoff status now prints `mac_frontmost_app`. The refreshed
  handoff reports `mac_frontmost_app=Messages`, normal readiness still blocked
  by Mac lock, and D6 still incomplete with `pass_count=4`, `gap_count=25`.
  No capture, phone command, or cable move was run. See
  `docs/d6-fleet/runs/20260511T044813Z-n-silver-handoff-frontmost-app.md`.
- `2026-05-11T04:46:44Z` P-GREEN objective audit and handoff refresh:
  copied the reviewed P-GREEN rootfs bundle from build-machine into the local
  audit mirror, made the P-GREEN audit wrapper emit
  `d6_objective=p_green_single_device_d6`, protected P-MUSTANG behavior with
  `scripts/test-p-mustang-d6-completion-audit.sh`, and reran the manifest D6
  audit. Result remains `FAIL_D6_INCOMPLETE`, `pass_count=6`, `gap_count=25`:
  rootfs bundle review passes, but every on-phone D6 proof gate remains open.
  The latest Diagnostic A/B packets now show `latest_d6_gap_count=25`. See
  `docs/d6-fleet/runs/20260511T044644Z-p-green-objective-audit-and-handoff-refresh.md`.
- `2026-05-11T04:45:08Z` N-SILVER known-host readiness recheck:
  the compact handoff summarizer still reports normal readiness blocked by Mac
  lock and D6 incomplete (`FAIL_D6_INCOMPLETE`, `pass_count=4`,
  `gap_count=25`). A direct `--check-ready` recheck stopped before capture with
  `mac_console_locked=Yes`, `mac_session_screen_locked=Yes`, frontmost app
  `Messages`, and `n_silver_known_host_keypress_baseline_ready=no`. No capture,
  phone command, or cable move was run. See
  `docs/d6-fleet/runs/20260511T044508Z-n-silver-known-host-readiness-recheck.md`.
- `2026-05-11T04:42:04Z` P-GREEN handoff move/restore fields:
  the readiness checker now emits selected diagnostic move/restore timing
  fields and the generated handoff packet prints them. Diagnostic A and B both
  say to move only after `capture_window=START` and restore to direct
  build-machine USB/ADB after `capture_window=END`. No capture or phone
  command was run. See
  `docs/d6-fleet/runs/20260511T044204Z-p-green-handoff-move-restore-fields.md`.
- `2026-05-11T04:39:43Z` P-GREEN phone-host start signal order:
  the D6-relevant stock Android phone-host wrapper now starts the Cynthion
  capture process, waits one second, and only then prints
  `capture_window=START`. This makes the START signal the right time to move
  P-GREEN to TARGET C. `bash -n` and `--check-ready` passed; no capture or
  phone command was run. See
  `docs/d6-fleet/runs/20260511T043943Z-p-green-phone-host-start-signal-order.md`.
- `2026-05-11T04:39:05Z` N-SILVER objective completion audit:
  mapped the active N-SILVER objective to concrete artifacts and current
  evidence. The handoff packet is present, but normal readiness is blocked by
  Mac lock and the current next action is
  `unlock_and_focus_mac_then_recheck_known_host_readiness`. The D6 audit
  remains `FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`. See
  `docs/d6-fleet/runs/20260511T043905Z-n-silver-objective-completion-audit.md`.
- `2026-05-11T04:36:57Z` P-GREEN handoff pre-start topology:
  the generated Diagnostic A/B packets now include a `Before Starting` block
  listing the topology to confirm before capture. Diagnostic A confirms
  `CONTROL_to_build_machine`, `TARGET_C_to_build_machine`, `TARGET_A_empty`,
  and `P_GREEN_direct_build_machine_ADB`; Diagnostic B confirms
  `CONTROL_to_build_machine`, `TARGET_A_Dell_KB216`, `TARGET_C_empty`, and
  `P_GREEN_direct_build_machine_ADB`. No capture or phone command was run. See
  `docs/d6-fleet/runs/20260511T043657Z-p-green-handoff-prestart-topology.md`.
- `2026-05-11T04:32:45Z` P-GREEN selected diagnostic readiness fields:
  the readiness checker now emits Diagnostic B's own preflight and required
  physical topology fields, and the handoff generator reads the selected
  diagnostic's fields. Latest Diagnostic A and B packets are regenerated under
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T043245Z-diagnostic-A/`
  and
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T043245Z-diagnostic-B/`.
  No capture or phone command was run. See
  `docs/d6-fleet/runs/20260511T043245Z-p-green-selected-diagnostic-readiness-fields.md`.
- `2026-05-11T04:32:27Z` N-SILVER Cynthion operator handoff:
  added `scripts/print-n-silver-cynthion-operator-handoff.sh`, which generated
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-handoffs/20260511T043227Z-known-host-baseline/operator-handoff.md`.
  The packet records normal readiness blocked by Mac lock, validated topology
  fields, exact command, success/invalid signals, restore state, and D6 audit
  `FAIL_D6_INCOMPLETE` with `gap_count=25`. No capture or phone command was
  run. The read-only summarizer reports
  `next_action=unlock_and_focus_mac_then_recheck_known_host_readiness`. See
  `docs/d6-fleet/runs/20260511T043227Z-n-silver-cynthion-operator-handoff.md`.
- `2026-05-11T04:29:31Z` P-GREEN readiness before Diagnostic A:
  a fresh read-only readiness check still sees P-GREEN direct on build-machine
  ADB `usb:4-2`, direct move identity `18d1:4ee7` / `Google Pixel 10 Pro XL`
  / serial `63180DLCQ000AN`, P-GREEN fastboot absent, Cynthion analyzer
  `293784df30c460de` present, no local Cynthion lock, and Diagnostic A
  preflight ready. Latest D6 audit is still `FAIL_D6_INCOMPLETE` with
  `gap_count=26`. No capture or phone command was run. See
  `docs/d6-fleet/runs/20260511T042931Z-p-green-readiness-pre-diagnostic-a.md`.
- `2026-05-11T04:27:11Z` N-SILVER known-host topology fields:
  hardened the known-host wrapper to print machine-readable capture/restore
  topology fields. Normal `--check-ready` blocks because this Mac again reports
  locked (`mac_console_locked=Yes`, `mac_session_screen_locked=Yes`,
  `mac_lock_signal_conflict=yes`). A check-only `--allow-locked` validation
  confirmed analyzer `2a3a4adf30c460de`, N-SILVER ADB `device`, and the new
  fields without starting capture. This does not make locked execution safe.
  See
  `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md`.
- `2026-05-11T04:24:30Z` P-GREEN Cynthion operator handoff packets:
  `scripts/print-p-green-cynthion-operator-handoff.sh` now turns the live
  readiness output into concise Markdown packets for Diagnostic A and
  Diagnostic B. Both packets report `software_preflight_ready=yes`, the exact
  direct move identity `usb:4-2` / serial `63180DLCQ000AN`, the destination
  Cynthion port, the wrapper command, success signal, invalid signal, and the
  current D6 audit status `FAIL_D6_INCOMPLETE` with `gap_count=26`. This is
  read-only handoff evidence; no capture or phone command was run. See
  `docs/d6-fleet/runs/20260511T042430Z-p-green-cynthion-operator-handoff-packets.md`.
- `2026-05-11T04:21:27Z` P-GREEN direct USB sysfs readiness:
  the P-GREEN readiness checker now identifies the exact direct USB device that
  must disappear during the next move: `usb:4-2`,
  `/sys/bus/usb/devices/4-2`, `18d1:4ee7`, manufacturer `Google`, product
  `Pixel 10 Pro XL`, serial `63180DLCQ000AN`, speed `5000`. It also emits
  machine-readable move directions and success/invalid signals for Diagnostic A
  and Diagnostic B. This is read-only operator-error reduction, not D6 evidence. See
  `docs/d6-fleet/runs/20260511T035926Z-p-green-direct-usb-sysfs-readiness.md`.
- `2026-05-11T04:21:23Z` N-SILVER pass-through status after user report:
  after the operator reported `CONTROL -> build-machine`,
  `TARGET C -> build-machine`, `TARGET A -> N-SILVER`, read-only
  build-machine checks saw N-SILVER ADB `device` on `usb:7-1`, no fastboot
  devices, both Cynthions in analyzer mode, and no N-SILVER watcher/status
  processes. This confirms transport stability only, not D6. See
  `docs/d6-fleet/runs/20260511T042123Z-n-silver-pass-through-status-after-user-report.md`.
- `2026-05-11T03:56:55Z` N-SILVER known-host software readiness:
  software-only `--check-ready` now passes for the same-analyzer known-host
  baseline: `mac_console_locked=No`, `mac_session_screen_locked=unknown`,
  `mac_lock_signal_conflict=no`, analyzer `2a3a4adf30c460de`, N-SILVER ADB
  `device`, and `n_silver_known_host_keypress_baseline_ready=yes`. No capture
  ran. Remaining operator work is physical: put N-SILVER directly on
  build-machine ADB, this Mac on the N-SILVER Cynthion TARGET C port, the
  known keyboard on TARGET A, and focus a visible non-secure Mac text field.
  See
  `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md`.
- `2026-05-11T03:45:46Z` N-SILVER neutral Cynthion serial dry-run:
  the shared Mac/Cynthion correlation helper now accepts neutral
  `CYNTHION_SERIAL` while preserving the P-GREEN fallback. The N-SILVER
  known-host wrapper dry-ran with `cynthion_serial=2a3a4adf30c460de`, compiled
  the monitor stack, and did not start capture. This removes a P-GREEN-named
  environment-variable dependency from the N-SILVER wrapper. That dry-run still
  saw the earlier Mac lock state; the later `03:56:55Z` recheck cleared the
  software lock/preflight blocker. See
  `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md`.
- `2026-05-11T03:55:35Z` P-GREEN Cynthion transition guard hardening:
  both P-GREEN attended Cynthion wrappers now poll direct ADB during capture,
  print live `still_direct_adb` hints, record `physical_transition_observed`,
  and classify missed moves as `NO_PHYSICAL_TRANSITION_OBSERVED`. The
  D6-relevant phone-host wrapper now separates `ZERO_PACKET_AFTER_PHONE_MOVE`
  from a missed physical move. `bash -n`, readiness checks, and dry-runs passed
  without starting capture; final readiness still shows P-GREEN direct ADB on
  `usb:4-2`, analyzer present, no local lock, and the fresh post-hardening D6
  audit remains `FAIL_D6_INCOMPLETE`, `pass_count=5`, `gap_count=26`. See
  `docs/d6-fleet/runs/20260511T034245Z-p-green-cynthion-transition-guard-hardening.md`.
- `2026-05-11T03:20:19Z` N-SILVER known-host readiness block:
  the known-host wrapper now labels physical topology as operator-required and
  software preflight as software-only. A `--check-ready` run blocked because
  this Mac reported `mac_session_screen_locked=Yes` with
  `mac_lock_signal_conflict=yes`. This historical block was superseded by the
  later `03:56:55Z` software readiness pass; the remaining requirement is
  physical topology plus a focused visible text field. See
  `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md`.
- `2026-05-11T03:12:21Z` P-GREEN Cynthion ADB inline transition missed:
  ran the optional N-SILVER-style Diagnostic A twice. Both attempts kept seeing
  P-GREEN as direct build-machine ADB on `usb:4-2` during the capture window,
  with `saw_absent_after_start=no`, `inline_adb_seen=no`, and `records=0`.
  Treat these as missed or wrong-cable physical-transition attempts, not as
  proof that the inline Cynthion path failed and not as D6 evidence. See
  `docs/d6-fleet/runs/20260511T031221Z-p-green-cynthion-adb-inline-transition-missed.md`.
- `2026-05-11T03:12:06Z` N-SILVER known-host keyboard baseline wrapper:
  added
  `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh`.
  Dry-run selected analyzer `2a3a4adf30c460de`, saw N-SILVER ADB `device`,
  compiled the Mac HID/event/all-keyboard/LED monitor stack, and did not start
  capture. This prepares the same-analyzer known-host baseline needed before
  interpreting future phone-host HID key reports as strong D6 input evidence.
  See
  `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md`.
- `2026-05-11T02:50:00Z` P-GREEN Cynthion run-card:
  added `docs/d6-fleet/p-green-cynthion-run-card.md` with the two current
  P-GREEN Cynthion topologies, exact cable states, wrapper commands, expected
  useful results, and stop conditions.
- `2026-05-11T02:47:15Z` P-GREEN wrapper hardening D6 audit:
  a fresh manifest-backed audit after the Cynthion wrapper hardening still
  reports `FAIL_D6_INCOMPLETE`, `pass_count=5`, `gap_count=26`, and
  `audit_rc=3`. No D6 gate closed from the host tooling. Evidence:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260511T024715Z-cynthion-wrapper-hardening-still-incomplete-manifest-audit.txt`.
- `2026-05-11T02:52:00Z` N-SILVER stock Android attach wrapper:
  added and verified
  `scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh`
  for an attended stock Android phone-host keyboard attach. The run card is
  `docs/d6-fleet/n-silver-cynthion-run-card.md`. The operator confirmed the
  current pre-capture wiring as
  `CONTROL -> build-machine`, `TARGET C -> build-machine`, `TARGET A -> N-SILVER`;
  the wrapper readiness check passed with N-SILVER ADB visible and analyzer
  `2a3a4adf30c460de` in protocol `1`. A final build-machine checker confirmed
  Silver ADB `device`, low-level USB serial `00339362A000940`, guarded Cynthion
  dry-runs, no N-SILVER watcher processes, and `FAIL_D6_INCOMPLETE`. No capture
  was run and no cables were moved. This can prove attach/enumeration milestones
  when executed, but
  same-analyzer known-host keyboard baseline evidence is still needed before
  treating later HID report interpretation as strong D6 input proof. See
  `docs/d6-fleet/n-silver-cynthion-run-card.md`,
  `docs/d6-fleet/runs/20260511T024229Z-n-silver-user-confirmed-precapture-check.md`
  and
  `docs/d6-fleet/runs/20260511T024036Z-n-silver-stock-android-attach-wrapper.md`.
- `2026-05-11T02:41:01Z` P-GREEN Cynthion ADB inline wrapper:
  added `scripts/run-p-green-cynthion-adb-inline-attended.sh` for the optional
  N-SILVER-style diagnostic topology. Readiness passed with P-GREEN direct ADB
  on `usb:4-2` and selected analyzer `293784df30c460de`; dry-run selected that
  analyzer, confirmed `supported_speeds=auto,low,full,high`, and did not start
  capture. This can test Android device-mode ADB through Cynthion, not D6
  keyboard-host input. See
  `docs/d6-fleet/runs/20260511T024101Z-p-green-cynthion-adb-inline-wrapper.md`.
- `2026-05-11T02:33:03Z` P-GREEN stock Android attach wrapper:
  added `scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh`
  for the next phone-side stock Android Cynthion attempt. The wrapper readiness
  check passed with P-GREEN ADB on build-machine and the selected P-GREEN
  Cynthion analyzer `293784df30c460de`; dry-run selected the analyzer,
  confirmed `supported_speeds=auto,low,full,high`, and did not start capture.
  The wrapper defaults to `--speed full`, matching the passed Mac/Dell baseline
  instead of the earlier stock Android `auto`/high-speed zero-packet setting.
  This is tooling only, not D6 evidence. See
  `docs/d6-fleet/runs/20260511T023230Z-p-green-stock-android-attach-wrapper.md`.
- `2026-05-11T02:30:14Z` N-SILVER Cynthion protocol-1 restore:
  the N-SILVER analyzer was restored by hardware serial after Cynthion
  inspection put both Cynthions into Apollo mode. N-SILVER returned to ADB,
  both Cynthions list analyzer protocol `1`, selected capture/AUX dry-runs are
  guarded, and a power-preserving capture during serial-pinned
  `adb -s 00339362A000940 get-state` recorded live bus tokens. This does not
  prove HID or D6. See
  `docs/d6-fleet/runs/20260511T023014Z-n-silver-cynthion-protocol1-restore.md`.
- `2026-05-11T02:16:55Z` N-SILVER Cynthion ADB recovery: corrected
  wiring is `CONTROL -> build-machine`, `TARGET C -> build-machine`, and
  `TARGET A -> N-SILVER`. Silver is now ADB `device` on serial
  `00339362A000940`; passive inventory confirmed FroggerPro/A069P, slot `_a`,
  orange verified boot, stock fingerprint, and `sys.boot_completed=1`. The
  watcher stopped intentionally on `STATUS_CHANGED`, so there is no active
  N-SILVER watcher now. See
  `docs/d6-fleet/runs/20260511T021655Z-n-silver-cynthion-adb-recovery-passive-inventory.md`.
- `2026-05-10T23:02:12Z` N-SILVER watcher timeout restart: the first
  low-level-aware watcher reached `96/96` still transport-absent, but its old
  in-memory summary schema prevented the continuation supervisor from
  restarting it. The terminal handler artifact was
  `NO_PASSIVE_INVENTORY_FOR_STATUS`, with no passive inventory directory.
  Current scripts were restaged to build-machine; replacement watcher PID
  `3743033` is active. The continuation fallback now records the watched run
  directory and can infer legacy missing `final_result` baseline timeouts from
  the completed progress file; a synthetic dry-run reported
  `DRY_RUN_WOULD_LAUNCH_CONTINUATION`. Hardened supervisor PID `3747836` is
  active. The read-only summarizer now reports `watch_coverage` and
  `remaining_iterations`; validation at `2026-05-11T00:24:14Z` still reports
  Silver absent from ADB, fastboot, and relevant low-level USB identities. See
  `docs/d6-fleet/runs/20260510T223654Z-n-silver-watch-timeout-restart.md`.
- `2026-05-11T02:09:00Z` P-GREEN known-host Cynthion keyboard baseline pass:
  the unlocked Mac/Dell capture returned `KEY_REPORT_BASELINE_PASS` and
  `ready_for_phone_cynthion_baseline=yes`. Dell-specific raw HID, parsed Dell
  HID values, all-keyboards HID, session key events, and Cynthion endpoint-1
  pcap all observed real `a/s/d/f` key evidence. This closes the laptop-host
  baseline blocker, but the D6 audit still reports `FAIL_D6_INCOMPLETE` with
  `gap_count=26`. See
  `docs/d6-fleet/runs/20260511T020718Z-p-green-dell-physical-asdf-enhanced-correlation-pass.md`.
- `2026-05-11T02:24:00Z` P-GREEN stock Android phone-side Cynthion attach:
  the first three phone-side stock attach attempts through the proven analyzer
  path recorded zero packets: initial attach, USB-C re-seat/orientation, and
  analyzer `--power preserve`. The next attended physical work should vary only
  one remaining below-enumeration factor at a time: cable/adapter into Cynthion
  TARGET C, attach timing, or a known OTG hub/adapter that stock Android already
  accepts. P-GREEN was restored to build-machine ADB after each attempt. See
  `docs/d6-fleet/runs/20260511T021328Z-p-green-stock-android-phone-side-dell-keyboard-attach.md`.
- `2026-05-11T00:13:18Z` P-GREEN all-keyboards monitor integration:
  the P-GREEN wrapper now records all macOS keyboard raw HID reports in
  addition to Dell-specific raw/value reports, session events, and Cynthion
  pcaps. The classifier can now identify
  `OTHER_KEYBOARD_INPUT_NO_DELL_OR_PCAP`. Idle smoke saw Apple Internal
  Keyboard / Trackpad plus Dell KB216, with only Dell producing idle zero
  reports. A 5s integrated idle smoke passed with the all-keyboards log parsed
  into the classifier, endpoint-1 idle polling present, and LED output traffic
  present. Fresh manifest-backed D6 audit still reports `FAIL_D6_INCOMPLETE`
  with `gap_count=26`. See
  `docs/d6-fleet/runs/20260511T001318Z-p-green-all-keyboards-monitor-integration.md`.
- `2026-05-10T22:49:00Z` P-GREEN locked-override correlation repeat:
  hardware preflight passed with `--allow-locked` after the operator reported
  visible Dell input but private macOS lock fields still reported locked. The
  wrapper now records console user, frontmost app, and
  `mac_lock_signal_conflict`; the run classified as
  `LOCKED_MAC_NO_KEYPRESS_OBSERVED` with no session keydowns, Dell HID changes,
  raw HID nonzero reports, or nonzero endpoint-1 input payloads. The D6 audit
  remains `FAIL_D6_INCOMPLETE` with `gap_count=26`. See
  `docs/d6-fleet/runs/20260510T224312Z-p-green-dell-physical-asdf-enhanced-correlation.md`.
- `2026-05-10T21:55:12Z` P-GREEN lock-state hardening: this Mac reports
  `mac_console_locked=Yes`, `mac_session_screen_locked=Yes`, and lock epoch
  `1778445317` (2026-05-10T20:35:17Z), before the 20:41Z attended capture.
  The launcher now records this state and blocks `--execute` while locked
  unless `--allow-locked` is supplied. Next physical action is an unlocked,
  focused text-field rerun after `--check-ready` reports
  `p_green_attended_correlation_ready=yes`. The manifest-backed D6 audit after
  this hardening remains `FAIL_D6_INCOMPLETE` with `gap_count=26`. See
  `docs/d6-fleet/runs/20260510T204133Z-p-green-dell-physical-asdf-enhanced-correlation.md`.
- `2026-05-10T20:45:27Z` P-GREEN enhanced attended physical-key
  correlation: the wrapper completed and kept endpoint-1 polling active, but
  classification stayed `NO_KEYPRESS_OBSERVED_IDLE_POLLING` with zero session
  keydowns, zero parsed Dell HID value changes, zero raw Dell HID nonzero
  reports, and zero endpoint-1 nonzero IN payloads. Follow-up D6 audit remains
  `FAIL_D6_INCOMPLETE` with 26 gaps. See
  `docs/d6-fleet/runs/20260510T204133Z-p-green-dell-physical-asdf-enhanced-correlation.md`.
- `2026-05-10T20:27:37Z` N-SILVER summarizer poll: watcher PID
  `3675260` remained the only active N-SILVER poller
  (`watcher_count=1`), continuation supervisor count was `1`, no passive
  trigger files existed, iteration was `84/96`, Silver stayed absent from ADB,
  fastboot, and relevant low-level USB identities, and the D6 audit still
  reported `FAIL_D6_INCOMPLETE`. No Silver phone commands were run. See
  `docs/d6-fleet/runs/20260510T202737Z-n-silver-summarizer-poll.md`.

## Ideas To Revisit

- The N-PINK `volatile-sgm-003`, `sgm-modefix-004`, and
  `usbclosure-displayfallback-xr24-trace-brightness-010` attempts are closed
  negative for the visible D6 shell/input gate. `010` passed host review and
  restored stock Android, but final intake is `NO_EXPOSE_TEXT_VISIBLE` after
  the operator reported no `EXPOSE D6 SHELL`. Do not spend operator time on
  another unchanged Pink run; prepare a display-regression note or successor.
- Treat P-GREEN admission, official restore proof, post-restore recaptures,
  qualification smoke, the May 6 stock post-restore capture, and the
  2026-05-10 direct passive reacquire as closed. The current Green blocker is
  the Cynthion key-report baseline: the corrected Mac/Dell analyzer topology
  produces low-speed polling, macOS reports the Dell as a boot keyboard, and
  the operator confirms the Dell keyboard can type into the Mac. The analyzer
  captures explicit nonzero HID LED output reports from macOS to the Dell, but
  raw pcap summaries still show only CRC-valid idle 8-byte interrupt-IN
  reports for key input. A later coordinated host HID monitor plus Cynthion pcap
  attempt also saw no nonzero Dell reports, and a local-only raw-report monitor
  also printed only zeros. The enhanced wrapper now has a CGEvent key monitor
  and `--keep-awake-led`; the idle smoke kept the pcap active for the full
  window while injecting deliberate LED output traffic. The 20:41Z attended
  enhanced run also completed the full window and classified as
  `NO_KEYPRESS_OBSERVED_IDLE_POLLING`, but a later lock-state check showed this
  Mac had been locked since 20:35:17Z. Rerun after unlock/focus before
  classifying this as a device-to-host analyzer/decode contradiction.
  Facedancer is
  not a substitute yet: no newer PyPI package is available, Cynthion 0.2.4
  Rev1D4 gateware fails to configure, and 0.2.2 Rev1D4 gateware configures but
  Mac-host enumeration stops before `SET_CONFIGURATION` despite an internally
  consistent boot-keyboard descriptor. A phone capture is not meaningful until
  one baseline path is fixed.
- Keep P-MUSTANG as the controlled Pixel evidence lane and move risky
  persistent `init_boot` or role/VBUS/xHCI experiments to P-GREEN after its
  restore proof.
- Use the staged P-GREEN D6 metadata-rootfs shell wrapper only after Green
  proves keyboard input through a non-closed Pixel USB path and the
  destructive-write sign-off gates are recorded.
- Treat the 2026-05-04 powered-hub `volatile-sgm-003` run as recovery-positive
  but D6-negative: Windows review passed, but the operator saw `EXPOSE D3 DRM`
  then black and no `EXPOSE D6 SHELL` or keyboard input. Do not rerun Pink for
  D6 until a different checkpoint or retained-evidence candidate exists.
- Treat N-CLEAR AIQE run `152` as a timing/readiness clue: durable readback
  worked, but the payload died while `/dev/dri/card0` was still absent, so it
  is not a display-write input.
- Treat N-CLEAR AIQE run `153` as proof that the long control window and
  durable readback work; its DRM report failed because the build shape lacked
  the corrected RM69260 module closure.
- Treat N-CLEAR AIQE run `154` plus the report analysis as a live-negative
  result for an AIQE-named property on Clear: the report has many DSPP surfaces,
  but no `SDE_DSPP_AIQE_AI_SCALER_V1`, so future phone work needs a different
  source-backed side effect or an explicit boot-chain selector change.
- Treat N-CLEAR run `155` as a real repaint/frame-accounting improvement, not
  a display proof: atomic repaint reached `ok=160 failed=0` and frame count `2`,
  Clear recovered to stock Android, but no built-in text or sustained
  `num_bl_frames` was proven.
- Treat N-CLEAR run `156` as negative for the corrected `sv_bl_scale=65535`
  branch: ACM enumerated, but the serial read was empty, the first `status`
  write failed, the probe returned to fastboot, and serial-pinned reboot
  recovered stock Android. Do not spend operator time on Clear until a different
  display candidate is named.
- Treat N-CLEAR run `157` as negative for stock `SetDimmingEnable(1)` /
  `dimming_dyn_ctrl=1`: the atomic write and foreground latch succeeded, Clear
  recovered to stock Android, and the lower display signals stayed dark
  (`num_bl_frames=0`, userspace `VSYNC=0`, command-DMA frame fields `0000`,
  `actual_brightness=0`). Do not spend operator time on a duplicate Clear or
  Silver dimming-enable run. Follow-up source review confirmed `dimming_min_bl`
  is a separate live stock API/property, but no concrete stock caller/value was
  found, so do not spend operator time on `dimming_min_bl` value guesses unless
  the board explicitly authorizes a non-stock experiment.
- Treat the Clear `metadata` target as approved as of
  2026-05-04T04:26:07Z. This removes the target sign-off blocker only; any
  actual destructive rootfs write still needs a fresh capsule, current board
  claims, and recovery readiness.
- Treat P-LAVENDER `stallion` stock Android, official restore, post-restore
  recapture, qualification smoke, rootfs bundle, Exynos inventory, reviewed
  D1/D4 handoff artifacts, and D6 manifest facts as real for serial/product
  routing. The first Exynos D1/D4 handoff wrote stage0 markers but timed out
  before Android boot-completed and left `card0`/panel absent; stock Android
  was restored. The refined `handoff-002` run lost USB before ADB evidence and
  needed manual bootloader recovery, then stock `init_boot_b` restore returned
  stock Android. `handoff-003` is reviewed as an evidence-retaining
  discriminator with the broad `handoff-001` module closure and supplier-bind
  disabled, but still block metadata/rootfs writes and powered-hub D6 attempts
  until a reversible phone run proves something useful; the D6 audit remains
  `FAIL_D6_INCOMPLETE` with 25 gaps.
