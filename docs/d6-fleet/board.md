# D6 Fleet Board

> **SUSPENDED 2026-07-21** (LLP 0138 acceptance, checklist item 9 —
> control-plane conversion). The pre-reset "Proposed Phone Runs" queue below
> is suspended; no run listed here is authorized. Pre-existing write-capable
> artifacts — including N-CLEAR ladder `014` — are frozen pending the
> Workstream B safety gate, and the first reset-window N-CLEAR run requires a
> fresh read-only admission record plus an LLP 0138 experiment packet (see
> `docs/d6-fleet/n-clear-errno13-root-cause-and-014-packet.md`). During the
> reset, routing authority is LLP 0138 and live program state is
> `docs/current-state.md`; this board is historical until replaced by the
> structured experiment manifest.

Updated: 2026-05-11T09:11:53Z
Operator status: p-green-diagnostic-a-ready-for-topology-confirmation/n-silver-known-host-low-speed-idle-polling-repeat-needed

## Resource Claims

| Resource | Holder | Lane | Since | Expires | Operation | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| operator | none | - | - | - | - | - |
| this-mac-usb | none | - | - | - | - | - |
| build-machine-adb-server | none | - | - | - | - | - |
| build-machine-fastboot | none | - | - | - | - | - |
| build-machine-usb-silver | none | - | - | - | - | - |
| build-machine-usb-p-mustang | none | - | - | - | - | - |
| build-machine-usb-p-green | none | - | - | - | - | - |
| build-machine-usb-p-lavender | none | - | - | - | - | - |
| windows-bench-usb | none | - | - | - | - | - |
| powered-hub-keyboard | none | - | - | - | - | - |
| sacrificial-installed-boot | none | - | - | - | - | - |
| metadata-destructive-write | none | - | - | - | - | - |
| nothing-destructive-write | none | - | - | - | - | - |
| pixel-destructive-write | none | - | - | - | - | - |

## Lane Status

