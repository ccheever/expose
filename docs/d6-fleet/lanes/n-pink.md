# N-PINK: Nothing Phone (4a) Pro Pink

Updated: 2026-05-04T02:21:23Z
Agent: Codex N-PINK lane

## Current State

- Device: Nothing Phone (4a) Pro Pink
- Serial: `003163628001520`
- Host: Windows bench `DESKTOP-L4B2E3H` via `ssh cchee@100.85.26.90`
- Active slot: `_a` in latest recorded Android/fastboot captures
- Stock baseline: `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys` after Windows service-tool recovery
- D-level reached: attended installed-mode built-in display text is now proven on Pink (`EXPOSE D3 DRM` photo); installed `boot_a` source-kernel/stage0 survivability and stock rollback are proven; no Pink USB keyboard shell, persistent rootfs readback, power-cycle persistence proof, or non-operator reproduction is proven
- Risk role: sacrificial
- Restore path: Windows `run-nothing-phone-persistent-boot-a-handoff-drill.ps1` restores stock `boot_a` for installed boot drills; fallback is LLP 0113 `NothingFlashTool` / `25111Pro` service path with `Flash Userdata` unchecked unless a wipe is explicit
- Last known good state: stock Android/ADB on Windows bench after the 2026-05-04 current-stock `060c` drill; slot `_a`, `sys.boot_completed=1`, stock `boot_a` restored, and local review `20260504T002542Z` passed with `gap_count=0`
- Staged next candidate: `bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-001`, SHA-256 `f164df10c587d9b99fe024bd5ab138c58bac704dd3b40448ec9133368b2eeaf8`, staged at `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-001\boot.img`
- Prepared blocked candidate: `bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001`, SHA-256 `49a95459759487d551f9a657d0edc8804ac323f436700f83862e1b92165a4c61`, builder-only at `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001/boot.img`; do not stage or run on Pink until metadata target sign-off and the fleet destructive-write gate clear

## Current Blocker

Pink is the right Nothing unit for installed-mode and recovery-risk experiments, and the `060c` path now has attended built-in display text proof. It still cannot claim D6 because it lacks USB keyboard shell input, rootfs persistence/readback, power-cycle persistence proof, and non-operator reproduction. The latest read-only lane checker found the staged volatile keyboard image hash correct and no remaining Pink pollers on the local Mac or Windows bench. While the operator is away, the lane can do passive Windows readiness, stock Android oracle capture, static/build preparation, and artifact staging; service-tool actions, EDL, hub moves, first destructive metadata writes, installed `boot_a` drills, and screen/keyboard observations remain attended or explicitly semi-attended.

## Next Work

