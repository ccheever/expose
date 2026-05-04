# 20260504T025048Z P-LAVENDER Unattended Supervisor Ready

Lane: `P-LAVENDER`
Attention: unattended-prep
Status: script ready; not launched
Classification: transport supervisor preparation / no phone payload

## Purpose

Prepare the P-LAVENDER equivalent of the Green post-restore transport
supervisor. The existing Lavender watcher is read-only status polling only.
This new wrapper keeps the same read-only baseline while Lavender is MTP-only,
then can run the next allowed serial-pinned gate when the shared
build-machine resources are available and the board explicitly permits
execution.

## New Script

```text
scripts/supervise-p-lavender-postrestore-unattended.sh
```

With `--execute`, the script may run only these actions:

- `READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN` or
  `READY_FOR_QUALIFICATION_CHAIN`: run
  `scripts/run-p-lavender-postrestore-qualification-chain.sh --execute`.
- `READY_FOR_BOOTLOADER_ONLY_RECAPTURE`: run
  `scripts/recapture-p-lavender-post-restore-state.sh --execute --mode bootloader`,
  then stop with `PASS_BOOTLOADER_RECAPTURED_AWAITING_ADB`.
- `QUALIFICATION_SMOKE_PASSED_READY_FOR_NEXT_D6_GATE`: stop for the next D6
  planning gate.

It does not run display, powered-hub, keyboard, MAX77759, or destructive
rootfs actions.

`--execute` now also enforces the resource gate it documents: the board must
claim `build-machine-adb-server`, `build-machine-fastboot`, and
`build-machine-usb-p-lavender` for `P-LAVENDER`, and matching owner files must
exist under `~/.expose/d6-fleet/locks/`.

## Why Not Launched Now

The board currently has P-GREEN holding the shared build-machine ADB and
fastboot resources for its active post-restore supervisor:

```text
build-machine-adb-server -> Codex P-GREEN until 2026-05-04T06:44:09Z
build-machine-fastboot -> Codex P-GREEN until 2026-05-04T06:44:09Z
```

P-LAVENDER must not launch an executing supervisor while those shared claims
are live unless the board records an explicit handoff or compatibility
decision.

## Verification

Static checks:

```sh
bash -n scripts/supervise-p-lavender-postrestore-unattended.sh
scripts/supervise-p-lavender-postrestore-unattended.sh --help
scripts/supervise-p-lavender-postrestore-unattended.sh --execute --max-iterations 1
```

The first two checks passed locally from the clean P-LAVENDER worktree. The
guard check failed before any status poll, as intended, because P-GREEN still
owns the shared build-machine ADB/fastboot claims.

Expected current dry-run once the shared resources are free:

```text
final_result=TIMEOUT_NO_RUNNABLE_TRANSPORT
final_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
final_recapture_result=DRY_RUN_USB_ONLY
final_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
final_d6_audit_result=FAIL_D6_INCOMPLETE
```

Future launch command, only after board claims and locks:

```sh
cd /tmp/expose-p-lavender-watch
ANDROID_SERIAL=5B281JEA315841 FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion EXPECTED_FASTBOOT_PRODUCT=stallion \
nohup scripts/supervise-p-lavender-postrestore-unattended.sh \
  --execute \
  --status-root /home/ccheever/expose-build/firmware/pixel-10a/p-lavender-postrestore-supervisor \
  --interval-seconds 60 \
  --max-iterations 240 \
  > /home/ccheever/expose-build/firmware/pixel-10a/p-lavender-postrestore-supervisor/current.log 2>&1 &
```

## Result

Supervisor preparation only. No Lavender `adb` shell, reboot, fastboot flash,
fastboot erase, or phone storage write was run. The current live blocker
remains USB-only/MTP with ADB and fastboot absent.