| Lane | Agent | Risk role | State | Last evidence | Next unattended | Next attended | Blocker |
| --- | --- | --- | --- | --- | --- | --- | --- |
| N-CLEAR | Codex N-CLEAR | integration | brightness-shell-014-built/no-active-phone-run/stock-verified | `docs/d6-fleet/runs/20260504T104950Z-n-clear-sgm-metadata-rootfs-brightness-shell-014.md` / boot SHA `781c7054b2fc9bef6e79ee420827cc9814417f64fcb98492db579d3939ab49b8` / payload tool SHA `631b3fa4c7df32f2d66992480b2073a7229bc370345a198f17270d1b59b8bb60` / prior `011` keyboard+`MARK CLEARD6` proof / prior `013` corrected XR24 display negative with post bundle `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T104157Z-d6-clear-xr24-fix-013-post-readback` | review/stage `014` only; no Clear phone commands while the operator is asleep | after operator returns, reacquire fresh `operator`, `this-mac-usb`, `powered-hub-keyboard`, `metadata-destructive-write`, and `nothing-destructive-write` claims, then run `014` and type `STATUS`/`MARK CLEARD6`/`READMARK`/`DONE` | User is asleep/unavailable, so attended hub movement and keyboard typing are blocked. `011` proved the D6 keyboard path and marker command; `013` proved XR24 alone is not enough (`setplane_commit errno=13`) and operator later reported it never passed the Nothing logo. `014` reuses the primer's `brightness=16383` atomic target request in the D6 shell wrapper and is built but not run. |
| N-SILVER | Codex N-SILVER lane | controlled-evidence | transport-recovered/adb-visible/passive-inventory-captured/corrected-cynthion-adb-topology/cynthion-protocol1-restored/live-bus-capture/current-pass-through-confirmed/known-host-wrapper-ready/topology-fields-ready/stock-android-phone-host-wrapper-ready/d6-audit-29-gaps/paused-awaiting-reconfiguration/no-current-phone-run | `docs/d6-fleet/runs/20260511T081837Z-n-silver-paused-d6-audit-refresh.md` / `docs/d6-fleet/runs/20260511T081301Z-n-silver-paused-awaiting-reconfiguration.md` / `docs/d6-fleet/runs/20260511T042123Z-n-silver-pass-through-status-after-user-report.md` / `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md` / `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh` / `docs/d6-fleet/n-silver-cynthion-run-card.md` / `docs/d6-fleet/runs/20260511T024229Z-n-silver-user-confirmed-precapture-check.md` / `docs/d6-fleet/runs/20260511T024036Z-n-silver-stock-android-attach-wrapper.md` / `scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh` / `docs/d6-fleet/runs/20260511T023014Z-n-silver-cynthion-protocol1-restore.md` / `docs/d6-fleet/runs/20260511T021655Z-n-silver-cynthion-adb-recovery-passive-inventory.md` / `docs/d6-fleet/runs/20260510T223654Z-n-silver-watch-timeout-restart.md` / `docs/d6-fleet/runs/20260510T193657Z-n-silver-watch-continuation-guard.md` / `docs/d6-fleet/runs/20260510T132940Z-n-silver-lowlevel-aware-watcher.md` / `docs/d6-fleet/runs/20260510T131918Z-n-silver-passive-transport-window.md` / `docs/d6-fleet/runs/20260510T123248Z-n-silver-passive-inventory-wrapper.md` / `docs/d6-fleet/runs/20260510T122546Z-n-silver-d6-audit-surface.md` / `scripts/continue-n-silver-passive-trigger-watch.sh` / `scripts/start-n-silver-passive-trigger-watch.sh` / `scripts/handle-n-silver-status-change-passive-inventory.sh` / `scripts/capture-n-silver-passive-inventory.sh` / `scripts/audit-n-silver-d6-completion.sh` / `scripts/watch-n-silver-cynthion-status.sh` / `scripts/check-n-silver-cynthion-status.sh` / `scripts/cynthion-analyzer-headless-capture.py` / prior passive inventory `docs/d6-fleet/runs/20260504T093331Z-n-silver-passive-inventory.md` | Hardware is paused while the operator reconfigures from the restored pass-through topology to the known-host baseline. Passive inventory proves Silver is ADB `device`, FroggerPro/A069P, slot `_a`, orange verified boot, and boot-completed stock Android. The selected N-SILVER analyzer has been restored to protocol `1`; selected capture/AUX dry-runs are guarded, a power-preserving capture during serial-pinned `adb get-state` recorded live bus tokens, the stock Android phone-host wrapper passed readiness, the same-analyzer known-host wrapper now prints machine-readable topology fields, and the latest read-only build-machine check confirms current pass-through transport plus no active watcher. | after the operator reports the known-host topology is set, run only the safe readiness check first: `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --check-ready --label n-silver-known-host-pre-execute-ready`; if it passes, then execute only with `--confirm-topology n-silver-known-host-topology-ready`; afterward restore pass-through and run the stock Android phone-host wrapper if still selected | Transport is stable and topology-field tooling is ready, but hardware is paused awaiting the known-host topology: N-SILVER direct on build-machine ADB, this Mac on TARGET C, known keyboard on TARGET A, and a focused visible Mac text field. Fresh manifest-level audit remains `FAIL_D6_INCOMPLETE` with `pass_count=0`, `gap_count=29`, no claimed-run manifest, and no rootfs bundle. |
| N-PINK | Codex N-PINK | sacrificial | static-012-staged/host-ready/visual-gated/stock-restored | `docs/d6-fleet/runs/20260504T201252Z-n-pink-static-d6-display-discriminator-012-build-stage.md` / `docs/d6-fleet/runs/20260504T201252Z-n-pink-static-d6-display-discriminator-012-run-capsule.md` / `docs/d6-fleet/runs/20260504T202626Z-n-pink-static-012-status-checker-refresh.md` / boot SHA `415983f222fb5c4da75a3266f914d336d2203bfdd2a2060be8ce6c5a9224e5b8` / Windows staged hash matched / `local_poller_count=0`, `windows_poller_count=0` / prior `010` final intake `NO_EXPOSE_TEXT_VISIBLE` | host-only readiness only; no unattended Pink phone work | when operator is available and board/locks agree, run `n-pink-static-d6-display-discriminator-012` with Pink kept on the Windows cable, no powered-hub claim, no typing; required claims are `operator`, `windows-bench-usb`, and `sacrificial-installed-boot` | Static `012` is ready to test visible `EXPOSE D6 SHELL` / `PINK DISPLAY`, but no D6 shell text is proven on Pink yet. Pink phone work still requires fresh operator and filesystem lock alignment |
| P-MUSTANG | Codex P-MUSTANG | controlled-evidence | blocked/operator-unavailable/018-ready/neutral-boot-policy-gated/source-ref-lock-guarded/source-ref-blocker-surfaced/current-source-preflight/live-claim-preflight/launcher-source-ref-surfaced/supplier-reviewer-gated/preflight-17-gaps/d6-audit-25-gaps | `docs/d6-fleet/runs/20260504T155841Z-p-mustang-launcher-source-ref-preflight.md` / `docs/d6-fleet/runs/20260504T155438Z-p-mustang-status-live-claims.md` / `docs/d6-fleet/runs/20260504T154839Z-p-mustang-status-source-ref-current-head.md` / `docs/d6-fleet/runs/20260504T154128Z-p-mustang-blocker-source-ref-surface.md` / `docs/d6-fleet/runs/20260504T153246Z-p-mustang-018-lock-source-ref-guard.md` / dry-run `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T154417Z/summary.txt` / `status_source_ref=current_checkout_head` / `lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY` / `result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE` / `gate_gap_count=0` / `attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING` / `attended_preflight_gap_count=17` / `probe_boot_policy=neutral_common_gki_no_force_usb_comm` / `probe_boot_policy_status=pass` / `audit_result=FAIL_D6_INCOMPLETE` / `gap_count=25` | keep Porcelain stock; no P-MUSTANG phone commands, ADB/fastboot probes, cable-dependent checks, or `say` while the operator is asleep; source/static review, dry-run gates, evidence comparison, reviewer hygiene, and board/lane synchronization only; default watchers use this operator-unavailable 018-ready state as baseline without `--check-device`, surface required 018 live board/lock lanes, claim-plan command, attended execute command, attended-preflight status, neutral boot-policy status, current checkout source ref, selected-summary source ref, lock source-ref status, source-ref blockers, blocker summary artifacts, manifest-backed D6 audit fields, and future `mustang_018_review_packet_*` fields in status/watch summaries and status-change environments; the Mac attended launcher also copies preflight source-ref fields before blocking or proceeding; after successful 018 execute, the launcher writes the remote review/classifier packet before any successor is proposed | after the operator returns, use `scripts/print-p-mustang-018-claim-plan.sh` to print the exact claim rows/lock owners; once P-MUSTANG has fresh board/filesystem claims for `operator`, `powered-hub-keyboard`, `build-machine-adb-server`, `build-machine-fastboot`, `build-machine-usb-p-mustang`, and `pixel-destructive-write`, keep the printed lock `source_ref` values, confirm `mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE`, then run `scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute` | Operator unavailable blocks the attended hub move, screen observation, and possible manual recovery. The current preflight records live P-MUSTANG board claims and build-machine locks; once locks exist, stale or missing `source_ref` values will block before any phone path and show up in blocker summaries. Technically, 017 and Green MAX77759 both produced host/root-hub evidence without downstream/HID/input/`usb_comm=true`; 018 can discriminate supplier/deferred-probe/device-link/DP-altmode causes but is not unattended-safe. |
| P-GREEN | Codex P-GREEN | sacrificial-after-admission | direct-adb-reacquired/cynthion-headless-capture-works/mac-dell-known-host-key-report-baseline-pass/transition-guarded/execute-confirm-guarded/operator-text-guarded/handoff-packets-ready/handoff-status-summarizer-ready/diagnostic-a-transition-missed-repeat/stock-restored/d6-audit-25-gaps | `docs/d6-fleet/runs/20260511T083024Z-p-green-diagnostic-a-transition-missed-repeat.md` / `docs/d6-fleet/runs/20260511T081854Z-p-green-diagnostic-a-operator-text-fix.md` / `docs/d6-fleet/runs/20260511T081130Z-p-green-d6-audit-and-handoff-refresh.md` / `docs/d6-fleet/runs/20260511T074645Z-p-green-live-handoff-refresh.md` / `docs/d6-fleet/runs/20260511T073929Z-p-green-handoff-status-summarizer.md` / `docs/d6-fleet/runs/20260511T073159Z-p-green-topology-state-fields.md` / `docs/d6-fleet/runs/20260511T071309Z-p-green-waiting-diagnostic-a-readiness-recheck.md` / `docs/d6-fleet/runs/20260511T050831Z-p-green-post-guard-d6-audit.md` / `docs/d6-fleet/runs/20260511T050044Z-p-green-execute-confirm-guard.md` / `docs/d6-fleet/runs/20260511T045541Z-p-green-live-handoff-refresh.md` / `docs/d6-fleet/runs/20260511T045121Z-p-green-diagnostic-specific-handoff-status.md` / `docs/d6-fleet/runs/20260511T044644Z-p-green-objective-audit-and-handoff-refresh.md` / `docs/d6-fleet/runs/20260511T044204Z-p-green-handoff-move-restore-fields.md` / `docs/d6-fleet/runs/20260511T043943Z-p-green-phone-host-start-signal-order.md` / `docs/d6-fleet/runs/20260511T043657Z-p-green-handoff-prestart-topology.md` / `docs/d6-fleet/runs/20260511T043245Z-p-green-selected-diagnostic-readiness-fields.md` / `docs/d6-fleet/runs/20260511T042931Z-p-green-readiness-pre-diagnostic-a.md` / `docs/d6-fleet/runs/20260511T042430Z-p-green-cynthion-operator-handoff-packets.md` / `docs/d6-fleet/runs/20260511T020718Z-p-green-dell-physical-asdf-enhanced-correlation-pass.md` / `docs/d6-fleet/p-green-cynthion-run-card.md` / `scripts/check-p-green-cynthion-readiness.sh` / `scripts/print-p-green-cynthion-operator-handoff.sh` / `scripts/summarize-p-green-cynthion-handoff-status.sh` / `scripts/run-p-green-cynthion-adb-inline-attended.sh` / `scripts/test-p-green-diagnostic-a-operator-text.sh` / `scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh` / `scripts/test-p-green-cynthion-wrapper-guards.sh` / `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T083208Z.txt` / `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T082532Z-diagnostic-A/operator-handoff.md` / `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T082540Z-diagnostic-B/operator-handoff.md` / `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260511T080120Z-current-cynthion-handoff-still-incomplete-pgreen-objective-audit.txt` | keep Green stock and serial-pinned on build-machine ADB; no phone image, custom boot, rootfs write, or cable move until an attended Cynthion wrapper is explicitly started | before repeating Diagnostic A, positively identify the physical P-GREEN data cable that Linux reports as `usb:4-2`; then confirm `CONTROL -> build-machine`, `TARGET C -> build-machine`, `TARGET A -> empty`, P-GREEN direct ADB, run `scripts/run-p-green-cynthion-adb-inline-attended.sh --execute --confirm-topology p-green-diagnostic-a-topology-ready --countdown 20 --changed-variable "Diagnostic A: pre-capture TARGET A empty; move P-GREEN to TARGET A after capture_window=START"`, and move that exact cable to TARGET A after `capture_window=START`; restore to direct build-machine USB/ADB after `capture_window=END`; otherwise run Diagnostic B only with Dell on TARGET A, TARGET C empty, and `--confirm-topology p-green-diagnostic-b-topology-ready` | Software preflight is ready for Diagnostic A and B, but the latest guarded Diagnostic A repeat still did not observe P-GREEN leaving direct `usb:4-2`; this is a missed/wrong-cable physical transition, not inline-path failure evidence. The direct P-GREEN cable identity is known (`usb:4-2`, `Google Pixel 10 Pro XL`, serial `63180DLCQ000AN`), and the P-GREEN Cynthion analyzer `293784df30c460de` is visible. Diagnostic A can prove Android device-mode ADB through Cynthion but is not D6 keyboard proof; Diagnostic B is the D6-relevant stock Android phone-host keyboard path. Latest audit remains `FAIL_D6_INCOMPLETE`, `pass_count=6`, `gap_count=25`. |
| P-LAVENDER | Codex P-LAVENDER | hardware-diversity-after-admission | stock-restored/handoff-007-host-reviewed/run-capsule-ready/d6-audit-25-gaps/no-current-claims | `docs/d6-fleet/runs/20260504T200242Z-p-lavender-exynos-d1d4-handoff-007-run-capsule.md` / H007 `init_boot` SHA `a8c2b71051d267723d46d63b4c368e62140fb45d45997a739936990056c91a3c` / prior H005 markers retained / stock restored with `boot_completed=1` slot `_b` | host-only unless fresh board/lock claims are recorded; no Lavender phone writes or boot cycles | run reviewed H007 reversible discriminator only with fresh `operator`, P-LAVENDER ADB/fastboot/USB, and pixel-destructive claims | H007 keeps H006's H005-plus-`i2c-exynos5.ko`/`i2c-acpm.ko` list and adds `modkeys` module-load status for the I2C/TCPC/USB/display chain; it targets H005's early missing `i2c-6`/TCPC/PHY chain without H004-style broadening and has not been run |

## Latest Lane Notes

- `2026-05-11T09:11:53Z` N-SILVER known-host low-speed idle polling:
  guarded low-speed execute produced artifacts under
  `/Users/ccheever/expose-build/cynthion/20260511T090835Z-n-silver-known-host-low-speed-keypress-baseline`
  and exited nonzero. Corrected classification is
  `NO_KEYPRESS_OBSERVED_IDLE_POLLING`: Cynthion saw endpoint-1 polling
  (`pcap_ep1_in_polls=30007`) but no key data, and macOS saw zero keyboard
  events during the 30-second window. The operator reported typing after the
  capture had already exited, so this is a timing miss or wrong input surface,
  not keyboard-path proof. Evidence:
  `docs/d6-fleet/runs/20260511T091153Z-n-silver-known-host-low-speed-idle-polling.md`.
