# 20260504T004443Z P-GREEN Unlock And Restore Proof Run

Lane: `P-GREEN`
Attention: attended
Status: restore-reviewed, post-restore-captures-pending
Capsule: `docs/d6-fleet/runs/20260503T234813Z-p-green-unlock-restore-proof.md`

## Run

- Device: Pixel 10 Pro XL Green, serial `63180DLCQ000AN`
- Host: `build-machine`
- Operator action: confirmed the on-device `fastboot flashing unlock` prompt.
- Factory restore bundle:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273`
- Restore run:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/restore-runs/20260504T004535Z`
- Restore transcript:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/restore-runs/20260504T004535Z/flash-all-transcript.txt`

## Timeline

- `2026-05-04T00:44:43Z`: preflight over ADB saw Green as
  `mustang`, model `Pixel 10 Pro XL`, `flash_locked=1`, and
  `sys.boot_completed=1`.
- `2026-05-04T00:44:xxZ`: Green was rebooted to bootloader over serial-pinned
  ADB. Fastboot preflight reported product `mustang`, `unlocked=no`,
  `secure=yes`, and slot `b`.
- `2026-05-04T00:45:13Z`: after the operator confirmed the on-device prompt,
  fastboot reported `unlocked=yes`.
- `2026-05-04T00:45:35Z`: serial-pinned official stock restore started with
  `scripts/restore-pixel-10-pro-xl-stock.sh --execute`.
- Restore flashed the CP1A.260405.005 bootloader/radio/boot chain images,
  erased `userdata` and `metadata`, flashed `super`, then rebooted.
- `2026-05-04T00:47:41Z`: ADB briefly listed Green as `device`, but shell
  property reads returned empty and never reached `sys.boot_completed=1`.
- `2026-05-04T00:58:09Z`: direct transport check showed Green absent from ADB
  and fastboot. Post-restore Android stock capture and post-restore unlocked
  bootloader capture remain pending on reconnect.

## Review

Restore reviewer command:

```sh
cd /home/ccheever/projects/expose-p-green-main

RESTORE_RUN=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/restore-runs/20260504T004535Z
EXPECTED_SERIAL=63180DLCQ000AN \
EXPECTED_PRODUCT=mustang \
./scripts/review-pixel-10-pro-xl-restore-run.sh "$RESTORE_RUN"
```

Reviewer result:

```text
pass_count=16
gap_count=0
result=PASS
```

Key reviewed facts:

- `execute=yes`
- `checksum_status=verified`
- `checksum_source=full-sha256`
- `device_product=mustang`
- `fastboot_serial=63180DLCQ000AN`
- `android_serial=63180DLCQ000AN`
- `device_bootloader=deepspace-16.4-14791471`
- `required_bootloader=deepspace-16.4-14791471`
- `device_baseband=g5400i-251201-260127-B-14784805`
- `required_baseband=g5400i-251201-260127-B-14784805`
- transcript contained no failure/error text and included completion/reboot
  markers.

## Current State

The bootloader unlock and official restore transcript are reviewed as passing,
but the capsule is not fully closed because Green did not remain visible long
enough for:

- `collect-pixel-10-pro-xl-device-info.sh --label p-green-post-restore-stock`
- post-restore `capture-pixel-10-pro-xl-bootloader-state.sh --label p-green-post-restore-unlocked`
- `review-pixel-10-pro-xl-bootloader-state.sh` with `EXPECTED_UNLOCKED=yes`

Until those recaptures are complete, do not run the P-GREEN qualification smoke
or any MAX77759, role/VBUS, or rootfs probe.

The guarded recapture runner added in
`docs/d6-fleet/runs/20260504T011259Z-p-green-postrestore-recapture-helper.md`
is the preferred closeout path when Green returns:

```sh
cd /home/ccheever/projects/expose-p-green-main

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
./scripts/recapture-p-green-post-restore-state.sh --execute
```