- Next unattended: run or refine `scripts/check-n-pink-lane-status.sh --check-windows` before an attended drill, or continue static metadata/rootfs target preparation only; do not touch the phone unattended.
- Next semi-attended: none for the keyboard shell path; screen/keyboard typing is attended.
- Next attended: run `bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-001` using `docs/d6-fleet/runs/20260504T013951Z-n-pink-volatile-keyboard-shell-run-capsule.md` after the board claims `operator`, `windows-bench-usb`, `sacrificial-installed-boot`, and `powered-hub-keyboard`; capture whether the visible Expose shell accepts physical USB keyboard commands on the same installed `boot_a` route.
- Next aggressive/sacrificial: first Pink metadata/rootfs validation only after target sign-off, board destructive-write claim, recovery preflight, and `docs/d6-fleet/runs/20260504T014219Z-n-pink-metadata-rootfs-destructive-capsule.md`.
- Work explicitly not worth repeating: Pink/Windows same-boot endpoint polish unless it directly enables an installed-mode D6 attempt; broad service-tool exploration unrelated to recovery; destructive writes without target sign-off, board claim, and recovery preflight.

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |
| 2026-04-27T04:20:47Z | Pink post-recovery baseline | positive | `llp/0113-pink-nothing-phone-recovery-field-guide.guide.md` | Stock Android/ADB recovered through Windows service tooling. |
| 2026-04-29T20:35:24Z | `bootimg-d6-pink-rm69260-regulator-hid-summary-058-installed` | positive survivability, not D6 | `docs/nothing-phone-4a-pro-pink-windows-bench.md` | Installed `boot_a` D6-class image restored to stock; no Pink same-boot telemetry. |
| 2026-04-29T21:47:25Z | `bootimg-d6-pink-rm69260-kickoff-snapshot-061-repeat-002` | positive survivability, not D6 | `docs/nothing-phone-4a-pro-pink-windows-bench.md` | Repeat installed-mode restore passed; physical display observation, if any, was attended-only. |
| 2026-04-30T10:10:56Z | `bootimg-d6-pink-rm69260-panel-feature-reset-in-null-111-installed` | positive survivability, not D6 | `docs/nothing-phone-4a-pro-pink-windows-bench.md` | Latest recorded installed-mode safety coverage returned to stock Android. |
| 2026-05-03T23:29:35Z | `n-pink-windows-ready-001` | positive readiness, no flash | `docs/d6-fleet/runs/20260503T232652Z-n-pink-windows-ready-001.md` | Review passed with `gap_count=0`; Pink visible as Android/ADB on serial `003163628001520`, slot `_a`. |
| 2026-05-03T23:30:38Z | `n-pink-stock-usb-oracle-001` | positive stock oracle, no flash | `docs/d6-fleet/runs/20260503T232953Z-n-pink-stock-usb-oracle-001.md` | Stock Android capture passed; Pink stayed serial-pinned on Windows bench, slot `_a`, `ufp`/`sink`/`device`, with no same-boot host/control proof. |
| 2026-05-03T23:37:42Z | `n-pink-static-candidate-audit-001` | positive static audit, no phone | `docs/d6-fleet/runs/20260503T233742Z-n-pink-static-candidate-audit-001.md` | Existing bare metadata-write and keyboard-host evidence images are not acceptable next-run inputs; current-stock rebuild/capsule is the next safe unattended step. |
| 2026-05-04T00:13:14Z | `n-pink-sgm-force-060c-repeat-camera` | positive attended display, manual restore | `docs/d6-fleet/runs/20260503T234030Z-n-pink-sgm-force-060c-repeat-camera.md` | Operator photo captured Pink built-in panel text `EXPOSE D3 DRM` / `CARD0 KMS SMOKE`; wrapper expected Android and marked failed, but manual serial-pinned stock `boot_a` restore returned Android with readiness `status=passed`. |
| 2026-05-04T00:01:55Z | `n-pink-current-stock-060c-build-001` | positive build/stage, no phone | `docs/d6-fleet/runs/20260504T000155Z-n-pink-current-stock-060c-build-001.md` | Built clean current-Pink-stock `060c` alternate on Builder 2; staged on Windows with SHA `bd334a2490a62f076d9f745bc4b39faff9a7544de5b739ab59ccff338cb9102e`. |
| 2026-05-04T00:22:14Z | `n-pink-current-sgm-force-060c-repeat-camera` | positive clean current-stock drill | `docs/d6-fleet/runs/20260504T002214Z-n-pink-current-sgm-force-060c-repeat-camera.md` | Current-stock rebuilt `060c` image passed with `probe_fastboot_ok=True`, `restore_boot_ok=True`, and local review `status=passed`, `gap_count=0`; second-run screen observation still needs operator note if available. |
| 2026-05-04T00:34:13Z | `n-pink-current-keyboard-host-build-001` | positive build/stage, no phone | `docs/d6-fleet/runs/20260504T003413Z-n-pink-current-keyboard-host-build-001.md` | Built current-Pink-stock keyboard/display convergence candidate on Builder 2 and staged it to Windows; SHA `2ac80bfce668446df8e3c60dd466a43bd833772ce7dcf7b77de1527a4877ba26`. |
| 2026-05-04T01:05:50Z | `n-pink-current-keyboard-shell-volatile-build-001` | positive build/stage, no phone | `docs/d6-fleet/runs/20260504T010550Z-n-pink-current-keyboard-shell-volatile-build-001.md` | Built current-Pink-stock DRM keyboard shell-session candidate on Builder 2 and staged it to Windows; SHA `f164df10c587d9b99fe024bd5ab138c58bac704dd3b40448ec9133368b2eeaf8`; writes only volatile `/tmp/expose-control`, not `metadata`. |
| 2026-05-04T01:23:25Z | `n-pink-d6-metadata-rootfs-shell-build-001` | positive build-only, phone blocked | `docs/d6-fleet/runs/20260504T012325Z-n-pink-d6-metadata-rootfs-shell-build-001.md` | Built current-Pink-stock D6 metadata-rootfs shell candidate on Builder 2; SHA `49a95459759487d551f9a657d0edc8804ac323f436700f83862e1b92165a4c61`; not staged to Windows and not approved for phone because it would destructively write `/expose-metadata/d6`. |
| 2026-05-04T01:35:22Z | `n-pink-d6-completion-auditor` | ready, current evidence fails | `docs/d6-fleet/runs/20260504T013522Z-n-pink-d6-completion-auditor.md` | Added Pink D6 completion auditor plus Nothing metadata-rootfs bundle reviewer; current rootfs-only audit returns `PASS rootfs_bundle_review`, `gap_count=28`, `audit_result=FAIL_D6_INCOMPLETE`, as expected. |
| 2026-05-04T01:39:51Z | `n-pink-volatile-keyboard-shell-run-capsule` | ready, attended blocked | `docs/d6-fleet/runs/20260504T013951Z-n-pink-volatile-keyboard-shell-run-capsule.md` | Wrote the exact attended run capsule for the safe volatile keyboard shell: claims, stale-poller preflight, Windows command, physical keyboard sequence, proof/disproof, and post-run review steps. |
| 2026-05-04T01:42:19Z | `n-pink-metadata-rootfs-destructive-capsule` | blocked destructive capsule | `docs/d6-fleet/runs/20260504T014219Z-n-pink-metadata-rootfs-destructive-capsule.md` | Prepared the later Pink metadata-rootfs destructive capsule with blockers, claims, pre-write snapshot, staging, Windows drill, proof, recovery, and post-run audit requirements; still blocked by volatile keyboard proof, target sign-off, and `metadata-destructive-write`. |
| 2026-05-04T01:45:07Z | `n-pink-d6-metadata-evidence-collector` | ready, not run on phone | `docs/d6-fleet/runs/20260504T014507Z-n-pink-d6-metadata-evidence-collector.md` | Added a read-only serial-pinned collector for `/metadata/d6` after the future destructive run; syntax and help checks passed, no phone command was run. |
| 2026-05-04T01:47:10Z | `n-pink-stale-poller-cleanup` | cleaned host hygiene | `docs/d6-fleet/runs/20260504T014710Z-n-pink-stale-poller-cleanup.md` | Stopped stale local process group `96835`, which was repeatedly polling Windows `fastboot devices` and Pink `adb get-state`; follow-up local scan found no matching poller. |
| 2026-05-04T02:01:56Z | `n-pink-lane-status-checker` | ready, D6 incomplete | `docs/d6-fleet/runs/20260504T020156Z-n-pink-lane-status-checker.md` | Added read-only lane status checker; final run reported staged Windows volatile image SHA matched, `local_poller_count=0`, `windows_poller_count=0`, `rootfs_target_signed_off=no`, `first_destructive_recovery_recorded=no`, and `lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD`. |
| 2026-05-04T02:09:48Z | `n-pink-status-evidence-discovery` | ready, no run evidence yet | `docs/d6-fleet/runs/20260504T020948Z-n-pink-status-evidence-discovery.md` | Extended the status checker to report matching volatile-run drill and zip evidence; latest read-only Windows check found `windows_volatile_drill_count=0`, `windows_volatile_zip_count=0`, `windows_poller_count=0`, and the staged image SHA still matched. |
| 2026-05-04T02:16:00Z | `n-pink-d6-manifest-template` | ready, expected audit failure | `docs/d6-fleet/runs/20260504T021600Z-n-pink-d6-manifest-template.md` | Added a D6 claimed-run manifest template that defaults unproven gates to `no`, especially rootfs readback, reboot/power-cycle persistence, and non-operator reproduction after the volatile keyboard run. |
| 2026-05-04T02:21:23Z | `n-pink-status-watcher` | ready, baseline timeout | `docs/d6-fleet/runs/20260504T022123Z-n-pink-status-watcher.md` | Added a read-only watcher for the status checker; one-iteration verification exited `3` with `lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD`, `windows_poller_count=0`, and no volatile-run drill or zip evidence. |

## Risks

- Serial/host: Pink belongs on the Windows bench and must use serial `003163628001520`; do not route Pink through this Mac or `build-machine` without updating LLP 0126.
- Recovery: `boot_a` restore drills are well exercised; persistent `init_boot`, service-tool, and EDL work remain high-risk and attended.
- Display: attended installed-mode built-in display text is proven for the `060c` shape, but there is no retained Pink same-boot display telemetry and no non-operator reproduction.
- Input: no Pink hub-from-start or same-boot keyboard path is proven; current-stock keyboard-host and volatile shell-session candidates are staged, but keyboard work is attended.
- Storage: Nothing `metadata` is the draft D6 target, and a builder-only Pink metadata-rootfs shell candidate plus bundle reviewer exist; first destructive write still needs sign-off, board decision, a fresh capsule/prewrite snapshot, and operator/semi-attended approval.