- `2026-05-11T08:33:03Z` N-SILVER known-host full-speed invalid:
  first guarded execute produced local/remote artifacts under
  `/Users/ccheever/expose-build/cynthion/20260511T082858Z-n-silver-dell-known-host-keypress-baseline`
  and exited nonzero with `classification=OTHER_KEYBOARD_INPUT_NO_DELL_OR_PCAP`.
  macOS saw nonzero SteelSeries/internal keyboard reports, but Cynthion
  endpoint-1 keyboard reports were absent. The pcap showed Low Speed line
  state while the helper had used `--speed full`; added selectable
  `--capture-speed`, generalized endpoint-1 classification across USB
  addresses, and confirmed low-speed readiness passes. Evidence:
  `docs/d6-fleet/runs/20260511T083303Z-n-silver-known-host-full-speed-invalid.md`.
- `2026-05-11T08:32:30Z` P-GREEN Diagnostic A transition missed repeat:
  guarded Diagnostic A started capture and prompted the P-GREEN move after
  `capture_window=START`, but direct ADB polling still saw P-GREEN on
  `usb:4-2` throughout the full 60-second window. The run summary records
  `physical_transition_observed=no`, `inline_adb_seen=no`, `records=0`, and
  `diagnostic_result=NO_PHYSICAL_TRANSITION_OBSERVED`. P-GREEN restored to
  direct build-machine ADB afterward, and the selected analyzer
  `293784df30c460de` remained visible. Treat this as another missed or
  wrong-cable move, not a Cynthion inline-path failure. Evidence:
  `docs/d6-fleet/runs/20260511T083024Z-p-green-diagnostic-a-transition-missed-repeat.md`.
- `2026-05-11T08:25:54Z` N-SILVER known-host readiness pass:
  after the operator reported the requested topology was set, the first safe
  check found the selected N-SILVER Cynthion in Apollo Debugger mode. Restored
  analyzer mode on hardware serial `ZQOKKKKMGJJVCIBAEA3FSOQN74`, then reran
  `--check-ready`; it passed with Mac console unlocked, N-SILVER ADB `device`
  on `usb:5-1`, both Cynthions in analyzer mode, and
  `n_silver_known_host_keypress_baseline_ready=yes`. No capture has run yet;
  waiting for the operator to verify keyboard input in the focused text field
  and say `go`. Evidence:
  `docs/d6-fleet/runs/20260511T082554Z-n-silver-known-host-readiness-pass.md`.
- `2026-05-11T08:18:54Z` P-GREEN Diagnostic A operator text fix:
  fixed stale dry-run wording in the Diagnostic A wrapper so it no longer asks
  for P-GREEN on TARGET A before capture. The dry-run now states TARGET A is
  empty in the pre-capture topology and that P-GREEN moves to TARGET A only
  after `capture_window=START`. Added a static operator-text test; it and the
  wrapper guard regression passed. A corrected dry-run selected analyzer
  `293784df30c460de`, saw P-GREEN direct ADB on `usb:4-2`, and did not start
  capture. No stale process or lock remained. Evidence:
  `docs/d6-fleet/runs/20260511T081854Z-p-green-diagnostic-a-operator-text-fix.md`.
- `2026-05-11T08:18:37Z` N-SILVER paused D6 audit refresh:
  local completion audit ran while hardware remained paused. It reported
  `FAIL_D6_INCOMPLETE`, `pass_count=0`, and `gap_count=29` because there is
  no claimed-run manifest and no rootfs bundle for N-SILVER. No hardware
  readiness probe, capture, ADB, fastboot, Cynthion mode switch, reboot,
  flash, phone shell command, or cable-verification command was run. Evidence:
  `docs/d6-fleet/runs/20260511T081837Z-n-silver-paused-d6-audit-refresh.md`.
- `2026-05-11T08:15:22Z` P-GREEN waiting Diagnostic A process/lock check:
  local process scan showed no stale P-GREEN/Cynthion/Packetry helper beyond
  the transient check commands, and the local Cynthion lock scan printed no
  lock files. Compact Diagnostic A status still points at the 08:11 handoff
  packet with `preflight_ready=yes`, `preflight_scope=software_only`,
  `physical_topology_confirmed=no`, and D6 incomplete with 25 gaps. No
  capture, phone command, Cynthion mode switch, reboot, flash, rootfs write,
  or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T081522Z-p-green-waiting-diagnostic-a-process-lock-check.md`.
- `2026-05-11T08:13:01Z` N-SILVER paused awaiting reconfiguration:
  operator asked to pause and requested the exact physical reconfiguration
  steps. Hardware work is paused until the known-host topology is reported as
  set: N-SILVER direct to build-machine USB/ADB, Cynthion CONTROL on the
  build machine, this Mac on TARGET C, and the known USB keyboard on TARGET A.
  The latest handoff remains expected-negative with Mac lock `Yes/Yes`, D6
  incomplete with 25 gaps, and no active watcher or wrapper process. No
  capture, ADB, fastboot, Cynthion mode switch, reboot, flash, phone shell
  command, or cable-verification command was run. Evidence:
  `docs/d6-fleet/runs/20260511T081301Z-n-silver-paused-awaiting-reconfiguration.md`.
- `2026-05-11T08:11:30Z` P-GREEN D6 audit and handoff refresh:
  fresh host-side completion audit still reports `FAIL_D6_INCOMPLETE`,
  `pass_count=6`, and `gap_count=25`; missing gates remain on-phone
  kernel/PID1/display/keyboard/rootfs readback/persistence/recovery,
  non-operator reproduction, and evidence-control transition. Regenerated the
  current Diagnostic A/B handoff packets; both still report
  `preflight_scope=software_only` and `physical_topology_confirmed=no`. No
  capture, phone command, Cynthion mode switch, reboot, flash, rootfs write,
  or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T081130Z-p-green-d6-audit-and-handoff-refresh.md`.
- `2026-05-11T07:46:45Z` P-GREEN live handoff refresh:
  regenerated current Diagnostic A/B handoff packets from a fresh read-only
  readiness check. P-GREEN remains direct ADB `device` on `usb:4-2`, direct
  identity `Google Pixel 10 Pro XL` serial `63180DLCQ000AN`, Cynthion
  `293784df30c460de` is present in analyzer mode, no local lock is present,
  and D6 remains incomplete with 25 gaps. The refreshed packets still report
  `preflight_scope=software_only` and `physical_topology_confirmed=no`. No
  capture, phone command, Cynthion mode switch, reboot, flash, or cable move
  was run. Evidence:
  `docs/d6-fleet/runs/20260511T074645Z-p-green-live-handoff-refresh.md`.
- `2026-05-11T07:46:38Z` N-SILVER operator handoff refresh:
  regenerated the read-only known-host handoff after hardening the warning
  about pass-through versus capture topology. The latest packet is
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-handoffs/20260511T074638Z-known-host-baseline/operator-handoff.md`.
  It still reports `check_ready_rc=1`, Mac lock `Yes/Yes`, frontmost app
  `Messages`, allow-locked topology check rc `0`, and D6 incomplete with 25
  gaps. No capture, phone command, Cynthion mode switch, reboot, flash, or
  cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T074107Z-n-silver-operator-pass-through-restated.md`.
- `2026-05-11T07:41:07Z` N-SILVER operator pass-through restated:
  operator reported `CONTROL -> build-machine`, `TARGET A -> N-SILVER`, and
  `TARGET C -> build-machine`. This is the restored Android device-mode
  pass-through topology, not the D6-relevant known-host keyboard baseline. The
  read-only readiness-watch summary still points at the 06:38
  `BLOCKED_MAC_LOCKED` poll, the generated handoff still reports
  `check_ready_rc=1`, and no watcher or wrapper process is active. No capture,
  phone command, Cynthion mode switch, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T074107Z-n-silver-operator-pass-through-restated.md`.
- `2026-05-11T07:39:29Z` P-GREEN handoff status summarizer:
  added `scripts/summarize-p-green-cynthion-handoff-status.sh` and fixture
  test coverage. The helper is read-only and summarizes the latest generated
  Diagnostic A/B handoff packet without running ADB, fastboot, Cynthion
  capture, Packetry, bitstream switches, phone commands, or cable moves. Live
  A and B summaries are expected-negative: software preflight is ready, but
  `physical_topology_confirmed=no`, so next action remains operator topology
  confirmation. Evidence:
  `docs/d6-fleet/runs/20260511T073929Z-p-green-handoff-status-summarizer.md`.
- `2026-05-11T07:31:59Z` P-GREEN topology state fields:
  readiness and generated handoff packets now include
  `preflight_scope=software_only` and `physical_topology_confirmed=no` for
  both Diagnostic A and B. This makes the machine-readable handoff match the
  run-card warning that preflight readiness is not physical bench
  confirmation. `bash -n`, guard test, and `git diff --check` passed. No
  capture, phone command, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T073159Z-p-green-topology-state-fields.md`.
