# N-PINK: Nothing Phone (4a) Pro Pink

Updated: 2026-05-04T00:01:55Z
Agent: Codex N-PINK lane

## Current State

- Device: Nothing Phone (4a) Pro Pink
- Serial: `003163628001520`
- Host: Windows bench `DESKTOP-L4B2E3H` via `ssh cchee@100.85.26.90`
- Active slot: `_a` in latest recorded Android/fastboot captures
- Stock baseline: `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys` after Windows service-tool recovery
- D-level reached: installed `boot_a` source-kernel/stage0 survivability and stock rollback are proven; no Pink same-boot control, built-in display text, USB keyboard shell, or persistent rootfs readback is proven
- Risk role: sacrificial
- Restore path: Windows `run-nothing-phone-persistent-boot-a-handoff-drill.ps1` restores stock `boot_a` for installed boot drills; fallback is LLP 0113 `NothingFlashTool` / `25111Pro` service path with `Flash Userdata` unchecked unless a wipe is explicit
- Last known good state: stock Android/ADB on Windows bench; 2026-05-03 no-flash readiness review passed with serial `003163628001520`, slot `_a`, and stock `boot_a` / `init_boot_a` restore hashes present; 2026-05-03 stock USB oracle passed with the phone in no-hub `ufp`/`sink`/`device` posture

## Current Blocker

Pink is the right Nothing unit for installed-mode and recovery-risk experiments, but it cannot claim D6 today because it lacks a proven Pink/Windows same-boot evidence channel, visible display text, USB keyboard shell input, and approved persistence write/readback. While the operator is away, the lane can do passive Windows readiness, stock Android oracle capture, and static/build preparation; service-tool actions, EDL, hub moves, first destructive metadata writes, installed `boot_a` drills, and screen/keyboard observations remain attended or explicitly semi-attended.

## Next Work

- Next unattended: none for the queued historical `060c` repeat; both the historical and current-stock rebuilt `060c` boot images exist in the Windows probe inbox and their SHA-256 values are verified.
- Next semi-attended: installed `boot_a` flash/restore drill for a prebuilt no-handoff or persistence candidate only after a capsule names the image hash, expected fastboot/Android result, restore image, and automatic rollback.
- Next attended: run `n-pink-sgm-force-060c-repeat-camera` to repeat the only Pink transient-visible image with camera/operator capture; hub-from-start, service-tool/EDL recovery, and first Pink metadata destructive write remain separate later gates.
- Next aggressive/sacrificial: installed `boot_a` no-handoff and early metadata/rootfs validation that de-risks the final Clear route, provided the run has a fresh readiness capture, recovery path, board claim, and operator/semi-attended approval.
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
| 2026-05-03T23:40:30Z | `n-pink-sgm-force-060c-repeat-camera` | queued attended capsule, artifact staged | `docs/d6-fleet/runs/20260503T234030Z-n-pink-sgm-force-060c-repeat-camera.md` | Names the previously transient-visible `060c` image; Windows artifact exists and SHA `51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83` is verified, with operator/camera proof and stock restore gates still required. |
| 2026-05-04T00:01:55Z | `n-pink-current-stock-060c-build-001` | positive build/stage, no phone | `docs/d6-fleet/runs/20260504T000155Z-n-pink-current-stock-060c-build-001.md` | Built clean current-Pink-stock `060c` alternate on Builder 2; staged on Windows with SHA `bd334a2490a62f076d9f745bc4b39faff9a7544de5b739ab59ccff338cb9102e`. |

## Risks

- Serial/host: Pink belongs on the Windows bench and must use serial `003163628001520`; do not route Pink through this Mac or `build-machine` without updating LLP 0126.
- Recovery: `boot_a` restore drills are well exercised; persistent `init_boot`, service-tool, and EDL work remain high-risk and attended.
- Display: transient rainbow observations are not repeatable D3 and there is no Pink/Windows retained display telemetry.
- Input: no Pink hub-from-start or same-boot keyboard path is proven.
- Storage: Nothing `metadata` is the draft D6 target, but first destructive write still needs sign-off, board decision, and operator/semi-attended approval.