- `2026-05-11T06:39:44Z` N-SILVER readiness watch lock and detached attempt:
  added a duplicate guard to the no-capture known-host readiness watcher. A
  second active launch now exits as `already_running` with rc `4` before
  polling. A foreground one-poll run wrote
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-known-host-readiness-watch/20260511T063839Z/summary.txt`
  and stayed `BLOCKED_MAC_LOCKED`. Detached launches from this API execution
  environment were reaped before polling, stale locks were cleared, and no
  long-lived watcher is active. Evidence:
  `docs/d6-fleet/runs/20260511T063944Z-n-silver-readiness-watch-lock-and-detached-attempt.md`.
- `2026-05-11T07:13:09Z` P-GREEN waiting Diagnostic A readiness recheck:
  read-only readiness is unchanged: P-GREEN remains direct ADB `device` on
  `usb:4-2`, direct identity `Google Pixel 10 Pro XL` serial
  `63180DLCQ000AN`, fastboot absent, P-GREEN Cynthion `293784df30c460de`
  present, no local lock, both Diagnostic A/B preflights ready, and D6
  incomplete with 25 gaps. No capture, phone command, or cable move was run.
  The blocker remains operator confirmation of the Diagnostic A pre-capture
  topology. Evidence:
  `docs/d6-fleet/runs/20260511T071309Z-p-green-waiting-diagnostic-a-readiness-recheck.md`.
- `2026-05-11T06:27:44Z` P-GREEN guard test recheck:
  re-ran the local P-GREEN Cynthion wrapper guard test. It returned
  `PASS p-green-cynthion-wrapper-guards`, confirming both attended wrappers
  still reject `--execute` without the required topology token before hardware
  access. No capture, phone command, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T062744Z-p-green-guard-test-recheck.md`.
- `2026-05-11T06:21:34Z` P-GREEN Diagnostic A start guard documentation:
  clarified the P-GREEN run card so `diagnostic_a_preflight_ready=yes` is
  explicitly software readiness only, not physical topology confirmation. The
  `--confirm-topology p-green-diagnostic-a-topology-ready` token is valid only
  after CONTROL, TARGET C, TARGET A, and the P-GREEN direct cable state have
  actually been checked. No capture, phone command, or cable move was run.
  Evidence:
  `docs/d6-fleet/runs/20260511T062134Z-p-green-diagnostic-a-start-guard-doc.md`.
- `2026-05-11T06:10:13Z` P-GREEN waiting Diagnostic A readiness recheck:
  read-only readiness still reports P-GREEN direct ADB `device` on `usb:4-2`,
  direct identity `Google Pixel 10 Pro XL` serial `63180DLCQ000AN`, fastboot
  absent, P-GREEN Cynthion `293784df30c460de` present, no local Cynthion lock,
  both Diagnostic A/B preflights ready, and D6 incomplete with 25 gaps. No
  capture, phone command, or cable move was run. The blocker remains operator
  confirmation of the Diagnostic A pre-capture topology. Evidence:
  `docs/d6-fleet/runs/20260511T061013Z-p-green-waiting-diagnostic-a-readiness-recheck.md`.
- `2026-05-11T05:39:24Z` N-SILVER objective audit refresh:
  refreshed the prompt-to-artifact checklist after the readiness watcher and
  watch-status summarizer landed. Cynthion work remains preparatory:
  transport, analyzer restore, guarded known-host wrapper, current handoff,
  handoff status, readiness watch, and readiness-watch status are covered, but
  N-SILVER D6 remains incomplete. The current readiness watch and handoff
  status are both expected-negative on Mac lock, and the D6 audit remains
  `FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`. Evidence:
  `docs/d6-fleet/runs/20260511T053924Z-n-silver-objective-audit-refresh.md`.
- `2026-05-11T05:20:29Z` N-SILVER readiness-watch status summarizer:
  added `scripts/summarize-n-silver-known-host-readiness-watch.sh` and
  `scripts/test-n-silver-known-host-readiness-watch-status.sh`. The summarizer
  is read-only and reports the latest watch summary without running ADB,
  fastboot, Cynthion capture, Packetry, bitstream switches, or phone commands.
  Initial output pointed at the 05:15 watch run with
  `watch_status=BLOCKED_MAC_LOCKED`, `ready=no`, frontmost app `Messages`,
  `safe_mode=check_ready_only`, `execute_used=no`, and
  `topology_confirm_used=no`. Evidence:
  `docs/d6-fleet/runs/20260511T052029Z-n-silver-readiness-watch-status-summarizer.md`.
- `2026-05-11T05:19:44Z` P-GREEN handoff refresh after topology comparison:
  regenerated the current Diagnostic A/B handoff packets after recording the
  N-SILVER topology comparison. Live readiness still sees P-GREEN direct ADB
  on `usb:4-2`, P-GREEN Cynthion `293784df30c460de` present, no local lock,
  both diagnostic preflights ready, and D6 incomplete with 25 gaps. No
  capture, phone command, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T051944Z-p-green-handoff-refresh-after-topology-comparison.md`.
- `2026-05-11T05:16:27Z` P-GREEN / N-SILVER topology comparison:
  recorded why the N-SILVER-style setup has the build machine on both
  Cynthion CONTROL and TARGET C. It gives Linux host-side ADB/USB visibility
  for an Android device-mode pass-through test, while the D6-relevant
  P-GREEN path is the inverse phone-host keyboard topology. Recommendation is
  unchanged: run P-GREEN Diagnostic A first only to isolate device-mode
  Cynthion pass-through, then treat Diagnostic B as the D6-relevant keyboard
  path. No capture, phone command, or cable move was run. Evidence:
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
  capture or phone action. Evidence:
  `docs/d6-fleet/runs/20260511T051520Z-n-silver-readiness-watch-helper.md`.
- `2026-05-11T05:11:17Z` N-SILVER operator handoff refresh:
  regenerated the same-analyzer known-host keyboard-baseline handoff. Normal
  readiness still blocks at Mac lock/focus, but the check-only `--allow-locked`
  topology validation sees both analyzers, N-SILVER ADB `device` on `usb:7-1`,
  and `n_silver_known_host_keypress_baseline_ready=yes` with
  `software_preflight_only` scope. The compact handoff status now points at
  `status_source_timestamp_utc=20260511T051117Z`; D6 remains
  `FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`. No capture, phone
  command, Cynthion mode switch, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T051117Z-n-silver-operator-handoff-refresh.md`.
- `2026-05-11T05:12:31Z` P-GREEN handoff refresh after audit:
  regenerated the guarded Diagnostic A/B handoff packets so their embedded
  readiness status points at the 05:08 P-GREEN D6 audit. Both packets still
  report software preflight ready, P-GREEN direct ADB on `usb:4-2`, Cynthion
  present, no local lock, and D6 incomplete with 25 gaps. No capture, phone
  command, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T051231Z-p-green-handoff-refresh-after-audit.md`.
- `2026-05-11T05:10:03Z` N-SILVER follow-up known-host readiness:
  a new live non-executing `--check-ready` still stopped at the Mac lock gate,
  before analyzer/ADB/capture/phone checks, with `mac_console_locked=Yes`,
  `mac_session_screen_locked=Yes`, frontmost app `Messages`, and
  `n_silver_known_host_keypress_baseline_ready=no`. No capture, phone command,
  Cynthion mode switch, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T051003Z-n-silver-followup-known-host-readiness.md`.
- `2026-05-11T05:08:31Z` P-GREEN post-guard D6 audit:
  refreshed the manifest-backed P-GREEN completion audit after adding the
  execute-confirm guard. Result remains `FAIL_D6_INCOMPLETE`, `pass_count=6`,
  `gap_count=25`; rootfs bundle review passes, but the on-phone D6 gates are
  still missing. No capture, phone command, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T050831Z-p-green-post-guard-d6-audit.md`.
- `2026-05-11T05:08:20Z` N-SILVER validation after transport note:
  after recording the 05:05 transport-still-stable result, local validation
  passed `git diff --check`, shell syntax checks, the N-SILVER handoff status
  fixture, and the known-host execute-confirm guard test. The compact handoff
  status remains expected-negative with `check_ready_rc=1`,
  `mac_console_locked=Yes`, frontmost app `Messages`, and
  `next_action=unlock_and_focus_mac_then_recheck_known_host_readiness`; the
  D6 audit remains `FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`.
  Evidence:
  `docs/d6-fleet/runs/20260511T050820Z-n-silver-validation-after-transport-note.md`.
- `2026-05-11T05:05:07Z` N-SILVER transport-still-stable recheck:
  a fresh read-only build-machine check still sees N-SILVER ADB `device` on
  `usb:7-1`, no fastboot rows, both Cynthions in analyzer mode, and no active
  N-SILVER watcher/run process. No capture, phone command, Cynthion mode
  switch, or cable move was run. This preserves the current pass-through
  baseline only; the D6-relevant blocker remains Mac unlock/focus plus the
  known-host physical topology. Evidence:
  `docs/d6-fleet/runs/20260511T050507Z-n-silver-transport-still-stable.md`.
- `2026-05-11T05:03:36Z` N-SILVER live known-host readiness recheck:
  a fresh normal `--check-ready` still stops at the local Mac lock gate before
  analyzer/ADB checks, with `mac_console_locked=Yes`,
  `mac_session_screen_locked=Yes`, frontmost app `Messages`, and
  `n_silver_known_host_keypress_baseline_ready=no`. No capture, phone command,
  Cynthion access, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T050336Z-n-silver-live-known-host-readiness-recheck.md`.
- `2026-05-11T05:01:36Z` N-SILVER objective audit refresh:
  refreshed the prompt-to-artifact checklist against the latest handoff
  tooling. Cynthion progress remains preparatory: transport, analyzer restore,
  guarded known-host wrapper, handoff packet, compact status, and operator
  instructions are covered, but N-SILVER D6 is still incomplete. Latest audit
  remains `FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`. No capture,
  phone command, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T050136Z-n-silver-objective-audit-refresh.md`.
- `2026-05-11T05:00:44Z` P-GREEN execute confirm guard:
  both P-GREEN attended Cynthion wrappers now require an explicit
  `--confirm-topology` token with `--execute`. The readiness checker and
  handoff packets include the guarded commands. The guard test passed and no
  capture, phone command, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T050044Z-p-green-execute-confirm-guard.md`.
- `2026-05-11T05:00:03Z` N-SILVER handoff status source:
  the compact N-SILVER handoff status now prints
  `status_source=latest_generated_handoff_summary`,
  `status_source_timestamp_utc`, and `status_live_probe=no`, making clear that
  it summarizes the latest generated handoff rather than live hardware state.
  The fixture test passed. No capture, phone command, or cable move was run.
  Evidence:
  `docs/d6-fleet/runs/20260511T050003Z-n-silver-handoff-status-source.md`.
- `2026-05-11T04:57:55Z` N-SILVER handoff next command:
  the compact N-SILVER handoff status now prints `next_command`. While the Mac
  remains locked, it points to the safe readiness recheck command instead of
  the guarded execute command. The fixture test passed. No capture, phone
  command, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T045755Z-n-silver-handoff-next-command.md`.
- `2026-05-11T04:55:41Z` P-GREEN live handoff refresh:
  read-only readiness and Diagnostic A/B handoff packets were regenerated
  after the N-SILVER topology comparison. P-GREEN remains direct ADB `device`
  on `usb:4-2`, analyzer `293784df30c460de` is present, both diagnostic
  preflights are ready, and the D6 audit remains `FAIL_D6_INCOMPLETE` with
  `gap_count=25`. No capture, phone command, or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T045541Z-p-green-live-handoff-refresh.md`.
- `2026-05-11T04:52:23Z` N-SILVER known-host execute confirm guard:
  the known-host wrapper now requires
  `--confirm-topology n-silver-known-host-topology-ready` with `--execute` and
  exits locally before hardware access if the token is missing. The refreshed
  handoff includes the guarded command, and compact status prints
  `execute_confirm_required=n-silver-known-host-topology-ready`. Guard and
  handoff tests passed. No capture, phone command, or cable move was run.
  Evidence:
  `docs/d6-fleet/runs/20260511T045223Z-n-silver-known-host-execute-confirm-guard.md`.
- `2026-05-11T04:51:21Z` P-GREEN diagnostic-specific handoff status:
  readiness now emits selected Diagnostic A/B lane statuses and next actions.
  The regenerated Diagnostic B packet reports
  `READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_B` and
  `operator_confirm_run_card_diagnostic_b_cable_state_then_execute_wrapper`
  instead of pointing back to Diagnostic A. No capture or phone command was
  run. Evidence:
  `docs/d6-fleet/runs/20260511T045121Z-p-green-diagnostic-specific-handoff-status.md`.
- `2026-05-11T04:48:13Z` N-SILVER handoff frontmost app signal:
  the N-SILVER handoff generator now writes `mac_frontmost_app` into the
  summary file, and the compact status command prints it. The refreshed
  handoff reports `mac_frontmost_app=Messages`, normal readiness still blocked
  by Mac lock, and D6 still incomplete with `pass_count=4`, `gap_count=25`.
  The summarizer fixture test passed. No capture, phone command, or cable move
  was run. Evidence:
  `docs/d6-fleet/runs/20260511T044813Z-n-silver-handoff-frontmost-app.md`.
- `2026-05-11T04:46:44Z` P-GREEN objective audit and handoff refresh:
  copied the reviewed P-GREEN rootfs bundle from build-machine into the local
  audit mirror, made the P-GREEN audit wrapper emit
  `d6_objective=p_green_single_device_d6`, protected P-MUSTANG behavior with
  `scripts/test-p-mustang-d6-completion-audit.sh`, and reran the manifest D6
  audit. Result remains `FAIL_D6_INCOMPLETE`, `pass_count=6`, `gap_count=25`:
  rootfs bundle review passes, but every on-phone D6 proof gate remains open.
  The Diagnostic A/B handoff packets were regenerated and now show
  `latest_d6_gap_count=25`. Evidence:
  `docs/d6-fleet/runs/20260511T044644Z-p-green-objective-audit-and-handoff-refresh.md`.
- `2026-05-11T04:45:08Z` N-SILVER known-host readiness recheck:
  the compact handoff summarizer still reports normal readiness blocked by Mac
  lock, `latest_d6_audit_result=FAIL_D6_INCOMPLETE`, `pass_count=4`, and
  `gap_count=25`. A direct known-host `--check-ready` recheck stopped before
  capture with `mac_console_locked=Yes`, `mac_session_screen_locked=Yes`,
  frontmost app `Messages`, and
  `n_silver_known_host_keypress_baseline_ready=no`. No capture, phone command,
  or cable move was run. Evidence:
  `docs/d6-fleet/runs/20260511T044508Z-n-silver-known-host-readiness-recheck.md`.
- `2026-05-11T04:42:04Z` P-GREEN handoff move/restore fields:
  the readiness checker now emits selected diagnostic move/restore timing
  fields and the generated handoff packet prints them. Diagnostic A and B both
  say to move only after `capture_window=START` and restore to direct
  build-machine USB/ADB after `capture_window=END`. No capture or phone
  command was run. Evidence:
  `docs/d6-fleet/runs/20260511T044204Z-p-green-handoff-move-restore-fields.md`.
- `2026-05-11T04:39:43Z` P-GREEN phone-host start signal order:
  the D6-relevant stock Android phone-host wrapper now starts the Cynthion
  capture process, waits one second, and only then prints
  `capture_window=START`. This makes the START signal the right time to move
  P-GREEN to TARGET C. `bash -n` and `--check-ready` passed; no capture or
  phone command was run. Evidence:
  `docs/d6-fleet/runs/20260511T043943Z-p-green-phone-host-start-signal-order.md`.
- `2026-05-11T04:39:05Z` N-SILVER objective completion audit:
  mapped the active N-SILVER objective to concrete artifacts and current
  evidence. The handoff packet is present, but normal readiness is blocked by
  Mac lock and the current next action is
  `unlock_and_focus_mac_then_recheck_known_host_readiness`. The D6 audit
  remains `FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`. Added and
  passed `scripts/test-n-silver-cynthion-handoff-status.sh`, which also fixed
  missing-handoff-root reporting in the summarizer. Evidence:
  `docs/d6-fleet/runs/20260511T043905Z-n-silver-objective-completion-audit.md`.
- `2026-05-11T04:36:57Z` P-GREEN handoff pre-start topology:
  the generated Diagnostic A/B packets now include a `Before Starting` block
  listing the topology to confirm before capture. Diagnostic A confirms
  `CONTROL_to_build_machine`, `TARGET_C_to_build_machine`, `TARGET_A_empty`,
  and `P_GREEN_direct_build_machine_ADB`; Diagnostic B confirms
  `CONTROL_to_build_machine`, `TARGET_A_Dell_KB216`, `TARGET_C_empty`, and
  `P_GREEN_direct_build_machine_ADB`. No capture or phone command was run.
  Evidence:
  `docs/d6-fleet/runs/20260511T043657Z-p-green-handoff-prestart-topology.md`.
- `2026-05-11T04:32:45Z` P-GREEN selected diagnostic readiness fields:
  the readiness checker now emits Diagnostic B preflight and physical topology
  fields separately from Diagnostic A, and the handoff generator reads the
  selected diagnostic's fields. Latest regenerated packets report P-GREEN
  direct `usb:4-2`, Cynthion `293784df30c460de`, software preflight ready, and
  D6 still incomplete with `gap_count=26`. No capture or phone command was
  run. Evidence:
  `docs/d6-fleet/runs/20260511T043245Z-p-green-selected-diagnostic-readiness-fields.md`.
- `2026-05-11T04:32:27Z` N-SILVER Cynthion operator handoff:
  added `scripts/print-n-silver-cynthion-operator-handoff.sh`, which generates
  a read-only Markdown handoff packet for the N-SILVER known-host baseline. The
  generated packet records normal readiness blocked by Mac lock, validated
  topology fields, exact command, success/invalid signals, restore state, and
  D6 audit `FAIL_D6_INCOMPLETE` with `gap_count=25`. The read-only summarizer
  reports `next_action=unlock_and_focus_mac_then_recheck_known_host_readiness`.
  Evidence:
  `docs/d6-fleet/runs/20260511T043227Z-n-silver-cynthion-operator-handoff.md`.
- `2026-05-11T04:29:31Z` P-GREEN readiness before Diagnostic A:
  a fresh read-only readiness check still sees P-GREEN direct on build-machine
  ADB `usb:4-2`, the direct move identity
  `18d1:4ee7` / `Google Pixel 10 Pro XL` / serial `63180DLCQ000AN`,
  P-GREEN fastboot absent, Cynthion analyzer `293784df30c460de` present, no
  local Cynthion lock, and Diagnostic A preflight ready. Latest D6 audit is
  still `FAIL_D6_INCOMPLETE` with `gap_count=26`. No capture or phone command
  was run. Evidence:
  `docs/d6-fleet/runs/20260511T042931Z-p-green-readiness-pre-diagnostic-a.md`.
- `2026-05-11T04:27:11Z` N-SILVER known-host topology fields:
  hardened
  `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh` to
  print machine-readable capture/restore topology fields. Normal
  `--check-ready` now blocks because this Mac again reports locked; a
  check-only `--allow-locked` validation confirmed analyzer
  `2a3a4adf30c460de`, N-SILVER ADB `device`, and the new fields without
  starting capture. Evidence:
  `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md`.
- `2026-05-11T04:24:30Z` P-GREEN Cynthion operator handoff packets:
  added `scripts/print-p-green-cynthion-operator-handoff.sh`, a read-only
  handoff generator that runs the readiness checker and writes concise
  Diagnostic A/B Markdown packets with the exact move identity, destination,
  command, success signal, invalid signal, and current D6 audit status. Both
  generated packets report software preflight ready and D6 still incomplete
  with `gap_count=26`. No capture or phone command was run. Evidence:
  `docs/d6-fleet/runs/20260511T042430Z-p-green-cynthion-operator-handoff-packets.md`.
- `2026-05-11T04:21:23Z` N-SILVER pass-through status after user report:
  after the operator reported `CONTROL -> build-machine`,
  `TARGET C -> build-machine`, `TARGET A -> N-SILVER`, read-only
  build-machine checks saw N-SILVER ADB `device` on `usb:7-1`, no fastboot
  devices, both Cynthions in analyzer mode, and no N-SILVER watcher/status
  processes. This confirms transport stability only, not D6. Evidence:
  `docs/d6-fleet/runs/20260511T042123Z-n-silver-pass-through-status-after-user-report.md`.
- `2026-05-11T04:21:27Z` P-GREEN direct USB sysfs readiness:
  the P-GREEN readiness checker now records the build-machine sysfs identity
  for the direct ADB cable that must disappear during the next attended move.
  Current identity is `usb:4-2`, `/sys/bus/usb/devices/4-2`, `18d1:4ee7`,
  manufacturer `Google`, product `Pixel 10 Pro XL`, serial `63180DLCQ000AN`,
  speed `5000`. It also emits machine-readable Diagnostic A/B `move_from`,
  `move_to`, success, invalid, and zero-packet signal fields. This is read-only
  operator-error reduction, not D6 evidence.
  Evidence:
  `docs/d6-fleet/runs/20260511T035926Z-p-green-direct-usb-sysfs-readiness.md`.
- `2026-05-11T03:56:55Z` N-SILVER known-host software readiness:
  software-only `--check-ready` now passes for
  `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh`:
  `mac_console_locked=No`, `mac_session_screen_locked=unknown`,
  `mac_lock_signal_conflict=no`, analyzer `2a3a4adf30c460de`, N-SILVER ADB
  `device`, and `n_silver_known_host_keypress_baseline_ready=yes`. No capture
  ran. Remaining blocker is physical topology and a focused visible text field:
  N-SILVER direct on build-machine ADB, this Mac on TARGET C, and the known
  keyboard on TARGET A. Evidence:
  `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md`.
- `2026-05-11T03:45:46Z` N-SILVER neutral Cynthion serial dry-run:
  `scripts/run-p-green-cynthion-keypress-correlation.sh` now accepts neutral
  `CYNTHION_SERIAL` with the previous P-GREEN serial variable as fallback, and
  the N-SILVER known-host wrapper uses the neutral name. Dry-run printed
  `cynthion_serial=2a3a4adf30c460de`, compiled the Mac monitor stack, and did
  not start capture. That dry-run still saw the earlier Mac lock state; the
  later `03:56:55Z` recheck cleared the software lock/preflight blocker.
  Evidence:
  `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md`.
- `2026-05-11T03:55:35Z` P-GREEN Cynthion transition guard hardening:
  hardened both P-GREEN attended Cynthion wrappers to poll direct ADB during
  capture, print live `still_direct_adb` hints, record
  `physical_transition_observed`, and classify missed moves as
  `NO_PHYSICAL_TRANSITION_OBSERVED`. The stock Android phone-host wrapper now
  distinguishes `ZERO_PACKET_AFTER_PHONE_MOVE` from a missed physical move.
  `bash -n`, readiness checks, and dry-runs passed without starting capture;
  final readiness still shows P-GREEN direct ADB on `usb:4-2`, analyzer
  present, no local lock, and the fresh post-hardening D6 audit remains
  `FAIL_D6_INCOMPLETE`, `pass_count=5`, `gap_count=26`. Evidence:
  `docs/d6-fleet/runs/20260511T034245Z-p-green-cynthion-transition-guard-hardening.md`.
- `2026-05-11T03:20:19Z` N-SILVER known-host readiness block:
  hardened
  `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh` so
  software preflight explicitly reports that physical TARGET C/TARGET A
  topology is operator-required. A `--check-ready` run then blocked because
  this Mac reported `mac_session_screen_locked=Yes`; this historical block was
  superseded by the later `03:56:55Z` software readiness pass. Evidence:
  `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md`.
- `2026-05-11T03:12:21Z` P-GREEN Cynthion ADB inline transition missed:
  ran the optional N-SILVER-style Diagnostic A twice. Both attempts preflighted
  P-GREEN direct ADB on `usb:4-2` and restored ADB afterward, but during the
  capture window P-GREEN never disappeared from direct build-machine ADB
  (`saw_absent_after_start=no`, `inline_adb_seen=no`). The pcaps had
  `records=0`, so these are invalid for proving or disproving the inline
  Cynthion path: the required physical move to TARGET A was missed or the wrong
  cable moved. No D6 gate closed. Evidence:
  `docs/d6-fleet/runs/20260511T031221Z-p-green-cynthion-adb-inline-transition-missed.md`.
- `2026-05-11T03:12:06Z` N-SILVER known-host keyboard baseline wrapper:
  added
  `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh`.
  Dry-run selected the N-SILVER analyzer `2a3a4adf30c460de`, saw N-SILVER ADB
  `device` on the build machine, compiled the Mac HID/event/all-keyboard/LED
  monitor stack, and did not start capture. This prepares the same-analyzer
  baseline needed before treating future phone-host HID key reports as strong
  D6 input evidence. Evidence:
  `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md`.
- `2026-05-11T02:50:00Z` P-GREEN Cynthion run-card:
  added `docs/d6-fleet/p-green-cynthion-run-card.md` with the two current
  P-GREEN Cynthion topologies, exact cable states, wrapper commands, useful
  results, and stop conditions. It explicitly separates the optional
  N-SILVER-style Android device-mode diagnostic from the D6-relevant stock
  Android phone-host keyboard attach.
- `2026-05-11T02:47:15Z` P-GREEN wrapper hardening D6 audit:
  a fresh manifest-backed audit after the Cynthion wrapper hardening still
  reports `FAIL_D6_INCOMPLETE`, `pass_count=5`, `gap_count=26`, and
  `audit_rc=3`. No D6 gate closed from the host tooling. Evidence:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260511T024715Z-cynthion-wrapper-hardening-still-incomplete-manifest-audit.txt`.
- `2026-05-11T02:52:00Z` N-SILVER stock Android attach wrapper:
  added and verified
  `scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh`
  for the first attended N-SILVER stock Android phone-host keyboard attach.
  Added `docs/d6-fleet/n-silver-cynthion-run-card.md` with the current
  pass-through cable state, the attended phone-host move, stop conditions, and
  the known-host baseline interpretation limit.
  The wrapper starts from the current pass-through wiring
  `CONTROL -> build-machine`, `TARGET C -> build-machine`, `TARGET A -> N-SILVER`,
  captures only under `--execute`, records the named physical variable, and
  requires ADB pass-through restoration afterward. Readiness/dry-run passed,
  and the operator-confirmed topology check also passed with N-SILVER ADB
  visible and analyzer `2a3a4adf30c460de` on protocol `1`. A final
  build-machine checker confirmed Silver ADB `device`, low-level USB serial
  `00339362A000940`, guarded Cynthion dry-runs, no N-SILVER watcher processes,
  and `FAIL_D6_INCOMPLETE`. No capture has run. This can prove
  attach/enumeration milestones, but not D6 by itself. Evidence:
  `docs/d6-fleet/n-silver-cynthion-run-card.md`,
  `docs/d6-fleet/runs/20260511T024229Z-n-silver-user-confirmed-precapture-check.md`
  and
  `docs/d6-fleet/runs/20260511T024036Z-n-silver-stock-android-attach-wrapper.md`.
- `2026-05-11T02:41:01Z` P-GREEN Cynthion ADB inline wrapper:
  added `scripts/run-p-green-cynthion-adb-inline-attended.sh` for the optional
  N-SILVER-style diagnostic topology: Cynthion CONTROL and TARGET C on
  build-machine, P-GREEN on TARGET A. Readiness passed with P-GREEN direct ADB
  on `usb:4-2` and selected analyzer `293784df30c460de`; dry-run selected that
  analyzer, confirmed `supported_speeds=auto,low,full,high`, and did not start
  capture. This can prove Android device-mode ADB through Cynthion, not D6
  keyboard-host input. Evidence:
  `docs/d6-fleet/runs/20260511T024101Z-p-green-cynthion-adb-inline-wrapper.md`.
- `2026-05-11T02:33:03Z` P-GREEN stock Android attach wrapper:
  added `scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh`
  for the next phone-side stock Android Cynthion attempt. Readiness passed with
  P-GREEN ADB on build-machine and selected analyzer `293784df30c460de`; dry-run
  selected that analyzer, confirmed `supported_speeds=auto,low,full,high`, and
  did not start capture. The wrapper defaults to `--speed full`, matching the
  passed Mac/Dell baseline instead of the earlier stock Android
  `auto`/high-speed zero-packet setting. This is tooling only, not D6 evidence. Evidence:
  `docs/d6-fleet/runs/20260511T023230Z-p-green-stock-android-attach-wrapper.md`.
- `2026-05-11T02:30:14Z` N-SILVER Cynthion protocol-1 restore:
  after `cynthion info --force-offline` put both Cynthions into Apollo mode,
  the N-SILVER analyzer was restored by hardware serial
  `ZQOKKKKMGJJVCIBAEA3FSOQN74`, and P-GREEN's analyzer was restored as well.
  N-SILVER returned to ADB, both Cynthions now list analyzer protocol `1`, and
  a fresh N-SILVER checker reported selected capture/AUX dry-runs guarded. A
  power-preserving capture during serial-pinned `adb -s 00339362A000940
  get-state` recorded `records=5253044` with valid token CRCs. This proves the
  selected analyzer can observe the current ADB/device-mode bus, not HID input
  or D6. Evidence:
  `docs/d6-fleet/runs/20260511T023014Z-n-silver-cynthion-protocol1-restore.md`.
- `2026-05-11T02:16:55Z` N-SILVER Cynthion ADB recovery:
  the corrected inline ADB/device-mode topology is `CONTROL -> build-machine`,
  `TARGET C -> build-machine`, and `TARGET A -> N-SILVER`. The first recabling
  status change was only Cynthion analyzer absence, but the corrected topology
  made Silver visible as ADB serial `00339362A000940` on `usb:7-1`. The guarded
  handler captured passive inventory only: FroggerPro/A069P, slot `_a`, orange
  verified boot, stock fingerprint, and `sys.boot_completed=1`. The watcher
  stopped with `final_result=STATUS_CHANGED`; the continuation supervisor did
  not restart it, so there is no active N-SILVER watcher now. D6 remains
  incomplete. Evidence:
  `docs/d6-fleet/runs/20260511T021655Z-n-silver-cynthion-adb-recovery-passive-inventory.md`.
- `2026-05-10T23:02:12Z` N-SILVER watcher timeout restart:
  the first low-level-aware watcher reached `96/96` still transport-absent, its
  old in-memory summary schema prevented automatic continuation, and the lone
  terminal handler artifact was `NO_PASSIVE_INVENTORY_FOR_STATUS` with
  `passive_inventory_dir_count=0`. Current scripts were restaged to
  build-machine; replacement watcher PID `3743033` is active. The continuation
  fallback now records the watched run directory and can infer legacy missing
  `final_result` baseline timeouts from the completed progress file; a synthetic
  dry-run reported `DRY_RUN_WOULD_LAUNCH_CONTINUATION`. Hardened supervisor PID
  `3747836` is active. The read-only summarizer now reports
  `watch_coverage` and `remaining_iterations`; validation at
  `2026-05-11T00:24:14Z` still reported
  `BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY` at iteration `22/96` with
  `remaining_iterations=74`. Evidence:
  `docs/d6-fleet/runs/20260510T223654Z-n-silver-watch-timeout-restart.md`.
- `2026-05-11T00:13:18Z` P-GREEN all-keyboards monitor integration:
  added an all-keyboards raw HID monitor to the P-GREEN correlation wrapper and
  a classifier branch for non-Dell keyboard input while Dell/Cynthion stay
  idle. Dry-run compiled the full monitor stack without starting capture, and
  a two-second idle smoke saw Apple Internal Keyboard / Trackpad plus Dell
  KB216, with only Dell producing idle zero reports. A 5s integrated idle smoke
  passed with `all_keyboards_rc=0`, `all_keyboard_nonzero_reports=0`,
  `pcap_ep1_in_total=201`, `pcap_ep1_in_nonzero_payloads=0`, and LED output
  traffic present. Fresh manifest-backed audit after this tooling remains
  `FAIL_D6_INCOMPLETE` with `gap_count=26`. This does not satisfy D6 but will
  catch wrong-keyboard typing in the next attended baseline. Evidence:
  `docs/d6-fleet/runs/20260511T001318Z-p-green-all-keyboards-monitor-integration.md`.
- `2026-05-11T02:09:00Z` P-GREEN known-host Cynthion keyboard baseline pass:
  the unlocked attended Mac/Dell capture returned
  `classification=KEY_REPORT_BASELINE_PASS` and
  `ready_for_phone_cynthion_baseline=yes`. Dell-specific raw HID, parsed Dell
  HID values, all-keyboards HID, session key events, and Cynthion endpoint-1
  pcap all observed real `a/s/d/f` key evidence. The pcap had
  `pcap_ep1_in_nonzero_payloads=98` and boot-keyboard payloads
  `0000040000000000`, `0000160000000000`, `0000070000000000`, and
  `0000090000000000`; all-keyboards recorded
  `all_keyboard_dell_nonzero_reports=98` and
  `all_keyboard_non_dell_nonzero_reports=0`. This closes the laptop-host
  Cynthion baseline blocker but not D6: the manifest-backed audit still reports
  `FAIL_D6_INCOMPLETE` with `gap_count=26`. Next P-GREEN step is a planned
  stock Android phone-side keyboard attach through the proven analyzer path,
  with exact cable instructions and a return-to-build-machine-ADB plan.
  Evidence:
  `docs/d6-fleet/runs/20260511T020718Z-p-green-dell-physical-asdf-enhanced-correlation-pass.md`.
- `2026-05-11T02:24:00Z` P-GREEN stock Android phone-side Cynthion attach:
  after the known-host baseline pass, Green was moved from build-machine USB to
  Cynthion TARGET C with the Dell on TARGET A for a 90s stock Android keyboard
  attach capture. The analyzer completed but recorded `records=0`. A second
  attempt changed only the P-GREEN USB-C re-seat/orientation into TARGET C and
  also recorded `records=0`. A third attempt changed analyzer power from
  `target-c` to `preserve` and again recorded `records=0`, so the first
  phone-side missing milestone remains below enumeration: cable/port/timing,
  role/VBUS, or phone attach recognition. P-GREEN was restored immediately to
  build-machine ADB after all attempts. The D6 audit remains
  `FAIL_D6_INCOMPLETE` with
  `gap_count=26`. Evidence:
  `docs/d6-fleet/runs/20260511T021328Z-p-green-stock-android-phone-side-dell-keyboard-attach.md`.
- `2026-05-10T22:49:00Z` P-GREEN locked-override correlation repeat:
  because the operator reported visible Dell input while private macOS lock
  fields still said locked, the attended wrapper was run once with
  `--allow-locked`. Hardware preflight passed, and follow-up tooling now
  records `mac_console_user`, `mac_frontmost_app`, and
  `mac_lock_signal_conflict`. The 29.92s capture stayed alive and recorded LED
  output traffic, but classified as `LOCKED_MAC_NO_KEYPRESS_OBSERVED` with zero
  session keydowns, zero parsed Dell HID changes, zero raw Dell HID nonzero
  reports, zero nonzero endpoint-1 input payloads, and phone-baseline readiness
  `no`. The D6 audit remains `FAIL_D6_INCOMPLETE` with `gap_count=26`.
  Evidence:
  `docs/d6-fleet/runs/20260510T224312Z-p-green-dell-physical-asdf-enhanced-correlation.md`.
- `2026-05-10T21:55:12Z` P-GREEN lock-state hardening: macOS reports this
  Mac locked at epoch `1778445317` (2026-05-10T20:35:17Z), before the
  20:41Z attended Cynthion capture. Treat that capture as analyzer-alive idle
  evidence, not a clean physical typing baseline. The attended launcher now
  records `mac_console_locked`, `mac_session_screen_locked`, and
  `mac_session_screen_locked_time_epoch`, and blocks `--execute` while locked
  unless `--allow-locked` is explicitly supplied. Next action is an unlocked,
  focused text-field rerun after `--check-ready` reports
  `p_green_attended_correlation_ready=yes`. The manifest-backed D6 audit after
  this hardening remains `FAIL_D6_INCOMPLETE` with `gap_count=26`. Evidence:
  `docs/d6-fleet/runs/20260510T204133Z-p-green-dell-physical-asdf-enhanced-correlation.md`.
- `2026-05-10T20:45:27Z` P-GREEN enhanced attended physical-key
  correlation: full 29.94s LED-keepalive wrapper completed, Cynthion endpoint-1
  polling was present, but classification was
  `NO_KEYPRESS_OBSERVED_IDLE_POLLING` with session keydowns `0`, parsed Dell
  HID nonzero values `0`, raw Dell HID nonzero reports `0`, endpoint-1 nonzero
  IN payloads `0`, and phone-baseline readiness `no`. Follow-up D6 audit
  remains `FAIL_D6_INCOMPLETE` with 26 gaps. Evidence:
  `docs/d6-fleet/runs/20260510T204133Z-p-green-dell-physical-asdf-enhanced-correlation.md`.
- `2026-05-10T20:27:37Z` N-SILVER summarizer poll:
  watcher PID `3675260` remained the only active N-SILVER poller, continuation
  count was `1`, no passive trigger files existed, iteration was `84/96`, Silver
  stayed absent from ADB, fastboot, and relevant low-level USB identities, and
  the D6 audit remained `FAIL_D6_INCOMPLETE`. Evidence:
  `docs/d6-fleet/runs/20260510T202737Z-n-silver-summarizer-poll.md`.

## Proposed Phone Runs

| Priority | Lane | Attention | Label | Capsule | Resource needs | Proof | Disproof |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | N-PINK | attended / static display / staged | `n-pink-static-d6-display-discriminator-012` | `docs/d6-fleet/runs/20260504T201252Z-n-pink-static-d6-display-discriminator-012-run-capsule.md` / runner `scripts/run-n-pink-static-d6-display-012-attended.sh` | when operator is available and board/locks agree: `operator`, `windows-bench-usb`, `sacrificial-installed-boot`; intentionally no `powered-hub-keyboard` claim | visible static `EXPOSE D6 SHELL` plus `PINK DISPLAY`, expected fastboot return, and stock `boot_a` restore | no D6 static text, only D3 text, wrong serial, hash mismatch, restore failure, or board/lock conflict |
| 2 | N-SILVER | Cynthion same-analyzer known-host baseline | `n-silver-dell-known-host-keypress-baseline` | `docs/d6-fleet/runs/20260511T031206Z-n-silver-known-host-baseline-wrapper.md` / `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh` / `docs/d6-fleet/n-silver-cynthion-run-card.md` | move N-SILVER to direct build-machine ADB, put this Mac on N-SILVER Cynthion TARGET C, put Dell/known keyboard on TARGET A, focus a visible Mac text field, then run `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --execute --label n-silver-dell-known-host-keypress-baseline` | `classification=KEY_REPORT_BASELINE_PASS` and `ready_for_phone_cynthion_baseline=yes`, with pcap endpoint-1 nonzero key reports and matching Mac Dell HID reports | wrong Cynthion selected, no endpoint polling, no key reports, locked/unfocused Mac, N-SILVER lost from build-machine ADB without explicit `--allow-silver-absent`, or treating this baseline alone as D6 |
| 3 | N-SILVER | Cynthion phone-host stock attach / no custom image | `n-silver-stock-android-cynthion-keyboard-attach` | `docs/d6-fleet/n-silver-cynthion-run-card.md` / `docs/d6-fleet/runs/20260511T024229Z-n-silver-user-confirmed-precapture-check.md` / `docs/d6-fleet/runs/20260511T024036Z-n-silver-stock-android-attach-wrapper.md` / `scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh` / `docs/d6-fleet/runs/20260511T023014Z-n-silver-cynthion-protocol1-restore.md` / `docs/d6-fleet/runs/20260511T021655Z-n-silver-cynthion-adb-recovery-passive-inventory.md` | current pre-capture topology is ready: `CONTROL -> build-machine`, `TARGET C -> build-machine`, `TARGET A -> N-SILVER`; when the operator says go, run `scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh --execute --run-audit --changed-variable "<one physical variable>"`, move N-SILVER to TARGET C and known keyboard/device to TARGET A only after `capture_window=START`, then restore the pass-through ADB topology | any nonzero phone-host bus milestone from stock Android through Cynthion TARGET C to keyboard/device TARGET A: attach/reset, descriptors, configuration, interrupt polling, or key reports | zero-packet capture after a clearly recorded physical variable, wrong Cynthion selected, failure to restore N-SILVER ADB, custom phone image, or treating HID key-report interpretation as strong D6 evidence before a same-analyzer known-host keyboard baseline |
| 4 | P-GREEN | optional Cynthion diagnostic / device-mode only | `p-green-cynthion-adb-inline-device-mode` | `docs/d6-fleet/runs/20260511T024101Z-p-green-cynthion-adb-inline-wrapper.md` / `scripts/run-p-green-cynthion-adb-inline-attended.sh` | if the operator wants to mimic N-SILVER before the next phone-host keyboard attempt: Cynthion CONTROL and TARGET C on build-machine, P-GREEN moved to TARGET A during capture, then restored to direct build-machine USB | P-GREEN ADB appears through Cynthion with a changed USB path and/or Cynthion pcap records traffic while the build-machine is host and P-GREEN is Android USB device | no inline ADB and zero pcap packets, wrong Cynthion selected, failure to restore P-GREEN direct ADB, or treating this inverse-role diagnostic as D6 keyboard proof |
| 5 | P-GREEN | Cynthion phone-side stock attach / no custom image yet | `p-green-stock-android-cynthion-keyboard-attach-repeat` | `docs/d6-fleet/runs/20260511T023230Z-p-green-stock-android-attach-wrapper.md` / `scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh` / `docs/d6-fleet/runs/20260511T020718Z-p-green-dell-physical-asdf-enhanced-correlation-pass.md` / `docs/d6-fleet/runs/20260511T021328Z-p-green-stock-android-phone-side-dell-keyboard-attach.md` / `docs/d6-fleet/runs/20260510T114654Z-p-green-direct-reacquire-passive.md` | P-GREEN known-host Cynthion key-report baseline has passed; next attended step should run `scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh --execute --confirm-topology p-green-diagnostic-b-topology-ready --run-audit --changed-variable "<one physical variable>"`, keep stock Android, repeat the phone-side Cynthion attach while changing only one physical variable at a time, then restore build-machine ADB | any nonzero phone-side bus milestone from stock Android through Cynthion TARGET C to Dell TARGET A: attach/reset, descriptors, configuration, interrupt polling, or key reports | another zero-packet capture after a clearly recorded cable/orientation/timing variant, wrong Cynthion selected, failure to restore P-GREEN ADB, or any custom phone image before stock phone-side Cynthion attach is understood |
| 6 | P-LAVENDER | host-reviewed / needs-fresh-claims | `p-lavender-exynos-d1d4-handoff-007-i2c-controller-modkeys-discriminator` | `docs/d6-fleet/runs/20260504T200242Z-p-lavender-exynos-d1d4-handoff-007-run-capsule.md` | no current Lavender claims; future phone run needs fresh `operator`, `build-machine-adb-server`, `build-machine-fastboot`, `build-machine-usb-p-lavender`, and `pixel-destructive-write` claims | H007 `init_boot.img` SHA `a8c2b71051d267723d46d63b4c368e62140fb45d45997a739936990056c91a3c`; compare retained H007 `stal*` markers against H005 for `stali2c6`, `staltcpcb`, `stalrole`, `stalphb`, `staldwc3b`, `stalusbb`, `stalpanelb`, and `stalcard0`, and use `modkeys` to classify key module load/exist/fail status; restore stock `init_boot_b` and verify Android | running without fresh board/lock claims, repeating H005 unchanged, H004-style broad module expansion, metadata/rootfs writes, or stock restore failure |
| 7 | N-CLEAR | attended / destructive / built-not-run | `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-shell-014` | `docs/d6-fleet/runs/20260504T104950Z-n-clear-sgm-metadata-rootfs-brightness-shell-014.md` / boot SHA `781c7054b2fc9bef6e79ee420827cc9814417f64fcb98492db579d3939ab49b8` | blocked until operator returns; then needs fresh `operator`, `this-mac-usb`, `powered-hub-keyboard`, `metadata-destructive-write`, and `nothing-destructive-write` claims | foreground shell display opens with XR24 plus primer-matched `brightness=16383`, downstream USB/HID/key events from the D4-derived closure, typed `STATUS`/`MARK CLEARD6`/`READMARK`/`DONE`, marker update, and durable readback `003` | display still fails with primer-matched brightness request, no rootfs/readback, wrong serial, stock recovery failure, or the host trace loses downstream USB/HID/key events after the powered-hub switch |
| 8 | P-MUSTANG | semi-attended / read-only diagnostic / blocked-unattended | `p-mustang-module-bind-audit-018-supplier-refresh-readonly` | `docs/d6-fleet/runs/20260504T092627Z-p-mustang-module-bind-audit-018-capsule.md` / `docs/d6-fleet/runs/20260504T143225Z-p-mustang-018-review-packet.md` / `docs/d6-fleet/runs/20260504T132854Z-p-mustang-018-current-refmatch-dryrun.md` / `docs/d6-fleet/runs/20260504T131755Z-p-mustang-018-supplier-reviewer-gate.md` / `docs/d6-fleet/runs/20260504T130117Z-p-mustang-018-attended-preflight-status.md` | blocked until operator returns; then needs fresh `operator`, `powered-hub-keyboard`, `build-machine-adb-server`, `build-machine-fastboot`, `build-machine-usb-p-mustang`, and `pixel-destructive-write` claims plus matching filesystem locks | `init_boot.img` SHA `308cfe6072debbbed585b8dede0e3b1dbd2a95f8ac270d9d17a12ed4b5d6e231`; neutral boot probe SHA `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`; latest dry-run `20260504T132759Z` has `gate_gap_count=0`, `probe_boot_policy=neutral_common_gki_no_force_usb_comm`, and `probe_boot_policy_status=pass`; no-device status/watch summaries report `mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING`, required board lanes `-`, and locks `missing`; retained 018 files must include supplier/deferred-probe/device-link/DP-altmode discriminator files; post-run triage should run `scripts/review-p-mustang-018-and-plan-next.sh` and keep `phone_run_authorized=no` until board review | running while operator is unavailable, stale/dirty local or remote checkout, stale or mismatched board claims/locks, wrong serial/product, missing retained supplier-refresh files, no retained marker, stock restore failure, force-USB boot policy, or a fully present supplier/devlink/altmode chain with the same no-downstream/no-HID/no-`usb_comm_true` split |
